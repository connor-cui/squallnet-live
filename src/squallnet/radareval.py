# AI-assisted (Claude), 2026-12-10, see ai_log.md
"""Round-4 analyses that are reported but carry no verdict (protocol section 10):
R2 radar-only screening. Development winters only; exploratory."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import config

OUT = config.RESULTS / "challengers"


def _radar_only_fit(train, valid, seed):
    from .challenger import TunedGBM, _radar_cols
    g = TunedGBM(seed=seed)
    g.features = _radar_cols(objects=True)
    return g.fit(train, valid)


def screen(frames: dict, horizons=(60, 180), log=print) -> dict:
    """R2: AP of every radar column on its own (pooled over the development
    winters, both signs, nothing fitted), the SSP and HRRR-visibility baselines,
    v1's out-of-fold AP (cached), and a radar-only tuned LightGBM out of fold."""
    from .challenger import _radar_cols, baseline_frame, oof_predictions
    from .evaluate import average_precision, methods
    cols = _radar_cols(objects=True)
    df = pd.concat([frames[w][["station", "issue"] + cols] for w in sorted(frames)], ignore_index=True)
    base = baseline_frame(frames)
    v1 = oof_predictions("v1", frames, (0,), log=log)
    ro = oof_predictions("radar_only", frames, (0,), log=log, fit_fn=_radar_only_fit)
    for o in (base, v1, ro):              # same rows, same order (as challenger.compare checks)
        if not (o["station"].to_numpy() == df["station"].to_numpy()).all():
            raise RuntimeError("rows do not line up")
    res = {"winters": sorted(frames), "rows": int(len(df)), "horizons": {}}
    for h in horizons:
        y, w = base[f"y_{h}"].to_numpy(bool), base["weight"].to_numpy(float)
        r = {"event_rate": float(np.average(y, weights=w)), "positives": int(y.sum())}
        for k, c in methods(horizon=h).items():
            if c in base:
                r[f"baseline_{k}"] = average_precision(base[c].to_numpy(float), y, w)
        r["v1_oof"] = average_precision(v1[f"p{h}"].to_numpy(float), y, w)
        r["radar_only_lgbm_oof"] = average_precision(ro[f"p{h}"].to_numpy(float), y, w)
        feats = {}
        for c in cols:
            x = df[c].to_numpy(float)
            feats[c] = {"ap_plus": average_precision(x, y, w), "ap_minus": average_precision(-x, y, w),
                        "missing": float(np.isnan(x).mean())}
        r["features"] = dict(sorted(feats.items(), key=lambda kv: -max(kv[1]["ap_plus"], kv[1]["ap_minus"])))
        res["horizons"][str(h)] = r
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "radar_screen.json").write_text(json.dumps(res, indent=1))
    return res


# ---------- R6-R8: alternative targets (report only) ----------
def _next_onset(rows: pd.DataFrame, onsets: pd.DataFrame) -> np.ndarray:
    """Minutes from each row's issue to the next onset (strictly after) in
    `onsets` (columns station, onset) at the same station; inf if none."""
    out = np.full(len(rows), np.inf)
    t_all = pd.to_datetime(rows["issue"], utc=True).dt.tz_convert(None).to_numpy()
    for s, idx in rows.groupby("station").groups.items():
        idx = np.asarray(idx)
        on = np.sort(pd.to_datetime(onsets.loc[onsets["station"] == s, "onset"], utc=True)
                     .dt.tz_convert(None).to_numpy())
        if not len(on):
            continue
        t = t_all[idx]
        k = np.searchsorted(on, t, side="right")
        has = k < len(on)
        m = np.full(len(t), np.inf)
        m[has] = (on[k[has]] - t[has]) / np.timedelta64(1, "m")
        out[idx] = m
    return out


def _neighbour_onsets(onsets: pd.DataFrame, radius_km: float) -> pd.DataFrame:
    """Each onset copied to every station within radius_km (itself included)."""
    st = pd.read_csv(config.PROCESSED / "stations_v1.csv")
    lat, lon = np.radians(st["lat"].to_numpy()), np.radians(st["lon"].to_numpy())
    d = 6371 * np.arccos(np.clip(np.sin(lat[:, None]) * np.sin(lat[None]) + np.cos(lat[:, None]) * np.cos(lat[None])
                                 * np.cos(lon[:, None] - lon[None]), -1, 1))
    near = {s: st["station"].to_numpy()[d[i] <= radius_km] for i, s in enumerate(st["station"])}
    parts = [pd.DataFrame({"station": near.get(r.station, [r.station]), "onset": r.onset})
             for r in onsets.itertuples(index=False)]
    return pd.concat(parts, ignore_index=True) if parts else onsets[["station", "onset"]]


