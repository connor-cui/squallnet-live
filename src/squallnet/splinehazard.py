"""Spline hazard: the v1 structure with I-spline ingredient curves (round-2 plan step 2).

AI-assisted (Claude), 2026-12-06, see ai_log.md and
docs/research/reports/SquallNet method combinations and new methods.md.
Retrospective, development winters only; the frozen live model is untouched.

Why: v1's monotone nets (tanh units with positive weights) collapsed to 1-3
effective units; bounded-activation monotone nets are known to train poorly
(Runje & Shankaranarayana, ICML 2023). Here each ingredient curve is a sum of
fixed, monotone I-spline basis functions (piecewise quadratic, knots at
training quantiles) with non-negative weights:
    g_i(x) = d_i * sum_j softplus(theta_ij) * I_j(x),   d_i = +1 / -1 (DIRECTION)
so the curve is monotone by construction and its shape cannot collapse onto a
few saturated units. Everything else matches v1: log hazard per segment
    log h_k = bias + seg_k + sum_i g_i(x_i) + trigger_k(z),
the same trigger MLP, the same survival likelihood, early stopping and
positive weighting.

Two starting points (both registered as challengers):
- init="ssp": each curve starts at the log of its own factor in the SSP formula
  (thermo.ssp: (RH-60)/15, (4 + instability)/4, wind/9, wet-bulb step at 1 C),
  fitted to the basis by non-negative least squares, so training starts from
  the published physics and learns departures from it.
- init="flat": curves start nearly flat, as v1 does.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import torch
from scipy.optimize import nnls
from torch import nn

from .dataset import HORIZONS
from .features import INGREDIENTS, TRIGGER
from .model import DIRECTION, SEG_EDGES_MIN, Standardizer, survival_nll

FACTOR_FLOOR = 0.05      # log of an SSP factor is floored here (log 0.05 ~ -3)


def ispline_basis(x, knots) -> np.ndarray:
    """Degree-2 I-splines: integrals of the linear hat functions on consecutive
    knot triples, each rising monotonically from 0 to 1. Returns (n, len(knots) - 2)."""
    x = np.asarray(x, float)
    k = np.asarray(knots, float)
    cols = []
    for a, b, c in zip(k[:-2], k[1:-1], k[2:]):
        v = np.zeros_like(x)
        r1 = (x > a) & (x <= b)
        r2 = (x > b) & (x <= c)
        v[r1] = (x[r1] - a) ** 2 / ((b - a) * (c - a))
        v[r2] = 1 - (c - x[r2]) ** 2 / ((c - b) * (c - a))
        v[x > c] = 1.0
        cols.append(v)
    return np.column_stack(cols)


def make_knots(x, n_basis: int) -> np.ndarray:
    """n_basis + 2 strictly increasing knots at training quantiles (1st..99th percentile)."""
    q = np.nanquantile(np.asarray(x, float), np.linspace(0.01, 0.99, n_basis + 2))
    for i in range(1, len(q)):                       # ties in discrete inputs: nudge apart
        if q[i] <= q[i - 1]:
            q[i] = q[i - 1] + 1e-6 * max(1.0, abs(q[i - 1]))
    return q


def ssp_log_factor(name: str, x) -> np.ndarray:
    """log of the ingredient's factor in thermo.ssp, floored; signed so it rises
    in the DIRECTION of the ingredient (the wet-bulb factor falls past 1 C)."""
    x = np.asarray(x, float)
    if name == "rh_0_2km":
        f = (x - 60.0) / 15.0
    elif name == "instability":
        f = (4.0 + x) / 4.0                         # instability = -dthetae
    elif name == "wind_0_2km":
        f = x / 9.0
    elif name == "tw2_c":
        return np.where(x > 1.0, np.log(FACTOR_FLOOR), 0.0)
    else:
        raise ValueError(name)
    return np.log(np.maximum(f, FACTOR_FLOOR))


def _inv_softplus(y):
    y = np.maximum(np.asarray(y, float), 1e-4)
    return np.log(np.expm1(y))


@dataclass
class SplineConfig:
    n_basis: int = 8
    init: str = "ssp"                 # "ssp" or "flat"
    trigger_hidden: int = 16
    pos_weight: float = 20.0
    lr: float = 3e-3
    weight_decay: float = 1e-4
    epochs: int = 200
    patience: int = 20
    batch_size: int = 512
    seed: int = 0
    ingredients: list = field(default_factory=lambda: list(INGREDIENTS))
    trigger: list = field(default_factory=lambda: list(TRIGGER))
    # 2026-12-06 (plan steps 4 and 9): columns entering the log hazard linearly with one
    # learned coefficient each (e.g. an auxiliary any-collapse log-odds), and the weight
    # of a mimic term pulling the student's logits toward a teacher's (distillation)
    linear: list = field(default_factory=list)
    mimic_weight: float = 0.0
    # 2026-12-06 (plan step 7): "free" = one trigger output per segment (as v1);
    # "decreasing" = one trigger signal t(z) scaled by segment weights
    # s_30 >= s_60 >= s_120 >= s_180 >= 0 (observations matter most at short leads)
    trigger_structure: str = "free"


class SplineNet(nn.Module):
    def __init__(self, cfg: SplineConfig, n_trigger_in: int, init_theta: dict):
        super().__init__()
        self.cfg = cfg
        self.theta = nn.ParameterDict({k: nn.Parameter(torch.tensor(init_theta[k], dtype=torch.float32))
                                       for k in cfg.ingredients})
        if cfg.trigger_structure not in ("free", "decreasing"):
            raise ValueError(cfg.trigger_structure)
        n_out = len(HORIZONS) if cfg.trigger_structure == "free" else 1
        self.h = nn.Sequential(nn.Linear(n_trigger_in, cfg.trigger_hidden), nn.Tanh(),
                               nn.Linear(cfg.trigger_hidden, n_out)) if n_trigger_in else None
        if self.h is not None:
            nn.init.normal_(self.h[2].weight, std=0.01)
            nn.init.zeros_(self.h[2].bias)
        # decreasing: s_k = sum_{j >= k} softplus(r_j), so s_1 >= ... >= s_4 >= 0
        self.seg_r = nn.Parameter(torch.full((len(HORIZONS),), -1.0))
        self.bias = nn.Parameter(torch.tensor(-4.0))
        self.seg = nn.Parameter(torch.zeros(len(HORIZONS)))
        self.lin = nn.Parameter(torch.zeros(len(cfg.linear)))
        self.register_buffer("seg_hours", torch.tensor(np.diff(SEG_EDGES_MIN) / 60.0, dtype=torch.float32))

    def curves(self, basis: dict) -> torch.Tensor:
        """Sum of ingredient curves, shape (n,). basis: name -> (n, K) tensor."""
        out = 0.0
        for k in self.cfg.ingredients:
            out = out + DIRECTION[k] * (basis[k] @ nn.functional.softplus(self.theta[k]))
        return out

    def segment_hazards(self, basis: dict, xt, xl=None):
        n = next(iter(basis.values())).shape[0]
        lh = (self.bias + self.curves(basis)).expand(n)
        if xl is not None and xl.shape[1]:
            lh = lh + xl @ self.lin
        lh = lh[:, None] + self.seg[None, :]
        if self.h is not None:
            t = self.h(xt)
            lh = lh + (t if self.cfg.trigger_structure == "free" else t * self.segment_weights()[None, :])
        return torch.exp(lh) * self.seg_hours[None, :]

    def segment_weights(self) -> torch.Tensor:
        """Trigger weight per segment for the "decreasing" structure (non-increasing)."""
        sp = nn.functional.softplus(self.seg_r)
        return torch.flip(torch.cumsum(torch.flip(sp, [0]), 0), [0])

    def probs(self, basis, xt, xl=None):
        return 1 - torch.exp(-torch.cumsum(self.segment_hazards(basis, xt, xl), dim=1))


class FittedSpline:
    def __init__(self, cfg, net, knots, median, std_t, lin_stats=None):
        self.cfg, self.net, self.knots, self.median, self.std_t = cfg, net, knots, median, std_t
        self.lin_stats = lin_stats or {}

    def _xl(self, df):
        if not self.cfg.linear:
            return torch.zeros((len(df), 0))
        cols = []
        for c in self.cfg.linear:
            med, mu, sd = self.lin_stats[c]
            cols.append(((df[c].astype(float).fillna(med) - mu) / sd).to_numpy())
        return torch.tensor(np.column_stack(cols), dtype=torch.float32)

    def linear_coef(self) -> dict:
        """Learned coefficient per linear column (per standard deviation of that column)."""
        return dict(zip(self.cfg.linear, self.net.lin.detach().numpy().tolist()))

    def _basis(self, df) -> dict:
        out = {}
        for k in self.cfg.ingredients:
            x = df[k].astype(float).fillna(self.median[k]).to_numpy()
            out[k] = torch.tensor(ispline_basis(x, self.knots[k]), dtype=torch.float32)
        return out

    def _xt(self, df):
        return torch.tensor(self.std_t.transform(df, flags=True), dtype=torch.float32) \
            if self.std_t.cols else torch.zeros((len(df), 0))

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        self.net.eval()
        with torch.no_grad():
            p = self.net.probs(self._basis(df), self._xt(df), self._xl(df)).numpy()
        return pd.DataFrame(p, columns=[f"p_{h}" for h in HORIZONS], index=df.index)

    def curve(self, name: str, n: int = 101) -> pd.DataFrame:
        """The learned factor exp(g(x)) across the knot range of one ingredient."""
        k = self.knots[name]
        x = np.linspace(k[0], k[-1], n)
        w = nn.functional.softplus(self.net.theta[name]).detach().numpy()
        g = DIRECTION[name] * ispline_basis(x, k) @ w
        return pd.DataFrame({"x": x, "log_factor": g - g.min() if DIRECTION[name] > 0 else g - g.max(),
                             "factor": np.exp(g - (g.min() if DIRECTION[name] > 0 else g.max()))})

    def effective_basis(self, name: str, share: float = 0.05) -> int:
        """Basis functions carrying at least `share` of the curve's total rise."""
        w = nn.functional.softplus(self.net.theta[name]).detach().numpy()
        return int(np.sum(w / max(w.sum(), 1e-12) >= share))


