# AI-assisted (Claude), 2026-11-26, see ai_log.md
"""Tests for the fixes from the Stage-1b audit (made-up inputs only)."""
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from squallnet import download, glsea, handcheck, hrrr, lamp, live, panels
from test_hrrr import Resp, synthetic_grib

UTC = timezone.utc
T = lambda s: pd.Timestamp(s, tz="UTC")


# ---- HRRR runner and memory-light extraction ---------------------------------
def _grib_client(missing=("f01",)):
    body, offs = synthetic_grib(2)
    idx = f"1:{offs[0]}:d=x:TMP:850 mb:f:\n2:{offs[1]}:d=x:VIS:surface:f:\n"

    class C:
        def get(self, url, params=None, headers=None):
            if any(m in url for m in missing):
                raise RuntimeError("404 not on AWS")
            if url.endswith(".idx"):
                return Resp(text=idx)
            s, e = headers["Range"][6:].split("-")
            return Resp(content=body[int(s):(int(e) + 1 if e else None)])
    return C, body, idx


def test_runner_survives_missing_first_file_and_caches_grid(tmp_path):
    from squallnet.hrrr_runner import run_tasks
    C, _, _ = _grib_client(missing=("f01",))
    cyc = pd.Timestamp("2022-01-15 13:00", tz="UTC")
    tasks = pd.DataFrame({"cycle": [cyc] * 3, "fh": [1, 2, 3],
                          "url": [f"https://x/hrrr.t13z.wrfsfcf0{k}.grib2" for k in (1, 2, 3)],
                          "out": [f"hrrr_w2021_2022011513_f0{k}.parquet" for k in (1, 2, 3)]})
    st = pd.DataFrame({"station": ["P1"], "lat": [40.0], "lon": [-100.0]})
    r = run_tasks(tasks, st, tmp_path, workers=1, client_factory=C)
    assert r["done"] == 2 and r["failed"] == 1 and (tmp_path / "grid.npz").exists()
    r2 = run_tasks(tasks, st, tmp_path, workers=1, client_factory=C)   # rerun: grid from cache
    assert r2["done"] == 0 and r2["failed"] == 1


def test_extract_points_matches_full_decode():
    C, body, idx = _grib_client(missing=())
    recs = hrrr.parse_idx(idx)
    fields, lat, lon = hrrr.decode(body, recs)
    pts = [(3, 4), (0, 0), (10, 7)]
    full = hrrr.extract(fields, pts, ["A", "B", "C"], datetime(2022, 1, 15, 13, tzinfo=UTC), 1, lat, lon)
    light = hrrr.extract_points(body, recs, pts, ["A", "B", "C"], datetime(2022, 1, 15, 13, tzinfo=UTC), 1, lat, lon)
    pd.testing.assert_frame_equal(full[light.columns], light, check_dtype=False)


# ---- blind hand checks ------------------------------------------------------
def _queues():
    g1 = pd.DataFrame({"queue_order": [1, 2, 3], "station": ["A", "B", "C"],
                       "onset": ["2022-01-01T10:00:00+00:00", "2022-01-02T10:00:00+00:00", "2022-01-03T10:00:00+00:00"],
                       "event_class": "squall", "label_version": "v1", "sample_seed": 1})
    side = pd.DataFrame({"queue_order": [1, 2], "group": ["near_signals", "near_recovery"], "station": ["D", "E"],
                         "onset": ["2022-02-01T10:00:00+00:00", "2022-02-02T10:00:00+00:00"],
                         "event_class": "other", "label_version": "v1", "sample_seed": 1})
    return g1, side


def test_blind_queue_hides_source_and_keeps_g1_separate(tmp_path):
    g1, side = _queues()
    b = handcheck.make_blind(g1, side, seed=5)
    assert len(b) == 5 and b["blind_id"].tolist() == ["B001", "B002", "B003", "B004", "B005"]
    vp = tmp_path / "v.csv"
    for bid in b["blind_id"]:
        handcheck.record_blind_verdict(b, vp, bid, "squall")
    res = handcheck.blind_results(b, pd.read_csv(vp), g1_n=50)
    assert res["g1"]["judged"] == 3 and res["g1"]["precision"] == 1.0
    assert res["near_signals"]["judged"] == 1 and res["near_recovery"]["judged"] == 1


def test_blind_verdicts_in_order_and_never_twice(tmp_path):
    g1, side = _queues()
    b = handcheck.make_blind(g1, side, seed=5)
    vp = tmp_path / "v.csv"
    with pytest.raises(ValueError, match="judge in order"):
        handcheck.record_blind_verdict(b, vp, "B002", "squall")
    handcheck.record_blind_verdict(b, vp, "B001", "not_squall", "broad shield")
    with pytest.raises(ValueError, match="already judged"):
        handcheck.record_blind_verdict(b, vp, "B001", "squall")


