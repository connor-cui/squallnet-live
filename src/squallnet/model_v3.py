"""Round-3 challengers: more inputs, lead-matched physics, a clean training recipe.

AI-assisted (Claude), 2026-12-02, see ai_log.md. Built on the 2026-12-02
method critique and the "ML methods for squall weak spots" research. model.py,
the frozen live model and the round-1/2 code are unchanged.

GBMX       tuned LightGBM (same settings as challenger.TunedGBM) on the base
           18 inputs plus the extended inputs of features_x (lead-matched HRRR,
           unused HRRR fields, storm-regime context). Optional monotone
           constraints on every ingredient column, with the physics direction.
AuxGBMX    two-stage idea: a LightGBM trained on ANY catalogued visibility
           collapse (strict or not; about 5x more events) gives a log-odds
           score, cross-fitted by winter inside the training winters, that the
           squall model starts from (LightGBM init_score).
SquallNetV3  the physics hazard with
           - each segment's ingredients from the HRRR hour valid in it
             (f02 for 0-60 min, f03 for 60-120, f04 for 120-180) through the
             SAME monotone curve per ingredient, scaled by a positive weight
             per ingredient and segment, shrunk toward the shared weight;
           - monotone curves with spread starting knots (the v1 curves
             collapsed to 1-3 effective units);
           - a trigger network that also sees the new context inputs;
           - per-segment intercepts started at the observed base hazard,
             pos_weight 1, decoupled weight decay on weights only (no decay on
             intercepts, offsets or scales), early stopping on the unweighted
             validation survival loss, larger batches.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import torch
from torch import nn

from . import features_x as fx
from .features import EXTRA, INGREDIENTS, TRIGGER
from .model import DIRECTION, HORIZONS, SEG_EDGES_MIN, FittedModel, Standardizer, survival_nll

HRRR_CONTEXT = ["ssp_max_1h", "ssp_max_3h", "hrrr_vis_min_1h", "hrrr_vis_min_3h", "hrrr_vis_min_1h_n10",
                "hrrr_vis_min_1h_n25", "hrrr_vis_min_3h_n10", "hrrr_vis_min_3h_n25"] + list(EXTRA)
SEG_FH = (2, 2, 3, 4)          # forecast hour whose valid time lies in each segment


def x_features() -> list:
    """All inputs for the extended models (base + extended)."""
    return list(INGREDIENTS + TRIGGER) + HRRR_CONTEXT + fx.lead_columns() + fx.REGIME_COLS


def _direction(col: str) -> int:
    for k, d in DIRECTION.items():
        if col == k or col.startswith(k + "_f"):
            return int(d)
    return 0


# ---------------------------------------------------------------- GBM variants
class GBMX:
    def __init__(self, seed: int = 0, monotone: bool = False, features: list | None = None):
        from .challenger import TunedGBM
        self.base = TunedGBM(seed=seed)
        self.base.features = list(features or x_features())
        if monotone:
            self.base.params["monotone_constraints"] = [_direction(c) for c in self.base.features]
            self.base.params["monotone_constraints_method"] = "advanced"

    def fit(self, train, valid):
        self.base.fit(train, valid)
        return self

    def predict(self, df):
        return self.base.predict(df)


def any_event_targets(df: pd.DataFrame, catalog: pd.DataFrame) -> pd.DataFrame:
    """y_any_<h>: any catalogued visibility collapse (strict or not) with onset in (issue, issue + h]."""
    from .diagnostics import any_onset_within
    out = pd.DataFrame(index=df.index)
    for h in HORIZONS:
        out[f"y_any_{h}"] = any_onset_within(df[["station", "issue"]], catalog, h,
                                             np.ones(len(catalog), bool)).astype(int)
    return out


class AuxGBMX:
    """Squall model boosted from an any-collapse model's log-odds (init_score).
    The any-collapse model for training rows is cross-fitted by winter (never
    scores a winter it was trained on); validation and test rows get the model
    fitted on all training winters."""

    def __init__(self, seed: int = 0, monotone: bool = True, catalog: pd.DataFrame | None = None):
        self.seed, self.monotone, self.catalog = seed, monotone, catalog
        self.features = x_features()

    def _aux_model(self, d, h):
        import lightgbm as lgb
        from .challenger import TunedGBM
        p = dict(TunedGBM(seed=self.seed).params)
        p.update(n_estimators=400, metric="binary_logloss")
        if self.monotone:
            p["monotone_constraints"] = [_direction(c) for c in self.features]
            p["monotone_constraints_method"] = "advanced"
        return lgb.LGBMClassifier(**p).fit(d[self.features], d[f"y_any_{h}"], sample_weight=d["weight"])

    @staticmethod
    def _logit(m, X):
        q = np.clip(m.predict_proba(X)[:, 1], 1e-7, 1 - 1e-7)
        return np.log(q / (1 - q))

    def fit(self, train, valid):
        import lightgbm as lgb
        from .challenger import TunedGBM
        tr = pd.concat([train, any_event_targets(train, self.catalog)], axis=1)
        self.aux, self.models = {}, {}
        winters = sorted(tr["winter"].unique())
        for h in HORIZONS:
            init_tr = np.zeros(len(tr))
            for w in winters:                       # cross-fit by winter
                m = self._aux_model(tr[tr["winter"] != w], h)
                sel = (tr["winter"] == w).to_numpy()
                init_tr[sel] = self._logit(m, tr.loc[sel, self.features])
            self.aux[h] = self._aux_model(tr, h)
            init_va = self._logit(self.aux[h], valid[self.features])
            p = dict(TunedGBM(seed=self.seed).params)
            if self.monotone:
                p["monotone_constraints"] = [_direction(c) for c in self.features]
                p["monotone_constraints_method"] = "advanced"
            m = lgb.LGBMClassifier(**p)
            m.fit(tr[self.features], tr[f"y_{h}"], sample_weight=tr["weight"], init_score=init_tr,
                  eval_set=[(valid[self.features], valid[f"y_{h}"])], eval_sample_weight=[valid["weight"]],
                  eval_init_score=[init_va],
                  callbacks=[lgb.early_stopping(150, first_metric_only=True, verbose=False)])
            self.models[h] = m
        return self

    def predict(self, df):
        cols = []
        for h in HORIZONS:
            z = self._logit(self.aux[h], df[self.features]) + self.models[h].predict(df[self.features], raw_score=True)
            cols.append(1 / (1 + np.exp(-z)))
        p = np.maximum.accumulate(np.column_stack(cols), axis=1)
        return pd.DataFrame(p, columns=[f"p_{h}" for h in HORIZONS], index=df.index)


# ------------------------------------------------------------- physics model v3
@dataclass
class ConfigV3:
    hidden: int = 8
    trigger_hidden: int = 32
    lr: float = 3e-3
    weight_decay: float = 1e-4        # decoupled (AdamW), weights only
    scale_shrink: float = 1.0         # L2 pull of log scale_ik toward the shared log scale_i
    epochs: int = 150
    patience: int = 15
    batch_size: int = 4096
    seed: int = 0
    context: bool = True              # trigger also sees the extended context inputs
    trigger: list = field(default_factory=lambda: list(TRIGGER))


def context_columns() -> list:
    lead_ctx = [c for c in fx.lead_columns() if not any(c.startswith(k + "_f") for k in INGREDIENTS)]
    return HRRR_CONTEXT + lead_ctx + fx.REGIME_COLS


class SpreadMonotone(nn.Module):
    """Monotone curve: positive weights, tanh units whose starting centres are
    spread over the standardized input range (-2.5 .. 2.5)."""

    def __init__(self, hidden: int = 8):
        super().__init__()
        self.w1 = nn.Parameter(torch.full((hidden,), 0.5413))        # softplus -> 1.0
        self.b1 = nn.Parameter(-torch.linspace(-2.5, 2.5, hidden))   # centres at the knots
        self.w2 = nn.Parameter(torch.full((hidden,), -3.0))

    def forward(self, x):
        sp = nn.functional.softplus
        return torch.tanh(x[:, None] * sp(self.w1) + self.b1) @ sp(self.w2)


class SquallNetV3(nn.Module):
    def __init__(self, cfg: ConfigV3, n_trigger_in: int, init_seg: np.ndarray):
        super().__init__()
        self.cfg = cfg
        self.g = nn.ModuleDict({k: SpreadMonotone(cfg.hidden) for k in INGREDIENTS})
        self.raw_scale = nn.Parameter(torch.full((len(INGREDIENTS), len(HORIZONS)), 0.5413))
        self.h = nn.Sequential(nn.Linear(n_trigger_in, cfg.trigger_hidden), nn.Tanh(),
                               nn.Linear(cfg.trigger_hidden, len(HORIZONS), bias=False))
        nn.init.normal_(self.h[2].weight, std=0.01)
        self.seg = nn.Parameter(torch.tensor(init_seg, dtype=torch.float32))
        self.register_buffer("seg_hours", torch.tensor(np.diff(SEG_EDGES_MIN) / 60.0, dtype=torch.float32))

    def log_hazard(self, xi, xt):
        """xi: (n, n_ingredients, n_segments) standardized lead-matched ingredients."""
        scale = nn.functional.softplus(self.raw_scale)                # (I, K) > 0
        lh = self.seg[None, :].expand(xi.shape[0], -1).clone()
        for j, k in enumerate(INGREDIENTS):
            d = DIRECTION[k]
            gk = torch.stack([self.g[k](d * xi[:, j, s]) for s in range(xi.shape[2])], dim=1)
            lh = lh + gk * scale[j][None, :]
        return lh + self.h(xt)

    def segment_hazards(self, xi, xt):
        return torch.exp(self.log_hazard(xi, xt)) * self.seg_hours[None, :]

    def probs(self, xi, xt):
        return 1 - torch.exp(-torch.cumsum(self.segment_hazards(xi, xt), dim=1))

    def shrink_penalty(self):
        ls = torch.log(nn.functional.softplus(self.raw_scale))
        return ((ls - ls.mean(dim=1, keepdim=True)) ** 2).sum()


def _seg_inputs(df: pd.DataFrame, std: Standardizer) -> np.ndarray:
    """(n, I, K): ingredient k for segment s from forecast hour SEG_FH[s],
    standardized with the base ingredient's training statistics; missing
    lead values fall back to the base (f02-equivalent) ingredient."""
    out = np.empty((len(df), len(INGREDIENTS), len(SEG_FH)), dtype=np.float32)
    for j, k in enumerate(INGREDIENTS):
        base = df[k].to_numpy(float)
        for s, fh in enumerate(SEG_FH):
            v = df[f"{k}_f{fh}"].to_numpy(float) if f"{k}_f{fh}" in df else base
            v = np.where(np.isnan(v), base, v)
            v = np.where(np.isnan(v), std.median[k], v)
            out[:, j, s] = (v - std.mean[k]) / std.std[k]
    return out


def _seg_init(train: pd.DataFrame) -> np.ndarray:
    """log of the weighted observed hazard per hour in each segment (at-risk rows)."""
    tau = train["tau_min"].to_numpy(float)
    w = train["weight"].to_numpy(float)
    out = []
    for lo, hi in zip(SEG_EDGES_MIN[:-1], SEG_EDGES_MIN[1:]):
        at_risk = tau > lo
        ev = (tau > lo) & (tau <= hi)
        rate = max(np.sum(w[ev]) / max(np.sum(w[at_risk]), 1e-9), 1e-8)
        out.append(np.log(-np.log1p(-rate) / ((hi - lo) / 60.0)))
    return np.array(out)


class FittedV3:
    def __init__(self, cfg, net, std_i, std_t):
        self.cfg, self.net, self.std_i, self.std_t = cfg, net, std_i, std_t

    def tensors(self, df):
        xi = torch.tensor(_seg_inputs(df, self.std_i))
        xt = torch.tensor(self.std_t.transform(df, flags=True), dtype=torch.float32)
        return xi, xt

    def predict(self, df):
        self.net.eval()
        with torch.no_grad():
            p = self.net.probs(*self.tensors(df)).numpy()
        return pd.DataFrame(p, columns=[f"p_{h}" for h in HORIZONS], index=df.index)


def fit_v3(train: pd.DataFrame, valid: pd.DataFrame, cfg: ConfigV3 = ConfigV3(), log=print) -> FittedV3:
    torch.manual_seed(cfg.seed)
    np.random.seed(cfg.seed)
    std_i = Standardizer().fit(train, list(INGREDIENTS))
    tcols = list(cfg.trigger) + (context_columns() if cfg.context else [])
    std_t = Standardizer().fit(train, tcols)
    net = SquallNetV3(cfg, 2 * len(tcols), _seg_init(train))
    m = FittedV3(cfg, net, std_i, std_t)

    def tens(df):
        xi, xt = m.tensors(df)
        tau = torch.tensor(np.minimum(df["tau_min"].to_numpy(float), 1e6), dtype=torch.float32)
        w = torch.tensor(df["weight"].to_numpy(float), dtype=torch.float32)
        return xi, xt, tau, w

    tr, va = tens(train), tens(valid)
    # decoupled weight decay on the trigger network's weights only: never on the
    # intercepts, segment offsets, ingredient scales or the monotone curves
    decay = [p for n, p in net.named_parameters() if n.startswith("h.") and n.endswith("weight")]
    decay_ids = {id(p) for p in decay}
    rest = [p for p in net.parameters() if id(p) not in decay_ids]
    opt = torch.optim.AdamW([{"params": decay, "weight_decay": cfg.weight_decay},
                             {"params": rest, "weight_decay": 0.0}], lr=cfg.lr)
    best, best_state, bad, best_ep = np.inf, None, 0, 0
    n = len(train)
    wsum = float(tr[3].sum())
    for ep in range(cfg.epochs):
        net.train()
        perm = torch.randperm(n)
        for s in range(0, n, cfg.batch_size):
            b = perm[s:s + cfg.batch_size]
            loss = survival_nll(net.segment_hazards(tr[0][b], tr[1][b]), tr[2][b], tr[3][b])
            loss = loss + cfg.scale_shrink * net.shrink_penalty() / wsum
            opt.zero_grad()
            loss.backward()
            opt.step()
        net.eval()
        with torch.no_grad():
            vl = float(survival_nll(net.segment_hazards(va[0], va[1]), va[2], va[3]))
        if vl < best - 1e-7:
            best, bad, best_ep = vl, 0, ep + 1
            best_state = {k: v.clone() for k, v in net.state_dict().items()}
        else:
            bad += 1
            if bad >= cfg.patience:
                break
    if best_state is None:
        raise RuntimeError("v3: validation loss never finite")
    net.load_state_dict(best_state)
    m.best_epoch = best_ep
    log(f"v3 stopped at epoch {ep + 1}, best epoch {best_ep}, best validation loss {best:.6f}")
    return m


class SeedAverageV3:
    """Mean of seed members' probabilities (as model.EnsembleModel)."""

    def __init__(self, members):
        self.members = members

    def predict(self, df):
        return sum(m.predict(df) for m in self.members) / len(self.members)
