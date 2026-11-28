# AI-assisted (Claude), 2026-11-27, see ai_log.md
"""The exact threshold search matches brute force on rare, tied, weighted data."""
import numpy as np

from squallnet import evaluate


def _brute(s, y, w):
    best, bt = -1, None
    for t in np.unique(s[~np.isnan(s)])[::-1]:
        c = evaluate.contingency(s, y, w, t)["csi"]
        if c > best:
            best, bt = c, t
    return bt, best


def test_best_csi_matches_brute_force_in_the_far_tail():
    rng = np.random.default_rng(3)
    for trial in range(5):
        n = 40000
        y = rng.random(n) < 3e-4                      # rare, like squall onsets
        s = np.round(rng.normal(size=n) + 3.5 * y, 2)  # rounding makes ties
        s[rng.random(n) < 0.01] = np.nan
        w = np.where(rng.random(n) < 0.5, 1.0, 1.825)
        t = evaluate.best_csi_threshold(s, y, w)
        bt, bc = _brute(s, y, w)
        assert np.isclose(evaluate.contingency(s, y, w, t)["csi"], bc) and t == bt


def test_far_threshold_is_lowest_meeting_target():
    rng = np.random.default_rng(4)
    y = rng.random(5000) < 0.05
    s = np.round(rng.random(5000) + y, 3)
    w = np.ones(5000)
    t = evaluate.threshold_for_far(s, y, w, 0.3)
    assert evaluate.contingency(s, y, w, t)["far"] <= 0.3
    lower = np.unique(s)[np.unique(s) < t]
    assert all(evaluate.contingency(s, y, w, u)["far"] > 0.3 for u in lower)