def test_precision_merges_on_event_not_position():
    g1, _ = _queues()
    h = pd.DataFrame({"queue_order": [1, 1], "station": ["A", "Z"], "onset": [g1.onset[0], "2023-01-01T00:00:00+00:00"],
                      "event_class": "squall", "label_version": "v1", "verdict": ["squall", "not_squall"],
                      "note": "", "checked_at_utc": ""})
    p = handcheck.precision_first(h, g1, "v1", 50)
    assert p["judged"] == 1 and p["true_squalls"] == 1          # the other row is a different event


def test_radar_links_show_no_warning_polygons():
    links = handcheck.radar_links(T("2022-01-15 12:00"), offsets_min=(0,), lat=42.0, lon=-80.0)
    assert "sbw" not in links[0]


def test_blind_panels_use_only_the_blind_id(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(panels, "fetch_frames", lambda *a, **k: [b""] * 5)
    monkeypatch.setattr(panels, "station_traces", lambda *a, **k: pd.DataFrame())
    monkeypatch.setattr(panels.visibility.VisCalibration, "load", classmethod(lambda cls, p: None))
    monkeypatch.setattr(panels, "make_panel", lambda ev, la, lo, fr, tr, out, title=None: seen.update(title=title, out=out))
    ev = pd.DataFrame({"blind_id": ["B007"], "station": ["AAA"], "onset": ["2022-01-15T12:00:00+00:00"],
                       "event_class": ["squall"], "n_signals": [3], "min_vis_mi": [0.2]})
    st = pd.DataFrame({"station": ["AAA"], "lat": [42.0], "lon": [-80.0]})
    panels.build_panels(ev, st, tmp_path, client=None)
    # 2026-11-26: the title also gives the station's location (not label information).
    assert seen["title"].startswith("Event B007") and Path(seen["out"]).name == "B007.png"
    for leak in ("AAA", "squall", "signal", "0.2", "2022"):
        assert leak not in seen["title"]


# ---- live METAR cap, live-month refresh ---------------------------------------
def test_metar_chunk_splits_when_reply_hits_the_cap():
    calls = []

    class C:
        def get(self, url, params=None, **kw):
            ids = params["ids"].split(",")
            calls.append(len(ids))
            n = 100 * len(ids)                       # 100 reports per station
            items = [{"icaoId": ids[0], "obsTime": 1642255500 + k} for k in range(min(n, 400))]
            return type("R", (), {"status_code": 200, "text": "x", "json": lambda self: items})()
    out = live._metar_chunk(C(), [f"K{i:03d}" for i in range(8)])
    # 8 stations -> 800 reports hits the cap; halves of 4 still hit it (400); quarters of 2 don't
    assert calls == [8, 4, 2, 2, 4, 2, 2] and len(out) == 800


def test_live_month_refreshed_until_fetched_after_month_end(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(download, "raw_dir_for", lambda w: tmp_path)

    def fake(client, s, ms, d, refresh=False, **kw):   # **kw: now= (2026-12-08)
        calls.append((f"{ms:%Y-%m}", refresh))
        return None
    monkeypatch.setattr(download, "download_station_month", fake)
    pd.DataFrame({"fetched_utc": ["2026-11-20T00:00:00+00:00", "2026-12-20T00:00:00+00:00"],
                  "station": ["AAA", "AAA"], "month": ["2026-11", "2026-11"], "bytes": 1, "rows": 1,
                  "url": ""}).to_csv(tmp_path / "fetch_log.csv", index=False)
    download.download_onemin(["AAA"], [2026], client=object(), now=datetime(2026, 12, 22, tzinfo=UTC))
    assert ("2026-11", False) in calls                # fetched Dec 20 >= Dec 1 + 7 days: complete
    pd.DataFrame({"fetched_utc": ["2026-11-20T00:00:00+00:00"], "station": ["AAA"], "month": ["2026-11"],
                  "bytes": 1, "rows": 1, "url": ""}).to_csv(tmp_path / "fetch_log.csv", index=False)
    calls.clear()
    download.download_onemin(["AAA"], [2026], client=object(), now=datetime(2027, 1, 30, tzinfo=UTC))
    assert ("2026-11", True) in calls                 # only fetched mid-month: fetch again


# ---- GLSEA and LAMP ---------------------------------------------------------
def test_glsea_sentinels_become_missing():
    df = glsea.parse_glsea_dat("2025 355  3.1  -99.0  3.9  999.0  4.8  0.8\n")
    v = df.set_index("lake")["temp_c"]
    assert np.isnan(v["Lake Michigan"]) and np.isnan(v["Lake Erie"]) and v["Lake Superior"] == 3.1


def test_lamp_columns_aligned_without_leading_space():
    txt = ("KBUF   BUFFALO               GFS LAMP 1330 UTC   6/06/2023\n"
           "HR   01 02 03\n"
           "VIS   7999  3\n")
    v = lamp.parse_lavtxt(txt)["vis"].tolist()
    assert v[0] == 7 and pd.isna(v[1]) and v[2] == 3
