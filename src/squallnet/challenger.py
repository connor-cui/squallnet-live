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
import os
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
# SQUALLNET_CACHE overrides the folder (Colab keeps it on Google Drive so runs resume);
# AI-assisted (Claude), 2026-12-06, see ai_log.md
CACHE = Path(os.environ.get("SQUALLNET_CACHE", r"D:\claude\scratch\challenger_cache"))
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
    k = max(1, int(round(frac * len(days)))) if len(days) else 0
    keep_days = set(rng.choice(days, size=k, replace=False)) if k else set()
    keep = ev | day.isin(keep_days).to_numpy()
    out = df.loc[keep].copy()
    if k:   # divide by the realised sampling probability k/n (audit 2026-12-02)
        out.loc[~out["event_day"].to_numpy(bool), "weight"] /= k / len(days)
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


# ---------- round 2: fixes from the 2026-12-02 diagnostics -------------------
# AI-assisted (Claude), 2026-12-02, see ai_log.md and results/challengers/protocol.md
# section 7 (registered before any of these was fitted). model_v2.py is hashed
# into their cache key (_extra_code); the round-1 keys are unchanged.
def _cfg2(**kw):
    from .model_v2 import ModelConfigV2
    return replace(ModelConfigV2(**kw), **CFG_OVERRIDES)


def _v2(**opts):
    def fit_fn(train, valid, seed):
        from .model_v2 import fit_v2
        return fit_v2(train, valid, _cfg2(seed=seed, **opts), log=lambda *_: None)
    fit_fn._extra_code = ("model_v2.py",)
    fit_fn._opts = dict(opts)
    return fit_fn


ROUND2 = {
    "v2_prior": dict(prior_init=True),                                        # starting bias only
    "v2_pw1_fix": dict(prior_init=True, pos_weight=1.0, stop_on="ap"),        # repair of v1_pw1
    "v2_pw1_wd": dict(prior_init=True, pos_weight=1.0, stop_on="ap", weight_decay=5e-6),  # + loss-scale fix
    "v2_seg": dict(prior_init=True, seg_scale=True),                          # horizon structure
    "v2_full": dict(prior_init=True, seg_scale=True, stop_on="ap"),           # all three
}
for _n, _o in ROUND2.items():
    CANDIDATES[_n] = _v2(**_o)


# ---------- round 3: extended inputs and the research-backed models -----------
# AI-assisted (Claude), 2026-12-02, see protocol.md section 9 (registered before any
# round-3 fit). Needs load_frames(extended=True). model_v3.py and features_x.py are
# hashed into their cache keys.
def _r3(kind: str, **opts):
    def fit_fn(train, valid, seed):
        from . import model_v3 as m3
        if kind == "gbm":
            return m3.GBMX(seed=seed, **opts).fit(train, valid)
        if kind == "gbm_additive":     # interaction test M0: every feature in its own group
            g = m3.GBMX(seed=seed, monotone=True)
            g.base.params["interaction_constraints"] = [[i] for i in range(len(g.base.features))]
            return g.fit(train, valid)
        if kind == "aux":
            cat = pd.read_parquet(config.PROCESSED / "catalog_final.parquet")
            cat = cat[cat["winter"].isin(sorted(train["winter"].unique()))]
            return m3.AuxGBMX(seed=seed, monotone=True, catalog=cat).fit(train, valid)
        if kind == "v3":
            return m3.fit_v3(train, valid, replace(m3.ConfigV3(seed=seed, **opts), **CFG_OVERRIDES),
                             log=lambda *_: None)
        raise ValueError(kind)
    fit_fn._extra_code = ("model_v3.py", "features_x.py")
    fit_fn._opts = {"kind": kind, **opts}
    fit_fn._uses_extra = True
    fit_fn._needs_two_train_winters = kind == "aux"     # not hashed: keys unchanged
    return fit_fn


