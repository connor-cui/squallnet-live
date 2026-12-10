# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Command line. Connor runs every command that touches real data.

From the project folder (PowerShell):
  $env:PYTHONPATH = "src"
  D:\\claude\\venvs\\squallnet\\Scripts\\python.exe -m squallnet.cli <command> ...

`--holdout` (on catalog, lake-tasks, lake-final, sample-days, hrrr-tasks,
build-features) works on the held-out 2025-26 winter only, keeps every file in
data/holdout_2025_26/, and uses the FROZEN label. Then `holdout-score` scores
it once.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from . import config

HOLDOUT_W = config.SPLITS["holdout"][0]


# ---------- helpers ----------------------------------------------------------
def _base(a) -> Path:
    """Folder for catalog/day-sample/task files: processed/ or the holdout folder."""
    return config.HOLDOUT if getattr(a, "holdout", False) else config.PROCESSED


def _hrrr_dir(a) -> Path:
    return (config.HOLDOUT / "hrrr_points") if getattr(a, "holdout", False) else config.RAW_HRRR


def _stations(a):
    t = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    t = t[t["covers_study"]]
    return a.stations or t["station"].tolist()


def _holdout_banner(a):
    if getattr(a, "holdout", False):
        print(f"HOLDOUT MODE: winter {HOLDOUT_W}-{HOLDOUT_W - 1999}; files in {config.HOLDOUT}. "
              "Do not look at these results or events until holdout-score.")


# ---------- Stage 1 ----------------------------------------------------------
def cmd_stations(a):
    from .stations import fetch_v1
    t = fetch_v1()
    out = config.PROCESSED / "stations_v1.csv"
    t.to_csv(out, index=False)
    print(f"{len(t)} stations in ASOS1MIN for {config.V1_STATES}; "
          f"{int(t['covers_study'].sum())} cover 2020-21..2025-26 -> {out}")


def cmd_probe(a):
    from .netclient import PoliteClient
    from .stations import apply_probe, probe_onemin
    path = config.PROCESSED / "stations_v1.csv"
    t = pd.read_csv(path)
    probe = probe_onemin(PoliteClient(), t["station"].tolist())
    probe.to_csv(config.PROCESSED / "onemin_probe.csv", index=False)
    t2 = apply_probe(t, probe)
    t2.to_csv(path, index=False)
    print(f"{int(t2['covers_study'].sum())} of {len(t2)} stations have 1-minute data on at least one probe day -> {path}")


def cmd_download(a):
    from .download import download_onemin
    n = download_onemin(_stations(a), a.winters)
    print(f"downloaded {n} new station-months")


def _vis_pairs(client, spec: str):
    """'STN:YYYY-MM' -> METAR/1-minute pairs (downloads the month if needed).
    Only training-winter months may be used."""
    import gzip
    from . import visibility
    from .asos1min import cache_path, parse_csv
    from .download import METAR_URL, download_station_month, metar_params, parse_metar_csv
    st, month = spec.split(":")
    ms = datetime.strptime(month, "%Y-%m").replace(tzinfo=timezone.utc)
    w = config.winter_of(ms)
    config.assert_not_holdout([w])
    if w not in config.SPLITS["train"]:
        raise SystemExit(f"{spec} is in winter {w}; calibrate on training winters {config.SPLITS['train']} only")
    download_station_month(client, st, ms, config.RAW_1MIN)
    with gzip.open(cache_path(config.RAW_1MIN, st, ms), "rt") as fh:
        om = parse_csv(fh, cal=visibility.VisCalibration(1, 1, 1, 1))  # only the raw coefficient is used
    om = om.rename(columns={"vis_coeff": "coeff", "vis_nd": "nd"})[["coeff", "nd"]]
    ets = (pd.Timestamp(ms) + pd.offsets.MonthBegin(1)).to_pydatetime()
    import io
    raw = pd.read_csv(io.StringIO(client.get(METAR_URL, metar_params(st, ms, ets, data=("vsby", "metar"))).text),
                      dtype=str, keep_default_na=False)
    # Only fully automated reports (keyword AUTO): at staffed airports the METAR
    # visibility is a human observer's prevailing visibility, not this sensor's
    # (found 2026-11-25: DTW/ROC/BUF have 0% AUTO and match the sensor poorly;
    # ERI's AUTO reports match 100% within one reporting step).
    raw = raw[raw["metar"].str.contains(r"\bAUTO\b")]
    metar = parse_metar_csv(raw[["station", "valid", "vsby"]].to_csv(index=False)) if len(raw) else \
        pd.DataFrame(columns=["vis_mi"], index=pd.DatetimeIndex([], tz="UTC"))
    pairs = visibility.pair_with_metar(om, metar)
    return pairs.assign(source=spec)


def cmd_vis_calibrate(a):
    from . import visibility
    from .netclient import PoliteClient
    c = PoliteClient()
    parts = [_vis_pairs(c, s) for s in a.fit]
    for s, p in zip(a.fit, parts):
        print(f"{s}: {len(p)} AUTO METAR pairs")
    fit = pd.concat([p for p in parts if len(p)], ignore_index=True)
    cal = visibility.fit_calibration(fit, source=" ".join(a.fit))
    report = {"calibration": cal.__dict__, "fit_agreement": visibility.agreement(fit, cal),
              "validation": {s: visibility.agreement(_vis_pairs(c, s), cal) for s in (a.validate or [])},
              "note": "fitted and checked on AUTO METARs only (sensor-only reports)"}
    cal.save(config.PROCESSED / "vis_calibration.json")
    (config.PROCESSED / "vis_calibration_report.json").write_text(json.dumps(report, indent=2, default=str))
    print(json.dumps(report, indent=2, default=str))

def cmd_sectors(a):
    from .lakes import load_lake_polygons, sector_table
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    tab = sector_table(st[st["covers_study"]], load_lake_polygons(a.lakes), a.fetch_km)
    out = config.PROCESSED / "lake_sectors.csv"
    tab.to_csv(out, index=False)
    n = int((tab["lake_sector"] != "[]").sum())
    print(f"{n} of {len(tab)} stations have a lake sector (fetch {a.fetch_km} km) -> {out}")


def cmd_lake_zone_table(a):
    """Stage 2 lake-zone sensitivity (in-sample guide). AI-assisted (Claude), 2026-11-27."""
    from . import lakezone
    from .lakes import load_lake_polygons, sector_table
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    st = st[st["covers_study"]]
    files, polys = {}, None
    for km in lakezone.REACHES_KM:
        f = config.INTERIM / f"lake_sectors_{km}km.csv"
        if not f.exists():
            polys = polys or load_lake_polygons(a.lakes)
            f.parent.mkdir(parents=True, exist_ok=True)
            sector_table(st, polys, km).to_csv(f, index=False)
        files[km] = f
    tab = lakezone.run(pd.read_parquet(config.PROCESSED / "catalog.parquet"), files)
    out = config.RESULTS / "stage2_lake_zone_table.csv"
    tab.to_csv(out, index=False)
    print(tab.to_string(index=False))
    print("rule pick:", lakezone.pick(tab).to_dict(), "->", out)


def cmd_catalog(a):
    from collections import Counter
    from .catalog import build_catalog
    _holdout_banner(a)
    sec = pd.read_csv(config.PROCESSED / "lake_sectors.csv")
    full = sec[sec["lake_sector"] == json.dumps([[0.0, 360.0]])]
    if len(full):
        print(f"WARNING: full-circle lake sector at {full['station'].tolist()}; check these by hand")
    if a.holdout and a.live:
        raise SystemExit("use --holdout or --live, not both")
    winters = [HOLDOUT_W] if a.holdout else (config.SPLITS["live"] if a.live else a.winters)
    stats, cov = Counter(), []
    cat = build_catalog(_stations(a), winters, sector_table=sec, stats=stats, coverage_out=cov,
                        allow_holdout=a.holdout)
    if a.holdout or a.live:   # holdout and live winters carry the SAME (frozen) label as training
        train_cat = config.PROCESSED / "catalog.parquet"
        tc = pd.read_parquet(train_cat) if train_cat.exists() else pd.DataFrame()
        # after radar-label the training catalog keeps the station-only hash separately
        vcol = "station_label_version" if "station_label_version" in tc.columns else "label_version"
        v_train = set(tc[vcol]) if len(tc) else set()
        if len(cat) and set(cat["label_version"]) != v_train:
            raise SystemExit("holdout label_version differs from the training catalog: label, "
                             "calibration or lake table changed since the freeze")
    base = _base(a)
    base.mkdir(parents=True, exist_ok=True)
    sfx = "_live" if a.live else ""          # never overwrite the training catalog
    out = base / f"catalog{sfx}.parquet"
    cat.to_parquet(out, index=False)
    if cov:
        pd.concat(cov, ignore_index=True).to_parquet(base / f"onemin_coverage{sfx}.parquet", index=False)
    (base / f"catalog_rejections{sfx}.json").write_text(json.dumps(dict(stats), indent=2))
    if a.holdout:
        print(f"holdout catalog written -> {out} (counts not shown, on purpose)")
    else:
        print(f"{len(cat)} onsets, {int(cat['strict'].sum()) if len(cat) else 0} strict -> {out}")
        print("candidate rejections:", json.dumps(dict(stats)))


