# AI-assisted (Claude), 2026-11-26, see ai_log.md
"""Radar features for the radar-confirmed label (G1 round 4).

Source: IEM N0Q national composite PNG (same archive the hand-check panels use).
Format, checked 2026-11-26 against IEM's mosaic docs, a .wld world file and the
palette colours:
  - paletted PNG, EPSG:4326, 0.005 deg pixels, upper-left corner 126W 50N
    (12200 x 5400 since 8 Aug 2014);
  - pixel index 0 = no echo; otherwise dBZ = 0.5 * index - 32.5
    (-32 to +90 dBZ in 0.5 dBZ steps).

Each national frame (~4 MB) is downloaded once, cropped around every station
that needs it, and only the small crops are kept (data/raw/radar_crops/).
"""
from __future__ import annotations

import io
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from . import config

log = logging.getLogger(__name__)

RES = 0.005
LON0, LAT0 = -126.0, 50.0
HALF_LAT, HALF_LON = 1.0, 1.4       # crop: +/-1.0 deg lat, +/-1.4 deg lon (>= 100 km at 45N)
OFFSETS = (-30, 0, 30)              # minutes from onset (frame = floor to 5 min)
ECHO_DBZ = 10.0                     # "echo" threshold for coverage
CROP_DIR = config.DATA / "raw" / "radar_crops"
URL = ("https://mesonet.agron.iastate.edu/archive/data/{t:%Y/%m/%d}/GIS/"
       "uscomp/n0q_{t:%Y%m%d%H%M}.png")


def frame_time(onset, off_min: int) -> pd.Timestamp:
    t = pd.Timestamp(onset)
    if t.tzinfo is None:
        t = t.tz_localize("UTC")
    return (t.tz_convert("UTC") + pd.Timedelta(minutes=off_min)).floor("5min")


def to_dbz(idx: np.ndarray) -> np.ndarray:
    """Pixel index -> dBZ, NaN where there is no echo (index 0)."""
    idx = np.asarray(idx)
    out = 0.5 * idx.astype(float) - 32.5
    out[idx == 0] = np.nan
    return out


NAT_SHAPE = (5400, 12200)          # rows, cols of the national N0Q composite since 8 Aug 2014
BLANK_LOG = "blank_frames.txt"     # frames served but with no echo anywhere (outages) -> missing
CLEAR_LOG = "clear_frames.txt"     # all-zero crops whose national frame was checked and has echo


def decode(png: bytes) -> np.ndarray:
    from PIL import Image
    im = Image.open(io.BytesIO(png))
    if im.mode != "P":
        raise ValueError(f"expected a paletted N0Q PNG, got mode {im.mode}")
    arr = np.asarray(im)
    # Audit fix 2026-11-27: a different size would silently misplace every crop.
    if arr.shape != NAT_SHAPE:
        raise ValueError(f"expected an N0Q composite of {NAT_SHAPE}, got {arr.shape}")
    return arr


def _read_times(path: Path) -> set:
    if not path.exists():
        return set()
    return {pd.Timestamp(x.strip().rstrip("Z"), tz="UTC") for x in path.read_text().split() if x.strip()}


def _log_time(path: Path, t: pd.Timestamp) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(f"{t:%Y-%m-%dT%H:%M}Z\n")


def blank_frames(root: Path = CROP_DIR) -> set:
    """Frame times whose national composite was blank (a data outage)."""
    return _read_times(Path(root) / BLANK_LOG)


def crop(arr: np.ndarray, lat: float, lon: float) -> np.ndarray:
    """Fixed-size crop centred on the station; pixels outside the image are 0."""
    nr, nc = int(round(2 * HALF_LAT / RES)), int(round(2 * HALF_LON / RES))
    r0 = int(round((LAT0 - (lat + HALF_LAT)) / RES))
    c0 = int(round(((lon - HALF_LON) - LON0) / RES))
    out = np.zeros((nr, nc), dtype=np.uint8)
    rs, cs = max(r0, 0), max(c0, 0)
    re, ce = min(r0 + nr, arr.shape[0]), min(c0 + nc, arr.shape[1])
    if re > rs and ce > cs:
        out[rs - r0:re - r0, cs - c0:ce - c0] = arr[rs:re, cs:ce]
    return out


def _dist_km(shape, lat: float) -> np.ndarray:
    nr, nc = shape
    dy = (np.arange(nr) - (nr - 1) / 2) * RES * 111.2
    dx = (np.arange(nc) - (nc - 1) / 2) * RES * 111.2 * np.cos(np.radians(lat))
    return np.hypot(dy[:, None], dx[None, :])


