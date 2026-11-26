# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""HRRR index parsing, byte ranges, availability rule and decoding, using a
made-up index and a synthetic GRIB2 file (no network)."""
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from squallnet import hrrr

UTC = timezone.utc
IDX = """1:0:d=2022032814:REFC:entire atmosphere:1 hour fcst:
2:100:d=2022032814:RETOP:cloud top:1 hour fcst:
3:200:d=2022032814:VIS:surface:1 hour fcst:
4:300:d=2022032814:GUST:surface:1 hour fcst:
5:400:d=2022032814:TMP:850 mb:1 hour fcst:
6:500:d=2022032814:TMP:500 mb:1 hour fcst:
7:600:d=2022032814:TMP:2 m above ground:1 hour fcst:
8:700:d=2022032814:VGRD:10 m above ground:1 hour fcst:
"""


def test_parse_select_merge():
    recs = hrrr.parse_idx(IDX)
    assert recs[0].end == 99 and recs[-1].end is None
    sel = hrrr.select(recs)
    assert [r.key for r in sel] == ["REFC:entire atmosphere", "VIS:surface", "GUST:surface",
                                    "TMP:850 mb", "TMP:2 m above ground", "VGRD:10 m above ground"]
    assert hrrr.merge_ranges(sel) == [(0, 99), (200, 499), (600, None)]


def test_select_does_not_match_partial_level_names():
    recs = hrrr.parse_idx("1:0:d=x:TMP:8500 mb:f:\n2:10:d=x:TMP:850 mb:f:\n")
    assert [r.level for r in hrrr.select(recs)] == ["850 mb"]


def test_usable_cycle_never_looks_ahead():
    # issue at HH:20 with a 75-min margin -> cycle HH-1 (hard-coded expectation,
    # independent of the function under test)
    assert hrrr.usable_cycle(datetime(2022, 1, 15, 14, 20, tzinfo=UTC)) == datetime(2022, 1, 15, 13, tzinfo=UTC)
    assert hrrr.usable_cycle(datetime(2022, 1, 15, 14, 14, tzinfo=UTC)) == datetime(2022, 1, 15, 12, tzinfo=UTC)
    for minute in range(0, 60, 7):
        t = datetime(2022, 1, 15, 14, minute, tzinfo=UTC)
        c = hrrr.usable_cycle(t)
        assert (t - c).total_seconds() / 60 >= 75
    with pytest.raises(ValueError):
        hrrr.usable_cycle(datetime(2020, 12, 1, 12, tzinfo=UTC))
    assert not hrrr.has_v4_cycle(datetime(2020, 12, 2, 13, 0, tzinfo=UTC))
    assert hrrr.has_v4_cycle(datetime(2020, 12, 2, 13, 15, tzinfo=UTC))


def test_url():
    assert hrrr.sfc_url(datetime(2022, 1, 15, 13, tzinfo=UTC), 1).endswith("hrrr.20220115/conus/hrrr.t13z.wrfsfcf01.grib2")


AUDIT_IDX = __import__("pathlib").Path(r"D:\claude\research_downloads\audit2_squall\data_hrrr\sfc_t14_f01.idx")


@pytest.mark.skipif(not AUDIT_IDX.exists(), reason="audit sample .idx not on this machine")
def test_real_sfc_index_has_every_needed_field_except_hgt925():
    """Format check against a real wrfsfc .idx (audit sample, reference only)."""
    keys = {r.key for r in hrrr.select(hrrr.parse_idx(AUDIT_IDX.read_text()))}
    need = {"VIS:surface", "GUST:surface", "PRES:surface", "HGT:surface", "TMP:2 m above ground",
            "DPT:2 m above ground", "UGRD:10 m above ground", "VGRD:10 m above ground"}
    need |= {f"{v}:{p} mb" for v in ("TMP", "DPT", "UGRD", "VGRD") for p in (1000, 925, 850, 700)}
    need |= {f"HGT:{p} mb" for p in (1000, 850, 700)}
    assert need <= keys, need - keys
    assert "HGT:925 mb" not in keys      # why ingredients_frame estimates it


def test_earth_relative_rotation():
    u, v = hrrr.earth_relative(10.0, 0.0, -97.5)          # at the grid's central meridian: no change
    assert (u, v) == pytest.approx((10.0, 0.0))
    u, v = hrrr.earth_relative(10.0, 0.0, -70.0)
    assert np.hypot(u, v) == pytest.approx(10.0)
    ang = np.degrees(np.arctan2(-v, u))
    assert ang == pytest.approx(np.degrees(np.sin(np.radians(38.5)) * np.radians(27.5)), abs=1e-6)


class Resp:
    def __init__(self, text="", content=b""):
        self.text, self.content = text, content


class FakeClient:
    def __init__(self, idx, body):
        self.idx, self.body, self.ranges = idx, body, []

    def get(self, url, params=None, headers=None):
        if url.endswith(".idx"):
            return Resp(text=self.idx)
        s, e = headers["Range"][6:].split("-")
        self.ranges.append(headers["Range"])
        return Resp(content=self.body[int(s): (int(e) + 1 if e else None)])


def synthetic_grib(n_msgs=2):
    import eccodes
    out, offs = b"", []
    for k in range(n_msgs):
        gid = eccodes.codes_grib_new_from_samples("regular_ll_sfc_grib2")
        nx, ny = eccodes.codes_get(gid, "Ni"), eccodes.codes_get(gid, "Nj")
        vals = np.arange(nx * ny, dtype=float) + 1000 * k
        eccodes.codes_set_values(gid, vals)
        msg = eccodes.codes_get_message(gid)
        eccodes.codes_release(gid)
        offs.append(len(out))
        out += msg
    return out, offs


def test_fetch_and_decode_round_trip():
    body, offs = synthetic_grib(2)
    idx = f"1:{offs[0]}:d=x:VIS:surface:f:\n2:{offs[1]}:d=x:TMP:850 mb:f:\n"
    c = FakeClient(idx, body)
    grib, recs = hrrr.fetch_subset(c, "https://x/file.grib2")
    assert c.ranges == [f"bytes={offs[0]}-"]  # contiguous -> one request
    fields, lat, lon = hrrr.decode(grib, recs)
    assert set(fields) == {"VIS:surface", "TMP:850 mb"}
    assert fields["TMP:850 mb"].shape == lat.shape
    assert fields["TMP:850 mb"][0, 0] == pytest.approx(1000.0, abs=0.01)
    assert np.all(lon <= 180)
    j, i = hrrr.nearest_indices(lat, lon, [lat[3, 4] + 0.01], [lon[3, 4] - 0.01])[0]
    assert (j, i) == (3, 4)
    df = hrrr.extract(fields, [(j, i)], ["TST"], datetime(2022, 1, 15, 13, tzinfo=UTC), 1)
    assert df.loc[0, "VIS:surface"] == pytest.approx(fields["VIS:surface"][3, 4])


def base_row():
    return {
        "HGT:surface": 200.0, "PRES:surface": 98000.0,
        "TMP:2 m above ground": 271.0, "DPT:2 m above ground": 270.0,
        "UGRD:10 m above ground": -5.0, "VGRD:10 m above ground": 0.0,
        "HGT:1000 mb": 100.0, "TMP:1000 mb": 272.0, "DPT:1000 mb": 271.0, "UGRD:1000 mb": -6.0, "VGRD:1000 mb": 0.0,
        "TMP:925 mb": 266.0, "DPT:925 mb": 265.0, "UGRD:925 mb": -10.0, "VGRD:925 mb": 0.0,
        "HGT:850 mb": 1450.0, "TMP:850 mb": 261.0, "DPT:850 mb": 260.0, "UGRD:850 mb": -14.0, "VGRD:850 mb": 0.0,
        "HGT:700 mb": 2950.0, "TMP:700 mb": 250.0, "DPT:700 mb": 248.0, "UGRD:700 mb": -18.0, "VGRD:700 mb": 0.0,
        "VIS:surface": 1609.344, "GUST:surface": 15.0, "REFC:entire atmosphere": 30.0,
        "CSNOW:surface": 1.0, "PRATE:surface": 0.001, "grid_lon": -97.5}


def test_ingredients_without_hgt925_use_hypsometric_height():
    raw = pd.DataFrame([base_row()])                       # no HGT:925 mb, as in real wrfsfc
    with_z = pd.DataFrame([{**base_row(), "HGT:925 mb": 100.0 + 29.3 * 269.0 * np.log(1000 / 925)}])
    a, b = hrrr.ingredients_frame(raw).iloc[0], hrrr.ingredients_frame(with_z).iloc[0]
    assert a["wind_0_2km"] == pytest.approx(b["wind_0_2km"], rel=1e-3)
    assert a["rh_0_2km"] == pytest.approx(b["rh_0_2km"], rel=1e-3)
    # without the estimate the 925 level would be lost and the mean wind biased
    assert not np.isnan(a["wind_0_2km"])


def test_vectorized_matches_single_row_and_rotation_changes_direction():
    rows = pd.DataFrame([base_row(), {**base_row(), "grid_lon": -70.0}])
    f = hrrr.ingredients_frame(rows)
    assert f.loc[0, "wdir_0_2km"] == pytest.approx(90.0, abs=1e-6)     # u<0: from the east
    assert abs(f.loc[1, "wdir_0_2km"] - 90.0) == pytest.approx(17.12, abs=0.05)
    assert f.loc[0, "wind_0_2km"] == pytest.approx(f.loc[1, "wind_0_2km"])  # speed unaffected
    one = hrrr.point_ingredients(pd.Series(base_row()))
    assert one["ssp"] == pytest.approx(f.loc[0, "ssp"])


def test_point_ingredients_from_extracted_row():
    row = pd.Series({
        "HGT:surface": 200.0, "PRES:surface": 98000.0,
        "TMP:2 m above ground": 271.0, "DPT:2 m above ground": 270.0,
        "UGRD:10 m above ground": -5.0, "VGRD:10 m above ground": 0.0,
        "HGT:1000 mb": 100.0, "TMP:1000 mb": 272.0, "DPT:1000 mb": 271.0, "UGRD:1000 mb": -6.0, "VGRD:1000 mb": 0.0,
        "HGT:925 mb": 750.0, "TMP:925 mb": 266.0, "DPT:925 mb": 265.0, "UGRD:925 mb": -10.0, "VGRD:925 mb": 0.0,
        "HGT:850 mb": 1450.0, "TMP:850 mb": 261.0, "DPT:850 mb": 260.0, "UGRD:850 mb": -14.0, "VGRD:850 mb": 0.0,
        "HGT:700 mb": 2950.0, "TMP:700 mb": 250.0, "DPT:700 mb": 248.0, "UGRD:700 mb": -18.0, "VGRD:700 mb": 0.0,
        "VIS:surface": 1609.344, "GUST:surface": 15.0, "REFC:entire atmosphere": 30.0,
        "CSNOW:surface": 1.0, "PRATE:surface": 0.001})
    ing = hrrr.point_ingredients(row)
    assert ing["hrrr_vis_mi"] == pytest.approx(1.0)
    assert ing["t850_c"] == pytest.approx(261 - 273.15)
    assert ing["wdir_0_2km"] == pytest.approx(90.0)  # u<0: wind from the east
    assert ing["rh_0_2km"] > 85 and ing["ssp"] > 0


def test_runner_writes_resumes_and_logs_failures(tmp_path):
    from squallnet.hrrr_runner import run_tasks
    body, offs = synthetic_grib(2)
    idx = f"1:{offs[0]}:d=x:TMP:850 mb:f:\n2:{offs[1]}:d=x:VIS:surface:f:\n"

    class C:
        def get(self, url, params=None, headers=None):
            if "f03" in url:
                raise RuntimeError("404")
            if url.endswith(".idx"):
                return Resp(text=idx)
            s, e = headers["Range"][6:].split("-")
            return Resp(content=body[int(s):(int(e) + 1 if e else None)])

    cyc = pd.Timestamp("2022-01-15 13:00", tz="UTC")
    tasks = pd.DataFrame({"cycle": [cyc] * 3, "fh": [1, 2, 3],
                          "url": [f"https://x/hrrr.t13z.wrfsfcf0{k}.grib2" for k in (1, 2, 3)],
                          "out": [f"hrrr_w2021_2022011513_f0{k}.parquet" for k in (1, 2, 3)]})
    st = pd.DataFrame({"station": ["P1"], "lat": [40.0], "lon": [-100.0]})
    r = run_tasks(tasks, st, tmp_path, workers=2, client_factory=C)
    assert r["done"] == 2 and r["failed"] == 1 and r["left"] == 1
    df = pd.read_parquet(tmp_path / "hrrr_w2021_2022011513_f01.parquet")
    assert {"station", "cycle", "fh", "valid", "grid_lat", "grid_lon", "TMP:850 mb"} <= set(df.columns)
    r2 = run_tasks(tasks.iloc[:2], st, tmp_path, workers=2, client_factory=C)
    assert r2["done"] == 0 and r2["left"] == 0                       # resumes: nothing redone