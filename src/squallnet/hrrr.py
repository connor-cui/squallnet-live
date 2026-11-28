# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""HRRR point extraction by byte range (AWS bucket noaa-hrrr-bdp-pds).

Each sfc file has a text index (.idx): one line per GRIB message,
"msg:start_byte:d=YYYYMMDDHH:VAR:level:fcst:". We fetch only the messages we
need, decode them with eccodes, and keep the nearest grid point to each
station. Heavy runs happen on Colab (notebooks/hrrr_extract.ipynb).

Availability rule (no look-ahead): a forecast issued at time t may use the
newest cycle c with c + HRRR_LATENCY_MIN <= t. The audit's S3 listing showed
f01 ~52-63 min and f02-f03 up to ~67 min after the cycle, so we use 75 min
and issue forecasts at HH:20: the usable cycle is then HH-1, with margin for
f01-f04. (Revised after the Stage 2 audit; the live job logs actual posting
times so this margin can be checked.)

Revised after the Stage 2 audit:
- HGT:925 mb is NOT in the wrfsfc files; its height is estimated from the
  1000 and 850 mb heights with the hypsometric equation.
- HRRR u/v are grid-relative (Lambert conformal); they are rotated to
  earth-relative before computing wind direction.
- Ingredients are computed for all rows at once (vectorized).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import re

import numpy as np
import pandas as pd

BUCKET = "https://noaa-hrrr-bdp-pds.s3.amazonaws.com"
HRRR_LATENCY_MIN = 75
ISSUE_MINUTE = 20
HRRR_V4_START = datetime(2020, 12, 2, 12, tzinfo=timezone.utc)  # SCN 20-46
PRESSURE_LEVELS = (1000, 925, 850, 700)
FORECAST_HOURS = (1, 2, 3, 4)
# HRRR Lambert conformal grid (from the GRIB headers, checked by the audit):
LOV_DEG = 262.5            # orientation longitude (= -97.5)
LATIN1_DEG = 38.5          # true latitude
RD_OVER_G = 287.04 / 9.80665

WANTED = [
    r":VIS:surface:", r":GUST:surface:", r":PRES:surface:", r":HGT:surface:",
    r":CSNOW:surface:", r":PRATE:surface:", r":REFC:entire atmosphere:",
    r":(TMP|DPT):2 m above ground:", r":(UGRD|VGRD):10 m above ground:",
    r":(TMP|DPT|UGRD|VGRD|HGT):(1000|925|850|700) mb:",   # HGT:925 is absent; harmless
]
# Final lake rule (AI-assisted (Claude), 2026-11-27, see ai_log.md): 850 hPa
# temperature at stations, plus the lake surface at points inside the lakes
# (skin temperature, land mask, ice cover; one message each in wrfsfc, checked
# against a saved 2022-03-28 index). About 4 messages instead of ~30.
LAKE_WANTED = [r":TMP:850 mb:", r":TMP:surface:", r":LAND:surface:", r":ICEC:surface:"]


def sfc_url(cycle: datetime, fh: int) -> str:
    return f"{BUCKET}/hrrr.{cycle:%Y%m%d}/conus/hrrr.t{cycle:%H}z.wrfsfcf{fh:02d}.grib2"


def usable_cycle(issue: datetime, latency_min: int = HRRR_LATENCY_MIN) -> datetime:
    """Newest cycle whose output is available at `issue`."""
    t = issue - timedelta(minutes=latency_min)
    c = t.replace(minute=0, second=0, microsecond=0)
    if c < HRRR_V4_START:
        raise ValueError(f"{issue} needs a cycle before HRRR v4 ({HRRR_V4_START})")
    return c


def has_v4_cycle(issue: datetime) -> bool:
    try:
        usable_cycle(issue)
        return True
    except ValueError:
        return False


@dataclass
class IdxRecord:
    msg: int
    start: int
    end: int | None          # inclusive; None = to end of file
    var: str
    level: str
    line: str

    @property
    def key(self) -> str:
        return f"{self.var}:{self.level}"


def parse_idx(text: str) -> list[IdxRecord]:
    lines = [l for l in text.strip().splitlines() if l.strip()]
    starts = [int(l.split(":")[1]) for l in lines]
    out = []
    for i, l in enumerate(lines):
        parts = l.split(":")
        end = starts[i + 1] - 1 if i + 1 < len(lines) else None
        out.append(IdxRecord(int(parts[0]), starts[i], end, parts[3], parts[4], l))
    return out


def select(records: list[IdxRecord], wanted=WANTED) -> list[IdxRecord]:
    pats = [re.compile(w) for w in wanted]
    return [r for r in records if any(p.search(r.line + ":") for p in pats)]


