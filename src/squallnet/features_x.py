"""Extended features for round-3 challengers (development winters only).

AI-assisted (Claude), 2026-12-02, see ai_log.md. Connor asked to make the
detector stronger. The 2026-12-02 method critique found the models use 18 of
the extracted inputs, and that every horizon reads one HRRR hour. This module
adds, from files already on disk (no new download), only values known at the
issue time:

- lead-matched HRRR values: the usable cycle's forecast hours f02, f03 and f04
  (valid issue + 40, + 100 and + 160 min for HH:20 issues), each with the four
  SSP ingredients, SSP, reflectivity, snow flag, visibility and gust, at the
  point and in the 25 km neighbourhood;
- storm-regime context at the same issue time over all stations (domain) and
  over stations within 250 km: share of stations with HRRR snow, with
  reflectivity >= 35 dBZ, with SSP > 0, with observed snow and visibility
  <= 1 mi in the last hour, regional SSP mean and maximum, and the station's
  SSP minus the regional mean.

The original feature files are untouched; these columns are joined to them by
(station, issue). The holdout and live winters are refused.
"""
from __future__ import annotations

import glob
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, hrrr

LEAD_FH = (2, 3, 4)
LEAD_VARS = ("instability", "rh_0_2km", "wind_0_2km", "tw2_c", "ssp", "hrrr_refc_dbz", "hrrr_csnow",
             "hrrr_vis_mi", "hrrr_gust_ms", "hrrr_prate", "hrrr_refc_n25_dbz", "hrrr_csnow_n25", "hrrr_vis_n25_mi")
REGIME_RADIUS_KM = 250.0
OUT_DIR = config.INTERIM / "features_x"


def lead_columns() -> list:
    return [f"{v}_f{k}" for k in LEAD_FH for v in LEAD_VARS]


REGIME_COLS = ["reg_frac_csnow", "reg_frac_refc35", "reg_frac_ssp", "reg_frac_obs_snow_lowvis",
               "reg_ssp_mean", "reg_ssp_max", "loc_frac_csnow", "loc_frac_refc35", "loc_frac_ssp",
               "loc_frac_obs_snow_lowvis", "loc_ssp_mean", "loc_ssp_max", "ssp_minus_loc_mean"]


def _guard(winter: int):
    if winter in config.SPLITS["holdout"] or winter in config.SPLITS["live"]:
        raise ValueError(f"features_x is for development winters only, not {winter}")


def lead_features(points: pd.DataFrame, rows: pd.DataFrame) -> pd.DataFrame:
    """points: hrrr points with ingredients (pipeline.load_hrrr_points output).
    rows: station, issue. Returns lead columns aligned with rows."""
    p = points.copy()
    p["instability"] = -p["dthetae_0_2km"]
    p = p[p["fh"].isin(LEAD_FH)]
    wide = p.pivot_table(index=["station", "cycle"], columns="fh", values=list(LEAD_VARS), aggfunc="first")
    wide.columns = [f"{v}_f{int(k)}" for v, k in wide.columns]
    wide = wide.reset_index()
    r = rows[["station", "issue"]].copy()
    issue = pd.to_datetime(r["issue"], utc=True)
    # usable cycle, exactly as hrrr.usable_cycle (latency 75 min, floored to the hour)
    r["cycle"] = (issue - pd.Timedelta(minutes=hrrr.HRRR_LATENCY_MIN)).dt.floor("h")
    out = r.merge(wide, on=["station", "cycle"], how="left")
    for c in lead_columns():
        if c not in out:
            out[c] = np.nan
    return out[lead_columns()].reset_index(drop=True)


