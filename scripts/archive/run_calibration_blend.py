# Protocol section 8: calibration variants and the v1+lgbm_mono blend, from cached
# round-1 predictions (no refits). AI-assisted (Claude), 2026-12-02. Development winters only.
import glob, json, os, sys, time
sys.path.insert(0, r"D:\Connor's_Drive\squallnet-live\src")
os.chdir(r"D:\Connor's_Drive\squallnet-live")
import numpy as np, pandas as pd  # noqa: E402
from scipy.optimize import minimize  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from squallnet import challenger, diagnostics as dg, config  # noqa: E402
from squallnet.evaluate import PlattCalibrator, average_precision, ci  # noqa: E402
from squallnet.pipeline import features_path  # noqa: E402

log = lambda m: print(time.strftime("%H:%M:%S"), m, flush=True)
H = (30, 60, 120, 180)
COLS = ["station", "issue", "winter", "weight", "event_day"] + [f"y_{h}" for h in H]
lab = {w: pd.read_parquet(features_path(w), columns=COLS) for w in challenger.DEV_WINTERS}
EPS = 1e-6


def cached(name, fold, part):
    f = glob.glob(str(challenger.CACHE / f"{name}_test{fold['test']}_seed0_*.parquet"))
    assert len(f) == 1, (name, fold["test"], f)
    z = pd.read_parquet(f[0])
    z = z[z["part"] == part].reset_index(drop=True)
    ref = lab[fold["valid"] if part == "valid" else fold["test"]]
    challenger._check_rows(z, ref, part)
    return z[[f"p_{h}" for h in H]]


def fit_cal(kind, p, y, w):
    p = np.clip(p, EPS, 1 - EPS)
    if kind in ("platt", "platt_nomax"):
        X = np.log(p / (1 - p))[:, None]
    elif kind == "cloglog":
        X = np.log(-np.log1p(-p))[:, None]
    elif kind == "beta":
        X = np.c_[np.log(p), -np.log1p(-p)]
    if kind == "cloglog":     # p' = 1 - exp(-exp(a + b x)), weighted MLE
        x = X[:, 0]
        def nll(t):
            eta = np.clip(t[0] + t[1] * x, -30, 5)
            q = np.clip(-np.expm1(-np.exp(eta)), 1e-15, 1 - 1e-15)
            return -np.sum(w * (y * np.log(q) + (1 - y) * np.log1p(-q)))
        t = minimize(nll, [0.0, 1.0], method="Nelder-Mead", options={"xatol": 1e-8, "fatol": 1e-10, "maxiter": 4000}).x
        return lambda q: -np.expm1(-np.exp(np.clip(t[0] + t[1] * np.log(-np.log1p(-np.clip(q, EPS, 1 - EPS))), -30, 5)))
    lr = LogisticRegression(C=1e6, max_iter=10000, tol=1e-10).fit(X, y, sample_weight=w)
    def apply(q):
        q = np.clip(q, EPS, 1 - EPS)
        Z = np.log(q / (1 - q))[:, None] if kind != "beta" else np.c_[np.log(q), -np.log1p(-q)]
        return lr.predict_proba(Z)[:, 1]
    return apply


def oof(name, kind):
    parts = []
    for f in challenger.fold_plan():
        pv, pt = cached(name, f, "valid"), cached(name, f, "test")
        va, te = lab[f["valid"]], lab[f["test"]]
        if kind == "platt":       # exactly the harness calibrator
            q = PlattCalibrator().fit(pv, va).transform(pt).to_numpy()
        else:
            q = np.column_stack([fit_cal(kind, pv[f"p_{h}"].to_numpy(), va[f"y_{h}"].to_numpy(int),
                                         va["weight"].to_numpy(float))(pt[f"p_{h}"].to_numpy()) for h in H])
            if kind != "platt_nomax":
                q = np.maximum.accumulate(q, axis=1)
        parts.append(pd.DataFrame(q, columns=[f"p{h}" for h in H]))
    return pd.concat(parts, ignore_index=True)


