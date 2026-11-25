# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Command line for Stage 1. Connor runs every command that touches real data.

From the project folder (PowerShell):
  $env:PYTHONPATH = "src"
  D:\\claude\\venvs\\squallnet\\Scripts\\python.exe -m squallnet.cli <command> ...
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timezone

import pandas as pd

from . import config


def cmd_stations(a):
    from .stations import fetch_v1
    t = fetch_v1()
    out = config.PROCESSED / "stations_v1.csv"
    t.to_csv(out, index=False)
    print(f"{len(t)} stations in ASOS1MIN for {config.V1_STATES}; "
          f"{int(t['covers_study'].sum())} cover 2020-21..2025-26 -> {out}")


def _stations(a):
    t = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    t = t[t["covers_study"]]
    return a.stations or t["station"].tolist()


def cmd_download(a):
    from .download import download_onemin
    n = download_onemin(_stations(a), a.winters)
    print(f"downloaded {n} new station-months")


def cmd_vis_calibrate(a):
    from . import visibility
    from .asos1min import parse_csv
    from .download import METAR_URL, metar_params, parse_metar_csv
    from .netclient import PoliteClient
    import gzip
    ms = datetime.strptime(a.month, "%Y-%m").replace(tzinfo=timezone.utc)
    w = config.winter_of(ms)
    config.assert_not_holdout([w])
    if w not in config.SPLITS["train"]:
        raise SystemExit(f"{a.month} is in winter {w}; calibrate on a training winter "
                         f"{config.SPLITS['train']} only")
    f = config.RAW_1MIN / a.station / f"{a.station}_{ms:%Y%m}.csv.gz"
    dummy = visibility.VisCalibration(1, 1, 1, 1)  # only the raw coefficient is used here
    with gzip.open(f, "rt") as fh:
        om = parse_csv(fh, cal=dummy)
    om = om.rename(columns={"vis_coeff": "coeff", "vis_nd": "nd"})[["coeff", "nd"]]
    ets = (ms + pd.offsets.MonthBegin(1)).to_pydatetime()
    text = PoliteClient().get(METAR_URL, metar_params(a.station, ms, ets)).text
    metar = parse_metar_csv(text)
    pairs = visibility.pair_with_metar(om, metar)
    cal = visibility.fit_calibration(pairs, source=f"{a.station} {a.month}")
    cal.save(config.PROCESSED / "vis_calibration.json")
    print(json.dumps({"calibration": cal.__dict__, "agreement": visibility.agreement(pairs, cal)}, indent=2, default=str))


def cmd_sectors(a):
    from .lakes import load_lake_polygons, sector_table
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    tab = sector_table(st[st["covers_study"]], load_lake_polygons(a.lakes), a.fetch_km)
    out = config.PROCESSED / "lake_sectors.csv"
    tab.to_csv(out, index=False)
    n = int((tab["lake_sector"] != "[]").sum())
    print(f"{n} of {len(tab)} stations have a lake sector (fetch {a.fetch_km} km) -> {out}")


def cmd_catalog(a):
    from collections import Counter
    from .catalog import build_catalog
    sec = pd.read_csv(config.PROCESSED / "lake_sectors.csv")
    full = sec[sec["lake_sector"] == json.dumps([[0.0, 360.0]])]
    if len(full):
        print(f"WARNING: full-circle lake sector at {full['station'].tolist()}; check these by hand")
    stats, cov = Counter(), []
    cat = build_catalog(_stations(a), a.winters, sector_table=sec, stats=stats, coverage_out=cov)
    out = config.PROCESSED / "catalog.parquet"
    cat.to_parquet(out, index=False)
    if cov:
        pd.concat(cov, ignore_index=True).to_parquet(config.PROCESSED / "onemin_coverage.parquet", index=False)
    (config.PROCESSED / "catalog_rejections.json").write_text(json.dumps(dict(stats), indent=2))
    print(f"{len(cat)} onsets, {int(cat['strict'].sum()) if len(cat) else 0} strict -> {out}")
    print("candidate rejections:", json.dumps(dict(stats)))


