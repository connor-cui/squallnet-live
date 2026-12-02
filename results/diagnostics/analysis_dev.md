# What the diagnostic panel shows (development winters, round 1)

AI-assisted (Claude), 2026-12-02, see `ai_log.md`. Numbers come from `results/diagnostics/panel_dev.json`, made by `D:\claude\scratch\run_diagnostics.py` on code `69f812a`:
- leave-one-winter-out predictions for 2020–21 to 2024–25, Platt-calibrated in each fold;
- 1,192,123 station-hours, 200 onsets at 60 min (weighted).

The metric choices follow `docs/research/reports/Rare event forecast diagnostic metrics.md`. All of this is development data that has been looked at before, so it is **exploratory**. The holdout and the live season are untouched.

## 1. The metrics Connor asked for, and why most of them can't tell methods apart

At 60 min, thresholds are set on the other four winters (max CSI) and pooled:

| Method | Accuracy | Weighted recall | Balanced accuracy | ROC AUC | **AP** | **AP lift** |
|---|---|---|---|---|---|---|
| v1 | 0.99978 | 0.99978 | 0.545 | 0.986 | **0.038** | 524× |
| tuned LightGBM | 0.99968 | 0.99968 | 0.627 | 0.978 | **0.042** | 581× |
| default LightGBM | 0.99969 | 0.99969 | 0.545 | 0.786 | 0.0065 | 89× |
| SSP | 0.99912 | 0.99912 | 0.557 | 0.910 | 0.0060 | 83× |
| HRRR VIS (25 km) | 0.82901 | 0.82901 | 0.757 | 0.784 | 0.0002 | 3× |

- **Accuracy and weighted recall are the same number,** as scikit-learn defines it. A forecast that never alarms scores about 0.9998 on both. These scores mainly reward alarming rarely, which is why HRRR visibility (it alarms constantly) "loses" while having the best balanced accuracy.
- **ROC AUC is about 0.98 for every model** but cannot separate them. The useful region is the leftmost sliver of false-positive rates. The standardized partial AUC (FPR ≤ 1 %) already separates them better: v1 0.79, tuned LightGBM 0.79, SSP 0.70, pos_weight 1 0.67.
- **Average precision (AP) and lift** are the numbers that track how good the top of the ranking is. They match the hand-made comparison: model ≫ SSP ≫ HRRR VIS.

## 2. Failure by failure

### (a) The G2 failure: the max-CSI threshold does not carry between winters

| 60 min, threshold set on the other 4 winters | v1 | tuned LightGBM | monotone LightGBM | SSP |
|---|---|---|---|---|
| Ratio of largest to smallest per-winter max-CSI threshold | **13.6×** | 6.9× | 4.8× | 1.4× |
| CSI lost moving the threshold (in-winter best − transferred) | **0.052** | 0.015 | 0.014 | 0.009 |
| CSI, transferred max-CSI rule | 0.029 | 0.054 | 0.057 | 0.009 |
| CSI, transferred bias-3 rule (alarms = 3 × events) | **0.044** | 0.051 | 0.052 | 0.007 |
| SEDI, bias-3 rule | 0.66 | 0.68 | 0.68 | 0.41 |

- **What it shows:** v1's best threshold moves 13.6-fold from winter to winter. Chasing it loses half the CSI. Fixing the alarm *count* instead (bias 3) raises v1's transferred CSI from 0.029 to 0.044, nearly LightGBM's level.
- **The fix is the operating rule, not the model.** The pre-registered holdout protocol already reports bias-3 (operating point (b)) next to max CSI. These numbers say (b) is the one that transfers.
- **Ceiling:** at bias 3 the best possible CSI is 1/3. Every model is far below that, so the ranking still has room to improve.

### (b) pos_weight 1: the top of the ranking collapses, but not in every fold

| | AUC | pAUC 1 % | AP 60 | AP per winter (60 min) | observed / forecast |
|---|---|---|---|---|---|
| v1 (pos_weight 20) | 0.986 | 0.79 | 0.038 | 0.068 / 0.060 / 0.039 / 0.049 / 0.052 | 1.01 |
| v1_pw1 | 0.967 | 0.67 | 0.014 | **0.064** / 0.015 / 0.018 / 0.016 / 0.024 | 1.18 |

- AUC barely moves, but partial AUC and AP fall. pos_weight 1 loses the *top* of the ranking.
- In the 2020–21 fold (validation winter 2021–22), it nearly matches v1. One fold working means the method can learn the signal and usually doesn't. That pattern looks like an optimization problem, not a missing ingredient. Three suspects fit (research report section on Adam):
  - the starting bias is about 270× the event rate;
  - with pos_weight 1, the weight decay is relatively about 20× stronger;
  - the early-stopping tolerance is relatively about 20× stricter.
