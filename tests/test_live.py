# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Live pipeline on a fake network and a tiny trained model (temp folders)."""
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from squallnet import config, live, pipeline
from test_features import STATIONS, hrrr_points
from test_train_g2 import fake_project  # noqa: F401  (fixture)

UTC = timezone.utc
T = lambda s: pd.Timestamp(s, tz="UTC")


class Resp:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status
        self.text = json.dumps(payload) if payload is not None else ""
        self.headers = {}

    def json(self):
        return self.payload


class FakeClient:
    """Serves METARs (some observed or received AFTER 14:20 to test the cutoff),
    alerts and LAMP."""

    def __init__(self, fail_alerts=False, empty_metar=False):
        self.calls, self.fail_alerts, self.empty_metar = [], fail_alerts, empty_metar

    def get(self, url, params=None, headers=None):
        self.calls.append((url, params))
        if url == live.METAR_API:
            if self.empty_metar:
                return Resp(None, status=204)
            base = int(T("2022-01-15 13:54").timestamp())
            items = [{"icaoId": "K" + s, "obsTime": base - 3600 * k, "temp": -2.0 - k, "dewp": -5.0,
                      "wdir": 270, "wspd": 12, "wgst": 22, "visib": "10+", "altim": 1010.0 + k,
                      "wxString": "", "receiptTime": "2022-01-15 13:56:00"} for s in STATIONS.station for k in range(4)]
            # a SPECI observed 14:15 but received 14:24 (after issue), and one observed 14:30
            items.append({"icaoId": "KAAA", "obsTime": int(T("2022-01-15 14:15").timestamp()), "temp": -9.0,
                          "dewp": -9.0, "wdir": 0, "wspd": 0, "visib": "1/4", "altim": 1000.0,
                          "wxString": "+SN", "receiptTime": "2022-01-15 14:24:00"})
            items.append({"icaoId": "KAAA", "obsTime": int(T("2022-01-15 14:30").timestamp()), "temp": -9.0,
                          "dewp": -9.0, "wdir": 0, "wspd": 0, "visib": "1/4", "altim": 1000.0,
                          "wxString": "+SN", "receiptTime": "2022-01-15 14:31:00"})
            return Resp(items)
        if url == live.ALERTS_API:
            if self.fail_alerts:
                raise RuntimeError("api.weather.gov down")
            assert "User-Agent" in headers
            return Resp({"features": []})
        if url == live.LAMP_API:
            return Resp({"data": [{"station": "KAAA", "vis": 7}]})
        raise AssertionError(url)


@pytest.fixture
def bundle(fake_project, monkeypatch, tmp_path):
    """A trained, FROZEN model folder plus the frozen station list."""
    from squallnet.model import ModelConfig
    info = pipeline.train_all(cfg=ModelConfig(epochs=3, patience=2), log=lambda *_: None)
    md = Path(info["dir"])
    st_csv = tmp_path / "stations_v1.csv"
    STATIONS.to_csv(st_csv, index=False)
    (md / "freeze_record.json").write_text(json.dumps(live.freeze_record(md, st_csv)))
    pts = hrrr_points(STATIONS.station, start="2022-01-15 00:00", hours=24)
    monkeypatch.setattr(live, "fetch_hrrr_points",
                        lambda c, issue, st, cache: (pts, [{"fh": 1}, {"fh": 2}, {"fh": 3, "error": "404"}, {"fh": 4}]))
    return md, st_csv


def run(bundle, now, logd, client=None, clock=None):
    md, st_csv = bundle
    return live.run_once(now, STATIONS, md, client or FakeClient(), log_dir=logd, stations_csv=st_csv,
                         clock=clock or (lambda: now))


def test_current_issue():
    assert live.current_issue(datetime(2022, 1, 15, 14, 25, tzinfo=UTC)) == datetime(2022, 1, 15, 14, 20, tzinfo=UTC)
    assert live.current_issue(datetime(2022, 1, 15, 14, 10, tzinfo=UTC)) == datetime(2022, 1, 15, 13, 20, tzinfo=UTC)


def test_run_writes_once_and_is_idempotent(bundle, tmp_path):
    logd = tmp_path / "log"
    r = run(bundle, datetime(2022, 1, 15, 14, 25, tzinfo=UTC), logd)
    assert r["written"] == 3 and not r["late"]
    df = pd.read_csv(live.log_path(datetime(2022, 1, 15, 14, 20, tzinfo=UTC), logd))
    assert len(df) == 3 and (df["model_sha256"].str.len() == 64).all()
    assert (df["hrrr_cycle_utc"] == "2022-01-15T13:00:00+00:00").all() and (df["hrrr_fh_used"] == "1,2,4").all()
    p = df[[f"p_{h}" for h in (30, 60, 120, 180)]].to_numpy()
    assert np.all(np.diff(p, axis=1) >= 0) and np.all((p >= 0) & (p <= 1))
    before = live.log_path(datetime(2022, 1, 15, 14, 20, tzinfo=UTC), logd).read_bytes()
    r2 = run(bundle, datetime(2022, 1, 15, 14, 40, tzinfo=UTC), logd)
    assert r2["written"] == 0 and r2["note"] == "already logged"
    assert live.log_path(datetime(2022, 1, 15, 14, 20, tzinfo=UTC), logd).read_bytes() == before
    assert len((logd / "runs.jsonl").read_text().splitlines()) == 2


