# AI-assisted (Claude), 2026-11-25, see ai_log.md (revised after the Stage 4 audit)
"""Stage 4 on made-up data: weekly live scoring, one-time holdout scoring,
ablations, ingredient figures and the NWS-warning comparison."""
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from squallnet import config, download, evaluate, live, pipeline, season
from test_model_eval import synth_world
from test_train_g2 import fake_project  # noqa: F401  (fixture)

UTC = timezone.utc
T = lambda s: pd.Timestamp(s, tz="UTC")
FINAL = "final-abc"


def live_logs(tmp_path, sha="m1"):
    """48 h of live rows for 2 stations; AAA has a strict onset at 2026-12-20 14:50.
    Hour 5 is written late; hour 6 comes from another model; one row from the
    frozen model was written BEFORE the freeze (dry run, 2026-12-14)."""
    rows = []
    rng = np.random.default_rng(0)
    for h in range(48):
        issue = T("2026-12-20 00:20") + pd.Timedelta(hours=h)
        for s in ("AAA", "BBB"):
            near = s == "AAA" and T("2026-12-20 12:00") <= issue <= T("2026-12-20 14:50")
            p60 = 0.6 if near else float(rng.uniform(0, 0.05))
            rows.append({"issue_utc": issue.isoformat(),
                         "written_utc": (issue + pd.Timedelta(minutes=50 if h == 5 else 4)).isoformat(),
                         "station": s, "model_sha256": sha if h != 6 else "other",
                         "p_30": p60 / 2, "p_60": p60, "p_120": min(1, p60 * 1.5), "p_180": min(1, p60 * 2),
                         "gbm_p_60": p60 * 0.9, "ssp_max_1h": 2.0 if near else 0.2, "ssp_max_3h": 2.0,
                         "hrrr_vis_min_1h": 9.0, "hrrr_vis_min_3h": 9.0, "persist_vis_min_60": 10.0})
    rows.append({**rows[0], "issue_utc": "2026-12-14T10:20:00+00:00", "written_utc": "2026-12-14T10:24:00+00:00"})
    d = tmp_path / "log"
    d.mkdir()
    pd.DataFrame(rows).to_csv(d / "forecasts_202612.csv", index=False)
    return d


LIVE_CAT = pd.DataFrame({"station": ["AAA"], "drop_start": [T("2026-12-20 14:40")],
                         "onset": [T("2026-12-20 14:50")], "end": [T("2026-12-20 15:30")],
                         "strict": [True], "warning_eligible": [True], "winter": [2026],
                         "label_version": [FINAL]})
COV = pd.DataFrame({"station": np.repeat(["AAA", "BBB"], 24 * 10),
                    "hour": list(pd.date_range("2026-12-13", periods=240, freq="h", tz="UTC")) * 2, "frac": 1.0})
G2 = {"model_sha256": "m1", "thresholds_from_calibration": {"model": 0.3, "ssp": 1.0, "hrrr_vis": -1.0,
                                                            "persistence": -1.0, "lightgbm": 0.3},
      "lead_time": {"thresholds_180_from_calibration": {"model": 0.3}}}
FREEZE = {"files_sha256": {"squallnet.pt": "m1"}, "created_utc": "2026-12-15T00:00:00+00:00",
          "label_version": FINAL}


def test_live_frame_uses_only_on_time_frozen_post_freeze_rows(tmp_path):
    d = live_logs(tmp_path)
    df = season.live_frame([d], LIVE_CAT, COV, "m1", T("2026-12-01"), T("2026-12-22"),
                           season_start=T("2026-12-15"))
    issues = set(pd.to_datetime(df["issue"], utc=True))
    assert T("2026-12-14 10:20") not in issues                # dry run before the freeze
    assert T("2026-12-20 05:20") not in issues                # late
    assert T("2026-12-20 06:20") not in issues                # another model
    assert T("2026-12-21 05:20") in issues
    assert not ((df.station == "AAA") & (df.issue == T("2026-12-20 15:20"))).any()   # in event
    r = df[(df.station == "AAA") & (df.issue == T("2026-12-20 14:20"))].iloc[0]
    assert r.y_60 == 1 and r.weight == 1.0


def test_live_frame_requires_coverage(tmp_path):
    with pytest.raises(SystemExit, match="coverage"):
        season.live_frame([live_logs(tmp_path)], LIVE_CAT, None, "m1", T("2026-12-20"), T("2026-12-22"))


