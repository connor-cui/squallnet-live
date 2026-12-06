"""Spline hazard + auxiliary offset, and spline hazard as a distilled student
(round-2 plan steps 4 and 9).

AI-assisted (Claude), 2026-12-06, see ai_log.md and
docs/research/reports/SquallNet method combinations and new methods.md.
Retrospective, development winters only; base inputs only (no extended
columns, so the round-3 regime-row leak cannot enter).

- AuxSpline: an "any visibility collapse within 180 min" LightGBM (every
  catalogued collapse, strict or not, as the target: far more positives) gives
  a log-odds that enters the spline hazard linearly with one learned
  coefficient kappa. kappa is the interpretable answer to "does the broader
  collapse signal help the squall hazard?". For training rows the auxiliary
  model is cross-fitted by winter (never scores a winter it was trained on);
  validation and test rows get the model fitted on all training winters.
- StudentSpline: the spline hazard trained on the labels plus a mimic term
  toward a LightGBM teacher's logits (distillation: Bucila et al. 2006; Tan et
  al. 2018). Teacher logits for training rows are cross-fitted by winter.
  Two mimic weights are registered (0.3 and 1.0).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config
from .dataset import HORIZONS
from .features import INGREDIENTS, TRIGGER
from .splinehazard import SplineConfig, fit_spline

AUX_COL = "aux_any_logit_180"


def _logit(p):
    p = np.clip(np.asarray(p, float), 1e-7, 1 - 1e-7)
    return np.log(p / (1 - p))


def crossfit_by_winter(train: pd.DataFrame, fit, predict) -> tuple[np.ndarray, object]:
    """Out-of-winter predictions for every training row, and the model fitted
    on all training rows (for new rows). fit(df) -> model; predict(model, df) -> array."""
    winters = sorted(train["winter"].unique())
    if len(winters) < 2:
        from .hybrid import NeedsTwoWinters
        raise NeedsTwoWinters("cross-fitting needs at least two training winters")
    out = None
    for w in winters:
        sel = (train["winter"] == w).to_numpy()
        z = np.asarray(predict(fit(train[~sel]), train[sel]))
        if out is None:
            out = np.zeros((len(train),) + z.shape[1:])
        out[sel] = z
    return out, fit(train)


def _aux_fit(catalog: pd.DataFrame, seed: int):
    def fit(d):
        import lightgbm as lgb
        from .challenger import TunedGBM
        from .model_v3 import any_event_targets
        y = any_event_targets(d, catalog)["y_any_180"].to_numpy()
        p = dict(TunedGBM(seed=seed).params)
        p.update(n_estimators=400, metric="binary_logloss")
        return lgb.LGBMClassifier(**p).fit(d[INGREDIENTS + TRIGGER], y, sample_weight=d["weight"])
    return fit


def _aux_predict(m, d):
    return _logit(m.predict_proba(d[INGREDIENTS + TRIGGER])[:, 1])


class AuxSpline:
    def __init__(self, seed: int = 0, catalog: pd.DataFrame | None = None, cfg_overrides: dict | None = None):
        self.seed = seed
        self.catalog = catalog
        self.cfg_overrides = cfg_overrides or {}

    def fit(self, train, valid):
        cat = self.catalog
        if cat is None:
            cat = pd.read_parquet(config.PROCESSED / "catalog_final.parquet")
        cat = cat[cat["winter"].isin(sorted(train["winter"].unique()))]     # training winters' events only
        z_tr, self.aux = crossfit_by_winter(train, _aux_fit(cat, self.seed), _aux_predict)
        tr = train.assign(**{AUX_COL: z_tr})
        va = valid.assign(**{AUX_COL: _aux_predict(self.aux, valid)})
        cfg = SplineConfig(seed=self.seed, init="ssp", linear=[AUX_COL], **self.cfg_overrides)
        self.spline = fit_spline(tr, va, cfg, log=lambda *_: None)
        return self

    def kappa(self) -> float:
        return self.spline.linear_coef()[AUX_COL]

    def predict(self, df):
        return self.spline.predict(df.assign(**{AUX_COL: _aux_predict(self.aux, df)}))


class StudentSpline:
    def __init__(self, seed: int = 0, mimic_weight: float = 1.0, teacher_fit=None, cfg_overrides: dict | None = None):
        self.seed, self.mimic_weight = seed, mimic_weight
        self.teacher_fit = teacher_fit
        self.cfg_overrides = cfg_overrides or {}

    def _fit_teacher(self, d, valid):
        if self.teacher_fit is not None:
            return self.teacher_fit(d, valid, self.seed)
        from .challenger import TunedGBM
        return TunedGBM(seed=self.seed).fit(d, valid)

    def fit(self, train, valid):
        fit = lambda d: self._fit_teacher(d, valid)
        pred = lambda m, d: _logit(m.predict(d)[[f"p_{h}" for h in HORIZONS]].to_numpy())
        t_tr, self.teacher = crossfit_by_winter(train, fit, pred)
        # pos_weight 1: the teacher (TunedGBM, no class reweighting) is on the probability scale,
        # so the student's likelihood must be too, or the two terms disagree (second review)
        kw = {"pos_weight": 1.0, **self.cfg_overrides}
        cfg = SplineConfig(seed=self.seed, init="ssp", mimic_weight=self.mimic_weight, **kw)
        self.spline = fit_spline(train, valid, cfg, log=lambda *_: None, teacher_logits=t_tr)
        return self

    def predict(self, df):
        return self.spline.predict(df)

    def fidelity(self, df) -> float:
        """R^2 of the student's 60-min logit against the teacher's on `df`."""
        s = _logit(self.predict(df)["p_60"])
        t = _logit(self.teacher.predict(df)["p_60"])
        return float(1 - np.var(s - t) / np.var(t)) if np.var(t) > 0 else float("nan")