ROUND3 = {
    "lgbm_x": _r3("gbm"),                          # tuned LightGBM, all extended inputs
    "lgbm_mono_x": _r3("gbm", monotone=True),      # + physics directions on every ingredient column
    "lgbm_add_x": _r3("gbm_additive"),             # interaction test M0 (additive, monotone)
    "lgbm_aux_x": _r3("aux"),                      # two-stage: any collapse -> squall
    "v3": _r3("v3"),                               # physics hazard, lead-matched + context + clean recipe
}
CANDIDATES.update(ROUND3)
ROUND3_FAMILY = ("lgbm_x", "lgbm_mono_x", "lgbm_aux_x", "v3@3")   # lgbm_add_x is a diagnostic

# ---------- hybrids (round-2 plan step 3) -------------------------------------
# AI-assisted (Claude), 2026-12-06, see ai_log.md and docs/experiments/variants.md V3.
# Base inputs only (no extended columns), so no regime-row leak. hybrid.py is
# hashed into the cache key.
def _hyb(offset: str):
    def fit_fn(train, valid, seed):
        from .hybrid import PhysicsOffsetGBM
        return PhysicsOffsetGBM(seed=seed, offset=offset).fit(train, valid)
    fit_fn._extra_code = ("hybrid.py", "thermo.py")
    fit_fn._opts = {"kind": "physics_offset_gbm", "offset": offset}
    fit_fn._extra_src = (_v1, _cfg) if offset == "v1" else ()
    fit_fn._needs_two_train_winters = offset == "v1"
    return fit_fn


HYBRIDS = {"hyb_offset_ssp": _hyb("ssp"), "hyb_offset_v1": _hyb("v1")}
CANDIDATES.update(HYBRIDS)


# Spline hazard (round-2 plan step 2; docs/experiments/variants.md V4). Base inputs only.
def _spl(init: str, trigger_structure: str = "free"):
    def fit_fn(train, valid, seed):
        from .splinehazard import SplineConfig, fit_spline
        return fit_spline(train, valid, replace(SplineConfig(seed=seed, init=init, trigger_structure=trigger_structure), **{
            k: v for k, v in CFG_OVERRIDES.items() if k in SplineConfig.__dataclass_fields__}), log=lambda *_: None)
    fit_fn._extra_code = ("splinehazard.py",)
    fit_fn._opts = {"kind": "spline_hazard", "init": init, "trigger_structure": trigger_structure}
    return fit_fn


SPLINES = {"spline_ssp": _spl("ssp"), "spline_flat": _spl("flat"), "spline_ssp_dec": _spl("ssp", "decreasing")}
CANDIDATES.update(SPLINES)


# New physical evidence (round-2 plan steps 5-7; docs/experiments/variants.md V6).
# Need load_frames(new_features=True). newfeatures.py is hashed into the key.
def _new(kind: str):
    def fit_fn(train, valid, seed):
        from .features import INGREDIENTS, TRIGGER
        from .newfeatures import NEW_COLS
        if kind == "lgbm":
            g = TunedGBM(seed=seed)
            g.features = list(INGREDIENTS + TRIGGER) + list(NEW_COLS)
            return g.fit(train, valid)
        if kind == "spline":
            from .splinehazard import SplineConfig, fit_spline
            return fit_spline(train, valid, SplineConfig(seed=seed, init="ssp", trigger=list(TRIGGER) + list(NEW_COLS)),
                              log=lambda *_: None)
        raise ValueError(kind)
    fit_fn._extra_code = ("newfeatures.py", "splinehazard.py")
    fit_fn._opts = {"kind": f"new_{kind}"}
    fit_fn._uses_extra = True
    return fit_fn


NEWEVIDENCE = {"lgbm_new": _new("lgbm"), "spline_ssp_new": _new("spline")}
CANDIDATES.update(NEWEVIDENCE)


