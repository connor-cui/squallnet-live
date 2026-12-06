# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Dress rehearsal: every CLI step in README order on a complete MADE-UP
project in a temp folder (no network; fake files stand in for IEM, Colab and
the live feeds). Slow, so it runs only with:  $env:REHEARSAL = "1"
"""
import gzip
import zlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from squallnet import asos1min, cli, config, download, live, pipeline, visibility
from synth import add_squall, base_frame

pytestmark = pytest.mark.skipif(os.environ.get("REHEARSAL") != "1", reason="set REHEARSAL=1 to run")
UTC = timezone.utc
T = lambda s: pd.Timestamp(s, tz="UTC")
STATIONS = pd.DataFrame({"station": ["AAA", "BBB", "CCC", "DDD"], "lat": [42.0, 42.0, 43.0, 41.5],
                         "lon": [-80.0, -81.0, -79.0, -80.5], "state": "PA", "covers_study": True})
CAL = visibility.VisCalibration(a_day=0.5, b_day=1.0, a_night=0.5, b_night=1.0)


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    for name, rel in [("DATA", "data"), ("RAW_1MIN", "data/raw/asos_1min"), ("RAW_HRRR", "data/raw/hrrr_points"),
                      ("PROCESSED", "data/processed"), ("HOLDOUT", "data/holdout_2025_26"), ("MODELS", "models"),
                      ("FROZEN", "models/frozen"), ("RESULTS", "results"), ("LIVE_LOG", "live/log")]:
        p = root / rel
        p.mkdir(parents=True, exist_ok=True)
        monkeypatch.setattr(config, name, p)
    monkeypatch.setattr(asos1min, "VIS_CAL_PATH", root / "data/processed/vis_calibration.json")
    monkeypatch.setattr(pipeline, "METAR_DIR", root / "data/raw/metar")
    return root


def squall_times(winter, station, n=4, seed=0):
    # stable across processes (str hash is salted per process); 2026-12-06
    rng = np.random.default_rng(zlib.crc32(f"{winter}-{station}".encode()) + seed)
    month = pd.Timestamp(f"{winter + 1}-01-01", tz="UTC") if winter != 2026 else pd.Timestamp("2026-12-01", tz="UTC")
    lo = 16 if winter == 2026 else 2          # live winter: after the Dec 15 freeze
    days = sorted(rng.choice(np.arange(lo, 27), size=n, replace=False))
    # onsets at any minute (2026-12-06): on the hour they were always 40 min after an HH:20 issue,
    # so the 30-min horizon had no positives and Platt calibration could not fit
    return month, [month + pd.Timedelta(days=int(d), hours=int(rng.integers(4, 18)),
                                        minutes=int(rng.integers(0, 60))) for d in days]


def write_onemin(winter, raw_dir):
    events = {}
    for s in STATIONS.station:
        month, times = squall_times(winter, s)
        df = base_frame(hours=24 * 31, start=str(month.tz_convert(None)),
                        drct=270.0 if s == "AAA" else 300.0)
        for t in times:
            df = add_squall(df, str(t.tz_convert(None)))
        events[s] = times
        lines = [[s, "T", t.strftime("%Y-%m-%d %H:%M"), round(r.tmpc * 9 / 5 + 32, 2), 10, r.sknt, r.drct,
                  "M" if np.isnan(r.gust_kt) else r.gust_kt, round(0.5 / r.vis_mi, 6), "D",
                  "S" if r.is_snow else "NP", round(r.pres_hpa / 33.8639, 4)]
                 for t, r in df.iterrows()]
        p = asos1min.cache_path(raw_dir, s, month.to_pydatetime())
        p.parent.mkdir(parents=True, exist_ok=True)
        head = "station,station_name,valid(UTC),tmpf,dwpf,sknt,drct,gust_sknt,vis1_coeff,vis1_nd,ptype,pres1\n"
        with gzip.open(p, "wt") as f:
            f.write(head + "\n".join(",".join(map(str, l)) for l in lines) + "\n")
    return events


def write_metars(winter, events, out_dir):
    """Hourly METARs at :54; snow and low visibility in the hour of each squall."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for s in STATIONS.station:
        month, _ = squall_times(winter, s)
        idx = pd.date_range(month - pd.Timedelta(hours=6), month + pd.Timedelta(days=31), freq="h") + pd.Timedelta(minutes=54)
        rows = []
        for t in idx:
            near = any(pd.Timedelta(0) <= t - e <= pd.Timedelta(minutes=70) for e in events[s])
            up = any(pd.Timedelta(minutes=-90) <= t - e < pd.Timedelta(0) for es in events.values() for e in es)
            rows.append([s, t.strftime("%Y-%m-%d %H:%M"), 22 if near else 26, 18, 25 if near else 10,
                         300, 35 if near else "M", 0.5 if near else (6 if up else 10),
                         29.95 if near else 29.90, "+SN" if near else ("-SN" if up else "M")])
        txt = "station,valid,tmpf,dwpf,sknt,drct,gust,vsby,alti,wxcodes\n" + \
            "\n".join(",".join(map(str, r)) for r in rows) + "\n"
        with gzip.open(out_dir / f"{s}_{winter}.csv.gz", "wt") as f:
            f.write(txt)


