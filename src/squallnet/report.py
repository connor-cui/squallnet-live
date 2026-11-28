# AI-assisted (Claude), 2026-11-27, see ai_log.md
"""The scoring every results run reports, in one place (G2 check, the one-time
holdout score). Added after the 2026-11-27 audit, before any model output:

- the pre-registered high-confidence subset (plan section 7; dataset.subset_targets),
  at the same thresholds as the full label;
- lead time to onset for EVERY method, each with its own 180-min threshold
  chosen by max CSI on the calibration winter (was: model only, using the
  60-min threshold on P(180));
- Brier score and reliability for the probabilistic methods, with a figure;
- CSV tables in results/tables/ next to the JSON.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import dataset, evaluate


def subset_scores(evalw: pd.DataFrame, catalog: pd.DataFrame, thresholds: dict, meths: dict,
                  n_boot: int, seed: int, horizon: int = 60) -> dict:
    """Same rows and thresholds, target = fast-fall strict onsets; rows where
    only a slower-fall onset is in the window are masked (neither hit, miss
    nor false alarm)."""
    t = dataset.subset_targets(evalw[["station", "issue"]].reset_index(drop=True), catalog, [horizon])
    d = evalw.reset_index(drop=True).copy()
    d[f"y_{horizon}"] = t[f"yhc_{horizon}"].to_numpy()
    keep = ~t[f"mhc_{horizon}"].to_numpy(bool)
    d = d[keep]
    out = {"rows_used": int(len(d)), "rows_masked": int((~keep).sum()),
           "onset_rows": float(d[f"y_{horizon}"].sum())}
    if d[f"y_{horizon}"].sum() == 0:
        out["note"] = "no fast-fall onsets in these rows"
        return out
    out["methods"] = evaluate.scores_table(d, thresholds, meths, f"y_{horizon}", n_boot, seed)
    return out


def scoreable_onsets(frame: pd.DataFrame, catalog: pd.DataFrame, window_min: int = 180) -> pd.DataFrame:
    """Strict onsets with at least one scored row at their station in the
    window_min before onset (the others could not be forecast in this frame)."""
    on = catalog[catalog["strict"].astype(bool)][["station", "onset"]].copy()
    on["onset"] = pd.to_datetime(on["onset"], utc=True)
    iss = pd.to_datetime(frame["issue"], utc=True)
    by = {s: np.sort(g.dt.tz_convert(None).to_numpy()) for s, g in iss.groupby(frame["station"].to_numpy())}
    ok = []
    for s, t in zip(on["station"], on["onset"].dt.tz_convert(None).to_numpy()):
        ts = by.get(s)
        ok.append(ts is not None and bool(((ts < t) & (ts >= t - np.timedelta64(window_min, "m"))).any()))
    return on[np.asarray(ok, bool)].reset_index(drop=True)


def lead_time_scores(calib: pd.DataFrame | None, evalw: pd.DataFrame, catalog: pd.DataFrame, meths180: dict,
                     n_boot: int, seed: int, thr: dict | None = None) -> dict:
    """thr: 180-min thresholds already chosen (holdout/live reuse G2's);
    otherwise chosen here by max CSI on `calib`."""
    cols = list(meths180.values())
    ev = evalw.dropna(subset=cols)
    if thr is None:
        ca = calib.dropna(subset=cols)
        thr = {k: evaluate.best_csi_threshold(ca[c], ca["y_180"], ca["weight"]) for k, c in meths180.items()}
    onsets = scoreable_onsets(ev, catalog)
    out = {"thresholds_180_from_calibration": thr, "scoreable_onsets": int(len(onsets)), "methods": {}}
    if not len(onsets):
        return out
    rng = np.random.default_rng(seed)
    days = onsets["onset"].dt.normalize()
    uniq = days.unique()
    for k, c in meths180.items():
        lt = evaluate.lead_times(ev, c, thr[k], onsets=onsets)
        key = pd.Series(lt.values, index=pd.MultiIndex.from_tuples(lt.index))
        vals = np.array([key.get((s, t.round("min")), np.nan)
                         for s, t in zip(onsets["station"], onsets["onset"])], float)
        det = ~np.isnan(vals)
        boot = []
        for _ in range(n_boot):                    # resample onset days
            pick = np.concatenate([np.flatnonzero(days.to_numpy() == uniq[j])
                                   for j in rng.integers(0, len(uniq), len(uniq))])
            v = vals[pick]
            boot.append([np.mean(~np.isnan(v)), np.nanmedian(v) if (~np.isnan(v)).any() else np.nan])
        boot = np.asarray(boot)
        out["methods"][k] = {"detected": int(det.sum()), "onsets": int(len(vals)),
                             "detected_frac": float(det.mean()), "detected_frac_ci95": evaluate.ci(boot[:, 0]),
                             "median_lead_min": float(np.median(vals[det])) if det.any() else None,
                             "median_lead_ci95": evaluate.ci(boot[:, 1])}
    return out


def probabilistic_scores(evalw: pd.DataFrame, cols: dict, horizon: int = 60) -> dict:
    d = evalw.dropna(subset=list(cols.values()))
    y = f"y_{horizon}"
    return {k: {"brier": evaluate.brier(d[c], d[y], d["weight"]),
                "brier_climatology": evaluate.brier(np.full(len(d), np.average(d[y], weights=d["weight"])),
                                                    d[y], d["weight"]),
                "reliability": evaluate.reliability(d[c], d[y], d["weight"]).to_dict("records")}
            for k, c in cols.items()}


def write_tables(res: dict, out_dir: Path, stem: str) -> list[Path]:
    """Flatten the method tables of a results dict to CSV."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []

    def flat(methods: dict) -> pd.DataFrame:
        rows = []
        for k, m in methods.items():
            r = {"method": k}
            for f, v in m.items():
                if isinstance(v, (list, tuple)) and len(v) == 2:
                    r[f + "_lo"], r[f + "_hi"] = v
                elif not isinstance(v, (dict, list)):
                    r[f] = v
            rows.append(r)
        return pd.DataFrame(rows)
    for name, sect in (("full_label_60", res.get("methods")),
                       ("fast_fall_subset_60", (res.get("high_confidence_subset") or {}).get("methods")),
                       ("lead_time", (res.get("lead_time") or {}).get("methods"))):
        if sect:
            p = out_dir / f"{stem}_{name}.csv"
            flat(sect).to_csv(p, index=False, lineterminator="\n")
            written.append(p)
    return written


def reliability_figure(prob: dict, path: Path, title: str) -> Path:
    """Reliability diagram (observed frequency against mean forecast).
    Plotting code AI-assisted (Claude), see ai_log.md."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    ax.plot([0, 1], [0, 1], color="0.6", lw=1, ls="--", label="perfect")
    for k, v in prob.items():
        r = pd.DataFrame(v["reliability"])
        if len(r):
            ax.plot(r["mean_forecast"], r["observed_freq"], marker="o", label=f"{k} (Brier {v['brier']:.4f})")
    ax.set_xlabel("forecast probability (60 min)")
    ax.set_ylabel("observed frequency")
    ax.set_xscale("symlog", linthresh=0.01)
    ax.set_yscale("symlog", linthresh=0.01)
    ax.set_title(title, fontsize=10)
    ax.legend(fontsize=8)
    fig.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return Path(path)


def full_report(calib: pd.DataFrame | None, evalw: pd.DataFrame, catalog: pd.DataFrame, res: dict,
                n_boot: int, seed: int, out_dir: Path, stem: str, title: str, thr180: dict | None = None) -> dict:
    """Adds subset, lead time and probabilistic scores to `res` (which holds
    the G2-style 60-min comparison and its thresholds) and writes tables."""
    m60 = evaluate.methods(horizon=60)
    common = evalw.dropna(subset=list(m60.values()))
    res["high_confidence_subset"] = subset_scores(common, catalog, res["thresholds_from_calibration"], m60,
                                                  n_boot, seed)
    res["lead_time"] = lead_time_scores(calib, evalw, catalog, evaluate.methods(horizon=180), n_boot, seed,
                                        thr=thr180)
    prob = probabilistic_scores(common, {"model": "model_p60", "lightgbm": "gbm_p60"})
    res["probabilistic_60"] = prob
    res["tables"] = [str(p) for p in write_tables(res, out_dir, stem)]
    res["figures"] = [str(reliability_figure(prob, Path(out_dir).parent / "figures" / f"{stem}_reliability.png",
                                             title))]
    return res