# Aux-offset spline and distilled student spline (round-2 plan steps 4 and 9;
# docs/experiments/variants.md V9). Base inputs only.
def _splus(kind: str, mimic: float = 0.0):
    def fit_fn(train, valid, seed):
        from .splineplus import AuxSpline, StudentSpline
        if kind == "aux":
            return AuxSpline(seed=seed).fit(train, valid)
        return StudentSpline(seed=seed, mimic_weight=mimic).fit(train, valid)
    fit_fn._extra_code = ("splineplus.py", "splinehazard.py", "model_v3.py", "diagnostics.py")
    fit_fn._opts = {"kind": f"spline_{kind}", "mimic": mimic}
    fit_fn._needs_two_train_winters = True
    if kind == "aux":                 # the aux target comes from the catalog (second review)
        fit_fn._extra_data = ("catalog_final.parquet",)
    return fit_fn


SPLINEPLUS = {"spline_aux": _splus("aux"), "spline_student_w03": _splus("student", 0.3),
              "spline_student_w1": _splus("student", 1.0)}
CANDIDATES.update(SPLINEPLUS)

# ---------- round 4: observed radar ------------------------------------------
# AI-assisted (Claude), 2026-12-10, see results/challengers/protocol.md section 10
# (registered before any round-4 fit). Needs load_frames(radar=True).
def _radar_cols(objects: bool = False):
    from .radarfx import COLUMNS
    cols = list(COLUMNS)
    if objects:
        from .radarobj import COLUMNS as OBJ
        cols += list(OBJ)
    return cols


class TunedGBM32(TunedGBM):
    """TunedGBM fitted on float32 inputs (half the memory of the float64 copy
    LightGBM otherwise makes). Used by the round-4 recipes only, so the cache
    keys of every earlier recipe (which hash TunedGBM's source) are unchanged.
    AI-assisted (Claude), 2026-12-10: added after round 4 ran out of memory."""

    def fit(self, train, valid):
        import lightgbm as lgb
        Xt = train[self.features].astype(np.float32)
        Xv = valid[self.features].astype(np.float32)
        for h in HORIZONS:
            m = lgb.LGBMClassifier(**self.params)
            m.fit(Xt, train[f"y_{h}"], sample_weight=train["weight"],
                  eval_set=[(Xv, valid[f"y_{h}"])], eval_sample_weight=[valid["weight"]],
                  callbacks=[lgb.early_stopping(150, first_metric_only=True, verbose=False)])
            self.models[h] = m
        return self

    def predict(self, df):
        X = df[self.features].astype(np.float32)
        p = np.column_stack([self.models[h].predict_proba(X)[:, 1] for h in HORIZONS])
        p = np.maximum.accumulate(p, axis=1)
        return pd.DataFrame(p, columns=[f"p_{h}" for h in HORIZONS], index=df.index)


def _rad(kind: str):
    def fit_fn(train, valid, seed):
        from .features import INGREDIENTS, TRIGGER
        if kind in ("lgbm", "lgbm_mono", "lgbm_obj"):
            g = TunedGBM32(seed=seed, monotone=(kind == "lgbm_mono"))
            g.features = list(INGREDIENTS + TRIGGER) + _radar_cols(kind == "lgbm_obj")
            if kind == "lgbm_mono":
                from .model import DIRECTION
                g.params["monotone_constraints"] = [int(DIRECTION.get(c, 0)) for c in g.features]
            return g.fit(train, valid)
        if kind == "v1":
            from .model import fit
            return fit(train, valid, _cfg(seed=seed, trigger=list(TRIGGER) + _radar_cols()), log=lambda m: None)
        raise ValueError(kind)
    fit_fn._extra_code = ("radarfx.py", "mrms.py") + (("radarobj.py",) if kind == "lgbm_obj" else ())
    fit_fn._opts = {"kind": f"radar_{kind}"}
    fit_fn._uses_extra = True
    fit_fn._extra_src = (TunedGBM32,)
    if kind != "v1":                  # memory: fold frames copy only these columns (not hashed)
        from .features import INGREDIENTS, TRIGGER
        fit_fn._columns = list(dict.fromkeys(KEEP + list(INGREDIENTS + TRIGGER) + _radar_cols(kind == "lgbm_obj")))
    return fit_fn


