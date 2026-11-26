# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""NOAA GLERL GLSEA daily lake-average surface water temperature -> the
lake_temps table (date, lake, temp_c) used by the final lake-effect rule.

Format (checked 2026-11-25 from NOAA CoastWatch's tutorial): whitespace-
delimited text with header lines, then rows of
  YEAR  DAY-OF-YEAR  Superior  Michigan  Huron  Erie  Ontario  St.Clair   (deg C)
Product versions (UNVERIFIED which you can download): the yearly files switch
from GLSEA to GLSEA3 (ACSPO) in 2023; ERDDAP's glsea_avgtemps_3 series is
described as GLSEA3 from 2007 on. Use ONE product for every winter and write
which one, with its URL, in notebook.md.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

VALID_RANGE_C = (-2.0, 35.0)
LAKES = ["Lake Superior", "Lake Michigan", "Lake Huron", "Lake Erie", "Lake Ontario", "Lake St. Clair"]


def parse_glsea_dat(text: str) -> pd.DataFrame:
    """Rows that start with a 4-digit year and a day of year; other lines
    (headers, notes) are skipped, so the header length doesn't matter."""
    rows = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 8 or not (parts[0].isdigit() and len(parts[0]) == 4 and parts[1].isdigit()):
            continue
        year, doy = int(parts[0]), int(parts[1])
        date = pd.Timestamp(year=year, month=1, day=1) + pd.Timedelta(days=doy - 1)
        for name, v in zip(LAKES, parts[2:8]):
            try:
                x = float(v)
            except ValueError:
                continue
            # physical range check: sentinels such as -99 or 999 become missing
            rows.append({"date": date.strftime("%Y-%m-%d"), "lake": name,
                         "temp_c": x if VALID_RANGE_C[0] <= x <= VALID_RANGE_C[1] else float("nan")})
    return pd.DataFrame(rows, columns=["date", "lake", "temp_c"])


def lake_temps_from_files(paths, product_label: str | None = None) -> pd.DataFrame:
    df = pd.concat([parse_glsea_dat(Path(p).read_text(errors="replace")) for p in paths], ignore_index=True)
    df = df.drop_duplicates(["date", "lake"], keep="last").sort_values(["date", "lake"])
    if product_label:
        df["product"] = product_label
    return df.reset_index(drop=True)