def merge_ranges(records: list[IdxRecord]) -> list[tuple[int, int | None]]:
    out: list[list] = []
    for r in records:
        if out and out[-1][1] is not None and r.start == out[-1][1] + 1:
            out[-1][1] = r.end
        else:
            out.append([r.start, r.end])
    return [tuple(x) for x in out]


def fetch_subset(client, url: str, wanted=WANTED, meta: dict | None = None) -> tuple[bytes, list[IdxRecord]]:
    """Download only the wanted messages. Returns GRIB bytes and the records,
    in file order (the decoded messages come back in this same order).
    If `meta` is given, the index's Last-Modified header (when S3 got the
    file) is stored there, to check the availability margin over the season."""
    ir = client.get(url + ".idx")
    if meta is not None:
        meta["last_modified"] = (getattr(ir, "headers", None) or {}).get("Last-Modified")
    recs = select(parse_idx(ir.text), wanted)
    if not recs:
        raise RuntimeError(f"no wanted fields in {url}.idx")
    chunks = []
    for s, e in merge_ranges(recs):
        rng = f"bytes={s}-{'' if e is None else e}"
        chunks.append(client.get(url, headers={"Range": rng}).content)
    return b"".join(chunks), recs


def decode(grib: bytes, recs: list[IdxRecord], want_latlon: bool = True):
    """Decode messages with eccodes, in memory. Message boundaries come from
    the index: each record is (end - start + 1) bytes, the last runs to the end.
    Returns (fields{key: 2D array}, lat2d, lon2d); lat/lon are None if
    want_latlon is False (they are the same for every file, so cache them)."""
    import eccodes
    fields, lat, lon = {}, None, None
    pos = 0
    for r in recs:
        n = (r.end - r.start + 1) if r.end is not None else len(grib) - pos
        msg = grib[pos:pos + n]
        pos += n
        if len(msg) != n or msg[:4] != b"GRIB":
            raise RuntimeError(f"record {r.key}: bad message bytes at offset {pos - n}")
        gid = eccodes.codes_new_from_message(msg)
        try:
            try:   # regular grids use Ni/Nj; Lambert (HRRR) uses Nx/Ny
                ni, nj = eccodes.codes_get(gid, "Ni"), eccodes.codes_get(gid, "Nj")
            except eccodes.KeyValueNotFoundError:
                ni, nj = eccodes.codes_get(gid, "Nx"), eccodes.codes_get(gid, "Ny")
            fields[r.key] = eccodes.codes_get_values(gid).reshape(nj, ni)
            if want_latlon and lat is None:
                lat = eccodes.codes_get_array(gid, "latitudes").reshape(nj, ni)
                lon = eccodes.codes_get_array(gid, "longitudes").reshape(nj, ni)
                lon = np.where(lon > 180, lon - 360, lon)
        finally:
            eccodes.codes_release(gid)
    if pos != len(grib):
        raise RuntimeError(f"{len(grib) - pos} bytes left over after {len(recs)} messages")
    return fields, lat, lon


def extract_points(grib: bytes, recs: list[IdxRecord], idx: list[tuple[int, int]], stations: list[str],
                   cycle: datetime, fh: int, lat2d=None, lon2d=None, nbhd: dict | None = None) -> pd.DataFrame:
    """Like decode() + extract(), but keeps only the station values of each
    message and drops the full field at once (a decoded field is ~15 MB;
    holding ~30 per task in several threads does not fit in this laptop's
    memory; Stage-1b audit)."""
    import eccodes
    cols = {"station": stations, "cycle": [cycle] * len(stations), "fh": [fh] * len(stations),
            "valid": [cycle + timedelta(hours=fh)] * len(stations)}
    if lat2d is not None:
        cols["grid_lat"] = [float(lat2d[j, i]) for j, i in idx]
        cols["grid_lon"] = [float(lon2d[j, i]) for j, i in idx]
    pos = 0
    for r in recs:
        n = (r.end - r.start + 1) if r.end is not None else len(grib) - pos
        msg = grib[pos:pos + n]
        pos += n
        if len(msg) != n or msg[:4] != b"GRIB":
            raise RuntimeError(f"record {r.key}: bad message bytes at offset {pos - n}")
        gid = eccodes.codes_new_from_message(msg)
        try:
            try:
                ni = eccodes.codes_get(gid, "Ni")
            except eccodes.KeyValueNotFoundError:
                ni = eccodes.codes_get(gid, "Nx")
            values = eccodes.codes_get_values(gid)
            cols[r.key] = [float(values[j * ni + i]) for j, i in idx]
            # nbhd: radius_km -> list of flat index arrays (neighbour_indices)
            if nbhd and r.key in NBHD_FIELDS:
                agg = NBHD_FIELDS[r.key]
                f = np.nanmin if agg == "min" else np.nanmax
                for rad, nb in nbhd.items():
                    cols[nbhd_col(r.key, agg, rad)] = [float(f(values[k])) if len(k) else float("nan") for k in nb]
            values = None          # free the full field before the next message
        finally:
            eccodes.codes_release(gid)
    if pos != len(grib):
        raise RuntimeError(f"{len(grib) - pos} bytes left over after {len(recs)} messages")
    return pd.DataFrame(cols)