def cmd_radar_label(a):
    """Radar-confirmed label (G1 round 4): fetch composite crops for station-strict
    events, apply radar.RadarRule, rewrite the catalog. The station-only catalog
    is kept as catalog*_station.parquet. AI-assisted (Claude), 2026-11-26."""
    from . import radar
    from .netclient import PoliteClient
    _holdout_banner(a)
    base = _base(a)
    sfx = "_live" if a.live else ""
    path = base / f"catalog{sfx}.parquet"
    cat = pd.read_parquet(path)
    if "station_label_version" in cat.columns:
        raise SystemExit(f"{path.name} already has the radar rule; rebuild it with `catalog` first")
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    coords = {s: (la, lo) for s, la, lo in zip(st["station"], st["lat"], st["lon"])}
    strict = cat[cat["strict"].astype(bool)]
    # Audit fixes 2026-11-27: test every event that passes the station rules except
    # the lake rule (the Stage-2 lake rule may release some); recheck all-zero crops
    # for blank (outage) frames; holdout crops stay in the holdout folder.
    tested = radar.candidates(cat)
    root = (config.HOLDOUT / "radar_crops") if a.holdout else radar.CROP_DIR
    need = radar.needs(tested, coords)
    client = PoliteClient(pause_s=2.5)
    got = radar.fetch_crops(client, need, root=root, missing_log=root / "missing_frames.txt")
    got.update(radar.recheck_blank(client, need, root=root))
    feats = radar.event_features(tested, coords, root=root)
    out = radar.apply_radar_rule(cat, feats)
    if a.holdout or a.live:
        tc = pd.read_parquet(config.PROCESSED / "catalog.parquet")
        if len(out) and set(out["label_version"]) != set(tc["label_version"]):
            raise SystemExit("radar label_version differs from the training catalog")
    cat.to_parquet(base / f"catalog{sfx}_station.parquet", index=False)
    out.to_parquet(path, index=False)
    if a.holdout:
        print(f"holdout radar label written -> {path} (counts not shown, on purpose)")
        return
    print(json.dumps({"frames": got, "station_strict": int(len(strict)),
                      "strict": int(out["strict"].sum()),
                      "station_strict_classes": out.loc[strict.index, "event_class"].value_counts().to_dict(),
                      "radar_tested": int(len(tested)),
                      "lake_candidates_radar": out.loc[tested.index.difference(strict.index),
                                                       "radar_class"].value_counts().to_dict(),
                      "label_version": sorted(out["label_version"].unique().tolist())}, indent=2))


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


# ---------- Stage 2 ----------------------------------------------------------
def cmd_handcheck_blind(a):
    """Draw the G1 queue and the near-miss side samples ONCE, shuffle them into
    one blind queue. Refuses to redraw for the same label version."""
    from .handcheck import BLIND_COLUMNS, make_blind, make_queue, make_side_queue
    cat = pd.read_parquet(config.PROCESSED / "catalog.parquet")
    versions = cat["label_version"].unique()
    if len(versions) != 1:
        raise SystemExit(f"catalog mixes label versions {list(versions)}")
    if a.round > 1:  # AI-assisted (Claude), 2026-11-26: fresh draw for a revised label
        return _handcheck_blind_round(a, cat, versions)
    bp = config.PROCESSED / "handcheck_blind.csv"
    if bp.exists() and set(pd.read_csv(bp)["label_version"]) == set(versions):
        print(f"{bp} already drawn for this label version; reusing it"); return
    g1 = make_queue(cat, a.n, a.seed)
    side = make_side_queue(cat, a.side, a.seed + 1)
    g1.to_csv(config.PROCESSED / "handcheck_queue.csv", index=False)
    side.to_csv(config.PROCESSED / "handcheck_side_queue.csv", index=False)
    b = make_blind(g1, side, a.seed + 2)
    b.to_csv(bp, index=False)
    print(f"blind queue: {len(b)} events ({len(g1)} G1, {len(side)} side) -> {bp}")


def _handcheck_blind_round(a, cat, versions):
    """Round k >= 2: G1 events only, excluding every event judged in earlier
    rounds, skipping events with no radar at onset. Never overwrites a round."""
    from .handcheck import make_blind, make_queue_checked, radar_available, round_paths
    from .netclient import PoliteClient
    paths = round_paths(a.round)
    if paths["blind"].exists():
        print(f"{paths['blind']} already drawn; reusing it"); return
    earlier = [pd.read_csv(round_paths(k)["blind"]) for k in range(1, a.round)
               if round_paths(k)["blind"].exists()]
    exclude = pd.concat(earlier, ignore_index=True) if earlier else None
    client = PoliteClient(pause_s=2.5)
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    coords = dict(zip(st["station"], zip(st["lat"], st["lon"])))
    q, skipped = make_queue_checked(cat, a.n, a.seed, exclude, lambda t: radar_available(client, t),
                                    coords=coords)
    q.to_csv(paths["queue"], index=False)
    skipped.to_csv(paths["skipped"], index=False)
    b = make_blind(q, None, a.seed + 2)
    b.to_csv(paths["blind"], index=False)
    print(f"round {a.round}: {len(b)} G1 events (excluded storms of {0 if exclude is None else len(exclude)} judged earlier, "
          f"skipped {len(skipped)} with no radar) -> {paths['blind']}")


def cmd_handcheck_panels(a):
    from .handcheck import round_paths
    from .netclient import PoliteClient
    from .panels import build_panels
    paths = round_paths(a.round)
    b = pd.read_csv(paths["blind"])
    if a.first:
        b = b.head(a.first)
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    out = build_panels(b, st, paths["panels"], PoliteClient(pause_s=2.5))
    print(f"{len(out)} panels in {paths['panels']}")


