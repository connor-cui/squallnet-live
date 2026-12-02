# AI-assisted (Claude), 2026-12-02, see ai_log.md
"""Development harness for CHALLENGER models (retrospective work).

The frozen live model (models/frozen, tag model-v1-frozen) is never changed.
A challenger is a different recipe compared with the frozen recipe on the
development winters only, then (if pre-registered) scored on the live season
as a separate, retrospective result (CLAUDE.md fair-test rules).

Design
- Development winters: 2020-21 .. 2024-25 (train, calibrate and G2 winters;
  2024-25 became a model-selection winter after G2 attempt 2). The 2025-26
  holdout is refused (_guard).
- Leave-one-winter-out: for held-out winter V, the next winter (the previous
  one for the last winter) is the VALIDATION winter (early stopping and Platt
  calibration) and the remaining three winters train. Every candidate sees the
  same folds, so differences come from the recipe, not the data.
- Endpoint: weighted average precision (threshold-free; the confirmatory
  endpoint pre-registered in results/stage2_revision_protocol.md) at 60 and
  180 min, on rows where every baseline exists, as in freeze_basis().
  Reported per fold and pooled over the five held-out winters (pooled after
  each fold's Platt calibration, so the scales are comparable), with a paired
  day-bootstrap CI of (candidate - reference).
- Fitted out-of-fold predictions are cached under D:/claude/scratch, so a
  report can be rebuilt without refitting.
"""
from __future__ import annotations

import json
import time
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from . import config
from .dataset import HORIZONS

DEV_WINTERS = config.SPLITS["train"] + config.SPLITS["calibrate"] + config.SPLITS["g2_check"]
CACHE = Path(r"D:\claude\scratch\challenger_cache")
OUT_DIR = config.RESULTS / "challengers"
KEEP = ["station", "issue", "winter", "weight", "event_day"] + [f"y_{h}" for h in HORIZONS]


def _guard(winters):
    bad = set(winters) & set(config.SPLITS["holdout"] + config.SPLITS["live"])
    if bad:
        raise SystemExit(f"challenger work may not read the holdout or live winters: {sorted(bad)}")


def fold_plan(winters=DEV_WINTERS) -> list[dict]:
    """[{'test': V, 'valid': W, 'train': [...]}, ...] for leave-one-winter-out."""
    ws = list(winters)
    plan = []
    for i, v in enumerate(ws):
        valid = ws[i + 1] if i + 1 < len(ws) else ws[i - 1]
        plan.append({"test": v, "valid": valid, "train": [w for w in ws if w not in (v, valid)]})
    return plan


# ---------- candidates ------------------------------------------------------
# A candidate is fit(train_df, valid_df, seed) -> object with .predict(df)
# returning columns p_30, p_60, p_120, p_180 (higher = more likely).
CANDIDATES: dict[str, Callable] = {}
# Overrides applied to every SquallNet config built here (tests set a few
# epochs; empty for real runs).
CFG_OVERRIDES: dict = {}


def _cfg(**kw):
    from .model import ModelConfig
    return replace(ModelConfig(**kw), **CFG_OVERRIDES)


def candidate(name: str):
    def deco(f):
        CANDIDATES[name] = f
        return f
    return deco


@candidate("v1")
def _v1(train, valid, seed):
    """The frozen live model's recipe (model.ModelConfig defaults)."""
    from .model import fit
    return fit(train, valid, _cfg(seed=seed), log=lambda m: None)


@candidate("lgbm_default")
def _lgbm_default(train, valid, seed):
    """The LightGBM comparison exactly as trained for G2."""
    from .gbm import GBM
    return GBM(seed=seed).fit(train, valid)


@candidate("v1_pw1")
def _v1_pw1(train, valid, seed):
    """Frozen recipe with pos_weight 1: the plain survival likelihood. Rare-event
    weighting shifts probabilities (undone by Platt) and may cost ranking
    (Leinonen et al. 2022: unweighted CE nearly as good, better calibrated)."""
    from .model import fit
    return fit(train, valid, _cfg(seed=seed, pos_weight=1.0), log=lambda m: None)


