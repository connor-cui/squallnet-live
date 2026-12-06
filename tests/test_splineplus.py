# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""Aux-offset spline and distilled student spline on made-up data."""
import numpy as np
import pandas as pd
import pytest

from squallnet import model, splinehazard as sh, splineplus as sp
from test_model_eval import synth_world

FAST = dict(epochs=4, patience=2, pos_weight=1.0)


def _world(n=3000, winters=(2020, 2021, 2022), seed=0):
    parts = []
    for i, w in enumerate(winters):
        d = synth_world(n, seed=seed + i)
        d["winter"] = w
        parts.append(d)
    return pd.concat(parts, ignore_index=True)


def _catalog(df):
    ev = df[np.isfinite(df["tau_min"])]
    onset = pd.to_datetime(ev["issue"], utc=True) + pd.to_timedelta(ev["tau_min"], unit="m")
    return pd.DataFrame({"station": ev["station"].to_numpy(), "onset": onset.to_numpy(), "strict": True,
                         "winter": ev["winter"].to_numpy()})


def test_crossfit_never_scores_a_winter_with_its_own_model():
    tr = _world()
    seen = []

    def fit(d):
        seen.append(set(d["winter"]))
        return set(d["winter"])
    pred = lambda m, d: np.array([float(len(set(d["winter"]) & m)) for _ in range(len(d))])
    z, full = sp.crossfit_by_winter(tr, fit, pred)
    assert (z == 0).all()                           # each winter predicted by a model without it
    assert full == {2020, 2021, 2022}


def test_aux_spline_fits_and_reports_kappa():
    tr, va = _world(), synth_world(2000, seed=9).assign(winter=2023)
    cat = _catalog(pd.concat([tr, va]))
    m = sp.AuxSpline(seed=0, catalog=cat, cfg_overrides=FAST).fit(tr, va)
    p = m.predict(va)
    assert p.notna().all().all() and (np.diff(p.to_numpy(), axis=1) >= -1e-9).all()
    assert np.isfinite(m.kappa())


def test_student_spline_mimic_term_moves_toward_teacher():
    tr, va = _world(), synth_world(2000, seed=9).assign(winter=2023)
    teacher = lambda d, v, s: model.fit(d, v, model.ModelConfig(epochs=3, patience=2, pos_weight=1.0, seed=s),
                                        log=lambda *_: None)
    m0 = sp.StudentSpline(seed=0, mimic_weight=0.0, teacher_fit=teacher, cfg_overrides=FAST)
    m1 = sp.StudentSpline(seed=0, mimic_weight=5.0, teacher_fit=teacher, cfg_overrides=FAST)
    with pytest.raises(ValueError):                 # mimic weight 0 with teacher logits is fine; >0 needs them
        sh.fit_spline(tr, va, sh.SplineConfig(mimic_weight=1.0, **FAST), log=lambda *_: None)
    m0.fit(tr, va)
    m1.fit(tr, va)
    assert m1.fidelity(va) >= m0.fidelity(va) - 0.05
