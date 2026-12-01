# After G2: frozen-model choice and confirmatory tests (pre-registered 2026-11-30)

AI-assisted (Claude), 2026-11-30, see `ai_log.md`. Connor asked Claude to decide ("do what's best"). Written and committed **before** the 2025–26 holdout is read and before any live forecast exists. The refitted calibrator and thresholds are computed only after this file is committed.

## 1. What stands

- **G2 failed on both allowed attempts** under its pre-registered criterion (CSI at 60 min, threshold from 2023–24; `results/g2_attempt1_review.md`, `results/g2_attempt2_review.md`). Every write-up reports this result as it is. Nothing below changes or re-scores it.
- The label (`final-df7aa4e7ceb3`), the data splits, the one-time holdout score, the frozen live model and the append-only log rules are unchanged.

## 2. What the development analysis found

This analysis ran on 2023–24 and 2024–25 only. After the second attempt, 2024–25 became a model-selection winter, and from here on both winters are development data. Script: `D:\claude\scratch\diag_threshold_power.py`.

| 60 min | Avg. precision 2023–24 | Avg. precision 2024–25 | 2024–25: v1 − method, 95% day-bootstrap CI |
|---|---|---|---|
| Model v1 | 0.045 | 0.052 | — |
| Model C3 (attempt 2) | 0.024 | 0.015 | — |
| SSP | 0.0067 | 0.0051 | +0.018 to +0.106 |
| HRRR VIS (grid / 10 km / 25 km) | ≤0.0002 | ≤0.0002 | +0.022 to +0.114 (each) |
| LightGBM | 0.0073 | 0.0047 | +0.017 to +0.105 |
| No-skill forecast (= event rate) | 0.00006 | 0.00009 | — |

- **The model's ranking carries over to an unseen winter. Its alarm threshold does not.** The max-CSI threshold is set by a handful of events in one winter. Applied to the other winter, it gave the model a CSI of 0.017 and 0.024 at 60 min (2023→2024 and 2024→2023), and 0.006 and 0.040 at 180 min.
- Fixing the number of alarms at 3× the number of events (frequency bias 3) transferred more steadily for the model: 0.032 and 0.033 at 60 min, 0.054 and 0.041 at 180 min. For the SSP, neither rule is consistently better.
- **The attempt-2 selection picked the weaker ranker.** It chose by pooled CSI at a single threshold, which is noisy with about 40 events per fold.
- **Why average precision.** Average precision (the area under the precision–recall curve) is threshold-free and is driven by the rare positive class. ROC AUC is not, because the ~99.99% negatives dominate it: HRRR VIS within 25 km scores AUC 0.81 but average precision 0.0002. With 45 onsets, the paired average-precision difference already excludes zero against every baseline. The CSI difference cannot, because its interval is about ±0.05 wide.

These findings were made after looking at 2024–25, so they are exploratory. The confirmation must come from data nobody has looked at: the 2025–26 holdout and the 2026–27 live season.

## 3. The frozen model

- **Network: model v1, unchanged** (`models/v1_20261130T105204/squallnet.pt`, sha256 `a41671a8…`; trained 2020–22, early stopping on 2023–24). It ranks best on both development winters. It is not retrained, so no new choice point is added. The LightGBM comparison model (`gbm.pkl`) is also unchanged.
- **Calibration:** Platt scaling refitted with the fixed calibrator (tol 1e-10, calibration-in-the-large check) on 2023–24 and 2024–25 pooled. That is 86 onsets at 60 min instead of 41, and both winters are out of sample for the network. The saved v1 calibrator has the convergence bug. Platt scaling is strictly increasing, so ranking and average precision are unchanged.
- **Thresholds,** for every method (model, LightGBM, SSP, HRRR VIS ×3, persistence), at 60 and 180 min, set on the same pooled winters:
  - **(a) max CSI**, as in G2. These are stored as `thresholds_from_calibration`, which the live and holdout code already read.
  - **(b) frequency bias 3:** the threshold at which alarms number 3× the onsets.
  - Both are reported for every method. Neither is used to claim a win (section 4).
- Written by `cli freeze-basis` to a new model folder (network and LightGBM files copied byte for byte) and `results/tables/freeze_basis.json`, once. That folder is the one frozen for the live season.

## 4. Confirmatory endpoints (2025–26 holdout, scored once; live season 2026–27)

Rows, weights, masks and the day bootstrap are as in G2 (1,000 resamples; the live season uses one stratum).

- **Primary:** average precision at 60 min. **Success** = the paired 95% CI of (model − method) is above zero for each of the SSP and HRRR VIS at the grid point, within 10 km and within 25 km. These are the four G2 baselines.
- **Key secondary:** the same at 180 min.
- **Secondary, reported in full:**
  - CSI, POD and FAR at both operating points (a) and (b), with CIs. The original G2-style test (paired CSI difference at threshold (a)) is reported as it comes out.
  - The fast-fall subset.
  - Brier skill and reliability.
  - Lead time at the 180-min threshold (a).
  - LightGBM: average precision and a Diebold–Mariano test on the Brier score.
  - The NWS Snow Squall Warning comparison at matched false-alarm rate, as in plan section 7.
  - LAMP in the live season.
- **The live season and the holdout are each reported separately;** neither is pooled with development data.
- **Interpretation is fixed now.** If the primary endpoint fails on the holdout, that is reported as the main result, with no further model changes and no rescoring. A better model built later is a retrospective result (CLAUDE.md fair-test rules).

## 5. Known limits

- The model and endpoint were chosen after the gate failed and after seeing 2024–25. The protection against that is that the holdout and live season stay untouched until the single scoring runs, and that the G2 failure is reported alongside.
- Average precision rewards ranking. An operational user also needs a threshold; that is why both operating points are reported, with neither claimed as a win.
- LightGBM ranks worse than the SSP here. A weak unconstrained baseline would flatter the physics model, so tuning it (on 2020–23 only) is a retrospective check for the season. It does not change the frozen model.