def alt_targets(frames: dict, names: list, seeds=(0, 1, 2), horizons=(60, 180), n_boot: int = 1000,
                reference: str = "v1", tag: str = "", log=print) -> dict:
    """AP of each model under alternative targets, and its difference from the
    reference with a day-bootstrap 95% interval. No verdicts (protocol section 10).
      strict          the frozen label (as in the comparisons)
      fast_fall       strict onsets with fall time <= 10 min; rows whose window
                      holds only slower onsets are left out (dataset.subset_targets)
      station_only    the station label before the radar rule (catalog_station);
                      rows inside a station-only event are left out
      type_<k>        strict onsets with all three signals / two signals;
                      windows holding only the other kind are left out
      nbhd50          a strict onset at any station within 50 km"""
    from .challenger import FastAPBootstrap, _parse, baseline_frame, oof_predictions
    from .dataset import fast_fall
    base = baseline_frame(frames)
    names = list(dict.fromkeys([reference] + list(names)))
    for n in names:
        b, sd = _parse(n, seeds)
        o = oof_predictions(b, frames, sd, log=log)
        if not (o["station"].to_numpy() == base["station"].to_numpy()).all():
            raise RuntimeError(f"{n}: rows do not line up")
        for h in horizons:
            base[f"{n}_p{h}"] = o[f"p{h}"].to_numpy()
    cat = pd.read_parquet(config.PROCESSED / "catalog_final.parquet")
    cat = cat[cat["winter"].isin(sorted(frames)) & cat["strict"].astype(bool)].copy()
    cat["onset"] = pd.to_datetime(cat["onset"], utc=True)
    # R7 split (fixed 2026-12-10 before any radar result): strict events are by
    # definition not synoptic and almost never lake-wind (5%), so split by the
    # catalog's signal count: all three signals (temperature drop, gust rise,
    # pressure jump: the classic frontal squall) vs two.
    cat["kind"] = np.where(cat["n_signals"] >= 3, "three_signal", "two_signal")
    sto = pd.read_parquet(config.PROCESSED / "catalog_station.parquet")
    sto = sto[sto["winter"].isin(sorted(frames))]
    sto_strict = sto[sto["strict"].astype(bool)].copy()
    t_strict = _next_onset(base, cat)
    t_fast = _next_onset(base, cat[fast_fall(cat).to_numpy()])
    t_slow = _next_onset(base, cat[~fast_fall(cat).to_numpy()])
    t_sto = _next_onset(base, sto_strict)
    t_nb = _next_onset(base, _neighbour_onsets(cat, 50.0))
    issue = pd.to_datetime(base["issue"], utc=True)
    busy_sto = np.zeros(len(base), bool)                       # inside a station-only event
    for s, idx in base.groupby("station").groups.items():
        idx = np.asarray(idx)
        ev = sto[sto["station"] == s]
        t = issue.iloc[idx]
        for r in ev.itertuples(index=False):
            stop = r.end if pd.notna(r.end) else r.onset + pd.Timedelta(minutes=90)
            busy_sto[idx] |= ((t >= pd.Timestamp(r.drop_start)) & (t < pd.Timestamp(stop))).to_numpy()
    kinds = {k: _next_onset(base, cat[cat["kind"] == k]) for k in ("three_signal", "two_signal")}
    res = {"tag": tag, "reference": reference, "names": names, "seeds": list(seeds), "n_boot": n_boot,
           "winters": sorted(frames), "targets": {}}
    for h in horizons:
        specs = {"strict": (t_strict <= h, np.ones(len(base), bool)),
                 "fast_fall": (t_fast <= h, ~((t_slow <= h) & ~(t_fast <= h))),
                 "station_only": (t_sto <= h, ~busy_sto | (t_sto <= h)),
                 "nbhd50": (t_nb <= h, np.ones(len(base), bool))}
        for k, tk in kinds.items():
            specs[f"type_{k}"] = (tk <= h, ~((t_strict <= h) & ~(tk <= h)))
        for tname, (y, keep) in specs.items():
            d = base.loc[keep].reset_index(drop=True).assign(_y=y[keep])
            cols = {n: f"{n}_p{h}" for n in names}
            bs = FastAPBootstrap(d, "_y", cols)
            pt = bs.point()
            bt = bs.run(n_boot, seed=h)
            r = {"positives": int(d["_y"].sum()), "rows": int(len(d)),
                 "ap": {n: float(pt[i]) for i, n in enumerate(names)}, "minus_reference": {}}
            for i, n in enumerate(names[1:], start=1):
                diff = bt[:, i] - bt[:, 0]
                r["minus_reference"][n] = {"point": float(pt[i] - pt[0]),
                                           "ci95": [float(np.nanpercentile(diff, 2.5)), float(np.nanpercentile(diff, 97.5))],
                                           "share_above_0": float(np.nanmean(diff > 0))}
            res["targets"][f"{tname}@{h}"] = r
            log(f"{tname}@{h}: positives {r['positives']}, " + ", ".join(f"{n} {v:.4f}" for n, v in r["ap"].items()))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"radar_alt_targets_{tag or 'run'}.json").write_text(json.dumps(res, indent=1))
    return res