def fake_hrrr_rows(cycles_fh, events_all, lake_cold=False):
    """Raw extracted HRRR rows like the Colab notebook writes (no HGT:925 mb)."""
    rows = []
    for c, fh in cycles_fh:
        v = c + pd.Timedelta(hours=fh)
        for s, la, lo in zip(STATIONS.station, STATIONS.lat, STATIONS.lon):
            near = any(abs((v - e).total_seconds()) <= 2 * 3600 for e in events_all.get(s, []))
            rh_td = 0.5 if near else 6.0
            row = {"station": s, "cycle": c, "fh": fh, "valid": v, "grid_lat": la, "grid_lon": lo,
                   "HGT:surface": 200.0, "PRES:surface": 98500.0,
                   "TMP:2 m above ground": 270.0, "DPT:2 m above ground": 270.0 - rh_td,
                   "UGRD:10 m above ground": 6.0, "VGRD:10 m above ground": -2.0,
                   "VIS:surface": 2000.0 if near else 16000.0, "GUST:surface": 15.0,
                   "REFC:entire atmosphere": 35.0 if near else 5.0, "CSNOW:surface": 1.0, "PRATE:surface": 0.0}
            # neighbourhood columns the extraction has written since 2026-11-27 (without them every
            # complete-case comparison drops all rows); added to the fake world 2026-12-06
            for r_km in (10, 25):
                row[f"VIS:surface:nmin{r_km}"] = (1500.0 if near else 15000.0)
                row[f"REFC:entire atmosphere:nmax{r_km}"] = 40.0 if near else 8.0
                row[f"CSNOW:surface:nmax{r_km}"] = 1.0
            for p, z, tk in ((1000, 120, 271.0), (925, None, 266.0), (850, 1470, 258.0 if not lake_cold else 250.0),
                             (700, 2980, 248.0)):
                row[f"TMP:{p} mb"] = tk - (3 if near else 0)
                row[f"DPT:{p} mb"] = tk - (3 if near else 0) - rh_td
                row[f"UGRD:{p} mb"] = 10.0 + p / 100
                row[f"VGRD:{p} mb"] = -3.0
                if z is not None:
                    row[f"HGT:{p} mb"] = float(z)
            rows.append(row)
    return pd.DataFrame(rows)


def run(*argv):
    cli.main(list(argv))


def fake_radar(monkeypatch, tmp):
    """Radar-label step without network: every needed crop gets a narrow echo
    blob at the station (passes the radar rule)."""
    from squallnet import radar
    monkeypatch.setattr(radar, "CROP_DIR", tmp / "radar_crops")

    def fetch(client, need, root=None, missing_log=None):
        for t, sts in need.items():
            for s, lat, lon in sts:
                c = np.zeros((400, 560), np.uint8); c[180:221, 260:301] = 120
                p = radar.crop_path(s, t, radar.CROP_DIR); p.parent.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(p, idx=c)
        return {"frames_downloaded": len(need), "frames_missing": 0}
    monkeypatch.setattr(radar, "fetch_crops", fetch)
    _orig = radar.event_features
    monkeypatch.setattr(radar, "event_features", lambda ev, coords, root=None, offsets=radar.OFFSETS:
                        _orig(ev, coords, root=radar.CROP_DIR, offsets=offsets))


