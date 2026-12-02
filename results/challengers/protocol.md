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
