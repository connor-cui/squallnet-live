# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Thermodynamics and the Snow Squall Parameter (SSP).

SSP (Banacos, Loconto & DeVoir 2014, NWA J. Operational Meteor. 2(12), eq. 1;
checked 2026-11-25, see docs/plan.md section 13):
    SSP = ((RH_0-2km - 60%) / 15%) * ((4 K - dthetae_0-2km) / 4 K) * (U_0-2km / 9 m/s)
dthetae = theta_e(2 km AGL) - theta_e(surface). SSP = 0 if either of the first
two factors is negative, or if the 2 m wet-bulb temperature exceeds 1 degC.

Formulas: saturation vapour pressure and theta_e from Bolton (1980, MWR 108,
1046-1053), eqs. 10, 15, 43. Cross-check a few values against MetPy or the
SPC mesoanalysis before reporting results (Connor).
"""
from __future__ import annotations

import numpy as np

KELVIN = 273.15


def sat_vapor_pressure_hpa(t_c):
    """Bolton (1980) eq. 10, over water."""
    t_c = np.asarray(t_c, dtype=float)
    return 6.112 * np.exp(17.67 * t_c / (t_c + 243.5))


def rh_percent(t_c, td_c):
    return 100.0 * sat_vapor_pressure_hpa(td_c) / sat_vapor_pressure_hpa(t_c)


def theta_e_k(p_hpa, t_c, td_c):
    """Equivalent potential temperature, Bolton (1980) eqs. 15 and 43."""
    p = np.asarray(p_hpa, dtype=float)
    tk = np.asarray(t_c, dtype=float) + KELVIN
    tdk = np.asarray(td_c, dtype=float) + KELVIN
    e = sat_vapor_pressure_hpa(td_c)
    r = 622.0 * e / (p - e)                      # mixing ratio, g/kg
    tl = 1.0 / (1.0 / (tdk - 56.0) + np.log(tk / tdk) / 800.0) + 56.0
    theta = tk * (1000.0 / p) ** (0.2854 * (1 - 0.00028 * r))
    return theta * np.exp((3.376 / tl - 0.00254) * r * (1 + 0.00081 * r))


def wet_bulb_c(p_hpa, t_c, td_c, iters: int = 40):
    """Psychrometric wet-bulb temperature by bisection:
    e_s(Tw) - gamma * p * (T - Tw) = e, gamma = 6.6e-4 (1 + 1.15e-3 Tw)."""
    p = np.asarray(p_hpa, dtype=float)
    t = np.asarray(t_c, dtype=float)
    e = sat_vapor_pressure_hpa(td_c)
    lo = np.asarray(td_c, dtype=float) - 0.5
    hi = t + 0.5
    for _ in range(iters):
        mid = (lo + hi) / 2
        f = sat_vapor_pressure_hpa(mid) - 6.6e-4 * (1 + 1.15e-3 * mid) * p * (t - mid) - e
        lo = np.where(f < 0, mid, lo)
        hi = np.where(f >= 0, mid, hi)
    return (lo + hi) / 2


def layer_mean(z_agl, values, top_m: float = 2000.0) -> float:
    """Height-weighted mean of a profile over [0, top] m AGL (trapezoid),
    linearly interpolating the value at `top`. Levels below ground (z < 0)
    are dropped. Needs a level at or above `top`."""
    z = np.asarray(z_agl, dtype=float)
    v = np.asarray(values, dtype=float)
    ok = ~(np.isnan(z) | np.isnan(v)) & (z >= 0)
    z, v = z[ok], v[ok]
    order = np.argsort(z)
    z, v = z[order], v[order]
    if len(z) < 2 or z[-1] < top_m:
        return np.nan
    vt = np.interp(top_m, z, v)
    keep = z < top_m
    zz = np.append(z[keep], top_m)
    vv = np.append(v[keep], vt)
    return float(np.trapezoid(vv, zz) / (zz[-1] - zz[0]))


def value_at(z_agl, values, z_target: float) -> float:
    z = np.asarray(z_agl, dtype=float)
    v = np.asarray(values, dtype=float)
    ok = ~(np.isnan(z) | np.isnan(v))
    if ok.sum() < 2:
        return np.nan
    o = np.argsort(z[ok])
    zz, vv = z[ok][o], v[ok][o]
    if z_target < zz[0] or z_target > zz[-1]:
        return np.nan
    return float(np.interp(z_target, zz, vv))


def ssp_ingredients(z_agl, p_hpa, t_c, td_c, u, v, sfc_p_hpa, t2_c, td2_c) -> dict:
    """The three SSP ingredients and the 2 m wet-bulb for one point.

    z_agl, p, t, td, u, v: profile including the surface level (z = 0, using
    2 m T/Td and 10 m wind) and the pressure levels above ground.
    """
    rh = rh_percent(t_c, td_c)
    the = theta_e_k(p_hpa, t_c, td_c)
    spd = np.hypot(u, v)
    rh_mean = layer_mean(z_agl, rh)
    wind_mean = layer_mean(z_agl, spd)
    dthe = value_at(z_agl, the, 2000.0) - float(theta_e_k(sfc_p_hpa, t2_c, td2_c))
    tw2 = float(wet_bulb_c(sfc_p_hpa, t2_c, td2_c))
    return {"rh_0_2km": rh_mean, "dthetae_0_2km": dthe, "wind_0_2km": wind_mean, "tw2_c": tw2}


def ssp(rh_0_2km, dthetae_0_2km, wind_0_2km, tw2_c):
    """Snow Squall Parameter (vectorized). NaN inputs give NaN."""
    rh = np.asarray(rh_0_2km, dtype=float)
    dth = np.asarray(dthetae_0_2km, dtype=float)
    w = np.asarray(wind_0_2km, dtype=float)
    tw = np.asarray(tw2_c, dtype=float)
    f1 = (rh - 60.0) / 15.0
    f2 = (4.0 - dth) / 4.0
    f3 = w / 9.0
    out = f1 * f2 * f3
    out = np.where((f1 < 0) | (f2 < 0) | (tw > 1.0), 0.0, out)
    nan = np.isnan(rh) | np.isnan(dth) | np.isnan(w) | np.isnan(tw)
    return np.where(nan, np.nan, out)
