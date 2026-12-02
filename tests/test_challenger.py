# AI-assisted (Claude), 2026-12-02, see ai_log.md
"""Challenger harness: folds, the holdout guard, and the comparison on a
made-up world (no real data, no cache written)."""
import numpy as np
import pytest

from squallnet import challenger, config, model
from test_model_eval import synth_world


def _frames(n=2500):
    fr = {}
    for i, w in enumerate(challenger.DEV_WINTERS):
        d = synth_world(n, seed=40 + i)
        d["winter"] = w
        d["issue"] = d["issue"] + np.timedelta64(365 * (w - 2021), "D")   # distinct days per winter
        fr[w] = d
    return fr


def test_fold_plan_is_leave_one_winter_out():
    plan = challenger.fold_plan()
    assert [f["test"] for f in plan] == challenger.DEV_WINTERS
    for f in plan:
        used = [f["test"], f["valid"]] + f["train"]
        assert sorted(used) == sorted(challenger.DEV_WINTERS)          # each winter exactly once
        assert len(set(used)) == len(used)
    assert plan[-1]["valid"] == challenger.DEV_WINTERS[-2]
    assert not set(config.SPLITS["holdout"]) & set(challenger.DEV_WINTERS)


def test_holdout_and_live_are_refused():
    with pytest.raises(SystemExit):
        challenger._guard(config.SPLITS["holdout"])
    with pytest.raises(SystemExit):
        challenger.load_frames(challenger.DEV_WINTERS + config.SPLITS["holdout"])


def test_compare_scores_every_held_out_row_once(tmp_path):
    fr = _frames()
    fast = lambda tr, va, s: model.fit(tr, va, model.ModelConfig(epochs=3, patience=2, pos_weight=1.0, seed=s),
                                       log=lambda *_: None)
    r = challenger.compare(["v1b", "v1#1"], frames=fr, n_boot=20, log=lambda *_: None, cache=False,
                           fit_fns={"v1": fast, "v1b": fast}, out_dir=tmp_path, tag="t")
    h = r["horizons"]["60"]
    total = sum(sum(d["y_60"] * d["weight"]) for d in fr.values())
    assert h["onsets"] == pytest.approx(total)                       # all five winters, once each
    assert set(h["per_fold_ap"]) == set(challenger.DEV_WINTERS)
    m = h["pooled"]
    assert {"v1", "v1b", "v1#1", "ssp", "hrrr_vis", "persistence"} <= set(m)
    # same recipe and seed -> identical forecasts -> zero paired difference
    assert m["v1b"]["minus_reference"] == pytest.approx(0.0, abs=1e-12)
    assert m["v1b"]["minus_reference_ci95"][0] == pytest.approx(0.0, abs=1e-12)
    assert r["decisions"]["verdict"]["v1b"] == "non-inferior (no detectable gain)"
    assert r["decisions"]["seed_noise_from"] == "v1#1" and "v1#1" not in r["decisions"]["verdict"]
    assert (tmp_path / "compare_t.json").exists()


def test_decide_applies_margin_holm_and_folds():
    def row(d, lo, hi, p, won):
        return {"minus_reference": d, "minus_reference_ci95": (lo, hi), "p_one_sided_better": p, "folds_won": won}
    res = {"reference": "v1", "candidates": ["v1", "v1#1", "a", "b", "c", "d"],
           "horizons": {"60": {"pooled": {"v1": {}, "v1#1": row(-0.008, -0.02, 0.01, 0.8, 2),
                                          "a": row(0.02, 0.005, 0.04, 0.001, 4),    # better
                                          "b": row(0.02, 0.005, 0.04, 0.001, 2),    # CI ok, too few folds won
                                          "c": row(-0.03, -0.05, -0.01, 1.0, 0),    # worse
                                          "d": row(0.0, -0.006, 0.006, 0.5, 3)}}}}  # inside margin 0.008
    v = challenger.decide(res)
    assert v["margin_m"] == pytest.approx(0.008)
    assert v["verdict"] == {"a": "better than reference", "b": "non-inferior (no detectable gain)",
                            "c": "worse", "d": "non-inferior (no detectable gain)"}


