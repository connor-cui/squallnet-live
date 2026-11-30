# Gate G2, attempt 2 (final): evidence (2026-11-30)

AI-assisted (Claude), 2026-11-30, see `ai_log.md`. Gate decision is Connor's.

## Run

- Chosen by the pre-registered protocol (`results/g2_attempt2_protocol.md`; CV result `results/tables/g2_attempt2_cv.json`, committed before this run): **C3**, model v1 without the upstream-station inputs, seed 0, fixed Platt calibrator.
- Model `models/v1_20261130T200903`, SquallNet sha256 `40cb4fa8…`. Stopped at epoch 53.
- Commands: `cv-select`; `train --seed 0 --no-upstream`; `pytest tests/test_features.py` (32 passed); `g2-report --model-dir models/v1_20261130T200903 --attempt 2`.
- From here on 2024–25 is a model-selection winter (stages retry rule).

## Against each criterion (60 min, 45 onset hours)

| Method | Hits / false alarms / misses | CSI | Model − method, 95% CI | Beats? |
|---|---|---|---|---|
| Model (C3) | 1 / 30 / 44 | 0.013 (0 – 0.041) | — | — |
| SSP | 4 / 527 / 41 | 0.0070 | −0.0065 to +0.030 | no |
| HRRR VIS, grid point | 4 / 28,529 / 41 | 0.00014 | −0.0003 to +0.041 | no |
| HRRR VIS within 10 km | 22 / 72,445 / 23 | 0.00030 | −0.0005 to +0.041 | no |
| HRRR VIS within 25 km | 33 / 100,671 / 12 | 0.00033 | −0.0005 to +0.041 | no |

- **Skill criterion: FAIL** (second and last attempt). **Leakage test: PASS.**
- Probabilities: Brier skill vs climatology −0.002 (attempt 1: −0.25 before the calibration fix). Calibrated, but no resolution on this winter. LightGBM the same (−0.002; Diebold–Mariano p = 0.99).
- Lead time at 180 min: 3 of 55 onsets detected (SSP 24, HRRR within 10 km 46, with very many false alarms).

## What both attempts show

- In cross-validation on 2020–22 the chosen model's threshold transferred better (pooled CSI 0.042 vs SSP 0.014), but on 2024–25 it again caught 1 of 45 onsets.
- At the station-hour, 60-min level no method reaches CSI 0.05 on an unseen winter, and with ~45 onsets per winter a real difference of a few hundredths cannot be shown with confidence. The criterion was pre-registered and is not changed after the fact.
