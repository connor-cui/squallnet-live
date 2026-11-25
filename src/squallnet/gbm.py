# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Unconstrained comparison: LightGBM on EXACTLY the same inputs as SquallNet
(the SSP ingredients + trigger features), one binary model per horizon, so a
difference in skill comes from the model structure, not from extra inputs.
Probabilities are made non-decreasing in horizon by a running maximum."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .dataset import HORIZONS
from .features import INGREDIENTS, TRIGGER


class GBM:
    def __init__(self, features=None, pos_weight: float = 20.0, seed: int = 0, **params):
        self.features = list(features or (INGREDIENTS + TRIGGER))
        self.pos_weight = pos_weight
        self.params = dict(n_estimators=400, learning_rate=0.03, num_leaves=15,
                           min_child_samples=50, subsample=0.8, subsample_freq=1,
                           colsample_bytree=0.8, random_state=seed, verbose=-1)
        self.params.update(params)
        self.models = {}

    def fit(self, train: pd.DataFrame, valid: pd.DataFrame):
        import lightgbm as lgb
        for h in HORIZONS:
            y, yv = train[f"y_{h}"], valid[f"y_{h}"]
            w = train["weight"] * np.where(y == 1, self.pos_weight, 1.0)
            wv = valid["weight"] * np.where(yv == 1, self.pos_weight, 1.0)
            m = lgb.LGBMClassifier(**self.params)
            m.fit(train[self.features], y, sample_weight=w,
                  eval_set=[(valid[self.features], yv)], eval_sample_weight=[wv],
                  callbacks=[lgb.early_stopping(30, verbose=False)])
            self.models[h] = m
        return self

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        p = np.column_stack([self.models[h].predict_proba(df[self.features])[:, 1] for h in HORIZONS])
        p = np.maximum.accumulate(p, axis=1)
        return pd.DataFrame(p, columns=[f"p_{h}" for h in HORIZONS], index=df.index)