def test_negative_day_subsample_keeps_events_and_total_weight():
    d = synth_world(20000, seed=3, days=200)
    d["event_day"] = d["issue"].dt.normalize().isin(d.loc[d["y_180"] == 1, "issue"].dt.normalize().unique())
    tot = []
    for s in range(30):
        sub = challenger.subsample_negative_days(d, 0.3, s)
        assert sub["event_day"].sum() == d["event_day"].sum()               # every event-day row kept
        assert (sub.loc[sub["event_day"], "weight"] == 1.0).all()
        days = sub.loc[~sub["event_day"], "issue"].dt.normalize()
        full = d.loc[~d["event_day"]].groupby(d["issue"].dt.normalize()).size()
        assert (sub.loc[~sub["event_day"]].groupby(days).size() == full.loc[days.unique()].to_numpy()).all()  # whole days
        tot.append(sub.loc[~sub["event_day"], "weight"].sum())
    assert np.mean(tot) == pytest.approx(d.loc[~d["event_day"], "weight"].sum(), rel=0.05)   # unbiased on average


@pytest.mark.parametrize("name", ["lgbm_tuned", "lgbm_mono", "v1_pw1", "v1_negbag5"])
def test_candidates_give_probabilities_rising_with_horizon(name, monkeypatch):
    monkeypatch.setattr(challenger, "CFG_OVERRIDES", {"epochs": 3, "patience": 2})
    tr, va = synth_world(4000, seed=5, days=80), synth_world(3000, seed=6)
    tr["event_day"] = tr["issue"].dt.day % 2 == 0          # some non-event days to subsample
    va["event_day"] = True
    m = challenger.CANDIDATES[name](tr, va, 0)
    p = m.predict(va)
    assert list(p.columns) == ["p_30", "p_60", "p_120", "p_180"]
    assert (p.diff(axis=1).iloc[:, 1:] >= -1e-12).all().all()
    assert p.notna().all().all() and ((p >= 0) & (p <= 1)).all().all()


def test_lgbm_mono_respects_physics_directions():
    tr, va = synth_world(6000, seed=7), synth_world(3000, seed=8)
    m = challenger.TunedGBM(seed=0, monotone=True, n_estimators=200).fit(tr, va)
    x = va.iloc[:200].copy()
    lo, hi = x.copy(), x.copy()
    lo["rh_0_2km"], hi["rh_0_2km"] = 50.0, 95.0
    assert (m.predict(hi)["p_60"].to_numpy() >= m.predict(lo)["p_60"].to_numpy() - 1e-12).all()
    lo, hi = x.copy(), x.copy()                                             # vary one input at a time
    lo["tw2_c"], hi["tw2_c"] = -8.0, 2.0                                    # warmer wet-bulb: never more likely
    assert (m.predict(hi)["p_60"].to_numpy() <= m.predict(lo)["p_60"].to_numpy() + 1e-12).all()


def test_fast_bootstrap_matches_slow_definition():
    """Point AP equals evaluate.average_precision; a resample equals AP on the
    explicitly duplicated rows; the distribution matches day_bootstrap's."""
    from squallnet import evaluate
    d = synth_world(3000, seed=11, days=40)
    d["event_day"] = d["issue"].dt.day % 3 == 0
    d["weight"] = np.where(d["event_day"], 1.0, 3.15)
    d["s1"] = d["true_p60"] + np.random.default_rng(0).normal(0, 0.02, len(d))
    d["s2"] = np.round(d["rh_0_2km"])                       # many ties
    d.loc[d.index[:50], "s2"] = np.nan                       # NaN never alarms
    fb = challenger.FastAPBootstrap(d, "y_60", {"a": "s1", "b": "s2"})
    slow = [evaluate.average_precision(d[c], d["y_60"], d["weight"]) for c in ("s1", "s2")]
    assert fb.point() == pytest.approx(slow)
    rng = np.random.default_rng(1)
    mult = rng.integers(0, 3, fb.n_days).astype(float)
    rep = d.loc[d.index.repeat(mult[fb.day_code].astype(int))]
    dup = [evaluate.average_precision(rep[c], rep["y_60"], rep["weight"]) for c in ("s1", "s2")]
    assert fb.point(mult) == pytest.approx(dup)
    fast = fb.run(300, 0)
    ref = evaluate.day_bootstrap(d[["issue", "weight", "event_day", "y_60", "s1"]],
                                 lambda x: evaluate.average_precision(x["s1"], x["y_60"], x["weight"]), 300, 5)
    assert np.mean(fast[:, 0]) == pytest.approx(np.mean(ref), abs=0.02)
    assert np.std(fast[:, 0]) == pytest.approx(np.std(ref), rel=0.3)
