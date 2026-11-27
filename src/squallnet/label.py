# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Snow-squall event label from 1-minute ASOS data (docs/plan.md section 5).

Input: one station's 1-minute frame from asos1min.to_minute_grid(): a complete
UTC minute index with columns vis_mi, tmpc, gust_kt, sknt, drct, pres_hpa,
is_snow, is_unknown_precip, ptype_known.

Every threshold is in LabelParams. Choices the plan left open are marked
"CHOICE" with the reason; Connor confirms or changes them during the
Stage 1 hand checks, then freezes the label (commit + hash in notebook.md).

Revised 2026-11-25 after the Stage 1 audit (see ai_log.md).
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
import hashlib
import json

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class LabelParams:
    # Onset: visibility from >= hi_vis to <= lo_vis within drop_window_min.
    hi_vis_mi: float = 3.0
    lo_vis_mi: float = 0.5
    drop_window_min: int = 30
    # Added 2026-11-26 after G1 rounds 1-2: a squall is a SUDDEN whiteout. The
    # fall time = onset - drop start, where the drop start is the top of the
    # fall (last minute at the highest visibility in the drop_window_min before
    # onset), must be <= max_fall_min. Pooled over 88 judged events, falls of
    # <= 10 min were real squalls 85% of the time vs 73% overall
    # (results/g1_report.md). This is the quantity that analysis measured.
    # 2026-11-27: set back to 30 (= drop_window_min, i.e. no extra limit). On the
    # fresh round-3 draw the rule gave 0.70, not 0.85; with the radar-confirmed
    # label (radar.RadarRule) precision on the judged events is ~0.87-0.89 for
    # every limit from 10 to 30 min, and 10 min leaves too few events (157).
    max_fall_min: int = 30
    # CHOICE: "clear before" must persist, not be a one-minute spike: at least
    # hi_persist_count of the hi_persist_min minutes ending at the drop start
    # have vis >= hi_vis.
    hi_persist_min: int = 15
    hi_persist_count: int = 10
    # CHOICE: reject a candidate if visibility is missing for more than this
    # many consecutive minutes between (drop start - 15) and onset, so a slow
    # fall hidden in a data gap can't look sudden.
    max_gap_min: int = 5
    # CHOICE: snow must be reported within +/- this many minutes of onset.
    # ASOS precip ID can lag the visibility drop by a few minutes.
    snow_at_onset_window_min: int = 10
    # CHOICE: "no snow in the prior 60 min" = no snow in the 60 min before the
    # DROP START, where the drop start is the last minute at the highest
    # visibility in the drop_window_min before onset (the top of the fall). Snow that
    # starts once visibility begins falling belongs to the squall.
    no_prior_snow_min: int = 60
    # 2-of-3 supporting signals.
    temp_drop_c: float = 1.5
    temp_drop_window_min: int = 30
    gust_peak_kt: float = 25.0
    gust_rise_kt: float = 10.0
    pres_jump_hpa: float = 0.5
    pres_jump_window_min: int = 15
    # CHOICE: signals are searched in [onset - before, onset + after].
    signal_before_min: int = 30
    signal_after_min: int = 30
    # CHOICE: gust-rise baseline = median over [onset - 75, onset - 15] min.
    # The rise uses ONE source for both windows: 5-s gusts when both windows
    # have them, otherwise the 2-min mean wind for both.
    gust_baseline_start_min: int = 75
    gust_baseline_end_min: int = 15
    min_signals: int = 2
    # Recovery: visibility back to >= recover_vis within recover_window_min.
    # CHOICE: recovery must hold for recover_persist_min consecutive minutes.
    recover_vis_mi: float = 2.0
    recover_window_min: int = 90
    recover_persist_min: int = 5
    # Synoptic: visibility <= synoptic_vis for more than synoptic_min.
    # CHOICE: the low spell ends at the first 5 consecutive minutes above
    # synoptic_vis; missing minutes neither extend nor end it.
    synoptic_vis_mi: float = 1.0
    # Revised 2026-11-26: 180 -> 30 after G1 round 1, then 30 -> 60 with the
    # fast-fall rule after round 2 (fast-fall events with 31-60 low minutes
    # were real squalls as often as shorter ones; results/g1_report.md).
    synoptic_min: int = 60
    synoptic_end_persist_min: int = 5
    # CHOICE: lake-effect if at least half the minutes in [onset, onset + 30]
    # with wind data have a direction in the station's lake sector (the wind
    # during the event, after the front passes).
    lake_window_min: int = 30
    # Stage 2 (2026-11-27): 0.5 -> 0.3 together with a 100 km lake reach (was 50 km),
    # chosen by the rule in results/stage2_lake_zone.md (in-sample guide).
    lake_min_fraction: float = 0.3
    # CHOICE: one event per station per 3 h (the audit's declustering).
    decluster_min: int = 180
    # CHOICE: need >= 80% of minutes present in [drop start - 60, onset + 90]
    # for visibility and ptype, AND >= 80% ptype present in the prior-snow
    # window itself; the whole window must lie inside the loaded data.
    min_coverage: float = 0.8
    # Added 2026-11-26 after the first G1 hand checks: an onset temperature
    # (mean over onset +/- 5 min) above warm_onset_c, or missing, risks rain or
    # mixed precipitation, so the event is class "warm", not strict. Matches the
    # +2 C rain/mixed rule in docs/handcheck_criteria.md.
    warm_onset_c: float = 2.0
    # Sub-freezing test for warning eligibility (plan section 7).
    freezing_c: float = 0.0

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)

    def digest(self) -> str:
        """Short hash of the parameter values alone."""
        return hashlib.sha256(self.to_json().encode()).hexdigest()[:12]


