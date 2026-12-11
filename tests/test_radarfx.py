# AI-assisted (Claude), 2026-12-10, see ai_log.md
"""Radar features on a made-up band moving at a known speed."""
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from squallnet import mrms, radarfx


def _band_crop(lon_center: float, width_km: float = 15.0, dbz: float = 35.0, lat_c: float = 43.0):
    lat, lon = mrms.crop_latlon()
    km_e = (lon[None, :] - lon_center) * 111.2 * np.cos(np.radians(lat_c))
    d = np.where(np.abs(km_e) <= width_km / 2, dbz, -99.0) * np.ones((lat.size, 1))
    d[(lat > 45.5) | (lat < 40.5), :] = -99.0                     # band 500 km long, N-S oriented
    return mrms.to_int8(d.astype(np.float32))


def test_int8_round_trip_and_codes():
    d = np.array([-999, -99, -10.5, 0, 23.5, 70], np.float32)
    back = mrms.to_dbz(mrms.to_int8(d))
    assert np.isnan(back[0]) and back[1] == -30.0
    assert back[2:].tolist() == [-10.5, 0, 23.5, 63.0]              # 70 clipped at 63 dBZ


def test_eastward_band_gives_motion_and_arrival_time():
    st = pd.DataFrame({"station": ["AAA"], "lat": [43.0], "lon": [-78.0]})
    g = radarfx.Grid(st)
    speed_kmh = 60.0                                                 # 1 km/min eastward
    deg_per_km = 1 / (111.2 * np.cos(np.radians(43.0)))
    lon_now = -78.0 - 50 * deg_per_km                                # band 50 km west of the station
    c0 = _band_crop(lon_now - 20 * deg_per_km)                       # 20 min earlier: 20 km further west
    c1 = _band_crop(lon_now)
    f = radarfx.features(c1, c0, g).iloc[0]
    assert f["radar_motion_ok"] == 1.0
    assert f["radar_speed"] == pytest.approx(speed_kmh, abs=15)       # coarse 4-km cells, 20 min
    assert abs(f["radar_v"]) < 0.25
    assert 35 <= f["radar_eta_min"] <= 65                             # arrives in about 50 min
    assert f["radar_up60_max"] >= 30 and f["radar_up15_max"] < 10
    # band spans 42.5-57.5 km west: nothing within 25 km, echo in the 25-50 and 50-100 km rings
    assert f["radar_ring0_25_max"] < 10 and f["radar_ring25_50_max"] >= 30
    assert f["radar_sec0_25_max"] < 10 and f["radar_sec50_100_max"] >= 30
    assert f["radar_cov10"] == 0.0


def test_missing_frames():
    st = pd.DataFrame({"station": ["AAA"], "lat": [43.0], "lon": [-78.0]})
    g = radarfx.Grid(st)
    assert radarfx.features(None, None, g).isna().all(axis=None)
    f = radarfx.features(_band_crop(-78.0, width_km=40.0), None, g).iloc[0]
    assert f["radar_cov10"] == 1.0 and np.isnan(f["radar_u"])


def test_pick_respects_latency():
    files = pd.DataFrame({"key": list("abc"), "time": pd.to_datetime(
        ["2022-01-15 12:17:30", "2022-01-15 12:18:10", "2022-01-15 12:19:50"], utc=True)})
    r = mrms.pick(files, pd.Timestamp("2022-01-15 12:20", tz="UTC"))
    assert r["key"] == "a"                                           # 12:18:10 is under 2 min before 12:20
    assert mrms.pick(files, pd.Timestamp("2022-01-15 12:50", tz="UTC")) is None
    assert mrms.key_time("x/MRMS_MergedReflectivityQCComposite_00.50_20220115-002034.grib2.gz") == \
        pd.Timestamp("2022-01-15 00:20:34", tz="UTC")


def test_round4_recipes_registered_and_hash_includes_radar():
    from squallnet import challenger
    assert set(challenger.ROUND4_FAMILY) <= set(challenger.CANDIDATES)
    df = pd.DataFrame({"station": ["A", "B"], "issue": pd.to_datetime(["2022-01-01", "2022-01-01"], utc=True),
                       "x": [1.0, 2.0]})
    base = challenger._frame_sha(df, extra=True)
    d2 = df.assign(**{c: 0.0 for c in radarfx.COLUMNS}); d2.attrs["radar_version"] = radarfx.VERSION
    assert challenger._frame_sha(d2, extra=False) == challenger._frame_sha(df, extra=False)   # v1 keys unchanged
    d3 = d2.copy(); d3["radar_cov10"] = 1.0; d3.attrs["radar_version"] = radarfx.VERSION
    assert challenger._frame_sha(d2, extra=True) != challenger._frame_sha(d3, extra=True) != base


def test_radar_lgbm_recipe_float32_and_column_subset(tmp_path, monkeypatch):
    """lgbm_radar fits on float32 inputs and oof_predictions copies only its _columns."""
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from test_challenger import _frames
    from squallnet import challenger, radarobj
    rng = np.random.default_rng(0)
    fr = {}
    for w, d in _frames(1500).items():
        for c in radarfx.COLUMNS + radarobj.COLUMNS:
            d[c] = rng.normal(size=len(d)).astype(np.float32)
        d["unused_wide_column"] = 1.0
        fr[w] = d
    fn = challenger.CANDIDATES["lgbm_radar"]
    assert "unused_wide_column" not in fn._columns and "radar_eta_min" in fn._columns
    seen = []
    def spy(tr, va, seed):
        seen.append(set(tr.columns))
        return fn(tr, va, seed)
    spy._columns = fn._columns
    o = challenger.oof_predictions("lgbm_radar", fr, (0,), fit_fn=spy, log=lambda *_: None)
    assert seen and all("unused_wide_column" not in s for s in seen)
    assert o[[f"p{h}" for h in (60, 180)]].notna().all().all()
