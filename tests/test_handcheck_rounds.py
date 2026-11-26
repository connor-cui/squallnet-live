# AI-assisted (Claude), 2026-11-26, see ai_log.md
"""Fresh-draw hand-check rounds: earlier events excluded, missing radar skipped."""
import io

import numpy as np
import pandas as pd

from squallnet import handcheck


def _png(arr):
    import matplotlib.image as mpimg
    b = io.BytesIO()
    mpimg.imsave(b, arr, format="png")
    return b.getvalue()


def _catalog(n=30):
    on = pd.date_range("2022-01-01", periods=n, freq="1D", tz="UTC")
    return pd.DataFrame({"station": [f"S{i:02d}" for i in range(n)], "onset": on,
                         "event_class": "squall", "label_version": "v2"})


def test_blank_composite_has_no_echo():
    assert not handcheck.composite_has_echo(_png(np.zeros((20, 30, 3))))
    img = np.zeros((20, 30, 3)); img[5, 5] = [0, 1, 0]
    assert handcheck.composite_has_echo(_png(img))
    assert not handcheck.composite_has_echo(b"<html>not found</html>")


def test_round_excludes_earlier_events_and_skips_missing_radar():
    cat = _catalog()
    earlier = cat.iloc[:10][["station", "onset"]].assign(onset=lambda d: d["onset"].map(lambda t: t.isoformat()))
    bad_day = pd.Timestamp("2022-01-15", tz="UTC")
    q, sk = handcheck.make_queue_checked(cat, 8, seed=7, exclude=earlier,
                                         has_radar=lambda t: pd.Timestamp(t) != bad_day)
    assert len(q) == 8 and list(q["queue_order"]) == list(range(1, 9))
    assert not set(q["station"]) & set(earlier["station"])
    assert "S14" not in set(q["station"])  # 2022-01-15 had no radar
    assert set(sk["station"]) <= {"S14"}
    # same seed -> same queue
    q2, _ = handcheck.make_queue_checked(cat, 8, seed=7, exclude=earlier,
                                         has_radar=lambda t: pd.Timestamp(t) != bad_day)
    assert q.equals(q2)


def test_round_paths_keep_round_one_names():
    r1, r2 = handcheck.round_paths(1), handcheck.round_paths(2)
    assert r1["blind"].name == "handcheck_blind.csv" and r1["panels"].name == "handcheck_panels"
    assert r2["blind"].name == "handcheck_blind_r2.csv" and r2["verdicts"].name == "handcheck_blind_verdicts_r2.csv"
