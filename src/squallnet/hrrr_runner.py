# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Run HRRR extraction tasks on this machine (same job as the Colab notebook):
one small parquet per (cycle, forecast hour), skipped if already present, so
the run can stop and resume at any time. Downloads in parallel threads (the
connection, ~7.5 MB/s here, is the limit; decoding is ~1.6 s per file).
"""
from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

from . import hrrr
from .netclient import PoliteClient

log = logging.getLogger(__name__)


def run_tasks(tasks: pd.DataFrame, stations: pd.DataFrame, out_dir: Path, workers: int = 6,
              time_budget_min: float | None = None, client_factory=None) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    todo = tasks[[not (out_dir / o).exists() for o in tasks["out"]]]
    if todo.empty:
        return {"done": 0, "failed": 0, "left": 0}
    make_client = client_factory or (lambda: PoliteClient(pause_s=0, backoff_s=10, max_retries=3))
    first = make_client()
    grib, recs = hrrr.fetch_subset(first, todo["url"].iloc[0])
    _, lat, lon = hrrr.decode(grib, recs, want_latlon=True)
    idx = hrrr.nearest_indices(lat, lon, stations["lat"].to_numpy(), stations["lon"].to_numpy())
    names = stations["station"].tolist()

    def one(r):
        g, rc = hrrr.fetch_subset(make_client(), r.url)
        fields, _, _ = hrrr.decode(g, rc, want_latlon=False)
        df = hrrr.extract(fields, idx, names, pd.Timestamp(r.cycle).to_pydatetime(), int(r.fh), lat, lon)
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
