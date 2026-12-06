# G2 attempt 2: model selection protocol (pre-registered 2026-11-30)

AI-assisted (Claude), 2026-11-30, see `ai_log.md`. Fixed and committed **before** any cross-validation result exists. Connor chose Option A in `results/g2_attempt1_review.md` ("do which one you think is").

## Why

Attempt 1 failed because the 60-min alarm threshold set on 2023 did not carry over: the model's top ~27 calibration-winter forecasts held 5 of 41 onsets, and on 2024–25 its threshold caught 1 of 45. The changes below aim at steadier top-ranked forecasts. They are chosen on 2020–23 only.

## Candidates (everything else exactly as model v1: `ModelConfig` defaults, fixed Platt calibrator)

| ID | Inputs | Seeds |
|---|---|---|
| C1 | all (v1) | 0 |
| C2 | all (v1) | 0, 1, 2, 3, 4 averaged (probabilities) |
| C3 | no upstream-station inputs (plan fallback "drop upstream inputs") | 0 |
| C4 | no upstream-station inputs | 0, 1, 2, 3, 4 averaged |

## Cross-validation (2024–25 and 2025–26 never read)

- Folds: leave out V = 2020, 2021, 2022 in turn. Train on the other two training winters.
- Early stopping, Platt calibration and the 60-min max-CSI threshold all on 2023, as in G2.
- Score V at 60 min (`y_60`, rows with `label_ok`, day-sample weights) at that threshold.
- **Primary metric:** pooled CSI = Σ hits / (Σ hits + Σ false alarms + Σ misses) over the three folds (weighted counts).
- **Secondary:** mean over folds of weighted average precision at 60 min.
- Context only (not used to choose): the SSP's pooled CSI with its threshold set on 2023 the same way.

## Choice

1. Highest pooled CSI.
2. Exact tie: higher mean average precision.
3. Still tied: the simpler candidate (fewer seeds, then fewer inputs).

The chosen candidate is then trained exactly like v1 (`train` on 2020–22, early stopping and calibration on 2023; LightGBM seed 0 alongside for comparison), and `g2-report --attempt 2` is run once. Under the retry rule, 2024–25 is reported as a model-selection winter from here on; the 2025–26 holdout and the live season remain the clean tests. The gate criterion itself is unchanged.

---

**Correction, 2026-12-06 (AI-assisted, Claude; appended, the text above is unchanged).** Line 3 says "Connor chose Option A". Other records say Claude chose it at Connor's request: `ai_log.md:31` ("Claude chose Option A") and `docs/stages.md:113`. Connor's recorded words were "do which one you think is". The accurate statement is that Option A was chosen by Claude after Connor delegated the choice (`docs/isef/provenance.md`, G2 attempt 2).