def subsample_negative_days(df: pd.DataFrame, frac: float, seed: int) -> pd.DataFrame:
    """Keep every event day and a random `frac` of non-event days (whole days,
    so within-day correlation is kept), and divide the kept non-event rows'
    weights by `frac`, so the weighted likelihood stays unbiased (inverse-
    probability weighting, the same device as the day sample's weights)."""
    day = pd.to_datetime(df["issue"], utc=True).dt.normalize()
    ev = df["event_day"].to_numpy(bool)
    days = np.unique(day[~ev].to_numpy())
    rng = np.random.default_rng(seed)
    keep_days = set(rng.choice(days, size=max(1, int(round(frac * len(days)))), replace=False)) if len(days) else set()
    keep = ev | day.isin(keep_days).to_numpy()
    out = df.loc[keep].copy()
    out.loc[~out["event_day"].to_numpy(bool), "weight"] /= frac
    return out


class _Bag:
    """Mean of member probabilities (each member a FittedModel or GBM)."""

    def __init__(self, members):
        self.members = members

    def predict(self, df):
        return sum(m.predict(df) for m in self.members) / len(self.members)


@candidate("v1_negbag5")
def _v1_negbag5(train, valid, seed, k: int = 5, frac: float = 0.3):
    """Five frozen-recipe nets, each on all event days + a different 30 % of
    non-event days (reweighted). Bagging over days; ~2.5x faster per member."""
    from .model import fit
    return _Bag([fit(subsample_negative_days(train, frac, 1000 * seed + j), valid,
                     _cfg(seed=1000 * seed + j), log=lambda m: None) for j in range(k)])


class TunedGBM:
    """A FAIR unconstrained comparison (research notes, constrained_and_spatial.md):
    shallow trees with large leaves (single events can't be memorised), path
    smoothing, bagging and extra-trees randomisation, no class reweighting
    (Platt recalibrates; LightGBM's docs warn scale_pos_weight distorts
    probabilities), early stopping on validation average precision.
    `monotone`: the four SSP ingredients get the physics directions."""

    def __init__(self, seed: int = 0, monotone: bool = False, **params):
        from .features import INGREDIENTS, TRIGGER
        self.features = list(INGREDIENTS + TRIGGER)
        self.params = dict(n_estimators=3000, learning_rate=0.02, num_leaves=7, max_depth=4,
                           min_child_samples=1000, min_child_weight=1e-3, reg_lambda=5.0, path_smooth=50.0,
                           subsample=0.7, subsample_freq=1, colsample_bytree=0.7, extra_trees=True,
                           random_state=seed, verbose=-1, n_jobs=2,
                           metric="average_precision")
        if monotone:
            from .model import DIRECTION
            self.params["monotone_constraints"] = [int(DIRECTION.get(c, 0)) for c in self.features]
            self.params["monotone_constraints_method"] = "advanced"
        self.params.update(params)
        self.models = {}

    def fit(self, train, valid):
        import lightgbm as lgb
        for h in HORIZONS:
            m = lgb.LGBMClassifier(**self.params)
            m.fit(train[self.features], train[f"y_{h}"], sample_weight=train["weight"],
                  eval_set=[(valid[self.features], valid[f"y_{h}"])], eval_sample_weight=[valid["weight"]],
                  callbacks=[lgb.early_stopping(150, first_metric_only=True, verbose=False)])
            self.models[h] = m
        return self

    def predict(self, df):
        p = np.column_stack([self.models[h].predict_proba(df[self.features])[:, 1] for h in HORIZONS])
        p = np.maximum.accumulate(p, axis=1)
        return pd.DataFrame(p, columns=[f"p_{h}" for h in HORIZONS], index=df.index)


@candidate("lgbm_tuned")
def _lgbm_tuned(train, valid, seed):
    return TunedGBM(seed=seed).fit(train, valid)


