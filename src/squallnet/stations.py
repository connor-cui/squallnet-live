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


# Start and end of the study period. 2026-01-15 lies in the held-out winter:
# the probe only asks whether 1-minute visibility exists that day (a share of
# non-missing minutes); no values are read or used, and nothing else about
# the holdout is looked at.
PROBE_DAYS = ("2021-01-15", "2026-01-15")


def probe_onemin(client: PoliteClient, stations: list[str], days=PROBE_DAYS) -> pd.DataFrame:
    """Share of minutes with a visibility value on each probe day, per station.
    The ASOS1MIN archive dates describe the METAR record, not the 1-minute
    data, so this checks that 1-minute data really exist (one small request
    per station-day)."""
    from .download import ONEMIN_URL
    rows = []
    for s in stations:
        r = {"station": s}
        for d in days:
            t0 = pd.Timestamp(d)
            text = client.get(ONEMIN_URL, {"station": s, "vars": "vis1_coeff", "sample": "1min",
                                           "sts": f"{t0:%Y-%m-%d}T00:00Z",
                                           "ets": f"{t0 + pd.Timedelta(days=1):%Y-%m-%d}T00:00Z",
                                           "tz": "UTC", "what": "download", "delim": "comma"}).text
            lines = text.strip().splitlines()[1:]
            ok = sum(1 for l in lines if l.rsplit(",", 1)[-1] not in ("M", ""))
            r[f"frac_{t0:%Y%m%d}"] = ok / 1440
        rows.append(r)
    return pd.DataFrame(rows)


def apply_probe(table: pd.DataFrame, probe: pd.DataFrame, min_frac: float = 0.5) -> pd.DataFrame:
    """covers_study = the archive dates allow it AND the probe found >= min_frac
    of minutes on AT LEAST ONE probe day. (One day is too short to judge an
    outage: BUF and CLE had no data on 2021-01-15 but full months around it.
    Real coverage per station-winter is measured from the downloads.)"""
    t = table.drop(columns=[c for c in table.columns if c.startswith("frac_")]).merge(probe, on="station", how="left")
    fr = [c for c in t.columns if c.startswith("frac_")]
    t["covers_study"] = t["covers_study"].astype(bool) & (t[fr].fillna(0) >= min_frac).any(axis=1)
    return t


def fetch_v1(client: PoliteClient | None = None, states=config.V1_STATES) -> pd.DataFrame:
    """Network fetch (Connor runs this; after G0)."""
    client = client or PoliteClient()
    tables = [parse_network_geojson(client.get(NETWORK_URL, {"network": f"{s}_ASOS"}).json())
              for s in states]
    onemin = parse_network_geojson(client.get(NETWORK_URL, {"network": "ASOS1MIN"}).json())
    return select_v1(tables, onemin)
