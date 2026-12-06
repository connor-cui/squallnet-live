# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""Forward-chaining folds and leave-region-out transfer on made-up frames."""
import numpy as np
import pandas as pd
import pytest

from squallnet import challenger, model, transfer as tf
from test_challenger import _frames

FAST = lambda tr, va, s: model.fit(tr, va, model.ModelConfig(epochs=3, patience=2, pos_weight=1.0, seed=s), log=lambda *_: None)


def _stations():
    sts = [f"S{i}" for i in range(20)]
    states = ["WI", "OH", "NY", "MA"] * 5
    return pd.DataFrame({"station": sts, "state": states})


def test_forward_plan_trains_only_on_the_past():
    plan = tf.forward_plan(challenger.DEV_WINTERS)
    assert [f["test"] for f in plan] == [2022, 2023, 2024]
    for f in plan:
        assert max(f["train"]) < f["valid"] < f["test"]


def test_forward_compare_runs():
    fr = _frames(1500)
    r = tf.forward_compare(["v1"], fr, fit_fns={"v1": FAST}, log=lambda *_: None)
    assert set(r["models"]["v1"]["per_winter_ap_60"]) == {2022, 2023, 2024}


def test_station_z_uses_training_stats_only():
    fr = _frames(1500)
    z = tf.station_z(fr, [2020, 2021])
    tr = pd.concat([z[2020], z[2021]])
    g = tr.groupby("station")["rh_0_2km"].mean()
    assert np.allclose(g.to_numpy(), 0, atol=1e-9)                  # training stations centred
    assert not np.allclose(z[2024].groupby("station")["rh_0_2km"].mean().to_numpy(), 0, atol=1e-3)


def test_region_transfer_excludes_the_region_from_training():
    fr = _frames(2000)
    seen = []

    def spy(tr, va, s):
        seen.append(set(tr["station"]))
        return FAST(tr, va, s)
    st = _stations()
    reg = tf.station_regions(st)
    r = tf.region_transfer(["v1"], fr, regions=["west_lakes"], fit_fns={"v1": spy}, stations=st, log=lambda *_: None)
    west = {s for s, g in reg.items() if g == "west_lakes"}
    assert any(not (s & west) for s in seen) and any(s & west for s in seen)   # out-of-region and in-region fits
    m = r["models"]["v1"]
    assert "gap_60" in m and "west_lakes" in m["per_region"]
    r2 = tf.region_transfer(["v1b"], fr, regions=["west_lakes"], fit_fns={"v1b": FAST}, stations=st, log=lambda *_: None)
    r["models"]["v1b"] = r2["models"]["v1b"]
    d = tf.gap_difference(r, "v1", "v1b", n_boot=20)
    assert np.isfinite(d["gap_a_minus_gap_b"])


def test_forward_skips_recipes_needing_two_training_winters_and_station_z_refuses_ssp_recipes():
    fr = _frames(1200)

    from squallnet.hybrid import NeedsTwoWinters

    def needs_two(tr, va, s):
        if tr["winter"].nunique() < 2:
            raise NeedsTwoWinters("cross-fitting needs at least two training winters")
        return FAST(tr, va, s)

    def buggy(tr, va, s):
        raise ValueError("a real bug")
    r = tf.forward_compare(["x"], fr, fit_fns={"x": needs_two}, log=lambda *_: None)
    assert "skipped" in r["models"]["x"]
    with pytest.raises(ValueError, match="real bug"):                 # other errors are not hidden as skips
        tf.forward_compare(["y"], fr, fit_fns={"y": buggy}, log=lambda *_: None)
    r2 = tf.forward_compare(["hyb_offset_v1"], fr, log=lambda *_: None)
    assert "skipped" in r2["models"]["hyb_offset_v1"]                # flagged recipe skipped before any fit
    with pytest.raises(ValueError):
        tf.region_transfer(["spline_ssp"], fr, rescale="station_z", stations=_stations(), log=lambda *_: None)
    with pytest.raises(ValueError):
        tf.region_transfer(["spline_aux"], fr, rescale="station_z", stations=_stations(), log=lambda *_: None)
