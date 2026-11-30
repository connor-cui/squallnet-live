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


_MIN_NS = 60_000_000_000


class ObsArrays:
    """One station's METARs as sorted NumPy arrays (times in UTC ns).
    AI-assisted (Claude), 2026-11-30, see ai_log.md: the same features as the
    earlier pandas slicing, about 100x faster; equality with the earlier code is
    tested in tests/test_features.py and was checked on real days."""
    __slots__ = ("t", "vis", "sknt", "gust", "tmpc", "dwpc", "drct", "altim", "snow")

    @classmethod
    def from_frame(cls, obs: pd.DataFrame) -> "ObsArrays":
        if not obs.index.is_monotonic_increasing:
            raise ValueError("METAR frame must be sorted by time")
        a = cls()
        a.t = pd.DatetimeIndex(obs.index).as_unit("ns").asi8      # Timestamp.value is always ns
        a.vis, a.sknt, a.gust = (obs[c].to_numpy(float) for c in ("vis_mi", "sknt", "gust_kt"))
        a.tmpc, a.dwpc, a.drct = (obs[c].to_numpy(float) for c in ("tmpc", "dwpc", "drct"))
        a.altim = obs["altim_hpa"].to_numpy(float)
        a.snow = has_snow(obs["wx"]).to_numpy(bool)
        return a


def prepare_obs(obs_by_station: dict) -> dict:
    """Convert every station's METAR frame once (used when building training data)."""
    return {s: o if isinstance(o, ObsArrays) else ObsArrays.from_frame(o) for s, o in obs_by_station.items()}


def _last_valid(v: np.ndarray):
    v = v[~np.isnan(v)]
    return v[-1] if len(v) else np.nan


def station_obs_features(obs, issue: pd.Timestamp) -> dict:
    """obs: one station's standard METAR frame (or its ObsArrays). Only rows
    observed at or before issue - OBS_CUTOFF_MIN are used. Windows are
    inclusive at both ends, as pandas label slicing was."""
    a = obs if isinstance(obs, ObsArrays) else ObsArrays.from_frame(obs)
    f = dict.fromkeys(STATION_TRIGGER, np.nan)
    iv = pd.Timestamp(issue).value
    o_lo_t = iv - (REF_MAX_AGE + WINDOW_MIN) * _MIN_NS
    w_lo = np.searchsorted(a.t, iv - WINDOW_MIN * _MIN_NS, "left")
    hi = np.searchsorted(a.t, iv - OBS_CUTOFF_MIN * _MIN_NS, "right")
    if hi <= w_lo:
        return f
    j = hi - 1
    t_last = a.t[j]
    vis = a.vis[w_lo:hi]
    f["vis_last"] = a.vis[j]
    f["vis_min_60"] = np.nanmin(vis) if (~np.isnan(vis)).any() else np.nan
    f["wind_last"] = a.sknt[j]
    f["gust_last"] = a.gust[j] if not np.isnan(a.gust[j]) else a.sknt[j]
    f["dewdep_last"] = a.tmpc[j] - a.dwpc[j]
    f["snow_60"] = float(a.snow[w_lo:hi].any())
    r_lo = np.searchsorted(a.t, max(o_lo_t, t_last - REF_MAX_AGE * _MIN_NS), "left")
    r_hi = np.searchsorted(a.t, t_last - REF_MIN_AGE * _MIN_NS, "right")
    ref = lambda col: _last_valid(col[r_lo:r_hi])                 # newest report 45-120 min older
    if not np.isnan(a.tmpc[j]):
        f["dtemp_60"] = a.tmpc[j] - np.nanmax(np.concatenate([[ref(a.tmpc)], a.tmpc[w_lo:hi]]))
    calm = lambda d, s: np.nan if (np.isnan(s) or s < 3) else d   # calm/light: direction meaningless
    f["wshift_60"] = _angle_diff(calm(a.drct[j], a.sknt[j]), calm(ref(a.drct), ref(a.sknt)))
    if not np.isnan(a.altim[j]):
        f["dpres_60"] = a.altim[j] - ref(a.altim)
        lo3 = np.searchsorted(a.t, max(o_lo_t, t_last - 200 * _MIN_NS), "left")
        hi3 = np.searchsorted(a.t, t_last - 160 * _MIN_NS, "right")
        f["dpres_180"] = a.altim[j] - _last_valid(a.altim[lo3:hi3])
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
    # points: this station's rows (a frame), or the same rows already split by
    # cycle into arrays (index_points). Same calculation either way; arrays
    # because small pandas operations made this ~30 ms per row (2026-11-30).
    if isinstance(points, dict):
        a = points.get(cyc)
    else:
        g = points[points["cycle"] == cyc]
        a = _cycle_arrays(g) if len(g) else None
    if a is None:
        return f
    t60 = (issue + pd.Timedelta(minutes=60)).value
    t = a["valid"]
    idx = np.flatnonzero((t >= issue.floor("h").value) & (t <= (issue + pd.Timedelta(minutes=horizon_min)).value))
    if not len(idx):
        return f
    k = idx[np.argmin(np.abs(t[idx] - t60))]        # first of ties, as idxmin was
    f["instability"] = -a["dthetae_0_2km"][k]       # larger = more unstable
    for c in ("rh_0_2km", "wind_0_2km", "tw2_c", "t850_c", "wdir_0_2km"):
        f[c] = a[c][k]
    h1 = idx[t[idx] <= t60]
    f["ssp_max_3h"] = _nanmax(a["ssp"][idx])
    f["ssp_max_1h"] = _nanmax(a["ssp"][h1])
    f["hrrr_vis_min_1h"] = _nanmin(a["hrrr_vis_mi"][h1])
    f["hrrr_vis_min_3h"] = _nanmin(a["hrrr_vis_mi"][idx])
    f["hrrr_refc_max_3h"] = _nanmax(a["hrrr_refc_dbz"][idx])
    f["hrrr_csnow_max_3h"] = _nanmax(a["hrrr_csnow"][idx])
    for r_km in (10, 25):
        if f"hrrr_vis_n{r_km}_mi" in a:
            f[f"hrrr_vis_min_1h_n{r_km}"] = _nanmin(a[f"hrrr_vis_n{r_km}_mi"][h1])
            f[f"hrrr_vis_min_3h_n{r_km}"] = _nanmin(a[f"hrrr_vis_n{r_km}_mi"][idx])
    if "hrrr_refc_n25_dbz" in a:
        f["hrrr_refc_max_3h_n25"] = _nanmax(a["hrrr_refc_n25_dbz"][idx])
        f["hrrr_csnow_max_3h_n25"] = _nanmax(a["hrrr_csnow_n25"][idx])
    return f


