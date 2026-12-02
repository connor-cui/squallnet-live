"""Diagnostic metric panel for development-winter out-of-fold predictions.

AI-assisted (Claude), 2026-12-02, see ai_log.md. Connor asked for many
performance metrics per method (ROC, AUC, precision, recall, accuracy, weighted
recall, ...) plus the ones verification research says are needed to see *why*
a method fails (docs/research/reports/Rare event forecast diagnostic metrics.md).

Reads only the leave-one-winter-out predictions of challenger.py (development
winters 2020-2024; the holdout and live winters are refused there). Every
metric uses the rows' day-sample weights. Nothing here fits or changes a model.

Sections of the panel (per method, per horizon):
  discrimination  ROC AUC, standardized partial AUC (FPR <= 1 %), average
                  precision (AP), AP lift over the event rate, precision and
                  recall at the top 1x/3x/10x events, precision at 25/50 % recall
  calibration     Brier, Brier skill vs climatology, CORP decomposition
                  (miscalibration, discrimination, uncertainty), log loss,
                  calibration-in-the-large, calibration slope and intercept,
                  reliability table
  operating       thresholds chosen on the OTHER four winters (max CSI and
                  frequency bias 3), applied to each winter: full contingency
                  table, precision, recall/POD, FAR, POFD, accuracy, balanced
                  accuracy, weighted recall, macro recall, F1, CSI, bias, ETS,
                  Peirce, Heidke, odds ratio, SEDI; plus the in-winter (oracle)
                  max CSI, so the cost of moving the threshold is visible
  stability       per-winter max-CSI thresholds as probabilities and as alarm
                  rates
  per_winter      AP, ROC AUC, onsets
  horizon         AP/AUC at 30/60/120/180, rank correlation of p60 and p180,
                  AP of the later-window increment on rows with no earlier onset
  errors          false alarms: share on the top 5 days, early alarms (onset
                  within 2 h after the window), alarms on non-strict
                  visibility drops; hits by fast-fall and warning-eligible
                  onsets; AP on the fast-fall (high-confidence) target
  events          onset-level detection at 180 min and lead time
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.special import expit, logit
from scipy.stats import spearmanr
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import roc_auc_score

from .evaluate import _sweep, average_precision, best_csi_threshold, bias_threshold

HORIZONS = (30, 60, 120, 180)
EPS = 1e-12


def _clean(s, y, w):
    s, y, w = np.asarray(s, float), np.asarray(y).astype(bool), np.asarray(w, float)
    ok = ~np.isnan(s)
    return s[ok], y[ok], w[ok]


# ---------- discrimination ---------------------------------------------------
def discrimination(score, y, w) -> dict:
    s, y, w = _clean(score, y, w)
    rate = w[y].sum() / w.sum()
    t, a, b, P = _sweep(s, y, w)
    out = {"event_rate": float(rate), "onsets": float(w[y].sum()),
           "roc_auc": float(roc_auc_score(y, s, sample_weight=w)),
           # McClish-standardized partial AUC over FPR <= 1 % (0.5 = no skill there)
           "pauc_fpr01_std": float(roc_auc_score(y, s, sample_weight=w, max_fpr=0.01)),
           "ap": average_precision(s, y, w)}
    out["ap_lift"] = out["ap"] / rate
    for k in (1, 3, 10):          # alarms = k x events: precision and recall at the top of the ranking
        i = min(int(np.searchsorted(a + b, k * P)), len(t) - 1)
        out[f"precision_top{k}x"] = float(a[i] / (a[i] + b[i]))
        out[f"recall_top{k}x"] = float(a[i] / P)
    for r in (0.25, 0.5):
        i = min(int(np.searchsorted(a, r * P)), len(t) - 1)
        out[f"precision_at_recall{int(r * 100)}"] = float(a[i] / (a[i] + b[i]))
    return out


# ---------- calibration -----------------------------------------------------
def _brier(p, y, w):
    return float(np.sum(w * (p - y) ** 2) / np.sum(w))


def calibration(p, y, w) -> dict:
    p, y, w = _clean(p, y, w)
    yf = y.astype(float)
    rate = np.sum(w * yf) / np.sum(w)
    bs = _brier(p, yf, w)
    unc = _brier(np.full_like(p, rate), yf, w)
    # CORP (Dimitriadis, Gneiting & Jordan 2021): isotonic (PAV) recalibration
    iso = IsotonicRegression(y_min=0, y_max=1, increasing=True, out_of_bounds="clip")
    p_iso = iso.fit_transform(p, yf, sample_weight=w)
    bs_iso = _brier(p_iso, yf, w)
    pc = np.clip(p, EPS, 1 - EPS)
    lp = logit(pc)
    ll = -np.sum(w * (yf * np.log(pc) + (1 - yf) * np.log(1 - pc))) / np.sum(w)
    ll_clim = -(rate * np.log(rate) + (1 - rate) * np.log(1 - rate))
    # calibration intercept with slope fixed at 1 (offset logit p)
    f = lambda a0: np.sum(w * (yf - expit(a0 + lp)))
    try:
        cal_int = float(brentq(f, -20, 20))
    except ValueError:
        cal_int = float("nan")
    # calibration slope and intercept: weighted logistic regression of y on logit p (Newton)
    X = np.c_[np.ones_like(lp), lp]
    beta = np.array([0.0, 1.0])
    for _ in range(50):
        mu = expit(X @ beta)
        g = X.T @ (w * (yf - mu))
        H = (X * (w * mu * (1 - mu))[:, None]).T @ X
        step = np.linalg.solve(H + 1e-9 * np.eye(2), g)
        beta += step
        if np.max(np.abs(step)) < 1e-8:
            break
    return {"brier": bs, "brier_climatology": unc, "brier_skill": 1 - bs / unc,
            "corp_miscalibration": bs - bs_iso, "corp_discrimination": unc - bs_iso, "corp_uncertainty": unc,
            "log_loss": float(ll), "log_loss_skill": float(1 - ll / ll_clim),
            "mean_forecast": float(np.sum(w * p) / np.sum(w)), "event_rate": float(rate),
            "calibration_in_the_large_ratio": float(np.sum(w * p) / np.sum(w * yf)),
            "calibration_intercept_slope1": cal_int,
            "calibration_slope": float(beta[1]), "calibration_intercept": float(beta[0]),
            "reliability": reliability_table(p, yf, w)}


def reliability_table(p, y, w, bins=(0, .001, .003, .01, .03, .1, .3, 1.0001)) -> list:
    k = np.digitize(p, bins) - 1
    rows = []
    for j in range(len(bins) - 1):
        m = k == j
        if w[m].sum() == 0:
            continue
        rows.append({"bin": f"{bins[j]:g}-{min(bins[j + 1], 1):g}", "weight": float(w[m].sum()),
                     "onsets": float(np.sum(w[m] * y[m])),
                     "mean_forecast": float(np.average(p[m], weights=w[m])),
                     "observed_freq": float(np.average(y[m], weights=w[m]))})
    return rows


# ---------- operating points -----------------------------------------------
def contingency_full(score, y, w, thr) -> dict:
    s, y, w = _clean(score, y, w)
    yes = s >= thr
    a = w[yes & y].sum(); b = w[yes & ~y].sum(); c = w[~yes & y].sum(); d = w[~yes & ~y].sum()
    n = a + b + c + d
    div = lambda x, z: float(x / z) if z > 0 else float("nan")
    H, F = div(a, a + c), div(b, b + d)
    ar = (a + b) * (a + c) / n                      # hits expected by chance
    out = {"threshold": float(thr), "hits": float(a), "false_alarms": float(b), "misses": float(c),
           "correct_negatives": float(d),
           "precision": div(a, a + b), "recall_pod": H, "far_ratio": div(b, a + b), "pofd": F,
           "accuracy": div(a + d, n), "balanced_accuracy": (H + (1 - F)) / 2,
           # sklearn recall_score(average="weighted") weights each class by its support,
           # which makes it exactly equal to accuracy; macro recall = balanced accuracy
           "weighted_recall": div(a + d, n), "macro_recall": (H + (1 - F)) / 2,
           "f1": div(2 * a, 2 * a + b + c), "csi": div(a, a + b + c), "frequency_bias": div(a + b, a + c),
           "ets": div(a - ar, a + b + c - ar), "peirce": H - F,
           "heidke": div(2 * (a * d - b * c), (a + c) * (c + d) + (a + b) * (b + d)),
           "odds_ratio": div(a * d, b * c)}
    if 0 < H < 1 and 0 < F < 1:
        lF, lH, l1F, l1H = np.log(F), np.log(H), np.log(1 - F), np.log(1 - H)
        out["sedi"] = float((lF - lH - l1F + l1H) / (lF + lH + l1F + l1H))
    else:
        out["sedi"] = float("nan")
    return out


def operating_points(df: pd.DataFrame, col: str, ycol: str) -> dict:
    """Thresholds chosen on the other winters, applied to each winter (the G2
    question asked leave-one-winter-out), plus the in-winter oracle max CSI."""
    winters = sorted(df["winter"].unique())
    rules = {"max_csi": lambda s, y, w: best_csi_threshold(s, y, w),
             "bias1": lambda s, y, w: bias_threshold(s, y, w, 1.0),
             "bias3": lambda s, y, w: bias_threshold(s, y, w, 3.0),
             "bias5": lambda s, y, w: bias_threshold(s, y, w, 5.0)}
    out = {}
    for rule, fn in rules.items():
        flags, per = [], {}
        for v in winters:
            tr, te = df[df["winter"] != v], df[df["winter"] == v]
            thr = fn(tr[col].to_numpy(float), tr[ycol].to_numpy(bool), tr["weight"].to_numpy(float))
            s = te[col].to_numpy(float)
            per[int(v)] = contingency_full(s, te[ycol], te["weight"], thr)
            flags.append(pd.DataFrame({"yes": s >= thr, "y": te[ycol].to_numpy(bool),
                                       "w": te["weight"].to_numpy(float)}))
        f = pd.concat(flags, ignore_index=True)
        pooled = contingency_full(f["yes"].astype(float), f["y"], f["w"], 0.5)
        pooled.pop("threshold")
        out[rule] = {"pooled": pooled, "per_winter": per}
    oracle = {}
    for v in winters:
        te = df[df["winter"] == v]
        s, y, w = te[col].to_numpy(float), te[ycol].to_numpy(bool), te["weight"].to_numpy(float)
        thr = best_csi_threshold(s, y, w)
        c = contingency_full(s, y, w, thr)
        alarm_rate = float(np.sum(w[s >= thr]) / np.sum(w))
        oracle[int(v)] = {"threshold": thr, "alarm_rate": alarm_rate, "csi": c["csi"],
                          "transferred_csi": out["max_csi"]["per_winter"][int(v)]["csi"]}
    out["in_winter_oracle"] = oracle
    thr = np.array([o["threshold"] for o in oracle.values()])
    ar = np.array([o["alarm_rate"] for o in oracle.values()])
    out["threshold_stability"] = {
        "max_csi_threshold_min_max": [float(np.nanmin(thr)), float(np.nanmax(thr))],
        "max_csi_threshold_ratio": float(np.nanmax(thr) / np.nanmin(thr)) if np.nanmin(thr) > 0 else float("nan"),
        "alarm_rate_min_max": [float(ar.min()), float(ar.max())],
        "mean_csi_lost_by_transfer": float(np.nanmean([o["csi"] - o["transferred_csi"] for o in oracle.values()]))}
    return out


# ---------- per winter and horizon ------------------------------------------
def per_winter(df, col, ycol) -> dict:
    out = {}
    for v, g in df.groupby("winter"):
        s, y, w = _clean(g[col], g[ycol], g["weight"])
        out[int(v)] = {"onsets": float(w[y].sum()), "ap": average_precision(s, y, w),
                       "roc_auc": float(roc_auc_score(y, s, sample_weight=w)) if y.any() else float("nan")}
    aps = [r["ap"] for r in out.values()]
    out["ap_spread"] = {"min": float(np.min(aps)), "max": float(np.max(aps)), "sd": float(np.std(aps, ddof=1))}
    return out


def horizon_panel(df, colfmt: str) -> dict:
    """Does skill grow with the window? AP/AUC per horizon, rank correlation
    p60~p180, and the AP of the increment from the earlier to the later window
    on rows with no onset in the earlier one (the hazard of the later segment)."""
    w = df["weight"].to_numpy(float)
    out = {}
    for h in HORIZONS:
        s, y, ww = _clean(df[colfmt.format(h=h)], df[f"y_{h}"], w)
        out[str(h)] = {"ap": average_precision(s, y, ww), "roc_auc": float(roc_auc_score(y, s, sample_weight=ww)),
                       "event_rate": float(ww[y].sum() / ww.sum())}
        out[str(h)]["ap_lift"] = out[str(h)]["ap"] / out[str(h)]["event_rate"]
    rho = spearmanr(df[colfmt.format(h=60)], df[colfmt.format(h=180)]).statistic
    out["spearman_p60_p180"] = float(rho)
    inc = {}
    for h0, h1 in ((60, 180), (30, 60), (60, 120), (120, 180)):
        m = df[f"y_{h0}"].to_numpy(bool) == 0
        g = df[m]
        y = (g[f"y_{h1}"].to_numpy(bool))
        p0, p1 = g[colfmt.format(h=h0)].to_numpy(float), g[colfmt.format(h=h1)].to_numpy(float)
        cond = (p1 - p0) / np.clip(1 - p0, EPS, None)       # P(onset in (h0, h1] | none by h0)
        gw = g["weight"].to_numpy(float)
        inc[f"{h0}_{h1}"] = {"onsets": float(np.sum(gw[y])),
                             # per-segment calibration on the at-risk rows: predicted vs observed onsets
                             "predicted_onsets": float(np.sum(gw * np.clip(cond, 0, 1))),
                             "ap_increment_score": average_precision(cond, y, g["weight"]),
                             "ap_using_p_h0": average_precision(p0, y, g["weight"]),
                             "ap_using_p_h1": average_precision(p1, y, g["weight"])}
    out["later_segment"] = inc
    return out


# ---------- errors and events -----------------------------------------------
def any_onset_within(rows: pd.DataFrame, catalog: pd.DataFrame, h: float, which) -> np.ndarray:
    """True where a catalog event chosen by mask `which` has its onset in (issue, issue + h]."""
    cat = catalog[which].copy()
    cat["onset"] = pd.to_datetime(cat["onset"], utc=True)
    out = np.zeros(len(rows), dtype=bool)
    issue = pd.to_datetime(rows["issue"], utc=True).dt.tz_convert(None).to_numpy()
    st = rows["station"].to_numpy()
    for s, ev in cat.groupby("station"):
        idx = np.flatnonzero(st == s)
        if not len(idx):
            continue
        on = np.sort(ev["onset"].dt.tz_convert(None).to_numpy())
        k = np.searchsorted(on, issue[idx], side="right")
        has = k < len(on)
        mins = np.full(len(idx), np.inf)
        mins[has] = (on[k[has]] - issue[idx][has]) / np.timedelta64(1, "m")
        out[idx] = mins <= h
    return out


def error_panel(df, col, ycol, h, thr_by_winter: dict, catalog: pd.DataFrame | None) -> dict:
    thr = df["winter"].map({int(k): v for k, v in thr_by_winter.items()}).to_numpy(float)
    s = df[col].to_numpy(float)
    y = df[ycol].to_numpy(bool)
    w = df["weight"].to_numpy(float)
    yes = s >= thr
    fa = yes & ~y
    out = {"false_alarm_weight": float(w[fa].sum())}
    if fa.any():
        day = pd.to_datetime(df["issue"], utc=True).dt.normalize().to_numpy()
        per_day = pd.Series(w[fa]).groupby(day[fa]).sum().sort_values(ascending=False)
        out["false_alarm_days"] = int(len(per_day))
        out["false_alarm_share_top5_days"] = float(per_day.iloc[:5].sum() / per_day.sum())
        tau = df["tau_min"].to_numpy(float)
        out["false_alarm_share_early_onset_within_2h_after_window"] = float(
            w[fa & (tau > h) & (tau <= h + 120)].sum() / w[fa].sum())
        if catalog is not None:
            nonstrict = any_onset_within(df.loc[fa, ["station", "issue"]], catalog, h,
                                         ~catalog["strict"].astype(bool))
            out["false_alarm_share_on_nonstrict_vis_drop"] = float(w[fa][nonstrict].sum() / w[fa].sum())
    if catalog is not None:
        strict = catalog[catalog["strict"].astype(bool)].copy()
        from .dataset import fast_fall
        fast = fast_fall(strict).to_numpy()
        for name, m in (("fast_fall", fast), ("slow_fall", ~fast),
                        ("warning_eligible", strict["warning_eligible"].astype(bool).to_numpy()),
                        ("not_warning_eligible", ~strict["warning_eligible"].astype(bool).to_numpy())):
            sub = strict[m]
            pos = y & any_onset_within(df[["station", "issue"]], sub, h, np.ones(len(sub), bool))
            out[f"pod_{name}"] = float(w[pos & yes].sum() / w[pos].sum()) if pos.any() else float("nan")
            out[f"onsets_{name}"] = float(w[pos].sum())
    return out


def event_panel(df, col180: str, thr_by_winter: dict) -> dict:
    """Onset-level detection at 180 min: an onset counts as detected if any of
    its issues in the 3 h before it is above the transferred threshold; lead
    time is from the earliest such issue."""
    g = df[df["y_180"].astype(bool)].copy()
    g["onset"] = pd.to_datetime(g["issue"], utc=True) + pd.to_timedelta(g["tau_min"], unit="m")
    g["thr"] = g["winter"].map({int(k): v for k, v in thr_by_winter.items()})
    g["yes"] = g[col180] >= g["thr"]
    ev = g.groupby(["station", "onset"]).apply(
        lambda e: pd.Series({"detected": bool(e["yes"].any()),
                             "lead_min": float(e.loc[e["yes"], "tau_min"].max()) if e["yes"].any() else np.nan,
                             "weight": float(e["weight"].iloc[0])}), include_groups=False)
    det = ev["detected"].to_numpy(bool)
    ww = ev["weight"].to_numpy(float)
    return {"onsets": int(len(ev)), "event_pod_180": float(ww[det].sum() / ww.sum()) if len(ev) else float("nan"),
            "lead_min_median": float(np.nanmedian(ev["lead_min"])) if det.any() else float("nan"),
            "lead_min_quartiles": [float(np.nanpercentile(ev["lead_min"], q)) for q in (25, 75)] if det.any() else []}


def high_confidence_ap(df, col, h, catalog) -> dict:
    """AP with fast-fall strict onsets as the target; rows whose window holds
    only a slower strict onset are masked (dataset.subset_targets)."""
    from .dataset import subset_targets
    t = subset_targets(df[["station", "issue"]], catalog, horizons=(h,))
    keep = ~t[f"mhc_{h}"].to_numpy(bool)
    y = t[f"yhc_{h}"].to_numpy(bool)[keep]
    s, w = df[col].to_numpy(float)[keep], df["weight"].to_numpy(float)[keep]
    rate = w[y].sum() / w.sum()
    ap = average_precision(s, y, w)
    return {"onsets": float(w[y].sum()), "ap": ap, "ap_lift": ap / rate}


# ---------- whole panel -------------------------------------------------------
def method_panel(df: pd.DataFrame, colfmt: str, catalog: pd.DataFrame | None, horizons=(60, 180),
                 calibrated: bool = True) -> dict:
    """Everything above for one method. colfmt: score column with {h}.
    Calibration metrics only make sense for probabilities (calibrated=True)."""
    out = {}
    for h in horizons:
        col, ycol = colfmt.format(h=h), f"y_{h}"
        d = df.dropna(subset=[col])
        r = {"discrimination": discrimination(d[col], d[ycol], d["weight"]),
             "per_winter": per_winter(d, col, ycol),
             "operating": operating_points(d, col, ycol)}
        if calibrated:
            r["calibration"] = calibration(d[col], d[ycol], d["weight"])
        # thresholds actually used by the transferred max-CSI rule, per winter
        thr = {v: c["threshold"] for v, c in r["operating"]["max_csi"]["per_winter"].items()}
        r["errors"] = error_panel(d, col, ycol, h, thr, catalog)
        if catalog is not None:
            r["high_confidence"] = high_confidence_ap(d, col, h, catalog)
        if h == 180:
            r["events"] = event_panel(d, col, thr)
        out[str(h)] = r
    if all(colfmt.format(h=h) in df for h in HORIZONS):
        out["horizon"] = horizon_panel(df.dropna(subset=[colfmt.format(h=h) for h in HORIZONS]), colfmt)
    return out
