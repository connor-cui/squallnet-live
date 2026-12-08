"""Verification extras that reviewers expect beside AP (round-3 research report,
Phase 1 step 1.8; docs/research/reports/SquallNet research grade gap audit.md).

AI-assisted (Claude), 2026-12-07, see ai_log.md. Code only: every number these
functions produce for the project comes from Connor's own runs, and which of
them become registered secondary endpoints is Connor's decision.

- station_climatology / apply_climatology: the no-skill reference. Each
  station's training-winter event rate, shrunk toward the pooled rate so a
  station with few hours isn't given an extreme rate. Pooled skill over about
  207 stations can partly reflect differing station climatologies; skill over
  this reference can't.
- brier_skill and bss_interval: Brier skill score against a reference, with a
  stratified block bootstrap over whole UTC days or over storm episodes
  (consecutive event days merged), because rows within a day or a storm are
  not independent (Hamill 1999, Wea. Forecasting 14:155-167).
- consistency_bars: reliability-diagram consistency bars (Broecker & Smith
  2007, Wea. Forecasting 22:651-661): the range of observed frequency per
  bin that a perfectly reliable forecast would show by chance, given the bin
  counts.
- CalibratedSSP: the Snow Squall Parameter mapped to a probability on the
  training winters only (Platt-style logistic on log(1+SSP) and SSP>0, slopes
  >= 0), as v1 is treated. Banacos et al. (2014) note that SSP values are
  higher with higher-resolution input, so thresholds tuned on NARR don't carry
  over to HRRR. AP is unchanged by any increasing mapping, so this matters for
  the Brier score, reliability and thresholds, not AP. It uses the SSP exactly
  as the frozen thermo.py computes it; if Connor's SSP sign decision changes
  that, refit.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


# ---------- climatology reference -------------------------------------------
def station_climatology(train: pd.DataFrame, ycol: str = "y_60", prior_weight: float | None = None) -> dict:
    """Per-station weighted event rate shrunk toward the pooled rate:
    rate_s = (sum w*y + m * pooled) / (sum w + m). Default m = 1 / pooled,
    i.e. the prior is worth one pseudo-event of station-hours."""
    w = train["weight"].to_numpy(float)
    y = train[ycol].to_numpy(float)
    ok = np.isfinite(y) & np.isfinite(w)
    pooled = float(np.sum(w[ok] * y[ok]) / np.sum(w[ok]))
    if not 0 < pooled < 1:
        raise ValueError(f"pooled training rate {pooled} must lie strictly between 0 and 1")
    m = (1.0 / pooled) if prior_weight is None else float(prior_weight)
    g = pd.DataFrame({"station": train["station"].to_numpy()[ok], "wy": w[ok] * y[ok], "w": w[ok]}) \
        .groupby("station")[["wy", "w"]].sum()
    rate = (g["wy"] + m * pooled) / (g["w"] + m)
    return {"ycol": ycol, "pooled": pooled, "prior_weight": m,
            "train_winters": sorted(int(x) for x in pd.unique(train["winter"])) if "winter" in train else None,
            "by_station": {str(k): float(v) for k, v in rate.items()}}


def apply_climatology(df: pd.DataFrame, clim: dict) -> np.ndarray:
    """Climatological probability for each row; stations unseen in training get the pooled rate."""
    return df["station"].map(clim["by_station"]).fillna(clim["pooled"]).to_numpy(float)


# ---------- Brier skill with block bootstrap ----------------------------------
def brier_skill(p, ref, y, w) -> float:
    p, ref, y, w = (np.asarray(a, float) for a in (p, ref, y, w))
    bs, bs_ref = np.sum(w * (p - y) ** 2), np.sum(w * (ref - y) ** 2)
    return float("nan") if bs_ref <= 0 else float(1 - bs / bs_ref)


def blocks(df: pd.DataFrame, kind: str = "day") -> tuple[np.ndarray, pd.Series]:
    """Block label per row and event flag per block. "day": UTC day of issue.
    "episode": runs of consecutive event days (gap of one calendar day) form one
    block, so a multi-day storm is resampled as a whole; other days stay single."""
    if kind not in ("day", "episode"):
        raise ValueError("kind must be 'day' or 'episode'")
    if kind == "episode" and ("event_day" not in df or df["event_day"].astype(bool).all()):
        # review fix 2026-12-08: without real event-day flags every day merges into one block
        raise ValueError("episode blocks need a real event_day column (not all True); use day blocks")
    day = pd.to_datetime(df["issue"], utc=True).dt.normalize()
    ev = df["event_day"].astype(bool) if "event_day" in df else pd.Series(True, index=df.index)
    flag = ev.groupby(day.to_numpy()).max()                      # per day
    if kind == "day":
        lab = {d: d.isoformat() for d in flag.index}
    else:
        lab, cur, prev = {}, None, None
        for d in sorted(flag.index):
            if flag[d] and prev is not None and flag[prev] and (d - prev) <= pd.Timedelta(days=1):
                lab[d] = cur
            else:
                cur = d.isoformat()
                lab[d] = cur
            prev = d
    block = day.map(lab).to_numpy()
    bflag = pd.Series(flag.to_numpy(), index=[lab[d] for d in flag.index]).groupby(level=0).max()
    return block, bflag


def block_bootstrap(df: pd.DataFrame, stat, kind: str = "day", n_boot: int = 1000, seed: int = 0) -> np.ndarray:
    """Resample whole blocks with replacement, within event and non-event
    strata (as evaluate.day_bootstrap does for days). stat(sub_df) -> float."""
    if n_boot < 1:
        raise ValueError("n_boot must be at least 1")
    df = df.reset_index(drop=True)
    block, bflag = blocks(df, kind)
    pos = {b: np.asarray(ix) for b, ix in pd.Series(np.arange(len(df))).groupby(block).indices.items()}
    strata = {}
    for b in pos:
        strata.setdefault(bool(bflag[b]), []).append(b)
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n_boot):
        pick = [pos[bs[j]] for bs in strata.values() for j in rng.integers(0, len(bs), len(bs))]
        out.append(stat(df.iloc[np.concatenate(pick)]))
    return np.asarray(out, float)


def bss_interval(df: pd.DataFrame, pcol: str, refcol: str, ycol: str = "y_60", kind: str = "day",
                 n_boot: int = 1000, seed: int = 0) -> dict:
    """BSS of pcol over refcol with a 95% percentile interval from the block bootstrap."""
    cols = ["issue", "event_day", "weight", ycol, pcol, refcol]
    d = df[[c for c in cols if c in df]].dropna(subset=[pcol, refcol, ycol]).reset_index(drop=True)
    f = lambda x: brier_skill(x[pcol], x[refcol], x[ycol], x["weight"])  # noqa: E731
    dist = block_bootstrap(d, f, kind, n_boot, seed)
    block, bflag = blocks(d, kind)
    return {"bss": f(d), "ci95": [float(np.nanquantile(dist, 0.025)), float(np.nanquantile(dist, 0.975))],
            "block": kind, "n_blocks": int(len(bflag)), "n_event_blocks": int(bflag.sum()),
            "n_boot": n_boot, "seed": seed, "n_finite_replicates": int(np.isfinite(dist).sum()),
            "few_event_blocks": bool(bflag.sum() < 20)}      # interval unreliable with under ~20 event blocks


# ---------- reliability consistency bars --------------------------------------
BINS = (0, .001, .003, .01, .03, .1, .3, 1.0001)      # as diagnostics.reliability_table


def consistency_bars(p, w, y=None, bins=BINS, n_sim: int = 1000, level: float = 0.90, seed: int = 0,
                     exact_max_rows: int = 200_000) -> pd.DataFrame:
    """Per bin: the `level` range of weighted observed frequency if outcomes
    were drawn from the forecasts themselves (y* ~ Bernoulli(p)). Bins with
    more than `exact_max_rows` rows use the normal approximation to the
    weighted Bernoulli sum (mean sum w p, variance sum w^2 p(1-p)); smaller
    bins are simulated exactly. With y given, adds the observed frequency and
    whether it falls inside the bar."""
    p, w = np.asarray(p, float), np.asarray(w, float)
    rng = np.random.default_rng(seed)
    a = (1 - level) / 2
    k = np.digitize(p, bins) - 1
    rows = []
    for j in range(len(bins) - 1):
        m = k == j
        sw = w[m].sum()
        if sw == 0:
            continue
        pj, wj = p[m], w[m]
        if m.sum() > exact_max_rows:
            mu, sd = np.sum(wj * pj), np.sqrt(np.sum(wj ** 2 * pj * (1 - pj)))
            sims = np.clip(rng.normal(mu, sd, n_sim), 0, sw) / sw
        else:
            sims = np.array([np.sum(wj * (rng.random(len(pj)) < pj)) for _ in range(n_sim)]) / sw
        r = {"bin_lo": bins[j], "bin_hi": min(bins[j + 1], 1.0), "n": int(m.sum()), "weight": float(sw),
             "mean_forecast": float(np.average(pj, weights=wj)),
             "lo": float(np.quantile(sims, a)), "hi": float(np.quantile(sims, 1 - a)),
             "method": "normal" if m.sum() > exact_max_rows else "exact"}
        if y is not None:
            obs = float(np.average(np.asarray(y, float)[m], weights=wj))
            r.update(observed_freq=obs, inside=bool(r["lo"] <= obs <= r["hi"]))
        rows.append(r)
    return pd.DataFrame(rows)


# ---------- training-calibrated SSP baseline ----------------------------------
class CalibratedSSP:
    """logit p = a + b1 log(1 + max(SSP, 0)) + b2 1{SSP > 0}, b >= 0, fitted
    with the case weights on training winters only (refuses holdout winters)."""

    def __init__(self, col: str = "ssp_max_1h", ycol: str = "y_60"):
        self.col, self.ycol = col, ycol

    @staticmethod
    def _design(s) -> np.ndarray:
        s = np.nan_to_num(np.asarray(s, float), nan=0.0)
        return np.column_stack([np.log1p(np.maximum(s, 0.0)), (s > 0).astype(float)])

    def fit(self, train: pd.DataFrame):
        from .hybrid import _wlogistic
        _check_dev(train, "the SSP calibration's training")
        self.coef = _wlogistic(self._design(train[self.col]), train[self.ycol].to_numpy(float),
                               train["weight"].to_numpy(float), nonneg=(0, 1))
        self.train_winters = sorted(int(x) for x in pd.unique(train["winter"])) if "winter" in train else None
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        z = self.coef[0] + self._design(df[self.col]) @ self.coef[1:]
        return 1 / (1 + np.exp(-z))


# ---------- one call for a development winter ---------------------------------
def _check_dev(d: pd.DataFrame, name: str) -> set:
    """Development winters only: needs a winter column; refuses holdout and live winters."""
    if "winter" not in d:
        raise ValueError(f"{name} frame needs a winter column")
    ws = set(int(x) for x in pd.unique(d["winter"]))
    bad = ws & set(config.SPLITS["holdout"] + config.SPLITS["live"])
    if bad:
        raise ValueError(f"{name} frame contains a sealed holdout or live winter: {sorted(bad)}")
    return ws


def dev_extras(train: pd.DataFrame, evalw: pd.DataFrame, prob_cols: dict | None = None, ycol: str = "y_60",
               n_boot: int = 1000, seed: int = 0) -> dict:
    """Climatology, calibrated SSP and any given probability columns on one
    evaluation frame: Brier, BSS over climatology with day and episode
    intervals, and consistency bars. Development winters only, training and
    evaluation winters disjoint. Every method is scored on the same rows: those
    with a finite value for the outcome and every compared column (review fix
    2026-12-08: pandas sums skip NaN, which had lowered the Brier score)."""
    if _check_dev(train, "train") & _check_dev(evalw, "eval"):
        raise ValueError("training and evaluation winters overlap")
    clim = station_climatology(train, ycol)
    hz = ycol.split("_")[1]
    ssp = CalibratedSSP(col="ssp_max_1h" if int(hz) <= 60 else "ssp_max_3h", ycol=ycol).fit(train)
    ev = evalw.assign(clim_p=apply_climatology(evalw, clim), ssp_cal_p=ssp.predict(evalw))
    cols = {"climatology": "clim_p", "ssp_calibrated": "ssp_cal_p", **(prob_cols or {})}
    n_all = len(ev)
    ev = ev.dropna(subset=[ycol, *cols.values()]).reset_index(drop=True)
    out = {"n_rows_scored": int(len(ev)), "n_rows_dropped_missing": int(n_all - len(ev)),
           "ycol": ycol, "train_winters": clim["train_winters"],
           "eval_winters": sorted(int(x) for x in pd.unique(ev["winter"])) if "winter" in ev else None,
           "climatology": {k: clim[k] for k in ("pooled", "prior_weight")},
           "ssp_calibration_coef": [float(c) for c in ssp.coef], "methods": {}}
    for name, c in cols.items():
        r = {"brier": float(np.sum(ev["weight"] * (ev[c] - ev[ycol]) ** 2) / np.sum(ev["weight"])),
             "consistency_bars": consistency_bars(ev[c], ev["weight"], ev[ycol], seed=seed).to_dict("records")}
        if name != "climatology":
            r["bss_vs_climatology_day"] = bss_interval(ev, c, "clim_p", ycol, "day", n_boot, seed)
            r["bss_vs_climatology_episode"] = bss_interval(ev, c, "clim_p", ycol, "episode", n_boot, seed)
        out["methods"][name] = r
    return out