- **Fixes (round 2, registered before fitting):** `v2_pw1_fix` (prior start + AP stopping) and `v2_pw1_wd` (+ weight decay ÷ 20).

### (c) Default LightGBM: overfits noisy positives

- AUC 0.79 and AP 0.0065. One winter is fine (0.037) and four are near zero (0.005).
- It does worst on slow-fall onsets: POD 0.02 against 0.12 for fast-fall.
- Its probabilities are the worst calibrated: Brier skill −0.085 at 180 min.
- Twenty-row leaves memorize individual noisy positives. Shallow trees with 1,000-row leaves (`lgbm_tuned`) take AP from 0.0065 to 0.042. **That failure is fixed.** The default model was a strawman comparison, as the methods review warned.

### (d) The physics model gains nothing from 60 to 180 min

| | AP 30 / 60 / 120 / 180 | Spearman(p60, p180) | AP of the 60→180 increment (rows with no onset by 60) | same rows, ranked by p60 alone |
|---|---|---|---|---|
| v1 | 0.012 / 0.038 / 0.042 / 0.038 | **0.984** | 0.016 | 0.014 |
| tuned LightGBM | 0.023 / 0.042 / 0.051 / 0.053 | 0.806 | 0.020 | 0.014 |
| monotone LightGBM | 0.019 / 0.041 / 0.063 / 0.051 | 0.815 | 0.020 | 0.012 |

- **v1 ranks the 180-min window almost exactly as the 60-min window** (rank correlation 0.984). For onsets 1–3 h ahead, it adds little beyond its 60-min ranking (0.016 vs 0.014). LightGBM adds more (0.020).
- This matches the model's structure: the ingredient term is the same for every horizon, and only the small trigger heads differ. The per-segment counts are right (466 predicted vs 462 observed onsets in 60–180 min), so the model has the right *amount* of later risk but not the right *ordering*.
- **Fix (round 2):** `v2_seg` gives each horizon segment its own positive scale on the ingredient term. The registered mechanism check is that Spearman(p60, p180) must fall.

### (e) Calibration: v1's top forecasts are overconfident at 180 min

| 180 min reliability | forecast 0.1–0.3 | forecast 0.3–1 | Brier skill | CORP miscalibration / discrimination |
|---|---|---|---|---|
| v1 | mean 0.166 → observed 0.077 | mean 0.579 → observed 0.178 | **−0.011** | 8.4e-6 / 5.8e-6 |
| tuned LightGBM | 0.159 → 0.105 | 0.377 → 0.230 | +0.025 | 2.2e-6 / 8.1e-6 |

- v1 has a calibration slope of 1.02 and observed/forecast 1.00 overall. Its miscalibration is all in the **top tail**: when it is confident, it is about three times too confident.
- At 180 min its miscalibration term is larger than its discrimination term, which makes the Brier skill negative even though it ranks 159× better than chance.
- Probable cause: P = 1 − exp(−cumulative hazard) saturates toward 1 when the log hazard is large. The logit-linear Platt map cannot bend that tail back.
- **Fix to test (section 8, from cached predictions):** Platt on the log cumulative hazard, beta calibration, and no running maximum across horizons.

## 3. What is *not* the problem

- **Label noise doesn't explain the false alarms.** At v1's transferred 60-min threshold:
  - only 3 % of false-alarm weight falls on a non-strict visibility drop (lake-effect, synoptic or other event);
  - only 4 % falls within 2 h before a real onset.

  Most false alarms are real misfires. They come in bursts: **55 % fall on just 5 days** (34 days in all). That points to whole-storm regimes the model scores too high, which day-level or regime features could address later.
- **Physics constraints don't cost ranking.** Monotone LightGBM (0.041) is within noise of unconstrained LightGBM (0.042) at 60 min. The physics directions are not what holds v1 back.
- **The high-confidence label behaves like the full label.** On fast-fall onsets, v1's AP lift is 661× (full label 524×) and tuned LightGBM's is 829×. Every model ranks the cleaner events better, and the model order stays the same.

## 4. Where the physics model is better

- **Steadier between winters.** v1's per-winter AP at 60 min ranges 0.039–0.068 (sd 0.011). Tuned LightGBM ranges 0.031–0.093 (sd 0.027), and monotone LightGBM 0.022–0.085 (sd 0.028). LightGBM's higher pooled AP comes from two strong winters (2021–22 and 2023–24). At 60 min, v1 beats it in three of five winters (2020–21, 2022–23, 2024–25). At 180 min, it wins only 2020–21.
- **Lead time:** at 180 min, about a third of onsets are flagged at the transferred threshold by every model (v1 0.32, tuned LightGBM 0.31, monotone 0.34), with a median lead of about 1 h. The SSP flags 26 % with a median lead of 2 h, but at 4× the false alarms.

