# AI-assisted (Claude), 2026-11-27, see ai_log.md
"""Lake surface temperature from HRRR lake points (made-up inputs only)."""
import numpy as np
import pandas as pd

from squallnet import hrrr, lakes, pipeline
from test_audit_1b_fixes import _grib_client

T = lambda s: pd.Timestamp(s, tz="UTC")


def _square(name, lon0, lat0, size):
    ring = np.array([[lon0, lat0], [lon0 + size, lat0], [lon0 + size, lat0 + size], [lon0, lat0 + size]])
    return (name, [ring])


def test_lake_points_inside_each_lake():
    polys = [_square("Lake Erie", -81.0, 42.0, 1.0), _square("Lake Ontario", -78.0, 43.5, 0.5)]
    p = lakes.lake_points(polys, spacing_km=20.0)
    assert set(p["lake"]) == {"Lake Erie", "Lake Ontario"}
    assert p["station"].is_unique and p["station"].str.startswith("LK_").all()
    e = p[p["lake"] == "Lake Erie"]
    assert e["lat"].between(42.0, 43.0).all() and e["lon"].between(-81.0, -80.0).all()
    assert 20 <= len(e) <= 40           # ~111 km x 82 km at 20 km spacing
    assert len(p[p["lake"] == "Lake Ontario"]) < len(e)


def test_lake_temps_from_hrrr_land_ice_and_fh():
    lp = pd.DataFrame({"station": [f"LK_ERI_00{k}" for k in range(4)], "lat": 42.5, "lon": -80.5,
                       "lake": "Lake Erie"})
    c1, c2 = T("2022-01-15 12:00"), T("2022-01-16 12:00")
    rows = pd.DataFrame({"station": ["LK_ERI_000", "LK_ERI_001", "LK_ERI_002", "LK_ERI_003", "ERI", "LK_ERI_000",
                                     "LK_ERI_000", "LK_ERI_001", "LK_ERI_002", "LK_ERI_003"],
                         "cycle": [c1] * 6 + [c2] * 4, "fh": [1, 1, 1, 1, 1, 2, 1, 1, 1, 1],
                         "TMP:surface": [277.15, 260.0, 300.0, 262.0, 250.0, 290.0, 276.15, 275.15, 300.0, 274.15],
                         "LAND:surface": [0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0],
                         "ICEC:surface": [0.0, 0.9, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]})
    land = pipeline.static_land_points(rows, lp)
    assert land == ["LK_ERI_002"]              # 003 is "land" only on the icy day: ice, not land
    out = pipeline.lake_temps_from_hrrr(rows, lp, land).set_index("date")
    d1 = out.loc["2022-01-15"]
    # 4 C water, ICEC ice (0 C), LAND=1 ice (0 C); fixed land, the station and fh 2 left out
    assert abs(d1["temp_c"] - 4 / 3) < 1e-3 and abs(d1["ice_frac"] - 2 / 3) < 1e-9 and d1["n_points"] == 3
    d2 = out.loc["2022-01-16"]
    assert abs(d2["temp_c"] - 2.0) < 1e-9 and d2["ice_frac"] == 0 and d2["n_points"] == 3


def test_lake_final_uses_previous_day_after_midnight():
    cat = pd.DataFrame({"station": ["ERI"], "onset": [T("2022-01-16 00:30")], "lake_effect": [True],
                        "n_signals": 3, "recovered": True, "synoptic": False, "onset_tmpc": -3.0,
                        "event_class": "lake_effect", "strict": False, "label_version": "v1"})
    cyc = pd.Timestamp(hrrr.usable_cycle(T("2022-01-16 00:30").to_pydatetime()))
    assert cyc.date() == pd.Timestamp("2022-01-15").date()
    pts = pd.DataFrame({"station": ["ERI"], "cycle": [cyc], "TMP:850 mb": [273.15 - 15]})
    temps = pd.DataFrame({"date": ["2022-01-15"], "lake": ["Lake Erie"], "temp_c": [2.0]})
    sec = pd.DataFrame({"station": ["ERI"], "lake_sector": ["[[250, 290]]"], "lakes": ['["Lake Erie"]']})
    out = pipeline.lake_final(cat, pts, temps, sec)
    assert not out["lake_rule_unknown"].iloc[0] and out["lake_effect_final"].iloc[0]
    assert abs(out["lake_minus_850_c"].iloc[0] - 17.0) < 1e-6


def test_runner_fetches_only_the_wanted_fields(tmp_path):
    from squallnet.hrrr_runner import run_tasks
    C, _, _ = _grib_client(missing=())
    cyc = T("2022-01-15 13:00")
    tasks = pd.DataFrame({"cycle": [cyc], "fh": [1], "url": ["https://x/hrrr.t13z.wrfsfcf01.grib2"],
                          "out": ["lake_2022011513_f01.parquet"]})
    st = pd.DataFrame({"station": ["P1"], "lat": [40.0], "lon": [-100.0]})
    r = run_tasks(tasks, st, tmp_path, workers=1, client_factory=C, wanted=[r":TMP:850 mb:"])
    assert r["done"] == 1
    df = pd.read_parquet(tmp_path / "lake_2022011513_f01.parquet")
    assert "TMP:850 mb" in df and "VIS:surface" not in df
