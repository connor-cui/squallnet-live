# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Read IEM 1-minute ASOS CSVs into a clean per-station minute frame.

Output columns (UTC minute index, complete grid, missing = NaN):
  vis_mi, tmpc, dwpc, sknt, drct, gust_kt, pres_hpa, ptype, is_snow, ptype_known
"""
from __future__ import annotations

import gzip
import io
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from . import config
from .visibility import VisCalibration, coeff_to_miles

log = logging.getLogger(__name__)

INHG_TO_HPA = 33.8639  # pres1 is station pressure in inches of mercury (NCEI DSI-6405)

# Precipitation identifier (NCEI DSI-6406 doc): NP = none, R = rain, S = snow,
# '-' light, '+' heavy. IEM keeps the first 2 characters. Codes P, P?, ?0-?3
# are not defined in the official docs (UNVERIFIED): treated as UNKNOWN precip,
# i.e. not snow, but recorded so the hand checks can judge their effect.
SNOW_CODES = {"S-", "S", "S+"}
NO_PRECIP_CODES = {"NP"}
MISSING_CODES = {"M", "", "--"}

VIS_CAL_PATH = config.PROCESSED / "vis_calibration.json"
ONEMIN_VARS = ["tmpf", "dwpf", "sknt", "drct", "gust_sknt", "vis1_coeff",
               "vis1_nd", "ptype", "pres1"]


def is_unknown_precip(code: pd.Series) -> pd.Series:
    known = SNOW_CODES | NO_PRECIP_CODES | MISSING_CODES
    return ~code.isin(known) & ~code.str.startswith("R")


def cache_path(raw_dir: Path, station: str, month_start) -> Path:
    return Path(raw_dir) / station / f"{station}_{month_start:%Y%m}.csv.gz"


def _read_text(path_or_buf) -> str:
    if isinstance(path_or_buf, (str, Path)):
        p = Path(path_or_buf)
        if p.suffix == ".gz":
            with gzip.open(p, "rt", encoding="utf-8", errors="replace") as f:
                return f.read()
        return p.read_text(encoding="utf-8", errors="replace")
    return path_or_buf.read()


def _repair_ptype_commas(text: str) -> tuple[str, int]:
    """IEM keeps the first 2 characters of the precip-type field, and once in a
    while those include a comma ('w,' or ', '), which splits the line into one
    field too many (3 rows in ~3,400 station-months, found 2026-11-26). Rejoin
    the split ptype field so the row parses; it then reads as unknown precip."""
    lines = text.split("\n")
    if not lines or "ptype" not in lines[0]:
        return text, 0
    head = lines[0].rstrip("\r").split(",")
    n, k = len(head), head.index("ptype")
    fixed = 0
    for i in range(1, len(lines)):
        parts = lines[i].rstrip("\r").split(",")
        if len(parts) == n + 1:
            parts[k:k + 2] = [parts[k] + parts[k + 1]]
            lines[i] = ",".join(parts)
            fixed += 1
    return "\n".join(lines), fixed


def parse_csv(path_or_buf, cal: VisCalibration | None = None) -> pd.DataFrame:
    """Parse one IEM 1-minute CSV (any subset of columns) to the clean frame."""
    text, fixed = _repair_ptype_commas(_read_text(path_or_buf))
    if fixed:
        log.info("repaired %d row(s) whose precip-type field contained a comma", fixed)
    raw = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    if "valid(UTC)" not in raw.columns:
        raise ValueError(f"expected a 'valid(UTC)' column, got {list(raw.columns)[:4]}; "
                         "request the data with tz=UTC")
    missing = {"vis1_coeff", "vis1_nd", "ptype"} - set(raw.columns)
    if missing:
        raise ValueError(f"1-minute file lacks required columns {sorted(missing)}")
    t = pd.to_datetime(raw["valid(UTC)"], format="%Y-%m-%d %H:%M", utc=True)

    def num(col):
        if col not in raw:
            return np.full(len(raw), np.nan)
        return pd.to_numeric(raw[col].replace({"M": np.nan, "": np.nan}), errors="coerce").to_numpy(float)

    if cal is None:
        cal = VisCalibration.load(VIS_CAL_PATH)
    nd = raw["vis1_nd"].str.strip().to_numpy()
    out = pd.DataFrame(index=pd.DatetimeIndex(t, name="valid"))
    out["vis_coeff"] = num("vis1_coeff")
    out["vis_nd"] = nd
    out["vis_mi"] = coeff_to_miles(out["vis_coeff"], nd, cal)
    out["tmpc"] = (num("tmpf") - 32.0) * 5.0 / 9.0
    out["dwpc"] = (num("dwpf") - 32.0) * 5.0 / 9.0
    out["sknt"] = num("sknt")
    out["drct"] = num("drct")
    out["gust_kt"] = num("gust_sknt")
    out["pres_hpa"] = num("pres1") * INHG_TO_HPA
    ptype = raw["ptype"].str.strip().to_numpy()
    out["ptype"] = ptype
    out = out[~out.index.duplicated(keep="first")].sort_index()
    return out


def to_minute_grid(df: pd.DataFrame, start=None, end=None) -> pd.DataFrame:
    """Reindex to every minute; derive is_snow and ptype_known."""
    if start is None or end is None:
        grid = pd.date_range(df.index.min(), df.index.max(), freq="1min")
    else:  # [start, end)
        grid = pd.date_range(start, end, freq="1min", inclusive="left")
    g = df.reindex(grid)
    p = g["ptype"].fillna("")
    g["ptype"] = p
    g["is_snow"] = p.isin(SNOW_CODES)
    g["is_unknown_precip"] = is_unknown_precip(p)
    g["ptype_known"] = ~p.isin(MISSING_CODES)
    return g


def load_station_winter(station: str, winter: int, raw_dir: Path = config.RAW_1MIN,
                        cal: VisCalibration | None = None):
    """Concatenate cached station-months for one winter onto a minute grid.

    Returns None if nothing is cached. Events in the last 90 min of March 31
    can't show recovery (known edge effect; affects very few events).
    """
    parts = []
    for ms in config.month_starts(winter):
        f = cache_path(raw_dir, station, ms)
        if f.exists():
            try:
                parts.append(parse_csv(f, cal))
            except pd.errors.EmptyDataError:
                log.warning("empty cache file %s skipped; delete it and re-download", f)
    if not parts:
        return None
    df = pd.concat(parts).sort_index()
    df = df[~df.index.duplicated(keep="first")]
    lo, hi = config.winter_bounds(winter)
    return to_minute_grid(df, lo, hi)
