"""Development-statistics tools (audit items 4 and 9; round-2 report, experiment design).

AI-assisted (Claude), 2026-12-06, see ai_log.md. Everything here works on
predictions and result files that already exist; nothing trains a model.
Development winters only: the functions refuse frames that contain the holdout
or live winters. Numbers these tools produce count as results only when Connor
runs them (CLAUDE.md, authorship rules).

- ledger():       every comparison in results/challengers/compare_*.json in one
                  table, with project-wide Holm and Benjamini-Hochberg columns
                  (development tests so far were corrected only within rounds).
- holm(), bh():   multiplicity adjustments.
- day_swap_test(): paired permutation test for an AP difference: on each
                  day, the two models' scores are swapped with probability 1/2.
- dm_hac():       Diebold-Mariano on daily loss sums with a Newey-West variance
                  (consecutive storm days are not independent) and the
                  Harvey-Leybourne-Newbold small-sample correction.
- bca_interval(): bias-corrected and accelerated bootstrap interval.
- power_by_resampling(): how often a planned paired day-bootstrap test
                  rejects when winters of a given size are drawn from the
                  development days (the "3-of-5" style power question).
- shrink_estimates(), best_of_k_bias(): winner's-curse corrections for
                  exploratory gains before planning a confirmatory test.
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from . import config
from .evaluate import average_precision

SEALED = set(config.SPLITS["holdout"]) | set(config.SPLITS["live"])
# inputs that inherit the round-3 regime-row leak when built from features_x (audit 2026-12-06)
EXTENDED_SUFFIXES = ("_x", "v3")


def _guard_frame(df: pd.DataFrame):
    if "winter" in df and set(pd.unique(df["winter"])) & SEALED:
        raise ValueError("devstats is for development winters only")


# ---------- multiplicity -------------------------------------------------------
def holm(p) -> np.ndarray:
    """Holm step-down adjusted p-values (strong FWER control)."""
    p = np.asarray(p, float)
    n = len(p)
    order = np.argsort(p)
    adj = np.empty(n)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (n - rank) * p[i])
        adj[i] = min(1.0, run)
    return adj


def bh(p) -> np.ndarray:
    """Benjamini-Hochberg adjusted p-values (FDR)."""
    p = np.asarray(p, float)
    n = len(p)
    order = np.argsort(p)
    adj = np.empty(n)
    run = 1.0
    for rank in range(n - 1, -1, -1):
        i = order[rank]
        run = min(run, p[i] * n / (rank + 1))
        adj[i] = run
    return adj


def _p_plus_one(p: float, n_boot: int) -> float:
    """A bootstrap p of 0 is not 0: report (k + 1) / (B + 1)."""
    return (float(p) * n_boot + 1.0) / (n_boot + 1.0)


def ledger(results_dir: Path | None = None) -> pd.DataFrame:
    """One row per (result file, horizon, candidate) comparison against the
    file's reference, with project-wide Holm and BH columns per horizon over
    every test ever run, decision runs and provisional runs alike."""
    d = Path(results_dir or config.RESULTS / "challengers")
    rows = []
    for f in sorted(glob.glob(str(d / "compare_*.json"))):
        r = json.loads(Path(f).read_text())
        B = int(r.get("n_boot") or 0)
        cands = set(r.get("candidates") or [])          # only real candidates, not the baseline methods
        leak_free = (r.get("frame_versions") or {}).get("x_version") is not None
        for h, hv in (r.get("horizons") or {}).items():
            for name, v in (hv.get("pooled") or {}).items():
                if not isinstance(v, dict) or "p_one_sided_better" not in v or name == r.get("reference"):
                    continue
                if cands and name not in cands:
                    continue
                ci = v.get("minus_reference_ci95") or [np.nan, np.nan]
                rows.append({"file": Path(f).name, "run_utc": r.get("run_utc"), "decision_run": bool(r.get("decision_run")),
                             "horizon": int(h), "candidate": name, "reference": r.get("reference"),
                             "ap": v.get("ap"), "minus_reference": v.get("minus_reference"),
                             "ci_low": ci[0], "ci_high": ci[1], "n_boot": B,
                             "p_one_sided": _p_plus_one(v["p_one_sided_better"], B) if B else v["p_one_sided_better"],
                             "folds_won": v.get("folds_won"),
                             "extended_inputs_regime_leak": name.split("@")[0].split("#")[0].endswith(EXTENDED_SUFFIXES)
                             and not leak_free})
    t = pd.DataFrame(rows)
    if t.empty:
        return t
    t["holm_project"] = np.nan
    t["bh_project"] = np.nan
    for h, g in t.groupby("horizon"):
        t.loc[g.index, "holm_project"] = holm(g["p_one_sided"].to_numpy())
        t.loc[g.index, "bh_project"] = bh(g["p_one_sided"].to_numpy())
    return t.sort_values(["horizon", "p_one_sided"]).reset_index(drop=True)


# ---------- paired tests -------------------------------------------------------
def _day_codes(day) -> np.ndarray:
    return pd.factorize(pd.Series(np.asarray(day)))[0]


def day_swap_test(y, w, a, b, day, n_perm: int = 2000, seed: int = 0) -> dict:
    """Paired permutation test of AP(a) - AP(b). Under the null that the two
    models are exchangeable, swapping their scores on whole days at random
    leaves the distribution unchanged. p is one-sided for a better than b,
    with the +1 correction."""
    y, w = np.asarray(y, bool), np.asarray(w, float)
    a, b = np.asarray(a, float), np.asarray(b, float)
    codes = _day_codes(day)
    nd = codes.max() + 1 if len(codes) else 0
    obs = average_precision(a, y, w) - average_precision(b, y, w)
    rng = np.random.default_rng(seed)
    null = np.empty(n_perm)
    for i in range(n_perm):
        flip = rng.random(nd) < 0.5
        f = flip[codes]
        aa, bb = np.where(f, b, a), np.where(f, a, b)
        null[i] = average_precision(aa, y, w) - average_precision(bb, y, w)
    p = (np.sum(null >= obs) + 1.0) / (n_perm + 1.0)
    return {"diff": float(obs), "p_one_sided": float(p), "n_days": int(nd), "n_perm": n_perm}


def dm_hac(loss_a, loss_b, day, w=None, lag: int = 1) -> dict:
    """Diebold-Mariano on daily (weighted) loss sums, a - b (negative = a better),
    days in time order, Newey-West variance with `lag` days, HLN correction
    (horizon h = 1 day), t with n - 1 degrees of freedom."""
    w = np.ones(len(loss_a)) if w is None else np.asarray(w, float)
    d = pd.DataFrame({"diff": (np.asarray(loss_a, float) - np.asarray(loss_b, float)) * w, "w": w,
                      "day": pd.to_datetime(pd.Series(np.asarray(day)), utc=True).dt.normalize()})
    daily = d.groupby("day").sum().sort_index()
    D, W = daily["diff"].to_numpy(), daily["w"].to_numpy()
    n = len(D)
    if n < 3 or W.sum() == 0:
        return {"mean_diff": np.nan, "t": np.nan, "p_value": np.nan, "n_days": n}
    m = D.sum() / W.sum()
    u = D - m * W                               # per-day residual contributions
    gamma0 = np.sum(u * u) / n
    s = gamma0
    for k in range(1, min(lag, n - 1) + 1):
        s += 2 * (1 - k / (lag + 1)) * np.sum(u[k:] * u[:-k]) / n
    var_mean = max(s, 0.0) * n / W.sum() ** 2
    se = np.sqrt(var_mean)
    hln = np.sqrt((n - 1) / n)                  # HLN factor for h = 1
    t = hln * m / se if se > 0 else np.nan
    p = 2 * stats.t.sf(abs(t), df=n - 1) if np.isfinite(t) else np.nan
    return {"mean_diff": float(m), "t": float(t), "p_value": float(p), "n_days": int(n), "lag": lag}


# ---------- intervals ----------------------------------------------------------
def bca_interval(point: float, boot, jack, alpha: float = 0.05) -> tuple[float, float]:
    """Efron (1987) BCa interval from bootstrap replicates `boot` and
    leave-one-block-out (jackknife) replicates `jack` of the same statistic."""
    boot = np.asarray(boot, float)
    boot = boot[np.isfinite(boot)]
    jack = np.asarray(jack, float)
    jack = jack[np.isfinite(jack)]
    prop = np.clip(np.mean(boot < point), 1e-6, 1 - 1e-6)
    z0 = stats.norm.ppf(prop)
    jm = jack.mean()
    num, den = np.sum((jm - jack) ** 3), 6.0 * np.sum((jm - jack) ** 2) ** 1.5
    acc = num / den if den > 0 else 0.0
    out = []
    for q in (alpha / 2, 1 - alpha / 2):
        zq = stats.norm.ppf(q)
        adj = stats.norm.cdf(z0 + (z0 + zq) / (1 - acc * (z0 + zq)))
        out.append(float(np.quantile(boot, np.clip(adj, 0, 1))))
    return out[0], out[1]


def block_bootstrap_diff(y, w, a, b, day, n_boot: int = 1000, seed: int = 0) -> dict:
    """Paired day-block bootstrap of AP(a) - AP(b) with percentile and BCa
    intervals (jackknife over days for the acceleration)."""
    y, w = np.asarray(y, bool), np.asarray(w, float)
    a, b = np.asarray(a, float), np.asarray(b, float)
    codes = _day_codes(day)
    nd = codes.max() + 1
    idx_by_day = [np.flatnonzero(codes == k) for k in range(nd)]
    point = average_precision(a, y, w) - average_precision(b, y, w)
    rng = np.random.default_rng(seed)
    boot = np.empty(n_boot)
    for i in range(n_boot):
        ix = np.concatenate([idx_by_day[k] for k in rng.integers(0, nd, nd)])
        boot[i] = average_precision(a[ix], y[ix], w[ix]) - average_precision(b[ix], y[ix], w[ix])
    jack = np.empty(nd)
    for k in range(nd):
        keep = codes != k
        jack[k] = average_precision(a[keep], y[keep], w[keep]) - average_precision(b[keep], y[keep], w[keep])
    lo, hi = np.nanquantile(boot, [0.025, 0.975])
    return {"diff": float(point), "percentile_ci95": [float(lo), float(hi)],
            "bca_ci95": list(bca_interval(point, boot, jack)),
            # resamples without positives give NaN; p counts finite replicates only (review 2026-12-06)
            "p_one_sided": float((np.sum(boot[np.isfinite(boot)] <= 0) + 1.0) / (np.isfinite(boot).sum() + 1.0)),
            "n_days": int(nd), "n_boot_finite": int(np.isfinite(boot).sum())}


# ---------- power --------------------------------------------------------------
def power_by_resampling(df: pd.DataFrame, a_col: str, b_col: str, y_col: str = "y_60", w_col: str = "weight",
                        day_col: str = "day", event_col: str = "event_day", event_days=(17, 34, 85),
                        nonevent_per_event: float | None = None, n_sim: int = 200, n_boot: int = 200,
                        alpha: float = 0.05, seed: int = 0, null: bool = False) -> pd.DataFrame:
    """Draw synthetic seasons from the development days (event and non-event
    days resampled separately, keeping their ratio unless `nonevent_per_event`
    is given), run the paired day-bootstrap test of AP(a) - AP(b) > 0 at level
    alpha, and report how often it rejects. null=True swaps a and b at random
    per day first, so the rejection rate estimates the test's false-positive
    rate (it should be near alpha)."""
    _guard_frame(df)
    if n_boot < 1:
        raise ValueError("power_by_resampling needs n_boot >= 1")
    d = df[[a_col, b_col, y_col, w_col, day_col, event_col]].copy()
    codes = _day_codes(d[day_col])
    d["_day"] = codes
    ev_days = np.unique(codes[d[event_col].to_numpy(bool)])
    ne_days = np.setdiff1d(np.unique(codes), ev_days)
    ratio = nonevent_per_event if nonevent_per_event is not None else len(ne_days) / max(len(ev_days), 1)
    rows_by_day = {k: np.flatnonzero(codes == k) for k in np.unique(codes)}
    A, Bc = d[a_col].to_numpy(float), d[b_col].to_numpy(float)
    Y, Wt = d[y_col].to_numpy(bool), d[w_col].to_numpy(float)
    rng = np.random.default_rng(seed)
    out = []
    for k in event_days:
        rej = 0
        diffs = []
        for _ in range(n_sim):
            pick = np.r_[rng.choice(ev_days, k, replace=True),
                         rng.choice(ne_days, max(int(round(k * ratio)), 1), replace=True)]
            ix = np.concatenate([rows_by_day[p] for p in pick])
            day_ids = np.repeat(np.arange(len(pick)), [len(rows_by_day[p]) for p in pick])
            a, b = A[ix], Bc[ix]
            if null:
                f = (rng.random(len(pick)) < 0.5)[day_ids]
                a, b = np.where(f, b, a), np.where(f, a, b)
            r = block_bootstrap_diff(Y[ix], Wt[ix], a, b, day_ids, n_boot=n_boot, seed=int(rng.integers(1 << 31)))
            diffs.append(r["diff"])
            rej += r["p_one_sided"] <= alpha
        out.append({"event_days": k, "rejection_rate": rej / n_sim, "mean_diff": float(np.mean(diffs)),
                    "n_sim": n_sim, "null": null})
    return pd.DataFrame(out)


# ---------- winner's curse -----------------------------------------------------
def shrink_estimates(est, se) -> dict:
    """Empirical-Bayes (normal-normal) shrinkage of several exploratory gains
    toward their mean; tau^2 by the method of moments (floored at 0)."""
    est, se = np.asarray(est, float), np.asarray(se, float)
    mu = est.mean()
    tau2 = max(0.0, est.var(ddof=1) - np.mean(se ** 2)) if len(est) > 1 else 0.0
    k = tau2 / (tau2 + se ** 2) if tau2 > 0 else np.zeros_like(se)
    return {"mean": float(mu), "tau2": float(tau2), "shrunk": (mu + k * (est - mu)).tolist(), "factor": k.tolist()}


def best_of_k_bias(se: float, k: int, n_sim: int = 20000, seed: int = 0, rho: float = 0.0) -> float:
    """Expected upward bias of the largest of k estimates whose true gains are
    all equal, each with standard error se and pairwise correlation rho."""
    rng = np.random.default_rng(seed)
    z0 = rng.standard_normal((n_sim, 1))
    z = np.sqrt(rho) * z0 + np.sqrt(1 - rho) * rng.standard_normal((n_sim, k))
    return float(se * z.max(axis=1).mean() - se * np.sqrt(rho) * z0.mean())


# ---------- cached development predictions ----------------------------------------
def dev_scores(names, horizon: int = 60, extended=False) -> pd.DataFrame:
    """Development rows with scores for each name: a cached challenger
    candidate (out-of-fold, calibrated p{h}; `name@k` = mean of k seeds) or a
    baseline method key of evaluate.methods (e.g. 'ssp'). Never trains: a
    candidate that is not fully cached raises."""
    from . import challenger
    from .evaluate import methods
    frames = challenger.load_frames(extended=extended)
    base = challenger.baseline_frame(frames)
    meths = methods(horizon=horizon)
    for n in names:
        if n in meths:
            base[n] = base[meths[n]]
            continue
        b, sd = challenger._parse(n)
        if not challenger.is_cached(b, frames, sd):
            raise SystemExit(f"{n} is not cached for these frames; run challenger-compare first (devstats never trains)")
        base[n] = challenger.oof_predictions(b, frames, sd, log=lambda *_: None)[f"p{horizon}"].to_numpy()
    base["day"] = pd.to_datetime(base["issue"], utc=True).dt.normalize()
    _guard_frame(base)
    return base
