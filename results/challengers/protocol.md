# Challenger models: development protocol (pre-registered 2026-12-02)

AI-assisted (Claude), 2026-12-02, see `ai_log.md`. Connor asked for overnight method research and improvements ("decide and proceed"). Written and committed **before any challenger is fitted on real data**. The only real-data fits before this commit are the frozen v1 recipe and the original LightGBM (the reference run, `compare_reference.json`), which are not challengers.

Method choices come from `docs/research/reports/SquallNet challenger methods review.md`.

## 1. What this is and is not

- **Retrospective development work.** The frozen live model (`models/frozen`, tag `model-v1-frozen`) and its live season are not changed. The 2025–26 holdout is scored once with the frozen model, as pre-registered in `results/stage2_revision_protocol.md`. `challenger.py` refuses to read the holdout and live winters.
- A challenger that does well here is at most a **candidate shadow model**. It would need its own pre-registration (recorded before it writes any live row) and is reported separately from the frozen model, never in place of it.
- Every winter used here (2020–21 to 2024–25) has already been looked at. Results here are **exploratory**: they guide which challenger to pre-register for the live season. They are not confirmatory evidence.

## 2. Design (fixed)

- **Folds:** leave-one-winter-out over 2020–21 … 2024–25 (`challenger.fold_plan`). For held-out winter V, the next winter (the previous one for 2024–25) is the validation winter, used for early stopping and Platt calibration. The other three winters train.
- **Rows:** those where every baseline exists (as in `freeze_basis`). Day-sample weights are applied.
- **Primary endpoint:** pooled out-of-fold average precision at **60 min**, computed after each fold's Platt calibration. **Key secondary:** the same at 180 min.
- **Uncertainty:** paired storm-day bootstrap (`evaluate.day_bootstrap`, event/non-event day strata), **2,000 resamples**, seed 0, the same resamples for every method.
- **Per-fold AP** (raw scores) and the number of folds won are reported alongside.

## 3. Candidates (fixed list, in run order)

| Name | What changes from the frozen recipe | Question it answers |
|---|---|---|
| `v1@2` | Seeds 0 and 1 averaged; seed 1 alone is also reported | **Experiment 0:** how big is seed noise? |
| `lgbm_tuned` | Fair LightGBM: shallow, large leaves, path smoothing, no class reweighting, early stopping on AP | Is the unconstrained comparison a strawman? |
| `lgbm_mono` | `lgbm_tuned` + physics monotone constraints on the four ingredients | Does monotonicity alone explain the gap? |
| `v1_pw1` | pos_weight 1 (plain survival likelihood) | Is the up-weighting needed? |
| `v1_negbag5` | 5 members, each on all event days + a different 30 % of non-event days (reweighted) | Does bagging over days steady the ranking? |
| `v1@5` | Seeds 0–4 averaged | Does a seed ensemble help? (Run only if time allows.) |

No candidate is added, dropped or changed after its results are seen. A candidate that crashes is reported as crashed.

## 4. Decision rules (fixed)

Let ΔAP = AP(candidate) − AP(v1), pooled at 60 min.