def test_never_backfills_a_missed_hour(bundle, tmp_path):
    logd = tmp_path / "log"
    run(bundle, datetime(2022, 1, 15, 15, 21, tzinfo=UTC), logd)
    df = pd.read_csv(live.log_path(datetime(2022, 1, 15, 15, 20, tzinfo=UTC), logd))
    assert set(df["issue_utc"]) == {"2022-01-15T15:20:00+00:00"}       # 14:20 stays missing


def test_late_run_ignores_reports_after_issue(bundle, tmp_path, monkeypatch):
    """A run at 14:55 for the 14:20 issue must not see the 14:15 SPECI received
    at 14:24, nor the 14:30 report; and its rows are flagged late."""
    seen = {}
    orig = live.features.build_row

    def spy(s, issue, obs_by, pts, nbrs, **kw):
        seen[s] = obs_by.get(s)
        return orig(s, issue, obs_by, pts, nbrs, **kw)
    monkeypatch.setattr(live.features, "build_row", spy)
    logd = tmp_path / "log"
    r = run(bundle, datetime(2022, 1, 15, 14, 55, tzinfo=UTC), logd)
    assert r["late"] and r["written"] == 3
    assert seen["AAA"].index.max() == T("2022-01-15 13:54") and (seen["AAA"]["tmpc"] > -9).all()
    up = live.uptime(logd, datetime(2022, 1, 15, 14, 0, tzinfo=UTC), datetime(2022, 1, 15, 15, 0, tzinfo=UTC), 3)
    assert up["scheduled_hours"] == 1 and up["on_time_hours"] == 0


def test_written_time_not_start_time_decides_lateness(bundle, tmp_path):
    logd = tmp_path / "log"
    start = datetime(2022, 1, 15, 14, 45, tzinfo=UTC)
    r = run(bundle, start, logd, clock=lambda: datetime(2022, 1, 15, 14, 52, tzinfo=UTC))
    assert r["late"]                                       # started 25 min after issue, written at 32


def test_refuses_a_model_that_is_not_frozen(bundle, tmp_path):
    md, st_csv = bundle
    with open(md / "calibrators.pkl", "ab") as f:
        f.write(b"x")                                       # someone changed the calibrator
    logd = tmp_path / "log"
    with pytest.raises(live.FrozenModelError):
        run(bundle, datetime(2022, 1, 15, 14, 25, tzinfo=UTC), logd)
    rec = json.loads((logd / "runs.jsonl").read_text().splitlines()[-1])
    assert "FrozenModelError" in rec["error"] and rec["written"] == 0
    assert not live.log_path(datetime(2022, 1, 15, 14, 20, tzinfo=UTC), logd).exists()


def test_refuses_a_changed_station_list(bundle, tmp_path):
    md, st_csv = bundle
    STATIONS.iloc[:2].to_csv(st_csv, index=False)
    with pytest.raises(live.FrozenModelError, match="station list"):
        run(bundle, datetime(2022, 1, 15, 14, 25, tzinfo=UTC), tmp_path / "log")


def test_empty_metar_reply_still_forecasts(bundle, tmp_path):
    r = run(bundle, datetime(2022, 1, 15, 14, 25, tzinfo=UTC), tmp_path / "log", client=FakeClient(empty_metar=True))
    assert r["written"] == 3 and r["stations_without_metar"] == ["AAA", "BBB", "CCC"]


def test_archive_failure_does_not_lose_forecasts(bundle, tmp_path):
    logd = tmp_path / "log"
    r = run(bundle, datetime(2022, 1, 15, 14, 25, tzinfo=UTC), logd, client=FakeClient(fail_alerts=True))
    assert r["written"] == 3 and "archive_sqw_error" in r and r["archived_lamp"] == 1


def test_append_rows_only_appends(tmp_path):
    p = tmp_path / "f.csv"
    row = lambda i, s: {"issue_utc": i, "station": s, "p_30": 0.1}
    assert live.append_rows(p, [row("a", "X"), row("a", "Y")]) == 2
    first = p.read_bytes()
    assert live.append_rows(p, [row("a", "X"), row("b", "X")]) == 1
    assert p.read_bytes().startswith(first)


def _rows(issue_hours, delays, stations=("A", "B"), sha="m1", skip=()):
    rows = []
    for h, delay in zip(issue_hours, delays):
        issue = T("2022-01-15 00:20") + pd.Timedelta(hours=h)
        for s in stations:
            if (h, s) in skip:
                continue
            rows.append({"issue_utc": issue.isoformat(), "written_utc": (issue + pd.Timedelta(minutes=delay)).isoformat(),
                         "station": s, "model_sha256": sha})
    return pd.DataFrame(rows)


