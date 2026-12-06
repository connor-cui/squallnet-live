"""Self-exciting (Hawkes-type) layer on top of a cached hazard (round-2 plan step 5).

AI-assisted (Claude), 2026-12-06, see ai_log.md and
docs/research/reports/SquallNet method combinations and new methods.md.
Development winters only; the frozen live model is untouched.

Idea: a squall line that has already hit upwind stations raises the hazard
here when it is due to arrive. For each row the base model's calibrated
cumulative probabilities give per-segment hazards h_k. Each upstream source j
(newfeatures.SRC_COLS: distance d_j, minutes since its snow-and-low-visibility
spell began a_j, the 0-2 km wind speed W) has a projected arrival time
    eta_j = d_j / (s * W * 0.06 km per min per m/s) - a_j   (minutes after issue)
and the layer multiplies the hazard by the expected number of arrivals in the
segment:
    h'_k = h_k * (1 + alpha * E_k),
    E_k = sum_j [ Phi((b_k - eta_j) / sigma) - Phi((a_k - eta_j) / sigma) ].
Three parameters: alpha >= 0 (excitation), s (line speed as a multiple of the
0-2 km wind) and sigma (timing spread, minutes), fitted by the discrete-time
survival likelihood, leave-one-winter-out on cached out-of-fold predictions.
Falsifiable: alpha's day-bootstrap interval should exclude 0 and s should come
out near 0.5-1.5 if the mechanism is real.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm

from .newfeatures import N_SRC, SEGMENTS

HZ = (30, 60, 120, 180)
BOUNDS = {"alpha": (0.0, 50.0), "s": (0.3, 3.0), "sigma": (10.0, 120.0)}


def segment_hazards(P: np.ndarray) -> np.ndarray:
    """(n, 4) cumulative probabilities -> per-segment cumulative hazards."""
    P = np.clip(np.maximum.accumulate(np.asarray(P, float), axis=1), 0.0, 1 - 1e-12)
    H = -np.log1p(-P)
    return np.maximum(np.diff(np.column_stack([np.zeros(len(H)), H]), axis=1), 1e-12)


def probs_from_hazards(h: np.ndarray) -> np.ndarray:
    return 1 - np.exp(-np.cumsum(h, axis=1))


def sources(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    D = np.column_stack([df[f"src{j}_dist_km"].to_numpy(float) for j in range(N_SRC)])
    A = np.column_stack([df[f"src{j}_age_min"].to_numpy(float) for j in range(N_SRC)])
    W = df["src_wind_ms"].to_numpy(float)
    return D, A, W


def excitation(D, A, W, s: float, sigma: float) -> np.ndarray:
    """(n, 4) expected arrivals per segment."""
    with np.errstate(invalid="ignore", divide="ignore"):
        eta = D / (s * W[:, None] * 0.06) - A
    ok = np.isfinite(eta) & (W[:, None] >= 2.0)
    E = np.zeros((len(D), len(SEGMENTS)))
    for k, (lo, hi) in enumerate(SEGMENTS):
        m = norm.cdf((hi - np.where(ok, eta, 0)) / sigma) - norm.cdf((lo - np.where(ok, eta, 0)) / sigma)
        E[:, k] = np.where(ok, m, 0.0).sum(axis=1)
    return E


def _events(Y: np.ndarray):
    """Y (n, 4) cumulative indicators y_30..y_180 -> survived-through and event-in masks."""
    Y = np.maximum.accumulate(np.asarray(Y, float), axis=1)
    before = 1 - Y
    inseg = np.diff(np.column_stack([np.zeros(len(Y)), Y]), axis=1)
    return before, inseg


def nll(theta, h, E_fn, before, inseg, w) -> float:
    alpha, s, sigma = theta
    hp = h * (1 + alpha * E_fn(s, sigma))
    ll = -(hp * before).sum(1) + (np.log(-np.expm1(-np.clip(hp, 1e-12, None))) * inseg).sum(1)
    return float(-(ll * w).sum() / w.sum())


def has_sources(df: pd.DataFrame) -> np.ndarray:
    D, A, W = sources(df)
    return (np.isfinite(D).any(axis=1)) & (W >= 2.0)


def fit(df: pd.DataFrame, P: np.ndarray, start=(1.0, 1.0, 30.0)) -> dict:
    """Fit (alpha, s, sigma). Rows without usable sources have E = 0 whatever
    the parameters, so they add a constant and are left out of the fit."""
    sel = has_sources(df)
    if sel.sum() == 0:
        return {"alpha": 0.0, "s": 1.0, "sigma": 30.0, "rows_with_sources": 0, "converged": False}
    d = df.loc[sel]
    D, A, W = sources(d)
    h = segment_hazards(P[sel])
    before, inseg = _events(d[[f"y_{k}" for k in HZ]].to_numpy())
    w = d["weight"].to_numpy(float)
    E_fn = lambda s, sg: excitation(D, A, W, s, sg)
    r = minimize(nll, np.array(start, float), args=(h, E_fn, before, inseg, w), method="L-BFGS-B",
                 bounds=[BOUNDS["alpha"], BOUNDS["s"], BOUNDS["sigma"]])
    a0 = nll((0.0, 1.0, 30.0), h, E_fn, before, inseg, w)
    return {"alpha": float(r.x[0]), "s": float(r.x[1]), "sigma": float(r.x[2]), "nll": float(r.fun),
            "nll_alpha0": a0, "rows_with_sources": int(sel.sum()),
            "events_in_rows_with_sources": float((inseg.sum(1) * w).sum()), "converged": bool(r.success)}


def apply(df: pd.DataFrame, P: np.ndarray, params: dict) -> np.ndarray:
    D, A, W = sources(df)
    h = segment_hazards(P)
    E = excitation(D, A, W, params["s"], params["sigma"])
    return probs_from_hazards(h * (1 + params["alpha"] * E))


def leave_one_winter_out(df: pd.DataFrame, P: np.ndarray) -> tuple[np.ndarray, list]:
    """Hawkes-adjusted probabilities for every row, each winter scored by
    parameters fitted on the other winters."""
    out = np.array(P, float, copy=True)
    fits = []
    for w in sorted(df["winter"].unique()):
        te = (df["winter"] == w).to_numpy()
        prm = fit(df.loc[~te], P[~te])
        out[te] = apply(df.loc[te], P[te], prm)
        fits.append({"test_winter": int(w), **prm})
    return out, fits


def alpha_interval(df: pd.DataFrame, P: np.ndarray, n_boot: int = 100, seed: int = 0) -> list:
    """Day-block bootstrap 95 % interval for alpha (refits on resampled days)."""
    sel = has_sources(df)
    d, Ps = df.loc[sel].reset_index(drop=True), P[sel]
    day = pd.to_datetime(d["issue"], utc=True).dt.normalize()
    codes = pd.factorize(day)[0]
    nd = codes.max() + 1 if len(codes) else 0
    if nd < 2:
        return [np.nan, np.nan]
    by_day = [np.flatnonzero(codes == k) for k in range(nd)]
    rng = np.random.default_rng(seed)
    al = []
    for _ in range(n_boot):
        ix = np.concatenate([by_day[k] for k in rng.integers(0, nd, nd)])
        al.append(fit(d.iloc[ix], Ps[ix])["alpha"])
    return [float(np.quantile(al, 0.025)), float(np.quantile(al, 0.975))]
