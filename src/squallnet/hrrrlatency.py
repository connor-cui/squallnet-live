"""Measure HRRR posting latency from the AWS bucket listing (audit item 8: f04 latency).

AI-assisted (Claude), 2026-12-06, see ai_log.md. The 75-min availability rule
(hrrr.HRRR_LATENCY_MIN) was set from f01-f03 posting times only. This lists
recent cycles' wrfsfc files (one polite request per cycle) and reports, per
forecast hour, quantiles of LastModified - cycle time. Only object metadata is
read, no data. Connor runs it (its numbers support a design choice).

Caveat: LastModified is when the object was last written. For recent cycles
that is the posting time; old archive objects may have been rewritten, so use
recent days only (the default).
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from .hrrr import BUCKET

_KEY = re.compile(r"<Key>([^<]+)</Key>")
_LM = re.compile(r"<LastModified>([^<]+)</LastModified>")


def parse_listing(xml: str) -> pd.DataFrame:
    """S3 ListObjectsV2 XML -> key, last_modified (UTC)."""
    blocks = xml.split("<Contents>")[1:]
    rows = []
    for b in blocks:
        k, m = _KEY.search(b), _LM.search(b)
        if k and m:
            rows.append({"key": k.group(1), "last_modified": pd.Timestamp(m.group(1)).tz_convert("UTC")})
    return pd.DataFrame(rows, columns=["key", "last_modified"])


def latencies(listing: pd.DataFrame, cycle: datetime, fhs=(1, 2, 3, 4)) -> dict:
    """Minutes from the cycle time to each wrfsfc f<fh> object's LastModified."""
    out = {}
    for fh in fhs:
        name = f"hrrr.t{cycle:%H}z.wrfsfcf{fh:02d}.grib2"
        m = listing[listing["key"].str.endswith(name)]
        if len(m):
            out[fh] = (m["last_modified"].iloc[0] - pd.Timestamp(cycle)).total_seconds() / 60.0
    return out


def measure(client, days: int = 7, every_h: int = 1, end: datetime | None = None, log=print) -> pd.DataFrame:
    end = (end or datetime.now(timezone.utc)).replace(minute=0, second=0, microsecond=0) - timedelta(hours=6)
    rows = []
    c = end - timedelta(days=days)
    while c <= end:
        prefix = f"hrrr.{c:%Y%m%d}/conus/hrrr.t{c:%H}z.wrfsfcf0"
        r = client.get(f"{BUCKET}/", params={"list-type": "2", "prefix": prefix})
        lat = latencies(parse_listing(r.text), c)
        rows.append({"cycle": c, **{f"f{fh:02d}_min": v for fh, v in lat.items()}})
        c += timedelta(hours=every_h)
    df = pd.DataFrame(rows)
    log(f"{len(df)} cycles listed")
    return df


def summary(df: pd.DataFrame, rule_min: float = 75.0, issue_offset_min: float = 80.0) -> dict:
    """Quantiles per forecast hour, and the share of cycles where each file was
    posted later than the availability rule and than the HH:20 issue
    (usable cycle = issue - 80 min for HH:20 issues)."""
    out = {}
    for c in [c for c in df.columns if c.startswith("f")]:
        v = df[c].dropna().to_numpy(float)
        if not len(v):
            continue
        out[c] = {"n": int(len(v)), "median": float(np.median(v)), "p95": float(np.quantile(v, 0.95)),
                  "p99": float(np.quantile(v, 0.99)), "max": float(v.max()),
                  "share_later_than_rule": float(np.mean(v > rule_min)),
                  "share_later_than_issue": float(np.mean(v > issue_offset_min))}
    return out
