# AI-assisted (Claude), 2026-11-25, see ai_log.md (revised after the Stage-1b audit)
"""Run HRRR extraction tasks on this machine (same job as the Colab notebook):
one small parquet per (cycle, forecast hour), skipped if already present, so
the run can stop and resume at any time.

- Memory: station values are taken from each GRIB message right away
  (hrrr.extract_points), so a task needs a few MB, not ~460 MB.
- The model grid (lat/lon) is decoded once and cached in grid.npz; to get it,
  tasks are tried in turn, so one missing file can't jam the run.
- Downloads run in a few threads; the connection (~7.5 MB/s here) is the limit.
"""
from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

from . import hrrr
from .netclient import PoliteClient

log = logging.getLogger(__name__)


def grid(tasks: pd.DataFrame, out_dir: Path, make_client, max_tries: int = 20, wanted=hrrr.WANTED):
    cache = Path(out_dir) / "grid.npz"
    if cache.exists():
        z = np.load(cache)
        return z["lat"], z["lon"]
    last = None
    for url in tasks["url"].head(max_tries):
        try:
            g, rc = hrrr.fetch_subset(make_client(), url, wanted)
            _, lat, lon = hrrr.decode(g, rc, want_latlon=True)
            np.savez_compressed(cache, lat=lat, lon=lon)
            return lat, lon
        except Exception as e:  # noqa: BLE001
            last = e
            log.warning("grid from %s failed: %r", url, e)
    raise RuntimeError(f"could not decode the HRRR grid from the first {max_tries} tasks: {last!r}")


def run_tasks(tasks: pd.DataFrame, stations: pd.DataFrame, out_dir: Path, workers: int = 2,
              time_budget_min: float | None = None, client_factory=None, wanted=hrrr.WANTED) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    todo = tasks[[not (out_dir / o).exists() for o in tasks["out"]]]
    if todo.empty:
        return {"done": 0, "failed": 0, "left": 0}
    make_client = client_factory or (lambda: PoliteClient(pause_s=0, backoff_s=10, max_retries=3))
    lat, lon = grid(todo, out_dir, make_client, wanted=wanted)
    idx = hrrr.nearest_indices(lat, lon, stations["lat"].to_numpy(), stations["lon"].to_numpy())
    names = stations["station"].tolist()
    nbhd = {r: hrrr.neighbour_indices(lat, lon, stations["lat"].to_numpy(), stations["lon"].to_numpy(), r, idx)
            for r in hrrr.NBHD_RADII_KM}   # used only for fields in hrrr.NBHD_FIELDS

    def one(r):
        g, rc = hrrr.fetch_subset(make_client(), r.url, wanted)
        df = hrrr.extract_points(g, rc, idx, names, pd.Timestamp(r.cycle).to_pydatetime(), int(r.fh), lat, lon, nbhd)
        tmp = out_dir / (r.out + ".tmp")
        df.to_parquet(tmp, index=False)
        tmp.replace(out_dir / r.out)
        return r.out

    t0, done, failed = time.time(), 0, []
    rows = list(todo.itertuples(index=False))
    for k in range(0, len(rows), 100):
        if time_budget_min is not None and (time.time() - t0) / 60 > time_budget_min:
            log.info("time budget reached; run again to continue")
            break
        with ThreadPoolExecutor(workers) as ex:
            futs = {ex.submit(one, r): r.out for r in rows[k:k + 100]}
            for f in as_completed(futs):
                try:
                    f.result()
                    done += 1
                except Exception as e:  # noqa: BLE001  a missing AWS file is logged, not fatal
                    failed.append({"out": futs[f], "error": repr(e)[:200]})
        log.info("%d done, %d failed, %.1f min", done, len(failed), (time.time() - t0) / 60)
    if failed:
        pd.DataFrame(failed).to_csv(out_dir / f"failed_{int(time.time())}.csv", index=False)
    left = sum(not (out_dir / o).exists() for o in tasks["out"])
    return {"done": done, "failed": len(failed), "left": left, "minutes": round((time.time() - t0) / 60, 1)}
