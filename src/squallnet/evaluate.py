# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Calibration, verification metrics and the Gate G2 comparison.

All metrics accept row weights (day-sampling, see dataset.py), so results on
the sampled days estimate results on the whole winter.

- Contingency: POD = a/(a+c), FAR = b/(a+b), CSI = a/(a+b+c), weighted counts.
- Thresholds are chosen on the CALIBRATION winter (max CSI) and applied
  unchanged to the evaluation winter (stages.md Gate G2).
- Bootstrap: resample whole UTC days (event days and non-event days
  separately, keeping the design), recompute the metric; 95% percentile CI.
- Diebold-Mariano: paired test on daily mean loss differences.
- Brier score and reliability table (weighted).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.isotonic import IsotonicRegression

from .dataset import HORIZONS


# ---------- calibration ----------------------------------------------------
class IsotonicCalibrator:
    """One isotonic map per horizon, fitted on the calibration winter, then
    made non-decreasing across horizons."""

    def fit(self, p: pd.DataFrame, df: pd.DataFrame):
        self.maps = {}
        for h in HORIZONS:
            ir = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1)
            ir.fit(p[f"p_{h}"], df[f"y_{h}"], sample_weight=df["weight"])
            self.maps[h] = ir
        return self

    def transform(self, p: pd.DataFrame) -> pd.DataFrame:
        q = np.column_stack([self.maps[h].predict(p[f"p_{h}"]) for h in HORIZONS])
        q = np.maximum.accumulate(q, axis=1)
        return pd.DataFrame(q, columns=p.columns, index=p.index)


# ---------- contingency metrics -------------------------------------------
def contingency(score, y, w, thr) -> dict:
    s = np.asarray(score, float)
    yes = s >= thr
    y = np.asarray(y).astype(bool)
    w = np.asarray(w, float)
    a = w[yes & y].sum(); b = w[yes & ~y].sum(); c = w[~yes & y].sum()
    return {"hits": a, "false_alarms": b, "misses": c,
            "pod": a / (a + c) if a + c else np.nan,
            "far": b / (a + b) if a + b else np.nan,
            "csi": a / (a + b + c) if a + b + c else np.nan}


def best_csi_threshold(score, y, w, n_grid: int = 200) -> float:
    s = np.asarray(score, float)
    s = s[~np.isnan(s)]
    cands = np.unique(np.quantile(s, np.linspace(0.5, 0.9999, n_grid)))
    csis = [contingency(score, y, w, t)["csi"] for t in cands]
    return float(cands[int(np.nanargmax(csis))])


def threshold_for_far(score, y, w, target_far: float, n_grid: int = 400) -> float:
    """Lowest threshold whose FAR is at or below target (for matching NWS warnings)."""
    s = np.asarray(score, float)
    cands = np.unique(np.quantile(s[~np.isnan(s)], np.linspace(0.0, 0.99999, n_grid)))
    for t in cands:
        far = contingency(score, y, w, t)["far"]
        if not np.isnan(far) and far <= target_far:
            return float(t)
    return float(cands[-1])


def brier(p, y, w) -> float:
    p, y, w = map(lambda a: np.asarray(a, float), (p, y, w))
    return float(np.sum(w * (p - y) ** 2) / np.sum(w))


def reliability(p, y, w, bins=(0, .01, .02, .05, .1, .2, .3, .5, .7, 1.0001)) -> pd.DataFrame:
    p, y, w = map(lambda a: np.asarray(a, float), (p, y, w))
    k = np.digitize(p, bins) - 1
    rows = []
    for j in range(len(bins) - 1):
        m = k == j
        if w[m].sum() == 0:
            continue
        rows.append({"bin_lo": bins[j], "bin_hi": min(bins[j + 1], 1.0), "weight": w[m].sum(),
                     "mean_forecast": np.average(p[m], weights=w[m]),
                     "observed_freq": np.average(y[m], weights=w[m])})
    return pd.DataFrame(rows)


# ---------- uncertainty -----------------------------------------------------
def day_bootstrap(df: pd.DataFrame, stat, n_boot: int = 1000, seed: int = 0) -> np.ndarray:
    """Resample UTC days with replacement, within event-day and non-event-day
    strata. `stat(sub_df)` -> float. Returns the bootstrap distribution."""
    rng = np.random.default_rng(seed)
    day = pd.to_datetime(df["issue"], utc=True).dt.normalize()
    groups = {d: idx for d, idx in df.groupby(day).groups.items()}
    strata = {}
    for d, idx in groups.items():
        ev = bool(df.loc[idx, "event_day"].iloc[0]) if "event_day" in df else True
        strata.setdefault(ev, []).append(d)
    out = np.empty(n_boot)
    for b in range(n_boot):
        pick = []
        for ds in strata.values():
            for j in rng.integers(0, len(ds), len(ds)):
                pick.append(groups[ds[j]])
        out[b] = stat(df.loc[np.concatenate(pick)])
    return out


