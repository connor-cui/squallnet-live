# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Convert the 1-minute ASOS visibility extinction coefficient to miles.

Documentation check (2026-11-25, see ai_log.md):
- NCEI DSI-6405 doc lists vis1_coeff only as "Visibility Extinction
  Coefficient" with a day/night flag (vis1_nd = D/N); no units, no formula.
- ASOS User's Guide 4.2: separate day and night equations chosen by a
  photocell; the day equation gives 1/2-1/3 of the night value for the same
  coefficient. Reported visibility = 10-minute harmonic mean of 1-minute
  visibilities, rounded DOWN to a reportable value.
- The constants are not published there, so we FIT them, per day/night:
      V_miles = a / coeff**b
  against METAR visibility on real data Connor downloads (after G0).
  With this form the 10-min harmonic mean of V equals a / mean(coeff**b).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd

REPORTABLE_MI = np.array([0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5,
                          3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0])
MAX_VIS_MI = 10.0


@dataclass
class VisCalibration:
    a_day: float
    b_day: float
    a_night: float
    b_night: float
    n_day: int = 0
    n_night: int = 0
    source: str = ""

    def save(self, path: Path) -> None:
        Path(path).write_text(json.dumps(asdict(self), indent=2))

    @classmethod
    def load(cls, path: Path) -> "VisCalibration":
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(
                f"No visibility calibration at {p}. Run "
                "`python -m squallnet.cli vis-calibrate` first (Connor, after G0).")
        return cls(**json.loads(p.read_text()))


def coeff_to_miles(coeff, nd, cal: VisCalibration) -> np.ndarray:
    """1-minute visibility in miles, capped at 10. nd is 'D' or 'N' per minute;
    any other flag (missing, blank) gives NaN, because day and night
    equations differ by a factor of 2-3."""
    c = np.asarray(coeff, dtype=float)
    flag = np.asarray(nd).astype(str)
    night = flag == "N"
    c = np.where((flag == "D") | night, c, np.nan)
    a = np.where(night, cal.a_night, cal.a_day)
    b = np.where(night, cal.b_night, cal.b_day)
    with np.errstate(divide="ignore", invalid="ignore"):
        v = a / np.power(c, b)
    v = np.where(c > 0, v, np.where(c == 0, MAX_VIS_MI, np.nan))
    return np.minimum(v, MAX_VIS_MI)


def round_down_reportable(v) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    idx = np.searchsorted(REPORTABLE_MI, v, side="right") - 1
    out = REPORTABLE_MI[np.clip(idx, 0, len(REPORTABLE_MI) - 1)]
    return np.where(np.isnan(v), np.nan, out)


def pair_with_metar(onemin: pd.DataFrame, metar: pd.DataFrame) -> pd.DataFrame:
    """For each METAR time, the 10 preceding 1-minute coefficients (need >= 8).

    onemin: index UTC minute, columns coeff, nd.  metar: index UTC, column vis_mi.
    Returns rows: metar_vis, mean_log_coeff info, nd (majority), coeffs (array).
    """
    rows = []
    for t, v in metar["vis_mi"].dropna().items():
        w = onemin.loc[t - pd.Timedelta(minutes=9): t]
        c = w["coeff"].to_numpy(float)
        ok = ~np.isnan(c) & (c > 0)
        if ok.sum() < 8:
            continue
        nd = w["nd"][ok]
        rows.append(dict(time=t, metar_vis=float(v), nd="N" if (nd == "N").mean() > 0.5 else "D",
                         coeffs=c[ok]))
    return pd.DataFrame(rows)


def _fit_one(pairs: pd.DataFrame, bs=np.round(np.arange(0.6, 1.41, 0.02), 2)) -> tuple[float, float]:
    """Grid over b; for each b the best a in log space; pick b by
    agreement of round-down(harmonic mean) with the reported METAR value."""
    use = pairs[(pairs["metar_vis"] > 0) & (pairs["metar_vis"] < MAX_VIS_MI)]
    if len(use) < 20:
        raise ValueError(f"only {len(use)} usable METAR pairs (< 20)")
    best = None
    for b in bs:
        m = np.array([np.mean(np.power(c, b)) for c in use["coeffs"]])
        # Reported value is a floor; use the midpoint to the next reportable step.
        lo = use["metar_vis"].to_numpy()
        nxt = REPORTABLE_MI[np.minimum(np.searchsorted(REPORTABLE_MI, lo, side="right"),
                                       len(REPORTABLE_MI) - 1)]
        target = np.where(nxt > lo, (lo + nxt) / 2, lo)
        a = float(np.exp(np.median(np.log(target * m))))
        pred = round_down_reportable(np.minimum(a / m, MAX_VIS_MI))
        score = float(np.mean(pred == lo))
        if best is None or score > best[2]:
            best = (a, float(b), score)
    return best[0], best[1]


def fit_calibration(pairs: pd.DataFrame, source: str = "") -> VisCalibration:
    d = pairs[pairs["nd"] == "D"]
    n = pairs[pairs["nd"] == "N"]
    a_d, b_d = _fit_one(d)
    a_n, b_n = _fit_one(n)
    return VisCalibration(a_d, b_d, a_n, b_n, len(d), len(n), source)


def agreement(pairs: pd.DataFrame, cal: VisCalibration) -> dict:
    """Share of METARs whose reported value matches the converted 1-min data."""
    out = {}
    if pairs is None or len(pairs) == 0 or "nd" not in pairs:
        return {"note": "no pairs (no AUTO METARs or no 1-minute data)"}
    for nd in ("D", "N"):
        sub = pairs[pairs["nd"] == nd]
        if not len(sub):
            continue
        hits, within1 = 0, 0
        for r in sub.itertuples(index=False):
            v = coeff_to_miles(r.coeffs, np.full(len(r.coeffs), nd), cal)
            hm = len(v) / np.sum(1.0 / v)
            pred = float(round_down_reportable(hm))
            hits += pred == r.metar_vis
            i, j = np.searchsorted(REPORTABLE_MI, [pred, r.metar_vis])
            within1 += abs(int(i) - int(j)) <= 1
        out[nd] = {"n": len(sub), "exact": hits / len(sub), "within_one_step": within1 / len(sub)}
    return out
