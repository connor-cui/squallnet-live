# AI-assisted (Claude), 2026-11-26, see ai_log.md
"""Label revision after the first G1 hand checks: shorter synoptic limit and
the warm-onset rule (results/g1_report.md)."""
import numpy as np
import pandas as pd

from squallnet import label, lakefinal
from synth import add_squall, base_frame


def _one(df, p=label.LabelParams()):
    ev = label.label_station(df, "TST", p)
    assert len(ev) == 1
    return ev.iloc[0]


def test_short_squall_is_strict():
    ev = _one(add_squall(base_frame(hours=6), "2022-01-15 14:00", low_min=20))
    assert ev.strict and ev.event_class == "squall" and not ev.warm


def test_low_spell_over_60_min_is_synoptic():
    ev = _one(add_squall(base_frame(hours=6), "2022-01-15 14:00", low_min=75))
    assert ev.low_vis_minutes > 60
    assert ev.synoptic and not ev.strict and ev.event_class == "synoptic"


def test_warm_onset_is_not_strict():
    ev = _one(add_squall(base_frame(hours=6, tmpc=6.0), "2022-01-15 14:00"))
    assert ev.onset_tmpc > 2.0 and ev.warm and not ev.strict and ev.event_class == "warm"


def test_onset_at_cutoff_is_not_warm():
    # Temperature at onset is +2.0 C before the drop starts cooling it.
    ev = _one(add_squall(base_frame(hours=6, tmpc=2.0), "2022-01-15 14:00", temp_drop=0.0,
                         pres_jump=0.9, gust=32.0))
    assert ev.onset_tmpc <= 2.0 and not ev.warm and ev.strict


def test_missing_onset_temperature_counts_as_warm():
    df = add_squall(base_frame(hours=6), "2022-01-15 14:00")
    df.loc["2022-01-15 13:30":"2022-01-15 14:30", "tmpc"] = np.nan
    ev = _one(df)
    assert np.isnan(ev.onset_tmpc) and ev.warm and not ev.strict


def test_final_lake_rule_keeps_warm_out_of_strict():
    cat = pd.DataFrame({"n_signals": [3, 3, 3], "recovered": [True] * 3, "synoptic": [False] * 3,
                        "lake_effect": [False] * 3, "onset_tmpc": [-2.0, 3.5, np.nan]})
    out = lakefinal.apply_final_rule(cat, pd.Series([np.nan] * 3), pd.Series([np.nan] * 3))
    assert out["strict"].tolist() == [True, False, False]
    assert out["event_class"].tolist() == ["squall", "warm", "warm"]


def test_slow_fall_is_rejected_as_slow_fall():
    # Visibility takes 20 min to fall from 10 to 0.25 mi, and snow starts only
    # halfway down (so the prior-snow rule can't be what rejects it; audit case).
    df = add_squall(base_frame(hours=6), "2022-01-15 14:00", drop_min=20, snow=False)
    df.loc["2022-01-15 14:10":"2022-01-15 15:00", "is_snow"] = True
    cands = label.find_onsets(df, label.LabelParams())
    assert len(cands) == 1 and (cands[0][1] - cands[0][0]) > pd.Timedelta(minutes=10)
    stats = __import__("collections").Counter()
    # the default limit became 30 min on 2026-11-27 (radar label); test the mechanism at 10
    assert label.label_station(df, "TST", label.LabelParams(max_fall_min=10), stats=stats).empty
    assert stats["slow_fall"] == 1 and stats["prior_snow"] == 0
    # with the rule switched off it would have been a strict event
    ev = label.label_station(df, "TST", label.LabelParams(max_fall_min=30))
    assert len(ev) == 1 and ev.iloc[0].strict


def test_fall_time_measured_from_top_of_fall():
    df = add_squall(base_frame(hours=6), "2022-01-15 14:00", drop_min=8)
    ev = _one(df)
    assert (ev.onset - ev.drop_start) <= pd.Timedelta(minutes=10)


def test_missing_minutes_do_not_lengthen_low_spell():
    # 5-min drop, 36 low minutes, a 30-min hole, then clear (audit case)
    df = add_squall(base_frame(hours=6), "2022-01-15 14:00", drop_min=5, low_min=36)
    df.loc["2022-01-15 14:42":"2022-01-15 15:11", "vis_mi"] = np.nan
    df.loc["2022-01-15 15:12":, "vis_mi"] = 10.0
    ev = _one(df)
    assert ev.low_vis_minutes <= 45 and not ev.synoptic


def test_fall_within_10_min_is_an_onset():
    ev = _one(add_squall(base_frame(hours=6), "2022-01-15 14:00", drop_min=8))
    assert ev.strict


def test_label_version_covers_parsing_code(monkeypatch):
    # Stage-1 audit: a change to 1-minute parsing (e.g. SNOW_CODES) must change the version
    import inspect
    from squallnet import asos1min, catalog
    before = catalog.label_version(label.LabelParams())
    real = inspect.getsource
    monkeypatch.setattr(catalog.inspect, "getsource",
                        lambda o: real(o) + ("# edited" if o is asos1min else ""))
    assert catalog.label_version(label.LabelParams()) != before


# AI-assisted (Claude), 2026-11-27, see ai_log.md
def test_high_confidence_subset_targets():
    import pandas as pd
    from squallnet import dataset
    on = pd.to_datetime(["2022-01-01 12:00", "2022-01-01 18:00", "2022-01-01 20:00"], utc=True)
    cat = pd.DataFrame({"station": "A", "onset": on, "strict": [True, True, False],
                        "drop_start": on - pd.to_timedelta([5, 25, 3], unit="min")})
    assert list(dataset.fast_fall(cat)) == [True, False, True]
    iss = pd.DataFrame({"station": "A", "issue": pd.to_datetime(
        ["2022-01-01 11:30", "2022-01-01 17:30", "2022-01-01 19:30", "2022-01-01 08:00"], utc=True)})
    out = dataset.subset_targets(iss, cat, horizons=(60, 600))
    assert list(out["yhc_60"]) == [1, 0, 0, 0]          # fast event within 60 min
    assert list(out["mhc_60"]) == [False, True, False, False]   # slow event masked; non-strict ignored
    assert list(out["yhc_600"]) == [1, 0, 0, 1]
    assert list(out["mhc_600"]) == [False, True, False, False]  # 08:00 sees the fast one first -> positive