@candidate("lgbm_mono")
def _lgbm_mono(train, valid, seed):
    return TunedGBM(seed=seed, monotone=True).fit(train, valid)


# ---------- running ---------------------------------------------------------
def load_frames(winters=DEV_WINTERS) -> dict:
    from .pipeline import features_path
    _guard(winters)
    return {w: pd.read_parquet(features_path(w)) for w in winters}


def _cache_path(name, test, seed, tag=""):
    return CACHE / f"{name}{tag}_test{test}_seed{seed}.parquet"


def oof_predictions(name: str, frames: dict, seeds=(0,), refit: bool = False, log=print,
                    fit_fn: Callable | None = None, cache: bool = True) -> pd.DataFrame:
    """Out-of-fold predictions for one candidate: for each fold, the mean over
    `seeds` of the raw probabilities, then Platt-calibrated on the fold's
    validation winter. Returns KEEP columns + raw_p{h} + p{h}."""
    from .evaluate import PlattCalibrator
    fit_fn = fit_fn or CANDIDATES[name]
    _guard(list(frames))
    parts = []
    for f in fold_plan(sorted(frames)):
        tr = pd.concat([frames[w] for w in f["train"]], ignore_index=True)
        va, te = frames[f["valid"]], frames[f["test"]]
        pv, pt = [], []
        for s in seeds:
            cp = _cache_path(name, f["test"], s)
            if cache and cp.exists() and not refit:
                z = pd.read_parquet(cp)
                pv.append(z[z["part"] == "valid"].drop(columns="part").reset_index(drop=True))
                pt.append(z[z["part"] == "test"].drop(columns="part").reset_index(drop=True))
                continue
            t0 = time.time()
            m = fit_fn(tr, va, s)
            a, b = m.predict(va).reset_index(drop=True), m.predict(te).reset_index(drop=True)
            log(f"{name} test={f['test']} seed={s}: fitted in {time.time() - t0:.0f} s")
            if cache:
                CACHE.mkdir(parents=True, exist_ok=True)
                pd.concat([a.assign(part="valid"), b.assign(part="test")], ignore_index=True).to_parquet(cp)
            pv.append(a)
            pt.append(b)
        rv, rt = sum(pv) / len(pv), sum(pt) / len(pt)
        cal = PlattCalibrator().fit(rv, va.reset_index(drop=True))
        ct = cal.transform(rt)
        out = te[[c for c in KEEP if c in te]].reset_index(drop=True).copy()
        for h in HORIZONS:
            out[f"raw_p{h}"] = rt[f"p_{h}"].to_numpy()
            out[f"p{h}"] = ct[f"p_{h}"].to_numpy()
        parts.append(out)
    return pd.concat(parts, ignore_index=True)


def baseline_frame(frames: dict) -> pd.DataFrame:
    from .evaluate import add_baseline_scores
    d = pd.concat([frames[w] for w in sorted(frames)], ignore_index=True)
    d = add_baseline_scores(d)
    cols = KEEP + [c for c in d.columns if c.endswith("_score_1h") or c.endswith("_score_3h")
                   or c == "persist_score"]
    return d[cols]