def test_full_dress_rehearsal(project, capsys, monkeypatch):
    P = config.PROCESSED
    STATIONS.to_csv(P / "stations_v1.csv", index=False)
    CAL.save(P / "vis_calibration.json")
    lake = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"name": "Lake Erie"},
            "geometry": {"type": "Polygon", "coordinates": [[[-80.7, 41.8], [-80.3, 41.8], [-80.3, 42.2],
                                                             [-80.7, 42.2], [-80.7, 41.8]]]}}]}
    (project / "lakes.geojson").write_text(json.dumps(lake))
    run("sectors", "--lakes", str(project / "lakes.geojson"))

    # ---- Stage 1 ----
    events = {w: write_onemin(w, config.RAW_1MIN) for w in (2020, 2021, 2022, 2023, 2024)}
    run("catalog")
    fake_radar(monkeypatch, project)
    run("radar-label")
    cat = pd.read_parquet(P / "catalog.parquet")
    assert "radar_ok" in cat.columns
    assert cat["strict"].sum() >= 40, cat["event_class"].value_counts()
    assert (cat.loc[cat.station == "AAA", "event_class"] == "lake_effect").all()
    run("g1-report")

    # ---- Stage 2: final lake rule, then the day sample ----
    run("lake-tasks", "--lakes", str(project / "lakes.geojson"))   # fake lakes (2026-12-06 fix)
    lt = pd.read_csv(P / "lake_hrrr_tasks.csv", parse_dates=["cycle"])
    fake_hrrr_rows([(c, 1) for c in lt["cycle"]], {}, lake_cold=True).to_parquet(
        config.RAW_HRRR / "lake_all.parquet", index=False)
    temps = pd.DataFrame({"date": pd.date_range("2020-11-01", "2027-03-31").strftime("%Y-%m-%d"),
                          "lake": "Lake Erie", "temp_c": 3.0})
    temps.to_csv(project / "lake_temps.csv", index=False)
    run("lake-final", "--lake-temps", str(project / "lake_temps.csv"))
    fin = pd.read_parquet(P / "catalog_final.parquet")
    assert fin["label_version"].str.startswith("final-").all()
    run("sample-days", "--seed", "7", "--n-nonevent", "4")
    run("hrrr-tasks")
    tasks = pd.read_csv(P / "hrrr_tasks.csv", parse_dates=["cycle"])
    evs_all = {s: [t for w in events for t in events[w][s]] for s in STATIONS.station}
    for w, g in tasks.groupby("winter"):     # stand-in for the Colab notebook
        fake_hrrr_rows(list(zip(g["cycle"], g["fh"])), evs_all).to_parquet(
            config.RAW_HRRR / f"hrrr_w{w}_all.parquet", index=False)
    for w in events:
        write_metars(w, events[w], pipeline.METAR_DIR)
        run("build-features", "--winter", str(w))
    f20 = pd.read_parquet(pipeline.features_path(2020))
    assert f20["y_60"].sum() > 0 and f20["dpres_60"].notna().mean() > 0.9 and f20["ssp_max_1h"].notna().all()

    # every training/calibration winter needs onsets at every horizon, or Platt cannot fit (2026-12-06)
    pos = {w: {h: int(pd.read_parquet(pipeline.features_path(w))[f"y_{h}"].sum()) for h in (30, 60, 120, 180)}
           for w in (2020, 2021, 2022, 2023)}
    assert all(v > 0 for d in pos.values() for v in d.values()), pos
    from squallnet import model as model_mod
    monkeypatch.setattr(model_mod.ModelConfig, "__init__.__defaults__", None, raising=False)
    info = pipeline.train_all(cfg=model_mod.ModelConfig(epochs=40, patience=8), log=lambda *_: None)
    run("g2-report", "--model-dir", info["dir"], "--attempt", "1")
    g2_path = config.RESULTS / "tables" / "g2_attempt1.json"
    g2 = json.loads(g2_path.read_text())
    assert g2["rows_used"]["evaluation"][0] > 0
    # the rehearsal model is tiny; pretend it passed BEFORE the freeze, so the report the model is
    # frozen with is byte for byte the one scored later (hash checked since 2026-12-06,
    # AI-assisted (Claude), see ai_log.md)
    g2["G2_pass_skill"] = True
    g2_path.write_text(json.dumps(g2))

    # ---- Stage 3: freeze, then one live run ----
    import shutil
    for f in Path(info["dir"]).iterdir():
        shutil.copy(f, config.FROZEN / f.name)
    run("freeze", "--model-dir", str(config.FROZEN), "--g2-report", str(g2_path))
    freeze = json.loads((config.FROZEN / "freeze_record.json").read_text())
    assert freeze["label_version"] == fin["label_version"].iloc[0]

    ev26 = write_onemin(2026, config.RAW_1MIN)
    now = datetime(2026, 12, 20, 14, 25, tzinfo=UTC)
    cyc = pd.Timestamp("2026-12-20 13:00", tz="UTC")
    live_pts_raw = fake_hrrr_rows([(cyc, fh) for fh in (1, 2, 3, 4)], ev26)
    pts = pd.concat([live_pts_raw[["station", "cycle", "fh", "valid"]],
                     __import__("squallnet.hrrr", fromlist=["x"]).ingredients_frame(live_pts_raw)], axis=1)
    monkeypatch.setattr(live, "fetch_hrrr_points", lambda c, i, st, cache: (pts, [{"fh": k} for k in (1, 2, 3, 4)]))
    monkeypatch.setattr(live, "fetch_metars", lambda c, st, issue: {})
    monkeypatch.setattr(live, "archive_alerts", lambda *a: 0)
    monkeypatch.setattr(live, "archive_lamp", lambda *a: 0)
    logd = project / "live_data" / "log"
    r = live.run_once(now, STATIONS, config.FROZEN, client=object(), log_dir=logd,
                      stations_csv=P / "stations_v1.csv")
    assert r["written"] == 4, r
    assert (project / "live_data" / "archive" / "hrrr").exists()

    # ---- Stage 4: weekly live scoring ----
    run("catalog", "--live")
    run("radar-label", "--live")
    run("lake-final", "--live", "--hrrr-archive", str(project / "live_data" / "archive" / "hrrr"),
        "--lake-temps", str(project / "lake_temps.csv"))
    lf = pd.read_parquet(P / "catalog_live_final.parquet")
    assert set(lf["label_version"]) == {freeze["label_version"]}
    run("live-score", "--start", "2026-12-15", "--end", "2026-12-31", "--model-dir", str(config.FROZEN),
        "--log-dir", str(logd), "--catalog", str(P / "catalog_live_final.parquet"),
        "--coverage", str(P / "onemin_coverage_live.parquet"), "--g2-report", str(g2_path))
    assert (config.RESULTS / "tables" / "live_2026-12-15_2026-12-31.json").exists()

    # ---- Stage 4: the holdout, once ----
    ev25 = write_onemin(2025, download.raw_dir_for(2025))
    assert str(download.raw_dir_for(2025)).startswith(str(config.HOLDOUT))
    run("catalog", "--holdout")
    run("radar-label", "--holdout")
    run("lake-tasks", "--holdout")
    hl = pd.read_csv(config.HOLDOUT / "lake_hrrr_tasks.csv", parse_dates=["cycle"])
    (config.HOLDOUT / "hrrr_points").mkdir(exist_ok=True)
    fake_hrrr_rows([(c, 1) for c in hl["cycle"]], {}, lake_cold=True).to_parquet(
        config.HOLDOUT / "hrrr_points" / "lake_all.parquet", index=False)
    run("lake-final", "--holdout", "--lake-temps", str(project / "lake_temps.csv"))
    run("sample-days", "--holdout", "--seed", "7", "--n-nonevent", "4")
    run("hrrr-tasks", "--holdout")
    ht = pd.read_csv(config.HOLDOUT / "hrrr_tasks.csv", parse_dates=["cycle"])
    fake_hrrr_rows(list(zip(ht["cycle"], ht["fh"])), ev25).to_parquet(
        config.HOLDOUT / "hrrr_points" / "hrrr_w2025_all.parquet", index=False)
    write_metars(2025, ev25, config.HOLDOUT / "metar")
    run("build-features", "--holdout")
    out = capsys.readouterr().out
    # preparation record with fingerprints, and the warning archive (empty here), as the real run needs
    import hashlib
    fps = [f"| {p.name} | `{hashlib.sha256(p.read_bytes()).hexdigest()}` |"
           for p in sorted(config.HOLDOUT.iterdir()) if p.is_file()]
    (config.RESULTS / "holdout_prep_record.md").write_text(
        "| File | SHA-256 |\n|---|---|\n" + "\n".join(fps) + "\n", encoding="utf-8")
    sbw = project / "sbw_2025.geojson"
    sbw.write_text(json.dumps({"type": "FeatureCollection", "features": []}))
    hs = ("holdout-score", "--model-dir", str(config.FROZEN), "--g2-report", str(g2_path), "--warnings", str(sbw))
    run(*hs)
    h = json.loads((config.RESULTS / "tables" / "holdout_2025_26.json").read_text())
    assert h["rows_used"][0] > 0 and "model" in h["methods"] and "nws_comparison" in h
    with pytest.raises(SystemExit):
        run(*hs)
