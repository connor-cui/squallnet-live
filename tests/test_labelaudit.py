# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""Connor's label-audit mode, on made-up inputs only."""
import json

import numpy as np
import pandas as pd
import pytest

from squallnet import config, labelaudit as la

T = lambda s: pd.Timestamp(s, tz="UTC")
LV = "final-test"


@pytest.fixture
def audit_dirs(tmp_path, monkeypatch):
    for name in ("PROCESSED", "INTERIM", "RESULTS"):
        d = tmp_path / name.lower()
        d.mkdir()
        monkeypatch.setattr(config, name, d)
    return tmp_path


def fake_catalog():
    rows = []
    rng = np.random.default_rng(1)
    for w in (2020, 2021, 2022, 2023, 2024, 2025):          # 2025 = holdout, must never be drawn
        for k in range(12):
            on = T(f"{w}-12-01 00:00") + pd.Timedelta(hours=int(rng.integers(0, 24 * 90)))
            rows.append({"station": ["AAA", "BBB", "CCC"][k % 3], "onset": on, "strict": k % 2 == 0,
                         "event_class": "squall" if k % 2 == 0 else "other", "label_version": LV})
    return pd.DataFrame(rows)


def fake_coverage():
    hours = pd.date_range("2020-11-01", "2025-03-31", freq="6h", tz="UTC")
    hours = hours[hours.month.isin([11, 12, 1, 2, 3])]
    return pd.DataFrame({"station": np.repeat(["AAA", "BBB", "CCC"], len(hours)),
                         "hour": list(hours) * 3, "frac": 1.0})


def test_draw_counts_kinds_ids_and_development_winters_only():
    cat = fake_catalog()
    m, sk = la.draw(cat, fake_coverage(), ["AAA", "BBB", "CCC"], seed=11, n_events=10, n_nonstrict=6,
                    n_random=8, label_version=LV)
    assert m["kind"].value_counts().to_dict() == {"event": 10, "random": 8, "nonstrict": 6}
    assert list(m["blind_id"]) == [f"C{k:03d}" for k in range(1, 25)]
    winters = pd.to_datetime(m["onset"], utc=True).map(lambda t: config.winter_of(t.to_pydatetime()))
    assert set(winters) <= set(config.HANDCHECK_WINTERS) and 2025 not in set(winters)
    assert (m.loc[m["kind"] == "event", "strict"]).all() and not m.loc[m["kind"] != "event", "strict"].any()
    # random times are at least 3 h from every catalogued drop at that station
    on = cat.assign(onset=pd.to_datetime(cat["onset"], utc=True))
    for r in m[m["kind"] == "random"].itertuples():
        t = pd.Timestamp(r.onset)
        gap = (on.loc[on["station"] == r.station, "onset"] - t).abs().min()
        assert gap > pd.Timedelta(hours=3)
    # same seed, same draw; the order is shuffled across kinds
    m2, _ = la.draw(cat, fake_coverage(), ["AAA", "BBB", "CCC"], seed=11, n_events=10, n_nonstrict=6,
                    n_random=8, label_version=LV)
    pd.testing.assert_frame_equal(m, m2)
    assert m["kind"].head(10).nunique() > 1


def test_draw_refuses_other_labels_and_short_pools_and_skips_missing_radar():
    cat = fake_catalog()
    with pytest.raises(SystemExit, match="not the frozen label"):
        la.draw(cat, None, [], seed=1, n_events=3)                         # default = final-df7aa4e7ceb3
    with pytest.raises(SystemExit, match="only"):
        la.draw(cat, None, [], seed=1, n_events=500, label_version=LV)
    with pytest.raises(SystemExit, match="coverage"):
        la.draw(cat, None, [], seed=1, n_events=2, n_random=2, label_version=LV)
    blank = set(pd.to_datetime(cat["onset"], utc=True).iloc[::4])
    m, sk = la.draw(cat, None, [], seed=1, n_events=10, label_version=LV, has_radar=lambda t: t not in blank)
    assert len(m) == 10 and len(sk) > 0
    assert not set(pd.to_datetime(m["onset"], utc=True)) & blank