class FastAPBootstrap:
    """Day-block bootstrap of weighted average precision without copying rows.

    Resampling days with replacement (separately within event-day and
    non-event-day strata, as evaluate.day_bootstrap) is the same as giving
    each row weight w * (times its day was drawn). Each method's rows are
    sorted by score once; a resample is then cumulative sums over the fixed
    order. Same AP definition as evaluate.average_precision (ties grouped,
    NaN scores never alarm, positives with NaN scores count as misses)."""

    def __init__(self, df: pd.DataFrame, y_col: str, score_cols: dict):
        self.y = df[y_col].to_numpy(bool)
        self.w = df["weight"].to_numpy(float)
        day = pd.to_datetime(df["issue"], utc=True).dt.normalize()
        codes, uniq = pd.factorize(day)
        self.day_code = codes
        ev = df["event_day"].to_numpy(bool) if "event_day" in df else np.ones(len(df), bool)
        first = pd.Series(np.arange(len(df))).groupby(codes).first().to_numpy()
        self.strata = [np.flatnonzero(ev[first]), np.flatnonzero(~ev[first])]
        self.n_days = len(uniq)
        self.keys = list(score_cols)
        self.prep = {}
        for k, c in score_cols.items():
            s = df[c].to_numpy(float)
            ok = np.flatnonzero(~np.isnan(s))
            o = ok[np.argsort(-s[ok], kind="stable")]
            ss = s[o]
            last = np.r_[ss[1:] != ss[:-1], True] if len(ss) else np.zeros(0, bool)
            self.prep[k] = (o, np.flatnonzero(last))

    def _ap(self, k, wt):
        o, ends = self.prep[k]
        P = np.sum(wt[self.y])
        if P <= 0 or not len(o):
            return float("nan")
        yo, wo = self.y[o], wt[o]
        a = np.cumsum(np.where(yo, wo, 0.0))[ends]
        b = np.cumsum(np.where(yo, 0.0, wo))[ends]
        prec = np.divide(a, a + b, out=np.zeros_like(a), where=(a + b) > 0)
        return float(np.sum(np.diff(np.r_[0.0, a / P]) * prec))

    def point(self, mult=None):
        wt = self.w if mult is None else self.w * mult[self.day_code]
        return np.array([self._ap(k, wt) for k in self.keys])

    def run(self, n_boot: int, seed: int = 0) -> np.ndarray:
        rng = np.random.default_rng(seed)
        out = np.empty((n_boot, len(self.keys)))
        for b in range(n_boot):
            mult = np.zeros(self.n_days)
            for st in self.strata:
                if len(st):
                    np.add.at(mult, st[rng.integers(0, len(st), len(st))], 1.0)
            out[b] = self.point(mult)
        return out


def _parse(n: str, seeds):
    """'name' -> (name, seeds); 'name@k' -> seeds 0..k-1 averaged;
    'name#s' -> seed s alone. Cached single-seed fits are shared, so v1@5
    adds only seeds 1-4 to v1, and v1#1 is seed 1 of v1@2."""
    if "@" in n:
        b, k = n.split("@")
        return b, tuple(range(int(k)))
    if "#" in n:
        b, s = n.split("#")
        return b, (int(s),)
    return n, tuple(seeds)