def cmd_handcheck_results(a):
    """Unblinded G1 result for one round (run only after every verdict is in)."""
    from .handcheck import blind_results, round_paths
    paths = round_paths(a.round)
    b, v = pd.read_csv(paths["blind"]), pd.read_csv(paths["verdicts"])
    if set(b["blind_id"]) - set(v["blind_id"]):
        raise SystemExit("not every blind id has a verdict yet; finish judging before unblinding")
    rep = blind_results(b, v)
    rep["label_versions"] = sorted(b["label_version"].unique())
    # AI-assisted (Claude), 2026-11-27, see ai_log.md: the bar is 80% of the events
    # drawn (40/50; 34/42 when the storm exclusion leaves fewer, see handcheck_criteria.md).
    from .handcheck import g1_needed, wilson
    n, k = rep["g1"]["queue_positions"], rep["g1"]["true_squalls"]
    rep["g1"]["needed"] = g1_needed(n)
    rep["g1"]["wilson95"] = wilson(k, n)
    rep["G1_precision_ok"] = n > 0 and k >= g1_needed(n)
    rep["run_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(json.dumps(rep, indent=2, default=str))


# ---------- Connor's blind label audit (AI-assisted (Claude), 2026-12-06, see ai_log.md) ----------
def cmd_label_audit_draw(a):
    """Draw the audit once from the frozen catalog with Connor's seed."""
    from . import labelaudit as la
    from .handcheck import radar_available
    cat_p = config.PROCESSED / "catalog_final.parquet"
    cov_p = config.PROCESSED / "onemin_coverage.parquet"
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    has_radar = None
    if not a.no_radar_check:
        from .netclient import PoliteClient
        client = PoliteClient(pause_s=2.5)
        has_radar = lambda t: radar_available(client, t)  # noqa: E731
    m, skipped = la.draw(pd.read_parquet(cat_p), pd.read_parquet(cov_p) if cov_p.exists() else None,
                         st["station"].tolist(), a.seed, a.n_events, a.n_nonstrict, a.n_random,
                         has_radar=has_radar)
    counts = {"events": a.n_events, "nonstrict": a.n_nonstrict, "random": a.n_random,
              "radar_check": not a.no_radar_check}
    rec = la.write_draw(m, skipped, a.seed, counts, cat_p)
    print(f"audit drawn: {rec['n_items']} ids (C001-C{rec['n_items']:03d}), {rec['n_radar_skipped']} skipped "
          f"for missing radar. Record: {la.audit_paths()['record']}. "
          "Don't open the hidden map; build the panels next.")


def cmd_label_audit_panels(a):
    from . import labelaudit as la
    from .netclient import PoliteClient
    from .panels import build_panels
    paths = la.audit_paths()
    m = la.load_map(paths)[["blind_id", "station", "onset"]]       # panels show only the id
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    out = build_panels(m, st, paths["panels"], PoliteClient(pause_s=2.5))
    print(f"{len(out)} panels in {paths['panels']}")


def cmd_label_audit_verdict(a):
    from . import labelaudit as la
    rater = getattr(a, "rater", "connor") or "connor"
    la.record_verdict(a.id, a.verdict, a.note or "", rater=rater)
    print(f"{a.id}: {a.verdict} recorded" + ("" if rater == "connor" else f" (rater {rater})"))


def cmd_label_audit_results(a):
    from . import labelaudit as la
    print(json.dumps(la.results(), indent=2, default=str))


def cmd_lake_tasks(a):
    from .pipeline import lake_tasks
    _holdout_banner(a)
    sfx = "_live" if getattr(a, "live", False) else ""   # live season: run after it ends
    t = lake_tasks(pd.read_parquet(_base(a) / f"catalog{sfx}.parquet"))
    # Lake-surface points (AI-assisted (Claude), 2026-11-27): static, so kept in processed/.
    lp = config.PROCESSED / "lake_points.csv"
    if not lp.exists():
        from .lakepoints import lake_points
        from .lakes import load_lake_polygons
        lake_points(load_lake_polygons(Path(a.lakes))).to_csv(lp, index=False)
        print(f"lake surface points -> {lp}")
    out = _base(a) / f"lake_hrrr_tasks{sfx}.csv"
    t.to_csv(out, index=False)
    if a.holdout:
        print(f"holdout lake tasks written -> {out}"); return
    print(f"{len(t)} HRRR files for provisional lake-effect onsets -> {out} (run the Colab notebook with this file)")


def cmd_lake_final(a):
    from .pipeline import lake_final
    _holdout_banner(a)
    sfx = "_live" if a.live else ""
    cat = pd.read_parquet(_base(a) / f"catalog{sfx}.parquet")
    if a.live and not a.hrrr_archive:
        raise SystemExit("--live needs --hrrr-archive <live-data>/live/archive/hrrr")
    if a.live:   # live season: HRRR values archived by every live run
        files = sorted(Path(a.hrrr_archive).glob("hrrr_*.parquet"))
    else:
        files = sorted(_hrrr_dir(a).glob("lake_*.parquet"))
    pts = pd.concat([pd.read_parquet(p) for p in files], ignore_index=True) if files else \
        pd.DataFrame(columns=["station", "cycle", "TMP:850 mb"])
    out = lake_final(cat, pts, pd.read_csv(a.lake_temps), pd.read_csv(config.PROCESSED / "lake_sectors.csv"))
    path = _base(a) / f"catalog{sfx}_final.parquet"
    out.to_parquet(path, index=False)
    if a.holdout:
        lk = out["lake_effect"].astype(bool)
        known = 1 - out.loc[lk, "lake_rule_unknown"].mean() if lk.any() else 1.0
        print(f"holdout final catalog written -> {path}; share of lake candidates with known "
              f"temperatures: {known:.0%} (if low, the lake-temperature file may not cover 2025-26)")
        return
    print(json.dumps({"label_version": out["label_version"].iloc[0],
                      "lake_effect_provisional": int(out["lake_effect"].sum()),
                      "lake_effect_final": int(out["lake_effect_final"].sum()),
                      "lake_rule_unknown": int(out["lake_rule_unknown"].sum()),
                      "strict_events": int(out["strict"].sum()), "file": str(path)}, indent=2))
    print("Write this label_version in notebook.md and commit the label now (pre-registration).")


def cmd_sample_days(a):
    from .pipeline import make_day_sample
    _holdout_banner(a)
    cat = pd.read_parquet(_base(a) / "catalog_final.parquet")
    winters = [HOLDOUT_W] if a.holdout else a.winters
    cov_p = _base(a) / "onemin_coverage.parquet"
    cov = pd.read_parquet(cov_p) if cov_p.exists() else None
    d = make_day_sample(cat, winters, a.n_nonevent, a.seed, allow_holdout=a.holdout, coverage=cov)
    out = _base(a) / "day_sample.csv"
    d.to_csv(out, index=False)
    if a.holdout:
        print(f"holdout day sample written -> {out}"); return
    print(", ".join(f"{k}: {v}" for k, v in d["stratum"].value_counts().items()) + f" days -> {out}")


def cmd_hrrr_tasks(a):
    from .pipeline import hrrr_tasks
    d = pd.read_csv(_base(a) / "day_sample.csv")
    t = hrrr_tasks(d)
    out = _base(a) / "hrrr_tasks.csv"
    t.to_csv(out, index=False)
    if a.holdout:
        print(f"holdout HRRR tasks written -> {out}"); return
    print(f"{len(t)} HRRR files (cycle x forecast hour) to extract on Colab -> {out}")


def cmd_hrrr_extract(a):
    from .hrrr_runner import run_tasks
    from . import hrrr
    tasks = pd.read_csv(_base(a) / a.tasks, parse_dates=["cycle"])
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    st = st[st["covers_study"]][["station", "lat", "lon"]]
    out = _hrrr_dir(a)
    # Lake files (AI-assisted (Claude), 2026-11-27): only the lake-rule fields, at the
    # stations plus the lake-surface points. Chosen by the task file name.
    lake = Path(a.tasks).name.startswith("lake_")
    if lake:
        lp = pd.read_csv(config.PROCESSED / "lake_points.csv")
        st = pd.concat([st, lp[["station", "lat", "lon"]]], ignore_index=True)
    r = run_tasks(tasks, st, out, workers=a.workers, time_budget_min=a.minutes,
                  wanted=hrrr.LAKE_WANTED if lake else hrrr.WANTED)
    print(json.dumps(r))


def cmd_colab_bundle(a):
    """Zip for the Colab HRRR run. AI-assisted (Claude), 2026-11-27, see ai_log.md."""
    from .colab import make_bundle
    base = "data/holdout_2025_26" if a.holdout else "data/processed"
    out = Path(a.out)
    names = make_bundle(config.ROOT, out, [f"{base}/{t}" for t in a.tasks])
    print(f"{len(names)} files -> {out} ({out.stat().st_size / 1e6:.1f} MB). Upload it to Google Drive "
          "(My Drive), then run notebooks/hrrr_extract.ipynb on Colab.")


def cmd_hrrr_import(a):
    """Bring the Colab result zips into the project. AI-assisted (Claude), 2026-11-27."""
    from .colab import import_results
    zips = sorted(p for z in a.zips for p in (Path(z).glob("part_*.zip") if Path(z).is_dir() else [Path(z)]))
    n = import_results(zips, _hrrr_dir(a))
    print(f"{n} new result files from {len(zips)} zips -> {_hrrr_dir(a)}")


def cmd_metar(a):
    from .download import download_metar_winter
    from .netclient import PoliteClient
    c = PoliteClient()
    n = sum(download_metar_winter(c, s, w) is not None for w in a.winters for s in _stations(a))
    print(f"downloaded {n} station-winters of METARs")


# AI-assisted (Claude), 2026-11-27, see ai_log.md
def cmd_sqw(a):
    from .download import download_sqw_winter
    from .netclient import PoliteClient
    c = PoliteClient()
    for w in a.winters:
        p = download_sqw_winter(c, w, holdout=a.holdout)
        print(w, "already there" if p is None else f"saved {p}")


def cmd_provenance(a):
    """AI-assisted (Claude), 2026-11-27, see ai_log.md."""
    from .provenance import write_all
    for d, n in write_all().items():
        print(f"{d}: {n} files -> data/provenance/{d}_manifest.csv")


def cmd_ssp_check(a):
    """AI-assisted (Claude), 2026-11-30, see ai_log.md."""
    from .sspcheck import run
    print(json.dumps(run(), indent=1, default=str))


def cmd_features(a):
    from . import pipeline
    _holdout_banner(a)
    winter = HOLDOUT_W if a.holdout else a.winter
    if winter is None:
        raise SystemExit("give --winter (or --holdout)")
    base = _base(a)
    cat = pd.read_parquet(base / "catalog_final.parquet")
    if a.holdout:   # same FINAL label definition as training
        v_train = set(pd.read_parquet(config.PROCESSED / "catalog_final.parquet")["label_version"])
        if len(cat) and set(cat["label_version"]) != v_train:
            raise SystemExit("holdout final label differs from the training final label")
    days = pd.read_csv(base / "day_sample.csv", parse_dates=["day"])
    cov_p = base / "onemin_coverage.parquet"
    cov = pd.read_parquet(cov_p) if cov_p.exists() else None
    if cov is None:
        print("WARNING: no onemin_coverage.parquet; station outages will look like 'no squall'")
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    st = st[st["covers_study"]]
    files = sorted(_hrrr_dir(a).glob(f"hrrr_w{winter}_*.parquet"))
    if not files:
        raise SystemExit(f"no HRRR point files for winter {winter} in {_hrrr_dir(a)}")
    pts = pipeline.load_hrrr_points(files)
    df = pipeline.build_features(winter, days, cat, st, pipeline.load_metars(st.station, winter), pts,
                                 coverage=cov, allow_holdout=a.holdout)
    out = pipeline.features_path(winter)
    df.to_parquet(out, index=False)
    print(f"{len(df)} station-hours -> {out}" if a.holdout else
          f"{len(df)} station-hours, {int(df['y_60'].sum())} with onset within 60 min -> {out}")


def cmd_train(a):
    from .model import ModelConfig
    from .pipeline import train_all
    # --seeds / --no-upstream: AI-assisted (Claude), 2026-11-30, see ai_log.md
    seeds = [int(x) for x in a.seeds.split(",")] if a.seeds else None
    cfg = ModelConfig(seed=a.seed, use_upstream=not a.no_upstream)
    print(json.dumps(train_all(cfg=cfg, seed=a.seed, seeds=seeds), indent=2, default=str))


def cmd_cv_select(a):
    # AI-assisted (Claude), 2026-11-30, see ai_log.md
    from .pipeline import cv_select
    out = config.RESULTS / "tables" / "g2_attempt2_cv.json"
    if out.exists():
        raise SystemExit(f"{out} exists: the pre-registered selection was already run once.")
    r = cv_select()
    out.write_text(json.dumps(r, indent=2, default=str))
    print(json.dumps({k: r[k] for k in ("summary", "chosen", "ranking")}, indent=2, default=str))
    print(f"wrote {out}")


def cmd_mrms_fetch(a):
    # AI-assisted (Claude), 2026-12-10, see ai_log.md: radar frames for the development day sample
    from . import mrms
    from .netclient import PoliteClient
    from .pipeline import _guard
    dev = config.SPLITS["train"] + config.SPLITS["calibrate"] + config.SPLITS["g2_check"]
    if a.winter not in dev:
        raise SystemExit(f"winter {a.winter} is not a development winter {dev}")
    _guard([a.winter])                                   # never the holdout or live winters
    days = pd.read_csv(config.PROCESSED / "day_sample.csv")
    days = days[days["winter"] == a.winter]["day"]
    root = mrms.RAW_DIR / f"w{a.winter}"
    idx = mrms.fetch_days(PoliteClient(pause_s=0.2, backoff_s=10, max_retries=4), days, root=root)
    print(idx["status"].value_counts().to_dict())


def cmd_radar_features(a):
    # AI-assisted (Claude), 2026-12-10, see ai_log.md
    from .radarfx import build_winter, path_for
    t = build_winter(a.winter)
    print(f"{len(t)} rows -> {path_for(a.winter)}; radar missing in {t['radar_cov10'].isna().mean():.1%}")


def cmd_radar_screen(a):
    # AI-assisted (Claude), 2026-12-10, see ai_log.md (campaign R2)
    from . import challenger, radareval
    r = radareval.screen(challenger.load_frames(radar=True))
    for h, t in r["horizons"].items():
        print(f"h={h}: positives {t['positives']}, SSP {t.get('baseline_ssp', float('nan')):.4f}, "
              f"v1 {t['v1_oof']:.4f}, radar-only LightGBM {t['radar_only_lgbm_oof']:.4f}")
        for c, v in list(t["features"].items())[:8]:
            print(f"   {c:24s} +{v['ap_plus']:.4f} -{v['ap_minus']:.4f} missing {v['missing']:.2f}")
    print("-> results/challengers/radar_screen.json")


def cmd_alt_targets(a):
    # AI-assisted (Claude), 2026-12-10, see ai_log.md (campaign R6-R8, report only)
    from . import challenger, radareval
    frames = challenger.load_frames(radar=a.radar)
    radareval.alt_targets(frames, a.names.split(","), seeds=tuple(int(x) for x in a.seeds.split(",")),
                          n_boot=a.n_boot, tag=a.tag)
    print(f"-> results/challengers/radar_alt_targets_{a.tag}.json")


def cmd_freeze_basis(a):
    # AI-assisted (Claude), 2026-11-30, see ai_log.md (results/stage2_revision_protocol.md)
    from .pipeline import freeze_basis
    r = freeze_basis(Path(a.model_dir))
    print(json.dumps({k: r[k] for k in ("model_dir", "model_sha256", "calibration_winters",
                                        "thresholds_from_calibration", "thresholds_bias3_from_calibration",
                                        "development_average_precision_60")}, indent=2, default=str))


def cmd_g2(a):
    from .pipeline import g2_report
    r = g2_report(a.model_dir, a.attempt)
    print(json.dumps({k: r[k] for k in ("G2_pass_skill", "rows_used", "methods")}, indent=2, default=str))
    print("Also run the leakage test: pytest tests/test_features.py")


# ---------- Stage 3 ----------------------------------------------------------
def cmd_live_run(a):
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
    from .live import freeze_record, sha256
    md = Path(a.model_dir)
    out = md / "freeze_record.json"
    if out.exists():
        raise SystemExit(f"{out} already exists: the model was frozen once. Do not re-freeze.")
    g2 = json.loads(Path(a.g2_report).read_text())
    if g2.get("model_sha256") != sha256(md / "squallnet.pt"):
        raise SystemExit("this model is not the one in the G2 report; freeze only the model that passed G2")
    if g2.get("basis") == "stage2_revision":
        print("NOTE: G2 failed on both attempts; freezing under results/stage2_revision_protocol.md "
              "(freeze basis). Record this in notebook.md.")
    elif not g2.get("G2_pass_skill"):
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


# ---------- Stage 4 ----------------------------------------------------------
def cmd_lake_temps(a):
    from .glsea import lake_temps_from_files
    # One product for every winter: the product is stated with --product
    # (required) and recorded in every row; file names are not trusted to tell.
    df = lake_temps_from_files(a.files, a.product)
    df.to_csv(a.out, index=False)
    print(f"{df['date'].nunique()} days x {df['lake'].nunique()} lakes ({df['date'].min()} .. {df['date'].max()}) -> {a.out}")


def cmd_lake_temps_hrrr(a):
    """Lake surface temperatures from the lake HRRR files (GLSEA unreachable).
    AI-assisted (Claude), 2026-11-27, see ai_log.md."""
    from .pipeline import lake_temps_from_hrrr, static_land_points
    files = sorted(_hrrr_dir(a).glob("lake_*.parquet"))
    if not files:
        raise SystemExit(f"no lake_*.parquet files in {_hrrr_dir(a)}; run hrrr-extract --tasks lake_hrrr_tasks.csv")
    rows = pd.concat([pd.read_parquet(p) for p in files], ignore_index=True)
    lp = pd.read_csv(config.PROCESSED / "lake_points.csv")
    # fixed land list: made once from the training-winter files, reused for holdout and live
    lf = config.PROCESSED / "lake_points_land.csv"
    if not lf.exists():
        if a.holdout:
            raise SystemExit(f"{lf} is missing; run lake-temps-hrrr on the training files first")
        pd.DataFrame({"station": static_land_points(rows, lp)}).to_csv(lf, index=False)
        print(f"fixed land points -> {lf}")
    land = pd.read_csv(lf)["station"].tolist()
    df = lake_temps_from_hrrr(rows, lp, land)
    out = _base(a) / "lake_temps_hrrr.csv"
    df.to_csv(out, index=False)
    if a.holdout:
        print(f"holdout lake temperatures written -> {out}"); return
    print(f"{df['cycle'].nunique()} cycles x {df['lake'].nunique()} lakes from {len(files)} files -> {out}")
    print(df.groupby("lake")[["temp_c", "ice_frac", "n_points", "unknown_frac"]].describe().round(2).T.to_string())


def cmd_live_score(a):
    from .season import weekly_score
    cat = pd.read_parquet(Path(a.catalog))
    cov = pd.read_parquet(Path(a.coverage))
    g2 = json.loads(Path(a.g2_report).read_text())
    freeze = json.loads((Path(a.model_dir) / "freeze_record.json").read_text())
    import hashlib
    # the report must be the one in the freeze record (AI-assisted (Claude), 2026-12-06, see ai_log.md)
    g2_sha = hashlib.sha256(Path(a.g2_report).read_bytes()).hexdigest()
    r = weekly_score(a.log_dir, cat, cov, g2, freeze, pd.Timestamp(a.start, tz="UTC"),
                     pd.Timestamp(a.end, tz="UTC"), lamp_dir=Path(a.lamp_dir) if a.lamp_dir else None,
                     g2_report_sha256=g2_sha)
    out = config.RESULTS / "tables" / f"live_{a.start}_{a.end}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(r, indent=2, default=str))
    print(json.dumps({k: r.get(k) for k in ("n_rows", "onsets_60", "methods", "lead_time_min", "note")},
                     indent=2, default=str))


def cmd_holdout_score(a):
    from .season import holdout_score
    from .sqw import parse_sbw_geojson
    w = parse_sbw_geojson(json.loads(Path(a.warnings).read_text()))
    r = holdout_score(Path(a.model_dir), Path(a.g2_report), warnings=w, rehearse_winter=a.rehearse_winter,
                      nws_options=_nws_options(a))
    # .get: not every key is in every result (KeyError on brier_60 fixed 2026-12-06, AI-assisted (Claude))
    print(json.dumps({k: r.get(k) for k in ("rows_used", "methods", "brier_60")}, indent=2, default=str))
    if a.rehearse_winter is None:
        print("Write today's date and this result file's name in notebook.md: the holdout has now been used.")
    else:
        print(f"Rehearsal on {a.rehearse_winter} (development data): checks the code path only, not a result.")


def cmd_ablations(a):
    from .season import ablations
    print(json.dumps(ablations(seeds=tuple(a.seeds), model_dir=Path(a.model_dir)), indent=2, default=str))


def _nws_options(a) -> dict:
    """Optional Snow Squall Warning eligibility rules (AI-assisted (Claude), 2026-12-07, see ai_log.md)."""
    opts = {}
    if getattr(a, "exclude_intervals", None):
        opts["exclude_intervals"] = pd.read_csv(a.exclude_intervals)
    if getattr(a, "max_vis_mi", None) is not None:
        opts["max_vis_mi"] = a.max_vis_mi
    return opts


def cmd_warnings_compare(a):
    from .season import live_frame, warning_comparison
    from .sqw import parse_sbw_geojson
    freeze = json.loads((Path(a.model_dir) / "freeze_record.json").read_text())
    cat = pd.read_parquet(Path(a.catalog))
    cov = pd.read_parquet(Path(a.coverage))
    df = live_frame(a.log_dir, cat, cov, freeze["files_sha256"]["squallnet.pt"],
                    pd.Timestamp(a.start, tz="UTC"), pd.Timestamp(a.end, tz="UTC"), freeze["created_utc"])
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    r = warning_comparison(df, cat, parse_sbw_geojson(json.loads(Path(a.warnings).read_text())),
                           st[st["covers_study"]], coverage=cov, **_nws_options(a))
    print(json.dumps(r, indent=2, default=str))


def cmd_curves(a):
    from .pipeline import features_path
    from .season import plot_ingredient_curves
    tr = pd.concat([pd.read_parquet(features_path(w)) for w in config.SPLITS["train"]], ignore_index=True)
    for p in plot_ingredient_curves(Path(a.model_dir), tr, made_by=a.made_by):
        print(p)



# ---------- retrospective challengers (development winters only) -----------
# AI-assisted (Claude), 2026-12-06, see ai_log.md. Repo commands for work that
# earlier ran only from scratch scripts (reproducibility, audit item 15).
def cmd_features_xn(a):
    from . import features_xn as xn
    if a.compare:
        print(json.dumps(xn.compare_winter(a.winter), indent=1))
        return
    xn.build_winter(a.winter, full=a.full)


def cmd_challenger_compare(a):
    from . import challenger
    ext = {"none": False, "filtered": True, "unfiltered": "unfiltered"}[a.extended]
    frames = challenger.load_frames(extended=ext, new_features=a.new_features, radar=a.radar)
    seeds = tuple(int(x) for x in a.seeds.split(","))
    fam = tuple(a.family.split(",")) if a.family else None
    res = challenger.compare(a.names.split(","), frames=frames, seeds=seeds, n_boot=a.n_boot, tag=a.tag,
                             decision_run=a.decision_run, family=fam)
    print(json.dumps(res.get("decisions"), indent=1, default=str))
    print(f"full result: results/challengers/compare_{a.tag}.json")



def cmd_dev_ledger(a):
    # AI-assisted (Claude), 2026-12-06, see ai_log.md (audit item 9)
    from .devstats import ledger
    t = ledger()
    out = config.RESULTS / "challengers" / "ledger.csv"
    t.to_csv(out, index=False)
    print(t[["file", "horizon", "candidate", "minus_reference", "p_one_sided", "holm_project", "bh_project",
             "extended_inputs_regime_leak"]].to_string(index=False))
    print(f"-> {out}")


def cmd_dev_power(a):
    # AI-assisted (Claude), 2026-12-06, see ai_log.md (audit item 4)
    from . import devstats as ds
    ext = {"none": False, "filtered": True, "unfiltered": "unfiltered"}[a.extended]
    df = ds.dev_scores([a.a, a.b], horizon=a.horizon, extended=ext)
    days = tuple(int(x) for x in a.event_days.split(","))
    res = [ds.power_by_resampling(df, a.a, a.b, y_col=f"y_{a.horizon}", event_days=days, n_sim=a.n_sim,
                                  n_boot=a.n_boot, seed=a.seed, null=nl) for nl in (False, True)]
    t = pd.concat(res, ignore_index=True)
    out = config.RESULTS / "tables" / f"power_{a.a}_vs_{a.b}_{a.horizon}.csv".replace("@", "at").replace("#", "s")
    out.parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(out, index=False)
    print(t.to_string(index=False))
    print(f"-> {out}")


def cmd_dev_pair(a):
    # AI-assisted (Claude), 2026-12-06, see ai_log.md: BCa interval, day-swap test, HAC DM for one pair
    from . import devstats as ds
    ext = {"none": False, "filtered": True, "unfiltered": "unfiltered"}[a.extended]
    df = ds.dev_scores([a.a, a.b], horizon=a.horizon, extended=ext)
    y, w = df[f"y_{a.horizon}"].to_numpy(bool), df["weight"].to_numpy(float)
    res = {"pair": [a.a, a.b], "horizon": a.horizon, "rows": len(df),
           "bootstrap": ds.block_bootstrap_diff(y, w, df[a.a], df[a.b], df["day"], n_boot=a.n_boot),
           "day_swap": ds.day_swap_test(y, w, df[a.a], df[a.b], df["day"], n_perm=a.n_boot),
           "dm_brier_hac_lag1": ds.dm_hac((df[a.a] - y) ** 2, (df[a.b] - y) ** 2, df["day"], w, lag=1)}
    print(json.dumps(res, indent=1, default=str))



def cmd_hybrid_stack(a):
    # AI-assisted (Claude), 2026-12-06, see ai_log.md: stack cached members, compare with the first member
    from . import challenger, devstats as ds, hybrid
    from .evaluate import average_precision
    ext = {"none": False, "filtered": True, "unfiltered": "unfiltered"}[a.extended]
    if a.frailty and ext != "unfiltered":
        raise SystemExit("--frailty needs --extended unfiltered (leak-free regime columns)")
    frames = challenger.load_frames(extended=ext, radar=a.radar)     # --radar: 2026-12-10 (campaign R11)
    names = a.names.split(",")
    raw = {n: hybrid.cached_fold_raw(n, frames) for n in names}
    oof, params = hybrid.stack_oof(raw, frames, a.kind, meta_fn=hybrid.day_context if a.frailty else None)
    b0, sd0 = challenger._parse(names[0])
    ref = challenger.oof_predictions(b0, frames, sd0, log=lambda *_: None)
    res = {"run_utc": datetime.now(timezone.utc).isoformat(), "members": names, "kind": a.kind, "frailty": a.frailty,
           "extended": a.extended, "params_per_fold": params, "horizons": {}}
    for h in (60, 180):
        y, w = oof[f"y_{h}"].to_numpy(bool), oof["weight"].to_numpy(float)
        day = pd.to_datetime(oof["issue"], utc=True).dt.normalize()
        res["horizons"][str(h)] = {"ap_stack": average_precision(oof[f"p{h}"].to_numpy(), y, w),
                                   "ap_first_member": average_precision(ref[f"p{h}"].to_numpy(), y, w),
                                   "stack_minus_first": ds.block_bootstrap_diff(y, w, oof[f"p{h}"], ref[f"p{h}"], day,
                                                                                n_boot=a.n_boot)}
    out = config.RESULTS / "challengers" / f"stack_{a.tag}.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["horizons"], indent=1, default=str))
    print(f"-> {out}")



def cmd_features_new(a):
    # AI-assisted (Claude), 2026-12-06, see ai_log.md (round-2 plan steps 5-7)
    from .newfeatures import build_winter
    build_winter(a.winter)


def cmd_hawkes_layer(a):
    # AI-assisted (Claude), 2026-12-06, see ai_log.md: Hawkes layer on a cached base model, leave-one-winter-out
    from . import challenger, devstats as ds, hawkes as hk
    from .evaluate import average_precision
    frames = challenger.load_frames(new_features=True)
    b, sd = challenger._parse(a.base)
    if not challenger.is_cached(b, frames, sd):
        raise SystemExit(f"{a.base} is not cached; run challenger-compare first (this command never trains)")
    oof = challenger.oof_predictions(b, frames, sd, log=lambda *_: None)
    df = pd.concat([frames[w] for w in sorted(frames)], ignore_index=True)
    P = oof[[f"p{h}" for h in hk.HZ]].to_numpy(float)
    adj, fits = hk.leave_one_winter_out(df, P)
    res = {"run_utc": datetime.now(timezone.utc).isoformat(), "base": a.base, "fits_per_test_winter": fits,
           "alpha_ci95_all_winters": hk.alpha_interval(df, P, n_boot=a.n_boot_alpha), "horizons": {}}
    day = pd.to_datetime(df["issue"], utc=True).dt.normalize()
    for k, h in enumerate(hk.HZ):
        if h not in (60, 180):
            continue
        y, w = df[f"y_{h}"].to_numpy(bool), df["weight"].to_numpy(float)
        res["horizons"][str(h)] = {"ap_base": average_precision(P[:, k], y, w), "ap_hawkes": average_precision(adj[:, k], y, w),
                                   "hawkes_minus_base": ds.block_bootstrap_diff(y, w, adj[:, k], P[:, k], day, n_boot=a.n_boot)}
    out = config.RESULTS / "challengers" / f"hawkes_{a.base.replace('@', 'at').replace('#', 's')}.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("alpha_ci95_all_winters", "horizons")}, indent=1, default=str))
    print(f"-> {out}")



def _diag_frame(base_name: str, horizon: int):
    """Development rows: KEEP, baselines, issue-time context columns, and the
    cached out-of-fold scores of `base_name` (never trains). AI-assisted (Claude), 2026-12-06."""
    from . import challenger
    from .evaluate import methods
    frames = challenger.load_frames()
    b, sd = challenger._parse(base_name)
    if not challenger.is_cached(b, frames, sd):
        raise SystemExit(f"{base_name} is not cached; run challenger-compare first (this command never trains)")
    df = challenger.baseline_frame(frames)
    ctx = ["wind_last", "gust_last", "snow_60", "hrrr_csnow_max_3h"]
    extra = pd.concat([frames[w][[c for c in ctx if c in frames[w]]] for w in sorted(frames)], ignore_index=True)
    df = pd.concat([df.reset_index(drop=True), extra.reset_index(drop=True)], axis=1)
    o = challenger.oof_predictions(b, frames, sd, log=lambda *_: None)
    df["model"] = o[f"p{horizon}"].to_numpy()
    m = methods(horizon=horizon)
    cat = pd.read_parquet(config.PROCESSED / "catalog_final.parquet")
    cat = cat[cat["winter"].isin(challenger.DEV_WINTERS)]
    return df, m, cat


def cmd_dev_diag(a):
    # AI-assisted (Claude), 2026-12-06, see ai_log.md: false-alarm breakdown, economic value, noise ceiling
    from . import devdiag as dd
    df, m, cat = _diag_frame(a.base, a.horizon)
    cols = {"model": "model"}
    for k in ("ssp", "hrrr_vis", "persistence"):
        if k in m:
            cols[k] = m[k]
    res = {"run_utc": datetime.now(timezone.utc).isoformat(), "base": a.base, "horizon": a.horizon,
           "fa_breakdown": {mult: dd.fa_breakdown(df, "model", a.horizon, cat, alarm_mult=mult) for mult in (5.0, 10.0, 20.0)},
           "ap_ceiling_table": dd.ceiling_table(),
           "relative_value": dd.relative_value(df.dropna(subset=list(cols.values())), cols, a.horizon, n_boot=a.n_boot,
                                               calibrated={"model"})}
    out = config.RESULTS / "challengers" / f"diag_{a.base.replace('@', 'at').replace('#', 's')}_{a.horizon}.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({"fa_breakdown_10x": res["fa_breakdown"][10.0], "ap_ceiling_table": res["ap_ceiling_table"]},
                     indent=1, default=str))
    print(f"-> {out}")


