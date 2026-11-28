# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""NWS Snow Squall Warnings (storm-based polygons) and catalog tagging.

History: IEM https://mesonet.agron.iastate.edu/api/1/vtec/sbw_interval.geojson
  params begints, endts (ISO UTC), ph=SQ (checked in IEM source 2026-11-25;
  phenomena, significance, polygon_begin/end, expire, eventid confirmed in the
  audit's 2024-25 sample file).
Live: api.weather.gov /alerts/active?event=Snow Squall Warning (User-Agent required).

An event is "warned" if the station lies inside a Snow Squall Warning polygon
that is in effect at onset (polygon_begin <= onset <= polygon_end). Lead time
= onset - polygon_begin.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .lakes import _in_ring

SBW_URL = "https://mesonet.agron.iastate.edu/api/1/vtec/sbw_interval.geojson"
BEGIN_KEYS = ("polygon_begin", "utc_polygon_begin", "issue")
END_KEYS = ("polygon_end", "utc_polygon_end", "expire")


def _get(props, keys):
    for k in keys:
        if props.get(k):
            return pd.Timestamp(props[k]).tz_convert("UTC") if pd.Timestamp(props[k]).tzinfo \
                else pd.Timestamp(props[k], tz="UTC")
    return pd.NaT


def parse_sbw_geojson(gj: dict) -> list[dict]:
    out = []
    for f in gj.get("features", []):
        p = f.get("properties") or {}
        if p.get("phenomena", "SQ") != "SQ" or p.get("significance", "W") != "W":
            continue
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        # Polygon end can come before the warning's expire time (audit: 115 of
        # 270 in 2024-25, median 17 min); a warning is in effect until the
        # later of the two.
        ends = [t for t in (_get(p, ("polygon_end", "utc_polygon_end")), _get(p, ("expire", "utc_expire")))
                if pd.notna(t)]
        begin = _get(p, BEGIN_KEYS)
        out.append({"begin": begin, "end": max(ends) if ends else pd.NaT,
                    "wfo": p.get("wfo"), "eventid": p.get("eventid"),
                    "year": p.get("vtec_year") or p.get("year") or (begin.year if pd.notna(begin) else None),
                    "rings": [np.asarray(poly[0], float)[:, :2] for poly in polys]})
    return out


def station_in(warning: dict, lat: float, lon: float) -> bool:
    x, y = np.array([lon]), np.array([lat])
    return any(bool(_in_ring(x, y, r)[0]) for r in warning["rings"])


def tag_events(catalog: pd.DataFrame, stations: pd.DataFrame, warnings: list[dict]) -> pd.DataFrame:
    """Adds warned (bool) and warning_lead_min to each catalog row."""
    loc = stations.set_index("station")[["lat", "lon"]]
    warned, lead = [], []
    for r in catalog.itertuples(index=False):
        on = pd.Timestamp(r.onset)
        best = np.nan
        if r.station in loc.index:
            la, lo = loc.loc[r.station, "lat"], loc.loc[r.station, "lon"]
            for w in warnings:
                if w["begin"] <= on <= w["end"] and station_in(w, la, lo):
                    m = (on - w["begin"]).total_seconds() / 60
                    best = m if np.isnan(best) else max(best, m)
        warned.append(not np.isnan(best))
        lead.append(best)
    return catalog.assign(warned=warned, warning_lead_min=lead)
