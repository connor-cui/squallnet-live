# AI-assisted (Claude), 2026-12-07, see ai_log.md
"""Verification extras on made-up frames: climatology shrinkage, BSS and its
block bootstrap, episode blocks, consistency bars, calibrated SSP."""
import numpy as np
import pandas as pd
import pytest

from squallnet import verifyplus as vp


def _frame(winter=2021, n_days=80, seed=0, rates=(0.002, 0.01, 0.0, 0.004)):
    rng = np.random.default_rng(seed)
    issue = pd.date_range(f"{winter}-12-01", periods=n_days * 24, freq="h", tz="UTC")
    rows = []
    for k, r in enumerate(rates):
        ssp = rng.gamma(0.5, 1.0, len(issue)) * (1 + 3 * r / max(rates))
        p = np.clip(r * (0.3 + ssp), 0, 0.5)
        y = rng.random(len(issue)) < p
        rows.append(pd.DataFrame({"station": f"S{k}", "issue": issue, "ssp_max_1h": ssp, "true_p": p,
                                  "y_60": y, "weight": 1.0, "winter": winter}))
    d = pd.concat(rows, ignore_index=True)
    day = d["issue"].dt.normalize()
    d["event_day"] = d.groupby(day)["y_60"].transform("max").astype(bool)
    return d


def test_climatology_shrinks_and_falls_back_to_pooled():
    tr = _frame()
    c = vp.station_climatology(tr)
    raw = tr.groupby("station")["y_60"].mean()
    assert c["pooled"] == pytest.approx(tr["y_60"].mean())
    assert c["by_station"]["S2"] > 0 and c["by_station"]["S2"] < c["pooled"]       # zero-event station pulled up
    assert c["by_station"]["S1"] < raw["S1"]                                      # busiest station pulled down
    p = vp.apply_climatology(pd.DataFrame({"station": ["S1", "ZZZ"]}), c)
    assert p[1] == pytest.approx(c["pooled"])
    with pytest.raises(ValueError):
        vp.station_climatology(tr.assign(y_60=False))


def test_brier_skill_edges():
    y = np.array([0, 1, 0, 0], float)
    w = np.ones(4)
    assert vp.brier_skill(y, np.full(4, 0.25), y, w) == pytest.approx(1.0)
    assert vp.brier_skill(np.full(4, 0.25), np.full(4, 0.25), y, w) == pytest.approx(0.0)


def test_episode_blocks_merge_consecutive_event_days():
    days = pd.to_datetime(["2022-01-01", "2022-01-02", "2022-01-03", "2022-01-04", "2022-01-05"], utc=True)
    ev = [True, True, False, True, False]
    d = pd.DataFrame({"issue": np.repeat(days, 3), "event_day": np.repeat(ev, 3)})
    b_day, f_day = vp.blocks(d, "day")
    b_ep, f_ep = vp.blocks(d, "episode")
    assert len(f_day) == 5 and len(f_ep) == 4
    assert b_ep[0] == b_ep[3] and b_ep[3] != b_ep[9]                # Jan 1-2 together; Jan 4 alone
    assert int(f_ep.sum()) == 2
    with pytest.raises(ValueError):
        vp.blocks(d, "week")


def test_bss_interval_and_bootstrap_guards():
    ev = _frame(seed=3)
    clim = vp.station_climatology(_frame(seed=1))
    ev = ev.assign(clim_p=vp.apply_climatology(ev, clim))
    for kind in ("day", "episode"):
        r = vp.bss_interval(ev, "true_p", "clim_p", kind=kind, n_boot=200)
        assert r["bss"] > 0 and r["ci95"][0] < r["bss"] < r["ci95"][1]
        assert r["n_finite_replicates"] == 200
    assert vp.bss_interval(ev, "true_p", "clim_p", kind="episode", n_boot=50)["n_blocks"] <= \
        vp.bss_interval(ev, "true_p", "clim_p", kind="day", n_boot=50)["n_blocks"]
    with pytest.raises(ValueError):
        vp.block_bootstrap(ev, lambda x: 0.0, n_boot=0)


def test_consistency_bars_cover_a_reliable_forecast_and_normal_path_agrees():
    rng = np.random.default_rng(5)
    p = rng.beta(0.3, 20, 60000)
    y = rng.random(len(p)) < p
    w = np.ones(len(p))
    t = vp.consistency_bars(p, w, y, n_sim=400)
    assert t["inside"].mean() >= 0.7 and (t["lo"] <= t["hi"]).all()
    t2 = vp.consistency_bars(p, w, y, n_sim=400, exact_max_rows=10)
    assert (t2.loc[t2["n"] > 10, "method"] == "normal").all() and (t2.loc[t2["n"] <= 10, "method"] == "exact").all()
    big = t["n"] > 5000
    assert np.allclose(t.loc[big, "lo"], t2.loc[big, "lo"], atol=0.01)
    # a badly over-forecasting system falls outside its own bars
    t3 = vp.consistency_bars(np.clip(p * 5, 0, 1), w, y, n_sim=400)
    assert t3.loc[t3["n"] > 1000, "inside"].mean() < 0.5


