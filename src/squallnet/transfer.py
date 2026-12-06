"""Forward-chaining folds and leave-region-out transfer (round-1 future-work ranks 3 and 10).

AI-assisted (Claude), 2026-12-06, see ai_log.md. Development winters only;
the frozen model and the holdout are untouched. Numbers count as results only
when Connor runs the commands.

- forward_plan(): train only on winters BEFORE the validation and test winters
  (2022, 2023, 2024 as test winters). A check that leave-one-winter-out, which
  trains on later winters too, did not flatter any model (Vorndran et al. 2022).
- Leave-region-out: for each region R and each leave-one-winter-out fold, the
  same recipe is fitted twice, on all stations ("in-region") and on stations
  outside R only ("out-of-region"), and both are scored on R's stations in the
  test winter. The transfer gap is AP(in) - AP(out). The physics claim
  predicts a smaller gap for the physics-structured models than for LightGBM.
- rescale="station_z" (variant): each ingredient is replaced by its z-score
  against that station's training-winter climatology, a simple
  climate-invariant input (in the spirit of Beucler et al. 2024; a simplified
  version, not their physical rescaling).
Caching: fits go through the challenger cache; a different fold layout or a
station subset gives different frames or fold dicts, so different keys.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config
from .dataset import HORIZONS
from .evaluate import average_precision
from .features import INGREDIENTS

REGIONS = {"west_lakes": ("WI", "IL", "MI"), "ohio_valley": ("OH", "IN"), "ny_pa": ("NY", "PA"),
           "northeast_coast": ("MA", "ME", "CT", "NH", "VT", "RI", "NJ")}


def forward_plan(winters) -> list[dict]:
    ws = sorted(winters)
    return [{"test": ws[i], "valid": ws[i - 1], "train": ws[:i - 1]} for i in range(2, len(ws))]


def station_regions(stations: pd.DataFrame | None = None) -> dict:
    st = stations if stations is not None else pd.read_csv(config.PROCESSED / "stations_v1.csv")
    m = {s: r for r, states in REGIONS.items() for s in states}
    return {row.station: m.get(row.state, "other") for row in st.itertuples()}


def station_z(frames: dict, train_winters, cols=INGREDIENTS) -> dict:
    """Ingredients as z-scores against each station's training-winter mean/std
    (stations unseen in training fall back to the pooled training stats)."""
    tr = pd.concat([frames[w] for w in train_winters], ignore_index=True)
    stats = tr.groupby("station")[list(cols)].agg(["mean", "std"])
    pooled = {c: (tr[c].mean(), tr[c].std()) for c in cols}
    out = {}
    for w, d in frames.items():
        d = d.copy()
        for c in cols:
            mu = d["station"].map(stats[(c, "mean")]).fillna(pooled[c][0])
            sd = d["station"].map(stats[(c, "std")]).replace(0, np.nan).fillna(pooled[c][1])
            d[c] = (d[c] - mu) / sd
        d.attrs = dict(frames[w].attrs)
        out[w] = d
    return out


def fit_plan(name: str, frames: dict, plan: list, seeds=(0,), fit_fn=None, cache: bool = True,
             keep_train=None, keep_test=None, log=print) -> pd.DataFrame:
    """Out-of-fold calibrated predictions for an arbitrary fold plan.
    keep_train / keep_test: functions frame -> boolean mask (station subsets)."""
    from . import challenger
    from .evaluate import PlattCalibrator
    fn = fit_fn or challenger.CANDIDATES[name]
    cache = cache and fit_fn is None
    parts = []
    for f in plan:
        sub = {}
        for w in [f["test"], f["valid"]] + list(f["train"]):
            d = frames[w]
            m = (keep_test if w == f["test"] else keep_train)
            d = d[m(d)].reset_index(drop=True) if m is not None else d.reset_index(drop=True)
            d.attrs = dict(frames[w].attrs)
            sub[w] = d
        tr = pd.concat([sub[w] for w in f["train"]], ignore_index=True)
        va, te = sub[f["valid"]], sub[f["test"]]
        pv, pt = [], []
        for s in seeds:
            cp = challenger._cache_path(name, f, s, sub, fn) if cache else None
            if cp is not None and cp.exists():
                z = pd.read_parquet(cp)
                zv, zt = z[z["part"] == "valid"].reset_index(drop=True), z[z["part"] == "test"].reset_index(drop=True)
                challenger._check_rows(zv, va, "validation"), challenger._check_rows(zt, te, "test")
                cols = [f"p_{h}" for h in HORIZONS]
                pv.append(zv[cols])
                pt.append(zt[cols])
                continue
            mdl = fn(tr, va, s)
            a, b = mdl.predict(va).reset_index(drop=True), mdl.predict(te).reset_index(drop=True)
            log(f"{name} test={f['test']} train={f['train']} seed={s}: fitted")
            if cp is not None:
                challenger.CACHE.mkdir(parents=True, exist_ok=True)
                rows = lambda d, p, part: pd.concat([d[["station", "issue"]], p], axis=1).assign(part=part)
                pd.concat([rows(va, a, "valid"), rows(te, b, "test")], ignore_index=True).to_parquet(cp)
            pv.append(a)
            pt.append(b)
        rv, rt = sum(pv) / len(pv), sum(pt) / len(pt)
        ct = PlattCalibrator().fit(rv, va).transform(rt)
        out = te[[c for c in challenger.KEEP if c in te]].copy()
        for h in HORIZONS:
            out[f"p{h}"] = ct[f"p_{h}"].to_numpy()
        parts.append(out)
    return pd.concat(parts, ignore_index=True)


def forward_compare(names, frames: dict, seeds=(0,), fit_fns: dict | None = None, log=print) -> dict:
    """AP per model on forward-chaining folds (test winters 2022-2024)."""
    plan = forward_plan(frames)
    res = {"plan": plan, "models": {}}
    for n in names:
        from .challenger import CANDIDATES
        from .hybrid import NeedsTwoWinters
        fn = (fit_fns or {}).get(n) or CANDIDATES.get(n)
        if getattr(fn, "_needs_two_train_winters", False):
            res["models"][n] = {"skipped": "cross-fits by winter; the first forward fold has one training winter"}
            log(f"{n} skipped (needs two training winters)")
            continue
        try:
            o = fit_plan(n, frames, plan, seeds, fit_fn=(fit_fns or {}).get(n), log=log)
        except NeedsTwoWinters as e:   # only this; other errors are real bugs and propagate (second review)
            res["models"][n] = {"skipped": str(e)}
            log(f"{n} skipped: {e}")
            continue
        y60, y180, w = o["y_60"].to_numpy(bool), o["y_180"].to_numpy(bool), o["weight"].to_numpy(float)
        res["models"][n] = {"ap_60": average_precision(o["p60"].to_numpy(), y60, w),
                            "ap_180": average_precision(o["p180"].to_numpy(), y180, w),
                            "per_winter_ap_60": {int(v): average_precision(g["p60"].to_numpy(), g["y_60"].to_numpy(bool),
                                                                           g["weight"].to_numpy(float))
                                                 for v, g in o.groupby("winter")}}
    return res


def region_transfer(names, frames: dict, seeds=(0,), regions: list | None = None, rescale: str | None = None,
                    fit_fns: dict | None = None, stations: pd.DataFrame | None = None, log=print) -> dict:
    """In-region vs out-of-region AP on each region's stations (leave-one-winter-out)."""
    from .challenger import CANDIDATES, fold_plan
    if rescale == "station_z":
        # recipes that apply the SSP formula to raw units break on z-scored inputs (review 2026-12-06)
        for n in names:
            o = getattr((fit_fns or {}).get(n) or CANDIDATES.get(n), "_opts", {}) or {}
            if o.get("offset") == "ssp" or o.get("init") == "ssp" or o.get("kind") in ("spline_aux", "spline_student", "new_spline"):
                raise ValueError(f"{n} reads ingredient units physically (SSP formula); not valid with rescale=station_z")
    reg = station_regions(stations)
    regions = regions or sorted(set(reg.values()) - {"other"})
    plan = fold_plan(sorted(frames))
    res = {"regions": regions, "rescale": rescale, "models": {}}
    for n in names:
        per = {}
        ins, outs = [], []
        fn = (fit_fns or {}).get(n)
        # in-region fits train on every station, so one fit per fold serves every region
        fr_by_fold = {f["test"]: (station_z(frames, f["train"]) if rescale == "station_z" else frames) for f in plan}
        full = {f["test"]: fit_plan(n, fr_by_fold[f["test"]], [f], seeds, fit_fn=fn, log=log) for f in plan}
        for R in regions:
            in_R = lambda d, R=R: d["station"].map(reg).eq(R).to_numpy()
            not_R = lambda d, R=R: ~d["station"].map(reg).eq(R).to_numpy()
            o_in, o_out = [], []
            for f in plan:
                o = full[f["test"]]
                o_in.append(o[in_R(o)].reset_index(drop=True))
                o_out.append(fit_plan(n, fr_by_fold[f["test"]], [f], seeds, fit_fn=fn, keep_train=not_R,
                                      keep_test=in_R, log=log))
            a, b = pd.concat(o_in, ignore_index=True), pd.concat(o_out, ignore_index=True)
            y, w = a["y_60"].to_numpy(bool), a["weight"].to_numpy(float)
            per[R] = {"onsets_60": float(w[y].sum()), "ap_in_60": average_precision(a["p60"].to_numpy(), y, w),
                      "ap_out_60": average_precision(b["p60"].to_numpy(), y, w)}
            per[R]["gap_60"] = per[R]["ap_in_60"] - per[R]["ap_out_60"]
            ins.append(a.assign(region=R))
            outs.append(b.assign(region=R))
        A, B = pd.concat(ins, ignore_index=True), pd.concat(outs, ignore_index=True)
        y, w = A["y_60"].to_numpy(bool), A["weight"].to_numpy(float)
        res["models"][n] = {"per_region": per, "ap_in_60": average_precision(A["p60"].to_numpy(), y, w),
                            "ap_out_60": average_precision(B["p60"].to_numpy(), y, w),
                            "_scores": (A[["station", "issue", "winter", "weight", "y_60", "p60"]], B["p60"].to_numpy())}
        res["models"][n]["gap_60"] = res["models"][n]["ap_in_60"] - res["models"][n]["ap_out_60"]
    return res


