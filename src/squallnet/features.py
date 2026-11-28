# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Model features for one (station, issue time), using ONLY data available at
the issue time:
  - METARs with observation time <= issue (station and upstream stations);
  - the newest HRRR cycle usable at the issue time (hrrr.usable_cycle), and
    its forecasts valid within [issue hour, issue + 3 h].
tests/test_features.py checks this by scrambling everything after the issue
time and requiring identical features (the leakage test).

Feature groups:
  INGREDIENTS: SSP ingredients from HRRR (monotone in the model)
  TRIGGER:     recent changes at the station and upstream (unconstrained)
  BASELINE:    inputs to the SSP / HRRR-visibility / persistence baselines
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import hrrr
from .obs import has_snow

INGREDIENTS = ["instability", "rh_0_2km", "wind_0_2km", "tw2_c"]
STATION_TRIGGER = ["vis_last", "vis_min_60", "dtemp_60", "dpres_60", "dpres_180", "wind_last",
                   "gust_last", "wshift_60", "snow_60", "dewdep_last"]
UPSTREAM = ["up_vis_min_60", "up_n_snow_lowvis_60", "up_dtemp_min_60", "up_n"]
TRIGGER = STATION_TRIGGER + UPSTREAM
BASELINE = ["ssp_max_3h", "ssp_max_1h", "hrrr_vis_min_1h", "hrrr_vis_min_3h", "persist_vis_min_60",
            # neighbourhood HRRR visibility (min within 10 / 25 km), added 2026-11-27
            # before any model output: pre-registered HRRR baselines alongside the point value
            "hrrr_vis_min_1h_n10", "hrrr_vis_min_1h_n25", "hrrr_vis_min_3h_n10", "hrrr_vis_min_3h_n25"]
EXTRA = ["hrrr_refc_max_3h", "hrrr_csnow_max_3h", "t850_c", "hrrr_refc_max_3h_n25", "hrrr_csnow_max_3h_n25"]
# METARs observed in the last OBS_CUTOFF_MIN minutes before the issue time are
# not used, in training or live: the live job often has not received them yet
# (audit 2026-11-27: 3.6 % of reports fall at :15-:20). AI-assisted (Claude).
OBS_CUTOFF_MIN = 10
ALL = INGREDIENTS + TRIGGER + BASELINE + EXTRA


def _angle_diff(a, b):
    if a is None or b is None or np.isnan(a) or np.isnan(b):
        return np.nan
    return abs((a - b + 180) % 360 - 180)


# Revised after the Stage 2 audit: routine METARs are hourly, so a strict
# 60-min window usually holds ONE report. Changes are now measured from the
# latest report at least REF_MIN_AGE minutes older than the newest one (within
# REF_MAX_AGE), i.e. roughly "over the last hour", whatever the report spacing.
REF_MIN_AGE = 45
REF_MAX_AGE = 120
WINDOW_MIN = 90


def _reference(o: pd.DataFrame, t_last: pd.Timestamp, col: str):
    old = o.loc[t_last - pd.Timedelta(minutes=REF_MAX_AGE): t_last - pd.Timedelta(minutes=REF_MIN_AGE), col].dropna()
    return old.iloc[-1] if len(old) else np.nan


