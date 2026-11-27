# AI-assisted (Claude), 2026-11-27, see ai_log.md
"""Stage 2: how the lake rule's upwind reach and wind cut change the label.

For every event that passes the station rules except the lake rule and passes
the radar test ("radar-ok candidates"), the lake-wind fraction is recomputed
for each sector table (one per reach). For each (reach, wind cut) the table
gives the strict count and the hand-checked precision of judged events that
stay strict. Judged events are pooled over all hand-check rounds, so this is
an in-sample guide (see results/stage2_lake_zone.md).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import asos1min, config, handcheck
from .label import LabelParams, in_sector
from .lakes import parse_sector

REACHES_KM = (50, 100, 150, 200, 250, 300)
WIND_CUTS = (0.5, 0.3, 0.1)


def radar_ok_candidates(catalog: pd.DataFrame, p: LabelParams | None = None) -> pd.DataFrame:
    p = p or LabelParams()
    c = catalog
    pre = (c["n_signals"] >= p.min_signals) & c["recovered"].astype(bool) \
        & ~c["synoptic"].astype(bool) & ~c["warm"].astype(bool)
    return c[pre & (c["radar_class"] == "ok")].copy()


def judged_verdicts(rounds=(1, 2, 3, 4)) -> pd.DataFrame:
    rows = []
    for k in rounds:
        p = handcheck.round_paths(k)
        u = handcheck.unblind(pd.read_csv(p["blind"]), pd.read_csv(p["verdicts"]))
        u["t"] = pd.to_datetime(u["onset"], utc=True)
        u["round"] = k
        rows.append(u[["station", "t", "verdict", "round"]].dropna(subset=["verdict"]))
    return pd.concat(rows, ignore_index=True)


def attach_verdicts(cand: pd.DataFrame, judged: pd.DataFrame, tol_min: int = 30) -> pd.DataFrame:
    """First judged verdict for the same station within tol_min of the onset."""
    out = cand.copy()
    out["verdict"], out["vround"] = None, np.nan
    tol = pd.Timedelta(minutes=tol_min)
    for i, r in out.iterrows():
        m = judged[(judged["station"] == r["station"]) & ((judged["t"] - r["onset"]).abs() <= tol)]
        if len(m):
            out.at[i, "verdict"], out.at[i, "vround"] = m.iloc[0]["verdict"], m.iloc[0]["round"]
    return out


def lake_fractions(cand: pd.DataFrame, directions: dict, sectors: pd.Series) -> pd.Series:
    """directions: {row index: wind-from directions in the lake window}."""
    vals = {}
    for i, d in directions.items():
        sec = parse_sector(sectors.get(cand.at[i, "station"]))
        vals[i] = float(np.mean([in_sector(x, sec) for x in d])) if len(d) else np.nan
    return pd.Series(vals).reindex(cand.index)


def zone_table(cand: pd.DataFrame, fractions: dict, cuts=WIND_CUTS) -> pd.DataFrame:
    """fractions: {reach_km: Series of lake-wind fractions aligned to cand}."""
    rows = []
    for km, frac in fractions.items():
        for cut in cuts:
            lake = (frac >= cut).fillna(False).to_numpy()
            keep, flag = cand[~lake], cand[lake]
            j, fj = keep[keep["verdict"].notna()], flag[flag["verdict"].notna()]
            r4 = j[j["vround"] == 4]
            rows.append(dict(reach_km=km, wind_cut=cut, strict=len(keep), judged=len(j),
                             squall=int((j["verdict"] == "squall").sum()),
                             precision=round(float((j["verdict"] == "squall").mean()), 3) if len(j) else np.nan,
                             flagged_judged=len(fj), flagged_squall=int((fj["verdict"] == "squall").sum()),
                             round4=f"{int((r4['verdict'] == 'squall').sum())}/{len(r4)}"))
    return pd.DataFrame(rows)


def pick(table: pd.DataFrame, min_strict: int = 200, tol: float = 0.02) -> pd.Series:
    """The rule stated before the table was seen: >= min_strict events; highest
    pooled precision; within tol of the best take the shortest reach, then the
    highest wind cut."""
    ok = table[table["strict"] >= min_strict]
    best = ok["precision"].max()
    near = ok[ok["precision"] >= best - tol - 1e-9]
    return near.sort_values(["reach_km", "wind_cut"], ascending=[True, False]).iloc[0]


def run(catalog: pd.DataFrame, sector_files: dict, p: LabelParams | None = None) -> pd.DataFrame:
    p = p or LabelParams()
    cand = attach_verdicts(radar_ok_candidates(catalog, p), judged_verdicts())
    cand["onset"] = pd.to_datetime(cand["onset"], utc=True)
    dirs = {}
    for (s, w), g in cand.groupby(["station", "winter"]):
        df = asos1min.load_station_winter(s, int(w), config.RAW_1MIN)
        for i, r in g.iterrows():
            dirs[i] = df.loc[r["onset"]: r["onset"] + pd.Timedelta(minutes=p.lake_window_min),
                             "drct"].dropna().to_numpy()
    fr = {km: lake_fractions(cand, dirs, pd.read_csv(f).set_index("station")["lake_sector"])
          for km, f in sector_files.items()}
    return zone_table(cand, fr)