def test_write_draw_keeps_the_map_hidden_and_draws_once(audit_dirs):
    cat = fake_catalog()
    cat_p = config.PROCESSED / "catalog_final.parquet"
    cat.to_parquet(cat_p, index=False)
    m, sk = la.draw(cat, None, [], seed=5, n_events=6, n_nonstrict=2, label_version=LV)
    rec = la.write_draw(m, sk, 5, {"events": 6, "nonstrict": 2}, cat_p)
    p = la.audit_paths()
    assert p["map"].parent == config.INTERIM / "label_audit"              # data/interim is gitignored
    assert list(pd.read_csv(p["ids"]).columns) == ["blind_id"]             # the public list shows ids only
    text = p["record"].read_text()
    assert rec["seed"] == 5 and "AAA" not in text and "onset" not in text  # no event information
    with pytest.raises(SystemExit, match="drawn once"):
        la.write_draw(m, sk, 5, {}, cat_p)


def test_verdicts_in_order_then_results_with_agreement(audit_dirs):
    cat = fake_catalog()
    cat_p = config.PROCESSED / "catalog_final.parquet"
    cat.to_parquet(cat_p, index=False)
    m, sk = la.draw(cat, None, [], seed=7, n_events=4, n_nonstrict=2, label_version=LV)
    la.write_draw(m, sk, 7, {}, cat_p)
    with pytest.raises(ValueError, match="judge in order"):
        la.record_verdict("C002", "squall")
    with pytest.raises(ValueError, match="verdict must be"):
        la.record_verdict("C001", "maybe")
    la.record_verdict("C001", "squall")
    with pytest.raises(ValueError, match="already judged"):
        la.record_verdict("C001", "not_squall")
    with pytest.raises(SystemExit, match="finish judging"):
        la.results()
    verdicts = {}
    for i in m["blind_id"][1:]:
        kind = m.loc[m["blind_id"] == i, "kind"].iloc[0]
        verdicts[i] = "squall" if kind == "event" else "not_squall"
        la.record_verdict(i, verdicts[i])
    verdicts["C001"] = "squall"
    # Claude judged two of the drawn events earlier: one the same way, one differently
    ev = m[m["kind"] == "event"].head(2)
    claude = pd.DataFrame({"station": ev["station"].to_numpy(), "onset": pd.to_datetime(ev["onset"], utc=True),
                           "verdict": [verdicts[ev["blind_id"].iloc[0]], "unsure"], "round": [1, 2]})
    r = la.results(claude=claude)
    first_kind = m.loc[m["blind_id"] == "C001", "kind"].iloc[0]
    assert r["by_kind"]["event"]["n"] == 4 and r["by_kind"]["nonstrict"]["n"] == 2
    assert r["by_kind"]["event"]["squall"] == 4
    assert r["by_kind"]["nonstrict"]["squall"] == (1 if first_kind == "nonstrict" else 0)
    assert len(r["by_kind"]["event"]["wilson95_of_decided"]) == 2
    assert r["agreement_with_claude"]["n_overlap"] == 2 and r["agreement_with_claude"]["percent_agreement"] == 0.5
    assert json.loads(la.audit_paths()["results"].read_text())["seed"] == 7
    # a swapped hidden map is refused
    p = la.audit_paths()
    pd.read_csv(p["map"]).iloc[::-1].to_csv(p["map"], index=False)
    with pytest.raises(SystemExit, match="differs"):
        la.results(claude=claude)


def test_cli_audit_verdict_and_unblind_refusal(audit_dirs, capsys):
    from squallnet import cli
    cat = fake_catalog()
    cat_p = config.PROCESSED / "catalog_final.parquet"
    cat.to_parquet(cat_p, index=False)
    m, sk = la.draw(cat, None, [], seed=3, n_events=2, label_version=LV)
    la.write_draw(m, sk, 3, {}, cat_p)
    cli.main(["label-audit-verdict", "--id", "C001", "--verdict", "squall"])
    assert "C001: squall recorded" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        cli.main(["label-audit-verdict", "--id", "C002", "--verdict", "maybe"])       # not a choice
    with pytest.raises(SystemExit, match="finish judging"):
        cli.main(["label-audit-results"])
    with pytest.raises(SystemExit):
        cli.main(["label-audit-draw", "--n-events", "5"])                              # the seed is required
