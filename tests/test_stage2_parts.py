# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""SQW tagging, LAMP baseline, final lake rule, HRRR task list and the
end-to-end Stage 2 pipeline on made-up data."""
import json

import numpy as np
import pandas as pd
import pytest

from squallnet import config, dataset, lakefinal, lamp, pipeline, sqw

T = lambda s: pd.Timestamp(s, tz="UTC")


def square(lon0, lat0, h=0.2):
    return [[[lon0 - h, lat0 - h], [lon0 + h, lat0 - h], [lon0 + h, lat0 + h], [lon0 - h, lat0 + h],
             [lon0 - h, lat0 - h]]]


def test_sqw_tagging_inside_polygon_and_time():
    gj = {"features": [{"geometry": {"type": "Polygon", "coordinates": square(-80, 42)},
                        "properties": {"phenomena": "SQ", "significance": "W", "wfo": "CLE",
                                       "polygon_begin": "2022-01-15T13:50:00Z", "polygon_end": "2022-01-15T14:30:00Z"}},
                       {"geometry": {"type": "Polygon", "coordinates": square(-70, 42)},
                        "properties": {"phenomena": "WS", "significance": "W"}}]}
    w = sqw.parse_sbw_geojson(gj)
    assert len(w) == 1
    st = pd.DataFrame({"station": ["IN", "OUT"], "lat": [42.0, 43.0], "lon": [-80.0, -80.0]})
    cat = pd.DataFrame({"station": ["IN", "IN", "OUT"],
                        "onset": [T("2022-01-15 14:10"), T("2022-01-15 15:10"), T("2022-01-15 14:10")]})
    t = sqw.tag_events(cat, st, w)
    assert t["warned"].tolist() == [True, False, False]
    assert t.loc[0, "warning_lead_min"] == pytest.approx(20.0)


def test_lamp_uses_newest_available_run_only():
    txt = ("runtime,ftime,model,vis,typ,pos,station\n"
           "2022-01-15 12:00:00,2022-01-15 13:00:00,LAV,7,S,90,KERI\n"
           "2022-01-15 12:00:00,2022-01-15 14:00:00,LAV,4,S,90,KERI\n"
           "2022-01-15 12:00:00,2022-01-15 15:00:00,LAV,2,S,90,KERI\n"
           "2022-01-15 18:00:00,2022-01-15 19:00:00,LAV,1,S,90,KERI\n")
    lav = lamp.parse_mos_csv(txt)
    assert lamp.lamp_score(lav, "ERI", T("2022-01-15 14:05")) == -2.0   # 14z and 15z valid
    # 18z run is not out until 18:30, and the 12z run has nothing valid near 18z
    assert np.isnan(lamp.lamp_score(lav, "ERI", T("2022-01-15 18:05")))
    assert lamp.lamp_score(lav, "ERI", T("2022-01-15 18:35")) == -1.0   # now the 18z run counts
    assert np.isnan(lamp.lamp_score(lav, "ERI", T("2022-01-15 11:05")))


def test_final_lake_rule_needs_warm_lake_and_cold_850():
    cat = pd.DataFrame({"lake_effect": [True, True, True, False], "n_signals": 3, "recovered": True,
                        "synoptic": False, "onset_tmpc": -3.0, "event_class": "lake_effect", "strict": False})
    t850 = pd.Series([-15.0, -5.0, np.nan, -20.0])
    lake = pd.Series([2.0, 2.0, 2.0, 2.0])
    c = lakefinal.apply_final_rule(cat, t850, lake)
    assert c["lake_effect_final"].tolist() == [True, False, True, False]   # dT 17, 7, unknown, n/a
    assert c["strict"].tolist() == [False, True, False, True]
    assert c["lake_rule_unknown"].tolist() == [False, False, True, False]
    assert c["event_class"].tolist() == ["lake_effect", "squall", "lake_effect", "squall"]


def test_hrrr_tasks_cover_each_issue_with_its_usable_cycle():
    days = pd.DataFrame({"day": [T("2022-01-15")], "winter": 2021, "weight": 1.0, "event_day": True})
    t = pipeline.hrrr_tasks(days)
    assert len(t) == 24 * 4
    assert t["cycle"].min() == T("2022-01-14 23:00") and t["cycle"].max() == T("2022-01-15 22:00")
    assert set(t["fh"]) == {1, 2, 3, 4} and t["out"].str.startswith("hrrr_w2021_").all()


def test_pipeline_refuses_holdout_and_provisional_label():
    with pytest.raises(config.HoldoutAccessError):
        pipeline.make_day_sample(pd.DataFrame({"label_version": ["final-x"]}), [2024, 2025], 5, 0)
    with pytest.raises(config.HoldoutAccessError):
        pipeline.build_features(2025, pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), {}, pd.DataFrame())
    with pytest.raises(ValueError, match="FINAL"):
        pipeline.make_day_sample(pd.DataFrame({"label_version": ["abc"], "winter": 2021, "strict": True,
                                               "onset": [T("2022-01-15 14:00")]}), [2021], 5, 0)


def test_lake_tasks_and_final_flow():
    cat = pd.DataFrame({"station": ["ERI", "ERI", "PIT", "ERI"],
                        "onset": [T("2022-01-15 14:08"), T("2022-02-01 03:30"), T("2022-01-20 10:00"),
                                  T("2020-11-20 12:00")],
                        "lake_effect": [True, True, False, True], "n_signals": 3, "recovered": True,
                        "synoptic": False, "onset_tmpc": -3.0, "event_class": "lake_effect",
                        "strict": False, "label_version": "v1"})
    tasks = pipeline.lake_tasks(cat)
    assert len(tasks) == 2                                   # Nov 2020 has no HRRR v4; PIT not lake
    assert set(tasks["cycle"]) == {T("2022-01-15 12:00"), T("2022-02-01 02:00")}
    pts = pd.DataFrame({"station": ["ERI", "ERI"], "cycle": [T("2022-01-15 12:00"), T("2022-02-01 02:00")],
                        "TMP:850 mb": [273.15 - 15, 273.15 - 5]})
    temps = pd.DataFrame({"date": ["2022-01-15", "2022-02-01"], "lake": ["Lake Erie", "Lake Erie"],
                          "temp_c": [2.0, 1.0]})
    sec = pd.DataFrame({"station": ["ERI", "PIT"], "lake_sector": ["[[250, 290]]", "[]"],
                        "lakes": ['["Lake Erie"]', "[]"]})
    out = pipeline.lake_final(cat, pts, temps, sec)
    assert out["lake_effect_final"].tolist() == [True, False, False, True]   # dT 17 | 6 | n/a | unknown
    assert out["lake_rule_unknown"].tolist() == [False, False, False, True]
    assert out["strict"].tolist() == [False, True, True, False]
    assert out["label_version"].str.startswith("final-").all()


def test_build_features_end_to_end():
    from test_features import STATIONS, hrrr_points, metar_frame
    cat = pd.DataFrame({"station": ["AAA"], "drop_start": [T("2022-01-15 14:40")], "onset": [T("2022-01-15 14:50")],
                        "end": [T("2022-01-15 15:30")], "strict": [True], "winter": [2021]})
    days = pd.DataFrame({"day": [T("2022-01-15")], "winter": 2021, "weight": 3.0, "event_day": True})
    obs_by = {s: metar_frame(s, start="2022-01-14 20:00", hours=30, seed=k) for k, s in enumerate(STATIONS.station)}
    pts = hrrr_points(STATIONS.station, start="2022-01-14 20:00", hours=30)
    df = pipeline.build_features(2021, days, cat, STATIONS, obs_by, pts)
    assert len(df) == 24 * 3 - 1                         # 15:20 at AAA is inside the event
    r = df[(df.station == "AAA") & (df.issue == T("2022-01-15 14:20"))].iloc[0]
    assert r.y_60 == 1 and r.y_30 == 1 and r.weight == 3.0
    assert df["ssp_max_3h"].notna().all() and df["ssp_max_1h"].notna().all()