def test_outage_hours_are_not_negatives(tmp_path):
    cov = COV.copy()
    cov.loc[(cov.station == "BBB") & (cov.hour >= T("2026-12-21")), "frac"] = 0.0
    df = season.live_frame([live_logs(tmp_path)], LIVE_CAT, cov, "m1", T("2026-12-20"), T("2026-12-22"))
    assert not ((df.station == "BBB") & (df.issue >= T("2026-12-21"))).any()


def test_weekly_score_counts_the_hit_and_checks_label(tmp_path):
    d = live_logs(tmp_path)
    r = season.weekly_score([d], LIVE_CAT, COV, G2, FREEZE, T("2026-12-20"), T("2026-12-22"), n_boot=50)
    m = r["methods"]["model"]
    assert m["hits"] >= 1 and m["misses"] == 0 and r["lead_time_min"]["detected"] == 1
    # lead time uses the 180-min threshold, not the 60-min one (bug fixed 2026-11-30)
    g2_hi = {**G2, "lead_time": {"thresholds_180_from_calibration": {"model": 2.0}}}
    r = season.weekly_score([d], LIVE_CAT, COV, g2_hi, FREEZE, T("2026-12-20"), T("2026-12-22"), n_boot=20)
    assert r["lead_time_min"]["detected"] == 0
    assert {"lightgbm", "ssp", "hrrr_vis", "persistence"} <= set(r["methods"])
    with pytest.raises(SystemExit, match="frozen label"):
        season.weekly_score([d], LIVE_CAT.assign(label_version="final-other"), COV, G2, FREEZE,
                            T("2026-12-20"), T("2026-12-22"))
    with pytest.raises(SystemExit, match="different models"):
        season.weekly_score([d], LIVE_CAT, COV, {**G2, "model_sha256": "x"}, FREEZE, T("2026-12-20"), T("2026-12-22"))


def test_weekly_score_without_onsets_says_so(tmp_path):
    r = season.weekly_score([live_logs(tmp_path)], LIVE_CAT, COV, G2, FREEZE, T("2026-12-21 06:00"),
                            T("2026-12-22"), n_boot=10)
    assert r["note"].startswith("no verifying onsets")


def test_lamp_scored_on_its_own_rows_and_only_released_runs(tmp_path):
    d = live_logs(tmp_path)
    lamp = tmp_path / "lamp"
    lamp.mkdir()
    # only one archive, for 14:20; its 12z run is out, an 14z run is not (latency 30 min)
    (lamp / "lav_20261220T1420.json").write_text(json.dumps(
        [{"station": "KAAA", "runtime": "2026-12-20 12:00", "ftime": "2026-12-20 15:00", "vis": 2},
         {"station": "KAAA", "runtime": "2026-12-20 14:00", "ftime": "2026-12-20 15:00", "vis": 7}]))
    r = season.weekly_score([d], LIVE_CAT, COV, G2, FREEZE, T("2026-12-20"), T("2026-12-22"),
                            lamp_dir=lamp, n_boot=20)
    assert r["methods"]["model"]["hits"] >= 1                          # LAMP gaps don't drop model rows
    assert r["lamp_vs_model"]["rows_used"][0] == 1 and r["lamp_vs_model"]["methods"]["lamp"]["hits"] == 1
    assert r["lamp_archive"]["archives_missing"] > 0


def _frozen_bundle(fake_project, tmp_path):
    from squallnet.model import ModelConfig
    info = pipeline.train_all(cfg=ModelConfig(epochs=3, patience=2), log=lambda *_: None)
    md = Path(info["dir"])
    st_csv = config.PROCESSED / "stations_v1.csv"
    pd.DataFrame({"station": ["AAA"], "lat": [42.0], "lon": [-80.0], "covers_study": [True]}).to_csv(st_csv, index=False)
    rec = live.freeze_record(md, st_csv, {"label_version": FINAL})
    (md / "freeze_record.json").write_text(json.dumps(rec))
    return md


def _holdout_features():
    df = synth_world(2000, seed=40, days=30)
    df["ssp_max_1h"] = df["true_p60"] * 5
    df["ssp_max_3h"] = df["ssp_max_1h"]
    df["hrrr_vis_min_1h"] = 5 - df["true_p60"] * 10
    df["persist_vis_min_60"] = 5.0
    df.to_parquet(pipeline.features_path(2025), index=False)
    LIVE_CAT.assign(winter=2025).to_parquet(config.HOLDOUT / "catalog_final.parquet", index=False)


