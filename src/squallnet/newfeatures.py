"""New physical evidence for the challengers (round-2 plan steps 5, 6 and 7).

AI-assisted (Claude), 2026-12-06, see ai_log.md and
docs/research/reports/SquallNet method combinations and new methods.md.
Development winters only; nothing here feeds the frozen live model. Every
value uses only data available at the issue time, exactly as features.py:
METARs observed at or before issue - OBS_CUTOFF_MIN, and HRRR cycles usable
at the issue (hrrr.usable_cycle and older). tests/test_newfeatures.py
scrambles everything later and requires identical values (leakage test).
Only data already on disk is used (METAR files and the HRRR station points).

Groups
- UPSTREAM_TT (step 5, line arrival): for each upwind neighbour (within 250 km,
  bearing within +/-45 deg of the 0-2 km wind-from direction) the time its
  latest snow-and-visibility <= 1 mi spell began (METAR/SPECI; never catalog
  onsets, which are confirmed only after the fact). Its projected arrival at
  this station is ETA = distance / (0-2 km wind speed) - age. Counts of
  arrivals per forecast segment make the trigger lead-time aware. The nearest
  N_SRC sources (distance, age) are kept for the Hawkes layer (hawkes.py).
- LIFT (step 6, the ingredient the SSP leaves out): upwind-minus-local
  pressure tendency; surface wind divergence from a plane fit to neighbour
  METAR winds; and a kinematic frontogenesis proxy from plane fits to the
  neighbours' HRRR 850 hPa temperature and 0-2 km winds (Petterssen form, with
  T850 standing in for theta on the 850 hPa surface, and the 0-2 km mean wind for the 850 hPa wind).
- LAGGED (step 7, lead time): time-lagged HRRR members (the usable cycle and
  the one and two before it) valid near the middle of each later segment:
  SSP mean and spread, fraction of members with snow, and the usable cycle's
  f01 -> f03 SSP trend. The usable cycle's f04 is never read (its posting time
  at the issue was not measured); older cycles' f04 is.
"""
from __future__ import annotations

import glob
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, features, hrrr

N_SRC = 5
SEGMENTS = ((0, 30), (30, 60), (60, 120), (120, 180))
UPSTREAM_TT = ["up_tt_eta_min", "up_tt_n_0_30", "up_tt_n_30_60", "up_tt_n_60_120", "up_tt_n_120_180", "up_tt_src_n"]
SRC_COLS = [f"src{j}_{c}" for j in range(N_SRC) for c in ("dist_km", "age_min")] + ["src_wind_ms"]
LIFT = ["lift_dp_upwind_minus_local", "lift_div_obs", "lift_gradT850", "lift_fgen850"]
# Only the 30-60 and 60-120 windows: under the f03 cap the latest valid time on offer is
# issue + 100 min, so a "120-180" column would duplicate the 60-120 one (second review,
# 2026-12-06). Reaching 120-180 needs f05+ of older cycles, which are not extracted.
LAGGED = [f"lag_{v}_s{k}" for k in (60, 120) for v in ("ssp_mean", "ssp_sd", "snow_frac")] + ["ssp_trend_f1_f3"]
# The 75-min HRRR latency was measured for f01-f03 only (hrrr.py:10-13); the usable
# cycle's f04 may not be posted at the issue time live (2026-12-06 audit). So the
# usable cycle contributes forecast hours <= 3; older cycles (posted earlier) may use f04.
MAX_FH_USABLE = 3
SEG_TOL_MIN = {60: 45, 120: 45}           # minutes from the window's middle
NEW_COLS = UPSTREAM_TT + LIFT + LAGGED                        # model inputs
ALL_COLS = NEW_COLS + SRC_COLS                                 # + Hawkes inputs
VERSION = "newfeatures-v4"   # v2: usable cycle capped at f03; v4: 120-180 lagged window dropped
OUT_DIR = config.INTERIM / "features_new"
_MIN = 60_000_000_000
DROP_LOOKBACK_MIN = 180


def _guard(winter: int):
    if winter in config.SPLITS["holdout"] or winter in config.SPLITS["live"]:
        raise ValueError(f"newfeatures is for development winters only, not {winter}")


