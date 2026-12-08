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


# ---------- eligibility helpers (AI-assisted (Claude), 2026-12-07, see ai_log.md) ----------
# NWSI 10-513 (6 Nov 2024 version, per the round-3 research notes): Snow Squall
# Warnings are not issued while a Winter Storm or Blizzard Warning is in
# effect, so those hours are not "warning-eligible" for either side.
def station_exclusion_intervals(zone_warnings: pd.DataFrame, station_zones: pd.DataFrame,
                                phenomena=("WS", "BZ"), significance: str = "W") -> pd.DataFrame:
    """Per-station UTC intervals under the given zone-based warnings.

    zone_warnings: one row per warning and zone, columns ugc, phenomena,
      significance, begin, end (UTC). Build it from the IEM VTEC archive after
      the season; the archive's column names are UNVERIFIED here (no fetch
      before G0), so rename them to these first.
    station_zones: columns station, ugc (each station's forecast zone, and
      county too if wanted).
    Returns columns station, begin, end, phenomena."""
    zw = zone_warnings[zone_warnings["phenomena"].isin(phenomena)
                       & (zone_warnings["significance"] == significance)].copy()
    for c in ("begin", "end"):
        zw[c] = pd.to_datetime(zw[c], utc=True)
    out = station_zones[["station", "ugc"]].merge(zw[["ugc", "phenomena", "begin", "end"]], on="ugc")
    return out[["station", "begin", "end", "phenomena"]].drop_duplicates().reset_index(drop=True)


def in_intervals(stations, times, intervals: pd.DataFrame | None) -> np.ndarray:
    """True where (station, time) falls inside one of that station's intervals (ends inclusive)."""
    st = np.asarray(stations)
    t = pd.to_datetime(pd.Series(times), utc=True).to_numpy()
    out = np.zeros(len(st), bool)
    if intervals is None or not len(intervals):
        return out
    iv = intervals.assign(begin=pd.to_datetime(intervals["begin"], utc=True),
                          end=pd.to_datetime(intervals["end"], utc=True))
    for s, g in iv.groupby("station"):
        sel = np.flatnonzero(st == s)
        if not len(sel):
            continue
        b, e = g["begin"].to_numpy(), g["end"].to_numpy()
        ts = t[sel][:, None]
        out[sel] = ((ts >= b[None, :]) & (ts <= e[None, :])).any(axis=1)
    return out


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
