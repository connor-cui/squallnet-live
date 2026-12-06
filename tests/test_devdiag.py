# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""Zero-fit diagnostics on made-up data."""
import numpy as np
import pandas as pd
import pytest

from squallnet import devdiag as dd

T = lambda s: pd.Timestamp(s, tz="UTC")


def _frame(n=4000, seed=0):
    rng = np.random.default_rng(seed)
    issue = T("2022-01-01 00:20") + pd.to_timedelta(rng.integers(0, 40 * 24, n), unit="h")
    y = rng.random(n) < 0.02
    df = pd.DataFrame({"station": rng.choice(["AAA", "BBB", "CCC"], n), "issue": issue, "winter": 2021,
                       "weight": 1.0, "y_60": y.astype(int),
                       "good": np.clip(0.02 + 0.3 * y + rng.normal(0, 0.05, n), 0, 1),
                       "clim": 0.02, "wind_last": rng.uniform(0, 35, n), "gust_last": rng.uniform(0, 45, n),
                       "snow_60": rng.integers(0, 2, n), "hrrr_csnow_max_3h": rng.integers(0, 2, n)})
    return df


def _catalog(df):
    neg = df[df.y_60 == 0].iloc[:40]
    return pd.DataFrame({"station": neg.station.to_numpy(), "onset": (neg.issue + pd.Timedelta(minutes=30)).to_numpy(),
                         "strict": False, "event_class": ["synoptic"] * 20 + ["lake_effect"] * 20})


def test_alarm_threshold_and_breakdown():
    df = _frame()
    cat = _catalog(df)
    df.loc[df.index[:40], "good"] = 0.9                       # make those near misses top false alarms
    r = dd.fa_breakdown(df, "good", 60, cat, alarm_mult=3)
    shares = r["false_alarm_share_by_collapse_class"]
    assert shares["synoptic"] > 0 and shares["lake_effect"] > 0
    assert sum(shares.values()) == pytest.approx(1.0)
    assert 0 <= r["blowing_snow_proxy_share_false_alarms"] <= 1
    assert 0 < r["false_alarm_share_top5_days"] <= 1


def test_relative_value_bounds_and_ordering():
    df = _frame()
    r = dd.relative_value(df, {"good": "good", "clim": "clim"}, 60, n_boot=20)
    vg = np.array(r["methods"]["good"]["potential"]["value"], float)
    vc = np.array(r["methods"]["clim"]["potential"]["value"], float)
    assert np.nanmax(vg) > 0.3 and np.nanmax(vc) <= 1e-9 + 0          # climatology has no value
    assert np.all(vg[np.isfinite(vg)] <= 1 + 1e-9)
    act = np.array(r["methods"]["good"]["actual"]["value"], float)
    assert np.all(act[np.isfinite(act)] <= vg[np.isfinite(act)] + 1e-9)   # actual <= potential


def test_ap_ceiling_decreases_with_noise():
    a = dd.ap_ceiling_sim(1.0, 1.0, base_rate=1e-3, n=300000)
    b = dd.ap_ceiling_sim(0.62, 0.7, base_rate=1e-3, n=300000)
    assert a == pytest.approx(1.0, abs=1e-6)
    assert 0.3 < b < 0.75


def test_review_queue_is_blind_and_stratified():
    df = _frame()
    cat = _catalog(df)
    q, key = dd.review_queue(df, "good", 60, cat, n_each=10)
    assert list(q.columns) == ["review_id", "station", "issue"]           # no stratum or score in the queue
    assert set(key.stratum) == {"labelled_onset_low_score", "unlabelled_high_score_nonstrict", "labelled_onset_random_control"}
    assert len(q) == len(key) <= 30


def test_sealed_winters_refused():
    df = _frame(200)
    df["winter"] = 2025
    with pytest.raises(ValueError):
        dd.fa_breakdown(df, "good", 60, _catalog(df))


def test_actual_value_only_for_calibrated_columns():
    df = _frame()
    r = dd.relative_value(df, {"good": "good", "clim": "clim"}, 60, n_boot=5, calibrated={"good"})
    assert "actual" in r["methods"]["good"] and "actual" not in r["methods"]["clim"]