def cmd_review_queue(a):
    # AI-assisted (Claude), 2026-12-06, see ai_log.md: blind queue for a HUMAN label review (never relabels)
    from . import devdiag as dd
    df, _, cat = _diag_frame(a.base, a.horizon)
    q, key = dd.review_queue(df, "model", a.horizon, cat, n_each=a.n_each, seed=a.seed)
    d = config.INTERIM / "review_queue"
    d.mkdir(parents=True, exist_ok=True)
    q.to_csv(d / "queue.csv", index=False)
    key.to_csv(d / "key_DO_NOT_OPEN_BEFORE_REVIEW.csv", index=False)
    print(f"{len(q)} rows -> {d / 'queue.csv'} (strata and scores in the key file; open it only after reviewing)")



def cmd_synth_truth(a):
    # AI-assisted (Claude), 2026-12-06, see ai_log.md: plant a known hazard on development inputs, test recovery
    from . import challenger, synthtruth as st
    frames = challenger.load_frames()
    fns = {n: challenger.CANDIDATES[n] for n in a.models.split(",")}
    res = st.run(frames, fns, rate_mults=tuple(float(x) for x in a.mults.split(",")), seed=a.seed)
    res["run_utc"] = datetime.now(timezone.utc).isoformat()
    out = config.RESULTS / "challengers" / f"synth_truth_seed{a.seed}.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    print(f"-> {out}")



