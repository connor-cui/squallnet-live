"""Model v2 options: fixes suggested by the 2026-12-02 diagnostics.

AI-assisted (Claude), 2026-12-02, see ai_log.md. A separate module so that
model.py, the frozen live model and its code hash stay exactly as they are.
Each option targets one diagnosed failure and can be switched on alone:

- prior_init: start the network's bias at the training data's own onset
  rate instead of -4 (the data give about -9.6 per hour, so -4 starts the
  hazard about 270x too high). With rare events, a too-high
  start makes early training a race to push every forecast down, which can
  flatten the trigger network before it learns anything (Lin et al. 2017,
  "prior" initialization in the focal-loss paper; Byrd & Lipton 2019 on class
  weights acting mostly early in training).
- stop_on: "loss" (as v1) or "ap": keep the epoch with the best validation
  average precision (mean of 60 and 180 min), the endpoint that matters,
  instead of the weighted survival loss.
- seg_scale: one positive scale per horizon segment on the ingredient sum,
  log h_k = b + seg_k + a_k * sum_i g_i(x_i) + trigger_k. With a_k shared
  (= 1, v1) every horizon ranks on the same ingredient score, so the later
  windows cannot use the ingredients differently. a_k > 0 keeps every
  ingredient's physical direction.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import torch
from torch import nn

from .evaluate import average_precision
from .model import HORIZONS, FittedModel, ModelConfig, SquallNet, Standardizer, survival_nll


@dataclass
class ModelConfigV2(ModelConfig):
    prior_init: bool = False
    stop_on: str = "loss"          # "loss" or "ap"
    seg_scale: bool = False


class SquallNetV2(SquallNet):
    def __init__(self, cfg: ModelConfigV2, n_trigger_in: int, init_bias: float | None = None):
        super().__init__(cfg, n_trigger_in)
        if init_bias is not None:
            with torch.no_grad():
                self.bias.fill_(float(init_bias))
        # softplus(0.5413) = 1.0: starts exactly as v1
        self.seg_raw = nn.Parameter(torch.full((len(HORIZONS),), 0.5413)) if cfg.seg_scale else None

    def log_hazard(self, xi, xt):
        if self.seg_raw is None:
            return super().log_hazard(xi, xt)
        from .model import DIRECTION
        g = torch.zeros(xi.shape[0])
        for j, k in enumerate(self.cfg.ingredients):
            if k in self.g:
                g = g + self.g[k](DIRECTION[k] * xi[:, j])
        a = nn.functional.softplus(self.seg_raw)
        lh = self.bias + self.seg[None, :] + g[:, None] * a[None, :]
        if self.h is not None:
            lh = lh + self.h(xt)
        return lh


def prior_log_hazard(df: pd.DataFrame) -> float:
    """log of the weighted onset rate per hour in the first hour of the window."""
    w = df["weight"].to_numpy(float)
    y = (df["tau_min"].to_numpy(float) <= 60)
    rate = max(float(np.sum(w * y) / np.sum(w)), 1e-7)
    return float(np.log(-np.log1p(-rate)))         # hazard per hour from P(onset within 1 h)


def fit_v2(train: pd.DataFrame, valid: pd.DataFrame, cfg: ModelConfigV2 = ModelConfigV2(),
           log=print) -> FittedModel:
    """As model.fit, plus the v2 options. Early stopping on `valid` only."""
    torch.manual_seed(cfg.seed)
    np.random.seed(cfg.seed)
    std_i = Standardizer().fit(train, cfg.ingredients)
    std_t = Standardizer().fit(train, cfg.trigger_columns())
    init = prior_log_hazard(train) if cfg.prior_init else None
    m = FittedModel(cfg, SquallNetV2(cfg, 2 * len(std_t.cols), init), std_i, std_t)

    def tens(df):
        xi, xt = m._tensors(df)
        tau = torch.tensor(np.minimum(df["tau_min"].to_numpy(float), 1e6), dtype=torch.float32)
        w = torch.tensor(df["weight"].to_numpy(float) * np.where(df["tau_min"] <= HORIZONS[-1],
                                                                  cfg.pos_weight, 1.0), dtype=torch.float32)
        return xi, xt, tau, w

    tr, va = tens(train), tens(valid)
    vy = {h: (valid["tau_min"].to_numpy(float) <= h) for h in (60, 180)}
    vw = valid["weight"].to_numpy(float)
    opt = torch.optim.Adam(m.net.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    best, best_state, bad, best_ep = np.inf, None, 0, 0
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
            if cfg.stop_on == "ap":
                p = m.net.probs(va[0], va[1]).numpy()
                j = {h: HORIZONS.index(h) for h in (60, 180)}
                crit = -np.mean([average_precision(p[:, j[h]], vy[h], vw) for h in (60, 180)])
            else:
                crit = float(survival_nll(m.net.segment_hazards(va[0], va[1]), va[2], va[3]))
        if crit < best - 1e-6:
            best, bad, best_ep = crit, 0, ep + 1
            best_state = {k: v.clone() for k, v in m.net.state_dict().items()}
        else:
            bad += 1
            if bad >= cfg.patience:
                break
    if best_state is None:
        raise RuntimeError("validation criterion was never finite")
    m.net.load_state_dict(best_state)
    m.best_epoch, m.stop_criterion = best_ep, float(best)
    log(f"v2 stopped at epoch {ep + 1}, best epoch {best_ep}, best {cfg.stop_on} criterion {best:.5f}")
    return m
