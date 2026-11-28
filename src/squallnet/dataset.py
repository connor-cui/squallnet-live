# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Training/evaluation rows: targets from the catalog and the day sample.

Targets: for each (station, issue) the time to the next STRICT squall onset
at that station, tau (minutes, inf if none). y_k = tau <= k for k in
HORIZONS. Issue times inside any catalogued event (drop_start <= issue <
end, or onset + 90 min if it never recovered) are flagged in_event and left
out: we forecast onsets, not events already happening.

Day sample (HRRR is too big to extract for every hour of five winters):
all EVENT days (any strict event at any v1 station that UTC day) plus a
seeded random sample of non-event days. Each row carries `weight` = inverse
sampling probability of its day, so weighted metrics on the sample estimate
metrics on the whole winter (base rate preserved). Write the seed in
notebook.md.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config

HORIZONS = (30, 60, 120, 180)


def winter_days(winter: int, hrrr_only: bool = True) -> pd.DatetimeIndex:
    """UTC days of a winter. With hrrr_only, only days whose every issue time
    has an HRRR v4 cycle (2020-21 starts 2020-12-03; the catalog itself still
    covers November 2020)."""
    from .hrrr import HRRR_V4_START
    lo, hi = config.winter_bounds(winter)
    days = pd.date_range(lo, hi, freq="D", inclusive="left")
    if hrrr_only:
        days = days[days >= pd.Timestamp(HRRR_V4_START).normalize() + pd.Timedelta(days=1)]
    return days


def usable_days(coverage: pd.DataFrame, min_frac: float = 0.8, min_share: float = 0.5) -> pd.DatetimeIndex:
    """UTC days on which at least `min_share` of station-hours have >= min_frac
    of their minutes (the label can only be scored there). Found 2026-11-25:
    IEM has no 1-minute visibility at all in Nov-Dec 2020."""
    c = coverage.assign(day=pd.to_datetime(coverage["hour"], utc=True).dt.normalize())
    share = c.assign(ok=c["frac"] >= min_frac).groupby("day")["ok"].mean()
    return pd.DatetimeIndex(share.index[share >= min_share])


def sample_days(catalog: pd.DataFrame, winter: int, n_nonevent: int, seed: int,
                coverage: pd.DataFrame | None = None, max_horizon_min: int = 180,
                issue_minute: int = 20) -> pd.DataFrame:
    """Stratified day sample. Days without usable label data (see usable_days)
    are left out of the sample and of the weights, when coverage is given.

    Strata (revised 2026-11-27 after the audit; AI-assisted (Claude), see
    ai_log.md):
      event      UTC days with a strict onset: always in, weight 1;
      pre_onset  the day before an onset early enough (before the last issue
                 time + the longest horizon, 02:20 UTC) that that day's late
                 issues forecast it: always in, weight 1;
      random     `n_nonevent` days drawn from the days without an onset (the
                 same draw as the original design, same seed); the draws that
                 are pre_onset days move to that stratum, and the rest stand
                 for every day in neither certain stratum, weight = pool / drawn.
    `event_day` is True for both certain strata (bootstrap strata)."""
    days = winter_days(winter)
    if coverage is not None:
        days = days[days.isin(usable_days(coverage))]
    strict = catalog[(catalog["winter"] == winter) & catalog["strict"].astype(bool)]
    on = pd.DatetimeIndex(pd.to_datetime(strict["onset"], utc=True))
    ev_days = on.normalize().unique()
    last_reach = pd.Timedelta(hours=23, minutes=issue_minute + max_horizon_min) - pd.Timedelta(days=1)
    pre_days = on[(on - on.normalize()) <= last_reach].normalize().unique() - pd.Timedelta(days=1)
    is_ev = days.isin(ev_days)
    non = days[~is_ev]
    rng = np.random.default_rng(seed)
    take = min(n_nonevent, len(non))
    pick = non[np.sort(rng.choice(len(non), size=take, replace=False))] if take else non[:0]
    is_pre = days.isin(pre_days) & ~is_ev
    pool = days[~is_ev & ~is_pre]
    rand = pick[~pick.isin(pre_days)]
    w_non = len(pool) / len(rand) if len(rand) else 0.0
    out = pd.concat([pd.DataFrame({"day": days[is_ev], "event_day": True, "weight": 1.0, "stratum": "event"}),
                     pd.DataFrame({"day": days[is_pre], "event_day": True, "weight": 1.0, "stratum": "pre_onset"}),
                     pd.DataFrame({"day": rand, "event_day": False, "weight": w_non, "stratum": "random"})])
    out["winter"] = winter
    out["sample_seed"] = seed
    return out.sort_values("day").reset_index(drop=True)