def cmd_transfer_forward(a):
    # AI-assisted (Claude), 2026-12-06, see ai_log.md: forward-chaining folds
    from . import challenger, transfer as tf
    frames = challenger.load_frames(new_features=a.new_features)
    res = tf.forward_compare(a.names.split(","), frames, seeds=tuple(int(x) for x in a.seeds.split(",")))
    res["run_utc"] = datetime.now(timezone.utc).isoformat()
    out = config.RESULTS / "challengers" / f"forward_{a.tag}.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["models"], indent=1, default=str))
    print(f"-> {out}")


def cmd_transfer_region(a):
    # AI-assisted (Claude), 2026-12-06, see ai_log.md: leave-region-out transfer gaps
    from . import challenger, transfer as tf
    frames = challenger.load_frames(new_features=a.new_features)
    names = a.names.split(",")
    res = tf.region_transfer(names, frames, seeds=tuple(int(x) for x in a.seeds.split(",")),
                             rescale=None if a.rescale == "none" else a.rescale)
    if len(names) >= 2:
        res["gap_difference_first_minus_second"] = tf.gap_difference(res, names[0], names[1], n_boot=a.n_boot)
    for n in names:
        res["models"][n].pop("_scores", None)
    res["run_utc"] = datetime.now(timezone.utc).isoformat()
    out = config.RESULTS / "challengers" / f"region_{a.tag}.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({n: {k: v for k, v in res["models"][n].items() if k != "per_region"} for n in names}, indent=1))
    print(f"-> {out}")



