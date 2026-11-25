# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Thermodynamics and SSP on made-up profiles (physical properties, not data)."""
import numpy as np
import pytest

from squallnet import thermo


def test_saturation_vapor_pressure_known_points():
    assert thermo.sat_vapor_pressure_hpa(0.0) == pytest.approx(6.112)
    assert thermo.sat_vapor_pressure_hpa(20.0) == pytest.approx(23.37, abs=0.05)


def test_rh_saturated_and_dry():
    assert thermo.rh_percent(-5.0, -5.0) == pytest.approx(100.0)
    assert thermo.rh_percent(10.0, -10.0) < 25


def test_theta_e_dry_limit_is_theta():
    # Very dry air: theta_e ~ theta; at 1000 hPa theta = T
    assert thermo.theta_e_k(1000.0, 0.0, -80.0) == pytest.approx(273.15, abs=0.1)
    assert thermo.theta_e_k(850.0, -5.0, -80.0) == pytest.approx(268.15 * (1000 / 850) ** 0.2854, abs=0.1)


def test_theta_e_increases_with_moisture_and_is_plausible():
    a = thermo.theta_e_k(1000.0, 20.0, 10.0)
    b = thermo.theta_e_k(1000.0, 20.0, 15.0)
    assert 310 < a < b < 335


def test_wet_bulb_between_dewpoint_and_temperature():
    tw = float(thermo.wet_bulb_c(1000.0, 10.0, 0.0))
    assert 0.0 < tw < 10.0
    assert float(thermo.wet_bulb_c(1000.0, 5.0, 5.0)) == pytest.approx(5.0, abs=0.01)
    # psychrometric balance holds at the solution
    e = thermo.sat_vapor_pressure_hpa(0.0)
    lhs = thermo.sat_vapor_pressure_hpa(tw) - 6.6e-4 * (1 + 1.15e-3 * tw) * 1000 * (10 - tw)
    assert lhs == pytest.approx(e, abs=1e-3)


def test_layer_mean_linear_profile():
    # value = z/1000 on 0..3000 m: mean over 0..2000 is 1.0
    z = np.array([0, 500, 1500, 3000.0])
    assert thermo.layer_mean(z, z / 1000) == pytest.approx(1.0)
    assert np.isnan(thermo.layer_mean(np.array([0, 1000.0]), np.array([1, 2.0])))  # no level above 2 km
    assert thermo.layer_mean(np.array([-100, 0, 3000.0]), np.array([99, 0, 3.0])) == pytest.approx(1.0)


def test_ssp_factors_and_zeroing():
    assert thermo.ssp(75, 0, 9, -2) == pytest.approx(1.0)        # each factor = 1
    assert thermo.ssp(90, -4, 18, -2) == pytest.approx(2 * 2 * 2)
    assert thermo.ssp(55, -4, 18, -2) == 0                         # RH < 60
    assert thermo.ssp(90, 5, 18, -2) == 0                          # stable: dthetae > 4 K
    assert thermo.ssp(90, -4, 18, 1.5) == 0                        # wet-bulb > 1 C
    assert np.isnan(thermo.ssp(np.nan, 0, 9, -2))


def test_ssp_ingredients_on_unstable_moist_profile():
    z = np.array([0, 300, 1000, 1700, 3000.0])
    p = np.array([1000, 965, 890, 820, 700.0])
    t = np.array([-2, -4.5, -10, -15.5, -24.0])                    # steep lapse rate
    td = t - 1.0
    u = np.array([5, 10, 13, 15, 18.0]); v = np.zeros(5)
    ing = thermo.ssp_ingredients(z, p, t, td, u, v, 1000.0, -2.0, -3.0)
    assert ing["rh_0_2km"] > 90
    assert ing["dthetae_0_2km"] < 0                                 # theta_e falls with height
    assert 9 < ing["wind_0_2km"] < 16
    assert ing["tw2_c"] < 0
    assert thermo.ssp(**ing) > 1.0