# ---------- upstream travel time -------------------------------------------------
def spell_start_age(a: features.ObsArrays, issue: pd.Timestamp) -> float:
    """Minutes since the latest snow-and-visibility <= 1 mi spell began at this
    station, using reports in [issue - 180 min, issue - cutoff]. A spell already
    under way at the window start counts from its first report in the window
    (a lower bound on its age). NaN if no such report."""
    iv = pd.Timestamp(issue).value
    lo = np.searchsorted(a.t, iv - DROP_LOOKBACK_MIN * _MIN, "left")
    hi = np.searchsorted(a.t, iv - features.OBS_CUTOFF_MIN * _MIN, "right")
    if hi <= lo:
        return np.nan
    low = a.snow[lo:hi] & (np.nan_to_num(a.vis[lo:hi], nan=99.0) <= 1.0)
    if not low.any():
        return np.nan
    j = len(low) - 1
    while j >= 0 and not low[j]:                       # the latest low report
        j -= 1
    while j > 0 and low[j - 1]:                        # back to the start of its spell
        j -= 1
    return (iv - a.t[lo + j]) / _MIN


def upstream_tt(station, wind_from_deg, wind_ms, obs, nbrs, issue, half_width_deg=45.0) -> dict:
    f = dict.fromkeys(UPSTREAM_TT + SRC_COLS, np.nan)
    f["up_tt_src_n"] = 0.0
    for lo, hi in SEGMENTS:
        f[f"up_tt_n_{lo}_{hi}"] = 0.0
    f["src_wind_ms"] = wind_ms
    if wind_from_deg is None or not np.isfinite(wind_from_deg) or not np.isfinite(wind_ms):
        return f
    src = []
    for n in nbrs.get(station, []):
        if features._angle_diff(n.bearing_deg, wind_from_deg) > half_width_deg or n.station not in obs:
            continue
        age = spell_start_age(obs[n.station], issue)
        if np.isfinite(age):
            src.append((n.dist_km, age))
    src.sort()
    f["up_tt_src_n"] = float(len(src))
    for j, (d, age) in enumerate(src[:N_SRC]):
        f[f"src{j}_dist_km"], f[f"src{j}_age_min"] = d, age
    if wind_ms >= 2.0 and src:
        eta = np.array([d / (wind_ms * 0.06) - age for d, age in src])     # minutes after issue
        future = eta[eta > -30]
        f["up_tt_eta_min"] = float(np.clip(future.min(), -30, 360)) if len(future) else np.nan
        for lo, hi in SEGMENTS:
            f[f"up_tt_n_{lo}_{hi}"] = float(np.sum((eta > lo) & (eta <= hi)))
    return f


# ---------- lift -------------------------------------------------------------------
def _xy(nbrs_sel):
    b = np.radians([n.bearing_deg for n in nbrs_sel])
    d = np.array([n.dist_km for n in nbrs_sel])
    return d * np.sin(b), d * np.cos(b)                # km east, km north of the target


def _plane(x, y, v):
    """Least-squares plane v = a + b x + c y; returns (b, c) or NaNs."""
    ok = np.isfinite(v)
    if ok.sum() < 4:
        return np.nan, np.nan
    A = np.column_stack([np.ones(ok.sum()), x[ok], y[ok]])
    if np.linalg.matrix_rank(A) < 3:
        return np.nan, np.nan
    coef, *_ = np.linalg.lstsq(A, v[ok], rcond=None)
    return float(coef[1]), float(coef[2])


def _uv(speed, dir_from_deg):
    r = np.radians(dir_from_deg)
    return -speed * np.sin(r), -speed * np.cos(r)