def cmd_exp_bundle(a):
    """Zip for running the experiments on Colab. AI-assisted (Claude), 2026-12-06, see ai_log.md."""
    from .colab import experiment_files, make_bundle
    out = Path(a.out)
    names = make_bundle(config.ROOT, out, experiment_files(config.ROOT))
    print(f"{len(names)} files -> {out} ({out.stat().st_size / 1e6:.1f} MB). Upload it to My Drive, "
          "then run notebooks/experiments_colab.ipynb on Colab.")



def cmd_hrrr_latency(a):
    # AI-assisted (Claude), 2026-12-06, see ai_log.md (audit item 8: f04 latency)
    from . import hrrrlatency as hl
    from .netclient import PoliteClient
    df = hl.measure(PoliteClient(), days=a.days, every_h=a.every_h)
    out = config.RESULTS / "tables" / f"hrrr_latency_{datetime.now(timezone.utc):%Y%m%d}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(json.dumps(hl.summary(df), indent=1))
    print(f"-> {out}")


def cmd_verify_extras(a):
    # AI-assisted (Claude), 2026-12-07, see ai_log.md (round-3 report, Phase 1 step 1.8)
    from . import challenger, verifyplus as vp
    fr = challenger.load_frames(sorted(set(a.train_winters) | {a.eval_winter}))     # refuses holdout/live
    if a.eval_winter in a.train_winters:
        raise SystemExit("the evaluation winter must not be a training winter")
    train = pd.concat([fr[w] for w in a.train_winters], ignore_index=True)
    ev = fr[a.eval_winter]
    prob = {}
    if a.scores:
        sc = pd.read_parquet(a.scores)
        if "winter" in sc and set(sc["winter"].unique()) - {a.eval_winter}:
            raise SystemExit(f"--scores must hold only winter {a.eval_winter}")
        for spec in a.prob_col or []:
            name, col = spec.split("=", 1)
            prob[name] = f"prob_{name}"
            sc = sc.rename(columns={col: prob[name]})
        key = ["station", "issue"]
        sc["issue"] = pd.to_datetime(sc["issue"], utc=True)
        ev = ev.assign(issue=pd.to_datetime(ev["issue"], utc=True)).merge(
            sc[key + list(prob.values())], on=key, how="inner")
    res = vp.dev_extras(train, ev, prob, ycol=f"y_{a.horizon}", n_boot=a.n_boot, seed=a.seed)
    res["run_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    res["command"] = "verify-extras " + " ".join(f"{k}={v}" for k, v in sorted(vars(a).items()) if k != "f")
    out = config.RESULTS / "tables" / f"verify_extras_{a.eval_winter}_y{a.horizon}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: {m: {x: v for x, v in r.items() if x != "consistency_bars"}
                          for m, r in res[k].items()} if k == "methods" else res[k]
                      for k in res}, indent=1, default=str))
    print(f"-> {out}")