ROUND4 = {"lgbm_radar": _rad("lgbm"), "v1_radar": _rad("v1"), "lgbm_mono_radar": _rad("lgbm_mono"),
          "lgbm_radar_obj": _rad("lgbm_obj")}
CANDIDATES.update(ROUND4)
ROUND4_FAMILY = ("lgbm_radar", "v1_radar", "lgbm_mono_radar", "lgbm_radar_obj")


# ---------- running ---------------------------------------------------------
def load_frames(winters=DEV_WINTERS, extended: bool = False, new_features: bool = False,
                radar: bool = False) -> dict:
    """Development feature frames. extended=True joins the round-3 columns of
    features_x (same rows; the frame hash ignores them, so earlier caches stay valid).
    new_features=True (AI-assisted (Claude), 2026-12-06) joins newfeatures.py columns."""
    fr = _load_frames(winters, extended)
    if new_features:
        from .newfeatures import join_new
        fr = {w: join_new(d, w) for w, d in fr.items()}
    if radar:                        # AI-assisted (Claude), 2026-12-10: round 4 (protocol section 10)
        from .radarfx import join_radar
        fr = {w: join_radar(d, w) for w, d in fr.items()}
    return fr


def _load_frames(winters, extended) -> dict:
    from .pipeline import features_path
    _guard(winters)
    if extended == "unfiltered":     # AI-assisted (Claude), 2026-12-06: leak-free regime columns
        from .features_xn import load_with_xn
        return {w: load_with_xn(w) for w in winters}
    if extended:
        from .features_x import load_with_x
        return {w: load_with_x(w) for w in winters}
    return {w: pd.read_parquet(features_path(w)) for w in winters}


# Cache provenance (audit 2026-12-02): a cached prediction is reused only if
# everything that defines it matches: recipe source, the code it calls, config
# overrides, the fold's winters, the seed and the exact frames. Rows carry
# station and issue and are checked against the frame on load.
RECIPE_CODE = ("model.py", "gbm.py", "features.py", "dataset.py")


def _recipe_sha(fit_fn) -> str:
    import hashlib
    import inspect
    h = hashlib.sha256()
    h.update(inspect.getsource(fit_fn).encode())
    for obj in (_cfg, subsample_negative_days, _Bag, TunedGBM):
        h.update(inspect.getsource(obj).encode())
    here = Path(__file__).resolve().parent
    for f in RECIPE_CODE:
        h.update((here / f).read_bytes().replace(b"\r\n", b"\n"))
    h.update(json.dumps(CFG_OVERRIDES, sort_keys=True, default=str).encode())
    # round-2 candidates: their options and extra module (absent for round 1, so its keys are unchanged)
    if getattr(fit_fn, "_extra_code", None):
        h.update(inspect.getsource(_cfg2).encode())
        h.update(json.dumps(fit_fn._opts, sort_keys=True).encode())
        for f in fit_fn._extra_code:
            h.update((here / f).read_bytes().replace(b"\r\n", b"\n"))
    for obj in getattr(fit_fn, "_extra_src", ()):          # functions a recipe calls (2026-12-06)
        h.update(inspect.getsource(obj).encode())
    for f in getattr(fit_fn, "_extra_data", ()):           # data a recipe reads besides the frames
        h.update((config.PROCESSED / f).read_bytes())
    return h.hexdigest()


# (id(frame), extra) -> (weak reference to the frame, sha). Weak references, so
# hashed frames are freed when no longer used (review 2026-12-06: the memo kept
# every sub-frame of the transfer runs alive).
_FRAME_SHA: dict = {}


