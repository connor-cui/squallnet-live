"""Hybrids of the physics hazard and gradient boosting (round-2 plan, steps 1, 3 and 8).

AI-assisted (Claude), 2026-12-06, see ai_log.md and
docs/research/reports/SquallNet method combinations and new methods.md.
Retrospective, development winters only; the frozen live model is untouched.

1. PhysicsOffsetGBM: LightGBM learns only a correction on top of a physics
   forecast, given as its starting log-odds (init_score). At event rates near
   1e-4, logit p ~ log hazard, so exp(correction) reads as a hazard ratio
   applied to the physics forecast. The boosted part sees the trigger inputs
   (and optionally context), never the four SSP ingredients, so the physics
   part keeps sole ownership of them. Two offset sources, both registered:
   - "ssp": a fixed physics prior, logistic in log(1 + SSP) and 1{SSP > 0}
     (2 slopes + intercept per horizon, fitted on the training winters). Cheap,
     needs no cross-fitting (3 parameters cannot memorise the training rows).
   - "v1": the frozen recipe's hazard, cross-fitted by winter on the training
     rows (a winter is never scored by a v1 trained on it) and refitted on all
     training winters for validation and test rows. Costs one v1 fit per
     training winter plus one (about 2.3 h per seed for the five folds).
2. Stacks fitted from cached out-of-fold predictions (no refits): for each
   fold, fit on the validation winter, apply to the test winter.
   - "linear_platt": mean of the members' probabilities, then Platt (the
     existing blend's recipe, for reference).
   - "logit_pool": one weight w in [0, 1] on the members' logits plus Platt
     slope/intercept: logit p = a + b * (w * z1 + (1 - w) * z2).
   - "logistic_stack": logit p = a + sum_k b_k z_k with b_k >= 0, optionally
     plus day-context meta-features (online frailty).
3. Online day frailty: context known at the issue time about how the day is
   going: the share of stations reporting snow with visibility <= 1 mi over the
   previous 6 hours, against the share HRRR expected to snow. Built only from
   the leak-free regime columns (features_xn); refuses old filtered frames.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from . import config, thermo
from .dataset import HORIZONS
from .features import INGREDIENTS, TRIGGER

EPS = 1e-7


class NeedsTwoWinters(ValueError):
    """A recipe that cross-fits by winter was given fewer than two training winters."""


def logit(p) -> np.ndarray:
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


def expit(z) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.asarray(z, float)))


def ssp_from_ingredients(df: pd.DataFrame) -> np.ndarray:
    """SSP from the same four ingredient columns v1 reads (instability = -dthetae)."""
    return np.asarray(thermo.ssp(df["rh_0_2km"], -df["instability"], df["wind_0_2km"], df["tw2_c"]), float)


def _ssp_design(df: pd.DataFrame) -> np.ndarray:
    s = np.nan_to_num(ssp_from_ingredients(df), nan=0.0)
    return np.column_stack([np.log1p(np.maximum(s, 0.0)), (s > 0).astype(float)])


def _wlogistic(X: np.ndarray, y: np.ndarray, w: np.ndarray, nonneg: tuple = (), offset=None) -> np.ndarray:
    """Weighted logistic regression (intercept first), slopes optionally >= 0."""
    X1 = np.column_stack([np.ones(len(X)), X])
    off = np.zeros(len(X)) if offset is None else np.asarray(offset, float)
    ybar = np.clip(np.average(y, weights=w), 1e-6, 1 - 1e-6)
    beta0 = np.zeros(X1.shape[1])
    beta0[0] = np.log(ybar / (1 - ybar))
    W = w / w.sum()

    def f(b):
        z = X1 @ b + off
        ll = np.logaddexp(0, z) - y * z
        g = X1.T @ (W * (expit(z) - y))
        return float(np.sum(W * ll)), g
    bounds = [(None, None)] + [((0, None) if j in nonneg else (None, None)) for j in range(X.shape[1])]
    r = minimize(f, beta0, jac=True, method="L-BFGS-B", bounds=bounds, options={"maxiter": 2000, "gtol": 1e-10})
    return r.x


class SSPPrior:
    """Fixed physics prior per horizon: logit p = a + b1 log(1+SSP) + b2 1{SSP>0}, b >= 0."""

    def fit(self, df: pd.DataFrame):
        X, w = _ssp_design(df), df["weight"].to_numpy(float)
        self.coef = {h: _wlogistic(X, df[f"y_{h}"].to_numpy(float), w, nonneg=(0, 1)) for h in HORIZONS}
        return self

    def logit(self, df: pd.DataFrame, h: int) -> np.ndarray:
        X = _ssp_design(df)
        b = self.coef[h]
        return b[0] + X @ b[1:]


class PhysicsOffsetGBM:
    def __init__(self, seed: int = 0, offset: str = "ssp", features: list | None = None, v1_fit=None):
        if offset not in ("ssp", "v1"):
            raise ValueError(offset)
        self.seed, self.offset = seed, offset
        self.features = list(features or TRIGGER)
        bad = set(self.features) & set(INGREDIENTS)
        if bad:
            raise ValueError(f"the boosted correction must not see the SSP ingredients: {sorted(bad)}")
        self.v1_fit = v1_fit                       # tests pass a fast fitter; default is the frozen recipe

    def _fit_v1(self, tr, va):
        if self.v1_fit is not None:
            return self.v1_fit(tr, va, self.seed)
        from .challenger import _v1
        return _v1(tr, va, self.seed)

    def _offsets_train(self, train, valid):
        """Offsets for training rows (cross-fitted for v1) and the offset model for new rows."""
        if self.offset == "ssp":
            self.prior = SSPPrior().fit(train)
            return {h: self.prior.logit(train, h) for h in HORIZONS}
        out = {h: np.zeros(len(train)) for h in HORIZONS}
        winters = sorted(train["winter"].unique())
        if len(winters) < 2:
            raise NeedsTwoWinters("cross-fitting the v1 offset needs at least two training winters")
        for w in winters:
            sel = (train["winter"] == w).to_numpy()
            m = self._fit_v1(train[~sel], valid)
            p = m.predict(train[sel])
            for h in HORIZONS:
                out[h][sel] = logit(p[f"p_{h}"])
        self.prior = self._fit_v1(train, valid)
        return out

    def _offset_new(self, df) -> dict:
        if self.offset == "ssp":
            return {h: self.prior.logit(df, h) for h in HORIZONS}
        p = self.prior.predict(df)
        return {h: logit(p[f"p_{h}"]) for h in HORIZONS}

    def fit(self, train: pd.DataFrame, valid: pd.DataFrame):
        import lightgbm as lgb
        from .challenger import TunedGBM
        off_tr = self._offsets_train(train, valid)
        off_va = self._offset_new(valid)
        self.models = {}
        for h in HORIZONS:
            p = dict(TunedGBM(seed=self.seed).params)
            m = lgb.LGBMClassifier(**p)
            m.fit(train[self.features], train[f"y_{h}"], sample_weight=train["weight"], init_score=off_tr[h],
                  eval_set=[(valid[self.features], valid[f"y_{h}"])], eval_sample_weight=[valid["weight"]],
                  eval_init_score=[off_va[h]],
                  callbacks=[lgb.early_stopping(150, first_metric_only=True, verbose=False)])
            self.models[h] = m
        return self

    def correction(self, df: pd.DataFrame, h: int) -> np.ndarray:
        """Boosted log-odds correction (log hazard ratio) on top of the physics offset."""
        return self.models[h].predict(df[self.features], raw_score=True)

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        off = self._offset_new(df)
        cols = [expit(off[h] + self.correction(df, h)) for h in HORIZONS]
        p = np.maximum.accumulate(np.column_stack(cols), axis=1)
        return pd.DataFrame(p, columns=[f"p_{h}" for h in HORIZONS], index=df.index)


# ---------- stacks from cached predictions ----------------------------------------
STACK_KINDS = ("linear_platt", "logit_pool", "logistic_stack")


def fit_stack(z_valid: np.ndarray, y: np.ndarray, w: np.ndarray, kind: str, meta_valid=None) -> dict:
    """z_valid: (n, k) member logits on the validation winter. Returns parameters."""
    k = z_valid.shape[1]
    if kind == "linear_platt":
        zz = logit(expit(z_valid).mean(axis=1))[:, None]
        return {"kind": kind, "beta": _wlogistic(zz, y, w).tolist()}
    if kind == "logit_pool":
        if k != 2:
            raise ValueError("logit_pool takes exactly two members")
        best = None
        for wt in np.linspace(0, 1, 21):           # coarse grid on w, exact Platt fit for each
            zz = (wt * z_valid[:, 0] + (1 - wt) * z_valid[:, 1])[:, None]
            b = _wlogistic(zz, y, w)
            zl = b[0] + b[1] * zz[:, 0]
            nll = float(np.sum(w * (np.logaddexp(0, zl) - y * zl)))
            if best is None or nll < best[0]:
                best = (nll, wt, b)
        return {"kind": kind, "w": float(best[1]), "beta": best[2].tolist()}
    if kind == "logistic_stack":
        X = z_valid if meta_valid is None else np.column_stack([z_valid, meta_valid])
        nonneg = tuple(range(k))                   # member slopes >= 0; meta slopes free
        return {"kind": kind, "beta": _wlogistic(X, y, w, nonneg=nonneg).tolist(),
                "n_meta": 0 if meta_valid is None else np.atleast_2d(meta_valid.T).shape[0]}
    raise ValueError(kind)


def apply_stack(params: dict, z: np.ndarray, meta=None) -> np.ndarray:
    b = np.asarray(params["beta"])
    if params["kind"] == "linear_platt":
        zz = logit(expit(z).mean(axis=1))
        return expit(b[0] + b[1] * zz)
    if params["kind"] == "logit_pool":
        zz = params["w"] * z[:, 0] + (1 - params["w"]) * z[:, 1]
        return expit(b[0] + b[1] * zz)
    X = z if meta is None else np.column_stack([z, meta])
    return expit(b[0] + X @ b[1:])


def cached_fold_raw(name: str, frames: dict) -> list[dict]:
    """Raw (uncalibrated) cached predictions per fold: {'fold', 'valid', 'test'}
    frames with p_<h>. `name@k` averages seeds 0..k-1. Never trains."""
    from . import challenger
    base, seeds = challenger._parse(name)
    fn = challenger.CANDIDATES[base]
    out = []
    for f in challenger.fold_plan(sorted(frames)):
        va, te = frames[f["valid"]].reset_index(drop=True), frames[f["test"]].reset_index(drop=True)
        pv, pt = [], []
        for s in seeds:
            cp = challenger._cache_path(base, f, s, frames, fn)
            if not cp.exists():
                raise SystemExit(f"{name}: fold test={f['test']} seed={s} is not cached (stacks never train)")
            z = pd.read_parquet(cp)
            zv, zt = z[z["part"] == "valid"].reset_index(drop=True), z[z["part"] == "test"].reset_index(drop=True)
            challenger._check_rows(zv, va, "validation"), challenger._check_rows(zt, te, "test")
            cols = [f"p_{h}" for h in HORIZONS]
            pv.append(zv[cols])
            pt.append(zt[cols])
        out.append({"fold": f, "valid": sum(pv) / len(pv), "test": sum(pt) / len(pt)})
    return out


def stack_oof(member_raw: dict, frames: dict, kind: str, meta_fn=None) -> tuple[pd.DataFrame, list]:
    """Out-of-fold stacked predictions. member_raw: name -> cached_fold_raw(name).
    meta_fn(frame) -> (n, m) array of day-context meta-features or None."""
    from .challenger import KEEP
    names = list(member_raw)
    parts, params = [], []
    for i, f in enumerate(member_raw[names[0]]):
        fold = f["fold"]
        va, te = frames[fold["valid"]].reset_index(drop=True), frames[fold["test"]].reset_index(drop=True)
        out = te[[c for c in KEEP if c in te]].reset_index(drop=True).copy()
        fold_params = {}
        for h in HORIZONS:
            zv = np.column_stack([logit(member_raw[n][i]["valid"][f"p_{h}"]) for n in names])
            zt = np.column_stack([logit(member_raw[n][i]["test"][f"p_{h}"]) for n in names])
            mv = meta_fn(va) if meta_fn else None
            mt = meta_fn(te) if meta_fn else None
            prm = fit_stack(zv, va[f"y_{h}"].to_numpy(float), va["weight"].to_numpy(float), kind, mv)
            out[f"p{h}"] = apply_stack(prm, zt, mt)
            fold_params[h] = prm
        cols = [f"p{h}" for h in HORIZONS]
        out[cols] = np.maximum.accumulate(out[cols].to_numpy(), axis=1)
        parts.append(out)
        params.append({"test": fold["test"], "params": fold_params})
    return pd.concat(parts, ignore_index=True), params


# ---------- online day frailty -----------------------------------------------------
def day_context(df: pd.DataFrame, hours: int = 6) -> np.ndarray:
    """(n, 3) meta-features known at the issue: mean over the previous `hours`
    issue times (strictly before this one) of the domain share of stations
    reporting snow with visibility <= 1 mi, and of the share HRRR expected to
    snow; column 3 is their log ratio. Needs the leak-free regime columns."""
    if df.attrs.get("x_version") is None:
        raise ValueError("day_context needs leak-free regime columns (features_xn.load_with_xn)")
    per_issue = (df.assign(_t=pd.to_datetime(df["issue"], utc=True))
                 .groupby("_t")[["reg_frac_obs_snow_lowvis", "reg_frac_csnow"]].first().sort_index())
    # window [t - hours, t): strictly earlier issue times only (sampled days are not contiguous)
    roll = per_issue.rolling(f"{hours}h", min_periods=1, closed="left").mean()
    t = pd.to_datetime(df["issue"], utc=True)
    m = roll.reindex(t).to_numpy()
    m = np.nan_to_num(m, nan=0.0)
    ratio = np.log((m[:, 0] + 0.01) / (m[:, 1] + 0.01))
    return np.column_stack([m, ratio])
