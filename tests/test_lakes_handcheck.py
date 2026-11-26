# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Lake-sector geometry and hand-check sampling on made-up inputs."""
import json

import numpy as np
import pandas as pd
import pytest

from squallnet import config, handcheck, lakes


def square_lake(lon0, lat0, half_deg, name="Lake Erie"):
    ring = [[lon0 - half_deg, lat0 - half_deg], [lon0 + half_deg, lat0 - half_deg],
            [lon0 + half_deg, lat0 + half_deg], [lon0 - half_deg, lat0 + half_deg],
            [lon0 - half_deg, lat0 - half_deg]]
    return {"type": "Feature", "properties": {"name": name},
            "geometry": {"type": "Polygon", "coordinates": [ring]}}


@pytest.fixture
def lake_file(tmp_path):
    # A 0.4-degree square lake centered 0.5 degrees west of (42N, 80W): its east
    # shore is ~0.3 deg (~25 km) west of the station.
    gj = {"type": "FeatureCollection",
          "features": [square_lake(-80.5, 42.0, 0.2),
                       square_lake(-70.0, 30.0, 0.2, name="Not A Great Lake")]}
    p = tmp_path / "lakes.geojson"
    p.write_text(json.dumps(gj))
    return p


def test_load_filters_to_great_lakes(lake_file):
    polys = lakes.load_lake_polygons(lake_file)
    assert [n for n, _ in polys] == ["Lake Erie"]


def test_station_east_of_lake_has_west_sector(lake_file):
    polys = lakes.load_lake_polygons(lake_file)
    arcs = lakes.merge_arcs(lakes.lake_bearings(42.0, -80.0, polys))
    assert len(arcs) == 1
    a, b = arcs[0]
    assert a < 270 < b and (b - a) < 90


def test_far_station_has_no_sector(lake_file):
    polys = lakes.load_lake_polygons(lake_file)
    assert lakes.lake_bearings(42.0, -78.0, polys) == []  # ~200 km away


def test_hole_is_not_lake():
    outer = np.array([[0, 0], [4, 0], [4, 4], [0, 4], [0, 0]], float)
    hole = np.array([[1, 1], [3, 1], [3, 3], [1, 3], [1, 1]], float)
    polys = [("Lake Erie", [outer, hole])]
    hit = lakes.in_lakes(np.array([0.5, 2.0]), np.array([0.5, 2.0]), polys)
    assert hit.tolist() == [True, False]


def test_merge_arcs_wraps_through_north():
    arcs = lakes.merge_arcs([350.0, 355.0, 0.0, 5.0, 90.0])
    assert (347.5, 7.5) in arcs and (87.5, 92.5) in arcs


def test_sector_round_trip():
    s = json.dumps([[250.0, 290.0]])
    assert lakes.parse_sector(s) == [(250.0, 290.0)]
    assert lakes.parse_sector("[]") is None


def fake_catalog(version="v1"):
    rows = []
    for w in range(2020, 2027):
        for k in range(10):
            rows.append(dict(station=f"S{k}", onset=pd.Timestamp(f"{w + 1}-01-{k + 1:02d} 12:00", tz="UTC"),
                             event_class="squall" if k < 8 else "lake_effect",
                             min_vis_mi=0.25, n_signals=3, label_version=version))
    return pd.DataFrame(rows)


def test_sample_never_draws_holdout_or_live():
    s = handcheck.sample_events(fake_catalog(), n=1000, seed=1)
    winters = {config.winter_of(t.to_pydatetime()) for t in s["onset"]}
    assert winters <= set(config.HANDCHECK_WINTERS)
    assert 2025 not in winters and 2026 not in winters
    assert set(s["event_class"]) == {"squall"}
    assert len(s) == 8 * len(config.HANDCHECK_WINTERS)


def test_sample_is_reproducible():
    cat = fake_catalog()
    assert handcheck.sample_events(cat, 5, 7).equals(handcheck.sample_events(cat, 5, 7))
    assert not handcheck.sample_events(cat, 5, 7).equals(handcheck.sample_events(cat, 5, 8))


