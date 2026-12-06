# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""Hybrids on made-up data: the SSP prior, the physics-offset GBM (both offset
sources), stacks, and the online day-context features (no look-ahead)."""
import numpy as np
import pandas as pd
import pytest

from squallnet import hybrid, model, thermo
from squallnet.features import INGREDIENTS
from test_model_eval import synth_world


def _fast_v1(tr, va, s):
    return model.fit(tr, va, model.ModelConfig(epochs=3, patience=2, pos_weight=1.0, seed=s), log=lambda *_: None)


def _world(n=3000, seed=0, winters=(2020, 2021, 2022)):
    parts = []
    for i, w in enumerate(winters):
        d = synth_world(n, seed=seed + i)
        d["winter"] = w
        parts.append(d)
    return pd.concat(parts, ignore_index=True)


def test_ssp_prior_slopes_nonnegative_and_mean_matches_rate():
    tr = _world()
    pr = hybrid.SSPPrior().fit(tr)
    for h, b in pr.coef.items():
        assert b[1] >= 0 and b[2] >= 0
        p = hybrid.expit(pr.logit(tr, h))
        assert np.average(p, weights=tr.weight) == pytest.approx(np.average(tr[f"y_{h}"], weights=tr.weight), rel=2e-2)


def test_physics_offset_gbm_both_offsets_and_no_ingredients_in_boosting():
    tr, va, te = _world(seed=0), synth_world(3000, seed=10).assign(winter=2023), synth_world(3000, seed=20).assign(winter=2024)
    for off in ("ssp", "v1"):
        m = hybrid.PhysicsOffsetGBM(seed=0, offset=off, v1_fit=_fast_v1).fit(tr, va)
        p = m.predict(te)
        assert list(p.columns) == ["p_30", "p_60", "p_120", "p_180"]
        assert (np.diff(p.to_numpy(), axis=1) >= -1e-12).all() and p.notna().all().all()
        assert not set(m.models[60].feature_name_) & set(INGREDIENTS)
    with pytest.raises(ValueError):
        hybrid.PhysicsOffsetGBM(features=["instability", "dpres_60"])


def test_v1_offset_is_cross_fitted_by_winter():
    tr, va = _world(seed=0), synth_world(2000, seed=9).assign(winter=2023)
    seen = []

    def spy(t, v, s):
        seen.append(sorted(t["winter"].unique()))
        return _fast_v1(t, v, s)
    m = hybrid.PhysicsOffsetGBM(offset="v1", v1_fit=spy)
    m._offsets_train(tr, va)
    assert seen[:3] == [[2021, 2022], [2020, 2022], [2020, 2021]]    # each winter scored by a model not trained on it
    assert seen[3] == [2020, 2021, 2022]                             # then the model for new rows


def test_stacks():
    rng = np.random.default_rng(0)
    n = 20000
    y = (rng.random(n) < 0.01).astype(float)
    w = np.ones(n)
    z1 = rng.normal(-5, 1, n) + 2.0 * y
    z2 = rng.normal(-5, 1, n) + 1.0 * y
    Z = np.column_stack([z1, z2])
    for kind in hybrid.STACK_KINDS:
        prm = hybrid.fit_stack(Z, y, w, kind)
        p = hybrid.apply_stack(prm, Z)
        assert np.average(p, weights=w) == pytest.approx(y.mean(), rel=0.05)
    pool = hybrid.fit_stack(Z, y, w, "logit_pool")
    assert pool["w"] > 0.5                                           # the stronger member gets more weight
    st = hybrid.fit_stack(Z, y, w, "logistic_stack")
    assert st["beta"][1] > st["beta"][2] >= 0
    st_m = hybrid.fit_stack(Z, y, w, "logistic_stack", meta_valid=rng.normal(0, 1, (n, 2)))
    assert len(st_m["beta"]) == 5


def test_day_context_uses_only_earlier_issues_and_needs_leak_free_frames():
    t = pd.date_range("2022-01-15 00:20", periods=10, freq="h", tz="UTC")
    df = pd.DataFrame({"issue": np.repeat(t, 2), "station": ["A", "B"] * 10,
                       "reg_frac_obs_snow_lowvis": np.repeat(np.arange(10) / 10, 2), "reg_frac_csnow": 0.5})
    with pytest.raises(ValueError):
        hybrid.day_context(df)
    df.attrs["x_version"] = "regime-unfiltered-v1"
    m = hybrid.day_context(df, hours=3)
    assert m[0, 0] == 0.0 and m[1, 0] == 0.0                        # first issue: nothing earlier
    assert m[2, 0] == pytest.approx(0.0)                             # 01:20 sees only 00:20 (value 0)
    assert m[8, 0] == pytest.approx((0.1 + 0.2 + 0.3) / 3)           # 04:20 sees 01:20, 02:20, 03:20, not itself
    df2 = df.copy()
    df2.attrs = dict(df.attrs)
    df2.loc[df2.issue == t[4], "reg_frac_obs_snow_lowvis"] = 99.0    # change the present: earlier features unchanged
    m2 = hybrid.day_context(df2, hours=3)
    assert np.allclose(m2[:10, :2], m[:10, :2])


def test_stack_oof_end_to_end_from_a_temporary_cache(tmp_path, monkeypatch):
    from squallnet import challenger
    from test_challenger import _frames
    monkeypatch.setattr(challenger, "CACHE", tmp_path / "cache")
    fr = _frames(1500)
    for n in ("lgbm_default", "hyb_offset_ssp"):
        challenger.oof_predictions(n, fr, (0,), log=lambda *_: None)          # writes the temporary cache
    raw = {n: hybrid.cached_fold_raw(n, fr) for n in ("lgbm_default", "hyb_offset_ssp")}
    oof, params = hybrid.stack_oof(raw, fr, "logistic_stack")
    assert len(oof) == sum(len(d) for d in fr.values())                       # every held-out row once
    assert len(params) == len(challenger.DEV_WINTERS)
    assert oof[["p30", "p60", "p120", "p180"]].notna().all().all()
    with pytest.raises(SystemExit):
        hybrid.cached_fold_raw("hyb_offset_v1", fr)                            # not cached: refuses, never trains