def crop_features(c: np.ndarray, lat: float) -> dict:
    """Echo at the station and echo coverage around it, from one crop."""
    d = _dist_km(c.shape, lat)
    dbz = to_dbz(c)
    echo = np.nan_to_num(dbz, nan=-99) >= ECHO_DBZ
    near = d <= 10
    out = {"stn_max_dbz": float(np.nanmax(np.where(near, dbz, np.nan))) if np.isfinite(dbz[near]).any()
           else np.nan}
    for r in (10, 25, 50, 100):
        m = d <= r
        out[f"cov{r}"] = float(echo[m].mean())
    return out


def crop_path(station: str, t: pd.Timestamp, root: Path = CROP_DIR) -> Path:
    return root / station / f"{t:%Y%m%d%H%M}.npz"


def needs(events: pd.DataFrame, coords: dict, offsets=OFFSETS) -> dict:
    """{frame time: [(station, lat, lon), ...]} for events (columns station, onset)."""
    out: dict = {}
    for s, on in zip(events["station"], events["onset"]):
        lat, lon = coords[s]
        for off in offsets:
            out.setdefault(frame_time(on, off), set()).add((s, lat, lon))
    return {t: sorted(v) for t, v in sorted(out.items())}


def fetch_crops(client, need: dict, root: Path = CROP_DIR, missing_log: Path | None = None) -> dict:
    """Download each needed national frame once and save the station crops.
    Resumable: frames whose crops all exist are skipped. A 404 is logged as
    missing; any other error raises."""
    import requests
    n_get = n_miss = n_blank = 0
    blank = blank_frames(root)
    for t, stations in need.items():
        if t in blank:
            continue
        todo = [x for x in stations if not crop_path(x[0], t, root).exists()]
        if not todo:
            continue
        try:
            r = client.get(URL.format(t=t))
            arr = decode(r.content)
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code == 404:
                n_miss += 1
                if missing_log is not None:
                    _log_time(Path(missing_log), t)
                continue
            raise
        if not arr.any():
            # Audit fix 2026-11-27: a served-but-blank national frame is an outage,
            # not "no echo"; record it and save no crops (features -> missing).
            n_blank += 1
            _log_time(Path(root) / BLANK_LOG, t)
            continue
        n_get += 1
        for s, lat, lon in todo:
            p = crop_path(s, t, root)
            p.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(p, idx=crop(arr, lat, lon))
        del arr
    return {"frames_downloaded": n_get, "frames_missing": n_miss, "frames_blank": n_blank}


def recheck_blank(client, need: dict, root: Path = CROP_DIR) -> dict:
    """For crops saved before the blank-frame check: where every saved crop of a
    frame is all zero, download the national frame once and log it as blank
    (outage) or clear (real absence of echo near those stations)."""
    root = Path(root)
    done = blank_frames(root) | _read_times(root / CLEAR_LOG)
    n_blank = n_clear = 0
    for t, stations in need.items():
        if t in done:
            continue
        paths = [crop_path(s, t, root) for s, _, _ in stations]
        paths = [p for p in paths if p.exists()]
        if not paths or any(np.load(p)["idx"].any() for p in paths):
            continue
        arr = decode(client.get(URL.format(t=t)).content)
        if arr.any():
            n_clear += 1
            _log_time(root / CLEAR_LOG, t)
        else:
            n_blank += 1
            _log_time(root / BLANK_LOG, t)
        del arr
    return {"rechecked_blank": n_blank, "rechecked_clear": n_clear}


def candidates(catalog: pd.DataFrame) -> pd.DataFrame:
    """Events that pass every station rule except the lake rule. The radar test
    is computed for all of them, so an event the Stage-2 lake rule releases
    already has its radar result (audit fix 2026-11-27)."""
    from .label import LabelParams
    p = LabelParams()
    c = catalog
    warm = c["warm"].astype(bool) if "warm" in c.columns else False
    pre = (c["n_signals"] >= p.min_signals) & c["recovered"].astype(bool) \
        & ~c["synoptic"].astype(bool) & ~warm
    return c[pre | c["strict"].astype(bool)]


