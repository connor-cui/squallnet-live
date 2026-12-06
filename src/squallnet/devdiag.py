"""Zero-fit diagnostics on cached development predictions (round-1 future-work
ranks 2, 4, 5 and 6; round-2 plan step 1).

AI-assisted (Claude), 2026-12-06, see ai_log.md. Nothing here trains a model
or changes a label. Development winters only. Numbers count as results only
when Connor runs the commands.

- fa_breakdown(): what the top false alarms are: the catalog class of any
  visibility collapse in the window (near misses: synoptic, lake effect,
  broad echo, ...), a blowing-snow proxy at issue time (strong wind, no snow
  reported, HRRR no snow), and how concentrated they are on a few days.
  Complements diagnostics.error_panel (top-5-day and non-strict shares).
- relative_value(): relative economic value V(alpha) over cost/loss ratios,
  for a calibrated forecast (act when p >= alpha) and its potential value
  (best threshold per alpha), with day-bootstrap bands (Richardson 2000 form).
- ap_ceiling_sim(): the AP a perfect ranker of the true events would score
  against labels with precision q and recall r (label errors independent of
  the score), to read AP ~ 0.04 against an achievable ceiling.
- review_queue(): candidate rows for a HUMAN label review: labelled onsets the
  model scores lowest, unlabelled high-score hours with a catalogued
  non-strict collapse, and random labelled onsets as controls. Written blind
  (stratum and score in a separate key file). Never used to relabel
  automatically; any label change needs Connor's dated notebook entry and
  results under both label versions.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config
from .evaluate import average_precision

SEALED = set(config.SPLITS["holdout"]) | set(config.SPLITS["live"])
BLOWING = {"wind_kt": 20.0, "gust_kt": 30.0}


def _guard(df):
    if "winter" in df and set(pd.unique(df["winter"])) & SEALED:
        raise ValueError("devdiag is for development winters only")


def alarm_threshold(score, y, w, alarm_mult: float = 10.0) -> float:
    """Score threshold whose weighted alarm rate is alarm_mult x the event rate."""
    s, y, w = np.asarray(score, float), np.asarray(y, bool), np.asarray(w, float)
    ok = np.isfinite(s)
    rate = w[ok & y].sum() / w[ok].sum()
    o = np.argsort(-s[ok])
    cw = np.cumsum(w[ok][o]) / w[ok].sum()
    k = min(np.searchsorted(cw, alarm_mult * rate), len(o) - 1)
    return float(s[ok][o][k])


def blowing_snow_proxy(df: pd.DataFrame) -> np.ndarray:
    """Windy, no snow reported in the last hour, and HRRR shows no snow: conditions
    where a visibility drop is more likely blowing snow than falling snow."""
    windy = (df["wind_last"].to_numpy(float) >= BLOWING["wind_kt"]) | (df["gust_last"].to_numpy(float) >= BLOWING["gust_kt"])
    no_snow = df["snow_60"].to_numpy(float) == 0
    hrrr_dry = np.nan_to_num(df["hrrr_csnow_max_3h"].to_numpy(float), nan=0.0) == 0 \
        if "hrrr_csnow_max_3h" in df else np.ones(len(df), bool)
    return windy & no_snow & hrrr_dry


def fa_breakdown(df: pd.DataFrame, score_col: str, h: int, catalog: pd.DataFrame, alarm_mult: float = 10.0) -> dict:
    from .diagnostics import any_onset_within
    _guard(df)
    y, w, s = df[f"y_{h}"].to_numpy(bool), df["weight"].to_numpy(float), df[score_col].to_numpy(float)
    thr = alarm_threshold(s, y, w, alarm_mult)
    yes = s >= thr
    fa, hit = yes & ~y, yes & y
    out = {"alarm_mult": alarm_mult, "threshold": thr, "false_alarm_weight": float(w[fa].sum()),
           "hit_weight": float(w[hit].sum()), "precision": float(w[hit].sum() / max(w[yes].sum(), 1e-12))}
    if not fa.any():
        return out
    rows = df.loc[fa, ["station", "issue"]]
    taken = np.zeros(fa.sum(), bool)
    by_class = {}
    order = [c for c in ("synoptic", "lake_effect", "broad_echo", "warm", "no_echo", "other", "radar_missing")
             if c in set(catalog["event_class"])]
    for c in order:                          # first class that matches wins (a window can hold several)
        m = any_onset_within(rows, catalog, h, (catalog["event_class"] == c).to_numpy()) & ~taken
        by_class[c] = float(w[fa][m].sum() / w[fa].sum())
        taken |= m
    by_class["no_catalogued_collapse"] = float(w[fa][~taken].sum() / w[fa].sum())
    out["false_alarm_share_by_collapse_class"] = by_class
    if {"wind_last", "gust_last", "snow_60"} <= set(df.columns):
        bs = blowing_snow_proxy(df)
        out["blowing_snow_proxy_share_false_alarms"] = float(w[fa & bs].sum() / w[fa].sum())
        out["blowing_snow_proxy_share_hits"] = float(w[hit & bs].sum() / w[hit].sum()) if hit.any() else None
    day = pd.to_datetime(df["issue"], utc=True).dt.normalize().to_numpy()
    per_day = pd.Series(w[fa]).groupby(day[fa]).sum().sort_values(ascending=False)
    out["false_alarm_share_top5_days"] = float(per_day.iloc[:5].sum() / per_day.sum())
    out["false_alarm_days"] = int(len(per_day))
    return out


# ---------- relative economic value -------------------------------------------
def _value(p, y, w, alphas, potential: bool):
    s = y.astype(float)
    W = w.sum()
    base = (w * s).sum() / W
    out = []
    order = np.argsort(-p)
    ps, ys, ws = p[order], s[order], w[order]
    H = np.cumsum(ws * ys) / W                 # hits when the top k act
    F = np.cumsum(ws * (1 - ys)) / W           # false alarms
    last = np.r_[ps[1:] != ps[:-1], True]      # a threshold acts on whole groups of tied scores
    Hb, Fb = H[last], F[last]
    for a in alphas:
        e_clim, e_perf = min(a, base), a * base
        if potential:
            e = np.min(np.r_[base, a * (Hb + Fb) + (base - Hb)])    # best threshold (including never act)
        else:
            act = ps >= a
            k = int(act.sum())
            e = base if k == 0 else a * (H[k - 1] + F[k - 1]) + (base - H[k - 1])
        out.append((e_clim - e) / (e_clim - e_perf) if e_clim > e_perf else np.nan)
    return np.array(out)


def relative_value(df: pd.DataFrame, cols: dict, h: int, alphas=None, n_boot: int = 200, seed: int = 0,
                   calibrated: set | None = None) -> dict:
    """V(alpha) for each score column, with 90 % day-bootstrap bands. "Potential"
    (best threshold per alpha) for every column; "actual" (act when p >= alpha)
    only for columns in `calibrated` (probabilities), since raw baseline scores
    such as SSP or -visibility are not probabilities (review 2026-12-06).
    calibrated=None treats every column as calibrated."""
    _guard(df)
    alphas = np.asarray(alphas if alphas is not None else np.logspace(-5, -0.5, 25))
    y, w = df[f"y_{h}"].to_numpy(bool), df["weight"].to_numpy(float)
    day = pd.factorize(pd.to_datetime(df["issue"], utc=True).dt.normalize())[0]
    by_day = [np.flatnonzero(day == k) for k in range(day.max() + 1)]
    rng = np.random.default_rng(seed)
    boots = [np.concatenate([by_day[k] for k in rng.integers(0, len(by_day), len(by_day))]) for _ in range(n_boot)]
    res = {"alphas": alphas.tolist(), "methods": {}}
    for name, c in cols.items():
        p = np.nan_to_num(df[c].to_numpy(float), nan=0.0)
        r = {}
        kinds = (("actual", False), ("potential", True)) if (calibrated is None or name in calibrated)             else (("potential", True),)
        for kind, pot in kinds:
            v = _value(p, y, w, alphas, pot)
            bs = np.array([_value(p[ix], y[ix], w[ix], alphas, pot) for ix in boots]) if n_boot else None
            r[kind] = {"value": v.tolist(),
                       "band90": [np.nanquantile(bs, 0.05, axis=0).tolist(), np.nanquantile(bs, 0.95, axis=0).tolist()]
                       if n_boot else None}
        res["methods"][name] = r
    return res


# ---------- label-noise ceiling ------------------------------------------------
def ap_ceiling_sim(q: float, r: float, base_rate: float = 1e-4, n: int = 2_000_000, seed: int = 0) -> float:
    """AP of a perfect ranker of true events scored against noisy labels: true
    events are labelled with probability r (recall); false labels are added at
    random so the labels' precision is q. Ties among true events and among
    non-events are broken at random."""
    rng = np.random.default_rng(seed)
    truth = rng.random(n) < base_rate
    lab = truth & (rng.random(n) < r)
    n_true_lab = lab.sum()
    n_false = int(round(n_true_lab * (1 - q) / max(q, 1e-9)))
    cand = np.flatnonzero(~truth)
    lab[rng.choice(cand, min(n_false, len(cand)), replace=False)] = True
    score = truth.astype(float) + rng.random(n) * 1e-3
    return float(average_precision(score, lab, np.ones(n)))


def ceiling_table(qs=(0.62, 0.73, 0.84), rs=(0.5, 0.7, 0.9), base_rate: float = 1e-4) -> list:
    return [{"label_precision": q, "label_recall": r, "ap_ceiling": ap_ceiling_sim(q, r, base_rate), "q_times_r": q * r}
            for q in qs for r in rs]


# ---------- human review queue -------------------------------------------------
def review_queue(df: pd.DataFrame, score_col: str, h: int, catalog: pd.DataFrame, n_each: int = 30,
                 seed: int = 0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(blind queue, key). Queue: review_id, station, issue only. Key: stratum, score."""
    from .diagnostics import any_onset_within
    _guard(df)
    rng = np.random.default_rng(seed)
    y = df[f"y_{h}"].to_numpy(bool)
    s = df[score_col].to_numpy(float)
    pos = np.flatnonzero(y)
    low_pos = pos[np.argsort(s[pos])[:n_each]]
    nonstrict = any_onset_within(df[["station", "issue"]], catalog, h, ~catalog["strict"].astype(bool).to_numpy())
    neg = np.flatnonzero(~y & nonstrict)
    high_neg = neg[np.argsort(-s[neg])[:n_each]]
    rest = np.setdiff1d(pos, low_pos)
    ctrl = rng.choice(rest, min(n_each, len(rest)), replace=False) if len(rest) else np.array([], int)
    idx = np.r_[low_pos, high_neg, ctrl]
    strata = ["labelled_onset_low_score"] * len(low_pos) + ["unlabelled_high_score_nonstrict"] * len(high_neg) \
        + ["labelled_onset_random_control"] * len(ctrl)
    key = pd.DataFrame({"station": df["station"].to_numpy()[idx], "issue": df["issue"].to_numpy()[idx],
                        "stratum": strata, "score": s[idx]})
    key = key.drop_duplicates(["station", "issue"]).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    key.insert(0, "review_id", [f"R{i:03d}" for i in range(len(key))])
    return key[["review_id", "station", "issue"]], key
