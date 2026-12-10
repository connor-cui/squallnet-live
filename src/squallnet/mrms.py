# AI-assisted (Claude), 2026-12-10, see ai_log.md
"""Observed radar (MRMS MergedReflectivityQCComposite) for model inputs.

Why: the strict label needs radar echo near the station at onset (radar.py
RadarRule), and the 0-90 min lead is where observed radar is expected to beat
NWP (docs/research/reports/Breaking the SquallNet skill plateau.md). The model
never saw radar before.

Source, checked 2026-12-10 by decoding one file (2022-01-15 00:20:34):
  s3://noaa-mrms-pds (public HTTPS), key
  CONUS/MergedReflectivityQCComposite_00.50/YYYYMMDD/
      MRMS_MergedReflectivityQCComposite_00.50_YYYYMMDD-HHMMSS.grib2.gz
  GRIB2 (discipline 209, cat 10, num 0), grid_png packing, 7000 x 3500 at
  0.01 deg, first point 54.995N 230.005E (= -129.995), rows run north to south.
  Values in dBZ; -99 = no echo, -999 = no coverage. Archive from 2020-10-14.
  Files are about 1.5 MB, every ~2 min, seconds in the name vary.

No information from after the issue time: a frame is used only if its
timestamp is at least LATENCY_MIN before the issue time (files post ~45 s
after their timestamp; the live job would see the same frame).

Stored per frame: a crop over the study region as int8 (dBZ*2, clipped), with
NO_ECHO and NO_COVER codes, so features can be recomputed without downloading.
"""
from __future__ import annotations

import gzip
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import config

BUCKET = "https://noaa-mrms-pds.s3.amazonaws.com"
PRODUCT = "MergedReflectivityQCComposite_00.50"
LATENCY_MIN = 2.0
# grid
NI, NJ, RES = 7000, 3500, 0.01
LAT_TOP, LON_LEFT = 54.995, -129.995
# study crop (stations 37.8-47.3N, 91.5-67.8W, plus ~250 km)
CROP_N, CROP_S, CROP_W, CROP_E = 50.0, 35.0, -95.0, -64.5
NO_ECHO, NO_COVER = -100, -128        # int8 codes (dBZ*2 otherwise, clipped to [-64, 126])
RAW_DIR = config.DATA / "raw" / "mrms"
_KEY_RE = re.compile(r"_(\d{8})-(\d{6})\.grib2\.gz$")


def crop_slices() -> tuple[slice, slice]:
    r0 = int(round((LAT_TOP - CROP_N) / RES)); r1 = int(round((LAT_TOP - CROP_S) / RES)) + 1
    c0 = int(round((CROP_W - LON_LEFT) / RES)); c1 = int(round((CROP_E - LON_LEFT) / RES)) + 1
    return slice(r0, r1), slice(c0, c1)


def crop_latlon() -> tuple[np.ndarray, np.ndarray]:
    rs, cs = crop_slices()
    lat = LAT_TOP - RES * np.arange(rs.start, rs.stop)
    lon = LON_LEFT + RES * np.arange(cs.start, cs.stop)
    return lat, lon