def _nanmax(v):   # pandas .max(): NaN skipped; empty or all-NaN gives NaN
    return np.nanmax(v) if len(v) and (~np.isnan(v)).any() else np.nan


def _nanmin(v):
    return np.nanmin(v) if len(v) and (~np.isnan(v)).any() else np.nan


_WINDOW_COLS = ("dthetae_0_2km", "rh_0_2km", "wind_0_2km", "tw2_c", "t850_c", "wdir_0_2km", "ssp",
                "hrrr_vis_mi", "hrrr_refc_dbz", "hrrr_csnow", "hrrr_vis_n10_mi", "hrrr_vis_n25_mi",
                "hrrr_refc_n25_dbz", "hrrr_csnow_n25")


def _cycle_arrays(g: pd.DataFrame) -> dict:
    """One station-cycle's HRRR rows as arrays, in their original row order."""
    a = {"valid": pd.DatetimeIndex(pd.to_datetime(g["valid"], utc=True)).as_unit("ns").asi8}
    for c in _WINDOW_COLS:
        if c in g:
            a[c] = g[c].to_numpy(dtype=float, na_value=np.nan)
    return a


def group_points(hrrr_points: pd.DataFrame) -> dict:
    """Split HRRR points by station once (avoids a full-table filter per row)."""
    return {s: g for s, g in hrrr_points.groupby("station")}


def index_points(hrrr_points: pd.DataFrame) -> dict:
    """Station -> cycle -> that cycle's rows as arrays (original row order, so
    ties in the nearest-valid-hour choice resolve exactly as with a filter).
    AI-assisted (Claude), 2026-11-30, see ai_log.md."""
    whole = _cycle_arrays(hrrr_points)            # each column converted once, then cut
    out: dict = {}
    for (s, c), pos in hrrr_points.groupby(["station", "cycle"], sort=False).indices.items():
        out.setdefault(s, {})[c] = {k: v[pos] for k, v in whole.items()}
    return out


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