def label_ok(issues: pd.DataFrame, coverage: pd.DataFrame | None, min_frac: float = 0.8,
             horizon_min: int = HORIZONS[-1]) -> np.ndarray:
    """True where the 1-minute data that decides the label exists: every
    clock hour overlapping [issue, issue + horizon] has >= min_frac of its
    minutes. coverage: columns station, hour (UTC), frac (from the catalog
    build). Without coverage information every row is accepted."""
    if coverage is None:
        return np.ones(len(issues), dtype=bool)
    cov = coverage.copy()
    cov["hour"] = pd.to_datetime(cov["hour"], utc=True)
    look = cov.set_index(["station", "hour"])["frac"]
    ok = np.ones(len(issues), dtype=bool)
    n_hours = int(np.ceil(horizon_min / 60)) + 1
    for i, (s, t) in enumerate(zip(issues["station"], pd.to_datetime(issues["issue"], utc=True))):
        h0 = t.floor("h")
        for k in range(n_hours):
            if look.get((s, h0 + pd.Timedelta(hours=k)), 0.0) < min_frac:
                ok[i] = False
                break
    return ok


def targets(issues: pd.DataFrame, catalog: pd.DataFrame, horizons=HORIZONS,
            coverage: pd.DataFrame | None = None) -> pd.DataFrame:
    """issues: columns station, issue (UTC). Adds tau_min, in_event, label_ok,
    y_<k>. Rows with label_ok False have no reliable label (station data
    outage) and must be dropped, not treated as 'no onset'."""
    cat = catalog.copy()
    for c in ("onset", "drop_start", "end"):
        cat[c] = pd.to_datetime(cat[c], utc=True)
    out = issues.reset_index(drop=True).copy()
    out["issue"] = pd.to_datetime(out["issue"], utc=True)
    tau = np.full(len(out), np.inf)
    in_event = np.zeros(len(out), dtype=bool)
    for s, grp in out.groupby("station"):
        ev = cat[cat["station"] == s]
        # naive UTC datetime64 arrays for fast, unambiguous comparisons
        on = np.sort(ev.loc[ev["strict"].astype(bool), "onset"].dt.tz_convert(None).to_numpy())
        t = grp["issue"].dt.tz_convert(None).to_numpy()
        if len(on):
            k = np.searchsorted(on, t, side="right")       # next onset strictly after issue
            has = k < len(on)
            mins = np.full(len(t), np.inf)
            mins[has] = (on[k[has]] - t[has]) / np.timedelta64(1, "m")
            tau[grp.index] = mins
        busy = np.zeros(len(t), dtype=bool)
        for r in ev.itertuples(index=False):
            stop = r.end if pd.notna(r.end) else r.onset + pd.Timedelta(minutes=90)
            busy |= (t >= r.drop_start.to_datetime64()) & (t < stop.to_datetime64())
        in_event[grp.index] = busy
    out["tau_min"] = tau
    out["in_event"] = in_event
    out["label_ok"] = label_ok(out, coverage)
    for h in horizons:
        out[f"y_{h}"] = (out["tau_min"] <= h).astype(int)
    return out


# AI-assisted (Claude), 2026-11-27, see ai_log.md
# High-confidence subset (pre-registered in docs/plan.md section 7 before any
# model output): strict events whose fall time (onset - drop_start) is at most
# FAST_FALL_MIN minutes. Hand-checked precision is higher for them (see
# results/g1_report.md, round 4; mostly in-sample).
FAST_FALL_MIN = 10


def fast_fall(catalog: pd.DataFrame, max_min: float = FAST_FALL_MIN) -> pd.Series:
    """True for catalog rows whose fall time is <= max_min minutes."""
    fall = (pd.to_datetime(catalog["onset"], utc=True)
            - pd.to_datetime(catalog["drop_start"], utc=True)).dt.total_seconds() / 60
    return fall <= max_min


def subset_targets(t: pd.DataFrame, catalog: pd.DataFrame, horizons=HORIZONS,
                   max_min: float = FAST_FALL_MIN) -> pd.DataFrame:
    """Targets for scoring on the high-confidence subset. `t` is the output of
    targets() (columns station, issue). For each horizon h adds:
      yhc_<h>   1 if a fast-fall strict onset is in (issue, issue + h], else 0;
      mhc_<h>   True (masked: not a hit, miss or false alarm) if a slower-fall
                strict onset is in that window and no fast-fall one is.
    The usual in_event / label_ok masks still apply on top of this."""
    cat = catalog[catalog["strict"].astype(bool)].copy()
    cat["onset"] = pd.to_datetime(cat["onset"], utc=True)
    cat["fast"] = fast_fall(cat, max_min).to_numpy()
    out = t.reset_index(drop=True).copy()
    issue = pd.to_datetime(out["issue"], utc=True)
    nxt = {True: np.full(len(out), np.inf), False: np.full(len(out), np.inf)}
    for s, idx in out.groupby("station").groups.items():
        ev = cat[cat["station"] == s]
        ti = issue.loc[idx].dt.tz_convert(None).to_numpy()
        for fast in (True, False):
            on = np.sort(ev.loc[ev["fast"] == fast, "onset"].dt.tz_convert(None).to_numpy())
            if not len(on):
                continue
            k = np.searchsorted(on, ti, side="right")
            has = k < len(on)
            mins = np.full(len(ti), np.inf)
            mins[has] = (on[k[has]] - ti[has]) / np.timedelta64(1, "m")
            nxt[fast][np.asarray(idx)] = mins
    for h in horizons:
        pos = nxt[True] <= h
        out[f"yhc_{h}"] = pos.astype(int)
        out[f"mhc_{h}"] = (nxt[False] <= h) & ~pos
    return out