def station_obs_features(obs: pd.DataFrame, issue: pd.Timestamp) -> dict:
    """obs: one station's standard METAR frame. Only rows observed at or before
    issue - OBS_CUTOFF_MIN are used."""
    f = dict.fromkeys(STATION_TRIGGER, np.nan)
    cut = issue - pd.Timedelta(minutes=OBS_CUTOFF_MIN)
    o = obs.loc[issue - pd.Timedelta(minutes=REF_MAX_AGE + WINDOW_MIN): cut]
    win = o.loc[issue - pd.Timedelta(minutes=WINDOW_MIN): cut]
    if len(win) == 0:
        return f
    t_last = win.index[-1]
    last = win.iloc[-1]
    f["vis_last"] = last.vis_mi
    f["vis_min_60"] = win["vis_mi"].min()
    f["wind_last"] = last.sknt
    f["gust_last"] = last.gust_kt if pd.notna(last.gust_kt) else last.sknt
    f["dewdep_last"] = last.tmpc - last.dwpc
    f["snow_60"] = float(has_snow(win["wx"]).any())
    ref_t = _reference(o, t_last, "tmpc")
    f["dtemp_60"] = last.tmpc - np.nanmax([ref_t, *win["tmpc"].to_numpy(float)]) if pd.notna(last.tmpc) else np.nan
    calm = lambda d, s: np.nan if (pd.isna(s) or s < 3) else d   # calm/light: direction meaningless
    f["wshift_60"] = _angle_diff(calm(last.drct, last.sknt),
                                 calm(_reference(o, t_last, "drct"), _reference(o, t_last, "sknt")))
    a_ref = _reference(o, t_last, "altim_hpa")
    f["dpres_60"] = last.altim_hpa - a_ref if pd.notna(last.altim_hpa) else np.nan
    a3 = o.loc[t_last - pd.Timedelta(minutes=200): t_last - pd.Timedelta(minutes=160), "altim_hpa"].dropna()
    f["dpres_180"] = last.altim_hpa - a3.iloc[-1] if len(a3) and pd.notna(last.altim_hpa) else np.nan
    return f

@dataclass
class Neighbor:
    station: str
    dist_km: float
    bearing_deg: float   # from the target station to the neighbor


def neighbors_table(stations: pd.DataFrame, max_km: float = 250.0) -> dict[str, list[Neighbor]]:
    lat = np.radians(stations["lat"].to_numpy(float))
    lon = np.radians(stations["lon"].to_numpy(float))
    ids = stations["station"].tolist()
    out = {}
    for k, s in enumerate(ids):
        dlat, dlon = lat - lat[k], lon - lon[k]
        a = np.sin(dlat / 2) ** 2 + np.cos(lat[k]) * np.cos(lat) * np.sin(dlon / 2) ** 2
        d = 2 * 6371.0 * np.arcsin(np.sqrt(a))
        y = np.sin(dlon) * np.cos(lat)
        x = np.cos(lat[k]) * np.sin(lat) - np.sin(lat[k]) * np.cos(lat) * np.cos(dlon)
        b = (np.degrees(np.arctan2(y, x)) + 360) % 360
        out[s] = [Neighbor(ids[j], float(d[j]), float(b[j])) for j in range(len(ids))
                  if j != k and d[j] <= max_km]
    return out


def upstream_features(target: str, wind_from_deg: float, obs_by_station: dict,
                      nbrs: dict, issue: pd.Timestamp, half_width_deg: float = 45.0,
                      obs_feats: dict | None = None) -> dict:
    """Stations within 250 km lying upwind (bearing within +/-45 deg of the
    0-2 km wind-from direction): what is already happening there."""
    f = {"up_vis_min_60": np.nan, "up_n_snow_lowvis_60": 0.0, "up_dtemp_min_60": np.nan, "up_n": 0.0}
    if wind_from_deg is None or np.isnan(wind_from_deg):
        return f
    vis, dts = [], []
    for n in nbrs.get(target, []):
        if _angle_diff(n.bearing_deg, wind_from_deg) > half_width_deg or n.station not in obs_by_station:
            continue
        # obs_feats: station features already computed for this issue time
        # (same values, computed once instead of once per neighbor)
        sf = obs_feats[n.station] if obs_feats is not None and n.station in obs_feats \
            else station_obs_features(obs_by_station[n.station], issue)
        if np.isnan(sf["vis_last"]) and np.isnan(sf["vis_min_60"]):
            continue
        f["up_n"] += 1
        vis.append(sf["vis_min_60"])
        dts.append(sf["dtemp_60"])
        if sf["snow_60"] == 1.0 and sf["vis_min_60"] <= 1.0:
            f["up_n_snow_lowvis_60"] += 1
    if vis and not np.all(np.isnan(vis)):
        f["up_vis_min_60"] = float(np.nanmin(vis))
    if dts and not np.all(np.isnan(dts)):
        f["up_dtemp_min_60"] = float(np.nanmin(dts))
    return f