- **Seed-noise margin m:** m = max(0.005, |AP(v1 seed 1) − AP(v1 seed 0)|), from experiment 0.
- **"Better than v1":** the paired 95 % CI of ΔAP lies entirely above 0 **and** the candidate wins at least 3 of 5 folds. Holm correction over the candidates in section 3 (family-wise 5 %), applied to bootstrap p-values (the share of resamples with ΔAP ≤ 0, doubled).
- **"Non-inferior to v1":** the lower 95 % bound of ΔAP is above −m.
- **"Worse":** the upper bound is below 0.
- Otherwise **"no detectable difference"**. That is the expected outcome for most variants, given the power (one winter's paired AP interval against the SSP was about 0.09 wide).
- **LightGBM ladder:** the physics model "costs little accuracy" if v1 is non-inferior to `lgbm_tuned` (same margin m). If `lgbm_tuned` is better than v1 by the rule above, that is reported prominently.
- **Shadow-model choice:** only a candidate that is "better than v1" at 60 min *and* not "worse" at 180 min may be proposed as a live shadow model. Among several, the simplest wins (fewest members, then fewest inputs). The proposal is Connor's decision.

## 5. Also reported (no decisions hang on these)

- Brier score and reliability per candidate after Platt.
- AP against the SSP and three HRRR VIS variants, as context.
- The share of onsets where the SSP is exactly 0 (SSP ties).

## 6. Amendment before any challenger fit (2026-12-02, after an independent code audit)

An independent AI audit of commit `2385a7c` found no leakage, but found that the code did not yet enforce sections 3-4 exactly. These fixes were made before any challenger was fitted. The reference run that had started was stopped, and its cached fits were set aside unused.

- **Cache provenance.** A cached prediction is reused only if the recipe source, the code it calls, config overrides, the fold winters, the seed and a hash of the exact feature frames all match. Cached rows carry station and issue time and are checked against the frame on load. Test-only fitting functions never touch the cache.
- **Fixed family.** The Holm family is the section 3 list (`v1@2`, `lgbm_tuned`, `lgbm_mono`, `v1_pw1`, `v1_negbag5`, `v1@5`), hard-coded. A member that was not run or crashed stays in the family with p = 1. `v1#1` (seed 1 alone) only sets the margin m. `lgbm_default` is context and has no verdict.
- **Decision run.** Only the final run over the whole family (`compare_all.json`, `decision_run: true`, 2,000 resamples) gives the protocol verdicts. Per-stage runs use 200 resamples and are labelled provisional. Without `v1#1`, no margin and no non-inferiority verdict is given.
- **Verdicts at 60 and 180 min**, with this precedence: not run > invalid (NaN) > worse > better > "CI above 0, not confirmed (folds won or Holm)" > non-inferior > no detectable difference. The LightGBM ladder is a separate field (upper CI of AP(lgbm_tuned) − AP(v1) below m). Shadow eligibility (better at 60 min, not worse at 180 min, simplest first) is computed. Proposing a shadow model stays Connor's decision.
- **Bootstrap.** An exact fast implementation (`challenger.FastAPBootstrap`), equal to `evaluate.average_precision` on every resample. It uses its own random stream: distributionally the same as `day_bootstrap`, but not resample-for-resample identical.
- **Negative-day subsample** weights divide by the realised sampling fraction k/n instead of the nominal 0.3.

## 7. Round 2: fixes for the failures (registered 2026-12-02, before any round-2 fit)

AI-assisted (Claude), 2026-12-02, see `ai_log.md`. Connor asked to diagnose the methods that failed and fix them. This section is written after the provisional round-1 stages (s0–s3) were seen and before any round-2 candidate is fitted. Round 2 is therefore a second exploratory round. It never replaces round 1's results or the frozen model.

**Changes to the plan above.** `v1@5` was stopped after 3 of its 15 extra fits. Another project's jobs started sharing the CPU at 06:43, and single fits went from about 7 to 80–120 minutes. Section 3 allowed this ("run only if time allows"). Its fits are kept in the cache. In the round-1 decision run, `v1@5` counts as "not run" with p = 1, as section 6 says.

**Diagnosed failures and the fix for each** (`src/squallnet/model_v2.py`; `model.py` and the frozen model are unchanged):

| Candidate | Change from v1 | Failure it addresses | Falsifiable check (development winters, leave-one-winter-out) |
|---|---|---|---|
| `v2_prior` | Network bias starts at the training onset rate (log hazard ≈ −9.6 per hour, computed per fold) instead of −4 | Training starts about 270× too high and spends its early epochs pushing everything down | Non-inferior to v1 at 60 min (margin m). If not, the start is not the problem |
| `v2_pw1_fix` | `v2_prior` + pos_weight 1 + early stopping on validation AP | `v1_pw1` ranked far worse (AP 0.014 vs 0.038). Hypothesis: optimization starvation, not a need for weighting | Better than `v1_pw1` **and** non-inferior to v1 at 60 min. If it stays far below v1, the weighting itself is needed |
| `v2_pw1_wd` | `v2_pw1_fix` + weight decay 5e-6 (1e-4 / 20) | Adam's steps ignore the loss scale, so at pos_weight 1 the same weight decay is about 20× stronger relative to the data term (added after the methods report, still before any round-2 fit) | Better than `v2_pw1_fix` would show the weight decay was the cause. Non-inferior to v1 means the pos_weight-1 failure is fully explained |
| `v2_seg` | `v2_prior` + one positive scale per horizon segment on the ingredient sum | v1 gains nothing from 60 to 180 min, because every horizon uses the same ingredient score | AP at 180 min better than v1 **and** Spearman(p60, p180) lower than v1's (the mechanism). Physical directions are kept |
| `v2_full` | `v2_prior` + `seg_scale` + AP early stopping | All three together | The same rules as section 4 against v1 |

- **Rules:** as in sections 2, 4 and 6. Reference v1 (seed 0). Margin m from experiment 0. Pooled AP at 60 min is primary and at 180 min key secondary, with 2,000 day resamples. The Holm family for round 2 is these five candidates, separate from round 1's.
- **Diagnostics for every candidate:** the panel in `src/squallnet/diagnostics.py` (`results/diagnostics/`), computed in the same way for round 1 and round 2.
- **Threshold transfer** (the G2 failure) is an evaluation problem, not a model one. The panel reports CSI and SEDI on each winter at thresholds set on the other four winters (max CSI, and frequency bias 1, 3 and 5). No threshold rule is chosen for the frozen model; its rules stay those of `results/stage2_revision_protocol.md`.
- **Shadow model:** a round-2 candidate that is "better than v1" can only be proposed for the live season through its own pre-registration, which is Connor's decision.

## 8. Calibration variants and a blend (registered 2026-12-02, before they were computed)

AI-assisted (Claude), 2026-12-02, see `ai_log.md`. The diagnostic panel (`results/diagnostics/panel_dev.json`) found the following:
- v1's ranking holds at 180 min, but its top forecasts are overconfident there. Forecasts of 0.3–1 (mean 0.58) verify at 0.18, and Brier skill is −0.011 although the calibration slope is 1.02.
- v1 varies less between winters than tuned LightGBM (per-winter AP sd 0.011 vs 0.027 at 60 min).

Both can be checked from the cached round-1 predictions, with no new fits.

- **Calibrators.** Each is fitted on each fold's validation winter and applied to its test winter, for v1 and `lgbm_tuned`:
  - (a) Platt on logit p with the running maximum across horizons (current);
  - (b) the same without the running maximum;
  - (c) Platt on the log cumulative hazard, log(−log(1 − p)) (complementary log-log link, natural for a hazard model);
  - (d) beta calibration (Kull et al. 2017: logistic on ln p and −ln(1 − p), 3 parameters).

  Reported per calibrator: pooled Brier skill, CORP miscalibration, log-loss skill, observed/forecast ratio for forecasts ≥ 0.1, and pooled AP at 60 and 180 min. **Rule:** a variant is preferred over (a) if it lowers pooled log loss at both 60 and 180 min for v1, and pooled AP at 60 min does not fall by more than the seed-noise margin m. The frozen model's calibrator is not changed. A preferred variant would apply only to a later shadow model.
- **Blend.** `blend_v1_lgbm_mono` is the equal-weight mean of the two calibrated (a) probabilities in each fold. No weight is tuned. It is chosen to keep monotone physics directions in both members. It is evaluated like a section 3 candidate against v1 (paired AP at 60 and 180 min, 2,000 day resamples, folds won). It forms its own one-member family, so there is no Holm correction.

## 9. Round 3: more inputs and research-backed models (registered 2026-12-02, before any round-3 fit)

AI-assisted (Claude), 2026-12-02, see `ai_log.md`. Connor asked to make the detector less weak, using methods found by deep research (`docs/research/reports/ML methods for squall weak spots.md`). This section was written after round 2's decision run (`compare_round2.json`: no round-2 fix was better than v1) and before any round-3 fit. Round 3 is exploratory development work, like rounds 1–2. The frozen model and the holdout are untouched.

**New inputs** (`src/squallnet/features_x.py`). They come from files already on disk and use only values known at issue time:
- lead-matched HRRR forecast hours f02, f03 and f04 from the usable cycle: the SSP ingredients, SSP, reflectivity, snow flag, visibility, gust and rain rate, at the point and within 25 km;
- the unused HRRR columns already in the frames;
- storm-regime context from all stations at the same issue time, domain-wide and within 250 km.

Check before fitting: the f02 ingredients reproduce the existing ingredient columns exactly (max difference 0).

| Candidate | What it is | Falsifiable mechanism check (development winters, leave-one-winter-out) |
|---|---|---|
| `lgbm_x` | Tuned LightGBM (same settings as `lgbm_tuned`) on all extended inputs | Pooled AP at 60 min above `lgbm_tuned`'s. The share of false-alarm weight on the 5 worst days (diagnostic panel, transferred max-CSI threshold) is lower than `lgbm_tuned`'s |
| `lgbm_mono_x` | Same, with physics directions on every ingredient column (all leads) | As `lgbm_x`, against `lgbm_mono` |
| `lgbm_add_x` | Diagnostic only, not in the family: `lgbm_mono_x` with no interactions allowed | AP(`lgbm_mono_x`) − AP(`lgbm_add_x`) measures what interactions add. An additive physics model is justified if it is ≤ m |
| `lgbm_aux_x` | Two-stage: a LightGBM on ANY catalogued visibility collapse (strict or not, cross-fitted by winter inside the training winters) gives the starting log-odds (`init_score`) for the squall model; monotone | AP at 60 min above `lgbm_mono_x`'s |
| `v3@3` | Physics hazard: each segment's ingredients from the HRRR hour valid in it, through one monotone curve per ingredient; positive per-ingredient-per-segment scales shrunk toward a shared scale; curves with spread starting knots; trigger network with the context inputs; per-segment intercepts at the observed base hazard; pos_weight 1; decoupled weight decay on trigger weights only; stopping on the unweighted validation loss; 3 seeds averaged | Spearman(p60, p180) ≤ 0.95 (v1: 0.984). AP at 180 min above v1's |

- **Rules:** as sections 2, 4 and 6. Reference v1 (seed 0), margin m from experiment 0 (0.005), 2,000 day resamples for the decision run, verdicts at 60 and 180 min.
- **Holm family:** `lgbm_x`, `lgbm_mono_x`, `lgbm_aux_x`, `v3@3`.
- **Also reported (no verdict):** each candidate against `lgbm_tuned`; the per-winter mean AP next to the pooled AP; the full diagnostic panel.
- **Blend:** the equal-weight blend of `v3@3` and `lgbm_mono_x` (calibrated probabilities, nothing tuned) is computed afterwards, like section 8, as its own one-member family.
- **Not run in round 3, from the research:**
  - travel-time upstream features and a Hawkes term (they need new code for flow-aligned station selection);
  - I-spline curves and the 2-D lattice (only if `lgbm_add_x` shows interactions matter);
  - TabPFN (GPU), ranking losses, graph networks and sequence encoders (rejected).
- **Shadow model:** a round-3 candidate that is "better than v1" can only become a live shadow model through its own pre-registration, which is Connor's decision. The live job does not compute the extended inputs yet.

## 10. Round 4: observed radar (registered 2026-12-10, before any round-4 fit)

AI-assisted (Claude), 2026-12-10, see `ai_log.md`. Connor told Claude to research the plateau and try new approaches without asking ("don't ask me for permission … just do the best course of action"). Basis: `docs/research/reports/Breaking the SquallNet skill plateau.md` and `docs/experiments/campaign_plan.md`. Written before any radar feature table exists and before any round-4 fit. Like rounds 1–3, this round is exploratory. The frozen model and the holdout are untouched.

- **New inputs:** MRMS MergedReflectivityQCComposite frames stamped ≥ 2 min before the issue time and about 20 min earlier (`mrms.py`), turned into `radarfx.COLUMNS`:
  - station echo coverage and rings;
  - motion of the radar pattern;
  - upstream echo along that motion at 15–180 min;
  - arrival time;
  - an upstream sector.
- **Candidates:**

| Candidate | What it is | Falsifiable mechanism check |
|---|---|---|
| `lgbm_radar` | `TunedGBM` on v1 inputs + radar columns | Gain over v1 larger at 60 than at 180 min |
| `v1_radar` | Frozen v1 recipe; trigger inputs = v1 trigger + radar columns | Ingredient curves keep their physical directions |
| `lgbm_mono_radar` | `lgbm_radar` with physics directions on the ingredients | Non-inferior to `lgbm_radar` (margin m) |
| `lgbm_radar_obj` | `lgbm_radar` + band-object columns (campaign R10) | Better than `lgbm_radar` at 60 min |

- **Rules:** as sections 2, 4 and 6: reference v1 (seed 0), m = 0.005, 2,000 day resamples, verdicts at 60 and 180 min, seeds 0, 1, 2.
- **Holm family:** `lgbm_radar`, `v1_radar`, `lgbm_mono_radar`, `lgbm_radar_obj`. If `lgbm_radar_obj` is not built, it stays in the family with p = 1.
- **Also reported (no verdict):**
  - each candidate against `lgbm_tuned`;
  - radar-only screening (R2);
  - the label-rule check (R6): the same comparison against the fast-fall subset and against the station-only label (`catalog_station.parquet`, before the radar rule);
  - the gain split by squall type (R7);
  - neighbourhood AP within 50 km (R8).
- **Shadow model:** a round-4 candidate that is "better than v1" can only become a live shadow model through its own pre-registration, which is Connor's decision.
