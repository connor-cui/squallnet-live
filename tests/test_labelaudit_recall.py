# AI-assisted (Claude), 2026-12-07, see ai_log.md
"""Second rater, Gwet's AC1, pool sizes and the recall estimate, on made-up inputs."""
import json

import numpy as np
import pandas as pd
import pytest

from squallnet import config, labelaudit as la
from test_labelaudit import LV, audit_dirs, fake_catalog, fake_coverage  # noqa: F401


def test_gwet_ac1_known_values_and_rare_category_stability():
    a = pd.Series(["squall"] * 10)
    assert la.gwet_ac1(a, a) == pytest.approx(1.0)
    # Gwet (2008) motivation: with one dominant category kappa collapses, AC1 does not
    x = pd.Series(["not_squall"] * 18 + ["squall", "not_squall"])
    y = pd.Series(["not_squall"] * 18 + ["not_squall", "squall"])
    assert la._kappa(x, y) < 0 and la.gwet_ac1(x, y) > 0.85
    # hand value: pa = 0.5; pi = (0.75, 0.25, 0) over 3 categories -> pe = (2 * 0.1875) / 2 = 0.1875;
    # AC1 = (0.5 - 0.1875) / (1 - 0.1875) = 0.3846
    assert la.gwet_ac1(pd.Series(["squall", "not_squall"]), pd.Series(["squall", "squall"])) == pytest.approx(0.3125 / 0.8125)


def test_draw_records_pool_sizes():
    cat = fake_catalog()
    m, sk = la.draw(cat, fake_coverage(), ["AAA", "BBB", "CCC"], seed=11, n_events=10, n_nonstrict=6,
                    n_random=8, label_version=LV)
    pool = m.attrs["pool_sizes"]
    dev = cat[pd.to_datetime(cat["onset"], utc=True).map(lambda t: config.winter_of(t.to_pydatetime())) < 2025]
    assert pool["event"] == int(dev["strict"].sum()) and pool["nonstrict"] == int((~dev["strict"]).sum())
    assert 0 < pool["random_station_hours"] <= len(fake_coverage())
    assert pool["drawn"] == {"event": 10, "nonstrict": 6, "random": 8}
    # the vectorised far-from mask agrees with the per-item check
    cov = fake_coverage().head(400)
    on = cat.assign(onset=pd.to_datetime(cat["onset"], utc=True))
    by = {s: g["onset"].dt.tz_convert(None).to_numpy("datetime64[m]") for s, g in on.groupby("station")}
    fast = la._far_mask(cov["station"], cov["hour"], by, 3.0)
    slow = [la._far_from(s, pd.Timestamp(t).tz_convert(None), by, 3.0) for s, t in zip(cov["station"], cov["hour"])]
    assert fast.tolist() == slow


def test_recall_estimate_formula_and_upper_bound():
    pool = {"event": 100, "nonstrict": 300, "random_station_hours": 100000,
            "drawn": {"event": 50, "nonstrict": 50, "random": 50}, "radar_skipped": {"event": 0, "nonstrict": 0, "random": 0}}
    bk = {"event": {"squall": 40, "not_squall": 10}, "nonstrict": {"squall": 5, "not_squall": 45},
          "random": {"squall": 0, "not_squall": 50}}
    r = la.recall_estimate(bk, pool)
    assert r["recall"] == pytest.approx(80 / (80 + 30)) and not r["upper_bound_only"]
    lo, hi = r["ci95"]
    assert lo < r["recall"] < hi
    # without random items the estimate is flagged as an upper bound
    r2 = la.recall_estimate({k: bk[k] for k in ("event", "nonstrict")}, pool)
    assert r2["upper_bound_only"] and r2["recall"] == pytest.approx(80 / 110)
    # radar skips shrink the pool the sample stands for
    pool_s = dict(pool, radar_skipped={"event": 0, "nonstrict": 50, "random": 0})
    assert la.recall_estimate(bk, pool_s)["recall"] == pytest.approx(80 / (80 + 15))
    assert not la.recall_estimate({"event": bk["event"]}, pool)["available"]


