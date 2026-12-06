"""Synthetic-truth recovery test (round-1 future-work rank 1; round-2 experiment design).

AI-assisted (Claude), 2026-12-06, see ai_log.md. Development winters only;
real labels are never changed on disk: planted labels live only in memory.

Question it answers: with this many positives, can each model recover a
hazard whose shape we know? A known log-hazard is planted on the REAL
development feature matrix (real inputs, real correlations, real missing
values):
    log h(x) = b0 + sum_i log f_i(x_i) + sum_j beta_j * zscore(trigger_j)
where f_i are the SSP formula's own factors (splinehazard.ssp_log_factor) and
the trigger effects are fixed. b0 is set so the planted event rate is
`rate_mult` x the real strict-onset rate. Onset times are drawn from the
exponential law with that hazard; y_<h> follow.

Reading: if a model recovers the planted curves (high correlation between its
learned log-curve and the planted one) and gets near the oracle's AP at 3-10x
the positives but not at 1x, the real-data shortfall is mainly data-limited;
if it never recovers them, the parameterisation is at fault (Mamalakis et al.
2022 argue attribution and fidelity need a known ground truth).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config
from .dataset import HORIZONS
from .evaluate import average_precision
from .features import INGREDIENTS
from .splinehazard import ssp_log_factor

PLANT_TRIGGER = {"dpres_60": 0.5, "vis_min_60": -0.6, "up_n_snow_lowvis_60": 0.4, "snow_60": 0.5}
SEALED = set(config.SPLITS["holdout"]) | set(config.SPLITS["live"])


def true_log_hazard(df: pd.DataFrame, trigger: dict = PLANT_TRIGGER, stats: dict | None = None) -> np.ndarray:
    """Planted log hazard per hour without the intercept. `stats` (mean, std per
    trigger column) should come from the pooled development frames so every
    winter uses the same planted function."""
    lh = np.zeros(len(df))
    for k in INGREDIENTS:
        med = (stats or {}).get(("median", k), df[k].median())   # pooled median when given (review 2026-12-06)
        x = df[k].astype(float).fillna(med).to_numpy()
        lh += ssp_log_factor(k, x) if k != "tw2_c" else ssp_log_factor(k, x) * 0.5   # soften the wet-bulb step
    for c, b in trigger.items():
        if c not in df:
            continue
        x = df[c].astype(float)
        mu, sd = (stats or {}).get(c, (x.mean(), x.std()))
        lh += b * ((x.fillna(mu) - mu) / (sd if sd and sd > 0 else 1.0)).to_numpy()
    return lh


def plant(frames: dict, rate_mult: float = 1.0, seed: int = 0, trigger: dict = PLANT_TRIGGER) -> tuple[dict, float]:
    """Copies of the frames with planted tau_min and y_<h>; returns (frames, b0)."""
    if set(frames) & SEALED:
        raise ValueError("synthetic-truth planting is for development winters only")
    pooled = pd.concat(list(frames.values()), ignore_index=True)
    stats = {c: (float(pooled[c].mean()), float(pooled[c].std())) for c in trigger if c in pooled}
    stats.update({("median", k): float(pooled[k].median()) for k in INGREDIENTS})
    w = pooled["weight"].to_numpy(float)
    real_rate = np.average(pooled["y_60"].to_numpy(float), weights=w)    # onsets per row within 60 min
    target = min(rate_mult * real_rate, 0.2)
    lh_all = true_log_hazard(pooled, trigger, stats)
    lo, hi = -30.0, 10.0                                                  # bisection on b0
    for _ in range(80):
        b0 = (lo + hi) / 2
        p60 = 1 - np.exp(-np.exp(b0 + lh_all))
        lo, hi = (b0, hi) if np.average(p60, weights=w) < target else (lo, b0)
    rng = np.random.default_rng(seed)
    out = {}
    for wtr in sorted(frames):
        d = frames[wtr].copy()
        h = np.exp(b0 + true_log_hazard(d, trigger, stats))              # per hour
        tau = rng.exponential(60.0 / h)                                   # minutes
        d["tau_min"] = np.where(tau <= HORIZONS[-1], tau, np.inf)
        for hz in HORIZONS:
            d[f"y_{hz}"] = (d["tau_min"] <= hz).astype(int)
            d[f"true_p{hz}"] = 1 - np.exp(-h * hz / 60.0)
        if "event_day" in d:      # event days follow the planted outcomes, not the real ones
            day = pd.to_datetime(d["issue"], utc=True).dt.normalize()
            d["event_day"] = d.groupby(day)["y_180"].transform("max").astype(bool).to_numpy()
        out[wtr] = d
    return out, float(b0)


def curve_recovery(model, df: pd.DataFrame) -> dict:
    """Correlation between each learned log-curve and the planted log factor on
    the same grid (v1-style FittedModel or FittedSpline). NaN if unsupported."""
    out = {}
    for k in INGREDIENTS:
        try:
            if hasattr(model, "ingredient_curve"):
                c = model.ingredient_curve(k, df)
                xs, g = c[k].to_numpy(float), np.log(c["factor"].to_numpy(float))
            elif hasattr(model, "curve"):
                c = model.curve(k)
                xs, g = c["x"].to_numpy(float), c["log_factor"].to_numpy(float)
            else:
                out[k] = np.nan
                continue
        except Exception:
            out[k] = np.nan
            continue
        t = ssp_log_factor(k, xs) * (0.5 if k == "tw2_c" else 1.0)
        out[k] = float(np.corrcoef(g, t)[0, 1]) if np.std(g) > 0 and np.std(t) > 0 else np.nan
    return out


def run(frames: dict, fit_fns: dict, rate_mults=(1.0, 3.0, 10.0), seed: int = 0, log=print) -> dict:
    """For each planted rate: leave-one-winter-out fits of every model; pooled
    AP at 60 and 180 min against the planted labels, the oracle's AP (true
    probabilities), and curve recovery averaged over folds."""
    from .challenger import fold_plan
    res = {"plant_trigger": PLANT_TRIGGER, "rates": {}}
    for mult in rate_mults:
        pf, b0 = plant(frames, mult, seed)
        test = pd.concat([pf[w] for w in sorted(pf)], ignore_index=True)
        r = {"b0": b0, "onsets_60": float((test["y_60"] * test["weight"]).sum()), "models": {}}
        for hz in (60, 180):
            r[f"oracle_ap_{hz}"] = average_precision(test[f"true_p{hz}"].to_numpy(), test[f"y_{hz}"].to_numpy(bool),
                                                     test["weight"].to_numpy(float))
        for name, fn in fit_fns.items():
            preds, curves = [], []
            for f in fold_plan(sorted(pf)):
                tr = pd.concat([pf[w] for w in f["train"]], ignore_index=True)
                m = fn(tr, pf[f["valid"]], seed)
                preds.append(m.predict(pf[f["test"]]).assign(_w=f["test"]))
                curves.append(curve_recovery(m, tr))
            p = pd.concat(preds)
            p = pd.concat([p[p["_w"] == w] for w in sorted(pf)], ignore_index=True)
            r["models"][name] = {f"ap_{hz}": average_precision(p[f"p_{hz}"].to_numpy(), test[f"y_{hz}"].to_numpy(bool),
                                                               test["weight"].to_numpy(float)) for hz in (60, 180)}
            r["models"][name]["curve_corr_mean"] = {k: float(np.nanmean([c[k] for c in curves])) for k in INGREDIENTS}
            log(f"x{mult} {name}: {r['models'][name]}")
        res["rates"][str(mult)] = r
    return res
