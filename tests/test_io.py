# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Reader, visibility calibration, station selection, downloader and the
end-to-end catalog, all on made-up inputs (no network)."""
import gzip
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from squallnet import asos1min, catalog, config, download, stations, visibility
from squallnet.netclient import PoliteClient

CAL = visibility.VisCalibration(a_day=0.5, b_day=1.0, a_night=1.2, b_night=1.0)


def csv_text(rows):
    head = "station,station_name,valid(UTC),tmpf,dwpf,sknt,drct,gust_sknt,vis1_coeff,vis1_nd,ptype,pres1\n"
    return head + "\n".join(",".join(map(str, r)) for r in rows) + "\n"


def test_parse_csv_units_and_codes(tmp_path):
    rows = [["TST", "TEST", "2022-01-15 12:00", 32, 23, 10, 270, 25, 0.05, "D", "NP", 29.92],
            ["TST", "TEST", "2022-01-15 12:01", 23, "M", 12, 280, "M", 1.0, "D", "S-", 29.95],
            ["TST", "TEST", "2022-01-15 12:03", 23, 14, 12, 280, 30, 2.0, "N", "?2", "M"]]
    f = tmp_path / "x.csv"
    f.write_text(csv_text(rows))
    df = asos1min.to_minute_grid(asos1min.parse_csv(f, CAL))
    assert len(df) == 4  # 12:02 filled in as missing
    assert df["tmpc"].iloc[0] == pytest.approx(0.0)
    assert df["vis_mi"].iloc[0] == pytest.approx(10.0)       # 0.5/0.05 = 10
    assert df["vis_mi"].iloc[1] == pytest.approx(0.5)        # day: 0.5/1
    assert df["vis_mi"].iloc[3] == pytest.approx(0.6)        # night: 1.2/2
    assert df["pres_hpa"].iloc[0] == pytest.approx(29.92 * 33.8639)
    assert df["is_snow"].tolist() == [False, True, False, False]
    assert df["is_unknown_precip"].tolist() == [False, False, False, True]
    assert df["ptype_known"].tolist() == [True, True, False, True]
    assert np.isnan(df["gust_kt"].iloc[1])


def test_missing_day_night_flag_gives_nan_not_day_value():
    v = visibility.coeff_to_miles([0.6, 0.6, 0.6, 0.6], ["N", "D", "M", ""], CAL)
    assert v[0] == pytest.approx(2.0) and v[1] == pytest.approx(0.5 / 0.6)
    assert np.isnan(v[2]) and np.isnan(v[3])


def test_parse_rejects_local_time_and_missing_columns(tmp_path):
    f = tmp_path / "local.csv"
    f.write_text(csv_text([["TST", "T", "2022-01-15 12:00", 30, 20, 5, 270, 9, 0.1, "D", "NP", 29.9]])
                 .replace("valid(UTC)", "valid(EST)"))
    with pytest.raises(ValueError, match="UTC"):
        asos1min.parse_csv(f, CAL)
    g = tmp_path / "noptype.csv"
    g.write_text("station,station_name,valid(UTC),tmpf,vis1_coeff,vis1_nd\nTST,T,2022-01-15 12:00,30,0.1,D\n")
    with pytest.raises(ValueError, match="ptype"):
        asos1min.parse_csv(g, CAL)


def test_empty_cache_file_is_skipped(tmp_path):
    p = asos1min.cache_path(tmp_path, "TST", datetime(2021, 12, 1, tzinfo=timezone.utc))
    p.parent.mkdir(parents=True)
    with gzip.open(p, "wt") as f:
        f.write("")
    assert asos1min.load_station_winter("TST", 2021, tmp_path, CAL) is None


def test_event_across_month_boundary_and_duplicate_rows(tmp_path, monkeypatch):
    from synth import add_squall, base_frame
    monkeypatch.setattr(asos1min, "VIS_CAL_PATH", tmp_path / "cal.json")
    CAL.save(tmp_path / "cal.json")
    df = add_squall(base_frame(hours=6, start="2022-01-31 21:00"), "2022-01-31 23:55")
    write_month(tmp_path, "TST", df[df.index < "2022-02-01"])
    write_month(tmp_path, "TST", df[df.index >= "2022-01-31 23:50"],   # 10 duplicate minutes
                month=datetime(2022, 2, 1, tzinfo=timezone.utc))
    cat = catalog.build_catalog(["TST"], [2021], raw_dir=tmp_path)
    assert len(cat) == 1 and cat.iloc[0].onset == pd.Timestamp("2022-02-01 00:03", tz="UTC")
    assert cat.iloc[0].recovered


def test_g1_counts_on_empty_catalog():
    rep = catalog.g1_counts(catalog.build_catalog([], [2021]))
    assert rep["strict_events"] == 0


def test_label_version_tracks_calibration_and_sectors(tmp_path):
    from squallnet.label import LabelParams
    c1, c2 = tmp_path / "a.json", tmp_path / "b.json"
    CAL.save(c1)
    visibility.VisCalibration(0.6, 1.0, 1.2, 1.0).save(c2)
    st = pd.DataFrame({"station": ["A"], "lat": [42.0], "lon": [-80.0], "lake_sector": ["[]"], "fetch_km": [50]})
    st2 = st.assign(lake_sector="[[250.0, 290.0]]")
    p = LabelParams()
    v = catalog.label_version(p, c1, st)
    assert v == catalog.label_version(p, c1, st)
    assert v != catalog.label_version(p, c2, st)
    assert v != catalog.label_version(p, c1, st2)
    assert v != catalog.label_version(LabelParams(lo_vis_mi=0.25), c1, st)


def test_parse_requires_calibration(tmp_path, monkeypatch):
    monkeypatch.setattr(asos1min, "VIS_CAL_PATH", tmp_path / "missing.json")
    f = tmp_path / "x.csv"
    f.write_text(csv_text([["TST", "T", "2022-01-15 12:00", 30, 20, 5, 270, 9, 0.1, "D", "NP", 29.9]]))
    with pytest.raises(FileNotFoundError):
        asos1min.parse_csv(f)


def test_round_down_reportable():
    out = visibility.round_down_reportable([0.3, 0.74, 2.9, 12.0, np.nan])
    assert out[:4].tolist() == [0.25, 0.5, 2.5, 10.0] and np.isnan(out[4])


def synthetic_pairs(a, b, nd, n=300, seed=0):
    """METARs generated exactly the way ASOS reports: harmonic mean, floor."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        v_true = np.exp(rng.uniform(np.log(0.2), np.log(9.5)))
        c = (a / (v_true * rng.lognormal(0, 0.15, 10))) ** (1 / b)
        v = a / c ** b
        hm = len(v) / np.sum(1 / v)
        rows.append(dict(time=i, metar_vis=float(visibility.round_down_reportable(hm)), nd=nd, coeffs=c))
    return pd.DataFrame(rows)


