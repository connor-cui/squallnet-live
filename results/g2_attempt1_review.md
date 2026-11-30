# Gate G2, attempt 1: evidence and review (2026-11-30)

AI-assisted (Claude), 2026-11-30, see `ai_log.md`. Gate decision is Connor's.

## Run

- Model `models/v1_20261130T105204`, SquallNet sha256 `a41671a8…6bba373b`, seed 0. Train 2020–22 (734,962 station-hours), early stopping and Platt calibration on 2023 (250,667). Stopped at epoch 53.
- Commands: `build-features --winter W` for 2020–2024, `train --seed 0`, `pytest tests/test_features.py`, `g2-report --model-dir models/v1_20261130T105204 --attempt 1`.
- Output: `results/tables/g2_attempt1.json`, its CSV tables, `results/figures/g2_attempt1_reliability.png`; run logged in `results/tables/g2_runs.log`.

## Against each criterion (60 min, threshold from max CSI on 2023, applied to 2024–25; 45 onset hours)

| Method | Hits / false alarms / misses | CSI | Model − method, 95% day-bootstrap CI | Beats? |
|---|---|---|---|---|
| Model | 1 / 14 / 44 | 0.017 (0 – 0.055) | — | — |
| SSP | 4 / 527 / 41 | 0.0070 | −0.0065 to +0.042 | no |
| HRRR VIS, grid point | 4 / 28,529 / 41 | 0.00014 | −0.0003 to +0.054 | no |
| HRRR VIS, min within 10 km | 22 / 72,445 / 23 | 0.00030 | −0.0005 to +0.054 | no |
| HRRR VIS, min within 25 km | 33 / 100,671 / 12 | 0.00033 | −0.0005 to +0.054 | no |
| LightGBM (reported, not required) | 1 / 104 / 44 | 0.0067 | −0.018 to +0.048 | no |

- **Skill criterion: FAIL.** The model's point CSI is highest, but it rests on one hit, and no interval is above zero.
- **Leakage test: PASS** (32 passed).
- Fast-fall subset: same result (1 hit of 25).
- Lead time at 180 min: the model's threshold detected 1 of 55 onsets; SSP 24, HRRR within 10 km 46 (with very many false alarms).

## What the diagnosis found (training and calibration winters only; 2024–25 not re-examined)

1. **Ranking is strong; the alarm threshold does not transfer.** On 2023 the model ranks onsets far better than the baselines (weighted ROC AUC 0.995, average precision 0.045, vs SSP 0.980 and 0.0065). The max-CSI threshold on 2023 picks out about the top 27 forecasts (5 hits, 22 false alarms). With 41 calibration onsets that cut is set by a handful of cases, and on 2024–25 it caught 1 onset.
2. **Bug: Platt calibration stopped before converging.** scikit-learn's default tolerance (1e-4) is larger than the gradient left when the mean forecast is still about 2× the event rate (6e-5), so the fit stopped after 7 iterations without a warning. Calibrated 60-min forecasts averaged 1.37e-4 against an event rate of 6.32e-5 on the very winter they were fitted on, which is why the G2 Brier score was worse than climatology. Fixed in `evaluate.PlattCalibrator` (tol 1e-10 and a check that the fit reproduces the event rate); new test `test_platt_fit_converges_for_rare_events` fails on the old code. On 2023 the refitted calibrator gives Brier skill +0.014 (was −0.352) and the same max-CSI contingency table (5 hits / 22 false alarms; LightGBM 4 / 143). **The CSI verdict of attempt 1 does not depend on this bug.** The attempt-1 Brier, reliability and Diebold–Mariano numbers do, and are wrong as recorded. The saved v1 calibrators were not refitted: re-scoring 2024–25 would be attempt 2.
3. **Power.** Every method's 60-min CSI is below 0.14 even in-sample. With 45 onsets the day-bootstrap interval for a CSI difference is about ±0.05 wide, so a real gain of a few hundredths cannot be shown on one winter. This is a property of the pre-registered test; changing the test after seeing the result would be post hoc and is not proposed.

## Options (plan section 9 and the stages retry rule)

- **A. Attempt 2 (the last one), with changes chosen only on 2020–23**, for example by leave-one-winter-out cross-validation: a seed ensemble to steady the top-ranked forecasts, fewer trigger inputs (plan fallback "drop upstream inputs"), the fixed calibrator. From then on 2024–25 is reported as a model-selection winter; the 2025–26 holdout and the live season stay clean.
- **B. Plan fallback "fewer regions"** (for example lake-shore and Pennsylvania stations only), retrained and run as attempt 2.
- **C. Stop at G2**: report the failure honestly and decide whether the live season still runs with a model that did not pass.