def _frame_sha(df: pd.DataFrame, extra: bool = False) -> str:
    """Hash of a frame for the cache key. The base hash leaves out the round-3
    extended columns and the newfeatures columns, so a recipe that does not read
    them (extra=False, e.g. v1) gets the same key whichever frame type it is
    given. With extra=True (recipes flagged `_uses_extra`), the leak-free regime
    version (attrs x_version) and the newfeatures version (attrs new_version)
    and their columns' values join the key, so corrected or new columns never
    reuse predictions cached from older ones; frames without those attrs (the
    old round-3 frames) keep their old keys. AI-assisted (Claude), 2026-12-06."""
    import hashlib
    import weakref
    key = (id(df), bool(extra))
    hit = _FRAME_SHA.get(key)
    if hit is not None and hit[0]() is df:
        return hit[1]
    from .features_x import REGIME_COLS, lead_columns
    from .newfeatures import ALL_COLS as NEW_COLS
    x = (set(REGIME_COLS) | set(lead_columns())) & set(df.columns)
    nx = set(NEW_COLS) & set(df.columns)
    from .radarfx import COLUMNS as RADAR_COLS
    from .radarobj import COLUMNS as OBJ_COLS
    rx = set(RADAR_COLS + OBJ_COLS) & set(df.columns)
    nx = nx | rx                      # radar columns never enter the base hash (2026-12-10)
    base = df[[c for c in df.columns if c not in (x | nx)]] if (x | nx) else df
    h = hashlib.sha256(pd.util.hash_pandas_object(base, index=False).to_numpy().tobytes())
    if extra:
        ver = df.attrs.get("x_version")
        if ver:
            h.update(str(ver).encode())
            if x:
                h.update(pd.util.hash_pandas_object(df[sorted(x)], index=False).to_numpy().tobytes())
        nver = df.attrs.get("new_version")
        nnx = nx - rx
        if nver and nnx:
            h.update(str(nver).encode())
            h.update(pd.util.hash_pandas_object(df[sorted(nnx)], index=False).to_numpy().tobytes())
        rver = df.attrs.get("radar_version")
        if rver and rx:
            h.update(str(rver).encode())
            h.update(pd.util.hash_pandas_object(df[sorted(rx)], index=False).to_numpy().tobytes())
    sha = h.hexdigest()
    try:
        _FRAME_SHA[key] = (weakref.ref(df), sha)
    except TypeError:                 # not weak-referenceable: just don't memoise
        pass
    if len(_FRAME_SHA) > 512:
        for kk in [kk for kk, (r, _) in _FRAME_SHA.items() if r() is None]:
            del _FRAME_SHA[kk]
    return sha


def _cache_path(name, fold: dict, seed: int, frames: dict, fit_fn) -> Path:
    import hashlib
    extra = bool(getattr(fit_fn, "_uses_extra", False))
    meta = {"name": name, "fold": fold, "seed": seed, "recipe": _recipe_sha(fit_fn),
            "frames": {w: _frame_sha(frames[w], extra) for w in [fold["test"], fold["valid"]] + list(fold["train"])}}
    key = hashlib.sha256(json.dumps(meta, sort_keys=True).encode()).hexdigest()[:16]
    return CACHE / f"{name}_test{fold['test']}_seed{seed}_{key}.parquet"


def is_cached(name: str, frames: dict, seeds) -> bool:
    fn = CANDIDATES[name]
    return all(_cache_path(name, f, s, frames, fn).exists() for f in fold_plan(sorted(frames)) for s in seeds)


def _check_rows(z: pd.DataFrame, df: pd.DataFrame, what: str):
    if len(z) != len(df) or not (z["station"].to_numpy() == df["station"].to_numpy()).all() \
            or not (pd.to_datetime(z["issue"], utc=True).to_numpy() == pd.to_datetime(df["issue"], utc=True).to_numpy()).all():
        raise RuntimeError(f"cached {what} predictions do not line up with the frame rows")


