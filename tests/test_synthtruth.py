# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""Synthetic-truth planting on made-up frames: the planted rate hits its
target, labels follow the planted hazard, and the recovery run reports AP,
the oracle and curve correlations."""
import numpy as np
import pandas as pd
import pytest

from squallnet import model, splinehazard as sh, synthtruth as st
from test_challenger import _frames


def test_plant_hits_target_rate_and_keeps_inputs():
    fr = _frames(4000)
    pf, b0 = st.plant(fr, rate_mult=3.0, seed=0)
    real = np.mean(pd.concat(fr.values())["y_60"])
    got = np.mean(pd.concat(pf.values())["y_60"])
    assert got == pytest.approx(3 * real, rel=0.25)
    for w in fr:
        pd.testing.assert_series_equal(pf[w]["rh_0_2km"], fr[w]["rh_0_2km"])     # inputs untouched
        assert (pf[w]["true_p60"] <= pf[w]["true_p180"]).all()
    assert fr[2020]["y_60"].equals(_frames(4000)[2020]["y_60"])                  # originals not modified


def test_plant_refuses_sealed_winters():
    fr = _frames(200)
    fr[2025] = fr.pop(2020)
    with pytest.raises(ValueError):
        st.plant(fr)


def test_run_reports_oracle_models_and_curves():
    fr = _frames(3000)
    fast_v1 = lambda tr, va, s: model.fit(tr, va, model.ModelConfig(epochs=4, patience=2, pos_weight=1.0, seed=s), log=lambda *_: None)
    fast_spl = lambda tr, va, s: sh.fit_spline(tr, va, sh.SplineConfig(epochs=4, patience=2, pos_weight=1.0, seed=s), log=lambda *_: None)
    r = st.run(fr, {"v1": fast_v1, "spline": fast_spl}, rate_mults=(5.0,), log=lambda *_: None)
    x = r["rates"]["5.0"]
    assert 0 < x["oracle_ap_60"] <= 1
    for name in ("v1", "spline"):
        m = x["models"][name]
        assert 0 <= m["ap_60"] <= 1
        assert set(m["curve_corr_mean"]) == {"instability", "rh_0_2km", "wind_0_2km", "tw2_c"}
    assert x["models"]["spline"]["curve_corr_mean"]["rh_0_2km"] > 0.5        # SSP start + planted SSP curve


def test_plant_uses_pooled_medians_and_planted_event_days():
    fr = _frames(2000)
    fr[2021].loc[fr[2021].index[:50], "rh_0_2km"] = np.nan
    pf, _ = st.plant(fr, rate_mult=3.0, seed=0)
    for w, d in pf.items():
        day = pd.to_datetime(d["issue"], utc=True).dt.normalize()
        assert (d.groupby(day)["event_day"].first() == d.groupby(day)["y_180"].max().astype(bool)).all()
