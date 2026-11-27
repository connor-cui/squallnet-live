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


def test_storm_exclusion_drops_nearby_events_in_time_and_space():
    cat = pd.DataFrame({"station": ["A", "B", "C", "D"],
                        "onset": pd.to_datetime(["2022-01-10 12:00", "2022-01-10 13:30",
                                                 "2022-01-10 13:00", "2022-01-12 12:00"], utc=True),
                        "event_class": "squall", "label_version": "v"})
    judged = pd.DataFrame({"station": ["A"], "onset": ["2022-01-10T12:30:00+00:00"]})
    coords = {"A": (42.0, -76.0), "B": (42.5, -75.0), "C": (42.0, -88.0), "D": (42.0, -76.0)}
    q, _ = handcheck.make_queue_checked(cat, 10, 1, judged, lambda t: True, coords=coords)
    # A (same event) and B (~95 km, 1 h later) are the same storm; C is ~990 km away; D is 2 days later
    assert set(q["station"]) == {"C", "D"}


def test_radar_check_covers_every_panel_time_and_raises_on_errors():
    import requests
    good, blank = _png(np.ones((4, 4, 3))), _png(np.zeros((4, 4, 3)))

    class C:
        def __init__(self, bad_at=None, err=None):
            self.bad_at, self.err, self.calls = bad_at, err, 0

        def get(self, url):
            self.calls += 1
            if self.err and self.calls == 2:
                raise self.err
            return type("R", (), {"content": blank if self.calls == self.bad_at else good})()

    on = pd.Timestamp("2022-02-19 21:30", tz="UTC")
    assert handcheck.radar_available(C(), on)
    assert not handcheck.radar_available(C(bad_at=2), on)     # -15 min frame blank
    r404 = requests.Response(); r404.status_code = 404
    assert not handcheck.radar_available(C(err=requests.HTTPError(response=r404)), on)
    import pytest
    with pytest.raises(RuntimeError):
        handcheck.radar_available(C(err=RuntimeError("network down")), on)


# AI-assisted (Claude), 2026-11-27, see ai_log.md
def test_g1_bar_is_80_percent_of_events_drawn():
    assert handcheck.g1_needed(50) == 40
    assert handcheck.g1_needed(42) == 34          # 33/42 = 0.786 fails, 34/42 = 0.810 passes
    assert handcheck.g1_needed(10) == 11          # too small a round can never pass
    lo, hi = handcheck.wilson(34, 42)
    assert 0.66 < lo < 0.68 and 0.89 < hi < 0.91
    assert all(np.isnan(handcheck.wilson(0, 0)))