def test_uptime_counts_full_on_time_hours(tmp_path):
    _rows(range(10), [40 if h == 3 else 5 for h in range(10)], skip={(7, "B")}).to_csv(
        tmp_path / "forecasts_202201.csv", index=False)
    up = live.uptime(tmp_path, datetime(2022, 1, 15, 0, 0, tzinfo=UTC), datetime(2022, 1, 15, 12, 0, tzinfo=UTC), 2)
    assert up["scheduled_hours"] == 12 and up["on_time_hours"] == 8 and not up["G3_ok"]


def test_uptime_merges_laptop_log_and_filters_model(tmp_path):
    a, b = tmp_path / "actions", tmp_path / "laptop"
    a.mkdir(); b.mkdir()
    _rows(range(4), [5, 5, 50, 5]).to_csv(a / "forecasts_202201.csv", index=False)      # hour 2 late on Actions
    _rows([2], [10]).to_csv(b / "forecasts_202201.csv", index=False)                    # laptop on time
    _rows([3], [1], sha="dry-run").to_csv(b / "forecasts_202201b.csv", index=False)      # other model, earlier
    win = (datetime(2022, 1, 15, 0, 0, tzinfo=UTC), datetime(2022, 1, 15, 4, 0, tzinfo=UTC))
    assert live.uptime([a], *win, 2)["on_time_hours"] == 3
    # model filter BEFORE de-duplication: the earlier dry-run row at hour 3 does
    # not hide the frozen model's on-time row (Stage 4 audit)
    assert live.uptime([a, b], *win, 2, model_sha="m1")["on_time_hours"] == 4
    assert live.uptime([a, b], *win, 2)["on_time_hours"] == 4


def test_freeze_record_covers_model_calibrator_and_stations(tmp_path):
    (tmp_path / "squallnet.pt").write_bytes(b"abc")
    (tmp_path / "calibrators.pkl").write_bytes(b"xyz")
    (tmp_path / "gbm.pkl").write_bytes(b"g")
    st = tmp_path / "st.csv"
    st.write_text("station\nAAA\n")
    rec = live.freeze_record(tmp_path, st)
    assert rec["files_sha256"]["squallnet.pt"] == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert {"calibrators.pkl", "gbm.pkl"} <= set(rec["files_sha256"]) and len(rec["stations_csv_sha256"]) == 64
    assert rec["code_sha256"] == live.code_sha256()
    assert str(tmp_path) not in json.dumps(rec)                    # no absolute (personal) paths


def test_workflow_structure():
    wf = (config.ROOT / ".github" / "workflows" / "live.yml").read_text()
    assert 'cron: "20,35,50 * * * *"' in wf
    assert "ref: ${{ vars.FREEZE_REF }}" in wf                      # frozen code + model, not latest main
    assert "worktree add -B live-data _livedata" in wf and " data origin" not in wf   # no clash with data/
    assert "--log-dir _livedata/live/log" in wf and "if: always()" in wf
    assert "@gmail" not in wf and "password" not in wf.lower()

def test_real_hrrr_fetch_path_through_polite_client():
    """fetch_hrrr_points with the real PoliteClient: .idx answered 200, byte
    ranges answered 206 (as S3 does), one forecast hour missing (404)."""
    from squallnet.netclient import PoliteClient
    from test_hrrr import synthetic_grib
    body, offs = synthetic_grib(2)
    idx = f"1:{offs[0]}:d=x:TMP:850 mb:f:\n2:{offs[1]}:d=x:VIS:surface:f:\n"

    class R:
        def __init__(self, status, content=b"", text="", headers=None):
            self.status_code, self.content, self.text = status, content, text
            self.headers, self.url = headers or {}, "u"

        def raise_for_status(self):
            raise RuntimeError(f"HTTP {self.status_code}")

    class S:
        headers = {}

        def get(self, url, params=None, timeout=None, headers=None):
            if "wrfsfcf03" in url:
                return R(404)
            if url.endswith(".idx"):
                return R(200, idx.encode(), idx, {"Last-Modified": "Sat, 15 Jan 2022 14:02:11 GMT"})
            s, e = headers["Range"][6:].split("-")
            return R(206, body[int(s):(int(e) + 1 if e else None)])

    client = PoliteClient(pause_s=0, max_retries=0, session=S(), sleep=lambda _: None)
    import eccodes
    gid = eccodes.codes_new_from_message(body[offs[0]:offs[1]])
    lat = eccodes.codes_get_array(gid, "latitudes")
    lon = eccodes.codes_get_array(gid, "longitudes")
    eccodes.codes_release(gid)
    lon = np.where(lon > 180, lon - 360, lon)
    st = pd.DataFrame({"station": ["P1"], "lat": [lat[7]], "lon": [lon[7]]})
    pts, posted = live.fetch_hrrr_points(client, datetime(2022, 1, 15, 14, 20, tzinfo=UTC), st, {})
    assert sorted(pts["fh"].unique()) == [1, 2, 4]
    assert [p.get("error") is not None for p in posted] == [False, False, True, False]
    assert posted[0]["last_modified"] == "Sat, 15 Jan 2022 14:02:11 GMT"