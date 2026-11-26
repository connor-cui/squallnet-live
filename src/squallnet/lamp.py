# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""LAMP (LAV) visibility guidance as a baseline.

History: IEM https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py
  (station = 4-letter ICAO, model=LAV, sts/ets, format=csv; throttled to
  1 request/s). IMPORTANT (checked 2026-11-25): IEM keeps only the 00, 06,
  12 and 18 UTC LAV runs, not hourly LAMP. A past-winter LAMP comparison is
  therefore against 6-hourly runs (stale by up to ~6 h) and must say so; the
  fair hourly comparison is the live season, where we archive every run.

LAMP visibility is a category (vis column). Categories (MDL LAMP card v2.7.0,
checked 2026-11-25):
  1: < 1/2, 2: 1/2 to < 1, 3: 1 to < 2, 4: 2 to < 3, 5: 3 to 5, 6: 6, 7: > 6.
Score = -category (lower category = more likely collapse); the threshold is
chosen on the calibration winter like every other baseline.
"""
from __future__ import annotations

import io

import numpy as np
import pandas as pd

# UNVERIFIED: minutes after the nominal run time when the bulletin becomes available.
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


# ---------- hourly LAMP from NOMADS (live season) ------------------------------
# Checked 2026-11-25 (docs_check2): hourly station bulletins are
#   https://nomads.ncep.noaa.gov/pub/data/nccf/com/lmp/prod/lmp.YYYYMMDD/lmp.tHH30z.lavtxt.ascii
# (cycles at HH:30, ~2 days kept, so we archive them ourselves). Format (MDL LAMP
# card v2.7.0): a header line "KDCA   WASHINGTON   GFS LAMP 1330 UTC   6/06/2023",
# an "HR" row of projection hours, and a "VIS" row of categories in 3-character
# columns after a 5-character label; 99/999 = missing. Valid time = run hour + HR.
NOMADS_LMP = "https://nomads.ncep.noaa.gov/pub/data/nccf/com/lmp/prod"
VIS_CATEGORY_MI = {1: "<1/2", 2: "1/2 to <1", 3: "1 to <2", 4: "2 to <3", 5: "3-5", 6: "6", 7: ">6"}


def lavtxt_url(run: pd.Timestamp) -> str:
    return f"{NOMADS_LMP}/lmp.{run:%Y%m%d}/lmp.t{run:%H}30z.lavtxt.ascii"


def newest_lamp_run(issue: pd.Timestamp, latency_min: int = LAMP_LATENCY_MIN) -> pd.Timestamp:
    """Newest HH:30 run whose bulletin is out at `issue` (run + latency <= issue)."""
    t = pd.Timestamp(issue) - pd.Timedelta(minutes=latency_min)
    run = t.floor("h") + pd.Timedelta(minutes=30)
    return run if run <= t else run - pd.Timedelta(hours=1)


def _cols(line: str, start: int = 5) -> list[str]:
    body = line[start:]
    return [body[i:i + 3].strip() for i in range(0, len(body), 3)]


def _hr_start(hr_line: str) -> int:
    """Start of the first 3-character column, from the HR row: the column
    right-aligns two-digit hours, so it starts one character before the first
    digit. Using it for the other rows keeps a block aligned whether or not
    its lines carry a leading space (Stage-1b audit: 'VIS   7999  3')."""
    first_digit = next(i for i, ch in enumerate(hr_line) if ch.isdigit())
    return first_digit - 1


def parse_lavtxt(text: str, stations: set | None = None) -> pd.DataFrame:
    """Station blocks -> rows (station, runtime, ftime, vis). `stations` are
    4-letter ICAO ids to keep (None = all)."""
    import re
    head = re.compile(r"^\s*([A-Z0-9]{4})\s+.*GFS LAMP\s+(\d{4})\s+UTC\s+(\d{1,2})/(\d{1,2})/(\d{4})")
    rows, cur, run, hrs, start = [], None, None, None, 5
    for line in text.splitlines():
        m = head.match(line)
        if m:
            cur = m.group(1)
            hhmm, mo, dy, yr = m.group(2), int(m.group(3)), int(m.group(4)), int(m.group(5))
            run = pd.Timestamp(year=yr, month=mo, day=dy, hour=int(hhmm[:2]), minute=int(hhmm[2:]), tz="UTC")
            hrs = None
            continue
        if cur is None or (stations is not None and cur not in stations):
            continue
        label = line.strip().split(" ")[0] if line.strip() else ""
        if label == "HR":
            start = _hr_start(line)
            hrs = [int(x) for x in _cols(line, start) if x.isdigit()]
        elif label == "VIS" and hrs:
            vals = _cols(line, start)
            for h, v in zip(hrs, vals):
                cat = int(v) if v.isdigit() and int(v) in VIS_CATEGORY_MI else None
                rows.append({"station": cur, "runtime": run.strftime("%Y-%m-%d %H:%M"),
                             "ftime": (run.floor("h") + pd.Timedelta(hours=h)).strftime("%Y-%m-%d %H:%M"),
                             "vis": cat})
    return pd.DataFrame(rows, columns=["station", "runtime", "ftime", "vis"])