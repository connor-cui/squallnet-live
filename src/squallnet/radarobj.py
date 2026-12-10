# AI-assisted (Claude), 2026-12-10, see ai_log.md
"""Band objects from radar ("ProbSevere for squalls", campaign R10).

Each strong-echo object (connected pixels >= OBJ_DBZ on a 0.02-deg grid) gets
a motion (radar-pattern cross-correlation at its centroid, radarfx.motion_at),
a size, a length and an elongation (second moments), and a growth rate (its
echo area now vs. the area of strong echo in the same, motion-shifted, place
20 min earlier).

For a station, an object "arrives" when any of its pixels, carried along the
object's motion, passes within HIT_KM of the station. A long band moving
broadside hits a station through its nearest pixel, which a centroid track
would miss. The time of the first such pixel is the object's arrival time.
Per station we report the earliest-arriving object within ETA_MAX minutes.

No published snow-squall object product was found in the 2026-12-10 research
(docs/research/reports/Breaking the SquallNet skill plateau.md).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import mrms, radarfx

OBJ_DBZ = 25.0
POOL = 2                      # 0.02 deg cells
MIN_AREA_KM2 = 40.0
MAX_OBJECTS = 80
HIT_KM = 5.0
ETA_MAX = 180.0
NONE_ETA = ETA_MAX + 60.0
KM = radarfx.KM_PER_DEG

COLUMNS = ["obj_eta_min", "obj_area_km2", "obj_length_km", "obj_elong", "obj_max_dbz",
           "obj_growth", "obj_speed_kmh", "obj_n_arriving", "obj_line", "obj_miss_km"]


def _pool_max(d: np.ndarray) -> np.ndarray:
    """Max over POOL x POOL blocks (strided maxima; much faster than a 4-D reshape max)."""
    e = np.nan_to_num(d, nan=-30.0)
    r, c = (e.shape[0] // POOL) * POOL, (e.shape[1] // POOL) * POOL
    m = e[0:r:POOL, 0:c:POOL].copy()
    for a in range(POOL):
        for b in range(POOL):
            if a or b:
                np.maximum(m, e[a:r:POOL, b:c:POOL], out=m)
    return m


def objects(c_now: np.ndarray, c_prev: np.ndarray | None) -> list[dict]:
    """Strong-echo objects of the current frame with their shape and motion."""
    from scipy import ndimage
    lat, lon = mrms.crop_latlon()
    d1, p1 = radarfx.prep(c_now)
    g1 = _pool_max(d1)
    lab, n = ndimage.label(g1 >= OBJ_DBZ)
    if n == 0:
        return []
    cell = mrms.RES * POOL
    rows_lat = lat[0] - cell * (np.arange(g1.shape[0]) + 0.5) + mrms.RES / 2
    sizes = ndimage.sum_labels(np.ones_like(lab), lab, index=np.arange(1, n + 1))
    km2_per_cell = (cell * KM) ** 2 * np.cos(np.radians(43.0))
    keep = np.argsort(-sizes)[:MAX_OBJECTS]
    keep = [k for k in keep if sizes[k] * km2_per_cell >= MIN_AREA_KM2]
    if not keep:
        return []
    d0, p0 = radarfx.prep(c_prev) if c_prev is not None else (None, None)
    g0 = _pool_max(d0) if d0 is not None else None
    slices = ndimage.find_objects(lab)
    out = []
    for k in keep:
        sl = slices[k]
        m = lab[sl] == (k + 1)
        rr, cc = np.nonzero(m)
        rr = rr + sl[0].start; cc = cc + sl[1].start
        plat = rows_lat[rr]
        plon = lon[0] + cell * (cc + 0.5) - mrms.RES / 2
        lat0 = float(plat.mean())
        cosl = np.cos(np.radians(lat0))
        x, y = (plon - plon.mean()) * KM * cosl, (plat - lat0) * KM
        cov = np.cov(np.vstack([x, y])) if len(x) > 2 else np.eye(2)
        ev = np.sort(np.linalg.eigvalsh(cov))[::-1]
        length = 4.0 * np.sqrt(max(ev[0], 1e-6))           # ~ full length of a uniform bar
        elong = float(np.sqrt(max(ev[0], 1e-6) / max(ev[1], 1e-6)))
        u = v = np.nan
        growth = np.nan
        if p0 is not None:
            rc = int(np.clip(round((lat[0] - lat0) / (mrms.RES * radarfx.POOL)), 0, p1.shape[0] - 1))
            ccc = int(np.clip(round((plon.mean() - lon[0]) / (mrms.RES * radarfx.POOL)), 0, p1.shape[1] - 1))
            u, v = radarfx.motion_at(p0, p1, rc, ccc, lat0)
            if np.isfinite(u):
                # area of strong echo 20 min earlier at the motion-shifted footprint
                dr = int(round(v * radarfx.LAG_MIN / (cell * KM)))           # north motion -> earlier = south (row +)
                dc = int(round(-u * radarfx.LAG_MIN / (cell * KM * cosl)))
                r0, c0 = np.clip(rr + dr, 0, g0.shape[0] - 1), np.clip(cc + dc, 0, g0.shape[1] - 1)
                growth = float(np.log2((len(rr) + 1.0) / ((g0[r0, c0] >= OBJ_DBZ).sum() + 1.0)))   # 0 = steady
        out.append({"lat": plat, "lon": plon, "u": u, "v": v, "area": len(rr) * km2_per_cell,
                    "length": length, "elong": elong, "max_dbz": float(g1[rr, cc].max()), "growth": growth})
    return out


def features(c_now: np.ndarray | None, c_prev: np.ndarray | None, stations: pd.DataFrame) -> pd.DataFrame:
    n = len(stations)
    out = {k: np.full(n, np.nan) for k in COLUMNS}
    if c_now is None:
        return pd.DataFrame(out)
    objs = [o for o in objects(c_now, c_prev) if np.isfinite(o["u"])]
    out["obj_eta_min"][:] = NONE_ETA
    out["obj_n_arriving"][:] = 0.0
    slat, slon = stations["lat"].to_numpy(float), stations["lon"].to_numpy(float)
    for i in range(n):
        cosl = np.cos(np.radians(slat[i]))
        best, best_eta, nar, best_miss = None, np.inf, 0, np.inf
        for o in objs:
            rx = (slon[i] - o["lon"]) * KM * cosl                 # km east from pixel to station
            ry = (slat[i] - o["lat"]) * KM
            if np.hypot(rx, ry).min() > 400:
                continue
            sp = np.hypot(o["u"], o["v"])                          # km/min
            if sp < 1e-3:
                along, cross = np.zeros_like(rx), np.hypot(rx, ry)
            else:
                ux, uy = o["u"] / sp, o["v"] / sp
                along = rx * ux + ry * uy
                cross = np.abs(rx * uy - ry * ux)
            hit = (cross <= HIT_KM) & (along >= -HIT_KM)
            if sp < 1e-3:
                eta = 0.0 if hit.any() else np.inf
            else:
                eta = float(np.clip(along[hit], 0, None).min() / sp) if hit.any() else np.inf
            ahead = along >= -HIT_KM
            miss = float(cross[ahead].min()) if ahead.any() else np.inf
            if eta <= ETA_MAX:
                nar += 1
                if eta < best_eta:
                    best, best_eta = o, eta
            if miss < best_miss:
                best_miss = miss
        out["obj_n_arriving"][i] = nar
        out["obj_miss_km"][i] = min(best_miss, 400.0)
        if best is not None:
            out["obj_eta_min"][i] = best_eta
            out["obj_area_km2"][i] = best["area"]
            out["obj_length_km"][i] = best["length"]
            out["obj_elong"][i] = best["elong"]
            out["obj_max_dbz"][i] = best["max_dbz"]
            out["obj_growth"][i] = best["growth"]
            out["obj_speed_kmh"][i] = np.hypot(best["u"], best["v"]) * 60
            out["obj_line"][i] = float(best["elong"] >= 3.0 and best["length"] >= 50.0)
    return pd.DataFrame(out)
