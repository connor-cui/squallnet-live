# AI-assisted (Claude), 2026-11-26, see ai_log.md
"""Radar crop/feature code on made-up composites."""
import io

import numpy as np
import pandas as pd
from PIL import Image

from squallnet import radar


def _png(arr):
    im = Image.fromarray(arr.astype(np.uint8), mode="P")
    im.putpalette([0, 0, 0] * 256)
    b = io.BytesIO(); im.save(b, format="PNG"); return b.getvalue()


def test_dbz_mapping_and_no_echo():
    d = radar.to_dbz(np.array([0, 65, 110, 140]))
    assert np.isnan(d[0]) and d[1] == 0.0 and d[2] == 22.5 and d[3] == 37.5


def test_crop_is_centred_on_station_and_pads_outside():
    arr = np.zeros((5400, 12200), np.uint8)
    lat, lon = 42.41, -83.01
    r = int(round((50 - lat) / radar.RES)); c = int(round((lon + 126) / radar.RES))
    arr[r, c] = 123
    cr = radar.crop(arr, lat, lon)
    assert cr.shape == (400, 560)
    rr, cc = np.argwhere(cr == 123)[0]
    assert abs(rr - 200) <= 1 and abs(cc - 280) <= 1
    edge = radar.crop(arr, 49.9, -125.9)          # mostly outside -> zero padded
    assert edge.shape == (400, 560) and edge[:150, :250].max() == 0


def test_features_station_echo_and_coverage():
    c = np.zeros((400, 560), np.uint8)
    c[195:206, 275:286] = 120                     # 27.5 dBZ blob at the station (~6 x 4.5 km, ~9% of the 10 km disk)
    f = radar.crop_features(c, 42.0)
    assert f["stn_max_dbz"] == 27.5 and 0.05 < f["cov10"] < 0.15 and f["cov100"] < 0.01
    full = np.full((400, 560), 110, np.uint8)     # broad shield
    g = radar.crop_features(full, 42.0)
    assert g["cov100"] == 1.0
    none = radar.crop_features(np.zeros((400, 560), np.uint8), 42.0)
    assert np.isnan(none["stn_max_dbz"]) and none["cov25"] == 0.0


def test_fetch_once_per_frame_resumable_and_404(tmp_path):
    import requests
    arr = np.zeros((5400, 12200), np.uint8); arr[1518, 8598] = 120
    good = _png(arr)

    class C:
        calls = 0
        def get(self, url):
            C.calls += 1
            if "n0q_202202190000" in url:
                r = requests.Response(); r.status_code = 404
                raise requests.HTTPError(response=r)
            return type("R", (), {"content": good})()

    ev = pd.DataFrame({"station": ["DET", "PTK"], "onset": pd.to_datetime(
        ["2023-02-03 00:13", "2023-02-03 00:12"], utc=True)})
    coords = {"DET": (42.41, -83.01), "PTK": (42.67, -83.42)}
    need = radar.needs(ev, coords, offsets=(0,))
    assert len(need) == 1 and len(next(iter(need.values()))) == 2   # one frame, two stations
    out = radar.fetch_crops(C(), need, root=tmp_path)
    assert out["frames_downloaded"] == 1 and C.calls == 1
    radar.fetch_crops(C(), need, root=tmp_path)                       # all crops exist -> no call
    assert C.calls == 1
    feats = radar.event_features(ev, coords, root=tmp_path, offsets=(0,))
    assert feats.loc[0, "stn_max_dbz_0"] == 27.5
    log = tmp_path / "missing.txt"
    miss = radar.fetch_crops(C(), {pd.Timestamp("2022-02-19 00:00", tz="UTC"): [("DET", 42.41, -83.01)]},
                             root=tmp_path, missing_log=log)
    assert miss["frames_missing"] == 1 and log.read_text().startswith("2022-02-19T00:00Z")


def _cat():
    on = pd.to_datetime(["2022-01-01 10:00", "2022-01-02 10:00", "2022-01-03 10:00",
                         "2022-01-04 10:00", "2022-01-05 10:00"], utc=True)
    return pd.DataFrame({"station": ["A", "B", "C", "D", "E"], "onset": on,
                         "strict": [True, True, True, True, False],
                         "event_class": ["squall"] * 4 + ["synoptic"], "label_version": "v1",
                         "n_signals": 3, "recovered": True, "synoptic": [False] * 4 + [True],
                         "lake_effect": False, "onset_tmpc": -3.0})


def test_radar_rule_keeps_narrow_echo_and_rejects_others():
    cat = _cat()
    feats = pd.DataFrame({"station": ["A", "B", "C"], "onset": cat["onset"][:3],
                          "cov10_0": [0.5, 0.05, 0.9], "cov100_0": [0.2, 0.1, 0.8]})   # D: no radar
    out = radar.apply_radar_rule(cat, feats)
    assert list(out["strict"]) == [True, False, False, False, False]
    assert list(out["event_class"]) == ["squall", "no_echo", "broad_echo", "radar_missing", "synoptic"]
    assert (out["station_label_version"] == "v1").all()
    assert out["label_version"].nunique() == 1 and out["label_version"].iloc[0] != "v1"
    # thresholds are part of the hash
    v2 = radar.radar_label_version("v1", radar.RadarRule(min_cov10=0.2))
    assert v2 != out["label_version"].iloc[0]
    import pytest
    with pytest.raises(ValueError):
        radar.apply_radar_rule(out, feats)          # applying twice is refused


def test_lake_final_keeps_the_radar_test():
    from squallnet.lakefinal import apply_final_rule
    cat = _cat()
    feats = pd.DataFrame({"station": ["A", "B"], "onset": cat["onset"][:2],
                          "cov10_0": [0.5, 0.05], "cov100_0": [0.2, 0.1]})
    out = radar.apply_radar_rule(cat, feats)
    nan = pd.Series(np.nan, index=out.index)
    fin = apply_final_rule(out, nan, nan)
    assert list(fin["strict"]) == [True, False, False, False, False]
    assert list(fin["event_class"])[:4] == ["squall", "no_echo", "radar_missing", "radar_missing"]