base = pd.concat([lab[w] for w in challenger.DEV_WINTERS], ignore_index=True)
from squallnet.evaluate import BASELINE_SCORES  # noqa: E402
src = sorted({c for c, _ in BASELINE_SCORES.values()})
bf = pd.concat([pd.read_parquet(features_path(w), columns=src) for w in challenger.DEV_WINTERS], ignore_index=True)
keep = bf.dropna().index          # same rows as compare(): every baseline present
del bf
out = {"calibrators": {}, "blend": {}}
for name in ("v1", "lgbm_tuned"):
    for kind in ("platt", "platt_nomax", "cloglog", "beta"):
        q = oof(name, kind).loc[keep].reset_index(drop=True)
        d = base.loc[keep].reset_index(drop=True)
        r = {}
        for h in (60, 180):
            c = dg.calibration(q[f"p{h}"], d[f"y_{h}"], d["weight"])
            p, y, w = q[f"p{h}"].to_numpy(), d[f"y_{h}"].to_numpy(bool), d["weight"].to_numpy(float)
            hi = p >= 0.1
            r[str(h)] = {"ap": average_precision(p, y, w), "brier_skill": c["brier_skill"],
                         "corp_miscalibration": c["corp_miscalibration"], "log_loss": c["log_loss"],
                         "log_loss_skill": c["log_loss_skill"], "calibration_slope": c["calibration_slope"],
                         "obs_over_fc_p_ge_0.1": float(np.sum(w[hi] * y[hi]) / np.sum(w[hi] * p[hi])) if hi.any() else None,
                         "weight_p_ge_0.1": float(w[hi].sum())}
        out["calibrators"][f"{name}:{kind}"] = r
        log(f"{name} {kind}: " + "  ".join(f"{h}: AP {r[h]['ap']:.4f} BSS {r[h]['brier_skill']:+.4f} LL {r[h]['log_loss']:.6f} "
                                           f"O/F>=.1 {r[h]['obs_over_fc_p_ge_0.1']}" for h in r))
# blend: equal-weight mean of calibrated (platt) probabilities, per fold
v1 = oof("v1", "platt"); lm = oof("lgbm_mono", "platt")
d = base.loc[keep].reset_index(drop=True)
for h in (60, 180):
    d[f"v1_{h}"] = v1.loc[keep, f"p{h}"].to_numpy()
    d[f"blend_{h}"] = 0.5 * (v1.loc[keep, f"p{h}"].to_numpy() + lm.loc[keep, f"p{h}"].to_numpy())
for h in (60, 180):
    fb = challenger.FastAPBootstrap(d, f"y_{h}", {"v1": f"v1_{h}", "blend": f"blend_{h}"})
    pt = fb.point(); dist = fb.run(2000, 0)
    diff = dist[:, 1] - dist[:, 0]
    won = sum(average_precision(g[f"blend_{h}"], g[f"y_{h}"], g["weight"]) >
              average_precision(g[f"v1_{h}"], g[f"y_{h}"], g["weight"]) for _, g in d.groupby("winter"))
    cal = dg.calibration(d[f"blend_{h}"], d[f"y_{h}"], d["weight"])
    out["blend"][str(h)] = {"ap_v1": float(pt[0]), "ap_blend": float(pt[1]), "minus_v1": float(pt[1] - pt[0]),
                            "minus_v1_ci95": ci(diff), "p_one_sided_better": float(np.mean(diff <= 0)),
                            "folds_won": int(won), "brier_skill": cal["brier_skill"],
                            "per_winter_ap": {int(v): average_precision(g[f"blend_{h}"], g[f"y_{h}"], g["weight"])
                                              for v, g in d.groupby("winter")}}
    log(f"blend {h}: {out['blend'][str(h)]}")
p = config.RESULTS / "diagnostics" / "calibration_blend.json"
p.write_text(json.dumps(out, indent=2, default=float))
log(f"-> {p}")