def test_calibration_recovers_known_constants():
    pairs = pd.concat([synthetic_pairs(0.9, 1.0, "D"), synthetic_pairs(2.4, 0.9, "N", seed=1)])
    cal = visibility.fit_calibration(pairs)
    assert cal.a_day == pytest.approx(0.9, rel=0.1) and cal.b_day == pytest.approx(1.0, abs=0.06)
    assert cal.a_night == pytest.approx(2.4, rel=0.15) and cal.b_night == pytest.approx(0.9, abs=0.06)
    ag = visibility.agreement(pairs, cal)
    assert ag["D"]["within_one_step"] > 0.9 and ag["N"]["within_one_step"] > 0.9


def test_pair_with_metar_needs_8_of_10():
    idx = pd.date_range("2022-01-15 12:00", periods=30, freq="1min", tz="UTC")
    om = pd.DataFrame({"coeff": 0.1, "nd": "D"}, index=idx)
    om.iloc[12:16, 0] = np.nan  # 4 missing before 12:19
    metar = pd.DataFrame({"vis_mi": [5.0, 5.0]},
                         index=pd.DatetimeIndex(["2022-01-15 12:15", "2022-01-15 12:29"], tz="UTC"))
    p = visibility.pair_with_metar(om, metar)
    assert p["time"].tolist() == [pd.Timestamp("2022-01-15 12:29", tz="UTC")]


def gj(features):
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "id": s, "geometry": {"type": "Point", "coordinates": [lon, lat]},
         "properties": {"sid": s, "sname": s, "state": st, "network": net,
                        "archive_begin": b, "archive_end": e}}
        for s, st, net, lon, lat, b, e in features]}


