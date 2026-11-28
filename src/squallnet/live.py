# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Live hourly run (Stage 3): newest HRRR cycle + latest METARs -> features ->
FROZEN model -> append-only forecast log; also archive LAMP and active Snow
Squall Warnings, and record when each HRRR file actually posted.

Integrity rules (CLAUDE.md fair-test rules), revised after the Stage 3 audit:
- Frozen model only: before forecasting, every file that determines a
  forecast (model, calibrators, station list) is hashed and compared with
  freeze_record.json. Any mismatch stops the run (no rows written).
- Forecasts only for the CURRENT issue time (HH:20 of this hour); a run never
  writes rows for an earlier issue time (no backfill). A missed hour stays
  missed and shows in the uptime report.
- No information from after the issue time: METARs observed OR received after
  the issue time are dropped, even when a run is late.
- Append-only log: one CSV per month; an (issue, station) pair is written at
  most once, so repeated runs in the same hour are harmless.
- Each row records written_utc (stamped at write time), input times, the
  frozen model hash and the code commit. Rows written more than 30 min after
  the issue time are flagged `late` and don't count as on time for Gate G3.
- Every run, including a failed one, appends a record to runs.jsonl.
"""
from __future__ import annotations

import csv
import hashlib
import json
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, features, hrrr
from .dataset import HORIZONS
from .netclient import PoliteClient
from .obs import from_aviationweather_json

log = logging.getLogger(__name__)

METAR_API = "https://aviationweather.gov/api/data/metar"     # path UNVERIFIED (docs disagree)
ALERTS_API = "https://api.weather.gov/alerts/active"
LAMP_API = "https://mesonet.agron.iastate.edu/api/1/mos.json"
ON_TIME_MIN = 30
METAR_HOURS = 4        # features look back 3.5 h (reference report + 3 h pressure change)
FROZEN_FILES = ("squallnet.pt", "calibrators.pkl", "gbm.pkl")  # what determines a live forecast
# The forecasting code is frozen too: a change to any of these files changes
# live forecasts without changing the model hash (Stage 4 audit).
CODE_FILES = ("features.py", "hrrr.py", "live.py", "obs.py", "thermo.py", "model.py", "gbm.py",
              "evaluate.py", "dataset.py", "netclient.py", "pipeline.py", "config.py")
# Baseline inputs are logged with every forecast, so the live-season baseline
# comparison also uses only what was known before the weather.
BASELINE_LOG = ["ssp_max_1h", "ssp_max_3h", "hrrr_vis_min_1h", "hrrr_vis_min_3h", "persist_vis_min_60",
                "hrrr_vis_min_1h_n10", "hrrr_vis_min_1h_n25", "hrrr_vis_min_3h_n10", "hrrr_vis_min_3h_n25"]
LOG_COLUMNS = (["issue_utc", "written_utc", "station", "hrrr_cycle_utc", "hrrr_fh_used",
                "metar_latest_utc", "model_sha256", "code_commit", "late"] + [f"p_{h}" for h in HORIZONS]
               + [f"gbm_p_{h}" for h in HORIZONS] + BASELINE_LOG)
# api.weather.gov requires a User-Agent; set SQUALLNET_UA (as a secret) to add
# contact details, so nothing personal is committed.
USER_AGENT = os.environ.get("SQUALLNET_UA", "SquallNet-Live (student research project)")


class FrozenModelError(RuntimeError):
    pass


def current_issue(now: datetime) -> datetime:
    """HH:20 of the current hour, or of the previous hour before HH:20."""
    t = now.replace(minute=hrrr.ISSUE_MINUTE, second=0, microsecond=0)
    return t if now >= t else t - timedelta(hours=1)


def log_path(issue: datetime, log_dir: Path = config.LIVE_LOG) -> Path:
    return Path(log_dir) / f"forecasts_{issue:%Y%m}.csv"


def logged_pairs(path: Path) -> set:
    if not path.exists():
        return set()
    df = pd.read_csv(path, usecols=["issue_utc", "station"])
    return set(zip(df["issue_utc"], df["station"]))


def append_rows(path: Path, rows: list[dict]) -> int:
    """Append new (issue, station) rows; never rewrite or reorder the file."""
    done = logged_pairs(path)
    new = [r for r in rows if (r["issue_utc"], r["station"]) not in done]
    if not new:
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    first = not path.exists()
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LOG_COLUMNS)
        if first:
            w.writeheader()
        for r in new:
            w.writerow({k: r.get(k) for k in LOG_COLUMNS})
    return len(new)


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ---------- freeze ---------------------------------------------------------------
def freeze_record(model_dir: Path, stations_csv: Path, extra: dict | None = None) -> dict:
    """Hashes of everything that determines a live forecast, plus context.
    Paths are stored relative to the project (no personal folder names)."""
    model_dir, stations_csv = Path(model_dir), Path(stations_csv)
    rec = {"created_utc": _now().isoformat(timespec="seconds"),
           "files_sha256": {name: sha256(model_dir / name) for name in FROZEN_FILES},
           "stations_csv_sha256": sha256(stations_csv),
           "code_sha256": code_sha256(),
           "python": sys.version.split()[0]}
    try:
        from importlib.metadata import version
        rec["packages"] = {p: version(p) for p in ("torch", "numpy", "pandas", "scikit-learn", "eccodes")}
    except Exception:  # noqa: BLE001
        pass
    meta = model_dir / "meta.json"
    if meta.exists():
        rec["model_meta"] = json.loads(meta.read_text())
    rec.update(extra or {})
    return rec


def code_sha256() -> str:
    h = hashlib.sha256()
    here = Path(__file__).resolve().parent
    for name in CODE_FILES:
        h.update(name.encode())
        h.update((here / name).read_bytes().replace(b"\r\n", b"\n"))   # same on Windows and Linux
    return h.hexdigest()


def verify_frozen(model_dir: Path, stations_csv: Path) -> str:
    """Compare the files with freeze_record.json; return the model hash."""
    p = Path(model_dir) / "freeze_record.json"
    if not p.exists():
        raise FrozenModelError(f"{p} missing: run `squallnet.cli freeze` before going live")
    rec = json.loads(p.read_text())
    for name, h in rec["files_sha256"].items():
        if sha256(Path(model_dir) / name) != h:
            raise FrozenModelError(f"{name} differs from the frozen record")
    if sha256(stations_csv) != rec["stations_csv_sha256"]:
        raise FrozenModelError("station list differs from the frozen record")
    if "code_sha256" in rec and code_sha256() != rec["code_sha256"]:
        raise FrozenModelError("forecasting code differs from the frozen record")
    return rec["files_sha256"]["squallnet.pt"]


# ---------- inputs ------------------------------------------------------------
METAR_CAP = 400
METAR_CHUNK = 15


def _metar_chunk(client, ids: list[str]) -> list:
    r = client.get(METAR_API, {"ids": ",".join(ids), "format": "json", "hours": METAR_HOURS})
    items = r.json() if r.status_code != 204 and r.text.strip() else []
    if len(items) >= METAR_CAP:
        if len(ids) == 1:
            raise RuntimeError(f"{ids[0]}: {len(items)} reports in {METAR_HOURS} h hit the API cap")
        half = len(ids) // 2
        return _metar_chunk(client, ids[:half]) + _metar_chunk(client, ids[half:])
    return items


def fetch_metars(client, stations: list[str], issue: datetime) -> dict:
    """Latest METARs, keeping only reports observed AND received by `issue`."""
    # The API returns at most 400 reports per call (docs, 2026-11-25), and the
    # cut is silent. In snowy hours 40 stations x 6 h went well over 400 (Stage-1b
    # audit, from the 2021-22 METARs), so: 15 stations per call, 4 h look-back
    # (features need 3.5 h), and any reply that hits the cap is split and
    # fetched again.
    ids = ["K" + s if len(s) == 3 else s for s in stations]
    items = []
    for k in range(0, len(ids), METAR_CHUNK):
        items.extend(_metar_chunk(client, ids[k:k + METAR_CHUNK]))
    df = from_aviationweather_json(items)
    if df.empty:
        return {}
    t = pd.Timestamp(issue)
    df = df[(df.index <= t) & (df["receipt"].isna() | (df["receipt"] <= t))]
    return {s: g for s, g in df.groupby("station")}


def fetch_hrrr_points(client, issue: datetime, st: pd.DataFrame, grid_cache: dict) -> tuple[pd.DataFrame, list]:
    """HRRR f01-f04 from the usable cycle at the stations. A forecast hour that
    fails is skipped (features use the hours that arrived) and recorded."""
    cyc = hrrr.usable_cycle(issue)
    frames, posted = [], []
    for fh in hrrr.FORECAST_HOURS:
        url = hrrr.sfc_url(cyc, fh)
        meta: dict = {}
        try:
            grib, recs = hrrr.fetch_subset(client, url, meta=meta)
            if "idx" not in grid_cache:
                _, lat, lon = hrrr.decode(grib, recs, want_latlon=True)
                near = hrrr.nearest_indices(lat, lon, st["lat"].to_numpy(), st["lon"].to_numpy())
                grid_cache.update(idx=near, lat=lat, lon=lon,
                                  nbhd={r: hrrr.neighbour_indices(lat, lon, st["lat"].to_numpy(),
                                                                  st["lon"].to_numpy(), r, near)
                                        for r in hrrr.NBHD_RADII_KM})
            frames.append(hrrr.extract_points(grib, recs, grid_cache["idx"], st["station"].tolist(), cyc, fh,
                                              grid_cache["lat"], grid_cache["lon"], grid_cache.get("nbhd")))
        except Exception as e:  # noqa: BLE001
            posted.append({"fh": fh, "url": url, "error": repr(e)[:200]})
            continue
        posted.append({"fh": fh, "url": url, "last_modified": meta.get("last_modified")})
    if not frames:
        raise RuntimeError(f"no HRRR forecast hour available for cycle {cyc:%Y-%m-%d %H}z")
    raw = pd.concat(frames, ignore_index=True)
    for c in ("cycle", "valid"):
        raw[c] = pd.to_datetime(raw[c], utc=True)
    return pd.concat([raw[["station", "cycle", "fh", "valid"]], hrrr.ingredients_frame(raw)], axis=1), posted


def archive_alerts(client, out_dir: Path, issue: datetime) -> int:
    r = client.get(ALERTS_API, {"event": "Snow Squall Warning"},
                   headers={"User-Agent": USER_AGENT, "Accept": "application/geo+json"})
    p = Path(out_dir) / "sqw" / f"sqw_{issue:%Y%m%dT%H%M}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(r.text)
    return len(r.json().get("features", []))


def archive_lamp(client, out_dir: Path, issue: datetime, stations: list[str]) -> int:
    """Hourly LAMP for the v1 stations: the newest NOMADS bulletin out at the
    issue time (lmp.tHH30z.lavtxt.ascii, ~4 MB). If NOMADS fails, fall back to
    IEM mos.json (latest LAV run, which IEM keeps only at 00/06/12/18Z). Each
    row records its source so the write-up can say which runs were used."""
    from .lamp import lavtxt_url, newest_lamp_run, parse_lavtxt
    icao = ["K" + s for s in stations]
    p = Path(out_dir) / "lamp" / f"lav_{issue:%Y%m%dT%H%M}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    run = newest_lamp_run(pd.Timestamp(issue))
    try:
        r = client.get(lavtxt_url(run))
        df = parse_lavtxt(r.text, set(icao))
        if df.empty:
            raise RuntimeError("no v1 stations in the NOMADS bulletin")
        df["source"] = "nomads_hourly"
        rows = df.to_dict("records")
    except Exception as e:  # noqa: BLE001
        rows = []
        for k in range(0, len(icao), 6):
            rr = client.get(LAMP_API, {"station": icao[k:k + 6], "model": "LAV"})
            rows.extend(dict(x, source="iem_6hourly", nomads_error=repr(e)[:120])
                        for x in rr.json().get("data", []))
    p.write_text(json.dumps(rows, default=str))
    return len(rows)

# ---------- the run -------------------------------------------------------------
def run_once(now: datetime, stations: pd.DataFrame, model_dir: Path, client=None,
             log_dir: Path = config.LIVE_LOG, archive_dir: Path | None = None,
             grid_cache: dict | None = None, stations_csv: Path | None = None,
             clock=_now) -> dict:
    """One scheduled run. Safe to call several times per hour. Every run,
    successful or not, is recorded in log_dir/runs.jsonl."""
    log_dir = Path(log_dir)
    issue = current_issue(now)
    status = {"issue_utc": issue.isoformat(), "started_utc": now.isoformat(timespec="seconds"),
              "code_commit": os.environ.get("GITHUB_SHA", "local"),
              "run_id": os.environ.get("GITHUB_RUN_ID", ""), "written": 0}
    try:
        _run(issue, stations, Path(model_dir), client, log_dir, archive_dir, grid_cache,
             stations_csv or (config.PROCESSED / "stations_v1.csv"), clock, status)
    except Exception as e:  # noqa: BLE001
        status["error"] = repr(e)[:300]
        raise
    finally:
        status["finished_utc"] = clock().isoformat(timespec="seconds")
        log_dir.mkdir(parents=True, exist_ok=True)
        with open(log_dir / "runs.jsonl", "a") as f:
            f.write(json.dumps(status, default=str) + "\n")
    return status


def _run(issue, stations, model_dir, client, log_dir, archive_dir, grid_cache, stations_csv, clock, status):
    from .pipeline import load_bundle
    client = client or PoliteClient(pause_s=1.0, backoff_s=5, max_retries=3)
    archive_dir = Path(archive_dir or (log_dir.parent / "archive"))
    path = log_path(issue, log_dir)
    issue_s = issue.isoformat()
    todo = [s for s in stations["station"] if (issue_s, s) not in logged_pairs(path)]
    if not todo:
        status["note"] = "already logged"
        return
    model_sha = verify_frozen(model_dir, stations_csv)
    m, g, cals = load_bundle(model_dir)
    obs_by = fetch_metars(client, stations["station"].tolist(), issue)
    pts, posted = fetch_hrrr_points(client, issue, stations, grid_cache if grid_cache is not None else {})
    status["hrrr_files"] = posted
    nbrs = features.neighbors_table(stations)
    by = features.group_points(pts)
    of = features.obs_features_at(pd.Timestamp(issue), obs_by)
    rows = pd.DataFrame([features.build_row(s, pd.Timestamp(issue), obs_by, by, nbrs, obs_feats=of) for s in todo])
    p = cals["model"].transform(m.predict(rows))
    pg = cals["gbm"].transform(g.predict(rows))
    written = clock()
    late = (written - issue) > timedelta(minutes=ON_TIME_MIN)
    fh_used = ",".join(str(x["fh"]) for x in posted if "error" not in x)
    out = []
    for i, s in enumerate(todo):
        o = obs_by.get(s)
        latest = o.index.max() if o is not None and len(o) else None
        out.append({"issue_utc": issue_s, "written_utc": written.isoformat(timespec="seconds"), "station": s,
                    "hrrr_cycle_utc": hrrr.usable_cycle(issue).isoformat(), "hrrr_fh_used": fh_used,
                    "metar_latest_utc": latest.isoformat() if latest is not None else "",
                    "model_sha256": model_sha, "code_commit": status["code_commit"], "late": late,
                    # full precision: calibrated forecasts sit on exact isotonic steps,
                    # and rounding can move them across the G2 threshold
                    **{f"p_{h}": float(p.iloc[i][f"p_{h}"]) for h in HORIZONS},
                    **{f"gbm_p_{h}": float(pg.iloc[i][f"p_{h}"]) for h in HORIZONS},
                    **{c: (None if pd.isna(rows.iloc[i][c]) else round(float(rows.iloc[i][c]), 4))
                       for c in BASELINE_LOG}})
    status.update(written=append_rows(path, out), late=late,
                  stations_without_metar=[s for s in todo if s not in obs_by])
    # Keep this hour's HRRR station values: the final lake-effect rule for the
    # live-season label needs 850 hPa temperature at each onset.
    try:
        hp = archive_dir / "hrrr" / f"hrrr_{issue:%Y%m%dT%H%M}.parquet"
        hp.parent.mkdir(parents=True, exist_ok=True)
        if not hp.exists():
            pts.to_parquet(hp, index=False)
    except Exception as e:  # noqa: BLE001
        status["archive_hrrr_error"] = repr(e)[:200]
    # Archives are best-effort: a failure here must not lose the forecasts.
    for name, fn in (("sqw", lambda: archive_alerts(client, archive_dir, issue)),
                     ("lamp", lambda: archive_lamp(client, archive_dir, issue, stations["station"].tolist()))):
        try:
            status[f"archived_{name}"] = fn()
        except Exception as e:  # noqa: BLE001
            status[f"archive_{name}_error"] = repr(e)[:200]


# ---------- uptime (Gate G3) ------------------------------------------------------
def load_logs(log_dirs, model_sha: str | None = None) -> pd.DataFrame:
    """All forecast rows from one or more log folders (e.g. Actions + laptop).
    Merge rule, fixed in advance: for each (issue, station) the EARLIEST
    written row wins; later duplicates from another source are ignored."""
    files = [f for d in log_dirs for f in sorted(Path(d).glob("forecasts_*.csv"))]
    if not files:
        return pd.DataFrame(columns=LOG_COLUMNS)
    df = pd.concat([pd.read_csv(f).assign(source=str(f.parent)) for f in files], ignore_index=True)
    df["issue_utc"] = pd.to_datetime(df["issue_utc"], utc=True)
    df["written_utc"] = pd.to_datetime(df["written_utc"], utc=True)
    if model_sha is not None:          # filter BEFORE removing duplicates
        df = df[df["model_sha256"] == model_sha]
    return df.sort_values("written_utc").drop_duplicates(["issue_utc", "station"], keep="first")


def uptime(log_dirs, start: datetime, end: datetime, n_stations: int, model_sha: str | None = None) -> dict:
    """Share of scheduled issue times in [start, end) with ALL stations written
    on time (written_utc - issue_utc <= 30 min), counting only rows from the
    frozen model if model_sha is given."""
    if isinstance(log_dirs, (str, Path)):
        log_dirs = [log_dirs]
    df = load_logs(log_dirs, model_sha)
    df = df[(df["written_utc"] - df["issue_utc"]) <= pd.Timedelta(minutes=ON_TIME_MIN)]
    first = pd.Timestamp(start).floor("h") + pd.Timedelta(minutes=hrrr.ISSUE_MINUTE)
    if first < pd.Timestamp(start):
        first += pd.Timedelta(hours=1)
    sched = pd.date_range(first, pd.Timestamp(end), freq="h", inclusive="left")
    per = df.groupby("issue_utc")["station"].nunique()
    ok = [t for t in sched if per.get(t, 0) >= n_stations]
    missing = [t.isoformat() for t in sched if per.get(t, 0) < n_stations]
    frac = len(ok) / len(sched) if len(sched) else float("nan")
    return {"scheduled_hours": len(sched), "on_time_hours": len(ok), "uptime": frac,
            "missed_or_partial": missing[:200], "G3_ok": bool(len(sched) and frac >= 0.95),
            "note": "G3 also needs the live-data commit times to agree with written_utc"}
