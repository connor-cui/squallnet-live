# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""SquallNet: a physics-structured hazard model.

    log hazard(x) = b + sum_i g_i(ingredient_i) + h(trigger features) + c_j

- g_i: one small MONOTONE network per SSP ingredient. Summing in log space
  = multiplying factors, the same structure as the Snow Squall Parameter.
  Directions (physics): instability up, RH up, wind up, 2 m wet-bulb DOWN
  (the SSP's wet-bulb > 1 C cut-off becomes a learned, smooth gate).
- h: an unconstrained small MLP on recent changes (pressure jump, temperature
  drop, wind shift, upstream stations): the "trigger" that times the front.
  It has one output per horizon segment (revised 2026-11-27, before any model
  output: a single output only scaled a fixed hazard shape, so the model could
  not say "the front arrives in 2 h, not now"). The ingredient terms stay
  shared across segments (the environment), so the SSP structure is kept.
- c_j: one offset per horizon segment [0,30], [30,60], [60,120], [120,180] min.
- P(onset within k) = 1 - exp(-sum of segment hazard x segment length), so
  the four probabilities can only increase with horizon.

Loss: discrete-time survival likelihood with censoring at 180 min, with
sample weights (day-sampling) times a positive-class weight (rare events).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import io
import json

import numpy as np
import pandas as pd
import torch
from torch import nn

from .dataset import HORIZONS
from .features import INGREDIENTS, TRIGGER, UPSTREAM

DIRECTION = {"instability": 1.0, "rh_0_2km": 1.0, "wind_0_2km": 1.0, "tw2_c": -1.0}
SEG_EDGES_MIN = (0,) + tuple(HORIZONS)


class MonotoneNet(nn.Module):
    """1-D monotone increasing function: positive weights, tanh units."""

    def __init__(self, hidden: int = 8, monotone: bool = True):
        super().__init__()
        self.monotone = monotone
        self.w1 = nn.Parameter(torch.randn(hidden) * 0.5)
        self.b1 = nn.Parameter(torch.randn(hidden) * 0.5)
        # Start nearly flat (softplus(-3) ~ 0.05): each curve begins with a
        # log-hazard range of ~ +/-0.4, so training starts from a sane hazard.
        self.w2 = nn.Parameter(torch.full((hidden,), -3.0) + torch.randn(hidden) * 0.1)

    def forward(self, x):                        # x: (n,)
        pos = (lambda w: nn.functional.softplus(w)) if self.monotone else (lambda w: w)
        h = torch.tanh(x[:, None] * pos(self.w1) + self.b1)
        return h @ pos(self.w2)


@dataclass
class ModelConfig:
    ingredients: list = field(default_factory=lambda: list(INGREDIENTS))
    trigger: list = field(default_factory=lambda: list(TRIGGER))
    use_ingredients: bool = True
    use_trigger: bool = True
    monotone: bool = True
    use_upstream: bool = True
    hidden: int = 8
    trigger_hidden: int = 16
    pos_weight: float = 20.0
    lr: float = 3e-3
    weight_decay: float = 1e-4
    epochs: int = 200
    patience: int = 20
    batch_size: int = 512
    seed: int = 0

    def trigger_columns(self):
        cols = list(self.trigger) if self.use_trigger else []
        if not self.use_upstream:
            cols = [c for c in cols if c not in UPSTREAM]
        return cols


class Standardizer:
    """Median-impute, then z-score. Trigger columns also get missing flags."""

    def fit(self, df: pd.DataFrame, cols: list):
        self.cols = list(cols)
        self.median = df[cols].median().fillna(0.0).to_dict()
        x = df[cols].fillna(self.median)
        self.mean = x.mean().to_dict()
        self.std = x.std().replace(0, 1.0).fillna(1.0).to_dict()
        return self

    def transform(self, df: pd.DataFrame, flags: bool = False) -> np.ndarray:
        x = df[self.cols].astype(float)
        miss = x.isna().to_numpy(float)
        z = ((x.fillna(self.median) - pd.Series(self.mean)) / pd.Series(self.std)).to_numpy(float)
        return np.hstack([z, miss]) if flags else z

    def state(self):
        return {"cols": self.cols, "median": self.median, "mean": self.mean, "std": self.std}

    @classmethod
    def from_state(cls, s):
        o = cls()
        o.cols, o.median, o.mean, o.std = s["cols"], s["median"], s["mean"], s["std"]
        return o


class SquallNet(nn.Module):
    def __init__(self, cfg: ModelConfig, n_trigger_in: int):
        super().__init__()
        self.cfg = cfg
        self.g = nn.ModuleDict({k: MonotoneNet(cfg.hidden, cfg.monotone) for k in cfg.ingredients}) \
            if cfg.use_ingredients else nn.ModuleDict()
        self.h = nn.Sequential(nn.Linear(n_trigger_in, cfg.trigger_hidden), nn.Tanh(),
                               nn.Linear(cfg.trigger_hidden, len(HORIZONS))) if n_trigger_in else None
        if self.h is not None:
            nn.init.normal_(self.h[2].weight, std=0.01)   # trigger also starts near zero
            nn.init.zeros_(self.h[2].bias)
        self.bias = nn.Parameter(torch.tensor(-4.0))
        self.seg = nn.Parameter(torch.zeros(len(HORIZONS)))
        self.register_buffer("seg_hours", torch.tensor(np.diff(SEG_EDGES_MIN) / 60.0, dtype=torch.float32))

    def log_hazard(self, xi, xt):
        """Log hazard per segment, shape (n, 4)."""
        lh = self.bias.expand(xi.shape[0]).clone()
        for j, k in enumerate(self.cfg.ingredients):
            if k in self.g:
                lh = lh + self.g[k](DIRECTION[k] * xi[:, j])
        lh = lh[:, None] + self.seg[None, :]
        if self.h is not None:
            lh = lh + self.h(xt)
        return lh

    def segment_hazards(self, xi, xt):
        """Cumulative hazard contributed by each segment, shape (n, 4)."""
        return torch.exp(self.log_hazard(xi, xt)) * self.seg_hours[None, :]

    def probs(self, xi, xt):
        H = torch.cumsum(self.segment_hazards(xi, xt), dim=1)
        return 1 - torch.exp(-H)


def survival_nll(seg_h, tau_min, weight):
    """Discrete-time survival negative log-likelihood (per-row weighted mean)."""
    edges = torch.tensor(SEG_EDGES_MIN, dtype=torch.float32)
    tau = tau_min[:, None]
    lo, hi = edges[None, :-1], edges[None, 1:]
    before = (tau > hi).float()                         # survived the whole segment
    inseg = ((tau > lo) & (tau <= hi)).float()          # event in this segment
    ll = -(seg_h * before).sum(1) + (torch.log1p(-torch.exp(-seg_h).clamp(max=1 - 1e-7)) * inseg).sum(1)
    return -(ll * weight).sum() / weight.sum()


class FittedModel:
    def __init__(self, cfg, net, std_i, std_t):
        self.cfg, self.net, self.std_i, self.std_t = cfg, net, std_i, std_t

    def _tensors(self, df):
        xi = torch.tensor(self.std_i.transform(df), dtype=torch.float32)
        xt = torch.tensor(self.std_t.transform(df, flags=True), dtype=torch.float32) \
            if self.std_t.cols else torch.zeros((len(df), 0))
        return xi, xt

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        self.net.eval()
        with torch.no_grad():
            p = self.net.probs(*self._tensors(df)).numpy()
        return pd.DataFrame(p, columns=[f"p_{h}" for h in HORIZONS], index=df.index)

    def ingredient_curve(self, name: str, df: pd.DataFrame, n: int = 101) -> pd.DataFrame:
        """The learned factor exp(g(x)) across the observed range of one ingredient."""
        j = self.cfg.ingredients.index(name)
        lo, hi = np.nanpercentile(df[name], [1, 99])
        xs = np.linspace(lo, hi, n)
        z = (xs - self.std_i.mean[name]) / self.std_i.std[name]
        with torch.no_grad():
            g = self.net.g[name](DIRECTION[name] * torch.tensor(z, dtype=torch.float32)).numpy()
        return pd.DataFrame({name: xs, "factor": np.exp(g - g.mean())})

    def to_bytes(self) -> bytes:
        buf = io.BytesIO()
        torch.save({"cfg": asdict(self.cfg), "state": self.net.state_dict(),
                    "std_i": self.std_i.state(), "std_t": self.std_t.state()}, buf)
        return buf.getvalue()

    def save(self, path) -> str:
        """Write the model; return its SHA-256 (for the freeze record)."""
        b = self.to_bytes()
        with open(path, "wb") as f:
            f.write(b)
        return hashlib.sha256(b).hexdigest()

    @classmethod
    def _from_dict(cls, d) -> "FittedModel":
        cfg = ModelConfig(**d["cfg"])
        std_i, std_t = Standardizer.from_state(d["std_i"]), Standardizer.from_state(d["std_t"])
        net = SquallNet(cfg, 2 * len(std_t.cols))
        net.load_state_dict(d["state"])
        return cls(cfg, net, std_i, std_t)

    @classmethod
    def load(cls, path):
        """Load a single model, or an EnsembleModel if the file holds several."""
        d = torch.load(path, weights_only=False)
        if "members" in d:
            return EnsembleModel([cls._from_dict(x) for x in d["members"]])
        return cls._from_dict(d)


# AI-assisted (Claude), 2026-11-30, see ai_log.md
class EnsembleModel:
    """Several SquallNets with the same inputs, trained from different random
    seeds; the forecast is the mean of their probabilities. Averaging keeps the
    probabilities increasing with horizon and steadies the top-ranked
    forecasts, which a single seed can place by chance (G2 attempt 1)."""

    def __init__(self, members: list):
        self.members = list(members)
        self.cfg = self.members[0].cfg

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        return sum(m.predict(df) for m in self.members) / len(self.members)

    def ingredient_curve(self, name: str, df: pd.DataFrame, n: int = 101) -> pd.DataFrame:
        """Mean of the members' learned factors, renormalised like one member's."""
        curves = [m.ingredient_curve(name, df, n) for m in self.members]
        logf = np.mean([np.log(c["factor"].to_numpy()) for c in curves], axis=0)
        return pd.DataFrame({name: curves[0][name], "factor": np.exp(logf - logf.mean())})

    def to_bytes(self) -> bytes:
        buf = io.BytesIO()
        torch.save({"members": [torch.load(io.BytesIO(m.to_bytes()), weights_only=False)
                                for m in self.members]}, buf)
        return buf.getvalue()

    def save(self, path) -> str:
        b = self.to_bytes()
        with open(path, "wb") as f:
            f.write(b)
        return hashlib.sha256(b).hexdigest()


def fit_ensemble(train: pd.DataFrame, valid: pd.DataFrame, cfg: ModelConfig, seeds, log=print) -> EnsembleModel:
    """One fit() per seed, same data and settings otherwise."""
    from dataclasses import replace
    return EnsembleModel([fit(train, valid, replace(cfg, seed=s), log=log) for s in seeds])


def fit(train: pd.DataFrame, valid: pd.DataFrame, cfg: ModelConfig = ModelConfig(), log=print) -> FittedModel:
    """train/valid need feature columns, tau_min and weight. Early stopping on
    `valid` loss (the calibration winter, never the G2 or holdout winter)."""
    torch.manual_seed(cfg.seed)
    np.random.seed(cfg.seed)
    std_i = Standardizer().fit(train, cfg.ingredients)
    std_t = Standardizer().fit(train, cfg.trigger_columns())
    m = FittedModel(cfg, SquallNet(cfg, 2 * len(std_t.cols)), std_i, std_t)

    def tens(df):
        xi, xt = m._tensors(df)
        tau = torch.tensor(np.minimum(df["tau_min"].to_numpy(float), 1e6), dtype=torch.float32)
        w = torch.tensor(df["weight"].to_numpy(float) * np.where(df["tau_min"] <= HORIZONS[-1],
                                                                  cfg.pos_weight, 1.0), dtype=torch.float32)
        return xi, xt, tau, w

    tr, va = tens(train), tens(valid)
    opt = torch.optim.Adam(m.net.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    best, best_state, bad = np.inf, None, 0
    n = len(train)
    for ep in range(cfg.epochs):
        m.net.train()
        perm = torch.randperm(n)
        for s in range(0, n, cfg.batch_size):
            b = perm[s:s + cfg.batch_size]
            loss = survival_nll(m.net.segment_hazards(tr[0][b], tr[1][b]), tr[2][b], tr[3][b])
            opt.zero_grad()
            loss.backward()
            opt.step()
        m.net.eval()
        with torch.no_grad():
            vl = float(survival_nll(m.net.segment_hazards(va[0], va[1]), va[2], va[3]))
        if vl < best - 1e-5:
            best, bad = vl, 0
            best_state = {k: v.clone() for k, v in m.net.state_dict().items()}
        else:
            bad += 1
            if bad >= cfg.patience:
                break
    if best_state is None:
        raise RuntimeError("validation loss was never finite: check the calibration-winter features")
    m.net.load_state_dict(best_state)
    log(f"stopped at epoch {ep + 1}, best validation loss {best:.5f}")
    return m
