# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Model, LightGBM comparison, calibration and metrics on a made-up world
where the true onset hazard is known."""
import numpy as np
import pandas as pd
import pytest
import torch

from squallnet import evaluate, gbm, model
from squallnet.dataset import HORIZONS
from squallnet.features import ALL, INGREDIENTS, TRIGGER


def synth_world(n=6000, seed=0, days=60):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({c: rng.normal(0, 1, n) for c in ALL})
    df["rh_0_2km"] = rng.uniform(40, 100, n)
    df["instability"] = rng.normal(0, 3, n)
    df["wind_0_2km"] = rng.uniform(0, 20, n)
    df["tw2_c"] = rng.uniform(-10, 3, n)
    df["dpres_60"] = rng.normal(0, 0.5, n)
    lam = np.exp(-5 + 0.06 * (df.rh_0_2km - 70) + 0.35 * df.instability + 1.2 * df.dpres_60
                 - 0.5 * np.maximum(df.tw2_c, -2))                        # per hour
    tau = rng.exponential(60 / lam)                                        # minutes
    df["tau_min"] = np.where(tau <= 180, tau, np.inf)
    for h in HORIZONS:
        df[f"y_{h}"] = (df["tau_min"] <= h).astype(int)
    df["weight"] = 1.0
    df["station"] = "S" + pd.Series(rng.integers(0, 20, n)).astype(str)
    df["issue"] = pd.Timestamp("2022-01-01", tz="UTC") + pd.to_timedelta(rng.integers(0, days * 24, n), unit="h") \
        + pd.Timedelta(minutes=5)
    df["event_day"] = True
    df["true_p60"] = 1 - np.exp(-lam * 1.0)
    return df


@pytest.fixture(scope="module")
def fitted():
    tr, va = synth_world(seed=0), synth_world(seed=1)
    cfg = model.ModelConfig(epochs=80, patience=10, pos_weight=1.0, seed=0)
    return model.fit(tr, va, cfg, log=lambda *_: None), tr, va


def test_monotone_net_is_monotone_for_any_weights():
    torch.manual_seed(3)
    net = model.MonotoneNet(8)
    x = torch.linspace(-5, 5, 200)
    y = net(x).detach().numpy()
    assert np.all(np.diff(y) >= -1e-6)


def test_probabilities_increase_with_horizon(fitted):
    m, tr, va = fitted
    p = m.predict(va)
    assert np.all(np.diff(p.to_numpy(), axis=1) >= -1e-7)
    assert p.min().min() >= 0 and p.max().max() <= 1


def test_learned_curves_follow_physics(fitted):
    m, tr, va = fitted
    rh = m.ingredient_curve("rh_0_2km", tr)
    tw = m.ingredient_curve("tw2_c", tr)
    ins = m.ingredient_curve("instability", tr)
    assert rh["factor"].iloc[-1] > 2 * rh["factor"].iloc[0]          # true effect: e^(0.06*~55) ~ 27x
    assert ins["factor"].iloc[-1] > 2 * ins["factor"].iloc[0]
    assert tw["factor"].iloc[-1] < tw["factor"].iloc[0]                # warmer wet-bulb -> lower risk
    assert np.all(np.diff(rh["factor"]) >= -1e-6) and np.all(np.diff(tw["factor"]) <= 1e-6)


def test_model_beats_climatology_and_tracks_truth(fitted):
    m, tr, va = fitted
    p = m.predict(va)["p_60"]
    clim = np.full(len(va), va["y_60"].mean())
    assert evaluate.brier(p, va.y_60, va.weight) < 0.97 * evaluate.brier(clim, va.y_60, va.weight)
    assert np.corrcoef(p, va["true_p60"])[0, 1] > 0.8


def test_save_load_same_predictions_and_hash(fitted, tmp_path):
    m, tr, va = fitted
    h1 = m.save(tmp_path / "m.pt")
    m2 = model.FittedModel.load(tmp_path / "m.pt")
    assert np.allclose(m.predict(va.head(50)), m2.predict(va.head(50)))
    assert m2.save(tmp_path / "m2.pt") == h1


@pytest.mark.parametrize("kw", [dict(use_trigger=False), dict(use_ingredients=False),
                                dict(monotone=False), dict(use_upstream=False)])
def test_ablations_run(kw):
    tr, va = synth_world(2000, seed=4), synth_world(1000, seed=5)
    cfg = model.ModelConfig(epochs=5, patience=3, **kw)
    m = model.fit(tr, va, cfg, log=lambda *_: None)
    assert len(m.predict(va)) == len(va)
    if not kw.get("use_upstream", True):
        assert not any(c.startswith("up_") for c in m.std_t.cols)


def test_gbm_runs_and_is_monotone_in_horizon():
    tr, va = synth_world(3000, seed=6), synth_world(1500, seed=7)
    g = gbm.GBM(pos_weight=1.0, n_estimators=60).fit(tr, va)
    p = g.predict(va)
    assert np.all(np.diff(p.to_numpy(), axis=1) >= 0)


def test_contingency_known_numbers():
    s = [0.9, 0.8, 0.2, 0.1, 0.7]
    y = [1, 0, 1, 0, 1]
    c = evaluate.contingency(s, y, [1, 1, 1, 1, 2], 0.5)
    assert (c["hits"], c["false_alarms"], c["misses"]) == (3, 1, 1)     # weight 2 on the last hit
    assert c["csi"] == pytest.approx(3 / 5) and c["pod"] == pytest.approx(0.75) and c["far"] == pytest.approx(0.25)


def test_threshold_from_calibration_and_far_match():
    rng = np.random.default_rng(0)
    y = rng.random(5000) < 0.05
    s = y * 1.0 + rng.normal(0, 0.5, 5000)
    t = evaluate.best_csi_threshold(s, y, np.ones(5000))
    assert 0.3 < t < 1.2
    t2 = evaluate.threshold_for_far(s, y, np.ones(5000), 0.3)
    assert evaluate.contingency(s, y, np.ones(5000), t2)["far"] <= 0.3


def test_isotonic_calibration_improves_reliability(fitted):
    m, tr, va = fitted
    raw = m.predict(va) ** 0.5                                       # deliberately miscalibrated
    cal = evaluate.IsotonicCalibrator().fit(raw, va)
    q = cal.transform(raw)
    assert evaluate.brier(q.p_60, va.y_60, va.weight) < evaluate.brier(raw.p_60, va.y_60, va.weight)
    assert np.all(np.diff(q.to_numpy(), axis=1) >= 0)


def test_bootstrap_ci_and_dm():
    va = synth_world(4000, seed=9, days=80)
    good = va["true_p60"]
    bad = np.clip(good + np.random.default_rng(1).normal(0, 0.2, len(va)), 0, 1)
    dist = evaluate.day_bootstrap(va, lambda d: evaluate.brier(d.true_p60, d.y_60, d.weight), n_boot=200)
    lo, hi = evaluate.ci(dist)
    point = evaluate.brier(good, va.y_60, va.weight)
    assert lo <= point <= hi
    day = pd.to_datetime(va.issue).dt.normalize()
    dm = evaluate.diebold_mariano((good - va.y_60) ** 2, (bad - va.y_60) ** 2, day)
    assert dm["mean_diff"] < 0 and dm["p_value"] < 0.01


def test_g2_compare_detects_a_better_model():
    calib, evalw = synth_world(6000, seed=10), synth_world(6000, seed=11)
    rng = np.random.default_rng(2)
    for d in (calib, evalw):
        d["model"] = d["true_p60"]
        d["weak"] = d["true_p60"] + rng.normal(0, 0.3, len(d))
    r = evaluate.g2_compare(calib, evalw, {"model": "model", "weak": "weak"}, n_boot=200)
    assert r["methods"]["model"]["csi"] > r["methods"]["weak"]["csi"]
    assert r["methods"]["weak"]["model_beats_with_ci"]


def test_lead_times():
    df = pd.DataFrame({"station": "A", "issue": pd.to_datetime(["2022-01-15 12:05", "2022-01-15 13:05",
                                                                 "2022-01-15 14:05"], utc=True),
                       "tau_min": [175.0, 115.0, 55.0], "y_180": 1, "score": [0.1, 0.6, 0.9]})
    lt = evaluate.lead_times(df, "score", 0.5)
    assert lt.iloc[0] == 115.0


def test_weighted_dm_counts_sampled_days_by_weight():
    # Two event days where a is worse, 4 non-event days (weight 10 each) where a is better.
    day = np.repeat(np.arange(6), 10)
    w = np.where(day < 2, 1.0, 10.0)
    la = np.where(day < 2, 1.0, 0.0)
    lb = np.where(day < 2, 0.0, 0.1)
    dm = evaluate.diebold_mariano(la, lb, day, w)
    true_mean = np.sum((la - lb) * w) / np.sum(w)
    assert dm["mean_diff"] == pytest.approx(true_mean)
    assert dm["mean_diff"] < 0                     # unweighted days would say a is worse


def test_bootstrap_keeps_strata_and_uses_weights():
    df = synth_world(3000, seed=12, days=60)
    df["event_day"] = pd.to_datetime(df["issue"]).dt.day % 3 == 0
    df["weight"] = np.where(df["event_day"], 1.0, 5.0)
    n_ev_days = pd.to_datetime(df.loc[df.event_day, "issue"]).dt.normalize().nunique()
    seen = []
    evaluate.day_bootstrap(df, lambda d: seen.append(pd.to_datetime(d.loc[d.event_day, "issue"])
                                                     .dt.normalize().size) or 0.0, n_boot=5)
    sizes = [len(df[df.event_day])] * 5
    assert all(abs(s - sz) < 0.5 * sz for s, sz in zip(seen, sizes))   # event-day rows stay ~constant
    full = evaluate.contingency(df.true_p60, df.y_60, df.weight, 0.05)
    assert full["hits"] == pytest.approx(df.loc[(df.true_p60 >= 0.05) & (df.y_60 == 1), "weight"].sum())


def test_lead_time_counts_onsets_without_rows_as_misses():
    df = pd.DataFrame({"station": "A", "issue": pd.to_datetime(["2022-01-15 12:20"], utc=True),
                       "tau_min": [100.0], "y_180": 1, "score": [0.9]})
    on = pd.DataFrame({"station": ["A", "B"], "onset": pd.to_datetime(["2022-01-15 14:00", "2022-01-16 03:00"], utc=True)})
    lt = evaluate.lead_times(df, "score", 0.5, onsets=on)
    assert len(lt) == 2 and lt.notna().sum() == 1

# AI-assisted (Claude), 2026-11-30, see ai_log.md
def test_platt_fit_converges_for_rare_events():
    """A logistic fit with an intercept reproduces the weighted event rate on
    its own fitting data. With events near 1e-4, sklearn's default tolerance
    (1e-4) stopped early and left the mean forecast about 2x too high (found
    on the 2023-24 calibration winter, 2026-11-30)."""
    rng = np.random.default_rng(3)
    n = 300_000
    x = rng.normal(0, 1, n)
    w = np.where(rng.random(n) < 0.5, 1.0, 4.0)
    raw, ys = {}, {}
    for h in HORIZONS:
        true_logit = -10 + 1.5 * x + np.log(h / 60)
        ys[f"y_{h}"] = (rng.random(n) < 1 / (1 + np.exp(-true_logit))).astype(int)
        raw[f"p_{h}"] = 1 / (1 + np.exp(-(-5 + 2.5 * x + np.log(h / 60))))   # overconfident, like a pos-weighted net
    df = pd.DataFrame({**ys, "weight": w})
    cal = evaluate.PlattCalibrator().fit(pd.DataFrame(raw), df)
    for h in HORIZONS:
        a, b = cal.coef[h]
        p = 1 / (1 + np.exp(-(a * cal._z(raw[f"p_{h}"]) + b)))
        assert np.average(p, weights=w) == pytest.approx(np.average(ys[f"y_{h}"], weights=w), rel=1e-3)
        assert a == pytest.approx(1.5 / 2.5, abs=0.15)                       # recovers the true slope ratio


# AI-assisted (Claude), 2026-11-30, see ai_log.md
def test_ensemble_is_the_mean_of_its_members_and_round_trips(tmp_path):
    from squallnet import pipeline  # noqa: F401  (import check: pipeline uses the ensemble)
    tr, va = synth_world(3000, seed=6), synth_world(1500, seed=7)
    cfg = model.ModelConfig(epochs=4, patience=3)
    ens = model.fit_ensemble(tr, va, cfg, seeds=(0, 1, 2), log=lambda *_: None)
    assert [m.cfg.seed for m in ens.members] == [0, 1, 2]
    p = ens.predict(va)
    mean = sum(m.predict(va) for m in ens.members) / 3
    assert np.allclose(p, mean)
    assert (np.diff(p.to_numpy(), axis=1) >= -1e-12).all()          # still increasing with horizon
    # seed 0 member is exactly the single-seed fit (the CV reuses it for C1/C3)
    assert np.allclose(ens.members[0].predict(va), model.fit(tr, va, cfg, log=lambda *_: None).predict(va))
    h = ens.save(tmp_path / "e.pt")
    back = model.FittedModel.load(tmp_path / "e.pt")
    assert isinstance(back, model.EnsembleModel) and len(back.members) == 3
    assert np.allclose(back.predict(va), p)
    assert back.save(tmp_path / "e2.pt") == h
    c = back.ingredient_curve("rh_0_2km", tr)
    assert np.isfinite(c["factor"]).all() and (np.diff(c["factor"]) >= -1e-9).all()   # RH factor stays monotone


def test_cv_select_follows_the_protocol():
    from squallnet import config, pipeline
    frames = {w: synth_world(2500, seed=10 + i) for i, w in enumerate(config.SPLITS["train"] + config.SPLITS["calibrate"])}
    cands = {"C1": {"use_upstream": True, "seeds": (0,)}, "C2": {"use_upstream": True, "seeds": (0, 1)},
             "C3": {"use_upstream": False, "seeds": (0,)}}
    r = pipeline.cv_select(frames=frames, candidates=cands, cfg_kw={"epochs": 3, "patience": 2},
                           log=lambda *_: None)
    assert [f["fold"] for f in r["folds"]] == config.SPLITS["train"]
    assert 2024 not in frames and 2025 not in frames
    s = r["summary"]
    for k in cands:
        h, fa, mi = s[k]["hits"], s[k]["false_alarms"], s[k]["misses"]
        assert s[k]["pooled_csi"] == pytest.approx(h / (h + fa + mi))
        assert h + mi == pytest.approx(sum(f["onsets"] for f in r["folds"]))   # every onset counted once
    best = max(cands, key=lambda k: (s[k]["pooled_csi"], s[k]["mean_ap"]))
    assert s[r["chosen"]]["pooled_csi"] == s[best]["pooled_csi"]
    assert "SSP (context)" in s and "SSP (context)" not in r["ranking"]


# AI-assisted (Claude), 2026-11-30, see ai_log.md
def test_average_precision_matches_sklearn_with_ties_and_weights():
    from sklearn.metrics import average_precision_score
    rng = np.random.default_rng(3)
    n = 4000
    y = rng.random(n) < 0.02
    s = np.round(rng.normal(0, 1, n) + 1.5 * y, 1)          # many tied scores
    w = rng.choice([1.0, 3.0, 7.5], n)
    assert evaluate.average_precision(s, y, w) == pytest.approx(
        average_precision_score(y.astype(int), s, sample_weight=w), rel=1e-12)
    # no skill -> about the event rate; perfect ranking -> 1
    assert evaluate.average_precision(np.zeros(n), y, w) == pytest.approx(np.sum(w * y) / w.sum())
    assert evaluate.average_precision(y.astype(float), y, w) == pytest.approx(1.0)


def test_ap_table_paired_difference_favours_the_better_ranker():
    df = synth_world(n=20000, seed=4, days=120)
    rng = np.random.default_rng(4)
    df["good"] = -df["tau_min"].clip(upper=400) + rng.normal(0, 20, len(df))   # informative
    df["noise"] = rng.normal(0, 1, len(df))                                   # no skill
    df["event_day"] = True
    r = evaluate.ap_table(df, {"model": "good", "noise": "noise"}, "y_60", n_boot=100, seed=0)
    assert r["methods"]["noise"]["model_beats_with_ci"]
    lo, hi = r["methods"]["noise"]["model_minus_this_ci95"]
    assert lo <= r["methods"]["noise"]["model_minus_this"] <= hi
    assert r["methods"]["noise"]["ap"] < 3 * r["event_rate"]
