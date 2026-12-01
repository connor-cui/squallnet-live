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


class PlattCalibrator:
    """Logistic (Platt) recalibration of logit(p), one per horizon, fitted on
    the calibration winter, then made non-decreasing across horizons.
    Replaced isotonic 2026-11-27, before any model output (audit): with ~47
    calibration events the isotonic map collapsed scores into a few tied
    steps, losing the model's ranking for the CSI threshold. Platt is strictly
    increasing (ranking kept) and has 2 parameters per horizon.
    AI-assisted (Claude), see ai_log.md."""

    EPS = 1e-6

    def _z(self, p):
        p = np.clip(np.asarray(p, float), self.EPS, 1 - self.EPS)
        return np.log(p / (1 - p))

    def fit(self, p: pd.DataFrame, df: pd.DataFrame):
        from sklearn.linear_model import LogisticRegression
        self.coef = {}
        w = df["weight"].to_numpy(float)
        for h in HORIZONS:
            # AI-assisted (Claude), 2026-11-30, see ai_log.md: tol=1e-10. With
            # events near 1e-4 the default tol=1e-4 is larger than the gradient
            # left when the mean forecast is still ~2x the event rate, so the
            # solver stopped early without a warning (calibration winter 2023-24).
            z = self._z(p[f"p_{h}"])[:, None]
            y = df[f"y_{h}"].astype(int).to_numpy()
            lr = LogisticRegression(C=1e6, max_iter=10000, tol=1e-10)
            lr.fit(z, y, sample_weight=w)
            # At the optimum of a logistic fit with an intercept, the weighted
            # mean forecast equals the weighted event rate. Refuse a fit that
            # misses this (non-convergence).
            mean_p, mean_y = np.average(lr.predict_proba(z)[:, 1], weights=w), np.average(y, weights=w)
            if not np.isclose(mean_p, mean_y, rtol=1e-3, atol=0):
                raise RuntimeError(f"Platt fit for {h} min did not converge: mean forecast {mean_p:.3e} "
                                   f"vs event rate {mean_y:.3e}")
            self.coef[h] = (float(lr.coef_[0, 0]), float(lr.intercept_[0]))
        return self

    def transform(self, p: pd.DataFrame) -> pd.DataFrame:
        q = np.column_stack([1 / (1 + np.exp(-(a * self._z(p[f"p_{h}"]) + b)))
                             for h, (a, b) in ((h, self.coef[h]) for h in HORIZONS)])
        q = np.maximum.accumulate(q, axis=1)
        return pd.DataFrame(q, columns=p.columns, index=p.index)


# ---------- baselines (one definition for G2, holdout and live) -----------
# Higher score = more likely. Pre-registered 2026-11-27, before any model
# output. The HRRR visibility baseline is scored at the station grid point and
# as the minimum within 10 and 25 km (a displaced band is not a total miss);
# G2 requires beating SSP and all three HRRR variants.
BASELINE_SCORES = {
    "ssp_score_1h": ("ssp_max_1h", 1), "ssp_score_3h": ("ssp_max_3h", 1),
    "hrrr_vis_score_1h": ("hrrr_vis_min_1h", -1), "hrrr_vis_score_3h": ("hrrr_vis_min_3h", -1),
    "hrrr_vis_n10_score_1h": ("hrrr_vis_min_1h_n10", -1), "hrrr_vis_n10_score_3h": ("hrrr_vis_min_3h_n10", -1),
    "hrrr_vis_n25_score_1h": ("hrrr_vis_min_1h_n25", -1), "hrrr_vis_n25_score_3h": ("hrrr_vis_min_3h_n25", -1),
    "persist_score": ("persist_vis_min_60", -1),
}
G2_MUST_BEAT = ("ssp", "hrrr_vis", "hrrr_vis_n10", "hrrr_vis_n25")


