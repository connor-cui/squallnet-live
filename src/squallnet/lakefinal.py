# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Final lake-effect rule (plan section 5, Stage 2, before any model output):
an event is lake-effect if the provisional rule holds (station downwind of a
Great Lake, wind from its lake sector) AND lake surface temperature minus the
HRRR 850 hPa temperature is >= 13 C.

Inputs Connor provides: per-event HRRR t850_c at the station (from the usable
cycle at onset) and a lake surface temperature (e.g. NOAA GLERL GLSEA daily
lake-mean; access UNVERIFIED). The catalog then gets lake_effect_final and the
strict flag is recomputed. Recompute label_version after this step and
record it when freezing the label.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

LAKE_850_DT_C = 13.0


def apply_final_rule(catalog: pd.DataFrame, t850_c: pd.Series, lake_sfc_c: pd.Series,
                     dt_c: float = LAKE_850_DT_C, p=None) -> pd.DataFrame:
    """t850_c, lake_sfc_c: aligned to catalog rows (NaN where unknown).
    Unknown temperatures keep the provisional decision (and are counted)."""
    from .label import LabelParams
    p = p or LabelParams()
    c = catalog.copy()
    dt = lake_sfc_c.to_numpy(float) - t850_c.to_numpy(float)
    prov = c["lake_effect"].astype(bool).to_numpy()
    known = ~np.isnan(dt)
    final = np.where(known, prov & (dt >= dt_c), prov)
    c["lake_minus_850_c"] = dt
    c["lake_effect_final"] = final
    c["lake_rule_unknown"] = prov & ~known
    # Warm rule added 2026-11-26 (see LabelParams.warm_onset_c).
    t0 = c["onset_tmpc"].to_numpy(float)
    warm = np.isnan(t0) | (t0 > p.warm_onset_c)
    c["warm"] = warm
    station_strict = (c["n_signals"] >= p.min_signals) & c["recovered"].astype(bool) \
        & ~c["synoptic"].astype(bool) & ~final & ~warm
    strict = station_strict
    # Radar-confirmed label (added 2026-11-26, G1 round 4): keep the radar test.
    # Audit fix 2026-11-27: an event this rule releases from the lake class must
    # already have a radar result; its rejection class is the radar class.
    radar = "radar_ok" in c.columns
    if radar:
        if "radar_class" not in c.columns:
            raise ValueError("catalog predates the radar_class column; rerun `radar-label`")
        rcls = c["radar_class"].to_numpy(object)
        untested = station_strict.to_numpy() & (rcls == "untested")
        if untested.any():
            raise ValueError(f"{int(untested.sum())} events released by the lake rule have no radar "
                             "result; rerun `radar-label` on the station catalog")
        strict = strict & c["radar_ok"].astype(bool)
    c["strict"] = strict.astype(bool)
    c["warning_eligible"] = ~final & c["recovered"].astype(bool) & (c["onset_tmpc"] <= p.freezing_c)
    cls = np.where(final, "lake_effect", np.where(c["synoptic"].astype(bool), "synoptic",
                   np.where(warm, "warm", np.where(strict, "squall", "other"))))
    if radar:   # station-strict events the radar test rejected get their radar class
        rej = station_strict.to_numpy() & ~strict.to_numpy()
        cls = np.where(rej, rcls, cls)
    c["event_class"] = cls
    return c
