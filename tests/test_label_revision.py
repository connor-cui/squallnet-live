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


def test_low_spell_over_30_min_is_synoptic():
    ev = _one(add_squall(base_frame(hours=6), "2022-01-15 14:00", low_min=45))
    assert ev.low_vis_minutes > 30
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