def nearest_indices(lat2d, lon2d, lats, lons) -> list[tuple[int, int]]:
    """Grid (j, i) nearest each point, by great-circle distance."""
    la = np.radians(lat2d).ravel()
    lo = np.radians(lon2d).ravel()
    out = []
    for p_lat, p_lon in zip(lats, lons):
        p1, l1 = np.radians(p_lat), np.radians(p_lon)
        d = np.sin((la - p1) / 2) ** 2 + np.cos(p1) * np.cos(la) * np.sin((lo - l1) / 2) ** 2
        out.append(np.unravel_index(int(np.argmin(d)), lat2d.shape))
    return [(int(j), int(i)) for j, i in out]


# Neighbourhood statistics, added 2026-11-27 before the training extraction
# (audit: a single 3 km grid point punishes HRRR for a band displaced by
# 10-30 km, which makes a weak baseline; and they cannot be added later without
# downloading the files again). AI-assisted (Claude), see ai_log.md.
NBHD_RADII_KM = (10, 25)
NBHD_FIELDS = {"VIS:surface": "min", "REFC:entire atmosphere": "max", "CSNOW:surface": "max"}


def nbhd_col(key: str, agg: str, r_km: int) -> str:
    return f"{key}:n{agg}{r_km}"


def neighbour_indices(lat2d, lon2d, lats, lons, radius_km: float, near=None) -> list[np.ndarray]:
    """Flat grid indices within radius_km (great circle) of each point. Searches
    a box around the nearest cell (HRRR spacing is 3 km); pass `near`
    (nearest_indices output) to skip recomputing it."""
    nj, ni = lat2d.shape
    half = int(np.ceil(radius_km / 2.5)) + 2
    out = []
    for (j0, i0), p_lat, p_lon in zip(near or nearest_indices(lat2d, lon2d, lats, lons), lats, lons):
        js, is_ = slice(max(j0 - half, 0), min(j0 + half + 1, nj)), slice(max(i0 - half, 0), min(i0 + half + 1, ni))
        la, lo = np.radians(lat2d[js, is_]), np.radians(lon2d[js, is_])
        p1, l1 = np.radians(p_lat), np.radians(p_lon)
        d = 2 * 6371.0 * np.arcsin(np.sqrt(np.sin((la - p1) / 2) ** 2
                                           + np.cos(p1) * np.cos(la) * np.sin((lo - l1) / 2) ** 2))
        jj, ii = np.nonzero(d <= radius_km)
        out.append(((jj + js.start) * ni + (ii + is_.start)).astype(np.int64))
    return out


def extract(fields: dict, idx: list[tuple[int, int]], stations: list[str],
            cycle: datetime, fh: int, lat2d=None, lon2d=None) -> pd.DataFrame:
    """One row per station; grid_lon is kept for the wind rotation."""
    rows = []
    for s, (j, i) in zip(stations, idx):
        r = {"station": s, "cycle": cycle, "fh": fh, "valid": cycle + timedelta(hours=fh)}
        if lat2d is not None:
            r["grid_lat"], r["grid_lon"] = float(lat2d[j, i]), float(lon2d[j, i])
        for k, a in fields.items():
            r[k] = float(a[j, i])
        rows.append(r)
    return pd.DataFrame(rows)


def earth_relative(u, v, lon_deg):
    """Rotate Lambert grid-relative winds to earth-relative (HRRR/RAP FAQ):
    angle = sin(LATIN1) * (lon - LOV); u_e = cos*u + sin*v; v_e = -sin*u + cos*v."""
    a = np.sin(np.radians(LATIN1_DEG)) * np.radians(((np.asarray(lon_deg, float) - LOV_DEG + 180) % 360) - 180)
    ca, sa = np.cos(a), np.sin(a)
    u, v = np.asarray(u, float), np.asarray(v, float)
    return ca * u + sa * v, -sa * u + ca * v


def _col(df, name):
    return df[name].to_numpy(float) if name in df else np.full(len(df), np.nan)