def test_holdout_scored_once_with_frozen_model(fake_project, tmp_path):
    md = _frozen_bundle(fake_project, tmp_path)
    pipeline.g2_report(md, attempt=1, n_boot=20)
    rp = config.RESULTS / "tables" / "g2_attempt1.json"
    g2 = json.loads(rp.read_text())
    g2["G2_pass_skill"] = True                       # pretend it passed, to reach the scoring
    rp.write_text(json.dumps(g2))
    _holdout_features()
    r = season.holdout_score(md, rp, n_boot=20)
    assert set(r["methods"]) == {"model", "ssp", "hrrr_vis", "hrrr_vis_n10", "hrrr_vis_n25",
                                 "persistence", "lightgbm"}
    assert r["methods"]["model"]["threshold"] == g2["thresholds_from_calibration"]["model"]
    assert "dm_brier_model_vs_lightgbm" in r and "lead_time" in r and r["label_version"] == FINAL
    # the same 180-min thresholds as G2, not refitted on the holdout
    assert r["lead_time"]["thresholds_180_from_calibration"] == g2["lead_time"]["thresholds_180_from_calibration"]
    assert "high_confidence_subset" in r and r["tables"]
    with pytest.raises(SystemExit, match="scored once"):
        season.holdout_score(md, rp)


def test_holdout_refuses_failed_g2_changed_files_or_wrong_label(fake_project, tmp_path):
    md = _frozen_bundle(fake_project, tmp_path)
    pipeline.g2_report(md, attempt=1, n_boot=10)
    rp = config.RESULTS / "tables" / "g2_attempt1.json"
    g2 = json.loads(rp.read_text())
    _holdout_features()
    if not g2["G2_pass_skill"]:
        with pytest.raises(SystemExit, match="did not pass G2"):
            season.holdout_score(md, rp)
    g2["G2_pass_skill"] = True
    rp.write_text(json.dumps(g2))
    LIVE_CAT.assign(label_version="final-zzz").to_parquet(config.HOLDOUT / "catalog_final.parquet", index=False)
    with pytest.raises(SystemExit, match="frozen label"):
        season.holdout_score(md, rp)
    with open(md / "gbm.pkl", "ab") as f:
        f.write(b"x")
    with pytest.raises(live.FrozenModelError):
        season.holdout_score(md, rp)
    assert not (config.RESULTS / "tables" / season.HOLDOUT_RESULT).exists()


def test_ablations_with_seeds_and_curves(fake_project):
    from squallnet.model import ModelConfig
    r = season.ablations(seeds=(0, 1), n_boot=20, log=lambda *_: None, train_overrides={"epochs": 3, "patience": 2})
    assert set(r["variants"]) == set(season.ABLATIONS)
    assert r["variants"]["full"]["csi_sd_across_seeds"] is not None
    assert len(r["first_seed_full_minus_this_csi_ci95"]["no_trigger"]) == 2
    info = pipeline.train_all(cfg=ModelConfig(epochs=3, patience=2), log=lambda *_: None)
    paths = season.plot_ingredient_curves(Path(info["dir"]), pd.read_parquet(pipeline.features_path(2020)))
    assert len(paths) == 4 and all(p.exists() and p.stat().st_size > 1000 for p in paths)
    assert "AI-assisted" in paths[0].with_suffix(".caption.txt").read_text()


def _square(lon0, lat0, h=0.3):
    return np.array([[lon0 - h, lat0 - h], [lon0 + h, lat0 - h], [lon0 + h, lat0 + h],
                     [lon0 - h, lat0 + h], [lon0 - h, lat0 - h]])