EVENT_COLUMNS = [
    "station", "drop_start", "onset", "end", "min_vis_mi", "temp_drop_c",
    "peak_gust_kt", "gust_rise_kt", "gust_source", "pres_jump_hpa", "n_signals",
    "recovered", "low_vis_minutes", "synoptic", "lake_effect", "lake_wind_fraction",
    "onset_tmpc", "warm", "prior_unknown_precip", "event_class", "strict",
    "warning_eligible", "label_params",
]

REJECT_REASONS = ("decluster", "slow_fall", "outside_data", "gap", "coverage", "not_persistent",
                  "no_snow_at_onset", "prior_snow", "prior_ptype_missing")


def _max_drop(x: np.ndarray, w: int) -> float:
    """Largest x[i] - x[j] with i < j <= i + w (a fall over at most w steps)."""
    best = np.nan
    for i in range(len(x)):
        if np.isnan(x[i]):
            continue
        seg = x[i + 1:i + 1 + w]
        if seg.size and not np.all(np.isnan(seg)):
            d = x[i] - np.nanmin(seg)
            best = d if np.isnan(best) else max(best, d)
    return best


def _max_rise(x: np.ndarray, w: int) -> float:
    return _max_drop(-x, w)


def _longest_nan_run(x: np.ndarray) -> int:
    best = run = 0
    for v in np.isnan(x):
        run = run + 1 if v else 0
        best = max(best, run)
    return best


def _first_persistent(mask: np.ndarray, k: int) -> int | None:
    """Index of the first run of k consecutive True values, or None."""
    run = 0
    for i, v in enumerate(mask):
        run = run + 1 if v else 0
        if run >= k:
            return i - k + 1
    return None


def is_warm(onset_tmpc: float, p: LabelParams) -> bool:
    """Too warm (or temperature unknown) to trust a snow squall."""
    return bool(np.isnan(onset_tmpc) or onset_tmpc > p.warm_onset_c)


def in_sector(direction_deg: float, sector: list[tuple[float, float]] | None) -> bool:
    """True if a wind-from direction lies in any (start, end) arc, clockwise."""
    if sector is None or np.isnan(direction_deg):
        return False
    d = direction_deg % 360
    for a, b in sector:
        if b - a >= 360:
            return True
        a, b = a % 360, b % 360
        if (a <= b and a <= d <= b) or (a > b and (d >= a or d <= b)):
            return True
    return False


