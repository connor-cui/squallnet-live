# AI-assisted (Claude), 2026-12-02, see ai_log.md
import numpy as np
import pandas as pd
import pytest

from squallnet import features_x as fx, hrrr


def test_lead_features_use_the_usable_cycle_only():
    issue = pd.Timestamp("2022-01-10 15:20", tz="UTC")
    usable = pd.Timestamp(hrrr.usable_cycle(issue.to_pydatetime()))
    assert usable == pd.Timestamp("2022-01-10 14:00", tz="UTC")
    rows = []
    for cyc, tag in ((usable, 1.0), (usable + pd.Timedelta(hours=1), 99.0)):   # the newer cycle is not yet available
        for fh in (1, 2, 3, 4):
            r = {"station": "AAA", "cycle": cyc, "fh": fh, "valid": cyc + pd.Timedelta(hours=fh),
                 "dthetae_0_2km": -tag * fh}
            for v in fx.LEAD_VARS:
                if v != "instability":
                    r[v] = tag * fh
            rows.append(r)
    pts = pd.DataFrame(rows)
    out = fx.lead_features(pts, pd.DataFrame({"station": ["AAA", "BBB"], "issue": [issue, issue]}))
    assert out.loc[0, "instability_f2"] == 2.0 and out.loc[0, "ssp_f4"] == 4.0      # usable cycle, not 99
    assert out.loc[1].isna().all()                                                # no rows -> NaN, no error
    # valid times: f02 = issue + 40 min, f04 = issue + 160 min (all after issue, from a cycle available at issue)
    assert usable + pd.Timedelta(hours=2) == issue + pd.Timedelta(minutes=40)


def test_regime_features():
    st = pd.DataFrame({"station": ["A", "B", "C"], "lat": [43.0, 43.5, 47.0], "lon": [-76.0, -76.2, -68.0]})
    issue = pd.Timestamp("2022-01-10 15:20", tz="UTC")
    df = pd.DataFrame({"station": ["A", "B", "C"], "issue": [issue] * 3,
                       "hrrr_csnow_max_3h": [1, 1, 0], "hrrr_refc_max_3h": [40, 20, 10],
                       "ssp_max_3h": [2.0, 0.0, 0.0], "snow_60": [1, 0, 0], "vis_min_60": [0.5, 5, 10]})
    r = fx.regime_features(df, st)
    assert r.loc[0, "reg_frac_csnow"] == pytest.approx(2 / 3)
    assert r.loc[0, "loc_frac_csnow"] == pytest.approx(1.0)       # A and B are ~60 km apart, C is ~800 km away
    assert r.loc[2, "loc_frac_csnow"] == pytest.approx(0.0)
    assert r.loc[0, "loc_ssp_mean"] == pytest.approx(1.0) and r.loc[0, "ssp_minus_loc_mean"] == pytest.approx(1.0)
    assert r.loc[1, "reg_ssp_max"] == pytest.approx(2.0)
    assert r.loc[0, "reg_frac_obs_snow_lowvis"] == pytest.approx(1 / 3)


def test_holdout_and_live_refused():
    from squallnet import config
    with pytest.raises(ValueError):
        fx.build_winter(config.SPLITS["holdout"][0])
    with pytest.raises(ValueError):
        fx.load_with_x(config.SPLITS["live"][0])
