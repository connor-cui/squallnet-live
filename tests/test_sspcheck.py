# AI-assisted (Claude), 2026-11-30, see ai_log.md
"""The SSP check: thermo.py agrees with MetPy on made-up profiles, and the
known-case table picks the two hours before each strict onset."""
import numpy as np
import pandas as pd
import pytest

from squallnet import sspcheck, thermo

pytest.importorskip("metpy")


def _raw(n=40, seed=1):
    rng = np.random.default_rng(seed)
    t2 = rng.uniform(-20, 5, n)
    raw = {"PRES:surface": rng.uniform(950e2, 1020e2, n),
           "TMP:2 m above ground": t2 + 273.15,
           "DPT:2 m above ground": t2 - rng.uniform(0, 8, n) + 273.15}
    for p, dt in ((925, -4), (850, -8), (700, -16)):
        t = t2 + dt
        raw[f"TMP:{p} mb"] = t + 273.15
        raw[f"DPT:{p} mb"] = t - rng.uniform(0, 10, n) + 273.15
    return pd.DataFrame(raw)


def test_thermo_matches_metpy_on_made_up_profiles():
    r = sspcheck.metpy_check(_raw())
    for lev, v in r.items():
        assert v["theta_e_max_abs_diff_K"] < 0.2, lev
        assert v["rh_max_abs_diff_pct"] < 0.5, lev
    assert r["2 m"]["wet_bulb_max_abs_diff_C"] < 0.5


def test_known_case_uses_the_two_hours_before_each_strict_onset():
    day = sspcheck.CASE_DAY
    valid = [day + pd.Timedelta(hours=h) for h in range(10, 16)]
    ing = pd.DataFrame({"station": "AAA", "valid": valid, "rh_0_2km": 80.0, "dthetae_0_2km": 0.0,
                        "wind_0_2km": 9.0, "tw2_c": -5.0})
    ing["ssp"] = thermo.ssp(ing.rh_0_2km, ing.dthetae_0_2km, ing.wind_0_2km, ing.tw2_c)
    cat = pd.DataFrame({"station": ["AAA", "AAA"], "strict": [True, False],
                        "onset": [day + pd.Timedelta("13h20min"), day + pd.Timedelta("11h05min")]})
    rows = sspcheck.known_case(ing, cat)
    assert [r["valid"][11:16] for r in rows] == ["12:00", "13:00"]      # strict onset only
    assert all(abs(r["ssp"] - (20 / 15)) < 0.01 for r in rows)          # (80-60)/15 * 1 * 1
