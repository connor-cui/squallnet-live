# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""METAR observations in one standard frame, from two sources:
- IEM asos.py history CSV (training winters; params checked 2026-11-25, see download.py)
- aviationweather.gov Data API JSON (live; fields checked 2026-11-25)

Model inputs come from METARs both in training and live, so the model never
learns from data it can't see live. 1-minute data is only the label.

Standard columns (UTC index = observation time):
  station, tmpc, dwpc, sknt, drct, gust_kt, vis_mi, altim_hpa, wx
"""
from __future__ import annotations

import io

import numpy as np
import pandas as pd

INHG_TO_HPA = 33.8639
STD_COLUMNS = ["station", "tmpc", "dwpc", "sknt", "drct", "gust_kt", "vis_mi", "altim_hpa", "wx"]
IEM_DATA_VARS = ["tmpf", "dwpf", "sknt", "drct", "gust", "vsby", "alti", "wxcodes"]


def from_iem_csv(text: str) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)

    def num(c):
        if c not in df:
            return pd.Series(np.nan, index=df.index)
        return pd.to_numeric(df[c].replace({"M": None, "": None, "T": None}), errors="coerce")

    out = pd.DataFrame({
        "station": df["station"],
        "tmpc": (num("tmpf") - 32) * 5 / 9, "dwpc": (num("dwpf") - 32) * 5 / 9,
        "sknt": num("sknt"), "drct": num("drct"), "gust_kt": num("gust"),
        "vis_mi": num("vsby"), "altim_hpa": num("alti") * INHG_TO_HPA,
        "wx": df["wxcodes"].replace("M", "") if "wxcodes" in df else "",
    })
    out.index = pd.DatetimeIndex(pd.to_datetime(df["valid"], format="%Y-%m-%d %H:%M", utc=True), name="valid")
    out.loc[out["sknt"] == 0, "drct"] = np.nan      # calm: direction 0 means "none"
    out = out[~out.index.duplicated(keep="last")].sort_index()
    return out


def check_spacing(obs: pd.DataFrame, max_per_hour: float = 3.0) -> float:
    """Median reports per hour. Routine + special METARs give ~1-2; much more
    means 5-minute (HFMETAR/MADIS) rows slipped in, which live data won't
    have. Raises if above max_per_hour."""
    if len(obs) < 2:
        return 0.0
    per_hour = obs.groupby(obs.index.floor("h")).size().median()
    if per_hour > max_per_hour:
        raise ValueError(f"{per_hour:.1f} reports per hour: 5-minute data in the METAR file? "
                         "Training inputs must match the live METAR feed.")
    return float(per_hour)


def _station_id(icao) -> str:
    s = str(icao or "")
    return s[1:] if len(s) == 4 and s.startswith("K") else s


def parse_visib(v) -> float:
    """aviationweather 'visib': number, '10+', or a fraction like '1/4', '1 1/2', 'M1/4'."""
    if v is None:
        return np.nan
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().rstrip("+").lstrip("PM").strip()
    try:
        total = 0.0
        for part in s.split():
            if "/" in part:
                a, b = part.split("/")
                total += float(a) / float(b)
            else:
                total += float(part)
        return min(total, 10.0)
    except (ValueError, ZeroDivisionError):
        return np.nan


def from_aviationweather_json(items: list[dict]) -> pd.DataFrame:
    """Live METARs. Also keeps `receipt` (when the report reached the server)
    so a late run can drop reports that were not yet available at the issue time."""
    rows = []
    for m in items:
        wdir = m.get("wdir")
        rec = m.get("receiptTime")
        rows.append({
            "valid": pd.Timestamp(int(m["obsTime"]), unit="s", tz="UTC"),
            "station": _station_id(m.get("icaoId")),
            "tmpc": m.get("temp"), "dwpc": m.get("dewp"), "sknt": m.get("wspd"),
            "drct": np.nan if wdir in (None, "VRB") else float(wdir),
            "gust_kt": m.get("wgst"), "vis_mi": parse_visib(m.get("visib")), "altim_hpa": m.get("altim"),
            "wx": m.get("wxString") or "",
            "receipt": pd.Timestamp(rec, tz="UTC") if rec and pd.Timestamp(rec).tzinfo is None
            else (pd.Timestamp(rec).tz_convert("UTC") if rec else pd.NaT),
        })
    if not rows:
        return pd.DataFrame(columns=STD_COLUMNS + ["receipt"])
    df = pd.DataFrame(rows).set_index("valid").sort_index()
    for c in ["tmpc", "dwpc", "sknt", "drct", "gust_kt", "vis_mi", "altim_hpa"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df.loc[df["sknt"] == 0, "drct"] = np.nan
    # corrected reports repeat obsTime: keep the last, as the IEM path does
    df = df.reset_index().drop_duplicates(["station", "valid"], keep="last").set_index("valid").sort_index()
    return df[STD_COLUMNS + ["receipt"]]

def has_snow(wx: pd.Series) -> pd.Series:
    """METAR present weather contains falling snow (SN, SHSN, ...); blowing
    snow alone (BLSN) does not count."""
    w = wx.fillna("").astype(str)
    return w.str.replace("BLSN", "", regex=False).str.contains("SN", regex=False)