def test_second_rater_flow_and_results(audit_dirs):  # noqa: F811
    cat = fake_catalog()
    cat_p = config.PROCESSED / "catalog_final.parquet"
    cat.to_parquet(cat_p, index=False)
    m, sk = la.draw(cat, fake_coverage(), ["AAA", "BBB", "CCC"], seed=4, n_events=4, n_nonstrict=3,
                    n_random=3, label_version=LV)
    rec = la.write_draw(m, sk, 4, {}, cat_p)
    assert rec["pool_sizes"]["drawn"]["random"] == 3
    assert "AAA" not in la.audit_paths()["record"].read_text()          # still no event information
    ids = m["blind_id"].tolist()
    truth = dict(zip(m["blind_id"], np.where(m["kind"] == "event", "squall", "not_squall")))
    for i in ids:
        la.record_verdict(i, truth[i])
    with pytest.raises(ValueError, match="rater"):
        la.record_verdict(ids[0], "squall", rater="claude")
    la.record_verdict(ids[0], "unsure", rater="b")
    r = la.results(claude=pd.DataFrame(columns=["station", "onset", "verdict", "round"]))
    assert r["rater_b"] == {"complete": False, "n_judged": 1, "n_ids": len(ids)}
    for i in ids[1:]:
        la.record_verdict(i, truth[i], rater="b")
    r = la.results(claude=pd.DataFrame(columns=["station", "onset", "verdict", "round"]))
    assert r["rater_b"]["complete"] and r["rater_b"]["all"]["n"] == len(ids)
    assert r["rater_b"]["all"]["percent_agreement"] == pytest.approx((len(ids) - 1) / len(ids))
    assert r["recall"]["available"] and r["recall"]["recall"] == pytest.approx(1.0)
    assert json.loads(la.audit_paths()["results"].read_text())["rater_b"]["complete"]


def test_cli_rater_flag(audit_dirs, capsys):  # noqa: F811
    from squallnet import cli
    cat = fake_catalog()
    cat_p = config.PROCESSED / "catalog_final.parquet"
    cat.to_parquet(cat_p, index=False)
    m, sk = la.draw(cat, None, [], seed=3, n_events=2, label_version=LV)
    la.write_draw(m, sk, 3, {}, cat_p)
    cli.main(["label-audit-verdict", "--id", "C001", "--verdict", "squall", "--rater", "b"])
    assert "rater b" in capsys.readouterr().out
    assert la.audit_paths()["verdicts_b"].exists() and not la.audit_paths()["verdicts"].exists()


def test_recall_window_scaling_and_no_decided_verdicts():
    # review fixes 2026-12-08 (AI-assisted (Claude), see ai_log.md)
    pool = {"event": 100, "nonstrict": 300, "random_station_hours": 100000, "random_hours_before_clear_rule": 130000,
            "drawn": {"event": 50, "nonstrict": 50, "random": 50},
            "radar_skipped": {"event": 0, "nonstrict": 0, "random": 0}}
    bk = {"event": {"squall": 40, "not_squall": 10}, "nonstrict": {"squall": 5, "not_squall": 45},
          "random": {"squall": 1, "not_squall": 49}}
    r60 = la.recall_estimate(bk, pool)
    r120 = la.recall_estimate(bk, pool, random_window_min=120)
    # a 120-min window counts each missed onset twice as often, so the random term halves
    assert r60["estimated_true_squalls"]["random"] == pytest.approx(2 * r120["estimated_true_squalls"]["random"])
    assert r60["random_hours_excluded_near_drops"] == 30000
    r0 = la.recall_estimate({**bk, "nonstrict": {"squall": 0, "not_squall": 0}}, pool)
    assert not r0["available"] and "nonstrict" in r0["why"]
