# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Throttled, cached downloads from IEM (Connor runs these, after G0).

1-minute ASOS: https://mesonet.agron.iastate.edu/cgi-bin/request/asos1min.py
  params station, vars, sts/ets (ISO UTC, [sts, ets)), sample=1min, tz=UTC,
  what=download (checked in IEM source 2026-11-25).
METAR history (for the visibility calibration only):
  https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py
  params checked 2026-11-25 (asos.py?help and source); limit 1 request/s per IP.
"""
from __future__ import annotations

import csv
import gzip
import io
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from . import config
from .asos1min import ONEMIN_VARS, cache_path
from .netclient import PoliteClient

log = logging.getLogger(__name__)

ONEMIN_URL = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos1min.py"
METAR_URL = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"


def raw_dir_for(winter: int) -> Path:
    """Holdout winter files live apart from everything else."""
    if winter in config.SPLITS["holdout"]:
        return config.HOLDOUT / "asos_1min"
    return config.RAW_1MIN


def _next_month(ms: datetime) -> datetime:
    return datetime(ms.year + (ms.month == 12), ms.month % 12 + 1, 1, tzinfo=timezone.utc)


def onemin_params(station: str, month_start: datetime) -> dict:
    return {"station": station, "vars": ",".join(ONEMIN_VARS),
            "sts": month_start.strftime("%Y-%m-%dT%H:%MZ"),
            "ets": _next_month(month_start).strftime("%Y-%m-%dT%H:%MZ"),
            "sample": "1min", "tz": "UTC", "what": "download", "delim": "comma"}


def _log_fetch(log_path: Path, **row) -> None:
    new = not log_path.exists()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["fetched_utc", "station", "month", "bytes", "rows", "url"])
        if new:
            w.writeheader()
        w.writerow(row)


def download_station_month(client: PoliteClient, station: str, month_start: datetime,
                           raw_dir: Path, refresh: bool = False, now: datetime | None = None) -> Path | None:
    """Fetch one station-month unless cached (refresh=True fetches again, for
    months still filling up). Returns path, or None if skipped. `now` stamps
    the fetch log (default: the real clock), so a caller's injected clock and
    the log agree (AI-assisted (Claude), 2026-12-08, see ai_log.md)."""
    out = cache_path(raw_dir, station, month_start)
    if out.exists() and out.stat().st_size > 0 and not refresh:
        return None
    r = client.get(ONEMIN_URL, onemin_params(station, month_start))
    text = r.text
    if not text.startswith("station"):
        raise RuntimeError(f"unexpected response for {station} {month_start:%Y-%m}: {text[:200]!r}")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8", newline="") as f:
        f.write(text)
    tmp.replace(out)
    nrows = max(text.count("\n") - 1, 0)
    _log_fetch(raw_dir / "fetch_log.csv", fetched_utc=(now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
               station=station, month=f"{month_start:%Y-%m}", bytes=len(text), rows=nrows, url=r.url)
    return out


REFRESH_LAG_DAYS = 7


def _last_fetches(log_path: Path) -> dict:
    """(station, 'YYYY-MM') -> time of the latest successful fetch."""
    if not Path(log_path).exists():
        return {}
    f = pd.read_csv(log_path)
    f["fetched_utc"] = pd.to_datetime(f["fetched_utc"], utc=True)
    g = f.groupby(["station", "month"])["fetched_utc"].max()
    return {k: v.to_pydatetime() for k, v in g.items()}


def download_onemin(stations: list[str], winters: list[int], client: PoliteClient | None = None,
                   now: datetime | None = None) -> int:
    """For the live winter, a month is fetched again until one fetch happened at
    least REFRESH_LAG_DAYS after the month ended (IEM fills months in with a
    ~5-day lag; Stage-1b audit: a "started < 45 days ago" rule could leave a
    month fetched mid-month incomplete forever). Months not started yet are
    skipped. Past winters are fetched once."""
    client = client or PoliteClient()
    stamp = now                     # log the injected clock only if given; else real time per fetch (review fix)
    now = now or datetime.now(timezone.utc)
    n = 0
    for w in winters:
        d = raw_dir_for(w)
        live = w in config.SPLITS["live"]
        last = _last_fetches(d / "fetch_log.csv") if live else {}
        for s in stations:
            for ms in config.month_starts(w):
                if live and ms > now:
                    continue
                complete_after = _next_month(ms) + timedelta(days=REFRESH_LAG_DAYS)
                refresh = live and not (last.get((s, f"{ms:%Y-%m}")) and last[(s, f"{ms:%Y-%m}")] >= complete_after)
                try:
                    if download_station_month(client, s, ms, d, refresh=refresh, now=stamp) is not None:
                        n += 1
                except Exception as e:  # noqa: BLE001  one bad month must not stop an 8-hour run
                    log.error("FAILED %s %s: %s", s, f"{ms:%Y-%m}", repr(e)[:200])
                    _log_fetch(d / "fetch_failures.csv", fetched_utc=datetime.now(timezone.utc).isoformat(
                        timespec="seconds"), station=s, month=f"{ms:%Y-%m}", bytes=0, rows=0, url=repr(e)[:200])
    return n


def metar_params(station: str, sts: datetime, ets: datetime, data=("vsby",)) -> dict:
    # Checked 2026-11-25 against asos.py?help and its source: report_type 3 = routine,
    # 4 = SPECI (1 = 5-minute HFMETAR, excluded); 1 request/s per IP limit.
    return {"station": station, "data": list(data), "tz": "Etc/UTC", "format": "onlycomma",
            "latlon": "no", "missing": "M", "trace": "T", "direct": "no",
            "report_type": [3, 4],
            "year1": sts.year, "month1": sts.month, "day1": sts.day,
            "year2": ets.year, "month2": ets.month, "day2": ets.day}


def download_metar_winter(client: PoliteClient, station: str, winter: int) -> Path | None:
    """All routine + special METARs for one station-winter (model inputs)."""
    from .obs import IEM_DATA_VARS
    from .pipeline import metar_path
    out = metar_path(station, winter)              # holdout files live apart

    if out.exists() and out.stat().st_size > 0:
        return None
    lo, hi = config.winter_bounds(winter)
    text = client.get(METAR_URL, metar_params(station, lo, hi, IEM_DATA_VARS)).text
    if not text.startswith("station"):
        raise RuntimeError(f"unexpected METAR response for {station} {winter}: {text[:200]!r}")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8", newline="") as f:
        f.write(text)
    tmp.replace(out)
    return out


def parse_metar_csv(text: str) -> pd.DataFrame:
    df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    t = pd.to_datetime(df["valid"], format="%Y-%m-%d %H:%M", utc=True)
    v = pd.to_numeric(df["vsby"].replace({"M": None, "": None}), errors="coerce")
    return pd.DataFrame({"vis_mi": v.to_numpy()}, index=pd.DatetimeIndex(t, name="valid")).dropna()


# AI-assisted (Claude), 2026-11-27, see ai_log.md
def sqw_path(winter: int) -> Path:
    if winter in config.SPLITS["holdout"]:
        return config.HOLDOUT / "sqw" / f"sbw_{winter}.geojson"
    return config.RAW_SQW / f"sbw_{winter}.geojson"


def download_sqw_winter(client: PoliteClient, winter: int, holdout: bool = False) -> Path | None:
    """Snow Squall Warning polygons issued in one winter, from IEM
    /api/1/vtec/sbw_interval.geojson (params begints inclusive, endts exclusive,
    ph=SQ; only_new defaults to true, so each warning's issuance polygon only;
    checked in IEM's OpenAPI spec 2026-11-27). One request per winter."""
    import json
    from .sqw import SBW_URL
    if not holdout:
        config.assert_not_holdout([winter])
    out = sqw_path(winter)
    if out.exists() and out.stat().st_size > 0:
        return None
    lo, hi = config.winter_bounds(winter)
    r = client.get(SBW_URL, {"begints": lo.strftime("%Y-%m-%dT%H:%MZ"),
                             "endts": hi.strftime("%Y-%m-%dT%H:%MZ"), "ph": "SQ"})
    gj = json.loads(r.text)
    feats = gj.get("features") if isinstance(gj, dict) else None
    if feats is None:
        raise RuntimeError(f"unexpected SBW response for {winter}: {r.text[:200]!r}")
    bad = {f.get("properties", {}).get("phenomena") for f in feats} - {"SQ"}
    if bad:
        raise RuntimeError(f"SBW response for {winter} has other phenomena {sorted(bad)}: ph filter ignored?")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_bytes(r.content)
    tmp.replace(out)
    log.info("SQW %s: %d warnings -> %s", winter, len(feats), out)
    return out