def lift(station, wind_from_deg, obs_feats, obs, hf_all, nbrs, issue, half_width_deg=45.0) -> dict:
    f = dict.fromkeys(LIFT, np.nan)
    nb = [n for n in nbrs.get(station, []) if n.station in obs_feats]
    own = obs_feats.get(station, {})
    if np.isfinite(wind_from_deg if wind_from_deg is not None else np.nan):
        up = [obs_feats[n.station]["dpres_60"] for n in nb
              if features._angle_diff(n.bearing_deg, wind_from_deg) <= half_width_deg]
        up = [v for v in up if np.isfinite(v)]
        if up and np.isfinite(own.get("dpres_60", np.nan)):
            f["lift_dp_upwind_minus_local"] = float(np.mean(up) - own["dpres_60"])
    # surface divergence from the latest usable METAR winds within 150 km (+ the station itself)
    near = [n for n in nb if n.dist_km <= 150.0]
    if len(near) >= 3:
        x, y = _xy(near)
        x, y = np.r_[0.0, x], np.r_[0.0, y]
        spd, drc = [], []
        for s in [station] + [n.station for n in near]:
            a = obs.get(s)
            sp, dr = np.nan, np.nan
            if a is not None:
                hi = np.searchsorted(a.t, pd.Timestamp(issue).value - features.OBS_CUTOFF_MIN * _MIN, "right")
                if hi > 0 and (pd.Timestamp(issue).value - a.t[hi - 1]) <= 90 * _MIN:
                    sp, dr = a.sknt[hi - 1] * 0.514, a.drct[hi - 1]
            spd.append(sp)
            drc.append(dr)
        u, v = _uv(np.array(spd, float), np.array(drc, float))
        ux, _ = _plane(x, y, u)
        _, vy = _plane(x, y, v)
        if np.isfinite(ux) and np.isfinite(vy):
            f["lift_div_obs"] = (ux + vy) * 1e-3 * 1e5          # 1e-5 s^-1 (negative = convergence)
    # frontogenesis proxy from HRRR station points within 250 km (+ the station itself)
    nb_h = [n for n in nbrs.get(station, []) if n.station in hf_all]     # needs HRRR, not METARs
    pts = [station] + [n.station for n in nb_h]
    T = np.array([hf_all.get(s, {}).get("t850_c", np.nan) for s in pts], float)
    ws = np.array([hf_all.get(s, {}).get("wind_0_2km", np.nan) for s in pts], float)
    wd = np.array([hf_all.get(s, {}).get("wdir_0_2km", np.nan) for s in pts], float)
    if len(pts) >= 4:
        x, y = _xy(nb_h)
        x, y = np.r_[0.0, x], np.r_[0.0, y]
        Tx, Ty = _plane(x, y, T)
        u, v = _uv(ws, wd)
        ux, uy = _plane(x, y, u)
        vx, vy = _plane(x, y, v)
        if np.isfinite([Tx, Ty, ux, uy, vx, vy]).all():
            g = np.hypot(Tx, Ty)
            f["lift_gradT850"] = g * 100.0                        # K per 100 km
            if g > 0:
                F = -(Tx * Tx * ux + Tx * Ty * (vx + uy) + Ty * Ty * vy) / g   # K/km * (m/s)/km
                f["lift_fgen850"] = F * 1e-3 * 100.0 * 10800.0      # K per 100 km per 3 h
    return f


# ---------- lagged HRRR ---------------------------------------------------------------
def lagged(points_by_station: dict, station, issue) -> dict:
    f = dict.fromkeys(LAGGED, np.nan)
    pts = points_by_station.get(station) if points_by_station else None
    if not pts:
        return f
    c0 = pd.Timestamp(hrrr.usable_cycle(issue.to_pydatetime()))
    cycles = [c0 - pd.Timedelta(hours=k) for k in range(3)]       # usable and two older
    for k, (lo, hi) in zip((60, 120), SEGMENTS[1:3]):
        target = (issue + pd.Timedelta(minutes=(lo + hi) / 2)).value
        ssp, snow = [], []
        for c in cycles:
            a = pts.get(c)
            if a is None or not len(a["valid"]):
                continue
            ok = np.ones(len(a["valid"]), bool)
            if c == c0:                                             # latency: usable cycle up to f03 only
                ok = (a["valid"] - c0.value) <= MAX_FH_USABLE * 60 * _MIN
            if not ok.any():
                continue
            cand = np.flatnonzero(ok)
            j = int(cand[np.argmin(np.abs(a["valid"][cand] - target))])
            if abs(a["valid"][j] - target) > SEG_TOL_MIN[k] * _MIN:   # no forecast hour near the segment
                continue
            ssp.append(a["ssp"][j])
            cs = a["hrrr_csnow"][j]
            if "hrrr_csnow_n25" in a and np.isfinite(a["hrrr_csnow_n25"][j]):
                cs = max(cs, a["hrrr_csnow_n25"][j]) if np.isfinite(cs) else a["hrrr_csnow_n25"][j]
            snow.append(cs)
        ssp, snow = np.array(ssp, float), np.array(snow, float)
        if np.isfinite(ssp).any():
            f[f"lag_ssp_mean_s{k}"] = float(np.nanmean(ssp))
            f[f"lag_ssp_sd_s{k}"] = float(np.nanstd(ssp)) if np.isfinite(ssp).sum() > 1 else 0.0
        if np.isfinite(snow).any():
            f[f"lag_snow_frac_s{k}"] = float(np.nanmean(snow > 0))
    a = pts.get(c0)
    if a is not None and len(a["valid"]):
        fh = (a["valid"] - c0.value) / (60 * _MIN)
        s1, s3 = a["ssp"][np.isclose(fh, 1)], a["ssp"][np.isclose(fh, 3)]
        if len(s1) and len(s3) and np.isfinite(s1[0]) and np.isfinite(s3[0]):
            f["ssp_trend_f1_f3"] = float(s3[0] - s1[0])
    return f