def find_onsets(df: pd.DataFrame, p: LabelParams) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Candidate (drop_start, onset) pairs before the other tests.

    Onset = first minute of a vis <= lo_vis spell that has a vis >= hi_vis
    minute in the previous drop_window_min minutes. drop_start = the last
    minute at the highest visibility in that window (top of the fall).
    Missing minutes are skipped, never bridged (the gap test handles them).
    """
    vis = df["vis_mi"].to_numpy(dtype=float)
    idx = df.index
    out = []
    prev_low = False
    w = p.drop_window_min
    for i in range(len(vis)):
        v = vis[i]
        if np.isnan(v):
            prev_low = False
            continue
        low = v <= p.lo_vis_mi
        if low and not prev_low:
            seg = vis[max(0, i - w):i]
            if seg.size and np.nanmax(seg, initial=-np.inf) >= p.hi_vis_mi:
                top = np.nanmax(seg)
                j = max(0, i - w) + int(np.flatnonzero(seg == top)[-1])
                out.append((idx[j], idx[i]))
        prev_low = low
    return out


def label_station(df: pd.DataFrame, station: str, p: LabelParams = LabelParams(),
                  lake_sector: list[tuple[float, float]] | None = None,
                  stats: Counter | None = None) -> pd.DataFrame:
    """Return one row per onset event (all classes) for one station.

    If `stats` is given, rejection reasons are counted into it (for the
    write-up and for diagnosing a G1 failure).
    """
    stats = stats if stats is not None else Counter()
    m = pd.Timedelta(minutes=1)
    vis = df["vis_mi"]
    snow = df["is_snow"].fillna(False).astype(bool)
    known = df["ptype_known"].fillna(False).astype(bool)
    unknown = (df["is_unknown_precip"].fillna(False).astype(bool)
               if "is_unknown_precip" in df else pd.Series(False, index=df.index))
    first, last = df.index[0], df.index[-1]
    rows = []
    last_onset = None
    for drop_start, onset in find_onsets(df, p):
        stats["candidates"] += 1
        if last_onset is not None and onset - last_onset < pd.Timedelta(minutes=p.decluster_min):
            stats["decluster"] += 1
            continue
        if onset - drop_start > p.max_fall_min * m:
            stats["slow_fall"] += 1
            continue
        pre0 = drop_start - p.no_prior_snow_min * m
        if pre0 < first or onset + p.recover_window_min * m > last:
            stats["outside_data"] += 1
            continue
        if _longest_nan_run(vis.loc[drop_start - 15 * m: onset].to_numpy(float)) > p.max_gap_min:
            stats["gap"] += 1
            continue
        cov = df.loc[pre0: onset + p.recover_window_min * m]
        if cov["vis_mi"].notna().mean() < p.min_coverage or known.loc[cov.index].mean() < p.min_coverage:
            stats["coverage"] += 1
            continue
        hold = vis.loc[drop_start - (p.hi_persist_min - 1) * m: drop_start]
        if int((hold >= p.hi_vis_mi).sum()) < p.hi_persist_count:
            stats["not_persistent"] += 1
            continue
        w = p.snow_at_onset_window_min
        if not snow.loc[onset - w * m: onset + w * m].any():
            stats["no_snow_at_onset"] += 1
            continue
        prior = slice(pre0, drop_start - m)
        if known.loc[prior].mean() < p.min_coverage:
            stats["prior_ptype_missing"] += 1
            continue
        if snow.loc[prior].any():
            stats["prior_snow"] += 1
            continue
        # Unknown-type precip (ptype P, P?, ?0-?3) before the drop is NOT
        # treated as snow, only recorded for the hand checks.
        prior_unknown = bool(unknown.loc[prior].any())
        last_onset = onset
        stats["accepted"] += 1

        sig = df.loc[onset - p.signal_before_min * m: onset + p.signal_after_min * m]
        tdrop = _max_drop(sig["tmpc"].to_numpy(float), p.temp_drop_window_min)
        pjump = _max_rise(sig["pres_hpa"].to_numpy(float), p.pres_jump_window_min)
        base = df.loc[onset - p.gust_baseline_start_min * m: onset - p.gust_baseline_end_min * m]
        if sig["gust_kt"].notna().any() and base["gust_kt"].notna().any():
            src, gs, gb = "gust", sig["gust_kt"], base["gust_kt"]
        else:
            src, gs, gb = "sknt", sig["sknt"], base["sknt"]
        peak_g = sig["gust_kt"].max() if sig["gust_kt"].notna().any() else sig["sknt"].max()
        peak = float(peak_g) if pd.notna(peak_g) else np.nan
        rise = float(gs.max() - gb.median()) if gs.notna().any() and gb.notna().any() else np.nan
        s_temp = bool(tdrop >= p.temp_drop_c) if not np.isnan(tdrop) else False
        s_gust = bool((not np.isnan(peak) and peak >= p.gust_peak_kt)
                      or (not np.isnan(rise) and rise >= p.gust_rise_kt))
        s_pres = bool(pjump >= p.pres_jump_hpa) if not np.isnan(pjump) else False
        n_sig = int(s_temp) + int(s_gust) + int(s_pres)

        after = vis.loc[onset + m: onset + p.recover_window_min * m]
        k = _first_persistent((after >= p.recover_vis_mi).to_numpy(), p.recover_persist_min)
        recovered = k is not None
        end = after.index[k] if recovered else pd.NaT
        min_vis = float(vis.loc[onset: (end if recovered else onset + p.recover_window_min * m)].min())

        # Low minutes = OBSERVED minutes before the spell ends (fixed 2026-11-26,
        # Stage-1 audit: missing minutes used to lengthen the spell).
        spell = vis.loc[onset: onset + 360 * m].dropna()
        k2 = _first_persistent((spell > p.synoptic_vis_mi).to_numpy(), p.synoptic_end_persist_min)
        low_minutes = int(k2) if k2 is not None else 361
        synoptic = low_minutes > p.synoptic_min

        lw = df.loc[onset: onset + p.lake_window_min * m, "drct"].dropna()
        lake_frac = float(np.mean([in_sector(d, lake_sector) for d in lw])) if len(lw) else np.nan
        lake = bool(lake_sector is not None and not np.isnan(lake_frac) and lake_frac >= p.lake_min_fraction)
        t0 = df["tmpc"].loc[onset - 5 * m: onset + 5 * m]
        onset_t = float(t0.mean()) if t0.notna().any() else np.nan

        warm = is_warm(onset_t, p)
        strict = (n_sig >= p.min_signals) and recovered and not synoptic and not lake and not warm
        if lake:
            cls = "lake_effect"
        elif synoptic:
            cls = "synoptic"
        elif warm:
            cls = "warm"
        elif strict:
            cls = "squall"
        else:
            cls = "other"
        eligible = (not lake) and recovered and (not np.isnan(onset_t)) and onset_t <= p.freezing_c

        rows.append(dict(
            station=station, drop_start=drop_start, onset=onset, end=end,
            min_vis_mi=min_vis, temp_drop_c=tdrop, peak_gust_kt=peak,
            gust_rise_kt=rise, gust_source=src, pres_jump_hpa=pjump, n_signals=n_sig,
            recovered=recovered, low_vis_minutes=low_minutes, synoptic=synoptic,
            lake_effect=lake, lake_wind_fraction=lake_frac, onset_tmpc=onset_t, warm=warm,
            prior_unknown_precip=prior_unknown, event_class=cls,
            strict=bool(strict), warning_eligible=bool(eligible),
            label_params=p.digest()))
    return pd.DataFrame(rows, columns=EVENT_COLUMNS)
