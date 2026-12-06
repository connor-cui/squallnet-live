"""Leak-free storm-regime context for the round-3 challengers (development winters only).

AI-assisted (Claude), 2026-12-06, see ai_log.md.

Why: the round-3 regime columns (`features_x.regime_features`) were averaged
over the rows that survive `pipeline.build_features`, which drops rows with
`in_event` (needs the catalog) or without `label_ok` (needs 1-minute coverage
up to hours after the issue time; `pipeline.py:240`). So those averages used
information not known at the issue time, and the live job, which sees every
station, would compute different values. Found in the 2026-12-06 audit
(`docs/research/reports/SquallNet audit and literature review.md`, item 8).

What this module does: it computes the same regime columns over the complete
station x issue grid of the sampled days, which is the grid the live job sees.
- Fast path (default): rows already in features_<winter> are reused as they
  are (same `features.build_row` code, so the same values); only the rows the
  filter removed are rebuilt.
- Full path (`full=True`): every grid row is rebuilt. A test checks that both
  paths give identical columns.
Neither path reads the catalog or the coverage table, so the regime columns
cannot depend on the label (tests/test_features_xn.py checks this, and shows
that the old filtered version does depend on it).

Output: data/interim/features_x/features_xn_<winter>.parquet with station,
issue and REGIME_COLS, in the row order of features_<winter>. The lead columns
of features_x are not affected (each row uses only its own station's usable
HRRR cycle) and are reused by `load_with_xn`.

`features_x.py` is left unchanged on purpose: the round-3 cache keys hash its
source, so the old (filtered) results stay identifiable. Frames loaded here
carry `attrs["x_version"]`, which `challenger._frame_sha` adds to the cache key,
so a corrected frame can never reuse a prediction cached from the old one.
"""
from __future__ import annotations

import glob
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, features
from . import features_x as fx

X_VERSION = "regime-unfiltered-v1"
GRID_COLS = ["station", "issue", "hrrr_csnow_max_3h", "hrrr_refc_max_3h", "ssp_max_3h", "snow_60", "vis_min_60"]


def _utc(x) -> pd.Series:
    return pd.to_datetime(x, utc=True)


def grid_rows(days, stations: pd.DataFrame, obs_by_station: dict, hrrr_points: pd.DataFrame,
              have: pd.DataFrame | None = None) -> tuple[pd.DataFrame, int]:
    """Every station x issue row of `days` with GRID_COLS.

    have: rows already built (any frame with GRID_COLS, e.g. features_<winter>);
    their (station, issue) pairs are copied instead of rebuilt. None rebuilds all.
    Returns (grid, number of rows rebuilt)."""
    nbrs = features.neighbors_table(stations)
    pts = features.index_points(hrrr_points)
    obs = features.prepare_obs(obs_by_station)
    known: set = set()
    if have is not None and len(have):
        have = have[GRID_COLS].copy()
        have["issue"] = _utc(have["issue"])
        known = set(zip(have["station"].astype(str), have["issue"]))
    rows = []
    for day in sorted({_utc(pd.Series([d])).iloc[0].normalize() for d in days}):
        for issue in features.issue_times(day):
            of = None
            for s in stations["station"]:
                if (s, issue) in known:
                    continue
                if of is None:              # all stations' obs features at this issue, computed once
                    of = features.obs_features_at(issue, obs)
                r = features.build_row(s, issue, obs, pts, nbrs, obs_feats=of)
                rows.append({c: r.get(c, np.nan) for c in GRID_COLS})
    new = pd.DataFrame(rows, columns=GRID_COLS)
    if len(new):
        new["issue"] = _utc(new["issue"])
    parts = [p for p in (have, new) if p is not None and len(p)]
    grid = pd.concat(parts, ignore_index=True) if parts else new
    grid = grid.drop_duplicates(["station", "issue"]).sort_values(["issue", "station"]).reset_index(drop=True)
    return grid, len(new)


def regime_for_rows(rows: pd.DataFrame, grid: pd.DataFrame, stations: pd.DataFrame) -> pd.DataFrame:
    """REGIME_COLS computed on the full grid, returned aligned with `rows`."""
    reg = fx.regime_features(grid, stations)
    g = pd.concat([grid[["station", "issue"]].reset_index(drop=True), reg], axis=1)
    r = rows[["station", "issue"]].copy()
    r["station"] = r["station"].astype(str)
    g["station"] = g["station"].astype(str)
    r["issue"] = _utc(r["issue"])
    out = r.merge(g, on=["station", "issue"], how="left", validate="one_to_one")
    if out[fx.REGIME_COLS[0]].isna().all() and len(out):
        raise RuntimeError("no grid row matched the feature rows")
    return out[fx.REGIME_COLS].reset_index(drop=True)


def path_for(winter: int) -> Path:
    return fx.OUT_DIR / f"features_xn_{winter}.parquet"


def build_winter(winter: int, full: bool = False, log=print) -> Path:
    """Write features_xn_<winter>.parquet (development winters only)."""
    from .pipeline import features_path, load_hrrr_points, load_metars
    fx._guard(winter)
    df = pd.read_parquet(features_path(winter))
    days = pd.read_csv(config.PROCESSED / "day_sample.csv", parse_dates=["day"])
    days = days.loc[days["winter"] == winter, "day"]
    st_all = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    st = st_all[st_all["covers_study"]]
    files = sorted(glob.glob(str(config.RAW_HRRR / f"hrrr_w{winter}_*.parquet")))
    log(f"{winter}: {len(df)} feature rows, {len(days)} sampled days, {len(files)} HRRR files, "
        f"{'full rebuild' if full else 'rebuilding only rows the filter removed'}")
    pts = load_hrrr_points(files)
    grid, n_new = grid_rows(days, st, load_metars(st.station, winter), pts, have=None if full else df)
    del pts
    reg = regime_for_rows(df, grid, st_all)
    out = pd.concat([df[["station", "issue"]].reset_index(drop=True), reg], axis=1)
    out.attrs = {}
    fx.OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = path_for(winter)
    out.to_parquet(p, index=False)
    log(f"{winter}: grid {len(grid)} rows ({n_new} rebuilt) -> {p}")
    return p


def load_with_xn(winter: int) -> pd.DataFrame:
    """features_<winter> + features_x lead columns + leak-free regime columns."""
    df = fx.load_with_x(winter)
    xn = pd.read_parquet(path_for(winter))
    if len(xn) != len(df) or not (xn["station"].astype(str).to_numpy() == df["station"].astype(str).to_numpy()).all():
        raise RuntimeError(f"features_xn_{winter} rows do not line up with features_{winter}")
    for c in fx.REGIME_COLS:
        df[c] = xn[c].to_numpy()
    df.attrs["x_version"] = X_VERSION
    return df


def compare_winter(winter: int) -> dict:
    """How much the regime columns changed (old filtered vs new), per column.
    A diagnostic of the fix, not a skill result."""
    old = pd.read_parquet(fx.OUT_DIR / f"features_x_{winter}.parquet", columns=["station", *fx.REGIME_COLS])
    new = pd.read_parquet(path_for(winter))
    out = {}
    for c in fx.REGIME_COLS:
        a, b = old[c].to_numpy(float), new[c].to_numpy(float)
        ok = np.isfinite(a) & np.isfinite(b)
        d = np.abs(a[ok] - b[ok])
        out[c] = {"rows": int(ok.sum()), "share_changed": float((d > 1e-9).mean()) if ok.any() else None,
                  "mean_abs_diff": float(d.mean()) if ok.any() else None,
                  "p99_abs_diff": float(np.quantile(d, 0.99)) if ok.any() else None}
    return out
