# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Per-station Great Lakes sector table for the provisional lake-effect rule.

A station is "downwind of a lake" for a wind FROM bearing b when a ray from
the station toward b crosses lake water within `fetch_km` (plan: ~50 km).
The lake sector is the set of such bearings, merged into arcs.

Lake outlines come from a GeoJSON file of polygons (for example Natural Earth
10m lakes, public domain) that Connor downloads; see README.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

GREAT_LAKES = ("Lake Superior", "Lake Michigan", "Lake Huron", "Lake Erie",
               "Lake Ontario")
EARTH_R_KM = 6371.0


def load_lake_polygons(path: Path, names=GREAT_LAKES, name_keys=("name", "NAME")):
    """Return a list of (name, [outer_ring, hole1, ...]) with rings as (N,2) lon/lat."""
    gj = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for f in gj["features"]:
        props = f.get("properties") or {}
        name = next((props[k] for k in name_keys if k in props and props[k]), None)
        if names and name not in names:
            continue
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for poly in polys:
            out.append((name, [np.asarray(r, dtype=float)[:, :2] for r in poly]))
    return out


def _in_ring(x: np.ndarray, y: np.ndarray, ring: np.ndarray) -> np.ndarray:
    """Vectorized even-odd point-in-polygon test."""
    inside = np.zeros(x.shape, dtype=bool)
    xr, yr = ring[:, 0], ring[:, 1]
    n = len(ring)
    for i in range(n):
        x1, y1 = xr[i], yr[i]
        x2, y2 = xr[(i + 1) % n], yr[(i + 1) % n]
        if y1 == y2:
            continue
        cross = (y1 > y) != (y2 > y)
        xint = (x2 - x1) * (y - y1) / (y2 - y1) + x1
        inside ^= cross & (x < xint)
    return inside


def in_lakes(lon: np.ndarray, lat: np.ndarray, polygons) -> np.ndarray:
    hit = np.zeros(np.shape(lon), dtype=bool)
    for _, rings in polygons:
        outer, holes = rings[0], rings[1:]
        # quick bounding-box reject
        if (lon.max() < outer[:, 0].min() or lon.min() > outer[:, 0].max()
                or lat.max() < outer[:, 1].min() or lat.min() > outer[:, 1].max()):
            continue
        h = _in_ring(lon, lat, outer)
        for hole in holes:
            h &= ~_in_ring(lon, lat, hole)
        hit |= h
    return hit


def destination(lat: float, lon: float, bearing_deg: float, dist_km: np.ndarray):
    """Great-circle destination points from (lat, lon)."""
    phi1, lam1 = math.radians(lat), math.radians(lon)
    th = math.radians(bearing_deg)
    d = np.asarray(dist_km, dtype=float) / EARTH_R_KM
    phi2 = np.arcsin(np.sin(phi1) * np.cos(d) + np.cos(phi1) * np.sin(d) * np.cos(th))
    lam2 = lam1 + np.arctan2(np.sin(th) * np.sin(d) * np.cos(phi1),
                             np.cos(d) - np.sin(phi1) * np.sin(phi2))
    return np.degrees(phi2), (np.degrees(lam2) + 540) % 360 - 180


def lake_bearings(lat: float, lon: float, polygons, fetch_km: float = 50.0,
                  step_deg: float = 5.0, step_km: float = 1.0, names: set | None = None) -> list[float]:
    """Bearings whose upwind ray crosses lake water within fetch_km. If `names`
    is a set, the names of the lakes hit are added to it."""
    dists = np.arange(step_km, fetch_km + 1e-9, step_km)
    hits = []
    for b in np.arange(0.0, 360.0, step_deg):
        la, lo = destination(lat, lon, b, dists)
        hit = False
        for poly in polygons:
            if in_lakes(lo, la, [poly]).any():
                hit = True
                if names is None:
                    break
                names.add(poly[0])
        if hit:
            hits.append(float(b))
    return hits


def merge_arcs(bearings: list[float], step_deg: float = 5.0) -> list[tuple[float, float]]:
    """Merge bearing centers into (start, end) arcs, each widened by step/2."""
    if not bearings:
        return []
    b = sorted(set(bearings))
    if len(b) * step_deg >= 360:
        return [(0.0, 360.0)]
    runs = [[b[0], b[0]]]
    for x in b[1:]:
        if abs(x - runs[-1][1] - step_deg) < 1e-6:
            runs[-1][1] = x
        else:
            runs.append([x, x])
    # join a run that wraps through 0/360
    if len(runs) > 1 and runs[0][0] == 0.0 and abs(runs[-1][1] - (360 - step_deg)) < 1e-6:
        runs[0][0] = runs[-1][0]
        runs.pop()
    h = step_deg / 2
    return [((s - h) % 360, (e + h) % 360) for s, e in runs]


def sector_table(stations: pd.DataFrame, polygons, fetch_km: float = 50.0,
                 step_deg: float = 5.0) -> pd.DataFrame:
    """stations needs columns station, lat, lon. Returns station, lake_sector (JSON)."""
    rows = []
    for r in stations.itertuples(index=False):
        names: set = set()
        arcs = merge_arcs(lake_bearings(r.lat, r.lon, polygons, fetch_km, step_deg, names=names), step_deg)
        rows.append(dict(station=r.station, lat=r.lat, lon=r.lon,
                         lake_sector=json.dumps(arcs), lakes=json.dumps(sorted(names)), fetch_km=fetch_km))
    return pd.DataFrame(rows)


def parse_sector(s: str | None):
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return None
    arcs = [tuple(a) for a in json.loads(s)]
    return arcs or None


# AI-assisted (Claude), 2026-11-27, see ai_log.md
def lake_points(polygons, spacing_km: float = 20.0) -> pd.DataFrame:
    """Points on a lattice about spacing_km apart inside each Great Lake, used
    to read the HRRR lake surface temperature (GLSEA's server was unreachable,
    Stage 2). Columns station (a pseudo-station id), lat, lon, lake."""
    rows = []
    for name in sorted({n for n, _ in polygons}):
        polys = [p for p in polygons if p[0] == name]
        allpts = np.concatenate([r[0] for _, r in polys])
        lo0, la0 = allpts.min(axis=0)
        lo1, la1 = allpts.max(axis=0)
        dlat = spacing_km / 111.0
        dlon = dlat / math.cos(math.radians((la0 + la1) / 2))
        lon, lat = np.meshgrid(np.arange(lo0 + dlon / 2, lo1, dlon), np.arange(la0 + dlat / 2, la1, dlat))
        lon, lat = lon.ravel(), lat.ravel()
        keep = in_lakes(lon, lat, polys)
        abbr = name.replace("Lake ", "")[:3].upper()
        for k, (x, y) in enumerate(zip(lon[keep], lat[keep])):
            rows.append(dict(station=f"LK_{abbr}_{k:03d}", lat=round(float(y), 4), lon=round(float(x), 4), lake=name))
    return pd.DataFrame(rows, columns=["station", "lat", "lon", "lake"])
