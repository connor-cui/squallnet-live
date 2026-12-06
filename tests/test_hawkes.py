# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""Hawkes layer on a made-up world with a planted excitation: it recovers
alpha > 0 and a line speed near the truth, finds alpha ~ 0 when there is no
excitation, and leave-one-winter-out never scores a winter with its own fit."""
import numpy as np
import pandas as pd
import pytest

from squallnet import hawkes as hk
from squallnet.newfeatures import N_SRC


def _world(n=60000, alpha=3.0, s=1.0, seed=0, winters=(2020, 2021, 2022)):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({"winter": rng.choice(winters, n), "weight": 1.0,
                       "issue": pd.Timestamp("2022-01-01", tz="UTC") + pd.to_timedelta(rng.integers(0, 2000, n), unit="h")})
    for j in range(N_SRC):
        has = rng.random(n) < (0.3 if j == 0 else 0.05)
        df[f"src{j}_dist_km"] = np.where(has, rng.uniform(20, 240, n), np.nan)
        df[f"src{j}_age_min"] = np.where(has, rng.uniform(10, 170, n), np.nan)
    df["src_wind_ms"] = rng.uniform(4, 20, n)
    base = np.full((n, 4), 0.004)                          # per-segment hazard of the "base model"
    D, A, W = hk.sources(df)
    E = hk.excitation(D, A, W, s, 25.0)
    h_true = base * (1 + alpha * E)
    p_ev = 1 - np.exp(-h_true)
    Y = np.zeros((n, 4), int)
    alive = np.ones(n, bool)
    for k in range(4):
        ev = alive & (rng.random(n) < p_ev[:, k])
        Y[ev, k:] = 1
        alive &= ~ev
    for k, hz in enumerate(hk.HZ):
        df[f"y_{hz}"] = Y[:, k]
    P = hk.probs_from_hazards(base)
    return df, P


def test_hazard_round_trip():
    P = np.array([[0.01, 0.02, 0.05, 0.08]])
    assert np.allclose(hk.probs_from_hazards(hk.segment_hazards(P)), P)


def test_recovers_planted_excitation_and_speed():
    df, P = _world(alpha=3.0, s=1.0)
    f = hk.fit(df, P)
    assert f["alpha"] > 1.0 and 0.6 < f["s"] < 1.6
    assert f["nll"] < f["nll_alpha0"]


def test_no_excitation_gives_small_alpha():
    df, P = _world(alpha=0.0, seed=1)
    assert hk.fit(df, P)["alpha"] < 0.6


def test_leave_one_winter_out_and_interval():
    df, P = _world(n=30000, alpha=3.0, seed=2)
    adj, fits = hk.leave_one_winter_out(df, P)
    assert [f["test_winter"] for f in fits] == [2020, 2021, 2022]
    assert adj.shape == P.shape and (adj >= P - 1e-12).all()        # excitation only raises the hazard
    lo, hi = hk.alpha_interval(df, P, n_boot=15)
    assert lo > 0
