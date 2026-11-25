# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""v1-region station list: state ASOS networks intersected with IEM's
ASOS1MIN network (stations that have 1-minute data).

Endpoints (checked in IEM source 2026-11-25, see ai_log.md):
  https://mesonet.agron.iastate.edu/geojson/network.py?network=NY_ASOS
  https://mesonet.agron.iastate.edu/geojson/network.py?network=ASOS1MIN
"""
from __future__ import annotations

import pandas as pd

from . import config
from .netclient import PoliteClient

NETWORK_URL = "https://mesonet.agron.iastate.edu/geojson/network.py"


def parse_network_geojson(gj: dict) -> pd.DataFrame:
    rows = []
    for f in gj.get("features", []):
        p = f.get("properties") or {}
        lon, lat = f["geometry"]["coordinates"][:2]
        rows.append(dict(station=p.get("sid") or f.get("id"), name=p.get("sname"),
                         state=p.get("state"), network=p.get("network"),
                         lat=float(lat), lon=float(lon),
                         archive_begin=p.get("archive_begin"),
                         archive_end=p.get("archive_end"), online=p.get("online")))
    return pd.DataFrame(rows)


def select_v1(state_tables: list[pd.DataFrame], onemin: pd.DataFrame,
              first_winter: int = 2020, last_winter: int = 2025) -> pd.DataFrame:
    """Keep state-network stations that are in ASOS1MIN and whose 1-minute
    archive spans the study winters (begin <= Nov 1 of first winter and end
    empty or >= Mar 31 of last winter)."""
    st = pd.concat(state_tables, ignore_index=True)
    om = onemin[["station", "archive_begin", "archive_end"]].rename(
        columns={"archive_begin": "onemin_begin", "archive_end": "onemin_end"})
    m = st.merge(om, on="station", how="inner")
    begin = pd.to_datetime(m["onemin_begin"], errors="coerce")
    end = pd.to_datetime(m["onemin_end"], errors="coerce")
    ok = (begin <= pd.Timestamp(f"{first_winter}-11-01")) & \
         (end.isna() | (end >= pd.Timestamp(f"{last_winter + 1}-03-31")))
    m["covers_study"] = ok
    return m.sort_values(["state", "station"]).reset_index(drop=True)


def fetch_v1(client: PoliteClient | None = None, states=config.V1_STATES) -> pd.DataFrame:
    """Network fetch (Connor runs this; after G0)."""
    client = client or PoliteClient()
    tables = [parse_network_geojson(client.get(NETWORK_URL, {"network": f"{s}_ASOS"}).json())
              for s in states]
    onemin = parse_network_geojson(client.get(NETWORK_URL, {"network": "ASOS1MIN"}).json())
    return select_v1(tables, onemin)