def gap_difference(res: dict, a: str, b: str, n_boot: int = 1000, seed: int = 0) -> dict:
    """Day-bootstrap of (gap_a - gap_b): positive means `a` loses more when moved out of region."""
    A, pa_out = res["models"][a]["_scores"]
    B, pb_out = res["models"][b]["_scores"]
    if not (A["station"].to_numpy() == B["station"].to_numpy()).all():
        raise RuntimeError("region-transfer rows differ between models")
    y, w = A["y_60"].to_numpy(bool), A["weight"].to_numpy(float)
    pa_in, pb_in = A["p60"].to_numpy(), B["p60"].to_numpy()
    day = pd.factorize(pd.to_datetime(A["issue"], utc=True).dt.normalize())[0]
    by_day = [np.flatnonzero(day == k) for k in range(day.max() + 1)]
    gap = lambda ix: ((average_precision(pa_in[ix], y[ix], w[ix]) - average_precision(pa_out[ix], y[ix], w[ix]))
                      - (average_precision(pb_in[ix], y[ix], w[ix]) - average_precision(pb_out[ix], y[ix], w[ix])))
    point = gap(np.arange(len(y)))
    rng = np.random.default_rng(seed)
    bs = np.array([gap(np.concatenate([by_day[k] for k in rng.integers(0, len(by_day), len(by_day))]))
                   for _ in range(n_boot)])
    return {"gap_a_minus_gap_b": float(point), "ci95": [float(np.nanquantile(bs, 0.025)), float(np.nanquantile(bs, 0.975))],
            "a": a, "b": b}