def test_warning_comparison_dedupes_and_skips_uncovered():
    st = pd.DataFrame({"station": ["AAA", "BBB", "CCC"], "lat": [42.0, 44.0, 40.0], "lon": [-80.0, -75.0, -78.0]})
    cat = pd.DataFrame({"station": ["AAA", "BBB"], "onset": [T("2026-12-20 14:50"), T("2026-12-21 03:10")],
                        "strict": True, "warning_eligible": True})
    w1 = {"begin": T("2026-12-20 14:30"), "end": T("2026-12-20 14:55"), "rings": [_square(-80, 42)],
          "wfo": "CLE", "year": 2026, "eventid": 7}
    w1b = {**w1, "begin": T("2026-12-20 14:40"), "end": T("2026-12-20 15:10")}     # polygon update, same event
    w2 = {"begin": T("2026-12-22 10:00"), "end": T("2026-12-22 10:40"), "rings": [_square(-75, 44)],
          "wfo": "BGM", "year": 2026, "eventid": 3}
    w3 = {"begin": T("2026-12-22 11:00"), "end": T("2026-12-22 11:30"), "rings": [_square(-78, 40)],
          "wfo": "PBZ", "year": 2026, "eventid": 9}                                  # over CCC, which has no data
    nat = {"begin": pd.NaT, "end": pd.NaT, "rings": [_square(-80, 42)]}
    cov = pd.DataFrame({"station": ["AAA"] * 72 + ["BBB"] * 72,
                        "hour": list(pd.date_range("2026-12-20", periods=72, freq="h", tz="UTC")) * 2, "frac": 1.0})
    frame = pd.DataFrame({"station": ["AAA", "AAA", "BBB", "BBB"],
                          "issue": pd.to_datetime(["2026-12-20 14:20", "2026-12-20 10:20",
                                                   "2026-12-21 02:20", "2026-12-21 08:20"], utc=True),
                          "tau_min": [30.0, np.inf, 50.0, np.inf], "y_60": [1, 0, 1, 0],
                          "p_60": [0.7, 0.01, 0.6, 0.02], "weight": 1.0})
    r = season.warning_comparison(frame, cat, [w1, w1b, w2, w3, nat], st, coverage=cov)
    assert r["eligible_events"] == 2
    assert r["nws"]["warnings_with_station"] == 2 and r["nws"]["warnings_skipped_no_station_or_data"] == 1
    assert r["nws"]["pod"] == 0.5 and r["nws"]["far"] == 0.5
    assert r["eligible_events_scoreable"] == 2
    assert r["model"]["pod"] == 1.0 and r["model"]["far_objects"] <= 0.5 and r["model"]["alert_objects"] == 2


def test_alert_objects_merge_consecutive_hours_and_count_false_alarms():
    # AI-assisted (Claude), 2026-11-27, see ai_log.md
    f = pd.DataFrame({"station": ["AAA"] * 4 + ["BBB"] * 2,
                      "issue": pd.to_datetime(["2026-12-20 10:20", "2026-12-20 11:20", "2026-12-20 12:20",
                                               "2026-12-20 18:20", "2026-12-20 10:20", "2026-12-20 11:20"], utc=True),
                      "p_60": [0.5, 0.6, 0.1, 0.9, 0.7, 0.7], "weight": [1, 1, 1, 1, 2.0, 2.0]})
    strict = pd.DataFrame({"station": ["AAA"], "onset": [T("2026-12-20 12:00")]})
    far, n = season.alert_object_far(f, "p_60", 0.4, strict)
    # objects: AAA 10:20-11:20 (onset 12:00 within last+60: hit), AAA 18:20 (FA), BBB 10:20-11:20 (FA, weight 2)
    assert n == 3 and far == (1 + 2) / (1 + 1 + 2)


def test_live_log_carries_baselines_gbm_and_full_precision():
    assert set(live.BASELINE_LOG) <= set(live.LOG_COLUMNS)
    assert "gbm_p_60" in live.LOG_COLUMNS
    assert "gbm.pkl" in live.FROZEN_FILES
    src = (config.ROOT / "src" / "squallnet" / "live.py").read_text()
    assert 'round(float(p.iloc[i][f"p_{h}"])' not in src


def test_holdout_metars_live_in_the_holdout_folder():
    assert str(pipeline.metar_path("BUF", 2025)).startswith(str(config.HOLDOUT))
    assert not str(pipeline.metar_path("BUF", 2024)).startswith(str(config.HOLDOUT))


def test_final_label_version_tracks_the_lake_rule(monkeypatch):
    from squallnet import lakefinal
    v1 = pipeline.final_label_version(["p1"])
    assert v1 == pipeline.final_label_version(["p1"]) and v1 != pipeline.final_label_version(["p2"])
    monkeypatch.setattr(lakefinal, "LAKE_850_DT_C", 10.0)
    assert pipeline.final_label_version(["p1"]) != v1


def test_live_lake_rule_uses_forecast_hour_1():
    cat = pd.DataFrame({"station": ["ERI"], "onset": [T("2026-12-20 14:08")], "lake_effect": [True],
                        "n_signals": 3, "recovered": True, "synoptic": False, "onset_tmpc": -3.0,
                        "event_class": "lake_effect", "strict": False, "label_version": "v1"})
    pts = pd.DataFrame({"station": "ERI", "cycle": T("2026-12-20 12:00"), "fh": [1, 2, 3, 4],
                        "t850_c": [-22.0, -10.0, -8.0, -7.0]})
    temps = pd.DataFrame({"date": ["2026-12-20"], "lake": ["Lake Erie"], "temp_c": [2.0]})
    sec = pd.DataFrame({"station": ["ERI"], "lake_sector": ["[[250, 290]]"], "lakes": ['["Lake Erie"]']})
    out = pipeline.lake_final(cat, pts, temps, sec)
    assert out["lake_minus_850_c"].iloc[0] == pytest.approx(24.0) and out["lake_effect_final"].iloc[0]


