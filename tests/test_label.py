# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Label tests on made-up series. Revised after the Stage 1 audit: each test
targets the rule it names (checked by also showing the opposite case)."""
from collections import Counter

import numpy as np
import pandas as pd
import pytest

from squallnet.label import LabelParams, find_onsets, in_sector, label_station
from synth import add_squall, base_frame

T = lambda s: pd.Timestamp(s, tz="UTC")


def run(df, p=LabelParams(), **kw):
    stats = Counter()
    ev = label_station(df, "TST", p, stats=stats, **kw)
    return ev, stats


def test_true_squall_is_strict():
    ev, _ = run(add_squall(base_frame(), "2022-01-15 14:00"))
    assert len(ev) == 1
    r = ev.iloc[0]
    assert r.event_class == "squall" and r.strict and r.n_signals == 3
    assert r.recovered and r.min_vis_mi <= 0.5 and r.warning_eligible
    assert r.drop_start == T("2022-01-15 14:00") and r.onset == T("2022-01-15 14:08")


# --- the onset rule (3 mi -> 0.5 mi within the 30-min window), on find_onsets ---
def test_slow_fall_from_3mi_is_not_an_onset():
    df = base_frame()
    t = df.index
    v = np.full(len(df), 10.0)
    v[(t >= "2022-01-15 13:00")] = 2.9                       # sits just under 3 mi
    fall = (t >= "2022-01-15 14:00") & (t < "2022-01-15 14:40")
    v[fall] = np.linspace(2.9, 0.4, fall.sum())             # 2.9 -> 0.4 over 40 min
    v[t >= "2022-01-15 14:40"] = 0.4
    df["vis_mi"] = v
    assert find_onsets(df, LabelParams()) == []
    # same series with a 2 mi bar: 2.0 -> 0.5 mi takes 24 min (< 30), so onset
    # (the separate max_fall_min rule is applied later, in label_station)
    assert find_onsets(df, LabelParams(hi_vis_mi=2.0, drop_window_min=30)) != []


def test_drop_slower_than_window_is_not_an_onset():
    df = add_squall(base_frame(), "2022-01-15 14:00", drop_min=45)
    # 10 -> 0.25 over 45 min falls 3 -> 0.5 mi in 12 min (minute 32 -> 44)
    assert find_onsets(df, LabelParams(drop_window_min=10)) == []
    assert find_onsets(df, LabelParams(drop_window_min=12)) != []


def test_gradual_snow_fall_over_hours_is_not_an_onset():
    df = base_frame()
    df["vis_mi"] = np.linspace(10, 0.2, len(df))
    df["is_snow"] = True
    assert find_onsets(df, LabelParams()) == []


# --- persistence ----------------------------------------------------------
def test_one_minute_clear_spike_is_not_enough():
    df = add_squall(base_frame(vis=1.0), "2022-01-15 14:00")  # haze at 1 mi
    df.loc[T("2022-01-15 13:45"):T("2022-01-15 13:59"), "vis_mi"] = 1.0
    df.loc[T("2022-01-15 14:00"), "vis_mi"] = 3.5             # one clear minute
    ev, st = run(df)
    assert len(ev) == 0 and st["not_persistent"] >= 1
    ev2, _ = run(df, LabelParams(hi_persist_count=1))
    assert len(ev2) == 1


def test_one_minute_recovery_spike_is_not_recovery():
    df = add_squall(base_frame(hours=10), "2022-01-15 13:00", low_min=200, snow_min=60)
    df.loc[T("2022-01-15 13:40"), "vis_mi"] = 2.5             # single bright minute
    ev, _ = run(df)
    assert not ev.iloc[0].recovered
    ev2, _ = run(df, LabelParams(recover_persist_min=1))
    assert ev2.iloc[0].recovered


# --- snow rules -----------------------------------------------------------
def test_no_snow_means_no_event():
    ev, st = run(add_squall(base_frame(), "2022-01-15 14:00", snow=False))
    assert len(ev) == 0 and st["no_snow_at_onset"] == 1


def test_snow_at_good_visibility_before_short_drop_is_rejected():
    # audit case: 27 min of snow at 10 mi, then a 2-min drop
    df = add_squall(base_frame(), "2022-01-15 14:00", drop_min=2)
    df.loc[T("2022-01-15 13:33"):T("2022-01-15 13:59"), "is_snow"] = True
    ev, st = run(df)
    assert len(ev) == 0 and st["prior_snow"] == 1


def test_prior_snow_more_than_60_min_before_is_fine():
    df = add_squall(base_frame(), "2022-01-15 14:00")
    df.loc[T("2022-01-15 12:20"):T("2022-01-15 12:55"), "is_snow"] = True
    ev, _ = run(df)
    assert len(ev) == 1


def test_missing_ptype_in_prior_window_rejects():
    df = add_squall(base_frame(), "2022-01-15 14:00")
    df.loc[T("2022-01-15 13:00"):T("2022-01-15 13:29"), "ptype_known"] = False  # 30 of 60 min
    ev, st = run(df)
    assert len(ev) == 0 and st["prior_ptype_missing"] == 1


def test_unknown_precip_before_is_recorded_not_blocking():
    df = add_squall(base_frame(), "2022-01-15 14:00")
    df["is_unknown_precip"] = False
    df.loc[T("2022-01-15 13:20"):T("2022-01-15 13:30"), "is_unknown_precip"] = True
    ev, _ = run(df)
    assert len(ev) == 1 and ev.iloc[0].prior_unknown_precip


# --- data gaps and coverage ----------------------------------------------
def test_gap_before_onset_rejects():
    df = add_squall(base_frame(), "2022-01-15 14:00", drop_min=12)
    df.loc[T("2022-01-15 14:01"):T("2022-01-15 14:10"), "vis_mi"] = np.nan  # 10-min hole
    ev, st = run(df, LabelParams(max_fall_min=30))  # isolate the gap rule
    assert len(ev) == 0 and st["gap"] >= 1
    ev2, _ = run(df, LabelParams(max_gap_min=15, max_fall_min=30))
    assert len(ev2) == 1
    assert len(run(df)[0]) == 0


def test_gap_hiding_slow_fall_is_not_sudden():
    # audit case: 10 mi, then 25 missing minutes, then 0.3 mi
    df = base_frame()
    df["is_snow"] = True
    df.loc[T("2022-01-15 14:00"):T("2022-01-15 14:24"), "vis_mi"] = np.nan
    df.loc[T("2022-01-15 14:25"):, "vis_mi"] = 0.3
    df.loc[: T("2022-01-15 13:59"), "is_snow"] = False
    ev, st = run(df, LabelParams(max_fall_min=30))  # isolate the gap rule
    assert len(ev) == 0 and st["gap"] == 1
    assert len(run(df)[0]) == 0


def test_low_coverage_rejects():
    df = add_squall(base_frame(), "2022-01-15 14:00")
    df.loc[T("2022-01-15 14:30"):T("2022-01-15 15:30"), "ptype_known"] = False  # after onset
    ev, st = run(df)
    assert len(ev) == 0 and st["coverage"] == 1
    ev2, _ = run(df, LabelParams(min_coverage=0.5))
    assert len(ev2) == 1


def test_event_at_start_of_data_is_outside():
    df = add_squall(base_frame(start="2022-01-15 13:30"), "2022-01-15 14:00")
    ev, st = run(df)
    assert len(ev) == 0 and st["outside_data"] == 1


# --- signals --------------------------------------------------------------
def test_one_signal_is_other():
    ev, _ = run(add_squall(base_frame(), "2022-01-15 14:00", temp_drop=0, pres_jump=0, gust=32))
    assert ev.iloc[0].n_signals == 1 and ev.iloc[0].event_class == "other"


def test_gust_rise_counts_without_peak():
    df = add_squall(base_frame(sknt=5.0), "2022-01-15 14:00", temp_drop=2.5, pres_jump=0, gust=20.0)
    df.loc[: T("2022-01-15 13:59"), "gust_kt"] = 8.0       # gusts in the baseline too
    ev, _ = run(df)
    r = ev.iloc[0]
    assert r.gust_source == "gust" and r.gust_rise_kt == pytest.approx(12.0)
    assert r.n_signals == 2 and r.strict


def test_gust_rise_never_mixes_gust_and_mean_wind():
    df = add_squall(base_frame(sknt=5.0), "2022-01-15 14:00", temp_drop=2.5, pres_jump=0, gust=20.0)
    # no gusts in the baseline: rise must use sustained wind in BOTH windows
    ev, _ = run(df)
    r = ev.iloc[0]
    assert r.gust_source == "sknt" and r.gust_rise_kt == pytest.approx(0.0)
    assert r.n_signals == 1


# --- classes --------------------------------------------------------------
def test_lake_effect_when_post_onset_wind_from_lake():
    df = add_squall(base_frame(drct=270.0), "2022-01-15 14:00")
    ev, _ = run(df, lake_sector=[(250.0, 290.0)])
    assert ev.iloc[0].event_class == "lake_effect" and not ev.iloc[0].warning_eligible


def test_lake_uses_post_onset_wind_not_average_across_front():
    df = add_squall(base_frame(drct=200.0), "2022-01-15 14:00")
    df.loc[T("2022-01-15 14:08"):, "drct"] = 310.0          # wind shift at onset
    ev, _ = run(df, lake_sector=[(250.0, 280.0)])          # the 200/310 average (~255) is in here
    assert ev.iloc[0].event_class == "squall" and ev.iloc[0].lake_wind_fraction == 0


def test_full_circle_sector_matches_every_wind():
    assert in_sector(270, [(0.0, 360.0)]) and in_sector(0, [(0.0, 360.0)])
    df = add_squall(base_frame(drct=123.0), "2022-01-15 14:00")
    ev, _ = run(df, lake_sector=[(0.0, 360.0)])
    assert ev.iloc[0].event_class == "lake_effect"


def test_long_synoptic_snow():
    ev, _ = run(add_squall(base_frame(hours=10), "2022-01-15 13:00", low_min=300, snow_min=320))
    r = ev.iloc[0]
    assert r.event_class == "synoptic" and not r.recovered and not r.strict


def test_synoptic_spell_ignores_missing_minutes_and_single_bright_minute():
    df = add_squall(base_frame(hours=10), "2022-01-15 13:00", low_min=300, snow_min=320)
    df.loc[T("2022-01-15 15:00"), "vis_mi"] = 1.2            # one minute above 1 mi
    df.loc[T("2022-01-15 16:00"):T("2022-01-15 16:03"), "vis_mi"] = np.nan
    ev, _ = run(df)
    assert ev.iloc[0].low_vis_minutes > 180 and ev.iloc[0].synoptic


# --- declustering ---------------------------------------------------------
def test_declustering_keeps_first_within_3h():
    df = add_squall(base_frame(hours=10), "2022-01-15 14:00", snow_min=20)
    df = add_squall(df, "2022-01-15 15:40", temp_drop=0)
    ev, st = run(df)
    assert len(ev) == 1 and ev.iloc[0].onset == T("2022-01-15 14:08") and st["decluster"] >= 1
    ev2, _ = run(df, LabelParams(decluster_min=60))
    assert len(ev2) == 2   # proves the second squall is a valid event on its own


def test_in_sector_wraps_north():
    assert in_sector(355, [(340, 20)]) and in_sector(5, [(340, 20)])
    assert not in_sector(90, [(340, 20)]) and not in_sector(np.nan, [(340, 20)])


def test_params_digest_changes_with_threshold():
    assert LabelParams().digest() != LabelParams(lo_vis_mi=0.25).digest()