def _session(cat_path, tmp_path, answers, seed=3, n=10):
    it = iter(answers)
    handcheck.run_interactive(cat_path, tmp_path / "queue.csv", tmp_path / "handcheck.csv",
                              n=n, seed=seed, ask=lambda _: next(it), show=lambda *_: None)


def test_queue_is_fixed_quitting_cannot_skip_an_event(tmp_path):
    cp = tmp_path / "catalog.parquet"
    fake_catalog().to_parquet(cp)
    _session(cp, tmp_path, ["y", "", "q"])                     # judge #1, quit at #2
    _session(cp, tmp_path, ["n", "hard case", "q"], seed=99)   # new seed is ignored
    h = handcheck.load_handcheck(tmp_path / "handcheck.csv")
    q = pd.read_csv(tmp_path / "queue.csv")
    assert h["queue_order"].tolist() == [1, 2]                 # #2 came back, not skipped
    assert (q["sample_seed"] == 3).all() and len(q) == 10
    assert h["station"].tolist() == q["station"].head(2).tolist()


def test_precision_counts_only_current_label_version(tmp_path):
    cp = tmp_path / "catalog.parquet"
    fake_catalog("v1").to_parquet(cp)
    _session(cp, tmp_path, ["y", "", "n", "", "u", "", "q"])
    fake_catalog("v2").to_parquet(cp)                         # label revised
    _session(cp, tmp_path, ["y", "", "q"], seed=4)
    h = handcheck.load_handcheck(tmp_path / "handcheck.csv")
    q = pd.read_csv(tmp_path / "queue.csv")
    p1 = handcheck.precision_first(h, q, "v1", 50)
    assert (p1["judged"], p1["true_squalls"], p1["unjudged"]) == (3, 1, 7)
    p2 = handcheck.precision_first(h, q, "v2", 50)
    assert (p2["judged"], p2["true_squalls"]) == (1, 1) and p2["precision"] == 1.0


def test_mixed_version_catalog_is_refused(tmp_path):
    cp = tmp_path / "catalog.parquet"
    pd.concat([fake_catalog("v1"), fake_catalog("v2")]).to_parquet(cp)
    with pytest.raises(ValueError):
        _session(cp, tmp_path, ["q"])


def test_radar_links_round_to_5_min():
    links = handcheck.radar_links(pd.Timestamp("2022-03-28 18:07", tz="UTC"), offsets_min=(0,))
    assert links[0].endswith("n0q_202203281805.png") and "/2022/03/28/" in links[0]


def test_holdout_guard():
    with pytest.raises(config.HoldoutAccessError):
        config.assert_not_holdout([2024, 2025])
    config.assert_not_holdout([2020, 2024])
    assert config.split_of(pd.Timestamp("2026-01-10").to_pydatetime()) == "holdout"
    assert config.split_of(pd.Timestamp("2024-11-01").to_pydatetime()) == "g2_check"
    assert config.winter_of(pd.Timestamp("2024-06-01").to_pydatetime()) is None


def test_side_queue_groups_and_record_verdict(tmp_path):
    rows = []
    for k in range(30):
        rows.append(dict(station=f"S{k}", onset=pd.Timestamp(f"2022-01-{k % 28 + 1:02d} 12:00", tz="UTC"),
                         event_class="other" if k < 20 else "squall", recovered=k < 10, n_signals=1 if k < 10 else 2,
                         label_version="v1", min_vis_mi=0.3))
    rows.append({**rows[0], "onset": pd.Timestamp("2026-01-05 12:00", tz="UTC")})       # holdout: never sampled
    q = handcheck.make_side_queue(pd.DataFrame(rows), n_each=5, seed=1)
    assert q["group"].value_counts().to_dict() == {"near_signals": 5, "near_recovery": 5}
    assert all(pd.Timestamp(t).year < 2026 for t in q["onset"])
    handcheck.record_verdict(tmp_path / "side.csv", next(q.itertuples(index=False)), "squall", "band at +0")
    h = handcheck.load_handcheck(tmp_path / "side.csv")
    assert h.loc[0, "verdict"] == "squall" and h.loc[0, "note"] == "band at +0"
    with pytest.raises(ValueError):
        handcheck.record_verdict(tmp_path / "side.csv", next(q.itertuples(index=False)), "maybe")