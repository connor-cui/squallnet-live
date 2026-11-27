# AI-assisted (Claude), 2026-11-27, see ai_log.md
"""Stage-2 lake-zone table and selection rule on made-up events."""
import numpy as np
import pandas as pd

from squallnet import lakezone


def test_zone_table_counts_and_pick():
    cand = pd.DataFrame({"station": list("ABCDEF"),
                         "verdict": ["squall", "squall", "not_squall", "squall", None, "not_squall"],
                         "vround": [1, 4, 4, 2, np.nan, 3]})
    fr = {50: pd.Series([0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
          100: pd.Series([0.0, 0.0, 0.6, 0.0, 0.0, 0.35])}
    t = lakezone.zone_table(cand, fr, cuts=(0.5, 0.3))
    r = t.set_index(["reach_km", "wind_cut"])
    assert r.loc[(50, 0.5), "strict"] == 6 and r.loc[(50, 0.5), "precision"] == 0.6
    assert r.loc[(100, 0.5), "strict"] == 5 and r.loc[(100, 0.5), "flagged_judged"] == 1
    assert r.loc[(100, 0.3), "strict"] == 4 and r.loc[(100, 0.3), "precision"] == 1.0
    assert r.loc[(100, 0.3), "round4"] == "1/1"
    # floor of 4 events: best is 1.0 at (100, 0.3); nothing else within 0.02
    assert tuple(lakezone.pick(t, min_strict=4)[["reach_km", "wind_cut"]]) == (100, 0.3)
    # with a loose tolerance the shortest reach and highest cut win
    assert tuple(lakezone.pick(t, min_strict=4, tol=0.5)[["reach_km", "wind_cut"]]) == (50, 0.5)


def test_lake_fraction_uses_station_sector():
    cand = pd.DataFrame({"station": ["A", "B"]})
    sec = pd.Series({"A": "[[250.0, 290.0]]", "B": "[]"})
    fr = lakezone.lake_fractions(cand, {0: np.array([260, 270, 300, 100]), 1: np.array([270])}, sec)
    assert fr[0] == 0.5 and fr[1] == 0.0
