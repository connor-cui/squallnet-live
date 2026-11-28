# AI-assisted (Claude), 2026-11-27, see ai_log.md
"""HRRR lake-surface lattice (Stage 2). Kept apart from lakes.py on purpose:
the provisional label version hashes the whole lakes module, so adding code
there changes the label identity (audit 2026-11-27)."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .lakes import in_lakes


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
