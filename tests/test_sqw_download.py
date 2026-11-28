# AI-assisted (Claude), 2026-11-27, see ai_log.md
"""sqw-download on a fake client (made-up warnings)."""
import json

import pytest

from squallnet import config, download, sqw

FEAT = {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [[[-80, 42], [-79, 42], [-79, 43], [-80, 42]]]},
        "properties": {"phenomena": "SQ", "significance": "W", "wfo": "BUF", "eventid": 7, "year": 2022,
                       "utc_polygon_begin": "2022-01-15T13:00:00Z", "utc_polygon_end": "2022-01-15T13:45:00Z",
                       "utc_expire": "2022-01-15T14:00:00Z", "status": "NEW"}}


class Fake:
    def __init__(self, feats):
        self.body, self.calls = json.dumps({"type": "FeatureCollection", "features": feats}), []

    def get(self, url, params):
        self.calls.append((url, params))
        r = type("R", (), {})()
        r.text, r.content = self.body, self.body.encode()
        return r


def test_download_saves_once_and_parses(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RAW_SQW", tmp_path)
    c = Fake([FEAT])
    p = download.download_sqw_winter(c, 2021)
    assert p == tmp_path / "sbw_2021.geojson"
    url, params = c.calls[0]
    assert url == sqw.SBW_URL and params == {"begints": "2021-11-01T00:00Z", "endts": "2022-04-01T00:00Z", "ph": "SQ"}
    assert download.download_sqw_winter(c, 2021) is None and len(c.calls) == 1   # cached
    w = sqw.parse_sbw_geojson(json.loads(p.read_text()))
    assert len(w) == 1 and w[0]["year"] == 2022 and str(w[0]["end"]) == "2022-01-15 14:00:00+00:00"


def test_download_refuses_other_phenomena_and_holdout(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RAW_SQW", tmp_path)
    other = json.loads(json.dumps(FEAT)); other["properties"]["phenomena"] = "TO"
    with pytest.raises(RuntimeError):
        download.download_sqw_winter(Fake([FEAT, other]), 2021)
    assert not any(tmp_path.iterdir())
    with pytest.raises(config.HoldoutAccessError):
        download.download_sqw_winter(Fake([FEAT]), 2025)
