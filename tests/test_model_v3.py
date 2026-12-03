# AI-assisted (Claude), 2026-12-02, see ai_log.md
import numpy as np
import pandas as pd
import torch

from squallnet import features_x as fx, model_v3 as m3
from squallnet.evaluate import average_precision
from squallnet.features import INGREDIENTS
from test_model_eval import synth_world


def xworld(n, seed, days=60):
    d = synth_world(n, seed=seed, days=days)
    rng = np.random.default_rng(seed + 100)
    for c in fx.lead_columns() + fx.REGIME_COLS + m3.HRRR_CONTEXT:
        base = c.split("_f")[0]
        d[c] = (d[base] if base in d else 0.0) + rng.normal(0, 0.3, len(d))
    d["winter"] = 2020 + (np.arange(len(d)) % 3)
    return d


def test_direction_map():
    assert m3._direction("tw2_c_f3") == -1 and m3._direction("instability_f4") == 1
    assert m3._direction("reg_frac_csnow") == 0 and m3._direction("hrrr_refc_dbz_f2") == 0


def test_v3_learns_and_is_monotone_per_segment():
    tr, va, te = xworld(6000, 1), xworld(4000, 2), xworld(6000, 3)
    m = m3.fit_v3(tr, va, m3.ConfigV3(epochs=25, patience=6, batch_size=512), log=lambda *_: None)
    p = m.predict(te)
    assert (np.diff(p.to_numpy(), axis=1) >= -1e-9).all()
    assert average_precision(p["p_60"], te["y_60"], te["weight"]) > 3 * te["y_60"].mean()
    # each ingredient's effect has its physics direction in every segment, whatever the scales
    with torch.no_grad():
        m.net.raw_scale.copy_(torch.randn_like(m.net.raw_scale) * 2)
    xi, xt = m.tensors(te.iloc[:200])
    for j, k in enumerate(INGREDIENTS):
        lo, hi = xi.clone(), xi.clone()
        hi[:, j, :] += 0.5
        d = (m.net.log_hazard(hi, xt) - m.net.log_hazard(lo, xt)) * m3.DIRECTION[k]
        assert (d >= -1e-6).all(), k


def test_seg_inputs_use_lead_hours():
    d = xworld(50, 4)
    from squallnet.model import Standardizer
    std = Standardizer().fit(d, list(INGREDIENTS))
    x = m3._seg_inputs(d, std)
    j = INGREDIENTS.index("rh_0_2km")
    exp = (d["rh_0_2km_f4"] - std.mean["rh_0_2km"]) / std.std["rh_0_2km"]
    assert np.allclose(x[:, j, 3], exp.to_numpy(), atol=1e-5)          # segment 120-180 uses f04
    assert np.allclose(x[:, j, 0], x[:, j, 1])                          # 0-30 and 30-60 share f02


def test_gbmx_and_aux_run():
    tr, va = xworld(5000, 5, days=90), xworld(3000, 6)
    g = m3.GBMX(seed=0, monotone=True).fit(tr, va)
    p = g.predict(va).to_numpy()
    assert (np.diff(p, axis=1) >= -1e-9).all()
    # tiny catalogue: every strict onset plus some extra "non-strict" ones
    fin = np.isfinite(tr["tau_min"]).to_numpy()
    on = pd.to_datetime(tr["issue"], utc=True)[fin] + pd.to_timedelta(tr["tau_min"][fin], unit="m")
    ev = tr.loc[fin, ["station"]].assign(onset=on.to_numpy(), strict=True)
    a = m3.AuxGBMX(seed=0, catalog=ev.reset_index(drop=True)).fit(tr, va)
    q = a.predict(va).to_numpy()
    assert q.shape == (len(va), 4) and (np.diff(q, axis=1) >= -1e-9).all() and np.isfinite(q).all()