def ci(dist, level: float = 0.95):
    a = (1 - level) / 2
    return float(np.nanquantile(dist, a)), float(np.nanquantile(dist, 1 - a))


def diebold_mariano(loss_a, loss_b, day, w=None) -> dict:
    """DM test on daily loss differences, a - b (negative = a better).
    Each day's contribution is its summed (weighted) difference, so a
    non-event day standing for k unsampled days counts k times (revised after
    the Stage 2 audit). The statistic is the weighted mean difference over its
    standard error across days (days treated as independent blocks)."""
    w = np.ones(len(loss_a)) if w is None else np.asarray(w, float)
    d = pd.DataFrame({"diff": (np.asarray(loss_a, float) - np.asarray(loss_b, float)) * w,
                      "w": w, "day": np.asarray(day)})
    daily = d.groupby("day").sum()
    D, W = daily["diff"].to_numpy(), daily["w"].to_numpy()
    n = len(D)
    if n < 2 or W.sum() == 0:
        return {"mean_diff": np.nan, "t": np.nan, "p_value": np.nan, "n_days": n}
    m = D.sum() / W.sum()                     # weighted mean loss difference per row
    resid = D - m * W
    se = np.sqrt(n / (n - 1) * np.sum(resid ** 2)) / W.sum()
    t = m / se if se > 0 else np.nan
    p = 2 * stats.t.sf(abs(t), df=n - 1) if not np.isnan(t) else np.nan
    return {"mean_diff": float(m), "t": float(t), "p_value": float(p), "n_days": int(n)}


# ---------- lead time -------------------------------------------------------
def lead_times(df: pd.DataFrame, score_col: str, thr: float, y_col: str = "y_180",
               onsets: pd.DataFrame | None = None) -> pd.Series:
    """For each strict onset (station, onset time), minutes between the first
    issue in the 3 h before onset whose score >= thr and the onset; NaN =
    missed. Pass `onsets` (columns station, onset) so onsets with no forecast
    rows at all are counted as misses too, not silently dropped."""
    ev = df[df[y_col] == 1].copy()
    ev["onset"] = (pd.to_datetime(ev["issue"], utc=True) + pd.to_timedelta(ev["tau_min"], unit="m")).dt.round("min")
    out = {}
    for (s, on), g in ev.groupby(["station", "onset"]):
        hit = g[g[score_col] >= thr]
        out[(s, on)] = float(hit["tau_min"].max()) if len(hit) else np.nan
    if onsets is not None:
        for s, on in zip(onsets["station"], pd.to_datetime(onsets["onset"], utc=True).dt.round("min")):
            out.setdefault((s, on), np.nan)
    return pd.Series(out, name="lead_min", dtype=float)


# ---------- Gate G2 ---------------------------------------------------------
def g2_compare(calib: pd.DataFrame, evalw: pd.DataFrame, scores: dict, horizon: int = 60,
               n_boot: int = 1000, seed: int = 0, model_key: str = "model") -> dict:
    """scores: name -> column name holding a score (higher = more likely).
    Thresholds from `calib` (max CSI); CSI on `evalw` with day-bootstrap CIs,
    and paired bootstrap CIs of (model CSI - baseline CSI)."""
    y = f"y_{horizon}"
    cols = list(scores.values())
    # Same rows for every method: drop rows where ANY method has no score
    # (e.g. a missing HRRR file), so no method is penalised for gaps another
    # method fills in. Coverage is reported.
    n_cal, n_ev = len(calib), len(evalw)
    calib = calib.dropna(subset=cols)
    evalw = evalw.dropna(subset=cols)
    thr = {k: best_csi_threshold(calib[c], calib[y], calib["weight"]) for k, c in scores.items()}
    res = {"horizon_min": horizon, "thresholds_from_calibration": thr, "methods": {},
           "rows_used": {"calibration": [len(calib), n_cal], "evaluation": [len(evalw), n_ev]}}
    for k, c in scores.items():
        m = contingency(evalw[c], evalw[y], evalw["weight"], thr[k])
        dist = day_bootstrap(evalw, lambda d: contingency(d[c], d[y], d["weight"], thr[k])["csi"], n_boot, seed)
        res["methods"][k] = {**m, "csi_ci95": ci(dist)}
    mc = scores[model_key]
    for k, c in scores.items():
        if k == model_key:
            continue
        def diff(d, c=c, k=k):
            return (contingency(d[mc], d[y], d["weight"], thr[model_key])["csi"]
                    - contingency(d[c], d[y], d["weight"], thr[k])["csi"])
        dist = day_bootstrap(evalw, diff, n_boot, seed)
        lo, hi = ci(dist)
        res["methods"][k]["model_minus_this_csi"] = float(diff(evalw))
        res["methods"][k]["model_minus_this_ci95"] = (lo, hi)
        res["methods"][k]["model_beats_with_ci"] = bool(lo > 0)
    return res