def oof_predictions(name: str, frames: dict, seeds=(0,), refit: bool = False, log=print,
                    fit_fn: Callable | None = None, cache: bool = True) -> pd.DataFrame:
    """Out-of-fold predictions for one candidate: for each fold, the mean over
    `seeds` of the raw probabilities, then Platt-calibrated on the fold's
    validation winter. Returns KEEP columns + raw_p{h} + p{h}. A custom
    `fit_fn` (tests) never reads or writes the cache."""
    from .evaluate import PlattCalibrator
    if fit_fn is not None:
        cache = False
    fit_fn = fit_fn or CANDIDATES[name]
    _guard(list(frames))
    parts = []
    sub = getattr(fit_fn, "_columns", None)          # memory (2026-12-10): only the columns a recipe reads
    pick = (lambda d: d[[c for c in sub if c in d.columns]]) if sub else (lambda d: d)
    for f in fold_plan(sorted(frames)):
        tr = pd.concat([pick(frames[w]) for w in f["train"]], ignore_index=True)
        va, te = pick(frames[f["valid"]]).reset_index(drop=True), pick(frames[f["test"]]).reset_index(drop=True)
        pv, pt = [], []
        for s in seeds:
            cp = _cache_path(name, f, s, frames, fit_fn) if cache else None
            if cache and cp.exists() and not refit:
                z = pd.read_parquet(cp)
                zv, zt = z[z["part"] == "valid"].reset_index(drop=True), z[z["part"] == "test"].reset_index(drop=True)
                _check_rows(zv, va, "validation"), _check_rows(zt, te, "test")
                cols = [f"p_{h}" for h in HORIZONS]
                pv.append(zv[cols])
                pt.append(zt[cols])
                continue
            t0 = time.time()
            m = fit_fn(tr, va, s)
            a, b = m.predict(va).reset_index(drop=True), m.predict(te).reset_index(drop=True)
            log(f"{name} test={f['test']} seed={s}: fitted in {time.time() - t0:.0f} s")
            if cache:
                CACHE.mkdir(parents=True, exist_ok=True)
                rows = lambda d, p, part: pd.concat([d[["station", "issue"]], p], axis=1).assign(part=part)
                pd.concat([rows(va, a, "valid"), rows(te, b, "test")], ignore_index=True).to_parquet(cp)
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
    """KEEP columns + baseline scores for every development row, in the same
    order as oof_predictions. Only the needed columns are copied (memory)."""
    from .evaluate import BASELINE_SCORES, add_baseline_scores
    src = sorted({c for c, _ in BASELINE_SCORES.values()})
    d = pd.concat([frames[w][[c for c in KEEP + src if c in frames[w]]] for w in sorted(frames)],
                  ignore_index=True)
    d = add_baseline_scores(d)
    return d[[c for c in d.columns if c not in src]]


class FastAPBootstrap:
    """Day-block bootstrap of weighted average precision without copying rows.

    Resampling days with replacement (separately within event-day and
    non-event-day strata, as evaluate.day_bootstrap) is the same as giving
    each row weight w * (times its day was drawn). Each method's rows are
    sorted by score once; a resample is then cumulative sums over the fixed
    order. Same AP definition as evaluate.average_precision (ties grouped,
    NaN scores never alarm, positives with NaN scores count as misses).
    It uses its own random stream: distributionally the same as
    day_bootstrap, not resample-for-resample identical."""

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
        self.pos_day = codes[self.y]
        self.pos_w = self.w[self.y]
        self.prep = {}
        for k, c in score_cols.items():
            s = df[c].to_numpy(float)
            ok = np.flatnonzero(~np.isnan(s))
            o = ok[np.argsort(-s[ok], kind="stable")]
            ss = s[o]
            last = np.flatnonzero(np.r_[ss[1:] != ss[:-1], True]) if len(ss) else np.zeros(0, int)
            yo = self.y[o]
            # precomputed per method (audit 2026-12-02, speed): positive and
            # negative base weights and day codes in score order
            self.prep[k] = (np.where(yo, self.w[o], 0.0), np.where(yo, 0.0, self.w[o]), codes[o], last)

    def _ap(self, k, mult):
        wp, wn, dc, ends = self.prep[k]
        if mult is None:
            a, b, P = np.cumsum(wp)[ends], np.cumsum(wn)[ends], self.pos_w.sum()
        else:
            m = mult[dc]
            a, b, P = np.cumsum(wp * m)[ends], np.cumsum(wn * m)[ends], np.sum(self.pos_w * mult[self.pos_day])
        if P <= 0 or not len(ends):
            return float("nan")
        prec = np.divide(a, a + b, out=np.zeros_like(a), where=(a + b) > 0)
        return float(np.sum(np.diff(np.r_[0.0, a / P]) * prec))

    def point(self, mult=None):
        return np.array([self._ap(k, mult) for k in self.keys])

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


