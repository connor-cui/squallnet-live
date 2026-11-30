# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Features, targets and the LEAKAGE TEST on made-up data.

The leakage test builds features, then replaces every observation and every
HRRR row that would not exist yet at the issue time with random junk, and
requires the features to be exactly the same. A second test proves the
leakage test itself catches a builder that peeks ahead."""
import numpy as np
import pandas as pd
import pytest

from squallnet import dataset, features, hrrr, obs, thermo

T = lambda s: pd.Timestamp(s, tz="UTC")
STATIONS = pd.DataFrame({"station": ["AAA", "BBB", "CCC"], "lat": [42.0, 42.0, 45.0],
                         "lon": [-80.0, -81.0, -80.0]})


def metar_frame(station, start="2022-01-15 06:00", hours=12, seed=0):
    """Hourly routine METARs at :54 plus one special (SPECI) per 3 hours,
    as real stations report (the audit showed 15-min test data hid bugs)."""
    rng = np.random.default_rng(seed)
    routine = pd.date_range(pd.Timestamp(start, tz="UTC") + pd.Timedelta(minutes=54), periods=hours, freq="h")
    special = routine[::3] + pd.Timedelta(minutes=27)
    idx = routine.union(special)
    n = len(idx)
    return pd.DataFrame({"station": station, "tmpc": -2 + rng.normal(0, 0.8, n),
                         "dwpc": -4 + rng.normal(0, 0.5, n), "sknt": 10 + rng.normal(0, 2, n),
                         "drct": 280 + rng.normal(0, 10, n), "gust_kt": 20 + rng.normal(0, 3, n),
                         "vis_mi": np.clip(10 + rng.normal(0, 1, n), 0, 10),
                         "altim_hpa": 1010 + np.cumsum(rng.normal(0, 0.3, n)), "wx": ""}, index=idx)


def hrrr_points(stations, start="2022-01-15 00:00", hours=24, seed=0, wdir=None):
    rng = np.random.default_rng(seed)
    rows = []
    for s in stations:
        for c in pd.date_range(start, periods=hours, freq="h", tz="UTC"):
            for fh in range(1, 5):
                rows.append(dict(station=s, cycle=c, fh=fh, valid=c + pd.Timedelta(hours=fh),
                                 rh_0_2km=rng.uniform(50, 100), dthetae_0_2km=rng.uniform(-5, 5),
                                 wind_0_2km=rng.uniform(2, 20), tw2_c=rng.uniform(-8, 2),
                                 t850_c=rng.uniform(-20, -5),
                                 wdir_0_2km=rng.uniform(0, 360) if wdir is None else wdir,
                                 hrrr_vis_mi=rng.uniform(0.2, 10), hrrr_refc_dbz=rng.uniform(0, 40),
                                 hrrr_csnow=float(rng.integers(0, 2)), hrrr_prate=0.0))
    p = pd.DataFrame(rows)
    p["ssp"] = thermo.ssp(p.rh_0_2km, p.dthetae_0_2km, p.wind_0_2km, p.tw2_c)
    return p


def build(obs_by, pts, issue):
    return features.build_row("AAA", issue, obs_by, pts, features.neighbors_table(STATIONS))


OBS_COLS = ["tmpc", "dwpc", "sknt", "drct", "gust_kt", "vis_mi", "altim_hpa"]
HRRR_COLS = ["rh_0_2km", "dthetae_0_2km", "wind_0_2km", "tw2_c", "t850_c", "wdir_0_2km",
             "hrrr_vis_mi", "hrrr_refc_dbz", "hrrr_csnow", "hrrr_prate", "ssp"]


def scramble_after(issue, obs_by, pts, seed=1):
    """Replace everything not yet available at `issue` with junk, and add
    extra future rows. 'Not available' is defined here independently of the
    code under test: obs after issue; HRRR cycles later than issue - 75 min
    floored to the hour."""
    rng = np.random.default_rng(seed)
    o2 = {}
    for s, df in obs_by.items():
        d = df.copy()
        fut = d.index > issue
        for c in OBS_COLS:
            d.loc[fut, c] = rng.normal(0, 100, fut.sum())
        d.loc[fut, "wx"] = "+SN"
        extra = d.iloc[[0, 0, 0]].copy()
        extra.index = [issue + pd.Timedelta(minutes=m) for m in (1, 7, 33)]
        extra[OBS_COLS] = rng.normal(0, 100, (3, len(OBS_COLS)))
        o2[s] = pd.concat([d, extra]).sort_index()
    p2 = pts.copy()
    newest_ok = (issue - pd.Timedelta(minutes=75)).floor("h")
    unusable = p2["cycle"] > newest_ok
    for c in HRRR_COLS:
        p2.loc[unusable, c] = rng.normal(0, 100, unusable.sum())
    return o2, p2


def same(a, b):
    for k in a:
        va, vb = a[k], b[k]
        if isinstance(va, float) and np.isnan(va):
            if not (isinstance(vb, float) and np.isnan(vb)):
                return False, k
        elif va != vb:
            return False, k
    return True, None


ISSUES = ["2022-01-15 12:20", "2022-01-15 14:20", "2022-01-15 15:20"]


@pytest.mark.parametrize("issue", ISSUES)
def test_leakage_features_ignore_the_future(issue):
    issue = T(issue)
    obs_by = {s: metar_frame(s, seed=k) for k, s in enumerate(STATIONS.station)}
    pts = hrrr_points(STATIONS.station, wdir=270.0)       # BBB is upwind of AAA at every issue
    a = build(obs_by, pts, issue)
    assert a["up_n"] >= 1                                  # upstream group is active
    assert not np.isnan(a["dpres_60"]) and not np.isnan(a["ssp_max_3h"])
    o2, p2 = scramble_after(issue, obs_by, pts)
    ok, key = same(a, build(o2, p2, issue))
    assert ok, f"feature {key} changed when only future data changed"


@pytest.mark.parametrize("peek", ["station", "upstream", "hrrr_cycle", "hrrr_extra"])
def test_leakage_test_catches_each_kind_of_look_ahead(monkeypatch, peek):
    issue = T("2022-01-15 14:20")
    obs_by = {s: metar_frame(s, seed=k) for k, s in enumerate(STATIONS.station)}
    pts = hrrr_points(STATIONS.station, wdir=270.0)
    if peek == "station":
        orig = features.station_obs_features
        monkeypatch.setattr(features, "station_obs_features", lambda o, t: orig(o, t + pd.Timedelta(minutes=40)))
    elif peek == "upstream":
        orig = features.upstream_features
        monkeypatch.setattr(features, "upstream_features",
                            lambda tg, w, ob, nb, t, **k: orig(tg, w, ob, nb, t + pd.Timedelta(minutes=40), **k))
    elif peek == "hrrr_cycle":
        monkeypatch.setattr(hrrr.usable_cycle, "__defaults__", (0,))
    elif peek == "hrrr_extra":     # reads t850 from the newest cycle (not yet available)
        orig = features.hrrr_window_features

        def leaky(points, t, horizon_min=180):
            f = orig(points, t, horizon_min)
            newest = points[points["cycle"] == points["cycle"].max()]
            f["t850_c"] = float(newest["t850_c"].iloc[0])
            return f
        monkeypatch.setattr(features, "hrrr_window_features", leaky)
    a = build(obs_by, pts, issue)
    o2, p2 = scramble_after(issue, obs_by, pts)
    ok, _ = same(a, build(o2, p2, issue))
    assert not ok, f"leakage test failed to catch a {peek} look-ahead"

def test_hrrr_window_uses_usable_cycle_only():
    pts = hrrr_points(["AAA"])
    issue = T("2022-01-15 14:20")
    f = features.hrrr_window_features(pts, issue)
    used = pts[(pts.cycle == T("2022-01-15 13:00")) & (pts.valid >= T("2022-01-15 14:00"))
               & (pts.valid <= T("2022-01-15 17:20"))]
    assert f["ssp_max_3h"] == pytest.approx(used["ssp"].max())
    assert f["ssp_max_1h"] == pytest.approx(used[used.valid <= T("2022-01-15 15:20")]["ssp"].max())
    assert f["hrrr_vis_min_3h"] == pytest.approx(used["hrrr_vis_mi"].min())


def test_station_obs_features_with_hourly_reports():
    # routine at 12:54 and 13:54, a special at 13:20; issue 14:20
    idx = pd.DatetimeIndex([T("2022-01-15 12:54"), T("2022-01-15 13:20"), T("2022-01-15 13:54")])
    o = pd.DataFrame({"tmpc": [0.0, -1.0, -3.0], "dwpc": [-2, -2, -4.0], "sknt": [10, 15, 25.0],
                      "drct": [200, 250, 300.0], "gust_kt": [np.nan, np.nan, 35.0],
                      "vis_mi": [10, 3, 0.5], "altim_hpa": [1010, 1010.5, 1012.0],
                      "wx": ["", "-SN", "+SHSN"]}, index=idx)
    f = features.station_obs_features(o, T("2022-01-15 14:20"))
    assert f["vis_last"] == 0.5 and f["vis_min_60"] == 0.5
    assert f["dtemp_60"] == pytest.approx(-3.0)        # vs the 12:54 report (>= 45 min older)
    assert f["dpres_60"] == pytest.approx(2.0)
    assert f["wshift_60"] == pytest.approx(100.0)
    assert f["snow_60"] == 1.0 and f["gust_last"] == 35.0


def test_routine_only_reports_still_give_changes():
    idx = pd.DatetimeIndex([T("2022-01-15 10:54"), T("2022-01-15 11:54"), T("2022-01-15 12:54"),
                            T("2022-01-15 13:54")])
    o = pd.DataFrame({"tmpc": [1.0, 0.0, 0.0, -2.0], "dwpc": -4.0, "sknt": 12.0, "drct": [270, 270, 270, 320.0],
                      "gust_kt": np.nan, "vis_mi": 10.0, "altim_hpa": [1008, 1009, 1010, 1011.0], "wx": ""},
                     index=idx)
    f = features.station_obs_features(o, T("2022-01-15 14:20"))
    assert f["dtemp_60"] == pytest.approx(-2.0) and f["dpres_60"] == pytest.approx(1.0)
    assert f["wshift_60"] == pytest.approx(50.0) and f["dpres_180"] == pytest.approx(3.0)


def test_calm_wind_gives_no_wind_shift():
    idx = pd.DatetimeIndex([T("2022-01-15 12:54"), T("2022-01-15 13:54")])
    o = pd.DataFrame({"tmpc": 0.0, "dwpc": -4.0, "sknt": [0.0, 12.0], "drct": [0.0, 300.0],
                      "gust_kt": np.nan, "vis_mi": 10.0, "altim_hpa": 1010.0, "wx": ""}, index=idx)
    assert np.isnan(features.station_obs_features(o, T("2022-01-15 14:20"))["wshift_60"])


def test_upstream_uses_only_upwind_neighbors():
    nb = features.neighbors_table(STATIONS)
    issue = T("2022-01-15 14:20")
    obs_by = {s: metar_frame(s, seed=k) for k, s in enumerate(STATIONS.station)}
    obs_by["BBB"]["vis_mi"] = 0.25                   # BBB is west of AAA
    obs_by["BBB"]["wx"] = "SN"
    west = features.upstream_features("AAA", 270.0, obs_by, nb, issue)
    east = features.upstream_features("AAA", 90.0, obs_by, nb, issue)
    assert west["up_n"] == 1 and west["up_vis_min_60"] == 0.25 and west["up_n_snow_lowvis_60"] == 1
    assert east["up_n"] == 0

def test_has_snow_excludes_blowing_snow_only():
    s = pd.Series(["-SN", "+SHSN BR", "BLSN", "RA", "", "-SN BLSN"])
    assert obs.has_snow(s).tolist() == [True, True, False, False, False, True]


def test_visibility_strings():
    assert [obs.parse_visib(v) for v in ["10+", "1/4", "1 1/2", "M1/4", 3, None, "bad"]][:5] == \
        [10.0, 0.25, 1.5, 0.25, 3.0]
    assert np.isnan(obs.parse_visib(None)) and np.isnan(obs.parse_visib("bad"))


def test_live_json_drops_corrected_duplicates():
    t = 1642255500
    items = [{"icaoId": "KBUF", "obsTime": t, "temp": -3.0, "visib": 5, "wspd": 5, "wdir": 270},
             {"icaoId": "KBUF", "obsTime": t, "temp": -4.0, "visib": 4, "wspd": 5, "wdir": 270}]
    df = obs.from_aviationweather_json(items)
    assert len(df) == 1 and df.iloc[0].tmpc == -4.0


def test_aviationweather_json_parsing():
    items = [{"icaoId": "KBUF", "obsTime": 1642255500, "temp": -3.0, "dewp": -5.0, "wdir": "VRB",
              "wspd": 4, "wgst": None, "visib": "10+", "altim": 1012.3, "wxString": "-SN"}]
    df = obs.from_aviationweather_json(items)
    assert df.iloc[0].station == "BUF" and df.iloc[0].vis_mi == 10.0 and np.isnan(df.iloc[0].drct)
    assert df.index[0] == pd.Timestamp(1642255500, unit="s", tz="UTC")


def test_targets_and_in_event():
    cat = pd.DataFrame({"station": ["AAA", "AAA", "AAA"],
                        "drop_start": [T("2022-01-15 14:40"), T("2022-01-15 18:00"), T("2022-01-15 20:00")],
                        "onset": [T("2022-01-15 14:50"), T("2022-01-15 18:10"), T("2022-01-15 20:10")],
                        "end": [T("2022-01-15 15:30"), T("2022-01-15 18:40"), pd.NaT],
                        "strict": [True, False, True], "winter": 2021})
    iss = pd.DataFrame({"station": "AAA", "issue": [T("2022-01-15 14:05"), T("2022-01-15 15:05"),
                                                    T("2022-01-15 18:05"), T("2022-01-15 22:05")]})
    # (an unrecovered event counts as ongoing until onset + 90 min = 21:40)
    t = dataset.targets(iss, cat)
    assert t.loc[0, "tau_min"] == pytest.approx(45.0)
    assert t.loc[0, ["y_30", "y_60", "y_120", "y_180"]].tolist() == [0, 1, 1, 1]
    assert t["in_event"].tolist() == [False, True, True, False]   # 18:05 is inside the non-strict event
    assert t.loc[2, "tau_min"] == pytest.approx(125.0)              # next STRICT onset 20:10
    assert np.isinf(t.loc[3, "tau_min"]) and t.loc[3, "y_180"] == 0


def test_day_sample_weights_preserve_base_rate():
    cat = pd.DataFrame({"winter": 2021, "strict": True,
                        "onset": [T("2022-01-15 14:00"), T("2022-01-15 18:00"), T("2022-02-03 01:00")]})
    s = dataset.sample_days(cat, 2021, n_nonevent=20, seed=5)
    # 2 onset days, plus 2022-02-02 (its late issues forecast the 01:00 onset)
    assert (s["stratum"] == "event").sum() == 2 and s["event_day"].sum() == 3
    assert set(s.loc[s["stratum"] == "pre_onset", "day"].dt.strftime("%Y-%m-%d")) == {"2022-02-02"}
    assert s["weight"].sum() == pytest.approx(len(dataset.winter_days(2021)))
    assert dataset.sample_days(cat, 2021, 20, 5).equals(s)
    # the random draw is the original design's draw (pre-onset days only change stratum)
    rand = set(s.loc[s["stratum"] == "random", "day"])
    assert len(rand) >= 19 and not rand & set(s.loc[s["stratum"] != "random", "day"])


def test_first_winter_sample_starts_after_hrrr_v4():
    cat = pd.DataFrame({"winter": 2020, "strict": True,
                        "onset": [T("2020-11-20 14:00"), T("2021-01-10 18:00")]})   # Nov event: no HRRR v4
    s = dataset.sample_days(cat, 2020, n_nonevent=30, seed=1)
    assert s["day"].min() >= T("2020-12-03")
    assert s["event_day"].sum() == 1
    assert s["weight"].sum() == pytest.approx(len(dataset.winter_days(2020)))
    assert len(dataset.winter_days(2020)) == len(dataset.winter_days(2020, hrrr_only=False)) - 32


def test_station_outage_rows_are_not_negatives():
    cat = pd.DataFrame({"station": ["AAA"], "drop_start": [T("2022-01-15 20:40")], "onset": [T("2022-01-15 20:50")],
                        "end": [T("2022-01-15 21:30")], "strict": [True], "winter": 2021})
    iss = pd.DataFrame({"station": "AAA", "issue": [T("2022-01-15 10:20"), T("2022-01-15 14:20")]})
    hours = pd.date_range("2022-01-15", periods=24, freq="h", tz="UTC")
    frac = np.where((hours >= T("2022-01-15 15:00")) & (hours < T("2022-01-15 17:00")), 0.0, 1.0)  # outage
    cov = pd.DataFrame({"station": "AAA", "hour": hours, "frac": frac})
    t = dataset.targets(iss, cat, coverage=cov)
    assert t["label_ok"].tolist() == [True, False]


def test_cached_station_features_give_identical_rows():
    obs_by = {s: metar_frame(s, seed=k) for k, s in enumerate(STATIONS.station)}
    pts = hrrr_points(STATIONS.station, wdir=270.0)
    nb = features.neighbors_table(STATIONS)
    for issue in [T(i) for i in ISSUES]:
        of = features.obs_features_at(issue, obs_by)
        for s in STATIONS.station:
            a = features.build_row(s, issue, obs_by, pts, nb)
            b = features.build_row(s, issue, obs_by, pts, nb, obs_feats=of)
            ok, key = same(a, b)
            assert ok, (s, issue, key)

def test_day_sample_skips_days_without_label_data():
    cat = pd.DataFrame({"winter": 2021, "strict": True, "onset": [T("2022-01-15 14:00"), T("2021-12-10 03:00")]})
    hours = pd.date_range("2021-11-01", "2022-04-01", freq="h", tz="UTC", inclusive="left")
    frac = np.where(hours < T("2022-01-01"), 0.0, 1.0)        # no visibility Nov-Dec
    cov = pd.DataFrame({"station": "AAA", "hour": hours, "frac": frac})
    s = dataset.sample_days(cat, 2021, n_nonevent=200, seed=3, coverage=cov)
    assert s["day"].min() >= T("2022-01-01")
    assert s["event_day"].sum() == 1                            # the Dec event day has no label data
    assert s["weight"].sum() == pytest.approx(90)               # Jan-Mar 2022 = 90 usable days

# AI-assisted (Claude), 2026-11-27, see ai_log.md (leakage-test gaps from the audit)
def _obs(times, vis):
    idx = pd.DatetimeIndex(pd.to_datetime(times, utc=True), name="valid")
    n = len(idx)
    return pd.DataFrame({"vis_mi": vis, "sknt": [10.0] * n, "gust_kt": [np.nan] * n, "tmpc": [-2.0] * n,
                         "dwpc": [-4.0] * n, "wx": ["SN"] * n, "drct": [270.0] * n,
                         "altim_hpa": [1010.0] * n}, index=idx)


def test_reports_in_the_last_ten_minutes_are_never_used():
    from squallnet import features
    issue = T("2022-01-15 14:20")
    base = _obs(["2022-01-15 12:51", "2022-01-15 13:51", "2022-01-15 14:05"], [10.0, 10.0, 8.0])
    late = pd.concat([base, _obs(["2022-01-15 14:12", "2022-01-15 14:17", "2022-01-15 14:20"], [0.25] * 3)])
    a = features.station_obs_features(base, issue)
    b = features.station_obs_features(late, issue)
    assert a == b or all((x == y) or (np.isnan(x) and np.isnan(y)) for x, y in zip(a.values(), b.values()))
    assert a["vis_last"] == 8.0
    # the precomputed obs_feats path used by the pipeline and live gives the same row
    nb = features.neighbors_table(pd.DataFrame({"station": ["AAA"], "lat": [42.0], "lon": [-80.0]}))
    r1 = features.build_row("AAA", issue, {"AAA": late}, {}, nb)
    r2 = features.build_row("AAA", issue, {"AAA": late}, {}, nb,
                            obs_feats=features.obs_features_at(issue, {"AAA": late}))
    ok, key = same({k: v for k, v in r1.items() if k in features.STATION_TRIGGER},
                   {k: v for k, v in r2.items() if k in features.STATION_TRIGGER})   # NaN-aware (2026-11-30)
    assert ok, key


def test_no_target_or_bookkeeping_column_is_a_model_input():
    from squallnet import features
    from squallnet.model import ModelConfig
    banned = {"tau_min", "in_event", "label_ok", "weight", "event_day", "stratum", "winter", "station", "issue"}
    banned |= {f"y_{h}" for h in dataset.HORIZONS} | {f"yhc_{h}" for h in dataset.HORIZONS}
    cfg = ModelConfig()
    assert not banned & (set(features.ALL) | set(cfg.ingredients) | set(cfg.trigger_columns()))


# --- AI-assisted (Claude), 2026-11-30, see ai_log.md -------------------------
# The array-based station_obs_features and the per-cycle HRRR lookup are speed
# changes only. These tests pin them to a frozen copy of the earlier pandas code.

def _reference_old(o, t_last, col):
    old = o.loc[t_last - pd.Timedelta(minutes=features.REF_MAX_AGE):
                t_last - pd.Timedelta(minutes=features.REF_MIN_AGE), col].dropna()
    return old.iloc[-1] if len(old) else np.nan


def station_obs_features_old(obs_df, issue):
    """The pandas implementation used until 2026-11-30, unchanged."""
    f = dict.fromkeys(features.STATION_TRIGGER, np.nan)
    cut = issue - pd.Timedelta(minutes=features.OBS_CUTOFF_MIN)
    o = obs_df.loc[issue - pd.Timedelta(minutes=features.REF_MAX_AGE + features.WINDOW_MIN): cut]
    win = o.loc[issue - pd.Timedelta(minutes=features.WINDOW_MIN): cut]
    if len(win) == 0:
        return f
    t_last = win.index[-1]
    last = win.iloc[-1]
    f["vis_last"] = last.vis_mi
    f["vis_min_60"] = win["vis_mi"].min()
    f["wind_last"] = last.sknt
    f["gust_last"] = last.gust_kt if pd.notna(last.gust_kt) else last.sknt
    f["dewdep_last"] = last.tmpc - last.dwpc
    f["snow_60"] = float(obs.has_snow(win["wx"]).any())
    ref_t = _reference_old(o, t_last, "tmpc")
    f["dtemp_60"] = last.tmpc - np.nanmax([ref_t, *win["tmpc"].to_numpy(float)]) if pd.notna(last.tmpc) else np.nan
    calm = lambda d, s: np.nan if (pd.isna(s) or s < 3) else d
    f["wshift_60"] = features._angle_diff(calm(last.drct, last.sknt),
                                          calm(_reference_old(o, t_last, "drct"), _reference_old(o, t_last, "sknt")))
    a_ref = _reference_old(o, t_last, "altim_hpa")
    f["dpres_60"] = last.altim_hpa - a_ref if pd.notna(last.altim_hpa) else np.nan
    a3 = o.loc[t_last - pd.Timedelta(minutes=200): t_last - pd.Timedelta(minutes=160), "altim_hpa"].dropna()
    f["dpres_180"] = last.altim_hpa - a3.iloc[-1] if len(a3) and pd.notna(last.altim_hpa) else np.nan
    return f


def _messy_metars(seed):
    """Irregular times (gaps, duplicates, specials), NaNs in every column, calm winds."""
    rng = np.random.default_rng(seed)
    n = 120
    t = T("2022-01-15 00:00") + pd.to_timedelta(np.sort(rng.integers(0, 24 * 60, n)), unit="min")
    df = pd.DataFrame({"tmpc": rng.normal(-3, 2, n), "dwpc": rng.normal(-6, 2, n),
                       "sknt": rng.choice([0, 2, 5, 12, 25], n).astype(float), "drct": rng.uniform(0, 360, n),
                       "gust_kt": rng.choice([np.nan, 30.0], n), "vis_mi": rng.choice([10, 3, 1, 0.25], n),
                       "altim_hpa": 1010 + rng.normal(0, 2, n),
                       "wx": rng.choice(["", "-SN", "BLSN", "+SHSN", None], n)}, index=t)
    for c in ("tmpc", "dwpc", "sknt", "drct", "vis_mi", "altim_hpa"):
        df.loc[rng.random(n) < 0.15, c] = np.nan
    return df


@pytest.mark.parametrize("seed", range(6))
def test_array_obs_features_equal_the_old_pandas_code(seed):
    df = _messy_metars(seed)
    arr = features.ObsArrays.from_frame(df)
    issues = [T("2022-01-15 00:00") + pd.Timedelta(minutes=int(m)) for m in range(0, 26 * 60, 7)]
    issues += list(df.index[::5] + pd.Timedelta(minutes=features.OBS_CUTOFF_MIN))   # report exactly at the cut
    for issue in issues:
        old = station_obs_features_old(df, issue)
        for new in (features.station_obs_features(df, issue), features.station_obs_features(arr, issue)):
            ok, key = same(old, new)
            assert ok, f"{key} differs at {issue}: {old[key]} vs {new[key]}"


def hrrr_window_features_old(points, issue, horizon_min=180):
    """The pandas implementation used until 2026-11-30, unchanged."""
    f = dict.fromkeys(features.INGREDIENTS + [c for c in features.BASELINE if c != "persist_vis_min_60"]
                      + features.EXTRA + ["wdir_0_2km"], np.nan)
    if points is None or len(points) == 0:
        return f
    cyc = pd.Timestamp(hrrr.usable_cycle(issue.to_pydatetime()))
    p = points[points["cycle"] == cyc]
    p = p[(p["valid"] >= issue.floor("h")) & (p["valid"] <= issue + pd.Timedelta(minutes=horizon_min))]
    if p.empty:
        return f
    row = p.loc[(p["valid"] - (issue + pd.Timedelta(minutes=60))).abs().idxmin()]
    f["instability"] = -row["dthetae_0_2km"]
    for c in ("rh_0_2km", "wind_0_2km", "tw2_c", "t850_c", "wdir_0_2km"):
        f[c] = row[c]
    h1 = p[p["valid"] <= issue + pd.Timedelta(minutes=60)]
    f["ssp_max_3h"] = p["ssp"].max()
    f["ssp_max_1h"] = h1["ssp"].max()
    f["hrrr_vis_min_1h"] = h1["hrrr_vis_mi"].min()
    f["hrrr_vis_min_3h"] = p["hrrr_vis_mi"].min()
    f["hrrr_refc_max_3h"] = p["hrrr_refc_dbz"].max()
    f["hrrr_csnow_max_3h"] = p["hrrr_csnow"].max()
    for r_km in (10, 25):
        if f"hrrr_vis_n{r_km}_mi" in p:
            f[f"hrrr_vis_min_1h_n{r_km}"] = h1[f"hrrr_vis_n{r_km}_mi"].min()
            f[f"hrrr_vis_min_3h_n{r_km}"] = p[f"hrrr_vis_n{r_km}_mi"].min()
    if "hrrr_refc_n25_dbz" in p:
        f["hrrr_refc_max_3h_n25"] = p["hrrr_refc_n25_dbz"].max()
        f["hrrr_csnow_max_3h_n25"] = p["hrrr_csnow_n25"].max()
    return f


@pytest.mark.parametrize("nbhd", [False, True])
def test_array_hrrr_window_equals_the_old_pandas_code(nbhd):
    rng = np.random.default_rng(3)
    pts = hrrr_points(STATIONS.station, seed=3)
    pts = pd.concat([pts, pts.iloc[:5]], ignore_index=True)        # duplicate rows: ties keep the same order
    for c in ("ssp", "hrrr_vis_mi", "rh_0_2km"):                    # missing values
        pts.loc[rng.random(len(pts)) < 0.2, c] = np.nan
    if nbhd:
        for c in ("hrrr_vis_n10_mi", "hrrr_vis_n25_mi", "hrrr_refc_n25_dbz", "hrrr_csnow_n25"):
            pts[c] = np.where(rng.random(len(pts)) < 0.1, np.nan, rng.uniform(0, 10, len(pts)))
    idx = features.index_points(pts)
    for s in STATIONS.station:
        for issue in [T("2022-01-15 00:20") + pd.Timedelta(hours=h) for h in range(0, 26)]:
            old = hrrr_window_features_old(pts[pts.station == s], issue)
            for new in (features.hrrr_window_features(pts[pts.station == s], issue),
                        features.hrrr_window_features(idx[s], issue)):
                ok, key = same(old, new)
                assert ok, f"{key} differs for {s} at {issue}: {old[key]} vs {new[key]}"
