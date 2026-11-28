# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Build the event catalog from cached 1-minute files and report Gate G1 counts.

Run (Connor):  python -m squallnet.cli catalog --winters 2020 2021 2022 2023 2024
               python -m squallnet.cli g1-report

Every catalog row carries `label_version`: a hash of everything the label
depends on (LabelParams, the label code, the 1-minute parsing and visibility
code, the lake-sector code, label_winter, the visibility calibration and the
lake-sector table). That is the hash to record when the label is frozen.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import inspect
import logging
from pathlib import Path

import pandas as pd

from . import asos1min, config, lakes
from . import label as label_mod
from .label import LabelParams, label_station

log = logging.getLogger(__name__)


def label_version(p: LabelParams, cal_path: Path | None = None,
                  sector_table: pd.DataFrame | None = None) -> str:
    h = hashlib.sha256()
    h.update(p.to_json().encode())
    h.update(inspect.getsource(label_mod).encode())
    # Added 2026-11-26 (Stage-1 audit): parsing and conversion code also shape the label.
    from . import visibility
    for src in (asos1min, visibility, lakes, label_winter):
        h.update(inspect.getsource(src).encode())
    cal_path = Path(cal_path) if cal_path else asos1min.VIS_CAL_PATH
    h.update(cal_path.read_bytes() if cal_path.exists() else b"no-calibration")
    if sector_table is not None:
        # Line ending pinned to CRLF (the value the frozen label was built with on
        # Windows), so the hash is the same on every OS (audit 2026-11-27;
        # AI-assisted (Claude), see ai_log.md). Same bytes as before on Windows.
        h.update(sector_table.sort_values("station").to_csv(index=False, lineterminator="\r\n").encode())
    return h.hexdigest()[:16]


def label_winter(station: str, winter: int, raw_dir: Path, p: LabelParams,
                 lake_sector=None, stats: Counter | None = None,
                 coverage_out: list | None = None) -> pd.DataFrame:
    df = asos1min.load_station_winter(station, winter, raw_dir)
    if df is None or df.empty:
        return pd.DataFrame()
    if coverage_out is not None:   # hourly share of minutes with visibility (label reliability)
        frac = df["vis_mi"].notna().resample("h").mean()
        coverage_out.append(pd.DataFrame({"station": station, "hour": frac.index, "frac": frac.to_numpy()}))
    ev = label_station(df, station, p, lake_sector, stats)
    if len(ev):
        lo, hi = config.winter_bounds(winter)
        ev = ev[(ev["onset"] >= lo) & (ev["onset"] < hi)]
    return ev


def build_catalog(stations: list[str], winters: list[int], raw_dir: Path | None = None,
                  sector_table: pd.DataFrame | None = None,
                  p: LabelParams = LabelParams(), allow_holdout: bool = False,
                  stats: Counter | None = None, coverage_out: list | None = None) -> pd.DataFrame:
    """Label every station-winter. `stats` collects rejection-reason counts;
    `coverage_out` collects hourly 1-minute data coverage frames."""
    from .download import raw_dir_for
    if not allow_holdout:
        config.assert_not_holdout(winters)
    stats = stats if stats is not None else Counter()
    sectors = {}
    if sector_table is not None:
        sectors = {r.station: lakes.parse_sector(r.lake_sector)
                   for r in sector_table.itertuples(index=False)}
    version = label_version(p, sector_table=sector_table)
    parts = []
    for w in winters:
        for s in stations:
            ev = label_winter(s, w, raw_dir or raw_dir_for(w), p, sectors.get(s), stats, coverage_out)
            if len(ev):
                ev = ev.assign(winter=w, split=config.split_of(ev["onset"].iloc[0].to_pydatetime()),
                               label_version=version)
                parts.append(ev)
            log.info("%s %d: %d onsets", s, w, len(ev))
    if not parts:
        return pd.DataFrame(columns=label_mod.EVENT_COLUMNS + ["winter", "split", "label_version"])
    return pd.concat(parts, ignore_index=True).sort_values(["onset", "station"]).reset_index(drop=True)


def g1_counts(catalog: pd.DataFrame) -> dict:
    """Strict-event counts for Gate G1 (v1 region, 2020-21 to 2024-25)."""
    if catalog.empty:
        return {"onsets": 0, "strict_events": 0, "strict_by_winter": {}, "classes": {},
                "stations_with_strict": 0, "squall_days": 0, "label_version": []}
    c = catalog[catalog["winter"].isin(config.HANDCHECK_WINTERS)]
    s = c[c["strict"].astype(bool)]
    return {
        "onsets": int(len(c)),
        "strict_events": int(len(s)),
        "strict_by_winter": {int(k): int(v) for k, v in s.groupby("winter").size().items()},
        "classes": {k: int(v) for k, v in c["event_class"].value_counts().items()},
        "stations_with_strict": int(s["station"].nunique()),
        "squall_days": int(pd.to_datetime(s["onset"], utc=True).dt.date.nunique()),
        "label_version": sorted(c["label_version"].unique().tolist()),
    }
