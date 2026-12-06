# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""New evidence features on made-up data: spell ages, travel-time arrivals,
lift signs, lagged HRRR members, and the LEAKAGE TEST (scramble the future,
require identical values)."""
import numpy as np
import pandas as pd
import pytest

from squallnet import features, newfeatures as nf
from test_features import T, hrrr_points, metar_frame, scramble_after

STATIONS6 = pd.DataFrame({"station": ["AAA", "WWW", "BBB", "CCC", "DDD", "EEE"],
                          "lat": [42.0, 42.0, 42.6, 41.4, 42.3, 41.7],
                          "lon": [-80.0, -81.2, -80.4, -80.3, -79.3, -79.5]})


def _world(issue_day="2022-01-15"):
    obs_by = {s: metar_frame(s, start=f"{issue_day} 00:00", hours=24, seed=k) for k, s in enumerate(STATIONS6.station)}
    w = obs_by["WWW"]                                       # upwind (west) station: snow squall from 11:00
    sel = (w.index >= T(f"{issue_day} 11:00")) & (w.index <= T(f"{issue_day} 13:30"))
    w.loc[sel, "wx"] = "SN"
    w.loc[sel, "vis_mi"] = 0.4
    pts = hrrr_points(STATIONS6.station, start=f"{issue_day} 00:00", hours=24, wdir=270.0)
    return obs_by, pts


def test_spell_start_age():
    obs_by, _ = _world()
    a = features.ObsArrays.from_frame(obs_by["WWW"])
    age = nf.spell_start_age(a, T("2022-01-15 12:20"))
    # first low report: the SPECI at 11:21 (or routine 11:54); the spell began at its first low report in the window
    first_low = obs_by["WWW"].index[(obs_by["WWW"].index >= T("2022-01-15 11:00"))][0]
    assert age == pytest.approx((T("2022-01-15 12:20") - first_low).total_seconds() / 60)
    assert np.isnan(nf.spell_start_age(features.ObsArrays.from_frame(obs_by["AAA"]), T("2022-01-15 12:20")))


def test_travel_time_eta_and_segments():
    obs_by, _ = _world()
    obs = features.prepare_obs(obs_by)
    nbrs = features.neighbors_table(STATIONS6)
    issue = T("2022-01-15 12:20")
    f = nf.upstream_tt("AAA", 270.0, 10.0, obs, nbrs, issue)
    d = [n.dist_km for n in nbrs["AAA"] if n.station == "WWW"][0]
    age = nf.spell_start_age(obs["WWW"], issue)
    eta = d / (10.0 * 0.06) - age
    assert f["up_tt_src_n"] == 1 and f["src0_dist_km"] == pytest.approx(d)
    assert f["up_tt_eta_min"] == pytest.approx(eta)
    seg = [k for k, (lo, hi) in enumerate(nf.SEGMENTS) if lo < eta <= hi]
    counts = [f[f"up_tt_n_{lo}_{hi}"] for lo, hi in nf.SEGMENTS]
    assert sum(counts) == 1 and counts[seg[0]] == 1
    g = nf.upstream_tt("AAA", 90.0, 10.0, obs, nbrs, issue)    # wind from the east: WWW is downwind
    assert g["up_tt_src_n"] == 0


def test_frontogenesis_sign_for_confluent_flow_across_a_gradient():
    nbrs = features.neighbors_table(STATIONS6)
    x, y = nf._xy(nbrs["AAA"])
    sts = ["AAA"] + [n.station for n in nbrs["AAA"]]
    xs, ys = np.r_[0.0, x], np.r_[0.0, y]
    hf_all = {}
    for s, xx, yy in zip(sts, xs, ys):
        T850 = -10 - 0.02 * yy                     # colder to the north
        v = -0.01 * yy                             # northerly north of AAA, southerly south: confluent along y
        u = 0.0
        spd, wdir = np.hypot(u, v), (np.degrees(np.arctan2(-u, -v)) + 360) % 360
        hf_all[s] = {"t850_c": T850, "wind_0_2km": spd, "wdir_0_2km": wdir}
    f = nf.lift("AAA", np.nan, {}, {}, hf_all, nbrs, T("2022-01-15 12:20"))
    assert f["lift_gradT850"] == pytest.approx(2.0, rel=1e-6)      # 0.02 K/km = 2 K per 100 km
    assert f["lift_fgen850"] > 0                                     # confluence across the gradient sharpens it


def test_lagged_members_use_usable_and_older_cycles():
    _, pts = _world()
    p = features.index_points(pts)
    issue = T("2022-01-15 12:20")
    f = nf.lagged(p, "AAA", issue)
    assert np.isfinite(f["lag_ssp_mean_s60"]) and np.isfinite(f["ssp_trend_f1_f3"])
    assert "lag_ssp_mean_s180" not in f                      # dropped: it duplicated s120 under the f03 cap
    assert 0 <= f["lag_snow_frac_s120"] <= 1


@pytest.mark.parametrize("issue", ["2022-01-15 12:20", "2022-01-15 14:20"])
def test_leakage_new_features_ignore_the_future(issue):
    issue = T(issue)
    obs_by, pts = _world()
    rows = pd.DataFrame({"station": STATIONS6.station, "issue": issue})
    a = nf.build_rows(rows, STATIONS6, obs_by, pts)
    o2, p2 = scramble_after(issue, obs_by, pts)
    b = nf.build_rows(rows, STATIONS6, o2, p2)
    pd.testing.assert_frame_equal(a, b)
    assert a["up_tt_src_n"].sum() > 0 and a["lift_fgen850"].notna().any()   # the test is not vacuous


def test_leakage_test_would_catch_a_peek(monkeypatch):
    issue = T("2022-01-15 12:20")
    obs_by, pts = _world()
    rows = pd.DataFrame({"station": STATIONS6.station, "issue": issue})
    real = nf.spell_start_age
    monkeypatch.setattr(nf, "spell_start_age", lambda a, t: real(a, t + pd.Timedelta(hours=2)))   # peeks ahead
    a = nf.build_rows(rows, STATIONS6, obs_by, pts)
    o2, p2 = scramble_after(issue, obs_by, pts)
    b = nf.build_rows(rows, STATIONS6, o2, p2)
    with pytest.raises(AssertionError):
        pd.testing.assert_frame_equal(a, b)


def test_holdout_refused():
    from squallnet import config
    with pytest.raises(ValueError):
        nf.build_winter(config.SPLITS["holdout"][0])


def test_new_columns_do_not_change_existing_cache_keys_but_key_new_ones():
    from squallnet import challenger
    df = pd.DataFrame({"station": ["AAA"], "issue": [T("2022-01-15 14:20")], "y_60": [0]})
    k_old = challenger._frame_sha(df)
    d2 = df.copy()
    for c in nf.ALL_COLS:
        d2[c] = 1.0
    d2.attrs["new_version"] = nf.VERSION
    d3 = d2.copy()
    d3.attrs = dict(d2.attrs)
    d3["up_tt_n_0_30"] = 5.0
    assert challenger._frame_sha(d2, extra=True) != k_old       # new columns are in the key of recipes using them ...
    assert challenger._frame_sha(d3, extra=True) != challenger._frame_sha(d2, extra=True)
    assert challenger._frame_sha(d2) == k_old                   # ... and not in the key of recipes that don't
    d4 = d2.copy()
    d4.attrs = {}                                               # without the version tag: no change either
    assert challenger._frame_sha(d4, extra=True) == k_old


def test_new_candidates_fit_on_frames_with_new_columns():
    from squallnet import challenger
    from test_model_eval import synth_world
    rng = np.random.default_rng(0)
    tr, va = synth_world(3000, seed=0), synth_world(2000, seed=1)
    for d in (tr, va):
        for c in nf.NEW_COLS:
            d[c] = rng.normal(0, 1, len(d))
    m = challenger.CANDIDATES["lgbm_new"](tr, va, 0)
    assert set(nf.NEW_COLS) <= set(m.features)
    assert m.predict(va).notna().all().all()


def test_usable_cycle_f04_is_never_read():
    """Latency: the usable cycle's f04 may not exist at the issue time live."""
    from squallnet import hrrr
    _, pts = _world()
    issue = T("2022-01-15 12:20")
    c0 = pd.Timestamp(hrrr.usable_cycle(issue.to_pydatetime()))
    a = nf.lagged(features.index_points(pts), "AAA", issue)
    p2 = pts.copy()
    sel = (p2["cycle"] == c0) & (p2["fh"] == 4)
    p2.loc[sel, "ssp"] = 999.0
    p2.loc[sel, "hrrr_csnow"] = 1.0 - p2.loc[sel, "hrrr_csnow"]
    b = nf.lagged(features.index_points(p2), "AAA", issue)
    assert a == b or all((np.isnan(a[k]) and np.isnan(b[k])) or a[k] == b[k] for k in a)


def test_join_new_refuses_files_from_another_version(tmp_path, monkeypatch):
    monkeypatch.setattr(nf, "OUT_DIR", tmp_path)
    df = pd.DataFrame({"station": ["AAA"], "issue": [T("2022-01-15 14:20")]})
    x = df.copy()
    for c in nf.ALL_COLS:
        x[c] = 1.0
    x.assign(newfeatures_version="newfeatures-v2").to_parquet(nf.path_for(2021))
    with pytest.raises(RuntimeError, match="rebuild"):
        nf.join_new(df, 2021)
    x.assign(newfeatures_version=nf.VERSION).to_parquet(nf.path_for(2021))
    assert nf.join_new(df, 2021).attrs["new_version"] == nf.VERSION
    x.assign(newfeatures_version=nf.VERSION, issue=T("2022-01-15 15:20")).to_parquet(nf.path_for(2021))
    with pytest.raises(RuntimeError, match="line up"):
        nf.join_new(df, 2021)
