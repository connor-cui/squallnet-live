# AI-assisted (Claude), 2026-11-27, see ai_log.md
"""Data provenance manifests (methods-section record, audit 2026-11-27).

For each raw-data folder: one row per file (relative path, bytes, SHA-256,
modified time UTC), written to data/provenance/ (tracked in git, unlike
data/raw/). The 1-minute fetch log (UTC time + full request URL per file) is
copied there too. URLs and parameters of each source are in docs/plan.md
section 4 and 13 and in the download modules' docstrings. The holdout folder
is never read here.
"""
from __future__ import annotations

import hashlib
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from . import config

RAW_DIRS = ("asos_1min", "metar", "sqw", "lakes", "hrrr_points", "radar_crops")


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def manifest(folder: Path) -> pd.DataFrame:
    rows = []
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file() and not p.name.endswith(".tmp"):
            st = p.stat()
            rows.append({"file": p.relative_to(folder).as_posix(), "bytes": st.st_size, "sha256": _sha(p),
                         "modified_utc": datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(timespec="seconds")})
    return pd.DataFrame(rows, columns=["file", "bytes", "sha256", "modified_utc"])


def write_all(raw: Path | None = None, out: Path | None = None, dirs=RAW_DIRS) -> dict:
    raw = Path(raw or config.DATA / "raw")
    out = Path(out or config.DATA / "provenance")
    if "holdout" in str(raw).lower():
        raise config.HoldoutAccessError("provenance never reads the holdout folder")
    out.mkdir(parents=True, exist_ok=True)
    counts = {}
    for d in dirs:
        if (raw / d).exists():
            m = manifest(raw / d)
            m.to_csv(out / f"{d}_manifest.csv", index=False, lineterminator="\n")
            counts[d] = len(m)
    log = raw / "asos_1min" / "fetch_log.csv"
    if log.exists():
        shutil.copyfile(log, out / "asos_1min_fetch_log.csv")
    return counts