## 5. Results of the section 8 checks (cached predictions, no refits)

`results/diagnostics/calibration_blend.json`, script `D:\claude\scratch\run_calibration_blend.py` (code `9ebc752`).

**Calibration of v1.** Each calibrator is fitted on each fold's validation winter.

| Calibrator | AP 60 | AP 180 | Log loss 60 | Log loss 180 | Brier skill 60 | Brier skill 180 | observed / forecast when forecast ≥ 0.1 (60 / 180) |
|---|---|---|---|---|---|---|---|
| (a) Platt on logit p (current) | 0.0381 | 0.0382 | 0.000475 | 0.001498 | +0.011 | **−0.011** | 0.60 / 0.37 |
| (b) same, no running maximum | 0.0381 | 0.0382 | 0.000475 | 0.001498 | +0.011 | −0.011 | 0.60 / 0.37 |
| (c) Platt on log cumulative hazard | **0.0390** | 0.0378 | 0.000472 | 0.001452 | +0.019 | **+0.017** | 0.76 / 0.57 |
| (d) beta calibration | 0.0344 | 0.0354 | 0.000472 | 0.001447 | +0.018 | +0.019 | 1.63 / 0.94 |

- **The running maximum is not the problem:** (b) is identical to (a).
- **Both (c) and (d) pass the registered rule.** Log loss falls at 60 and 180 min, and AP at 60 min falls by less than the margin m = 0.005.
  - (c) turns v1's 180-min Brier skill from −0.011 to +0.017 and keeps the ranking: the map is strictly increasing, and AP at 60 min even rises slightly because the folds combine better.
  - (d) fits the overall level slightly better, but lowers AP (0.038 → 0.034). Its map can bend non-monotonically, so it changes the ranking. It also now *under*-forecasts the top bin at 60 min (1.63).
- **Recommendation:** (c), the calibration that matches a hazard model's own form. The rule did not say how to choose between two passing variants. This choice rests on keeping the ranking, the same reason Platt replaced isotonic in the 2026-11-27 audit.
- **Limits:** this affects only a later shadow model. The frozen model's calibrator stays as it is (protocol section 8). Even with (c), forecasts ≥ 0.1 verify at 0.57–0.76 of their stated value, so the top tail is still somewhat overconfident.
- For tuned LightGBM the calibrators make little difference (Brier skill 0.025 for all four at 180 min). Its probabilities were not saturated in the first place.

**Blend of v1 and monotone LightGBM** (equal weights, nothing tuned; 2,000 day resamples):

| | AP v1 | AP blend | blend − v1 (95 % CI) | folds won | Brier skill | per-winter AP |
|---|---|---|---|---|---|---|
| 60 min | 0.0381 | 0.0423 | +0.004 (−0.003 to +0.012) | 3 / 5 | +0.022 | 0.065 / 0.080 / 0.036 / 0.053 / 0.053 |
| 180 min | 0.0382 | 0.0472 | **+0.009 (+0.002 to +0.018)** | 4 / 5 | +0.018 | 0.040 / 0.077 / 0.036 / 0.059 / 0.048 |

- **60 min (primary):** non-inferior to v1 (lower bound −0.003 > −m), with no detectable gain.
- **180 min:** better than v1 (CI above 0 and 4 of 5 folds).
- Under protocol section 4 a shadow model must be better at 60 min, so the blend is **not** shadow-eligible.
- It does combine the two strengths. Its worst winter (0.036) is close to v1's and above both LightGBMs', and its mean is higher than either member's.

## 6. Fixes registered (protocol sections 7–8) and their status

| Failure | Fix | Status |
|---|---|---|
| Threshold transfer (G2) | Bias-k operating point instead of max CSI | Shown above. Already pre-registered as operating point (b) for the holdout and live season |
| Default LightGBM | Regularized `lgbm_tuned` | Done: AP 0.0065 → 0.042 |
| pos_weight 1 | `v2_pw1_fix`, `v2_pw1_wd` | Fitting (round 2) |
| Horizon saturation | `v2_seg`, `v2_full` | Fitting (round 2) |
| Start-bias | `v2_prior` | Fitting (round 2) |
| Top-tail overconfidence at 180 min | Calibrator variants (section 8) | **Fixed for a future shadow model:** log-cumulative-hazard Platt gives Brier skill +0.017 at 180 min (was −0.011) with the ranking kept |
| Winter-to-winter volatility of LightGBM | Equal blend of v1 and monotone LightGBM (section 8) | Better than v1 at 180 min, non-inferior at 60 min; not shadow-eligible under the 60-min rule |