def initial_theta(train: pd.DataFrame, cfg: SplineConfig, knots: dict, median: dict) -> dict:
    out = {}
    for k in cfg.ingredients:
        if cfg.init == "flat":
            out[k] = np.full(cfg.n_basis, -3.0)
            continue
        xg = np.linspace(knots[k][0], knots[k][-1], 400)
        B = ispline_basis(xg, knots[k])
        t = DIRECTION[k] * ssp_log_factor(k, xg)    # rising target in basis orientation
        t = t - t.min()
        c, _ = nnls(B, t)
        out[k] = _inv_softplus(np.maximum(c, 1e-3))
    return out


def fit_spline(train: pd.DataFrame, valid: pd.DataFrame, cfg: SplineConfig = SplineConfig(), log=print,
               teacher_logits: np.ndarray | None = None) -> FittedSpline:
    """teacher_logits: (len(train), 4) logits of a teacher's p_30..p_180 for the
    TRAINING rows (cross-fitted by the caller); used only when cfg.mimic_weight > 0."""
    if cfg.init not in ("ssp", "flat"):
        raise ValueError(cfg.init)
    if cfg.mimic_weight > 0 and (teacher_logits is None or len(teacher_logits) != len(train)):
        raise ValueError("mimic_weight > 0 needs teacher_logits for every training row")
    torch.manual_seed(cfg.seed)
    np.random.seed(cfg.seed)
    median = {k: float(train[k].median()) for k in cfg.ingredients}
    knots = {k: make_knots(train[k].fillna(median[k]), cfg.n_basis) for k in cfg.ingredients}
    std_t = Standardizer().fit(train, list(cfg.trigger))
    lin_stats = {}
    for c in cfg.linear:
        med = float(train[c].median())
        x = train[c].astype(float).fillna(med)
        lin_stats[c] = (med, float(x.mean()), float(x.std()) or 1.0)
    net = SplineNet(cfg, 2 * len(std_t.cols), initial_theta(train, cfg, knots, median))
    m = FittedSpline(cfg, net, knots, median, std_t, lin_stats)

    def tens(df):
        tau = torch.tensor(np.minimum(df["tau_min"].to_numpy(float), 1e6), dtype=torch.float32)
        w = torch.tensor(df["weight"].to_numpy(float) * np.where(df["tau_min"] <= HORIZONS[-1], cfg.pos_weight, 1.0),
                         dtype=torch.float32)
        return m._basis(df), m._xt(df), tau, w, m._xl(df)

    tr, va = tens(train), tens(valid)
    tl = torch.tensor(np.asarray(teacher_logits, float), dtype=torch.float32) if cfg.mimic_weight > 0 else None
    opt = torch.optim.Adam(net.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    best, best_state, bad, n = np.inf, None, 0, len(train)
    for ep in range(cfg.epochs):
        net.train()
        perm = torch.randperm(n)
        for s in range(0, n, cfg.batch_size):
            b = perm[s:s + cfg.batch_size]
            sh = net.segment_hazards({k: v[b] for k, v in tr[0].items()}, tr[1][b], tr[4][b])
            loss = survival_nll(sh, tr[2][b], tr[3][b])
            if tl is not None:
                # soft-target cross-entropy toward the teacher's probabilities: on the same scale
                # as the survival likelihood (second review, 2026-12-06: a squared-logit term was
                # about 10x larger and pulled toward a different probability scale)
                p = (1 - torch.exp(-torch.cumsum(sh, dim=1))).clamp(1e-7, 1 - 1e-7)
                t = torch.sigmoid(tl[b])
                wb = tr[3][b]
                ce = -(t * torch.log(p) + (1 - t) * torch.log1p(-p)).mean(1)
                loss = loss + cfg.mimic_weight * ce.mul(wb).sum() / wb.sum()
            opt.zero_grad()
            loss.backward()
            opt.step()
        net.eval()
        with torch.no_grad():
            vl = float(survival_nll(net.segment_hazards(va[0], va[1], va[4]), va[2], va[3]))
        if vl < best - 1e-5:
            best, bad = vl, 0
            best_state = {k: v.clone() for k, v in net.state_dict().items()}
        else:
            bad += 1
            if bad >= cfg.patience:
                break
    if best_state is None:
        raise RuntimeError("validation loss was never finite")
    net.load_state_dict(best_state)
    log(f"spline hazard ({cfg.init} start): stopped at epoch {ep + 1}, best validation loss {best:.5f}")
    return m