def compare(names, frames: dict | None = None, seeds=(0,), reference: str = "v1", n_boot: int = 2000,
            horizons=(60, 180), log=print, tag: str = "", fit_fns: dict | None = None,
            cache: bool = True, out_dir: Path | None = None) -> dict:
    """Leave-one-winter-out comparison of candidates and baselines
    (results/challengers/protocol.md). Writes results/challengers/compare_<tag>.json."""
    from .evaluate import average_precision, brier, ci, methods
    frames = frames if frames is not None else load_frames()
    names = list(dict.fromkeys([reference] + list(names)))
    base = baseline_frame(frames)
    for n in names:
        b, sd = _parse(n, seeds)
        o = oof_predictions(b, frames, sd, log=log, fit_fn=(fit_fns or {}).get(b), cache=cache)
        for h in HORIZONS:
            base[f"{n}_p{h}"] = o[f"p{h}"].to_numpy()
            base[f"{n}_raw_p{h}"] = o[f"raw_p{h}"].to_numpy()
    res = {"run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "protocol": "results/challengers/protocol.md",
           "winters": sorted(frames), "folds": fold_plan(sorted(frames)), "seeds": list(seeds),
           "reference": reference, "candidates": names, "n_boot": n_boot, "horizons": {}}
    for h in horizons:
        bm = {k: c for k, c in methods(horizon=h).items() if k not in ("model", "lightgbm")}
        common = base.dropna(subset=list(bm.values())).reset_index(drop=True)
        y, w = common[f"y_{h}"].to_numpy(bool), common["weight"].to_numpy(float)
        per_fold = {}
        for v, g in common.groupby("winter"):
            yy, ww = g[f"y_{h}"].to_numpy(bool), g["weight"].to_numpy(float)
            per_fold[int(v)] = {"onsets": float(ww[yy].sum()),
                                **{n: average_precision(g[f"{n}_raw_p{h}"].to_numpy(float), yy, ww) for n in names},
                                **{k: average_precision(g[c].to_numpy(float), yy, ww) for k, c in bm.items()}}
        meths = {n: f"{n}_p{h}" for n in names}
        meths.update(bm)
        keys = list(meths)
        fb = FastAPBootstrap(common, f"y_{h}", meths)
        point = fb.point()
        dist = fb.run(n_boot, 0)
        jr = keys.index(reference)
        rate = float(w[y].sum() / w.sum())
        table = {}
        for j, k in enumerate(keys):
            r = {"ap": float(point[j]), "ap_ci95": ci(dist[:, j]), "lift_over_event_rate": float(point[j] / rate)}
            if k != reference:
                d = dist[:, j] - dist[:, jr]
                r.update(minus_reference=float(point[j] - point[jr]), minus_reference_ci95=ci(d),
                         p_one_sided_better=float(np.mean(d <= 0)),
                         folds_won=int(sum(per_fold[v][k] > per_fold[v][reference] for v in per_fold)))
            if k in names:
                r["brier_calibrated"] = brier(common[meths[k]].to_numpy(float), y.astype(float), w)
            table[k] = r
        ssp = common.loc[y, bm["ssp"]].to_numpy(float)
        res["horizons"][str(h)] = {
            "rows": len(common), "onsets": float(w[y].sum()), "event_rate": rate,
            "per_fold_ap": per_fold, "pooled": table,
            "ssp_zero_share_of_onsets": float(np.sum(w[y] * (ssp <= 0)) / w[y].sum()),
        }
        log(f"{h} min pooled AP: " + ", ".join(f"{k} {table[k]['ap']:.4f}" for k in keys))
    res["decisions"] = decide(res)
    od = out_dir or OUT_DIR
    od.mkdir(parents=True, exist_ok=True)
    out = od / f"compare_{tag or '_'.join(names)}.json"
    out.write_text(json.dumps(res, indent=2, default=str))
    log(f"-> {out}")
    return res


def decide(res: dict, horizon: str = "60", min_margin: float = 0.005) -> dict:
    """Decision rules of results/challengers/protocol.md section 4."""
    t = res["horizons"].get(horizon)
    if t is None:
        return {}
    ref = res["reference"]
    tab = t["pooled"]
    seed1 = f"{ref}#1" if f"{ref}#1" in res["candidates"] else None
    m = max(min_margin, abs(tab[seed1]["minus_reference"])) if seed1 else min_margin
    cands = [n for n in res["candidates"] if n not in (ref, seed1)]
    ps = {n: min(1.0, 2 * tab[n]["p_one_sided_better"]) for n in cands}   # Holm on 2 x one-sided share
    holm, still = {}, True
    for i, n in enumerate(sorted(cands, key=lambda n: ps[n])):
        ok = still and ps[n] <= 0.05 / (len(cands) - i)
        holm[n], still = ok, still and ok
    verdict = {}
    for n in cands:
        lo, hi = tab[n]["minus_reference_ci95"]
        if lo > 0 and tab[n]["folds_won"] >= 3 and holm[n]:
            verdict[n] = "better than reference"
        elif hi < 0:
            verdict[n] = "worse"
        elif lo > -m:
            verdict[n] = "non-inferior (no detectable gain)"
        else:
            verdict[n] = "no detectable difference"
    return {"horizon_min": int(horizon), "margin_m": m, "seed_noise_from": seed1, "holm_p": ps,
            "holm_pass": holm, "verdict": verdict}
