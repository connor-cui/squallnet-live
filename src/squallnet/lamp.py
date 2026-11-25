# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""LAMP (LAV) visibility guidance as a baseline.

History: IEM https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py
  (station = 4-letter ICAO, model=LAV, sts/ets, format=csv; throttled to
  1 request/s). IMPORTANT (checked 2026-11-25): IEM keeps only the 00, 06,
  12 and 18 UTC LAV runs, not hourly LAMP. A past-winter LAMP comparison is
  therefore against 6-hourly runs (stale by up to ~6 h) and must say so; the
  fair hourly comparison is the live season, where we archive every run.

LAMP visibility is a category (vis column). Category -> upper bound (mi),
UNVERIFIED against MDL documentation:
  1: < 1/2, 2: 1/2 to < 1, 3: 1 to < 2, 4: 2 to < 3, 5: 3 to 5, 6: 6, 7: > 6.
Score = -category (lower category = more likely collapse); the threshold is
chosen on the calibration winter like every other baseline.
"""
from __future__ import annotations

import io

import numpy as np
import pandas as pd

# UNVERIFIED: minutes after the nominal run time when LAV becomes available.
LAMP_LATENCY_MIN = 30


def parse_mos_csv(text: str) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO(text))
    df["runtime"] = pd.to_datetime(df["runtime"], utc=True)
    df["ftime"] = pd.to_datetime(df["ftime"], utc=True)
    df["vis_cat"] = pd.to_numeric(df["vis"], errors="coerce")
    df["station"] = df["station"].astype(str).str.replace(r"^K", "", regex=True)
    return df[["station", "runtime", "ftime", "vis_cat", "typ", "pos"]]


def lamp_score(lav: pd.DataFrame, station: str, issue: pd.Timestamp, horizon_min: int = 60) -> float:
    """-min visibility category over valid times in (issue, issue + horizon],
    from the newest run available at issue. NaN if none."""
    s = lav[(lav["station"] == station) &
            (lav["runtime"] + pd.Timedelta(minutes=LAMP_LATENCY_MIN) <= issue)]
    if s.empty:
        return np.nan
    run = s["runtime"].max()
    win = s[(s["runtime"] == run) & (s["ftime"] > issue - pd.Timedelta(minutes=55))
            & (s["ftime"] <= issue + pd.Timedelta(minutes=horizon_min))]
    return -float(win["vis_cat"].min()) if win["vis_cat"].notna().any() else np.nan