def hrrr_window_features(points: pd.DataFrame, issue: pd.Timestamp, horizon_min: int = 180) -> dict:
    """points: this station's HRRR rows (columns cycle, valid, and
    hrrr.ingredients_frame outputs). Uses only the usable cycle at `issue`
    and forecast hours valid in [issue hour, issue + horizon]. Ingredients are
    taken at the forecast hour valid nearest issue + 60 min (revised 2026-11-27,
    before any model output: was the hour with the highest SSP, which could use
    an environment 3 h ahead and broke ties arbitrarily where SSP = 0)."""
    f = dict.fromkeys(INGREDIENTS + [c for c in BASELINE if c != "persist_vis_min_60"] + EXTRA + ["wdir_0_2km"], np.nan)
    if points is None or len(points) == 0:
        return f
    cyc = pd.Timestamp(hrrr.usable_cycle(issue.to_pydatetime()))
    p = points[points["cycle"] == cyc]
    p = p[(p["valid"] >= issue.floor("h")) & (p["valid"] <= issue + pd.Timedelta(minutes=horizon_min))]
    if p.empty:
        return f
    row = p.loc[(p["valid"] - (issue + pd.Timedelta(minutes=60))).abs().idxmin()]
    f["instability"] = -row["dthetae_0_2km"]   # larger = more unstable
    f["rh_0_2km"] = row["rh_0_2km"]
    f["wind_0_2km"] = row["wind_0_2km"]
    f["tw2_c"] = row["tw2_c"]
    f["t850_c"] = row["t850_c"]
    f["wdir_0_2km"] = row["wdir_0_2km"]
    h1 = p[p["valid"] <= issue + pd.Timedelta(minutes=60)]
    f["ssp_max_3h"] = p["ssp"].max()
    f["ssp_max_1h"] = h1["ssp"].max()
    f["hrrr_vis_min_1h"] = h1["hrrr_vis_mi"].min()
    f["hrrr_vis_min_3h"] = p["hrrr_vis_mi"].min()
    f["hrrr_refc_max_3h"] = p["hrrr_refc_dbz"].max()
    f["hrrr_csnow_max_3h"] = p["hrrr_csnow"].max()
    for r_km in (10, 25):
        if f"hrrr_vis_n{r_km}_mi" in p:
            f[f"hrrr_vis_min_1h_n{r_km}"] = h1[f"hrrr_vis_n{r_km}_mi"].min()
            f[f"hrrr_vis_min_3h_n{r_km}"] = p[f"hrrr_vis_n{r_km}_mi"].min()
    if "hrrr_refc_n25_dbz" in p:
        f["hrrr_refc_max_3h_n25"] = p["hrrr_refc_n25_dbz"].max()
        f["hrrr_csnow_max_3h_n25"] = p["hrrr_csnow_n25"].max()
    return f


def group_points(hrrr_points: pd.DataFrame) -> dict:
    """Split HRRR points by station once (avoids a full-table filter per row)."""
    return {s: g for s, g in hrrr_points.groupby("station")}


def obs_features_at(issue: pd.Timestamp, obs_by_station: dict) -> dict:
    """Station features of every station at one issue time (reused for the
    upstream group, which otherwise recomputes them for every neighbor)."""
    return {s: station_obs_features(o, issue) for s, o in obs_by_station.items()}


def build_row(station: str, issue: pd.Timestamp, obs_by_station: dict, points_by_station,
              nbrs: dict, obs_feats: dict | None = None) -> dict:
    if isinstance(points_by_station, pd.DataFrame):
        points_by_station = group_points(points_by_station)
    hf = hrrr_window_features(points_by_station.get(station), issue)
    if obs_feats is not None and station in obs_feats:
        of = obs_feats[station]
    elif station in obs_by_station:
        of = station_obs_features(obs_by_station[station], issue)
    else:
        of = dict.fromkeys(STATION_TRIGGER, np.nan)
    uf = upstream_features(station, hf.pop("wdir_0_2km"), obs_by_station, nbrs, issue, obs_feats=obs_feats)
    row = {"station": station, "issue": issue, **hf, **of, **uf}
    row["persist_vis_min_60"] = of["vis_min_60"]
    return row


def issue_times(day: pd.Timestamp, minute: int = hrrr.ISSUE_MINUTE) -> list[pd.Timestamp]:
    d = day.normalize()
    return [d + pd.Timedelta(hours=h, minutes=minute) for h in range(24)]