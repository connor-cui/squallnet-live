# AI-assisted (Claude), 2026-11-30, see ai_log.md
"""Stage 2 check of the SSP baseline (docs/stages.md, Stage 2: "the SSP computed
from HRRR fields, checked against the formula in Banacos et al. 2014 and
against a known case such as 2022-03-28").

Two parts, both on real HRRR point files from the training winters (never the
holdout):

1. Formula check: theta-e, RH and the 2 m wet-bulb from `thermo` against
   MetPy (an independent implementation) on the real 2022-03-28 profiles.
2. Known case: the SSP and its ingredients in the hour before each strict
   onset on 2022-03-28, and how often SSP >= 1 there compared with random
   station-hours on the sampled non-event days of the same winter.

This checks the baseline's computation; it is not a skill score and is not
used to choose anything in the model.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import config, hrrr, thermo

CASE_DAY = pd.Timestamp("2022-03-28", tz="UTC")
CASE_WINTER = 2021


def _files(cycles, fh: int = 1):
    out = []
    for c in cycles:
        p = config.RAW_HRRR / f"hrrr_w{CASE_WINTER}_{c:%Y%m%d%H}_f{fh:02d}.parquet"
        if p.exists():
            out.append(p)
    return out


def _load(paths) -> pd.DataFrame:
    raw = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    for c in ("cycle", "valid"):
        raw[c] = pd.to_datetime(raw[c], utc=True)
    ing = hrrr.ingredients_frame(raw)
    ing["ssp"] = thermo.ssp(ing["rh_0_2km"], ing["dthetae_0_2km"], ing["wind_0_2km"], ing["tw2_c"])
    return raw, pd.concat([raw[["station", "cycle", "fh", "valid"]], ing], axis=1)


def metpy_check(raw: pd.DataFrame) -> dict:
    """Largest absolute differences between thermo.py and MetPy on real profiles."""
    import metpy.calc as mc
    from metpy.units import units
    out = {}
    levels = [("2 m", raw["PRES:surface"] / 100.0, raw["TMP:2 m above ground"] - 273.15,
               raw["DPT:2 m above ground"] - 273.15)]
    for p in (925, 850, 700):
        if f"TMP:{p} mb" in raw:
            levels.append((f"{p} mb", pd.Series(float(p), index=raw.index), raw[f"TMP:{p} mb"] - 273.15,
                           raw[f"DPT:{p} mb"] - 273.15))
    for name, p, t, td in levels:
        ok = ~(p.isna() | t.isna() | td.isna()) & (td <= t)
        p, t, td = p[ok].to_numpy(), t[ok].to_numpy(), td[ok].to_numpy()
        the_ours = thermo.theta_e_k(p, t, td)
        the_mp = mc.equivalent_potential_temperature(p * units.hPa, t * units.degC, td * units.degC).m
        rh_ours = thermo.rh_percent(t, td)
        rh_mp = 100 * mc.relative_humidity_from_dewpoint(t * units.degC, td * units.degC).m
        out[name] = {"n": int(len(p)),
                     "theta_e_max_abs_diff_K": float(np.max(np.abs(the_ours - the_mp))),
                     "theta_e_mean_diff_K": float(np.mean(the_ours - the_mp)),
                     "rh_max_abs_diff_pct": float(np.max(np.abs(rh_ours - rh_mp)))}
        if name == "2 m":   # MetPy's wet bulb is slow (iterative): a 300-point sample
            idx = np.linspace(0, len(p) - 1, min(300, len(p))).astype(int)
            tw_ours = thermo.wet_bulb_c(p[idx], t[idx], td[idx])
            tw_mp = mc.wet_bulb_temperature(p[idx] * units.hPa, t[idx] * units.degC, td[idx] * units.degC).m
            out[name]["wet_bulb_n"] = int(len(idx))
            out[name]["wet_bulb_max_abs_diff_C"] = float(np.max(np.abs(tw_ours - tw_mp)))
    return out


def known_case(ing: pd.DataFrame, catalog: pd.DataFrame) -> list[dict]:
    """SSP at each strict onset's station, valid at the top of the hour before onset."""
    on = catalog[catalog["strict"].astype(bool)].copy()
    on["onset"] = pd.to_datetime(on["onset"], utc=True)
    on = on[(on["onset"] >= CASE_DAY) & (on["onset"] < CASE_DAY + pd.Timedelta("1D"))]
    rows = []
    for s, t in zip(on["station"], on["onset"]):
        hr = t.floor("h")
        g = ing[(ing["station"] == s) & (ing["valid"].isin([hr - pd.Timedelta("1h"), hr]))]
        for r in g.sort_values("valid").itertuples(index=False):
            rows.append({"station": s, "onset": str(t), "valid": str(r.valid), "ssp": round(float(r.ssp), 2),
                         "rh_0_2km": round(float(r.rh_0_2km), 1), "dthetae_0_2km": round(float(r.dthetae_0_2km), 2),
                         "wind_0_2km": round(float(r.wind_0_2km), 1), "tw2_c": round(float(r.tw2_c), 2)})
    return rows


def run(n_random_days: int = 12, seed: int = 0) -> dict:
    cat = pd.read_parquet(config.PROCESSED / "catalog_final.parquet")
    cycles = pd.date_range(CASE_DAY - pd.Timedelta("1h"), CASE_DAY + pd.Timedelta("22h"), freq="h")
    raw, ing = _load(_files(cycles))
    res = {"case_day": str(CASE_DAY.date()), "hrrr_fh": 1, "case_rows": int(len(ing)),
           "metpy_check": metpy_check(raw), "onsets": known_case(ing, cat)}
    # case-day afternoon (12-20 UTC valid): share of station-hours with SSP >= 1
    day = ing[(ing["valid"] >= CASE_DAY + pd.Timedelta("12h")) & (ing["valid"] <= CASE_DAY + pd.Timedelta("20h"))]
    res["case_day_12_20z_frac_ssp_ge_1"] = float((day["ssp"] >= 1).mean())
    # comparison: random (non-event) sampled days of the same winter
    days = pd.read_csv(config.PROCESSED / "day_sample.csv", parse_dates=["day"])
    rnd = days[(days["winter"] == CASE_WINTER) & (days["stratum"] == "random")]
    pick = rnd.sample(min(n_random_days, len(rnd)), random_state=seed)["day"]
    cyc = [d + pd.Timedelta(hours=h) for d in pick for h in range(0, 24, 3)]
    _, ri = _load(_files(cyc))
    res["random_days"] = [str(pd.Timestamp(d).date()) for d in sorted(pick)]
    res["random_station_hours"] = int(ri["ssp"].notna().sum())
    res["random_frac_ssp_ge_1"] = float((ri["ssp"] >= 1).mean())
    pre = [o["ssp"] for o in res["onsets"]]
    res["onset_frac_ssp_ge_1"] = float(np.mean(np.array(pre) >= 1)) if pre else None
    out = config.RESULTS / "tables" / "ssp_known_case_20220328.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1))
    res["written"] = str(out)
    return res