def test_select_v1_intersects_and_checks_coverage():
    ny = stations.parse_network_geojson(gj([
        ("BUF", "NY", "NY_ASOS", -78.7, 42.9, "1942-01-01", None),
        ("ART", "NY", "NY_ASOS", -76.0, 44.0, "1949-01-01", None),
        ("XYZ", "NY", "NY_ASOS", -75.0, 43.0, "2010-01-01", None)]))
    om = stations.parse_network_geojson(gj([
        ("BUF", "NY", "ASOS1MIN", -78.7, 42.9, "2000-01-01", None),
        ("ART", "NY", "ASOS1MIN", -76.0, 44.0, "2022-05-01", None)]))
    t = stations.select_v1([ny], om)
    assert t["station"].tolist() == ["ART", "BUF"]
    assert t.set_index("station")["covers_study"].to_dict() == {"ART": False, "BUF": True}


class FakeResp:
    def __init__(self, status, text="", headers=None, url="http://x"):
        self.status_code, self.text, self.headers, self.url = status, text, headers or {}, url
        self.content = text.encode()

    def raise_for_status(self):
        raise RuntimeError(f"HTTP {self.status_code}")


class FakeSession:
    def __init__(self, responses):
        self.responses, self.calls, self.headers = list(responses), [], {}

    def get(self, url, params=None, timeout=None, **kw):
        self.calls.append((url, params))
        return self.responses.pop(0)


def test_client_backs_off_on_429_then_succeeds():
    sleeps = []
    s = FakeSession([FakeResp(429, headers={"Retry-After": "90"}), FakeResp(200, "ok")])
    c = PoliteClient(pause_s=0, backoff_s=10, session=s, sleep=sleeps.append)
    assert c.get("http://x").text == "ok"
    assert sleeps == [90.0] and len(s.calls) == 2


def test_client_pauses_between_calls():
    sleeps, now = [], [0.0]
    s = FakeSession([FakeResp(200, "a"), FakeResp(200, "b")])
    c = PoliteClient(pause_s=2.0, session=s, sleep=sleeps.append, clock=lambda: now[0])
    c.get("http://x"); now[0] = 0.5; c.get("http://x")
    assert sleeps == [pytest.approx(1.5)]


def test_client_accepts_partial_content_and_no_content():
    """S3 answers byte-range requests with 206; an empty METAR reply is 204.
    (The Stage 3 audit found 206 was treated as a failure.)"""
    s = FakeSession([FakeResp(206, "bytes"), FakeResp(204, "")])
    c = PoliteClient(pause_s=0, session=s, sleep=lambda _: None)
    assert c.get("http://x", headers={"Range": "bytes=0-4"}).status_code == 206
    assert c.get("http://x").status_code == 204
    assert len(s.calls) == 2                                     # no retries


def test_client_gives_up():
    s = FakeSession([FakeResp(503)] * 3)
    c = PoliteClient(pause_s=0, max_retries=2, backoff_s=1, session=s, sleep=lambda _: None)
    with pytest.raises(RuntimeError):
        c.get("http://x")


def test_download_caches_logs_and_skips(tmp_path):
    body = csv_text([["TST", "T", "2022-01-01 00:00", 30, 20, 5, 270, 9, 0.1, "D", "NP", 29.9]])
    s = FakeSession([FakeResp(200, body)])
    c = PoliteClient(pause_s=0, session=s, sleep=lambda _: None)
    ms = datetime(2022, 1, 1, tzinfo=timezone.utc)
    p = download.download_station_month(c, "TST", ms, tmp_path)
    assert p.exists() and gzip.open(p, "rt").read() == body
    params = s.calls[0][1]
    assert params["sts"] == "2022-01-01T00:00Z" and params["ets"] == "2022-02-01T00:00Z"
    assert "vis1_nd" in params["vars"] and "drct" in params["vars"]
    assert download.download_station_month(c, "TST", ms, tmp_path) is None  # cached, no call
    assert len(s.calls) == 1
    assert (tmp_path / "fetch_log.csv").read_text().count("\n") == 2