def add_baseline_scores(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    for col, (src, sign) in BASELINE_SCORES.items():
        d[col] = sign * d[src] if src in d else np.nan
    return d


def methods(model_col: str = "model_p{h}", gbm_col: str = "gbm_p{h}", horizon: int = 60) -> dict:
    """name -> score column at a horizon (60: G2; 180: lead time)."""
    w = "1h" if horizon <= 60 else "3h"
    return {"model": model_col.format(h=horizon), "lightgbm": gbm_col.format(h=horizon),
            "ssp": f"ssp_score_{w}", "hrrr_vis": f"hrrr_vis_score_{w}",
            "hrrr_vis_n10": f"hrrr_vis_n10_score_{w}", "hrrr_vis_n25": f"hrrr_vis_n25_score_{w}",
            "persistence": "persist_score"}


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


def _sweep(score, y, w):
    """Weighted hits and false alarms for every distinct threshold t (rule
    score >= t), scanning all unique scores from high to low. NaN scores are
    never "yes" (a positive with no score is a miss), as in contingency().
    Returns thresholds (descending), hits, false alarms, total positive weight."""
    # AI-assisted (Claude), 2026-11-27, see ai_log.md
    s = np.asarray(score, float); y = np.asarray(y).astype(bool); w = np.asarray(w, float)
    pos_total = w[y].sum()
    ok = ~np.isnan(s)
    s, y, w = s[ok], y[ok], w[ok]
    o = np.argsort(-s, kind="stable")
    s, y, w = s[o], y[o], w[o]
    a = np.cumsum(np.where(y, w, 0.0)); b = np.cumsum(np.where(y, 0.0, w))
    last = np.r_[s[1:] != s[:-1], True]           # last row of each tied group
    return s[last], a[last], b[last], pos_total


def best_csi_threshold(score, y, w) -> float:
    """Threshold with the highest CSI, searched exactly over every distinct
    score (replaced a 200-quantile grid after the 2026-11-27 audit: the grid
    stopped at the 99.99th percentile, where rare-event optima lie, and treated
    step-valued and continuous scores unevenly). Ties go to the higher
    threshold."""
    t, a, b, P = _sweep(score, y, w)
    if not len(t):
        return float("nan")
    den = P + b
    csi = np.divide(a, den, out=np.zeros_like(a), where=den > 0)
    return float(t[int(np.argmax(csi))])


def bias_threshold(score, y, w, bias: float) -> float:
    """Highest threshold at which the (weighted) number of alarms reaches
    `bias` x the number of events (frequency bias). Operating point (b) of
    results/stage2_revision_protocol.md. AI-assisted (Claude), 2026-11-30,
    see ai_log.md."""
    t, a, b, P = _sweep(score, y, w)
    if not len(t) or P <= 0:
        return float("nan")
    k = int(np.searchsorted(a + b, bias * P))
    return float(t[min(k, len(t) - 1)])


def threshold_for_far(score, y, w, target_far: float) -> float:
    """Lowest threshold whose FAR is at or below target (for matching NWS
    warnings), searched exactly over every distinct score."""
    t, a, b, _ = _sweep(score, y, w)
    if not len(t):
        return float("nan")
    far = np.divide(b, a + b, out=np.ones_like(a), where=(a + b) > 0)
    ok = np.flatnonzero(far <= target_far)
    return float(t[ok[-1]]) if len(ok) else float(t[0])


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
    strata. `stat(sub_df)` -> float or 1-D array. Returns the bootstrap
    distribution, shape (n_boot,) or (n_boot, k). Pass only the columns `stat`
    needs (each resample copies the frame)."""
    rng = np.random.default_rng(seed)
    df = df.reset_index(drop=True)
    day = pd.to_datetime(df["issue"], utc=True).dt.normalize()
    pos = {d: np.asarray(ix) for d, ix in df.groupby(day).indices.items()}
    ev_flag = df["event_day"].to_numpy(bool) if "event_day" in df else np.ones(len(df), bool)
    strata = {}
    for d, ix in pos.items():
        strata.setdefault(bool(ev_flag[ix[0]]), []).append(d)
    out = []
    for b in range(n_boot):
        pick = [pos[ds[j]] for ds in strata.values() for j in rng.integers(0, len(ds), len(ds))]
        out.append(stat(df.iloc[np.concatenate(pick)]))
    return np.asarray(out, float)


def ci(dist, level: float = 0.95):
    a = (1 - level) / 2
    return float(np.nanquantile(dist, a)), float(np.nanquantile(dist, 1 - a))


def scores_table(d: pd.DataFrame, thresholds: dict, meths: dict, y: str, n_boot: int, seed: int,
                 model_key: str = "model") -> dict:
    """Contingency, 95 % day-bootstrap CIs of CSI/POD/FAR per method, and the
    paired CI of (model CSI - method CSI), all from the same resamples."""
    # AI-assisted (Claude), 2026-11-27, see ai_log.md
    keys = list(meths)
    sub = d[["issue", "weight", y] + (["event_day"] if "event_day" in d else []) + list(meths.values())]

    def stat(x):
        v = []
        for k in keys:
            m = contingency(x[meths[k]], x[y], x["weight"], thresholds[k])
            v += [m["csi"], m["pod"], m["far"]]
        return np.array(v)
    dist = day_bootstrap(sub, stat, n_boot, seed)
    out = {}
    jm = keys.index(model_key) if model_key in keys else None
    for j, k in enumerate(keys):
        m = contingency(d[meths[k]], d[y], d["weight"], thresholds[k])
        out[k] = {**m, "threshold": thresholds[k], "csi_ci95": ci(dist[:, 3 * j]),
                  "pod_ci95": ci(dist[:, 3 * j + 1]), "far_ci95": ci(dist[:, 3 * j + 2])}
        if jm is not None and k != model_key:
            diff = dist[:, 3 * jm] - dist[:, 3 * j]
            lo, hi = ci(diff)
            out[k]["model_minus_this_ci95"] = (lo, hi)
            out[k]["model_beats_with_ci"] = bool(lo > 0)
    if jm is not None:
        for k in keys:
            if k != model_key:
                out[k]["model_minus_this_csi"] = float(out[model_key]["csi"] - out[k]["csi"])
    return out


# AI-assisted (Claude), 2026-11-30, see ai_log.md
# Threshold-free primary endpoint pre-registered in results/stage2_revision_protocol.md.
def average_precision(score, y, w) -> float:
    """Weighted average precision: the area under the precision-recall step
    curve, sum over thresholds of (recall gain) x precision, with tied scores
    grouped (same definition as sklearn's average_precision_score). A forecast
    with no skill scores the event rate. NaN scores never alarm, as in
    contingency()."""
    t, a, b, P = _sweep(score, y, w)
    if P <= 0 or not len(t):
        return float("nan")
    prec = np.divide(a, a + b, out=np.zeros_like(a), where=(a + b) > 0)
    return float(np.sum(np.diff(np.r_[0.0, a / P]) * prec))


def ap_table(d: pd.DataFrame, meths: dict, y: str, n_boot: int, seed: int,
             model_key: str = "model") -> dict:
    """Average precision per method with 95 % day-bootstrap CIs, and the paired
    CI of (model AP - method AP) from the same resamples."""
    keys = list(meths)
    sub = d[["issue", "weight", y] + (["event_day"] if "event_day" in d else []) + list(meths.values())]

    def stat(x):
        yy, ww = x[y].to_numpy(bool), x["weight"].to_numpy(float)
        return np.array([average_precision(x[meths[k]].to_numpy(float), yy, ww) for k in keys])
    point = stat(sub)
    dist = day_bootstrap(sub, stat, n_boot, seed)
    w = sub["weight"].to_numpy(float)
    out = {"event_rate": float(np.sum(w * sub[y].to_numpy(float)) / w.sum()), "methods": {}}
    jm = keys.index(model_key) if model_key in keys else None
    for j, k in enumerate(keys):
        r = {"ap": float(point[j]), "ap_ci95": ci(dist[:, j])}
        if jm is not None and k != model_key:
            lo, hi = ci(dist[:, jm] - dist[:, j])
            r.update(model_minus_this=float(point[jm] - point[j]), model_minus_this_ci95=(lo, hi),
                     model_beats_with_ci=bool(lo > 0))
        out["methods"][k] = r
    return out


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
    res = {"horizon_min": horizon, "thresholds_from_calibration": thr,
           "rows_used": {"calibration": [len(calib), n_cal], "evaluation": [len(evalw), n_ev]},
           "methods": scores_table(evalw, thr, scores, y, n_boot, seed, model_key)}
    return res
