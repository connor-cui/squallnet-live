# AI-assisted (Claude), 2026-12-02, see ai_log.md
"""Challenger harness: folds, the holdout guard, and the comparison on a
made-up world (no real data, no cache written)."""
import numpy as np
import pandas as pd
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
    before = set(challenger.CACHE.glob("*")) if challenger.CACHE.exists() else set()
    fast = lambda tr, va, s: model.fit(tr, va, model.ModelConfig(epochs=3, patience=2, pos_weight=1.0, seed=s),
                                       log=lambda *_: None)
    # v1_pw1 is given the SAME fitting function as v1, so its forecasts are identical
    r = challenger.compare(["v1_pw1", "v1#1"], frames=fr, n_boot=20, log=lambda *_: None,
                           fit_fns={"v1": fast, "v1_pw1": fast}, out_dir=tmp_path, tag="t")
    h = r["horizons"]["60"]
    total = sum(sum(d["y_60"] * d["weight"]) for d in fr.values())
    assert h["onsets"] == pytest.approx(total)                       # all five winters, once each
    assert set(h["per_fold_ap"]) == set(challenger.DEV_WINTERS)
    m = h["pooled"]
    assert {"v1", "v1_pw1", "v1#1", "ssp", "hrrr_vis", "persistence"} <= set(m)
    assert m["v1_pw1"]["minus_reference"] == pytest.approx(0.0, abs=1e-12)
    assert m["v1_pw1"]["minus_reference_ci95"][0] == pytest.approx(0.0, abs=1e-12)
    d = r["decisions"]
    assert d["status"].startswith("PROVISIONAL") and d["margin_m"] is not None
    v = d["by_horizon"]["60"]["verdict"]
    assert v["v1_pw1"] == "non-inferior (no detectable gain)"
    assert v["lgbm_tuned"] == "not run or crashed" and set(v) == set(challenger.PROTOCOL_FAMILY)
    assert (tmp_path / "compare_t.json").exists()
    after = set(challenger.CACHE.glob("*")) if challenger.CACHE.exists() else set()
    assert after == before                                           # tests never write to the cache


def _row(d, lo, hi, p, won):
    return {"minus_reference": d, "minus_reference_ci95": (lo, hi), "p_one_sided_better": p, "folds_won": won}


def test_decide_uses_the_fixed_family_margin_and_precedence():
    t60 = {"v1": {}, "v1#1": _row(-0.008, -0.02, 0.01, 0.8, 2),
           "v1@2": _row(0.02, 0.005, 0.04, 0.0005, 4),        # better (smallest p, passes Holm 0.05/6)
           "lgbm_tuned": _row(0.02, 0.005, 0.04, 0.0005, 2),  # CI above 0 but only 2 folds won
           "lgbm_mono": _row(-0.03, -0.05, -0.01, 1.0, 0),     # worse
           "v1_pw1": _row(0.0, -0.006, 0.006, 0.5, 3),          # inside margin 0.008
           "v1_negbag5": _row(np.nan, np.nan, np.nan, np.nan, 0)}
    t180 = dict(t60, **{"v1@2": _row(-0.02, -0.04, -0.001, 1.0, 1)})   # v1@2 worse at 180
    res = {"reference": "v1", "decision_run": True, "candidates": list(t60),
           "horizons": {"60": {"pooled": t60}, "180": {"pooled": t180}}}
    d = challenger.decide(res)
    assert d["margin_m"] == pytest.approx(0.008) and d["status"] == "DECISION RUN"
    v = d["by_horizon"]["60"]["verdict"]
    assert v == {"v1@2": "better than reference",
                 "lgbm_tuned": "CI above 0, not confirmed (folds won or Holm)",
                 "lgbm_mono": "worse", "v1_pw1": "non-inferior (no detectable gain)",
                 "v1_negbag5": "invalid (NaN)", "v1@5": "not run or crashed"}
    assert d["ladder_v1_noninferior_to_lgbm_tuned"] is False        # (lgbm_tuned - v1) upper CI 0.04 > m
    assert d["shadow_eligible"] == [] and d["shadow_proposal"] is None   # v1@2 is worse at 180
    # Holm step-down over all six: lgbm_tuned (p 0.001) passes 0.05/6, then v1@2 needs p <= 0.05/5
    t60b = dict(t60, **{"v1@2": _row(0.02, 0.005, 0.04, 0.006, 4)})   # p = 0.012 > 0.01
    res_b = {"reference": "v1", "candidates": list(t60b), "horizons": {"60": {"pooled": t60b}}}
    assert challenger.decide(res_b)["by_horizon"]["60"]["verdict"]["v1@2"].startswith("CI above 0")
    # without v1#1 there is no margin and no non-inferiority verdict
    t60c = {k: r for k, r in t60.items() if k != "v1#1"}
    d_c = challenger.decide({"reference": "v1", "candidates": list(t60c), "horizons": {"60": {"pooled": t60c}}})
    assert d_c["margin_m"] is None and d_c["by_horizon"]["60"]["verdict"]["v1_pw1"] == "no detectable difference"


def test_cache_is_keyed_on_recipe_and_checked_against_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(challenger, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(challenger, "CFG_OVERRIDES", {"epochs": 2, "patience": 1})
    fr = _frames(1200)
    a = challenger.oof_predictions("v1", fr, (0,), log=lambda *_: None)
    assert len(list((tmp_path / "cache").glob("v1_*.parquet"))) == 5
    b = challenger.oof_predictions("v1", fr, (0,), log=lambda *_: (_ for _ in ()).throw(AssertionError("refit")))
    assert np.allclose(a["raw_p60"], b["raw_p60"])                        # served from cache, no refit
    monkeypatch.setattr(challenger, "CFG_OVERRIDES", {"epochs": 3, "patience": 1})
    fold = challenger.fold_plan(sorted(fr))[0]
    p1 = challenger._cache_path("v1", fold, 0, fr, challenger.CANDIDATES["v1"])
    assert not p1.exists()                                                # changed recipe -> new key
    shuffled = {w: d.sample(frac=1.0, random_state=1).reset_index(drop=True) for w, d in fr.items()}
    p2 = challenger._cache_path("v1", fold, 0, shuffled, challenger.CANDIDATES["v1"])
    assert p2 != p1                                                       # different frame -> new key
    z = pd.read_parquet(next((tmp_path / "cache").glob("v1_*.parquet")))
    with pytest.raises(RuntimeError):
        challenger._check_rows(z[z["part"] == "test"].reset_index(drop=True), shuffled[2020], "test")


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
