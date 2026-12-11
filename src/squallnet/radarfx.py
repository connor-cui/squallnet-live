# AI-assisted (Claude), 2026-12-10, see ai_log.md
"""Radar features at issue time from two MRMS crops (issue and issue - 20 min).

Mechanism (docs/research/reports/Breaking the SquallNet skill plateau.md):
a squall band is usually on radar upstream before it reaches a station, so
"what echo lies where the motion will carry it from, at each lead" is direct
evidence for 0-90 min. Motion is measured from the radar pattern itself (FFT
cross-correlation of the two frames in a window around each station), not
taken from model wind, because lake-effect bands and fronts move differently
from the steering wind. Direction-free rings are given as well, so a missing
or wrong motion estimate still leaves usable inputs.

Everything here uses only frames stamped before the issue time (mrms.pick).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import mrms

ECHO_DBZ = 10.0          # same echo threshold as the radar label rule (radar.ECHO_DBZ)
STRONG_DBZ = 25.0
LAG_MIN = 20.0
LEADS = (15, 30, 60, 90, 120, 180)
ETA_STEP, ETA_MAX = 5, 180
DISC_KM = 10.0
RINGS = ((0, 25), (25, 50), (50, 100), (100, 200))
POOL = 4                 # coarse cells for motion: 0.04 deg
RADII = (0, 5, 10, 25, 50, 100, 200)   # rings exclude their inner radius (dist > a)
WIN = 40                 # half window in coarse cells (~160 km N-S)
MAX_SHIFT = 10           # coarse cells per LAG_MIN (~44 km / 20 min, ~130 km/h)
KM_PER_DEG = 111.2

COLUMNS = (["radar_stn_max5", "radar_cov10", "radar_cov25", "radar_cov50", "radar_cov100",
            "radar_strong25", "radar_dcov25", "radar_nocover25",
            "radar_u", "radar_v", "radar_speed", "radar_motion_ok", "radar_eta_min"]
           + [f"radar_up{L}_max" for L in LEADS] + [f"radar_up{L}_cov" for L in LEADS]
           + [f"radar_ring{a}_{b}_max" for a, b in RINGS] + [f"radar_ring{a}_{b}_cov" for a, b in RINGS]
           + [f"radar_sec{a}_{b}_max" for a, b in RINGS])


def _pool(d: np.ndarray) -> np.ndarray:
    e = np.clip(np.nan_to_num(d, nan=0.0), 0.0, 55.0)
    r, c = (e.shape[0] // POOL) * POOL, (e.shape[1] // POOL) * POOL
    return e[:r, :c].reshape(r // POOL, POOL, c // POOL, POOL).mean(axis=(1, 3))


def motion_at(p0: np.ndarray, p1: np.ndarray, rc: int, cc: int, lat: float):
    """Displacement p0 -> p1 around coarse cell (rc, cc), in km/min (east, north).
    NaN if too little echo or no clear peak."""
    r0, r1 = max(rc - WIN, 0), min(rc + WIN + 1, p0.shape[0])
    c0, c1 = max(cc - WIN, 0), min(cc + WIN + 1, p0.shape[1])
    a, b = p0[r0:r1, c0:c1], p1[r0:r1, c0:c1]
    if (a > ECHO_DBZ).mean() < 0.02 or (b > ECHO_DBZ).mean() < 0.02:
        return np.nan, np.nan
    a, b = a - a.mean(), b - b.mean()
    sa, sb = np.sqrt((a * a).sum()), np.sqrt((b * b).sum())
    if sa == 0 or sb == 0:
        return np.nan, np.nan
    n0, n1 = a.shape[0] + 2 * MAX_SHIFT, a.shape[1] + 2 * MAX_SHIFT
    F = np.fft.rfft2(a, (n0, n1)).conj() * np.fft.rfft2(b, (n0, n1))
    xc = np.fft.irfft2(F, (n0, n1)) / (sa * sb)
    s = np.arange(-MAX_SHIFT, MAX_SHIFT + 1)
    sub = xc[np.ix_(s % n0, s % n1)]                     # rows: shift dy (+ = south), cols: dx (+ = east)
    i, j = np.unravel_index(np.argmax(sub), sub.shape)
    if sub[i, j] < 0.3 or i in (0, len(s) - 1) or j in (0, len(s) - 1):
        return np.nan, np.nan
    dy_cells, dx_cells = s[i], s[j]
    km_n = -dy_cells * POOL * mrms.RES * KM_PER_DEG
    km_e = dx_cells * POOL * mrms.RES * KM_PER_DEG * np.cos(np.radians(lat))
    return km_e / LAG_MIN, km_n / LAG_MIN


class Grid:
    """Station positions on the crop and reusable distance masks."""

    def __init__(self, stations: pd.DataFrame):
        self.lat, self.lon = mrms.crop_latlon()
        self.st = stations.reset_index(drop=True)
        self.rows = np.rint((self.lat[0] - self.st["lat"].to_numpy(float)) / mrms.RES).astype(int)
        self.cols = np.rint((self.st["lon"].to_numpy(float) - self.lon[0]) / mrms.RES).astype(int)
        R = int(np.ceil(200 / (KM_PER_DEG * mrms.RES))) + 1
        self.R = R
        dy = np.arange(-R, R + 1)[:, None] * mrms.RES * KM_PER_DEG
        self.dy = np.broadcast_to(dy, (2 * R + 1, 2 * R + 1))
        self.dx_deg = np.broadcast_to(np.arange(-R, R + 1)[None, :] * mrms.RES, (2 * R + 1, 2 * R + 1))
        self._dist = {}

    def dist(self, i: int, lat: float) -> np.ndarray:
        return np.hypot(self.dy, self.dx_deg * KM_PER_DEG * np.cos(np.radians(lat))).astype(np.float32)

    def order(self, i: int, lat: float):
        """Window pixels within 200 km of station i, sorted by distance (flat
        indices), and the prefix lengths for each radius in RADII, so that a
        disc is a prefix and a ring a slice. Computed once per station."""
        if i not in self._dist:
            flat = self.dist(i, lat).ravel()
            keep = np.nonzero(flat <= RADII[-1])[0]
            o = keep[np.argsort(flat[keep], kind="stable")]
            ds = flat[o]
            n = {rad: int(np.searchsorted(ds, rad, side="right")) for rad in RADII}
            self._dist[i] = (o.astype(np.int32), n)
        return self._dist[i]

    def window(self, d: np.ndarray, r: int, c: int):
        R = self.R
        pad = np.full((2 * R + 1, 2 * R + 1), np.nan, np.float32)
        r0, r1, c0, c1 = r - R, r + R + 1, c - R, c + R + 1
        rr0, cc0 = max(r0, 0), max(c0, 0)
        rr1, cc1 = min(r1, d.shape[0]), min(c1, d.shape[1])
        if rr1 > rr0 and cc1 > cc0:
            pad[rr0 - r0:rr1 - r0, cc0 - c0:cc1 - c0] = d[rr0:rr1, cc0:cc1]
        return pad


def _disc_stats(d, r, c, lat, radius_km=DISC_KM):
    k = int(np.ceil(radius_km / (KM_PER_DEG * mrms.RES * np.cos(np.radians(lat))))) + 1
    r0, r1, c0, c1 = max(r - k, 0), min(r + k + 1, d.shape[0]), max(c - k, 0), min(c + k + 1, d.shape[1])
    if r1 <= r0 or c1 <= c0:
        return np.nan, np.nan
    w = d[r0:r1, c0:c1]
    yy = (np.arange(r0, r1) - r)[:, None] * mrms.RES * KM_PER_DEG
    xx = (np.arange(c0, c1) - c)[None, :] * mrms.RES * KM_PER_DEG * np.cos(np.radians(lat))
    m = (yy ** 2 + xx ** 2) <= radius_km ** 2
    v = w[m]
    v = v[np.isfinite(v)]
    if v.size == 0:
        return np.nan, np.nan
    return float(v.max()), float((v >= ECHO_DBZ).mean())


_PREP: list = []


def prep(c: np.ndarray):
    """(dBZ field, 0.04-deg pooled field) of a frame, cached for the last 4 frames
    so the station features and the object features decode each frame once."""
    for ref, d, p in _PREP:
        if ref is c:
            return d, p
    d = mrms.to_dbz(c)
    p = _pool(d)
    _PREP.append((c, d, p))
    del _PREP[:-4]
    return d, p


def features(c_now: np.ndarray | None, c_prev: np.ndarray | None, grid: Grid) -> pd.DataFrame:
    """One row per station of grid.st (same order). All NaN if c_now is missing."""
    n = len(grid.st)
    out = {k: np.full(n, np.nan) for k in COLUMNS}
    if c_now is None:
        return pd.DataFrame(out)
    d1, p1 = prep(c_now)
    d0, p0 = prep(c_prev) if c_prev is not None else (None, None)
    for i in range(n):
        r, c, lat = grid.rows[i], grid.cols[i], float(grid.st["lat"].iloc[i])
        o, n_le = grid.order(i, lat)
        vals = grid.window(d1, r, c).ravel()[o]
        fin = np.isfinite(vals)
        cf = np.cumsum(fin)
        ce = np.cumsum(vals >= ECHO_DBZ)
        cs = np.cumsum(vals >= STRONG_DBZ)
        vm = np.where(fin, vals, -np.inf)

        def frac(c, k0, k1):                                  # share of finite pixels in [k0, k1)
            f = (cf[k1 - 1] if k1 else 0) - (cf[k0 - 1] if k0 else 0)
            e = (c[k1 - 1] if k1 else 0) - (c[k0 - 1] if k0 else 0)
            return e / f if f > 0 else np.nan

        def vmax(k0, k1):
            m = vm[k0:k1].max() if k1 > k0 else -np.inf
            return float(m) if np.isfinite(m) else np.nan
        for rad in (10, 25, 50, 100):
            out[f"radar_cov{rad}"][i] = frac(ce, 0, n_le[rad])
        out["radar_stn_max5"][i] = vmax(0, n_le[5])
        out["radar_strong25"][i] = frac(cs, 0, n_le[25])
        out["radar_nocover25"][i] = 1.0 - cf[n_le[25] - 1] / n_le[25]
        if d0 is not None:
            v0 = grid.window(d0, r, c).ravel()[o[:n_le[25]]]
            f0 = np.isfinite(v0)
            if f0.any() and np.isfinite(out["radar_cov25"][i]):
                out["radar_dcov25"][i] = out["radar_cov25"][i] - (v0[f0] >= ECHO_DBZ).mean()
        for a, b in RINGS:
            k0, k1 = n_le[a], n_le[b]
            out[f"radar_ring{a}_{b}_max"][i] = vmax(k0, k1)
            out[f"radar_ring{a}_{b}_cov"][i] = frac(ce, k0, k1)
        # motion and everything that depends on it
        if p0 is None:
            continue
        u, v = motion_at(p0, p1, r // POOL, c // POOL, lat)
        ok = np.isfinite(u)
        out["radar_motion_ok"][i] = float(ok)
        if not ok:
            continue
        out["radar_u"][i], out["radar_v"][i] = u, v
        out["radar_speed"][i] = np.hypot(u, v) * 60.0        # km/h
        cosl = np.cos(np.radians(lat))

        def upstream(L):
            rr = int(round(r + v * L / (KM_PER_DEG * mrms.RES)))           # north motion -> source is south (row +)
            cc = int(round(c - u * L / (KM_PER_DEG * mrms.RES * cosl)))
            return _disc_stats(d1, rr, cc, lat)
        for L in LEADS:
            out[f"radar_up{L}_max"][i], out[f"radar_up{L}_cov"][i] = upstream(L)
        eta = np.nan
        for L in range(0, ETA_MAX + 1, ETA_STEP):
            mx, _ = upstream(L)
            if np.isfinite(mx) and mx >= STRONG_DBZ:
                eta = float(L)
                break
        out["radar_eta_min"][i] = eta if np.isfinite(eta) else float(ETA_MAX + 60)
        # upstream sector: +/-30 deg around the direction the echo comes from
        ang_src = np.degrees(np.arctan2(-u, -v)) % 360                       # bearing of the source (from north)
        W = 2 * grid.R + 1
        dyk = -(o // W - grid.R) * (mrms.RES * KM_PER_DEG)                  # km north of the station
        dxk = (o % W - grid.R) * (mrms.RES * KM_PER_DEG * cosl)              # km east
        bearing = np.degrees(np.arctan2(dxk, dyk)) % 360
        insec = np.abs((bearing - ang_src + 180) % 360 - 180) <= 30
        for a, b in RINGS:
            k0, k1 = n_le[a], n_le[b]
            m = vm[k0:k1][insec[k0:k1]]
            mx = m.max() if m.size else -np.inf
            out[f"radar_sec{a}_{b}_max"][i] = float(mx) if np.isfinite(mx) else np.nan
    return pd.DataFrame(out)


# ---------- per-winter tables (AI-assisted (Claude), 2026-12-10) ----------
VERSION = "radarfx-1+obj-1"


def path_for(winter: int):
    from . import config
    return config.PROCESSED / f"radar_features_{winter}.parquet"


def _frame_for(index: pd.DataFrame, root, target: pd.Timestamp):
    r = index.get(target)
    if r is None or not isinstance(r, str):
        return None
    p = mrms.frame_path(pd.Timestamp(r), root)
    return mrms.load_frame(p) if p.exists() else None


def build_winter(winter: int, log=print, root=None, out_path=None) -> pd.DataFrame:
    """Radar columns for every row of features_<winter> (same order)."""
    from . import config
    from .pipeline import _guard, features_path
    dev = config.SPLITS["train"] + config.SPLITS["calibrate"] + config.SPLITS["g2_check"]
    if winter not in dev:
        raise SystemExit(f"winter {winter} is not a development winter")
    _guard([winter])
    rows = pd.read_parquet(features_path(winter), columns=["station", "issue"])
    rows["issue"] = pd.to_datetime(rows["issue"], utc=True)
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    st = st[st["station"].isin(rows["station"].unique())].reset_index(drop=True)
    grid = Grid(st)
    from . import radarobj
    root = root or mrms.RAW_DIR / f"w{winter}"
    idx = pd.read_csv(root / "index.csv").drop_duplicates("target", keep="last")
    idx = idx[idx["status"] == "ok"]
    ft = pd.to_datetime(idx["file_time"], utc=True)
    tg = pd.to_datetime(idx["target"], utc=True)
    if (ft > tg - pd.Timedelta(minutes=mrms.LATENCY_MIN)).any():
        raise RuntimeError("a radar frame is stamped later than issue - latency")
    index = dict(zip(tg, idx["file_time"]))
    parts = []
    issues = sorted(rows["issue"].unique())
    for k, t in enumerate(issues):
        t = pd.Timestamp(t)
        c1 = _frame_for(index, root, t)
        c0 = _frame_for(index, root, t - pd.Timedelta(minutes=LAG_MIN))
        f = pd.concat([features(c1, c0, grid), radarobj.features(c1, c0, st)], axis=1)
        f.insert(0, "issue", t); f.insert(0, "station", st["station"].to_numpy())
        parts.append(f)
        if k % 200 == 0:
            log(f"radar features {winter}: {k}/{len(issues)}")
    tab = pd.concat(parts, ignore_index=True)
    out = rows.merge(tab, on=["station", "issue"], how="left", validate="one_to_one")
    out["radarfx_version"] = VERSION
    out.to_parquet(out_path or path_for(winter), index=False)
    return out


def join_radar(df: pd.DataFrame, winter: int) -> pd.DataFrame:
    """Add COLUMNS from radar_features_<winter> to a frame with the same rows."""
    x = pd.read_parquet(path_for(winter))
    if x["radarfx_version"].iloc[0] != VERSION:
        raise RuntimeError(f"radar_features_{winter} is from another version; rebuild it")
    same = len(x) == len(df) and (x["station"].astype(str).to_numpy() == df["station"].astype(str).to_numpy()).all() \
        and (pd.to_datetime(x["issue"], utc=True).to_numpy() == pd.to_datetime(df["issue"], utc=True).to_numpy()).all()
    if not same:
        raise RuntimeError(f"radar_features_{winter} rows do not line up with the frame")
    attrs = dict(df.attrs)
    from .radarobj import COLUMNS as OBJ
    df = pd.concat([df.reset_index(drop=True), x[COLUMNS + OBJ].astype(np.float32).reset_index(drop=True)], axis=1)
    df.attrs = {**attrs, "radar_version": VERSION}
    return df