def _parse(n: str, seeds=(0,)):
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


# The Holm family of results/challengers/protocol.md section 3, fixed in code
# (audit 2026-12-02). Members not run or crashed count in the family with p = 1.
PROTOCOL_FAMILY = ("v1@2", "lgbm_tuned", "lgbm_mono", "v1_pw1", "v1_negbag5", "v1@5")
SEED_NOISE = "v1#1"


def compare(names, frames: dict | None = None, seeds=(0,), reference: str = "v1", n_boot: int = 2000,
            horizons=(60, 180), log=print, tag: str = "", fit_fns: dict | None = None,
            cache: bool = True, out_dir: Path | None = None, decision_run: bool = False,
            family: tuple | None = None) -> dict:
    """Leave-one-winter-out comparison of candidates and baselines
    (results/challengers/protocol.md). Writes results/challengers/compare_<tag>.json.
    Verdicts are the protocol decision only when decision_run is True;
    otherwise they are labelled provisional."""
    from .evaluate import average_precision, brier, ci, methods
    frames = frames if frames is not None else load_frames()
    names = list(dict.fromkeys([reference] + list(names)))
    base = baseline_frame(frames)
    for n in names:
        b, sd = _parse(n, seeds)
        o = oof_predictions(b, frames, sd, log=log, fit_fn=(fit_fns or {}).get(b), cache=cache)
        if not ((o["station"].to_numpy() == base["station"].to_numpy()).all()
                and (o["issue"].to_numpy() == base["issue"].to_numpy()).all()):
            raise RuntimeError(f"{n}: out-of-fold rows do not line up with the baseline rows")
        for h in HORIZONS:
            base[f"{n}_p{h}"] = o[f"p{h}"].to_numpy()
            base[f"{n}_raw_p{h}"] = o[f"raw_p{h}"].to_numpy()
    res = {"run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "protocol": "results/challengers/protocol.md", "decision_run": decision_run,
           "winters": sorted(frames), "folds": fold_plan(sorted(frames)), "seeds": list(seeds),
           "reference": reference, "candidates": names, "n_boot": n_boot, "horizons": {},
           # which frame versions were used (2026-12-06): x_version set = leak-free regime columns
           "frame_versions": {k: next((d.attrs.get(k) for d in frames.values() if d.attrs.get(k)), None)
                              for k in ("x_version", "new_version")}}
    if family is not None:
        res["family"] = list(family)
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
        t0 = time.time()
        fb = FastAPBootstrap(common, f"y_{h}", meths)
        point = fb.point()
        dist = fb.run(n_boot, 0)
        log(f"{h} min bootstrap: {n_boot} resamples in {time.time() - t0:.0f} s")
        jr = keys.index(reference)
        rate = float(w[y].sum() / w.sum())
        table = {}
        for j, k in enumerate(keys):
            r = {"ap": float(point[j]), "ap_ci95": ci(dist[:, j]), "lift_over_event_rate": float(point[j] / rate)}
            if k != reference:
                d = dist[:, j] - dist[:, jr]
                r.update(minus_reference=float(point[j] - point[jr]), minus_reference_ci95=ci(d),
                         p_one_sided_better=float(np.mean(d[np.isfinite(d)] <= 0)),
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


def _verdicts(tab: dict, family, m: float | None) -> tuple[dict, dict, dict]:
    """Holm over the whole family (missing members p = 1) and one verdict each.
    Precedence (documented): not run > invalid > worse > better > CI above 0
    but not confirmed > non-inferior > no detectable difference."""
    ps = {}
    for n in family:
        r = tab.get(n)
        p = r.get("p_one_sided_better") if r else None
        ps[n] = 1.0 if p is None or not np.isfinite(p) else min(1.0, 2 * p)
    holm, still = {}, True
    for i, n in enumerate(sorted(family, key=lambda n: ps[n])):
        ok = still and ps[n] <= 0.05 / (len(family) - i)
        holm[n], still = ok, still and ok
    verdict = {}
    for n in family:
        r = tab.get(n)
        if r is None:
            verdict[n] = "not run or crashed"
            continue
        lo, hi = r["minus_reference_ci95"]
        if not (np.isfinite(lo) and np.isfinite(hi) and np.isfinite(r["minus_reference"])):
            verdict[n] = "invalid (NaN)"
        elif hi < 0:
            verdict[n] = "worse"
        elif lo > 0 and r["folds_won"] >= 3 and holm[n]:
            verdict[n] = "better than reference"
        elif lo > 0:
            verdict[n] = "CI above 0, not confirmed (folds won or Holm)"
        elif m is not None and lo > -m:
            verdict[n] = "non-inferior (no detectable gain)"
        else:
            verdict[n] = "no detectable difference"
    return ps, holm, verdict


def decide(res: dict, min_margin: float = 0.005) -> dict:
    """Decision rules of results/challengers/protocol.md section 4, at 60 and
    180 min, with the LightGBM ladder and shadow-model eligibility. The Holm
    family is round 1's (PROTOCOL_FAMILY) unless the run names another
    (round 2, protocol section 7)."""
    fam = tuple(res.get("family") or PROTOCOL_FAMILY)
    tabs = {h: res["horizons"][h]["pooled"] for h in res["horizons"]}
    t60 = tabs.get("60")
    if t60 is None:
        return {}
    s1 = t60.get(SEED_NOISE)
    if s1 is None or not np.isfinite(s1.get("minus_reference", np.nan)):
        m, m_note = None, "no seed-noise margin (v1#1 missing or NaN): non-inferiority not assessed"
    else:
        m, m_note = max(min_margin, abs(s1["minus_reference"])), f"max({min_margin}, |AP(v1#1) - AP(v1)|)"
    out = {"status": "DECISION RUN" if res.get("decision_run") else
           "PROVISIONAL (not the protocol decision run; family incomplete)",
           "margin_m": m, "margin_rule": m_note, "family": list(fam), "by_horizon": {}}
    for h, tab in tabs.items():
        ps, holm, verdict = _verdicts(tab, fam, m)
        out["by_horizon"][h] = {"holm_p": ps, "holm_pass": holm, "verdict": verdict}
    # LightGBM ladder: is the physics model non-inferior to the tuned GBM?
    # Upper CI of (lgbm_tuned - v1) below m. This is the opposite test of the
    # lgbm_tuned verdict above, which asks whether lgbm_tuned beats v1.
    lad = t60.get("lgbm_tuned")
    if lad is not None and m is not None:
        hi = lad["minus_reference_ci95"][1]
        out["ladder_v1_noninferior_to_lgbm_tuned"] = bool(np.isfinite(hi) and hi < m)
        # lgbm_tuned has a verdict only when it is in the Holm family (round 1, not rounds 2-3)
        v_lt = out["by_horizon"]["60"]["verdict"].get("lgbm_tuned")
        out["ladder_lgbm_tuned_better_than_v1"] = None if v_lt is None else v_lt == "better than reference"
    # Shadow eligibility: better at 60 and not worse at 180; simplest first.
    v60 = out["by_horizon"]["60"]["verdict"]
    v180 = out["by_horizon"].get("180", {}).get("verdict", {})
    elig = [n for n in fam if v60.get(n) == "better than reference" and v180.get(n) != "worse"]
    members = lambda n: len(_parse(n)[1]) * (5 if n == "v1_negbag5" else 1)
    elig.sort(key=lambda n: (members(n), fam.index(n)))
    out["shadow_eligible"] = elig
    out["shadow_proposal"] = elig[0] if elig and res.get("decision_run") else None
    return out