def event_features(events: pd.DataFrame, coords: dict, root: Path = CROP_DIR,
                   offsets=OFFSETS) -> pd.DataFrame:
    """One row per event: features at each offset, named e.g. 'cov100_0', 'stn_max_dbz_m30'.
    Missing crops give NaN."""
    rows = []
    blank = blank_frames(root)
    for s, on in zip(events["station"], events["onset"]):
        lat, _ = coords[s]
        row = {"station": s, "onset": on}
        for off in offsets:
            tag = f"m{-off}" if off < 0 else (f"p{off}" if off > 0 else "0")
            t = frame_time(on, off)
            p = crop_path(s, t, root)
            if p.exists() and t not in blank:
                f = crop_features(np.load(p)["idx"], lat)
            else:
                f = {"stn_max_dbz": np.nan, **{f"cov{r}": np.nan for r in (10, 25, 50, 100)}}
            row.update({f"{k}_{tag}": v for k, v in f.items()})
        rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Radar-confirmed label (chosen 2026-11-26 on the 180 events judged in rounds
# 1-3; see docs/handcheck_criteria.md "Round 4"). A station-strict event stays
# strict only if, in the composite frame at onset:
#   - echo (>= 10 dBZ) covers >= 15% of the 10 km disk around the station
#     (rejects fog / no-echo events), and
#   - echo covers <= 40% of the 100 km disk (rejects broad synoptic shields).
# Missing radar at onset -> not strict (class "radar_missing"), counted.
# ---------------------------------------------------------------------------
from dataclasses import asdict, dataclass  # noqa: E402
import hashlib  # noqa: E402
import inspect  # noqa: E402
import json  # noqa: E402


@dataclass(frozen=True)
class RadarRule:
    echo_dbz: float = ECHO_DBZ
    min_cov10: float = 0.15
    max_cov100: float = 0.40

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)


def radar_label_version(station_version: str, rule: RadarRule = RadarRule()) -> str:
    """Combined hash: station label version + this module's code + rule thresholds."""
    import sys
    h = hashlib.sha256()
    h.update(station_version.encode())
    h.update(inspect.getsource(sys.modules[__name__]).encode())
    h.update(rule.to_json().encode())
    return h.hexdigest()[:16]


def apply_radar_rule(catalog: pd.DataFrame, feats: pd.DataFrame,
                     rule: RadarRule = RadarRule()) -> pd.DataFrame:
    """feats: event_features() rows (station, onset, cov10_0, cov100_0, ...).
    Adds radar columns, sets strict &= radar_ok, relabels rejected strict events
    and replaces label_version with the combined hash (station version kept in
    `station_label_version`)."""
    if rule.echo_dbz != ECHO_DBZ:
        raise ValueError("feature threshold is fixed at ECHO_DBZ")
    c = catalog.copy()
    if "station_label_version" in c.columns:
        raise ValueError("radar rule already applied to this catalog")
    if feats.empty:      # e.g. an early live catalog with no candidates
        feats = pd.DataFrame({"station": pd.Series(dtype=object), "onset": pd.Series(dtype="datetime64[us, UTC]"),
                              "cov10_0": pd.Series(dtype=float), "cov100_0": pd.Series(dtype=float)})
    f = feats.set_index(["station", "onset"])
    key = list(zip(c["station"], c["onset"]))
    cov10 = np.array([f["cov10_0"].get(k, np.nan) for k in key], float)
    cov100 = np.array([f["cov100_0"].get(k, np.nan) for k in key], float)
    c["radar_cov10_0"], c["radar_cov100_0"] = cov10, cov100
    was = c["strict"].astype(bool).to_numpy()
    # Tested = has a feature row; station-strict events are always treated as tested.
    tested = np.array([k in f.index for k in key], bool) | was
    missing = np.isnan(cov10) | np.isnan(cov100)
    no_echo = ~missing & (cov10 < rule.min_cov10)
    broad = ~missing & (cov100 > rule.max_cov100)
    ok = ~missing & ~no_echo & ~broad
    # Precedence as before the audit fix: broad shield over no echo.
    rcls = np.where(~tested, "untested", np.where(missing, "radar_missing",
                    np.where(broad, "broad_echo", np.where(no_echo, "no_echo", "ok"))))
    c["radar_class"] = rcls          # audit fix 2026-11-27: kept for the Stage-2 lake rule
    c["radar_ok"] = ok
    c["strict"] = was & ok
    cls = c["event_class"].to_numpy(object).copy()
    rej = was & ~ok
    cls[rej] = rcls[rej]
    c["event_class"] = cls
    c["station_label_version"] = c["label_version"]
    vers = {v: radar_label_version(v, rule) for v in c["station_label_version"].unique()}
    c["label_version"] = c["station_label_version"].map(vers)
    return c
