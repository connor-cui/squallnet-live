# AI-assisted (Claude), 2026-12-10, see ai_log.md
import numpy as np
import pandas as pd

from squallnet import radareval


def test_next_onset_strictly_after_and_per_station():
    rows = pd.DataFrame({"station": ["A", "A", "B"],
                         "issue": pd.to_datetime(["2022-01-01 00:20", "2022-01-01 01:20", "2022-01-01 00:20"], utc=True)})
    on = pd.DataFrame({"station": ["A", "B"], "onset": pd.to_datetime(["2022-01-01 01:20", "2022-01-01 03:00"], utc=True)})
    t = radareval._next_onset(rows, on)
    assert t.tolist() == [60.0, np.inf, 160.0]          # onset at the issue time itself is not "next"


def test_neighbour_onsets_copies_to_close_stations_only():
    st = pd.read_csv(radareval.config.PROCESSED / "stations_v1.csv")
    s0 = st.iloc[0]
    out = radareval._neighbour_onsets(pd.DataFrame({"station": [s0["station"]], "onset": [pd.Timestamp("2022-01-01", tz="UTC")]}), 50.0)
    assert s0["station"] in set(out["station"])
    lat, lon = np.radians(st.set_index("station").loc[out["station"], ["lat", "lon"]].to_numpy().T)
    d = 6371 * np.arccos(np.clip(np.sin(lat) * np.sin(np.radians(s0["lat"])) + np.cos(lat) * np.cos(np.radians(s0["lat"]))
                                 * np.cos(lon - np.radians(s0["lon"])), -1, 1))
    assert (d <= 50.0 + 1e-6).all()
