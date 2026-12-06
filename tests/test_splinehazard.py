# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""Spline hazard on made-up data: basis properties, SSP-factor start,
monotone curves for any weights, and that it learns a planted hazard."""
import numpy as np
import pytest
import torch

from squallnet import splinehazard as sh
from squallnet.evaluate import average_precision
from test_model_eval import synth_world


def test_ispline_basis_is_monotone_and_bounded():
    k = sh.make_knots(np.random.default_rng(0).normal(size=1000), 6)
    x = np.linspace(-4, 4, 500)
    B = sh.ispline_basis(x, k)
    assert B.shape == (500, 6)
    assert (np.diff(B, axis=0) >= -1e-12).all()
    assert B.min() >= 0 and B.max() <= 1 + 1e-12
    assert np.allclose(B[0], 0) and np.allclose(B[-1], 1)


def test_knots_strictly_increase_for_discrete_inputs():
    k = sh.make_knots(np.r_[np.zeros(900), np.ones(100)], 8)
    assert (np.diff(k) > 0).all()


def test_ssp_start_matches_the_ssp_factors():
    tr = synth_world(4000, seed=0)
    cfg = sh.SplineConfig(init="ssp")
    med = {k: float(tr[k].median()) for k in cfg.ingredients}
    knots = {k: sh.make_knots(tr[k], cfg.n_basis) for k in cfg.ingredients}
    th = sh.initial_theta(tr, cfg, knots, med)
    xg = np.linspace(knots["rh_0_2km"][0], knots["rh_0_2km"][-1], 200)
    g = sh.ispline_basis(xg, knots["rh_0_2km"]) @ torch.nn.functional.softplus(torch.tensor(th["rh_0_2km"])).numpy()
    t = sh.ssp_log_factor("rh_0_2km", xg)
    assert np.corrcoef(g, t)[0, 1] > 0.97                    # starts at the published RH factor


def test_fit_is_monotone_learns_and_both_starts_run():
    tr, va, te = synth_world(6000, seed=0), synth_world(3000, seed=1), synth_world(6000, seed=2)
    for init in ("ssp", "flat"):
        m = sh.fit_spline(tr, va, sh.SplineConfig(init=init, epochs=40, patience=8, pos_weight=1.0), log=lambda *_: None)
        p = m.predict(te)
        assert (np.diff(p.to_numpy(), axis=1) >= -1e-9).all()
        for k in m.cfg.ingredients:
            c = m.curve(k)
            d = np.diff(c["log_factor"].to_numpy())
            assert (d >= -1e-9).all() if sh.DIRECTION[k] > 0 else (d <= 1e-9).all()
            assert 0 <= m.effective_basis(k) <= m.cfg.n_basis
        ap = average_precision(p["p_60"].to_numpy(), te["y_60"].to_numpy(bool), te["weight"].to_numpy())
        assert ap > 2 * te["y_60"].mean()                     # better than no skill on the planted world


def test_bad_init_refused():
    tr = synth_world(500, seed=0)
    with pytest.raises(ValueError):
        sh.fit_spline(tr, tr, sh.SplineConfig(init="other", epochs=1))


def test_decreasing_trigger_structure():
    tr, va = synth_world(4000, seed=0), synth_world(2000, seed=1)
    m = sh.fit_spline(tr, va, sh.SplineConfig(trigger_structure="decreasing", epochs=6, patience=3, pos_weight=1.0),
                      log=lambda *_: None)
    s = m.net.segment_weights().detach().numpy()
    assert (np.diff(s) <= 1e-7).all() and (s >= 0).all()
    assert m.predict(va).notna().all().all()
    with pytest.raises(ValueError):
        sh.fit_spline(tr, va, sh.SplineConfig(trigger_structure="other", epochs=1), log=lambda *_: None)