def key_time(key: str) -> pd.Timestamp | None:
    m = _KEY_RE.search(key)
    if not m:
        return None
    return pd.Timestamp(datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S"), tz="UTC")


def list_day(client, day: pd.Timestamp, product: str = PRODUCT) -> pd.DataFrame:
    """All files of one UTC day: columns key, time (sorted)."""
    prefix = f"CONUS/{product}/{pd.Timestamp(day):%Y%m%d}/"
    keys, token = [], None
    while True:
        params = {"list-type": "2", "prefix": prefix}
        if token:
            params["continuation-token"] = token
        r = client.get(BUCKET + "/", params=params)
        txt = r.text
        keys += re.findall(r"<Key>([^<]+)</Key>", txt)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", txt)
        if "<IsTruncated>true</IsTruncated>" not in txt or not m:
            break
        token = m.group(1)
    df = pd.DataFrame({"key": keys})
    df["time"] = [key_time(k) for k in keys]
    return df.dropna(subset=["time"]).sort_values("time").reset_index(drop=True)


def pick(files: pd.DataFrame, t: pd.Timestamp, latency_min: float = LATENCY_MIN,
         max_age_min: float = 10.0):
    """Newest file stamped at least latency_min before t and at most
    max_age_min old; None if there is none."""
    t = pd.Timestamp(t)
    lim = t - pd.Timedelta(minutes=latency_min)
    ok = files[(files["time"] <= lim) & (files["time"] >= lim - pd.Timedelta(minutes=max_age_min))]
    return None if ok.empty else ok.iloc[-1]


def decode_crop(gz_bytes: bytes) -> np.ndarray:
    """GRIB2 bytes (gzipped) -> int8 crop over the study region."""
    import eccodes
    h = eccodes.codes_new_from_message(gzip.decompress(gz_bytes))
    try:
        ni, nj = eccodes.codes_get(h, "Ni"), eccodes.codes_get(h, "Nj")
        if (ni, nj) != (NI, NJ) or abs(eccodes.codes_get(h, "latitudeOfFirstGridPointInDegrees") - LAT_TOP) > 1e-3:
            raise ValueError(f"unexpected MRMS grid {ni}x{nj}")
        v = eccodes.codes_get_values(h).astype(np.float32).reshape(NJ, NI)
    finally:
        eccodes.codes_release(h)
    rs, cs = crop_slices()
    return to_int8(v[rs, cs])


def to_int8(dbz: np.ndarray) -> np.ndarray:
    out = np.clip(np.round(dbz * 2), -64, 126).astype(np.int8)
    out[dbz <= -998] = NO_COVER
    out[(dbz > -998) & (dbz <= -98)] = NO_ECHO
    return out


def to_dbz(c: np.ndarray) -> np.ndarray:
    """int8 crop -> float dBZ; no echo -> -30 (below any threshold); no coverage -> NaN."""
    d = c.astype(np.float32) / 2
    d[c == NO_ECHO] = -30.0
    d[c == NO_COVER] = np.nan
    return d


def frame_path(t: pd.Timestamp, root: Path = RAW_DIR) -> Path:
    t = pd.Timestamp(t)
    return Path(root) / f"{t:%Y%m%d}" / f"{t:%H%M%S}.npz"


def save_frame(c: np.ndarray, t: pd.Timestamp, root: Path = RAW_DIR) -> Path:
    p = frame_path(t, root)
    p.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(p, c=c)
    return p


def load_frame(p: Path) -> np.ndarray:
    with np.load(p) as z:
        return z["c"]


def frames_needed(issues: pd.DatetimeIndex, lag_min: float = 20.0) -> pd.DatetimeIndex:
    """Target times: each issue time and issue - lag (for motion)."""
    t = pd.DatetimeIndex(issues)
    return t.union(t - pd.Timedelta(minutes=lag_min)).sort_values()


# ---------- fetching the development sample (AI-assisted (Claude), 2026-12-10) ----------
def issue_times(days) -> pd.DatetimeIndex:
    """HH:20 issue times of every sampled day (all 24 hours)."""
    out = []
    for d in pd.to_datetime(pd.Series(list(days)), utc=True).dt.normalize():
        out.append(pd.date_range(d + pd.Timedelta(minutes=20), periods=24, freq="h"))
    return pd.DatetimeIndex(np.concatenate(out)) if out else pd.DatetimeIndex([], tz="UTC")


def fetch_days(client, days, root: Path = RAW_DIR, log=print) -> pd.DataFrame:
    """Download and crop every frame needed for the issue times of `days`.
    Resumable: frames already on disk are skipped. Returns the index rows
    (target time -> file time) and appends them to root/index.csv."""
    targets = frames_needed(issue_times(days))
    listing: dict = {}
    rows = []
    idx_path = Path(root) / "index.csv"
    done = set()
    if idx_path.exists():
        prev = pd.read_csv(idx_path)
        done = set(pd.to_datetime(prev["target"], utc=True))
    for t in targets:
        if t in done:
            continue
        files = []
        for day in {(t - pd.Timedelta(minutes=LATENCY_MIN + 10)).normalize(), t.normalize()}:
            if day not in listing:
                listing[day] = list_day(client, day)
            files.append(listing[day])
        f = pick(pd.concat(files, ignore_index=True).sort_values("time"), t)
        row = {"target": t.isoformat(), "file_time": None, "key": None, "status": "missing"}
        if f is not None:
            p = frame_path(f["time"], root)
            if not p.exists():
                try:
                    c = decode_crop(client.get(f"{BUCKET}/{f['key']}").content)
                    save_frame(c, f["time"], root)
                except Exception as e:  # noqa: BLE001
                    row["status"] = f"error: {repr(e)[:80]}"
                    rows.append(row)
                    continue
            row.update(file_time=f["time"].isoformat(), key=f["key"], status="ok")
        rows.append(row)
        if len(rows) % 50 == 0:
            _append_index(idx_path, rows); rows = []
            log(f"{t:%Y-%m-%d %H:%M} done")
        if len(listing) > 4:                       # keep memory small
            for k in sorted(listing)[:-2]:
                listing.pop(k)
    _append_index(idx_path, rows)
    return pd.read_csv(idx_path)


def _append_index(path: Path, rows: list) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, mode="a", header=not path.exists(), index=False)
