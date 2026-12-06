# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""devstats on made-up data: multiplicity, permutation test, DM with HAC,
BCa, power simulation (rejects for a real gap, near alpha under the null),
winner's curse."""
import json

import numpy as np
import pandas as pd
import pytest

from squallnet import devstats as ds


def _toy(n_days=60, rows=40, gap=1.0, seed=0, ev_share=0.3):
    rng = np.random.default_rng(seed)
    out = []
    for d in range(n_days):
        ev = rng.random() < ev_share
        y = np.zeros(rows, bool)
        if ev:
            y[rng.integers(0, rows)] = True
        good = rng.normal(0, 1, rows) + gap * y            # informative
        weak = rng.normal(0, 1, rows) + 0.2 * gap * y      # less informative
        out.append(pd.DataFrame({"day": d, "event_day": ev, "y_60": y, "weight": 1.0, "a": good, "b": weak}))
    return pd.concat(out, ignore_index=True)


def test_holm_and_bh():
    p = [0.01, 0.04, 0.03, 0.5]
    assert np.allclose(ds.holm(p), [0.04, 0.09, 0.09, 0.5])
    assert np.allclose(ds.bh(p), [0.04, 0.0533333, 0.0533333, 0.5])


def test_ledger_reads_compare_files(tmp_path):
    r = {"run_utc": "x", "decision_run": True, "reference": "v1", "n_boot": 1000,
         "horizons": {"60": {"pooled": {"v1": {"ap": 0.04}, "lgbm_aux_x": {"ap": 0.07, "minus_reference": 0.03,
                                       "minus_reference_ci95": [0.001, 0.06], "p_one_sided_better": 0.0, "folds_won": 4},
                                       "lgbm_tuned": {"ap": 0.042, "minus_reference": 0.002, "p_one_sided_better": 0.4}}}}}
    (tmp_path / "compare_a.json").write_text(json.dumps(r))
    t = ds.ledger(tmp_path)
    assert len(t) == 2
    aux = t[t.candidate == "lgbm_aux_x"].iloc[0]
    assert aux.p_one_sided == pytest.approx(1 / 1001)            # (k + 1) / (B + 1), never 0
    assert bool(aux.extended_inputs_regime_leak) and not bool(t[t.candidate == "lgbm_tuned"].iloc[0].extended_inputs_regime_leak)
    assert aux.holm_project == pytest.approx(2 / 1001)


def test_day_swap_test_detects_a_real_gap_and_not_a_null():
    df = _toy(gap=2.5)
    r = ds.day_swap_test(df.y_60, df.weight, df.a, df.b, df.day, n_perm=300)
    assert r["diff"] > 0 and r["p_one_sided"] < 0.05
    r0 = ds.day_swap_test(df.y_60, df.weight, df.a, df.a + 1e-9 * np.arange(len(df)), df.day, n_perm=300)
    assert r0["p_one_sided"] > 0.2


def test_dm_hac_matches_plain_dm_without_lag_up_to_hln():
    rng = np.random.default_rng(1)
    day = pd.date_range("2022-01-01", periods=50, freq="D", tz="UTC").repeat(10)
    la, lb = rng.random(500), rng.random(500) + 0.05
    r0 = ds.dm_hac(la, lb, day, lag=0)
    from squallnet.evaluate import diebold_mariano
    r = diebold_mariano(la, lb, day)
    assert r0["mean_diff"] == pytest.approx(r["mean_diff"])
    # plain DM uses n/(n-1) in the variance; HAC lag 0 uses 1/n and the HLN factor sqrt((n-1)/n)
    n = r["n_days"]
    assert r0["t"] == pytest.approx(r["t"] * np.sqrt(n / (n - 1)) * np.sqrt((n - 1) / n), rel=1e-6)
    assert ds.dm_hac(la, lb, day, lag=2)["p_value"] > 0


def test_bca_close_to_percentile_for_symmetric_case():
    df = _toy(gap=2.0, n_days=50)
    r = ds.block_bootstrap_diff(df.y_60, df.weight, df.a, df.b, df.day, n_boot=300)
    lo, hi = r["bca_ci95"]
    assert lo < r["diff"] < hi
    assert abs(lo - r["percentile_ci95"][0]) < 0.15 and abs(hi - r["percentile_ci95"][1]) < 0.15


def test_power_rises_with_days_and_null_is_controlled():
    df = _toy(gap=2.0, n_days=80, seed=3)
    p = ds.power_by_resampling(df, "a", "b", day_col="day", event_days=(5, 20), n_sim=30, n_boot=100, seed=0)
    assert p.rejection_rate.iloc[1] >= p.rejection_rate.iloc[0]
    assert p.rejection_rate.iloc[1] > 0.7
    p0 = ds.power_by_resampling(df, "a", "b", day_col="day", event_days=(20,), n_sim=40, n_boot=100, seed=1, null=True)
    assert p0.rejection_rate.iloc[0] <= 0.2


def test_power_refuses_sealed_winters():
    df = _toy(n_days=5)
    df["winter"] = 2025
    with pytest.raises(ValueError):
        ds.power_by_resampling(df, "a", "b", day_col="day", event_days=(2,), n_sim=1, n_boot=10)


def test_winners_curse_tools():
    s = ds.shrink_estimates([0.038, 0.01, 0.007, 0.02], [0.019] * 4)
    assert s["tau2"] == 0.0 and np.allclose(s["shrunk"], s["mean"])    # spread is all noise here
    b = ds.best_of_k_bias(0.02, 4)
    assert 0.015 < b < 0.025                                             # E[max of 4 N(0,1)] ~ 1.03
    assert ds.best_of_k_bias(0.02, 4, rho=0.9) < b


def test_ledger_skips_baselines_and_respects_leak_free_runs(tmp_path):
    base = {"pooled": {"v1": {"ap": 0.04},
                       "lgbm_aux_x": {"ap": 0.07, "minus_reference": 0.03, "p_one_sided_better": 0.01},
                       "ssp": {"ap": 0.006, "minus_reference": -0.03, "p_one_sided_better": 1.0}}}
    old = {"reference": "v1", "n_boot": 100, "candidates": ["v1", "lgbm_aux_x"], "horizons": {"60": base}}
    new = dict(old, frame_versions={"x_version": "regime-unfiltered-v1", "new_version": None})
    (tmp_path / "compare_old.json").write_text(json.dumps(old))
    (tmp_path / "compare_new.json").write_text(json.dumps(new))
    t = ds.ledger(tmp_path)
    assert set(t.candidate) == {"lgbm_aux_x"}                     # the ssp baseline row is not a test
    flags = dict(zip(t.file, t.extended_inputs_regime_leak))
    assert flags["compare_old.json"] and not flags["compare_new.json"]


def test_power_refuses_zero_resamples():
    df = _toy(n_days=10)
    with pytest.raises(ValueError):
        ds.power_by_resampling(df, "a", "b", day_col="day", event_days=(3,), n_sim=1, n_boot=0)
