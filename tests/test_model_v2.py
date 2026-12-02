# AI-assisted (Claude), 2026-12-02, see ai_log.md
import numpy as np
import pytest
import torch

from squallnet import model, model_v2
from squallnet.evaluate import average_precision
from test_model_eval import synth_world

QUIET = dict(log=lambda *_: None)


def test_defaults_reproduce_v1_exactly():
    """With every option off, fit_v2 is model.fit: same seed, same predictions."""
    tr, va = synth_world(3000, seed=0), synth_world(2000, seed=1)
    a = model.fit(tr, va, model.ModelConfig(epochs=3, patience=2, seed=0), **QUIET).predict(va)
    b = model_v2.fit_v2(tr, va, model_v2.ModelConfigV2(epochs=3, patience=2, seed=0), **QUIET).predict(va)
    assert np.allclose(a.to_numpy(), b.to_numpy(), atol=1e-6)


def test_prior_init_matches_event_rate():
    tr = synth_world(6000, seed=2)
    lh = model_v2.prior_log_hazard(tr)
    p1 = 1 - np.exp(-np.exp(lh))
    assert p1 == pytest.approx((tr["tau_min"] <= 60).mean(), rel=1e-6)
    cfg = model_v2.ModelConfigV2(prior_init=True)
    net = model_v2.SquallNetV2(cfg, 4, init_bias=lh)
    assert float(net.bias) == pytest.approx(lh)


def test_seg_scale_starts_as_v1_and_keeps_monotonicity():
    cfg1 = model.ModelConfig(seed=0)
    cfg2 = model_v2.ModelConfigV2(seed=0, seg_scale=True)
    torch.manual_seed(0); n1 = model.SquallNet(cfg1, 6)
    torch.manual_seed(0); n2 = model_v2.SquallNetV2(cfg2, 6)
    xi, xt = torch.randn(50, 4), torch.randn(50, 6)
    assert torch.allclose(n1.log_hazard(xi, xt), n2.log_hazard(xi, xt), atol=1e-5)
    with torch.no_grad():                     # any scales: still monotone in each ingredient
        n2.seg_raw.copy_(torch.tensor([-2.0, 0.0, 1.0, 3.0]))
        for p in n2.g.parameters():
            p.normal_()
    for j, k in enumerate(cfg2.ingredients):
        x = torch.zeros(200, 4); x[:, j] = torch.linspace(-3, 3, 200)
        lh = n2.log_hazard(x, torch.zeros(200, 6))
        d = torch.diff(lh, dim=0) * model.DIRECTION[k]
        assert (d >= -1e-6).all(), k


def test_ap_stopping_and_fixes_learn_signal():
    tr, va, te = synth_world(6000, seed=3), synth_world(4000, seed=4), synth_world(6000, seed=5)
    for cfg in (model_v2.ModelConfigV2(epochs=15, patience=5, pos_weight=1.0, prior_init=True, stop_on="ap"),
                model_v2.ModelConfigV2(epochs=15, patience=5, prior_init=True, seg_scale=True)):
        m = model_v2.fit_v2(tr, va, cfg, **QUIET)
        p = m.predict(te)
        assert (np.diff(p.to_numpy(), axis=1) >= -1e-9).all()        # rises with horizon
        ap = average_precision(p["p_60"], te["y_60"], te["weight"])
        assert ap > 3 * te["y_60"].mean(), ap
        assert 1 <= m.best_epoch <= 15


def test_round2_candidates_run_in_the_harness(monkeypatch):
    from squallnet import challenger
    monkeypatch.setattr(challenger, "CFG_OVERRIDES", {"epochs": 2, "patience": 1})
    tr, va = synth_world(3000, seed=20), synth_world(2000, seed=21)
    for n in challenger.ROUND2:
        p = challenger.CANDIDATES[n](tr, va, 0).predict(va).to_numpy()
        assert p.shape == (len(va), 4) and (np.diff(p, axis=1) >= -1e-9).all(), n
