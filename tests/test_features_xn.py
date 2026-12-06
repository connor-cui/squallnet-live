# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""Leak-free regime context (features_xn) on made-up data.

1. The fast path (reuse kept rows, rebuild removed ones) equals a full rebuild.
2. LEAK TEST: the new regime columns do not change when the catalog changes;
   the old filtered version does (documents the round-3 bug).
3. Corrected frames get a different cache key from old ones."""
import numpy as np
import pandas as pd

from squallnet import challenger, features_x as fx, features_xn as xn, pipeline
from test_features import STATIONS, T, hrrr_points, metar_frame


def _inputs():
    obs_by = {s: metar_frame(s, start="2022-01-14 20:00", hours=30, seed=k) for k, s in enumerate(STATIONS.station)}
    a = obs_by["AAA"]
    snowy = (a.index >= T("2022-01-15 13:00")) & (a.index <= T("2022-01-15 17:00"))
    a.loc[snowy, "wx"] = "SN"
    a.loc[snowy, "vis_mi"] = 0.5          # AAA reports snow and low visibility during its event
    pts = hrrr_points(STATIONS.station, start="2022-01-14 20:00", hours=30)
    days = pd.DataFrame({"day": [T("2022-01-15")], "winter": 2021, "weight": 3.0, "event_day": True})
    return obs_by, pts, days


def _catalog(with_event: bool):
    if not with_event:
        return pd.DataFrame(columns=["station", "drop_start", "onset", "end", "strict", "winter"])
    return pd.DataFrame({"station": ["AAA"], "drop_start": [T("2022-01-15 13:40")], "onset": [T("2022-01-15 13:50")],
                         "end": [T("2022-01-15 17:30")], "strict": [True], "winter": [2021]})


def _features(cat):
    obs_by, pts, days = _inputs()
    return pipeline.build_features(2021, days, cat, STATIONS, obs_by, pts), (obs_by, pts, days)


def test_fast_path_equals_full_rebuild():
    df, (obs_by, pts, days) = _features(_catalog(True))
    assert len(df) < 24 * 3                                    # the filter removed AAA's in-event rows
    g_fast, n_fast = xn.grid_rows(days["day"], STATIONS, obs_by, pts, have=df)
    g_full, n_full = xn.grid_rows(days["day"], STATIONS, obs_by, pts, have=None)
    assert n_full == 24 * 3 and n_fast == 24 * 3 - len(df)
    assert len(g_fast) == len(g_full) == 24 * 3
    a, b = xn.regime_for_rows(df, g_fast, STATIONS), xn.regime_for_rows(df, g_full, STATIONS)
    pd.testing.assert_frame_equal(a, b)


def test_new_regime_does_not_depend_on_catalog_but_old_one_did():
    df_ev, (obs_by, pts, days) = _features(_catalog(True))
    df_no, _ = _features(_catalog(False))
    key = ["station", "issue"]
    common = df_ev[key].merge(df_no[key], on=key)            # rows present under both catalogs

    def new_cols(df):
        g, _ = xn.grid_rows(days["day"], STATIONS, obs_by, pts, have=df)
        return pd.concat([df[key].reset_index(drop=True), xn.regime_for_rows(df, g, STATIONS)], axis=1)

    def old_cols(df):
        return pd.concat([df[key].reset_index(drop=True), fx.regime_features(df.reset_index(drop=True), STATIONS)], axis=1)

    n_ev, n_no = common.merge(new_cols(df_ev), on=key), common.merge(new_cols(df_no), on=key)
    pd.testing.assert_frame_equal(n_ev, n_no)                  # label changes nothing: no leak
    o_ev, o_no = common.merge(old_cols(df_ev), on=key), common.merge(old_cols(df_no), on=key)
    c = "reg_frac_obs_snow_lowvis"
    assert not np.allclose(o_ev[c].to_numpy(), o_no[c].to_numpy())   # the old columns moved with the catalog


def test_corrected_frames_get_their_own_cache_key():
    df = pd.DataFrame({"station": ["AAA"], "issue": [T("2022-01-15 14:20")], "reg_ssp_mean": [1.0], "y_60": [0]})
    old = challenger._frame_sha(df, extra=True)
    df2 = df.copy()
    df2.attrs["x_version"] = xn.X_VERSION
    assert challenger._frame_sha(df2, extra=True) != old       # recipes reading the regime columns: new key
    assert challenger._frame_sha(df2) == challenger._frame_sha(df)   # recipes not reading them: same key (review fix)
    df3 = df2.copy()
    df3["reg_ssp_mean"] = 2.0                                  # regime values are part of the corrected key
    df3.attrs["x_version"] = xn.X_VERSION
    assert challenger._frame_sha(df3, extra=True) != challenger._frame_sha(df2, extra=True)


def test_v1_cache_key_is_the_same_on_plain_corrected_and_new_feature_frames():
    from squallnet import newfeatures as nf
    df = pd.DataFrame({"station": ["AAA"], "issue": [T("2022-01-15 14:20")], "y_60": [0], "rh_0_2km": [80.0]})
    plain = {w: df.copy() for w in challenger.DEV_WINTERS}
    corr = {w: d.assign(reg_ssp_mean=1.0) for w, d in plain.items()}
    for d in corr.values():
        d.attrs["x_version"] = xn.X_VERSION
    newf = {w: d.assign(**{c: 1.0 for c in nf.ALL_COLS}) for w, d in plain.items()}
    for d in newf.values():
        d.attrs["new_version"] = nf.VERSION
    f = challenger.fold_plan()[0]
    fn = challenger.CANDIDATES["v1"]
    keys = {challenger._cache_path("v1", f, 0, fr, fn) for fr in (plain, corr, newf)}
    assert len(keys) == 1
    fx_fn = challenger.CANDIDATES["lgbm_aux_x"]
    assert challenger._cache_path("lgbm_aux_x", f, 0, plain, fx_fn) != challenger._cache_path("lgbm_aux_x", f, 0, corr, fx_fn)
