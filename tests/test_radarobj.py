# AI-assisted (Claude), 2026-12-10, see ai_log.md
import numpy as np
import pandas as pd
import pytest

from squallnet import radarobj
from tests.test_radarfx import _band_crop


def test_band_object_arrival_shape_and_line_flag():
    st = pd.DataFrame({"station": ["ON", "OFF"], "lat": [43.0, 47.5], "lon": [-78.0, -78.0]})
    dpk = 1 / (111.2 * np.cos(np.radians(43.0)))
    lon_now = -78.0 - 50 * dpk                                   # 50 km west, moving east at 1 km/min
    f = radarobj.features(_band_crop(lon_now), _band_crop(lon_now - 20 * dpk), st)
    on, off = f.iloc[0], f.iloc[1]
    assert on["obj_eta_min"] == pytest.approx(50, abs=12)
    assert on["obj_speed_kmh"] == pytest.approx(60, abs=15)
    assert on["obj_length_km"] > 300 and on["obj_elong"] > 5 and on["obj_line"] == 1.0
    assert on["obj_n_arriving"] == 1 and on["obj_max_dbz"] >= 30
    assert on["obj_growth"] == pytest.approx(0.0, abs=0.4)        # same band, same size (log2 ratio)
    assert off["obj_eta_min"] == radarobj.NONE_ETA and off["obj_n_arriving"] == 0   # band ends at 45.5N


def test_no_frame_and_no_echo():
    st = pd.DataFrame({"station": ["A"], "lat": [43.0], "lon": [-78.0]})
    assert f_isnan(radarobj.features(None, None, st))
    empty = _band_crop(-78.0, dbz=-99.0)
    f = radarobj.features(empty, empty, st).iloc[0]
    assert f["obj_eta_min"] == radarobj.NONE_ETA and f["obj_n_arriving"] == 0


def f_isnan(df):
    return df.isna().all().all()