def test_calibrated_ssp_monotone_training_only():
    tr = _frame(seed=2)
    m = vp.CalibratedSSP().fit(tr)
    s = pd.DataFrame({"ssp_max_1h": [0.0, 0.5, 2.0, 8.0]})
    p = m.predict(s)
    assert np.all(np.diff(p) >= 0) and m.coef[1] >= 0 and m.coef[2] >= 0
    assert abs(np.average(m.predict(tr)) - tr["y_60"].mean()) < 0.3 * tr["y_60"].mean()
    with pytest.raises(ValueError, match="holdout"):
        vp.CalibratedSSP().fit(tr.assign(winter=2025))


def test_dev_extras_and_holdout_refusal():
    tr = pd.concat([_frame(2020, seed=1), _frame(2021, seed=2)], ignore_index=True)
    ev = _frame(2022, seed=3)
    r = vp.dev_extras(tr, ev, {"truth": "true_p"}, n_boot=100)
    assert set(r["methods"]) == {"climatology", "ssp_calibrated", "truth"}
    assert r["methods"]["truth"]["bss_vs_climatology_day"]["bss"] > 0
    assert "bss_vs_climatology_day" not in r["methods"]["climatology"]
    assert r["train_winters"] == [2020, 2021] and r["eval_winters"] == [2022]
    with pytest.raises(ValueError, match="sealed"):
        vp.dev_extras(tr, ev.assign(winter=2025), n_boot=10)


def test_cli_refuses_holdout_and_train_overlap():
    from squallnet import cli
    with pytest.raises(SystemExit, match="holdout or live"):
        cli.main(["verify-extras", "--eval-winter", "2025"])


# ---- review fixes, 2026-12-08 (AI-assisted (Claude), see ai_log.md) ----
def test_missing_probabilities_put_every_method_on_the_same_rows():
    tr = pd.concat([_frame(2020, seed=1), _frame(2021, seed=2)], ignore_index=True)
    ev = _frame(2022, seed=3)
    ev.loc[ev.index[:500], "true_p"] = np.nan
    r = vp.dev_extras(tr, ev, {"truth": "true_p"}, n_boot=20)
    assert r["n_rows_dropped_missing"] == 500 and r["n_rows_scored"] == len(ev) - 500
    full = ev.dropna(subset=["true_p"])
    expect = float(np.average((full["true_p"] - full["y_60"]) ** 2, weights=full["weight"]))
    assert r["methods"]["truth"]["brier"] == pytest.approx(expect)


def test_episode_blocks_need_real_event_day_flags():
    ev = _frame(seed=3)
    with pytest.raises(ValueError, match="event_day"):
        vp.blocks(ev.drop(columns="event_day"), "episode")
    with pytest.raises(ValueError, match="event_day"):
        vp.blocks(ev.assign(event_day=True), "episode")
    assert len(vp.blocks(ev.drop(columns="event_day"), "day")[1]) == 80     # day blocks still fine
    clim = vp.station_climatology(_frame(seed=1))
    r = vp.bss_interval(ev.assign(clim_p=vp.apply_climatology(ev, clim)), "true_p", "clim_p", n_boot=20)
    assert r["few_event_blocks"] == (r["n_event_blocks"] < 20)


def test_library_guards_refuse_live_missing_winter_and_overlap():
    from squallnet import config
    tr = _frame(2020, seed=1)
    live = config.SPLITS["live"][0]
    with pytest.raises(ValueError, match="sealed"):
        vp.dev_extras(tr, _frame(live, seed=3), n_boot=5)
    with pytest.raises(ValueError, match="winter column"):
        vp.dev_extras(tr, _frame(2022, seed=3).drop(columns="winter"), n_boot=5)
    with pytest.raises(ValueError, match="overlap"):
        vp.dev_extras(tr, _frame(2020, seed=3), n_boot=5)
    with pytest.raises(ValueError, match="sealed"):
        vp.CalibratedSSP().fit(tr.assign(winter=live))


def test_cli_refuses_train_eval_overlap():
    from squallnet import cli
    with pytest.raises(SystemExit, match="must not be a training winter"):
        cli.main(["verify-extras", "--eval-winter", "2021", "--train-winters", "2020", "2021"])
