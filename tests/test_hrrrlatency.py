# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""HRRR latency parsing on a made-up S3 listing (no network)."""
from datetime import datetime, timezone

import pandas as pd
import pytest

from squallnet import hrrrlatency as hl

XML = """<?xml version="1.0" encoding="UTF-8"?><ListBucketResult>
<Contents><Key>hrrr.20261201/conus/hrrr.t12z.wrfsfcf01.grib2</Key><LastModified>2026-12-01T12:55:10.000Z</LastModified></Contents>
<Contents><Key>hrrr.20261201/conus/hrrr.t12z.wrfsfcf04.grib2</Key><LastModified>2026-12-01T13:21:00.000Z</LastModified></Contents>
<Contents><Key>hrrr.20261201/conus/hrrr.t12z.wrfsfcf04.grib2.idx</Key><LastModified>2026-12-01T13:21:02.000Z</LastModified></Contents>
</ListBucketResult>"""


def test_parse_and_latency():
    lst = hl.parse_listing(XML)
    assert len(lst) == 3
    lat = hl.latencies(lst, datetime(2026, 12, 1, 12, tzinfo=timezone.utc))
    assert lat[1] == pytest.approx(55 + 10 / 60)
    assert lat[4] == pytest.approx(81.0)                 # the .grib2, not the .idx
    assert 2 not in lat


def test_summary_flags_late_files():
    df = pd.DataFrame({"f04_min": [70, 78, 82, 90], "f01_min": [55, 56, 57, 58]})
    s = hl.summary(df)
    assert s["f04_min"]["share_later_than_rule"] == 0.75 and s["f04_min"]["share_later_than_issue"] == 0.5
    assert s["f01_min"]["share_later_than_rule"] == 0.0


class _FakeClient:
    def __init__(self):
        self.calls = []

    def get(self, url, params=None):
        self.calls.append(params["prefix"])
        return type("R", (), {"text": XML})()


def test_measure_lists_one_request_per_cycle():
    c = _FakeClient()
    df = hl.measure(c, days=0, end=datetime(2026, 12, 1, 18, tzinfo=timezone.utc), log=lambda *_: None)
    assert len(df) == 1 and c.calls == ["hrrr.20261201/conus/hrrr.t12z.wrfsfcf0"]
    assert df["f04_min"].iloc[0] == pytest.approx(81.0)