def ingredients_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """SSP ingredients and extras for every extracted HRRR row at once.
    Units in: K, Pa, m, m/s (GRIB). Out: degC, hPa, m/s, miles, dBZ."""
    from . import thermo
    n = len(raw)
    zs = _col(raw, "HGT:surface")
    psfc = _col(raw, "PRES:surface") / 100.0
    t = {"sfc": _col(raw, "TMP:2 m above ground") - 273.15}
    td = {"sfc": _col(raw, "DPT:2 m above ground") - 273.15}
    u = {"sfc": _col(raw, "UGRD:10 m above ground")}
    v = {"sfc": _col(raw, "VGRD:10 m above ground")}
    z = {}
    for p in PRESSURE_LEVELS:
        t[p] = _col(raw, f"TMP:{p} mb") - 273.15
        td[p] = _col(raw, f"DPT:{p} mb") - 273.15
        u[p], v[p] = _col(raw, f"UGRD:{p} mb"), _col(raw, f"VGRD:{p} mb")
        z[p] = _col(raw, f"HGT:{p} mb")
    if np.all(np.isnan(z[925])):  # not in wrfsfc: hypsometric estimate from 1000 mb
        tv_mean = (t[1000] + t[925]) / 2 + 273.15
        z[925] = z[1000] + RD_OVER_G * tv_mean * np.log(1000.0 / 925.0)
    lon = _col(raw, "grid_lon")
    if np.all(np.isnan(lon)):
        lon = np.full(n, LOV_DEG - 360)   # no rotation if grid longitude is unknown
    levels = ["sfc"] + list(PRESSURE_LEVELS)
    Z = np.column_stack([np.zeros(n)] + [z[p] - zs for p in PRESSURE_LEVELS])
    P = np.column_stack([psfc] + [np.full(n, float(p)) for p in PRESSURE_LEVELS])
    TT = np.column_stack([t[k] for k in levels])
    TD = np.column_stack([td[k] for k in levels])
    UE, VE = earth_relative(np.column_stack([u[k] for k in levels]),
                            np.column_stack([v[k] for k in levels]), lon[:, None])
    above = Z >= 0                           # levels below ground are ignored
    # capped at 100 %: HRRR Td can exceed T by ~1 K (audit 2026-11-27)
    RH = np.where(above, np.minimum(thermo.rh_percent(TT, TD), 100.0), np.nan)
    THE = np.where(above, thermo.theta_e_k(P, TT, TD), np.nan)
    SPD = np.where(above, np.hypot(UE, VE), np.nan)
    Zm = np.where(above, Z, np.nan)
    rh_mean = np.array([thermo.layer_mean(Zm[i], RH[i]) for i in range(n)])
    wind_mean = np.array([thermo.layer_mean(Zm[i], SPD[i]) for i in range(n)])
    the2 = np.array([thermo.value_at(Zm[i], THE[i], 2000.0) for i in range(n)])
    the_sfc = thermo.theta_e_k(psfc, t["sfc"], td["sfc"])
    tw2 = thermo.wet_bulb_c(psfc, t["sfc"], td["sfc"])
    low = above & (Z <= 2000)                # direction: mean earth-relative wind 0-2 km
    um = np.nanmean(np.where(low, UE, np.nan), axis=1)
    vm = np.nanmean(np.where(low, VE, np.nan), axis=1)
    out = pd.DataFrame({
        "rh_0_2km": rh_mean, "dthetae_0_2km": the2 - the_sfc, "wind_0_2km": wind_mean, "tw2_c": tw2,
        "t850_c": t[850],
        "wdir_0_2km": (np.degrees(np.arctan2(-um, -vm)) + 360) % 360,
        # HRRR VIS runs to ~65 km; capped at 10 mi like observed visibility
        "hrrr_vis_mi": np.minimum(_col(raw, "VIS:surface") / 1609.344, 10.0),
        "hrrr_gust_ms": _col(raw, "GUST:surface"),
        "hrrr_refc_dbz": _col(raw, "REFC:entire atmosphere"),
        "hrrr_csnow": _col(raw, "CSNOW:surface"),
        "hrrr_prate": _col(raw, "PRATE:surface"),
    }, index=raw.index)
    for r_km in NBHD_RADII_KM:   # neighbourhood values (NaN in files extracted without them)
        out[f"hrrr_vis_n{r_km}_mi"] = np.minimum(_col(raw, nbhd_col("VIS:surface", "min", r_km)) / 1609.344, 10.0)
        out[f"hrrr_refc_n{r_km}_dbz"] = _col(raw, nbhd_col("REFC:entire atmosphere", "max", r_km))
        out[f"hrrr_csnow_n{r_km}"] = _col(raw, nbhd_col("CSNOW:surface", "max", r_km))
    out["ssp"] = thermo.ssp(out.rh_0_2km, out.dthetae_0_2km, out.wind_0_2km, out.tw2_c)
    return out


def point_ingredients(row: pd.Series) -> dict:
    """Single-row convenience wrapper around ingredients_frame."""
    return ingredients_frame(row.to_frame().T).iloc[0].to_dict()