def regime_features(df: pd.DataFrame, stations: pd.DataFrame) -> pd.DataFrame:
    """Storm context from all stations at the same issue time (values known at
    issue: HRRR from the usable cycle, observations cut off as in features.py)."""
    st = stations.set_index("station")
    names = sorted(df["station"].unique())
    lat = np.radians(st.loc[names, "lat"].to_numpy(float))
    lon = np.radians(st.loc[names, "lon"].to_numpy(float))
    d = 6371.0 * np.arccos(np.clip(np.sin(lat[:, None]) * np.sin(lat[None, :]) +
                                   np.cos(lat[:, None]) * np.cos(lat[None, :]) * np.cos(lon[:, None] - lon[None, :]), -1, 1))
    near = (d <= REGIME_RADIUS_KM).astype(float)            # includes the station itself
    pos = {s: i for i, s in enumerate(names)}
    ind = pd.DataFrame({
        "csnow": (df["hrrr_csnow_max_3h"] > 0).astype(float),
        "refc35": (df["hrrr_refc_max_3h"] >= 35).astype(float),
        "ssp_pos": (df["ssp_max_3h"] > 0).astype(float),
        "obs": ((df["snow_60"] == 1) & (df["vis_min_60"] <= 1.0)).astype(float),
        "ssp": df["ssp_max_3h"].astype(float),
    })
    valid = df[["hrrr_csnow_max_3h", "hrrr_refc_max_3h", "ssp_max_3h"]].notna().all(axis=1).to_numpy()
    out = np.full((len(df), len(REGIME_COLS)), np.nan)
    for _, idx in df.groupby("issue").indices.items():
        idx = np.asarray(idx)
        k = np.array([pos[s] for s in df["station"].to_numpy()[idx]])
        v = valid[idx].astype(float)
        X = ind.iloc[idx].fillna(0.0).to_numpy(float)
        n_all = max(v.sum(), 1.0)
        reg = (X * v[:, None]).sum(0) / n_all
        ssp = np.where(v > 0, X[:, 4], np.nan)
        reg_max = np.nanmax(ssp) if np.isfinite(ssp).any() else np.nan
        W = near[np.ix_(k, k)] * v[None, :]
        wn = np.maximum(W.sum(1), 1.0)
        loc = (W @ X) / wn[:, None]
        loc_max = np.array([np.nanmax(np.where(W[i] > 0, ssp, np.nan)) if (W[i] > 0).any() and np.isfinite(np.where(W[i] > 0, ssp, np.nan)).any() else np.nan
                            for i in range(len(idx))])
        out[idx, 0:4] = reg[:4]
        out[idx, 4] = reg[4]
        out[idx, 5] = reg_max
        out[idx, 6:10] = loc[:, :4]
        out[idx, 10] = loc[:, 4]
        out[idx, 11] = loc_max
        out[idx, 12] = X[:, 4] - loc[:, 4]
    return pd.DataFrame(out, columns=REGIME_COLS)


def build_winter(winter: int, log=print) -> Path:
    """Write data/interim/features_x/features_x_<winter>.parquet: station, issue
    + lead and regime columns, in the same row order as features_<winter>."""
    from .pipeline import features_path, load_hrrr_points
    _guard(winter)
    df = pd.read_parquet(features_path(winter))
    files = sorted(glob.glob(str(config.RAW_HRRR / f"hrrr_w{winter}_*.parquet")))
    log(f"{winter}: {len(df)} rows, {len(files)} HRRR files")
    parts = []
    for i in range(0, len(files), 2000):                   # chunks keep memory low
        pts = load_hrrr_points(files[i:i + 2000])
        parts.append(pts[pts["fh"].isin(LEAD_FH)])
    points = pd.concat(parts, ignore_index=True)
    lead = lead_features(points, df)
    del points, parts
    stations = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    reg = regime_features(df, stations)
    out = pd.concat([df[["station", "issue"]].reset_index(drop=True), lead, reg], axis=1)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"features_x_{winter}.parquet"
    out.to_parquet(path, index=False)
    log(f"{winter}: lead columns non-missing {lead.notna().mean().mean():.2f} -> {path}")
    return path


def load_with_x(winter: int) -> pd.DataFrame:
    """The original feature frame with the extended columns joined (same rows)."""
    from .pipeline import features_path
    _guard(winter)
    df = pd.read_parquet(features_path(winter))
    x = pd.read_parquet(OUT_DIR / f"features_x_{winter}.parquet")
    if len(x) != len(df) or not (x["station"].to_numpy() == df["station"].to_numpy()).all():
        raise RuntimeError(f"features_x_{winter} rows do not line up with features_{winter}")
    return pd.concat([df.reset_index(drop=True), x.drop(columns=["station", "issue"])], axis=1)
