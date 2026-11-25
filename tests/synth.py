# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Made-up 1-minute station series for label tests. Never real data."""
from __future__ import annotations

import numpy as np
import pandas as pd


def base_frame(hours: float = 8, start="2022-01-15 12:00", vis=10.0, tmpc=-3.0,
               sknt=10.0, drct=300.0, pres=1012.0) -> pd.DataFrame:
    idx = pd.date_range(start, periods=int(hours * 60), freq="1min", tz="UTC")
    n = len(idx)
    return pd.DataFrame({
        "vis_mi": np.full(n, vis), "tmpc": np.full(n, tmpc),
        "gust_kt": np.full(n, np.nan), "sknt": np.full(n, sknt),
        "drct": np.full(n, drct), "pres_hpa": np.full(n, pres),
        "is_snow": np.zeros(n, dtype=bool), "ptype_known": np.ones(n, dtype=bool),
    }, index=idx)


def add_squall(df: pd.DataFrame, at: str, drop_min=8, low_min=40, low_vis=0.25,
               temp_drop=2.5, gust=32.0, pres_jump=0.9, snow_min=50,
               snow=True) -> pd.DataFrame:
    """Insert a squall: fast vis drop starting at `at`, signals, recovery."""
    df = df.copy()
    t0 = pd.Timestamp(at, tz="UTC")
    m = pd.Timedelta(minutes=1)
    hi = df.loc[t0 - m, "vis_mi"]
    ramp = np.linspace(hi, low_vis, drop_min + 1)
    for i, v in enumerate(ramp):
        df.loc[t0 + i * m, "vis_mi"] = v
    lo_end = t0 + (drop_min + low_min) * m
    df.loc[t0 + drop_min * m: lo_end, "vis_mi"] = low_vis
    rec = np.linspace(low_vis, 8.0, 11)
    for i, v in enumerate(rec):
        df.loc[lo_end + (i + 1) * m, "vis_mi"] = v
    df.loc[lo_end + 12 * m:, "vis_mi"] = np.maximum(df.loc[lo_end + 12 * m:, "vis_mi"], 8.0)
    if snow:
        df.loc[t0: t0 + snow_min * m, "is_snow"] = True
    if temp_drop:
        df.loc[t0 + 5 * m:, "tmpc"] = df.loc[t0 + 5 * m:, "tmpc"] - temp_drop
    if gust:
        df.loc[t0: t0 + 15 * m, "gust_kt"] = gust
    if pres_jump:
        df.loc[t0 + 5 * m:, "pres_hpa"] = df.loc[t0 + 5 * m:, "pres_hpa"] + pres_jump
    return df
