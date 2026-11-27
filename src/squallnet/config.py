# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Project-wide settings: paths, region, winters and data splits.

Label thresholds live in label.py (LabelParams) so the pre-registered label
is one file whose hash Connor records.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW_1MIN = DATA / "raw" / "asos_1min"
RAW_HRRR = DATA / "raw" / "hrrr_points"
RAW_SQW = DATA / "raw" / "sqw"
RAW_LAMP = DATA / "raw" / "lamp"
INTERIM = DATA / "interim"
PROCESSED = DATA / "processed"
HOLDOUT = DATA / "holdout_2025_26"
MODELS = ROOT / "models"
FROZEN = MODELS / "frozen"
LIVE_LOG = ROOT / "live" / "log"
RESULTS = ROOT / "results"
SCRATCH = Path(r"D:\claude\scratch")

# v1 region (plan section 4). WI, IN, IL added 2026-11-26 (pulled forward from
# the national extension) after the G1 hand checks: the fast-fall label rule
# needs more stations to keep >= 200 strict events (results/g1_report.md).
V1_STATES = ["NY", "PA", "OH", "MI", "NJ", "VT", "NH", "ME", "MA", "CT", "RI", "WI", "IN", "IL"]

# A winter runs Nov 1 to Mar 31 and is named by its start year: 2020 = "2020-21".
WINTER_START_MONTH = 11
WINTER_END_MONTH = 3

SPLITS = {
    "train": [2020, 2021, 2022],
    "calibrate": [2023],
    "g2_check": [2024],
    "holdout": [2025],   # scored ONCE; never hand-checked, tuned or trained on
    "live": [2026],
}
HANDCHECK_WINTERS = [2020, 2021, 2022, 2023, 2024]  # never 2025 (holdout)


def winter_of(ts: datetime) -> int | None:
    """Return the winter start year for a timestamp, or None outside Nov-Mar."""
    m = ts.month
    if m >= WINTER_START_MONTH:
        return ts.year
    if m <= WINTER_END_MONTH:
        return ts.year - 1
    return None


def split_of(ts: datetime) -> str | None:
    w = winter_of(ts)
    for name, winters in SPLITS.items():
        if w in winters:
            return name
    return None


def winter_bounds(winter: int) -> tuple[datetime, datetime]:
    """UTC [start, end) of a winter: Nov 1 00:00 to Apr 1 00:00."""
    return (datetime(winter, 11, 1, tzinfo=timezone.utc),
            datetime(winter + 1, 4, 1, tzinfo=timezone.utc))


def month_starts(winter: int) -> list[datetime]:
    """First day (UTC) of each month in a winter: Nov, Dec, Jan, Feb, Mar."""
    out = []
    for m in (11, 12, 1, 2, 3):
        y = winter if m >= 11 else winter + 1
        out.append(datetime(y, m, 1, tzinfo=timezone.utc))
    return out


class HoldoutAccessError(RuntimeError):
    """Raised when code outside the single scoring run touches the holdout."""


def assert_not_holdout(winters) -> None:
    bad = [w for w in winters if w in SPLITS["holdout"]]
    if bad:
        raise HoldoutAccessError(
            f"Winter(s) {bad} are the held-out winter; only the final scoring "
            "run may use them.")
