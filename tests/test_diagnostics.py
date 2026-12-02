# AI-assisted (Claude), 2026-12-02, see ai_log.md
import numpy as np
import pandas as pd
import pytest

from squallnet import diagnostics as dg


def _world(n_days=300, n_st=40, seed=0, skill=2.5):
    """Hourly rows on days for a few winters; a latent risk drives onsets, and the
    forecast is a noisy but calibrated version of it."""
    rng = np.random.default_rng(seed)
    rows = []
    for d in range(n_days):
        day = pd.Timestamp("2021-01-01", tz="UTC") + pd.Timedelta(days=d)
        winter = 2020 + d % 5
        for s in range(n_st):
            for hr in range(0, 24, 3):
                rows.append((f"S{s}", day + pd.Timedelta(hours=hr, minutes=20), winter))
    df = pd.DataFrame(rows, columns=["station", "issue", "winter"])
    z = rng.normal(size=len(df))
    base = -7.0 + skill * z
    tau = np.full(len(df), np.inf)
    for h in (30, 60, 120, 180):
        p = 1 - np.exp(-np.exp(base) * h / 60)
        df[f"p{h}"] = p
    u = rng.random(len(df))
    onset_min = -np.log(1 - u) / np.exp(base) * 60      # exponential waiting time
    tau = np.where(onset_min <= 180, onset_min, np.inf)
    for h in (30, 60, 120, 180):
        df[f"y_{h}"] = (tau <= h).astype(int)
    df["tau_min"] = tau
    df["weight"] = 1.0
    return df


def test_identities_and_perfect_forecast():
    df = _world()
    c = dg.contingency_full(df["p60"], df["y_60"], df["weight"], 0.01)
    assert c["weighted_recall"] == pytest.approx(c["accuracy"])
    assert c["macro_recall"] == pytest.approx(c["balanced_accuracy"])
    assert c["peirce"] == pytest.approx(c["recall_pod"] - c["pofd"])
    perfect = dg.discrimination(df["y_60"].astype(float), df["y_60"], df["weight"])
    assert perfect["roc_auc"] == pytest.approx(1.0) and perfect["ap"] == pytest.approx(1.0)
    assert perfect["precision_top1x"] == pytest.approx(1.0)


def test_calibration_decomposition_and_slope():
    df = _world()
    cal = dg.calibration(df["p60"], df["y_60"], df["weight"])
    # CORP: Brier = miscalibration - discrimination + uncertainty
    assert cal["brier"] == pytest.approx(cal["corp_miscalibration"] - cal["corp_discrimination"]
                                         + cal["corp_uncertainty"], abs=1e-12)
    assert 0.8 < cal["calibration_slope"] < 1.2          # forecast is calibrated by construction
    assert abs(cal["calibration_intercept_slope1"]) < 0.2
    over = dg.calibration(np.clip(df["p60"] * 3, 0, 1), df["y_60"], df["weight"])
    assert over["calibration_in_the_large_ratio"] > 2.5
    assert over["corp_miscalibration"] > cal["corp_miscalibration"]
    sharp = dg.calibration(expit_scale(df["p60"], 2.0), df["y_60"], df["weight"])
    assert sharp["calibration_slope"] < 0.7               # overconfident -> slope < 1


def expit_scale(p, k):
    from scipy.special import expit, logit
    return expit(k * logit(np.clip(p, 1e-12, 1 - 1e-12)) + 6)


def test_random_forecast_has_no_extremal_skill():
    df = _world()
    rng = np.random.default_rng(1)
    r = rng.random(len(df))
    c = dg.contingency_full(r, df["y_60"], df["weight"], np.quantile(r, 0.99))
    assert abs(c["sedi"]) < 0.15 and abs(c["peirce"]) < 0.03
    assert dg.discrimination(r, df["y_60"], df["weight"])["roc_auc"] == pytest.approx(0.5, abs=0.05)


def test_operating_points_transfer_and_horizon_panel():
    df = _world()
    op = dg.operating_points(df, "p60", "y_60")
    assert set(op["max_csi"]["per_winter"]) == {2020, 2021, 2022, 2023, 2024}
    assert op["max_csi"]["pooled"]["hits"] > 0
    for v, o in op["in_winter_oracle"].items():     # the in-winter optimum is an upper bound
        assert o["csi"] >= o["transferred_csi"] - 1e-12
    hp = dg.horizon_panel(df, "p{h}")
    assert hp["spearman_p60_p180"] == pytest.approx(1.0)   # same latent risk at every horizon
    assert hp["180"]["event_rate"] > hp["60"]["event_rate"]


def test_full_panel_and_events_without_catalog():
    df = _world()
    out = dg.method_panel(df, "p{h}", catalog=None)
    ev = out["180"]["events"]
    assert ev["onsets"] > 0 and 0 <= ev["event_pod_180"] <= 1
    assert out["60"]["errors"]["false_alarm_weight"] > 0
    assert 0 < out["60"]["errors"]["false_alarm_share_top5_days"] <= 1


def test_any_onset_within():
    rows = pd.DataFrame({"station": ["A", "A", "B"],
                         "issue": pd.to_datetime(["2021-01-01 00:20", "2021-01-01 02:20", "2021-01-01 00:20"], utc=True)})
    cat = pd.DataFrame({"station": ["A", "B"], "onset": pd.to_datetime(["2021-01-01 01:00", "2021-01-01 04:00"], utc=True)})
    got = dg.any_onset_within(rows, cat, 60, np.ones(2, bool))
    assert got.tolist() == [True, False, False]