def _nws_args(p):
    p.add_argument("--exclude-intervals", help="CSV station,begin,end: hours under Winter Storm/Blizzard Warnings "
                   "(sqw.station_exclusion_intervals); only if registered")
    p.add_argument("--max-vis-mi", type=float, default=None,
                   help="keep eligible onsets with minimum visibility at or below this (0.25 = SQW criterion); "
                        "only if registered")


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(prog="squallnet")
    sub = ap.add_subparsers(dest="cmd", required=True)
    hold = dict(action="store_true", help="work on the held-out 2025-26 winter (files in data/holdout_2025_26/)")
    sub.add_parser("stations").set_defaults(f=cmd_stations)
    sub.add_parser("probe-onemin").set_defaults(f=cmd_probe)
    p = sub.add_parser("download"); p.add_argument("--winters", type=int, nargs="+", required=True)
    p.add_argument("--stations", nargs="*"); p.set_defaults(f=cmd_download)
    p = sub.add_parser("vis-calibrate")
    p.add_argument("--fit", nargs="+", required=True, help="station-months to fit on, e.g. ERI:2022-01 BUF:2021-02")
    p.add_argument("--validate", nargs="*", help="other station-months, checked but not fitted")
    p.set_defaults(f=cmd_vis_calibrate)
    p = sub.add_parser("lake-zone-table", help="Stage 2 lake reach / wind-cut sensitivity (in-sample)")
    p.add_argument("--lakes", default=str(config.DATA / "raw" / "lakes" / "ne_10m_lakes.geojson")); p.set_defaults(f=cmd_lake_zone_table)
    p = sub.add_parser("sectors"); p.add_argument("--lakes", required=True, help="lake polygons GeoJSON")
    p.add_argument("--fetch-km", type=float, default=50.0); p.set_defaults(f=cmd_sectors)
    p = sub.add_parser("catalog"); p.add_argument("--winters", type=int, nargs="+", default=config.HANDCHECK_WINTERS)
    p.add_argument("--stations", nargs="*"); p.add_argument("--holdout", **hold)
    p.add_argument("--live", action="store_true", help="the live 2026-27 winter -> catalog_live.parquet")
    p.set_defaults(f=cmd_catalog)
    p = sub.add_parser("radar-label", help="apply the radar-confirmed label to the catalog (after `catalog`)")
    p.add_argument("--holdout", **hold)
    p.add_argument("--live", action="store_true"); p.set_defaults(f=cmd_radar_label)
    sub.add_parser("g1-report").set_defaults(f=cmd_g1)
    p = sub.add_parser("handcheck")
    p.add_argument("--n", type=int, default=150, help="queue size, drawn once; G1 uses the first 50")
    p.add_argument("--seed", type=int, required=True, help="write the seed in notebook.md")
    p.set_defaults(f=cmd_handcheck)
    p = sub.add_parser("handcheck-blind"); p.add_argument("--seed", type=int, required=True)
    p.add_argument("--n", type=int, default=150, help="G1 queue size (G1 uses the first 50)")
    p.add_argument("--side", type=int, default=20, help="events per near-miss group")
    p.add_argument("--round", type=int, default=1, help="2+ = fresh G1 draw for a revised label")
    p.set_defaults(f=cmd_handcheck_blind)
    p = sub.add_parser("handcheck-panels"); p.add_argument("--first", type=int, help="only the first N blind ids")
    p.add_argument("--round", type=int, default=1)
    p.set_defaults(f=cmd_handcheck_panels)
    p = sub.add_parser("handcheck-results"); p.add_argument("--round", type=int, default=1)
    p.set_defaults(f=cmd_handcheck_results)
    p = sub.add_parser("label-audit-draw", help="Connor's blind audit of the frozen label (drawn once)")
    p.add_argument("--seed", type=int, required=True, help="your own seed; write it in notebook.md first")
    p.add_argument("--n-events", type=int, required=True, help="strict events to judge")
    p.add_argument("--n-nonstrict", type=int, default=0, help="catalogued drops the label did not call strict")
    p.add_argument("--n-random", type=int, default=0, help="random station-times away from any catalogued drop")
    p.add_argument("--no-radar-check", action="store_true", help="don't skip items whose radar composite is blank")
    p.set_defaults(f=cmd_label_audit_draw)
    p = sub.add_parser("label-audit-panels"); p.set_defaults(f=cmd_label_audit_panels)
    p = sub.add_parser("label-audit-verdict"); p.add_argument("--id", required=True)
    p.add_argument("--verdict", required=True, choices=["squall", "not_squall", "unsure"])
    p.add_argument("--note")
    p.add_argument("--rater", default="connor", choices=["connor", "b"],
                   help="b = the second human rater (same ids, own file); AI-assisted (Claude), 2026-12-07")
    p.set_defaults(f=cmd_label_audit_verdict)
    p = sub.add_parser("label-audit-results", help="unblind (only after every id has a verdict)")
    p.set_defaults(f=cmd_label_audit_results)
    # ---- Stage 2 ----
    p = sub.add_parser("lake-tasks"); p.add_argument("--holdout", **hold)
    p.add_argument("--lakes", default=str(config.DATA / "raw" / "lakes" / "ne_10m_lakes.geojson"))
    p.add_argument("--live", action="store_true", help="live 2026-27 catalog (after the season)")
    p.set_defaults(f=cmd_lake_tasks)
    p = sub.add_parser("lake-temps-hrrr", help="lake surface temperatures from the lake HRRR files")
    p.add_argument("--holdout", **hold); p.set_defaults(f=cmd_lake_temps_hrrr)
    p = sub.add_parser("lake-final"); p.add_argument("--holdout", **hold)
    p.add_argument("--live", action="store_true"); p.add_argument("--hrrr-archive", help="live archive/hrrr folder (with --live)")
    p.add_argument("--lake-temps", required=True, help="CSV: date, lake, temp_c (e.g. GLSEA daily lake means)")
    p.set_defaults(f=cmd_lake_final)
    p = sub.add_parser("sample-days"); p.add_argument("--winters", type=int, nargs="+",
                                                      default=[2020, 2021, 2022, 2023, 2024])
    p.add_argument("--n-nonevent", type=int, default=40); p.add_argument("--seed", type=int, required=True)
    p.add_argument("--holdout", **hold); p.set_defaults(f=cmd_sample_days)
    p = sub.add_parser("hrrr-tasks"); p.add_argument("--holdout", **hold); p.set_defaults(f=cmd_hrrr_tasks)
    p = sub.add_parser("hrrr-extract", help="run HRRR tasks on this machine (resumable)")
    p.add_argument("--tasks", default="hrrr_tasks.csv", help="task file name in data/processed (or holdout folder)")
    p.add_argument("--workers", type=int, default=6); p.add_argument("--minutes", type=float)
    p.add_argument("--holdout", **hold); p.set_defaults(f=cmd_hrrr_extract)
    p = sub.add_parser("colab-bundle", help="zip code + task files for the Colab HRRR run")
    p.add_argument("--tasks", nargs="+", default=["hrrr_tasks.csv"])
    p.add_argument("--out", default=str(config.INTERIM / "colab" / "squallnet_colab.zip"))
    p.add_argument("--holdout", **hold); p.set_defaults(f=cmd_colab_bundle)
    p = sub.add_parser("hrrr-import", help="extract Colab result zips into the HRRR points folder")
    p.add_argument("--zips", nargs="+", required=True, help="part_*.zip files or the folder holding them")
    p.add_argument("--holdout", **hold); p.set_defaults(f=cmd_hrrr_import)
    p = sub.add_parser("metar-download"); p.add_argument("--winters", type=int, nargs="+", required=True)
    p.add_argument("--stations", nargs="*"); p.set_defaults(f=cmd_metar)
    sub.add_parser("ssp-check", help="SSP vs MetPy and the 2022-03-28 known case -> results/tables/"
                   ).set_defaults(f=cmd_ssp_check)
    sub.add_parser("provenance", help="manifests (size, SHA-256, time) of every raw data file -> data/provenance/"
                   ).set_defaults(f=cmd_provenance)
    p = sub.add_parser("sqw-download", help="Snow Squall Warning polygons per winter (IEM)")
    p.add_argument("--winters", type=int, nargs="+", required=True); p.add_argument("--holdout", **hold)
    p.set_defaults(f=cmd_sqw)
    p = sub.add_parser("build-features"); p.add_argument("--winter", type=int)
    p.add_argument("--holdout", **hold); p.set_defaults(f=cmd_features)
    p = sub.add_parser("train"); p.add_argument("--seed", type=int, default=0)
    p.add_argument("--seeds", default="", help="comma-separated: train one net per seed and average them")
    p.add_argument("--no-upstream", action="store_true", help="leave out the upstream-station inputs")
    p.set_defaults(f=cmd_train)
    p = sub.add_parser("cv-select"); p.set_defaults(f=cmd_cv_select)
    p = sub.add_parser("g2-report"); p.add_argument("--model-dir", required=True)
    p.add_argument("--attempt", type=int, required=True, choices=[1, 2]); p.set_defaults(f=cmd_g2)
    p = sub.add_parser("mrms-fetch", help="MRMS radar crops for one development winter's sampled days (resumable)")
    p.add_argument("--winter", type=int, required=True); p.set_defaults(f=cmd_mrms_fetch)
    p = sub.add_parser("freeze-basis", help="post-G2: refit calibration + thresholds on 2023-24 + 2024-25 (run once)")
    p.add_argument("--model-dir", required=True); p.set_defaults(f=cmd_freeze_basis)
    # ---- Stage 3 ----
    p = sub.add_parser("live-run"); p.add_argument("--model-dir", default=str(config.FROZEN))
    p.add_argument("--log-dir", default=str(config.LIVE_LOG)); p.set_defaults(f=cmd_live_run)
    p = sub.add_parser("uptime"); p.add_argument("--start", required=True); p.add_argument("--end", required=True)
    p.add_argument("--log-dir", nargs="+", required=True, help="one or more log folders (Actions, laptop)")
    p.add_argument("--model-sha", help="count only rows from this (frozen) model"); p.set_defaults(f=cmd_uptime)
    p = sub.add_parser("freeze"); p.add_argument("--model-dir", required=True)
    p.add_argument("--g2-report", required=True, help="g2_attemptN.json of the model that passed, or results/tables/freeze_basis.json")
    p.set_defaults(f=cmd_freeze)
    # ---- Stage 4 ----
    p = sub.add_parser("live-score"); p.add_argument("--start", required=True); p.add_argument("--end", required=True)
    p.add_argument("--log-dir", nargs="+", required=True)
    p.add_argument("--catalog", required=True, help="live-winter catalog (frozen label)")
    p.add_argument("--coverage", required=True, help="live-winter onemin_coverage_live.parquet")
    p.add_argument("--g2-report", required=True); p.add_argument("--lamp-dir")
    p.add_argument("--model-dir", default=str(config.FROZEN)); p.set_defaults(f=cmd_live_score)
    p = sub.add_parser("lake-temps"); p.add_argument("--files", nargs="+", required=True, help="GLSEA .dat files")
    p.add_argument("--out", required=True)
    p.add_argument("--product", required=True, help="the one product used for every winter, e.g. GLSEA3 (ERDDAP glsea_avgtemps_3)")
    p.set_defaults(f=cmd_lake_temps)
    p = sub.add_parser("holdout-score"); p.add_argument("--model-dir", required=True)
    p.add_argument("--g2-report", required=True)
    p.add_argument("--warnings", required=True,
                   help="IEM sbw_interval GeoJSON for the winter scored (NWS comparison in the same run; required)")
    p.add_argument("--rehearse-winter", type=int, default=None,
                   help="rehearse the exact code path on a development winter (e.g. 2024); never the holdout")
    _nws_args(p)
    p.set_defaults(f=cmd_holdout_score)
    p = sub.add_parser("ablations"); p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    p.add_argument("--model-dir", default=str(config.FROZEN)); p.set_defaults(f=cmd_ablations)
    p = sub.add_parser("warnings-compare"); p.add_argument("--start", required=True); p.add_argument("--end", required=True)
    p.add_argument("--log-dir", nargs="+", required=True); p.add_argument("--catalog", required=True)
    p.add_argument("--coverage", required=True); p.add_argument("--warnings", required=True, help="IEM sbw_interval GeoJSON")
    p.add_argument("--model-dir", default=str(config.FROZEN)); _nws_args(p); p.set_defaults(f=cmd_warnings_compare)
    p = sub.add_parser("curves"); p.add_argument("--model-dir", required=True)
    p.add_argument("--made-by", required=True, help="who is running this (named in the figure caption)")
    p.set_defaults(f=cmd_curves)
    # ---- retrospective challengers (AI-assisted (Claude), 2026-12-06) ----
    p = sub.add_parser("features-xn", help="leak-free regime columns for one development winter")
    p.add_argument("--winter", type=int, required=True)
    p.add_argument("--full", action="store_true", help="rebuild every grid row (slow check of the fast path)")
    p.add_argument("--compare", action="store_true", help="how much the regime columns changed vs features_x")
    p.set_defaults(f=cmd_features_xn)
    p = sub.add_parser("challenger-compare", help="leave-one-winter-out comparison on development winters")
    p.add_argument("--names", required=True, help="comma list, e.g. lgbm_aux_x,lgbm_x,v1@3")
    p.add_argument("--extended", choices=["none", "filtered", "unfiltered"], default="unfiltered")
    p.add_argument("--seeds", default="0"); p.add_argument("--n-boot", type=int, default=2000)
    p.add_argument("--tag", required=True); p.add_argument("--family", help="comma list for the Holm family")
    p.add_argument("--new-features", action="store_true", help="join newfeatures.py columns (needed by *_new)")
    p.add_argument("--radar", action="store_true", help="join radar_features columns (needed by round 4)")
    p.add_argument("--decision-run", action="store_true"); p.set_defaults(f=cmd_challenger_compare)
    p = sub.add_parser("alt-targets", help="campaign R6-R8: AP under alternative targets (report only)")
    p.add_argument("--names", required=True); p.add_argument("--seeds", default="0,1,2")
    p.add_argument("--n-boot", type=int, default=1000); p.add_argument("--tag", required=True)
    p.add_argument("--radar", action="store_true"); p.set_defaults(f=cmd_alt_targets)
    p = sub.add_parser("radar-screen", help="campaign R2: radar-only screening on development winters")
    p.set_defaults(f=cmd_radar_screen)
    p = sub.add_parser("radar-features", help="radar columns for one development winter (needs mrms-fetch)")
    p.add_argument("--winter", type=int, required=True); p.set_defaults(f=cmd_radar_features)
    p = sub.add_parser("dev-ledger", help="every challenger test so far, project-wide Holm/BH")
    p.set_defaults(f=cmd_dev_ledger)
    for nm, fn in (("dev-power", cmd_dev_power), ("dev-pair", cmd_dev_pair)):
        p = sub.add_parser(nm); p.add_argument("--a", required=True); p.add_argument("--b", required=True)
        p.add_argument("--horizon", type=int, default=60)
        p.add_argument("--extended", choices=["none", "filtered", "unfiltered"], default="none")
        p.add_argument("--n-boot", type=int, default=200 if nm == "dev-power" else 2000)
        p.set_defaults(f=fn)
        if nm == "dev-power":
            p.add_argument("--event-days", default="17,34,51,85"); p.add_argument("--n-sim", type=int, default=200)
            p.add_argument("--seed", type=int, default=0)
    p = sub.add_parser("hybrid-stack", help="stack cached challenger members (no refits)")
    p.add_argument("--names", required=True); p.add_argument("--kind", required=True,
                                                             choices=["linear_platt", "logit_pool", "logistic_stack"])
    p.add_argument("--extended", choices=["none", "filtered", "unfiltered"], default="none")
    p.add_argument("--frailty", action="store_true"); p.add_argument("--n-boot", type=int, default=1000)
    p.add_argument("--radar", action="store_true", help="join radar columns (members from round 4)")
    p.add_argument("--tag", required=True); p.set_defaults(f=cmd_hybrid_stack)
    p = sub.add_parser("features-new", help="travel-time, lift and lagged-HRRR columns for one development winter")
    p.add_argument("--winter", type=int, required=True); p.set_defaults(f=cmd_features_new)
    p = sub.add_parser("hawkes-layer", help="Hawkes layer on a cached base model (never trains)")
    p.add_argument("--base", default="v1"); p.add_argument("--n-boot", type=int, default=1000)
    p.add_argument("--n-boot-alpha", type=int, default=100); p.set_defaults(f=cmd_hawkes_layer)
    p = sub.add_parser("dev-diag", help="false-alarm breakdown, economic value, label-noise ceiling (never trains)")
    p.add_argument("--base", default="v1"); p.add_argument("--horizon", type=int, default=60)
    p.add_argument("--n-boot", type=int, default=200); p.set_defaults(f=cmd_dev_diag)
    p = sub.add_parser("review-queue", help="blind list of suspect labels for a human review (never relabels)")
    p.add_argument("--base", default="v1"); p.add_argument("--horizon", type=int, default=60)
    p.add_argument("--n-each", type=int, default=30); p.add_argument("--seed", type=int, default=0)
    p.set_defaults(f=cmd_review_queue)
    p = sub.add_parser("synth-truth", help="plant a known hazard on development inputs; can each model recover it?")
    p.add_argument("--models", default="v1,spline_ssp,spline_flat,lgbm_tuned"); p.add_argument("--mults", default="1,3,10")
    p.add_argument("--seed", type=int, default=0); p.set_defaults(f=cmd_synth_truth)
    p = sub.add_parser("transfer-forward", help="forward-chaining folds (train on earlier winters only)")
    p.add_argument("--names", required=True); p.add_argument("--seeds", default="0"); p.add_argument("--tag", required=True)
    p.add_argument("--new-features", action="store_true"); p.set_defaults(f=cmd_transfer_forward)
    p = sub.add_parser("transfer-region", help="leave-region-out transfer gaps (first name minus second)")
    p.add_argument("--names", required=True); p.add_argument("--seeds", default="0"); p.add_argument("--tag", required=True)
    p.add_argument("--rescale", choices=["none", "station_z"], default="none"); p.add_argument("--n-boot", type=int, default=1000)
    p.add_argument("--new-features", action="store_true"); p.set_defaults(f=cmd_transfer_region)
    p = sub.add_parser("exp-bundle", help="zip code + development inputs for notebooks/experiments_colab.ipynb")
    p.add_argument("--out", default=r"D:\claude\scratch\squallnet_exp.zip"); p.set_defaults(f=cmd_exp_bundle)
    p = sub.add_parser("hrrr-latency", help="HRRR wrfsfc posting latency from the AWS listing (metadata only)")
    p.add_argument("--days", type=int, default=7); p.add_argument("--every-h", type=int, default=1)
    p.set_defaults(f=cmd_hrrr_latency)
    p = sub.add_parser("verify-extras", help="climatology reference, calibrated SSP, BSS intervals (day and "
                       "episode blocks) and reliability consistency bars on one development winter")
    p.add_argument("--eval-winter", type=int, required=True, help="a development winter, e.g. 2024")
    p.add_argument("--train-winters", type=int, nargs="+", default=[2020, 2021, 2022])
    p.add_argument("--horizon", type=int, default=60, choices=[30, 60, 120, 180])
    p.add_argument("--scores", help="optional parquet of model probabilities for the eval winter (station, issue, ...)")
    p.add_argument("--prob-col", action="append", help="NAME=COLUMN in --scores; repeatable")
    p.add_argument("--n-boot", type=int, default=1000); p.add_argument("--seed", type=int, default=0)
    p.set_defaults(f=cmd_verify_extras)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    sys.exit(main())