def test_live_winter_months_are_refreshed():
    calls = []

    class C:
        def get(self, url, params=None, **kw):
            calls.append(params["sts"])
            class R:
                text = "station,station_name,valid(UTC)\n"
                url = "u"
            return R()
    import tempfile
    with tempfile.TemporaryDirectory(dir=r"D:\claude\scratch") as d:
        orig = download.raw_dir_for
        download.raw_dir_for = lambda w: Path(d)
        try:
            now = datetime(2027, 1, 10, tzinfo=UTC)   # Dec began 40 days ago: still filling in
            download.download_onemin(["AAA"], [2026], C(), now=now)
            download.download_onemin(["AAA"], [2026], C(), now=now)
        finally:
            download.raw_dir_for = orig
    # no fetch after month end + 7 days is on record (the fake writes no log), so every started
    # month is fetched again each time; Feb/Mar have not started yet
    assert calls.count("2026-11-01T00:00Z") == 2
    assert calls.count("2026-12-01T00:00Z") == 2 and calls.count("2027-01-01T00:00Z") == 2
    assert not any(c.startswith("2027-02") or c.startswith("2027-03") for c in calls)


# AI-assisted (Claude), 2026-11-30, see ai_log.md
def test_freeze_basis_route_to_the_holdout(fake_project, tmp_path):
    from squallnet.model import ModelConfig
    info = pipeline.train_all(cfg=ModelConfig(epochs=3, patience=2), log=lambda *_: None)
    src = Path(info["dir"])
    with pytest.raises(SystemExit, match="protocol"):
        pipeline.freeze_basis(src, log=lambda *_: None)            # protocol must exist first
    proto = config.RESULTS / pipeline.REVISION_PROTOCOL
    proto.write_text("pre-registered protocol\n")
    b = pipeline.freeze_basis(src, log=lambda *_: None)
    md = config.MODELS / Path(b["model_dir"]).name
    # network and LightGBM byte for byte; calibrators refitted on 2023 + 2024
    assert (md / "squallnet.pt").read_bytes() == (src / "squallnet.pt").read_bytes()
    assert (md / "gbm.pkl").read_bytes() == (src / "gbm.pkl").read_bytes()
    assert b["calibration_winters"] == [2023, 2024] and b["G2_pass_skill"] is False
    for key in ("thresholds_from_calibration", "thresholds_bias3_from_calibration",
                "thresholds_180_bias3_from_calibration"):
        assert set(b[key]) == {"model", "lightgbm", "ssp", "hrrr_vis", "hrrr_vis_n10", "hrrr_vis_n25", "persistence"}
    assert set(b["lead_time"]["thresholds_180_from_calibration"]) == set(b["thresholds_from_calibration"])
    with pytest.raises(SystemExit, match="once"):
        pipeline.freeze_basis(src, log=lambda *_: None)
    # freeze, then the one-time holdout score carries the pre-registered endpoints
    st_csv = config.PROCESSED / "stations_v1.csv"
    pd.DataFrame({"station": ["AAA"], "lat": [42.0], "lon": [-80.0], "covers_study": [True]}).to_csv(st_csv, index=False)
    (md / "freeze_record.json").write_text(json.dumps(live.freeze_record(md, st_csv, {"label_version": FINAL})))
    _holdout_features()
    bp = config.RESULTS / "tables" / pipeline.FREEZE_BASIS
    proto.write_text("edited after the fact\n")                     # a changed protocol is refused
    with pytest.raises(SystemExit, match="revision protocol"):
        season.holdout_score(md, bp, n_boot=10)
    proto.write_text("pre-registered protocol\n")
    r = season.holdout_score(md, bp, n_boot=20)
    e = r["revision_endpoints"]
    assert e["primary_ap_60"]["methods"]["ssp"]["model_minus_this_ci95"][0] <= e["primary_ap_60"]["methods"]["ssp"]["model_minus_this"]
    assert isinstance(e["primary_ap_60"]["success"], bool) and "key_secondary_ap_180" in e
    assert e["csi_bias3_60"]["methods"]["model"]["threshold"] == b["thresholds_bias3_from_calibration"]["model"]
    assert r["methods"]["model"]["threshold"] == b["thresholds_from_calibration"]["model"]


def test_bias_threshold_gives_the_requested_alarm_count():
    s = np.arange(100, dtype=float)
    y = np.zeros(100, bool); y[[99, 90, 50, 10]] = True               # 4 events
    thr = evaluate.bias_threshold(s, y, np.ones(100), 3.0)
    assert (s >= thr).sum() == 12