def test_download_rejects_error_page(tmp_path):
    s = FakeSession([FakeResp(200, "<html>error</html>")])
    c = PoliteClient(pause_s=0, session=s, sleep=lambda _: None)
    with pytest.raises(RuntimeError):
        download.download_station_month(c, "TST", datetime(2022, 1, 1, tzinfo=timezone.utc), tmp_path)
    assert not any(tmp_path.rglob("*.csv.gz"))


def test_december_rolls_to_january():
    p = download.onemin_params("TST", datetime(2021, 12, 1, tzinfo=timezone.utc))
    assert p["ets"] == "2022-01-01T00:00Z"


def test_holdout_files_are_routed_apart():
    assert download.raw_dir_for(2025) == config.HOLDOUT / "asos_1min"
    assert download.raw_dir_for(2022) == config.RAW_1MIN


def write_month(raw, station, df, month=None):
    """Write a synthetic minute frame as an IEM-style gz CSV (coeff = 0.5 / vis)."""
    lines = []
    for t, r in df.iterrows():
        coeff = 0.5 / r.vis_mi
        pt = "S" if r.is_snow else "NP"
        lines.append([station, "T", t.strftime("%Y-%m-%d %H:%M"), round(r.tmpc * 9 / 5 + 32, 2), 10,
                      r.sknt, r.drct, "M" if np.isnan(r.gust_kt) else r.gust_kt,
                      round(coeff, 6), "D", pt, round(r.pres_hpa / 33.8639, 4)])
    month = month or df.index[0].to_pydatetime().replace(day=1, hour=0, minute=0)
    p = asos1min.cache_path(raw, station, month)
    p.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(p, "wt") as f:
        f.write(csv_text(lines))


def test_catalog_end_to_end(tmp_path, monkeypatch):
    from synth import add_squall, base_frame
    monkeypatch.setattr(asos1min, "VIS_CAL_PATH", tmp_path / "cal.json")
    CAL.save(tmp_path / "cal.json")
    df = add_squall(base_frame(hours=6, start="2022-01-15 12:00"), "2022-01-15 14:00")
    write_month(tmp_path, "TST", df)
    cat = catalog.build_catalog(["TST", "NOPE"], [2021], raw_dir=tmp_path)
    assert len(cat) == 1 and cat.iloc[0].strict and cat.iloc[0].split == "train"
    rep = catalog.g1_counts(cat)
    assert rep["strict_events"] == 1 and rep["strict_by_winter"] == {2021: 1}


def test_catalog_refuses_holdout(tmp_path):
    with pytest.raises(config.HoldoutAccessError):
        catalog.build_catalog(["TST"], [2024, 2025], raw_dir=tmp_path)


def test_apply_probe_keeps_stations_with_data_on_any_probe_day():
    t = pd.DataFrame({"station": ["A", "B", "C", "D"], "covers_study": [True, True, False, True]})
    probe = pd.DataFrame({"station": ["A", "B", "C", "D"], "frac_20210115": [0.99, 0.0, 1.0, 0.0],
                          "frac_20260115": [0.97, 0.95, 1.0, 0.1]})
    out = stations.apply_probe(t, probe)
    assert out.set_index("station")["covers_study"].to_dict() == {"A": True, "B": True, "C": False, "D": False}


def test_agreement_on_empty_pairs_reports_none():
    assert "note" in visibility.agreement(pd.DataFrame(), CAL)

def test_ptype_field_containing_a_comma_is_repaired(tmp_path):
    rows = [["TST", "T", "2022-01-15 12:00", 30, 20, 5, 270, 9, 0.1, "D", "NP", 29.9]]
    text = csv_text(rows) + "TST,T,2022-01-15 12:01,30,20,5,270,9,0.1,N,w,,29.9\n"     # 'w,' ptype
    f = tmp_path / "x.csv"
    f.write_text(text)
    df = asos1min.to_minute_grid(asos1min.parse_csv(f, CAL))
    assert len(df) == 2 and df["ptype"].iloc[1] == "w"          # the stray comma is dropped
    assert bool(df["is_unknown_precip"].iloc[1]) and not bool(df["is_snow"].iloc[1])
    assert df["pres_hpa"].iloc[1] == pytest.approx(29.9 * 33.8639)
    g = tmp_path / "x.csv.gz"
    with gzip.open(g, "wt") as fh:
        fh.write(text)
    assert len(asos1min.parse_csv(g, CAL)) == 2