def cmd_g1(a):
    from .catalog import g1_counts
    from .handcheck import QUEUE_COLUMNS, load_csv, load_handcheck, precision_first
    cat = pd.read_parquet(config.PROCESSED / "catalog.parquet")
    rep = g1_counts(cat)
    versions = rep["label_version"]
    hc = load_handcheck(config.PROCESSED / "handcheck.csv")
    q = load_csv(config.PROCESSED / "handcheck_queue.csv", QUEUE_COLUMNS)
    hp = precision_first(hc, q, versions[0], 50) if len(versions) == 1 else None
    rep["handcheck_first_50"] = hp
    rep["G1_strict_ok"] = rep["strict_events"] >= 200
    rep["G1_precision_ok"] = bool(hp and hp["queue_positions"] >= 50 and hp["unjudged"] == 0
                                  and hp["true_squalls"] >= 40)
    rep["run_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(json.dumps(rep, indent=2, default=str))


def cmd_handcheck(a):
    from .handcheck import run_interactive
    run_interactive(config.PROCESSED / "catalog.parquet", config.PROCESSED / "handcheck_queue.csv",
                    config.PROCESSED / "handcheck.csv", a.n, a.seed)


def cmd_lake_tasks(a):
    from .pipeline import lake_tasks
    t = lake_tasks(pd.read_parquet(config.PROCESSED / "catalog.parquet"))
    out = config.PROCESSED / "lake_hrrr_tasks.csv"
    t.to_csv(out, index=False)
    print(f"{len(t)} HRRR files for provisional lake-effect onsets -> {out} (run the Colab notebook with this file)")


def cmd_lake_final(a):
    from .pipeline import lake_final
    cat = pd.read_parquet(config.PROCESSED / "catalog.parquet")
    pts = pd.concat([pd.read_parquet(p) for p in sorted(config.RAW_HRRR.glob("lake_*.parquet"))], ignore_index=True)
    out = lake_final(cat, pts, pd.read_csv(a.lake_temps), pd.read_csv(config.PROCESSED / "lake_sectors.csv"))
    path = config.PROCESSED / "catalog_final.parquet"
    out.to_parquet(path, index=False)
    print(json.dumps({"label_version": out["label_version"].iloc[0],
                      "lake_effect_provisional": int(out["lake_effect"].sum()),
                      "lake_effect_final": int(out["lake_effect_final"].sum()),
                      "lake_rule_unknown": int(out["lake_rule_unknown"].sum()),
                      "strict_events": int(out["strict"].sum()), "file": str(path)}, indent=2))
    print("Write this label_version in notebook.md and commit the label now (pre-registration).")


def cmd_sample_days(a):
    from .pipeline import make_day_sample
    cat = pd.read_parquet(config.PROCESSED / "catalog_final.parquet")
    d = make_day_sample(cat, a.winters, a.n_nonevent, a.seed)
    out = config.PROCESSED / "day_sample.csv"
    d.to_csv(out, index=False)
    print(f"{int(d['event_day'].sum())} event days + {int((~d['event_day']).sum())} sampled days -> {out}")


def cmd_hrrr_tasks(a):
    from .pipeline import hrrr_tasks
    d = pd.read_csv(config.PROCESSED / "day_sample.csv")
    t = hrrr_tasks(d)
    out = config.PROCESSED / "hrrr_tasks.csv"
    t.to_csv(out, index=False)
    print(f"{len(t)} HRRR files (cycle x forecast hour) to extract on Colab -> {out}")


def cmd_metar(a):
    from .download import download_metar_winter
    from .netclient import PoliteClient
    c = PoliteClient()
    n = sum(download_metar_winter(c, s, w) is not None for w in a.winters for s in _stations(a))
    print(f"downloaded {n} station-winters of METARs")


def cmd_features(a):
    from . import pipeline
    cat = pd.read_parquet(config.PROCESSED / "catalog_final.parquet")
    days = pd.read_csv(config.PROCESSED / "day_sample.csv", parse_dates=["day"])
    cov_p = config.PROCESSED / "onemin_coverage.parquet"
    cov = pd.read_parquet(cov_p) if cov_p.exists() else None
    if cov is None:
        print("WARNING: no onemin_coverage.parquet; station outages will look like 'no squall'")
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    st = st[st["covers_study"]]
    files = sorted(config.RAW_HRRR.glob(f"hrrr_w{a.winter}_*.parquet"))
    if not files:
        raise SystemExit(f"no HRRR point files for winter {a.winter} in {config.RAW_HRRR}")
    pts = pipeline.load_hrrr_points(files)
    df = pipeline.build_features(a.winter, days, cat, st, pipeline.load_metars(st.station, a.winter), pts,
                                 coverage=cov)
    out = pipeline.features_path(a.winter)
    df.to_parquet(out, index=False)
    print(f"{len(df)} station-hours, {int(df['y_60'].sum())} with onset within 60 min -> {out}")


def cmd_train(a):
    from .pipeline import train_all
    print(json.dumps(train_all(seed=a.seed), indent=2, default=str))


def cmd_g2(a):
    from .pipeline import g2_report
    r = g2_report(a.model_dir, a.attempt)
    print(json.dumps({k: r[k] for k in ("G2_pass_skill", "rows_used", "methods")}, indent=2, default=str))
    print("Also run the leakage test: pytest tests/test_features.py")


def cmd_live_run(a):
    from pathlib import Path
    from .live import run_once
    st_csv = config.PROCESSED / "stations_v1.csv"
    st = pd.read_csv(st_csv)
    st = st[st["covers_study"]]
    r = run_once(datetime.now(timezone.utc), st, a.model_dir, log_dir=Path(a.log_dir), stations_csv=st_csv)
    print(json.dumps(r, default=str))


def cmd_uptime(a):
    from .live import uptime
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    n = int(st["covers_study"].sum())
    r = uptime(a.log_dir, pd.Timestamp(a.start, tz="UTC").to_pydatetime(),
               pd.Timestamp(a.end, tz="UTC").to_pydatetime(), n, model_sha=a.model_sha)
    print(json.dumps(r, indent=2, default=str))


def cmd_freeze(a):
    from pathlib import Path
    from .live import freeze_record, sha256
    md = Path(a.model_dir)
    out = md / "freeze_record.json"
    if out.exists():
        raise SystemExit(f"{out} already exists: the model was frozen once. Do not re-freeze.")
    g2 = json.loads(Path(a.g2_report).read_text())
    if g2.get("model_sha256") != sha256(md / "squallnet.pt"):
        raise SystemExit("this model is not the one in the G2 report; freeze only the model that passed G2")
    if not g2.get("G2_pass_skill"):
        print("WARNING: the G2 report does not show a skill pass; check the gate decision in notebook.md")
    cat = config.PROCESSED / "catalog_final.parquet"
    extra = {"g2_report": Path(a.g2_report).name, "g2_report_sha256": sha256(Path(a.g2_report)),
             "label_version": pd.read_parquet(cat)["label_version"].iloc[0] if cat.exists() else None,
             "requirements_sha256": sha256(config.ROOT / "requirements.txt")}
    rec = freeze_record(md, config.PROCESSED / "stations_v1.csv", extra)
    out.write_text(json.dumps(rec, indent=2, default=str))
    print(json.dumps(rec, indent=2, default=str))
    print("Now (Connor): copy these files to models/frozen/ if they aren't there, write the hashes in\n"
          "notebook.md, commit, and tag the commit:  git tag -a model-v1-frozen -m \"frozen live model\"")

def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(prog="squallnet")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stations").set_defaults(f=cmd_stations)
    p = sub.add_parser("download"); p.add_argument("--winters", type=int, nargs="+", required=True)
    p.add_argument("--stations", nargs="*"); p.set_defaults(f=cmd_download)
    p = sub.add_parser("vis-calibrate"); p.add_argument("--station", required=True)
    p.add_argument("--month", required=True, help="YYYY-MM, already downloaded"); p.set_defaults(f=cmd_vis_calibrate)
    p = sub.add_parser("sectors"); p.add_argument("--lakes", required=True, help="lake polygons GeoJSON")
    p.add_argument("--fetch-km", type=float, default=50.0); p.set_defaults(f=cmd_sectors)
    p = sub.add_parser("catalog"); p.add_argument("--winters", type=int, nargs="+", default=config.HANDCHECK_WINTERS)
    p.add_argument("--stations", nargs="*"); p.set_defaults(f=cmd_catalog)
    sub.add_parser("g1-report").set_defaults(f=cmd_g1)
    p = sub.add_parser("handcheck")
    p.add_argument("--n", type=int, default=150, help="queue size, drawn once; G1 uses the first 50")
    p.add_argument("--seed", type=int, required=True, help="write the seed in notebook.md")
    p.set_defaults(f=cmd_handcheck)
    # ---- Stage 2 ----
    sub.add_parser("lake-tasks").set_defaults(f=cmd_lake_tasks)
    p = sub.add_parser("lake-final")
    p.add_argument("--lake-temps", required=True, help="CSV: date, lake, temp_c (e.g. GLSEA daily lake means)")
    p.set_defaults(f=cmd_lake_final)
    p = sub.add_parser("sample-days"); p.add_argument("--winters", type=int, nargs="+",
                                                      default=[2020, 2021, 2022, 2023, 2024])
    p.add_argument("--n-nonevent", type=int, default=40); p.add_argument("--seed", type=int, required=True)
    p.set_defaults(f=cmd_sample_days)
    p = sub.add_parser("hrrr-tasks"); p.set_defaults(f=cmd_hrrr_tasks)
    p = sub.add_parser("metar-download"); p.add_argument("--winters", type=int, nargs="+", required=True)
    p.add_argument("--stations", nargs="*"); p.set_defaults(f=cmd_metar)
    p = sub.add_parser("build-features"); p.add_argument("--winter", type=int, required=True)
    p.set_defaults(f=cmd_features)
    p = sub.add_parser("train"); p.add_argument("--seed", type=int, default=0); p.set_defaults(f=cmd_train)
    p = sub.add_parser("g2-report"); p.add_argument("--model-dir", required=True)
    p.add_argument("--attempt", type=int, required=True, choices=[1, 2]); p.set_defaults(f=cmd_g2)
    # ---- Stage 3 ----
    p = sub.add_parser("live-run"); p.add_argument("--model-dir", default=str(config.FROZEN))
    p.add_argument("--log-dir", default=str(config.LIVE_LOG)); p.set_defaults(f=cmd_live_run)
    p = sub.add_parser("uptime"); p.add_argument("--start", required=True); p.add_argument("--end", required=True)
    p.add_argument("--log-dir", nargs="+", required=True, help="one or more log folders (Actions, laptop)")
    p.add_argument("--model-sha", help="count only rows from this (frozen) model"); p.set_defaults(f=cmd_uptime)
    p = sub.add_parser("freeze"); p.add_argument("--model-dir", required=True)
    p.add_argument("--g2-report", required=True, help="results/tables/g2_attemptN.json of the model that passed")
    p.set_defaults(f=cmd_freeze)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    sys.exit(main())