# ---------- rows -----------------------------------------------------------------------
def rows_for_issue(issue, stations, obs, pts, nbrs) -> list[dict]:
    """New columns for every station at one issue time (inputs prepared as in
    pipeline.build_features: features.prepare_obs and features.index_points)."""
    obs_feats = features.obs_features_at(issue, obs)
    hf_all = {s: features.hrrr_window_features(pts.get(s), issue) for s in stations}
    out = []
    for s in stations:
        hf = hf_all[s]
        wdir, ws = hf.get("wdir_0_2km", np.nan), hf.get("wind_0_2km", np.nan)
        r = {"station": s, "issue": issue}
        r.update(upstream_tt(s, wdir, ws, obs, nbrs, issue))
        r.update(lift(s, wdir, obs_feats, obs, hf_all, nbrs, issue))
        r.update(lagged(pts, s, issue))
        out.append(r)
    return out


def build_rows(rows: pd.DataFrame, stations: pd.DataFrame, obs_by_station: dict, hrrr_points: pd.DataFrame) -> pd.DataFrame:
    """ALL_COLS for the (station, issue) pairs of `rows`, in their order."""
    nbrs = features.neighbors_table(stations)
    pts = features.index_points(hrrr_points)
    obs = features.prepare_obs(obs_by_station)
    r = rows[["station", "issue"]].copy()
    r["station"] = r["station"].astype(str)
    r["issue"] = pd.to_datetime(r["issue"], utc=True)
    st = list(stations["station"])
    parts = []
    for issue, g in r.groupby("issue", sort=True):
        want = set(g["station"])
        parts.extend(x for x in rows_for_issue(issue, st, obs, pts, nbrs) if x["station"] in want)
    new = pd.DataFrame(parts, columns=["station", "issue"] + ALL_COLS)
    out = r.merge(new, on=["station", "issue"], how="left", validate="one_to_one")
    return out[ALL_COLS].reset_index(drop=True)


def path_for(winter: int) -> Path:
    return OUT_DIR / f"features_new_{winter}.parquet"


def build_winter(winter: int, log=print) -> Path:
    from .pipeline import features_path, load_hrrr_points, load_metars
    _guard(winter)
    df = pd.read_parquet(features_path(winter), columns=["station", "issue"])
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    st = st[st["covers_study"]]
    files = sorted(glob.glob(str(config.RAW_HRRR / f"hrrr_w{winter}_*.parquet")))
    log(f"{winter}: {len(df)} rows, {len(files)} HRRR files")
    new = build_rows(df, st, load_metars(st.station, winter), load_hrrr_points(files))
    out = pd.concat([df.reset_index(drop=True), new], axis=1)
    out["newfeatures_version"] = VERSION        # checked by join_new (second review, 2026-12-06)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = path_for(winter)
    out.to_parquet(p, index=False)
    log(f"{winter}: non-missing share {new[NEW_COLS].notna().mean().round(2).to_dict()} -> {p}")
    return p


def join_new(df: pd.DataFrame, winter: int) -> pd.DataFrame:
    """Add ALL_COLS from features_new_<winter> to a frame with the same rows."""
    _guard(winter)
    x = pd.read_parquet(path_for(winter))
    got = x["newfeatures_version"].iloc[0] if "newfeatures_version" in x and len(x) else None
    if got != VERSION:
        raise RuntimeError(f"features_new_{winter} was built by {got or 'an older version'}, not {VERSION}: "
                           f"rebuild it with features-new --winter {winter}")
    same_rows = (x["station"].astype(str).to_numpy() == df["station"].astype(str).to_numpy()).all() and \
        (pd.to_datetime(x["issue"], utc=True).to_numpy() == pd.to_datetime(df["issue"], utc=True).to_numpy()).all()
    if len(x) != len(df) or not same_rows:
        raise RuntimeError(f"features_new_{winter} rows do not line up with the frame")
    attrs = dict(df.attrs)
    df = pd.concat([df.reset_index(drop=True), x[ALL_COLS].reset_index(drop=True)], axis=1)
    df.attrs = {**attrs, "new_version": VERSION}
    return df
