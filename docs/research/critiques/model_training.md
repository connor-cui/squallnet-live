# Model and training choices: an adversarial review

AI-assisted (Claude), 2026-12-02, see `ai_log.md`. Written as a strict ML referee or ISEF judge would read the code. Scope: `src/squallnet/model.py`, `model_v2.py`, `gbm.py`, `challenger.py`, `evaluate.py` (Platt), `features.py` (ingredient timing), `results/challengers/*.json`, `results/diagnostics/*`. Statistics and pre-registration are covered separately in `statistics_preregistration.md`; this file overlaps with it only where a model question needs it.

**Everything here is exploratory and uses development winters (2020–21 to 2024–25).** Holdout files were not opened. One broad directory listing (`ls data/*`) did print the *file names* in `data/holdout_2025_26/`; no file there was read. The snippets below read the frozen network, one development feature file at a time (`features_2024.parquet`) and the cached out-of-fold predictions in `D:\claude\scratch\challenger_cache`. Scripts: `D:\claude\scratch\critique\inspect1.py` to `inspect4.py` and `pooled_vs_fold.py`. Nothing was trained.

## Summary

The likelihood is implemented correctly, and the log-additive "environment × trigger" structure earns its keep: on 2024–25 the frozen model's 60-min AP is 0.052, against 0.0047 from the ingredient term alone and 0.0124 from the trigger term alone. The main problems are in **training** and in **what the structure is fed**, not in the idea:

1. Weight decay is applied to every parameter, intercepts included. That is what broke `pos_weight = 1` (the round-2 data show it), and the protocol's explanation of why is wrong.
2. The ingredients are a single HRRR snapshot at issue + 60 min. No change to the head (including `v2_seg`) can make 180 min rank differently from 60 min. `v2_seg` failed its own registered mechanism check, and nobody has reported that yet.
3. The live-season (and holdout) gradient-boosting comparator is still the strawman default LightGBM.
4. The monotone nets collapse to one to three effective units, and the trigger head is weak at the short horizons where it should dominate.

## Ranked findings

### 1. CRITICAL: L2 weight decay on every parameter, intercepts included, is the real cause of the pos_weight-1 failure, and the round-2 mechanism is mis-stated

**Evidence**
- `model.py:270` passes `weight_decay=1e-4` to `torch.optim.Adam` for all of `m.net.parameters()`. That is coupled L2, the same as adding (1e-4/2)·‖θ‖² to the loss. It covers:
  - the global bias (`:123`);
  - the segment offsets (`:124`);
  - the trigger head's biases (`:118`);
  - the tanh offsets `b1` (`:49`);
  - the *pre-softplus* raw weights `w1`, `w2` (`:48`, `:52`).
- The loss is a weighted **mean** per row (`model.py:155`), so its size is about the event rate. On 2024–25 with the frozen network (`inspect2.py`, `inspect3.py`):

  | | data loss | constant-hazard loss | reducible (skill) part | L2 penalty at v1's ‖θ‖² = 49.8 | penalty ÷ skill |
  |---|---|---|---|---|---|
  | pos_weight 20 | 0.0255 | 0.0426 | 0.0171 | 0.0025 | **0.15** |
  | pos_weight 1 (bias re-levelled) | 0.0021 | 0.0030 | 0.0009 | 0.0025 | **2.7** |

  At pos_weight 1 the penalty is almost three times the whole skill part of the objective. The fit can only win by shrinking parameters.
- **The bias rose; it was not pushed down.** All three saved v1 networks end with bias −2.37, −2.37 and −2.51 after starting at −4 (`inspect1.py`; `models/v1_*`). The real baseline log hazard (median −9.4 per hour) is carried by the monotone nets' negative outputs instead (median g: instability −4.6, RH −2.7). That is what L2 on the intercept does: the network moves the constant into wherever it is cheapest to hold.
- Decay on the *raw* softplus parameters shrinks them toward 0, which is a slope of softplus(0) = 0.69, not a flat curve. The "regularisation" pulls every ingredient curve toward a fixed non-zero steepness, which is not a meaningful prior.
- **Round 2 confirms the cause.**
  - `v2_pw1_fix` (prior start + AP stopping) gave AP 0.0138, identical to `v1_pw1` (0.0138).
  - `v2_pw1_wd` (the same + wd ÷ 20) gave 0.0396, matching v1's 0.0381 and winning 3 of 5 folds (`compare_r2_v2_pw1_fix.json`, `compare_r2_v2_pw1_wd.json`).
  - So the starting bias and the stopping rule explain nothing; weight decay explains all of it.
- **Mis-statement.** `protocol.md:75` says the cause is that "Adam's steps ignore the loss scale". The stationary point of coupled L2 (∇data = −λθ) depends on the loss scale under *any* optimiser, SGD included. The real issue is the penalty-to-loss ratio, made worse by decaying the intercepts. Adam's known L2 quirk (Loshchilov & Hutter: coupled decay is divided by √v) is a different effect.

**Expected effect**
- "pos_weight is needed" (the round-1 reading of `v1_pw1`) is not supported. pos_weight 20 was acting as an inverse regularisation knob.
- v1 itself may be over-regularised at 15 % of the skill term, with its intercept forced into the ingredient curves. That distorts the plotted "learned SSP" curves, which judges will look at.

**Fix**
- Use parameter groups:
  - no decay on `bias`, `seg`, `h[0].bias`, `h[2].bias` or `b1`;
  - for the monotone nets, penalise the *effective* weights `softplus(w)` (or a curve-roughness penalty), not the raw ones;
  - keep a small decay on the trigger weight matrices.
- Express λ relative to the loss: normalise the loss by the positive weight (or multiply λ by the event rate), so one λ means the same thing at any pos_weight.
- AdamW with these groups is fine. AdamW alone (still decaying the biases) is not.
- Correct the protocol §7 wording in a dated note: "the penalty-to-loss ratio and decay on intercepts", not "Adam ignores the loss scale".

**Cheap check (one fold, about 7 minutes per fit)**
- On fold test = 2024, fit three variants:
  - (a) v1 as is;
  - (b) v1 with no decay on biases and offsets;
  - (c) v1 with wd 5e-6 at pos_weight 20.
- Log the bias trajectory per epoch and the validation AP.
- If (b) or (c) matches or beats (a) and the bias stays near the data rate, the diagnosis holds and v1's curves should be re-read.

### 2. MAJOR: the ingredients are a single snapshot at issue + 60 min, so horizon differentiation is impossible by construction, and `v2_seg` failed its registered mechanism check

**Evidence**
- `features.py:183-185` and `:202-207`: every ingredient is taken from the one HRRR forecast hour nearest issue + 60 min. The 120–180-min segment sees the environment valid at +1 h. HRRR hours at +2 and +3 h are loaded (the `idx` window, `:201`) but are used only for the SSP and visibility baselines.
- `model.py:127-136`: the same scalar Σg_i enters all four segments. Only the trigger heads differ, and they are correlated 0.69–0.93 across segments (`inspect1.py`).
- On 2024–25 the 120–180-min trigger head alone has AP 0.0008 at 180 min, about 3× chance (`inspect4.py`). The late-segment timing signal is weak.
- **Mechanism check.** Per-fold Spearman(p60, p180) on cached raw predictions (`pooled_vs_fold.py`):

  | | per-fold Spearman | mean |
  |---|---|---|
  | v1 | 0.993, 0.993, 0.984, 0.989, 0.989 | 0.990 |
  | `v2_seg` | 1.000, 0.994, 0.982, 0.987, 0.994 | 0.992 |
  | `lgbm_tuned` | — | 0.913 |

  Protocol §7 (`protocol.md:76`) registered "Spearman lower than v1's" as the mechanism. It went **up**, and AP at 180 min did not improve (+0.0008, CI −0.0024 to +0.0046). `compare_r2_v2_seg.json` does not contain the Spearman figure, so this failure is not yet recorded anywhere.
- `v2_seg` was always going to fail. A positive scale a_k on the *same* scalar lets later segments lean more or less on one environment score; leaning more on a shared score raises the correlation across horizons.
- **Not independent evidence.** In fold 2020, `v2_seg` and `v2_full` predictions are byte-identical (AP stopping picked the same epoch). They share a fold.

**Expected effect:** this is the largest structural cap on 180-min AP. LightGBM's lead at 180 min (0.053 vs 0.038) comes with Spearman 0.91, not 0.99.

**Fix (keeps the physics)**
- Compute each ingredient at the HRRR hour valid nearest each segment's midpoint (+15, +45, +90, +150 min). Feed segment k its own values through the **same** monotone nets: log h_k = b + c_k + Σ_i g_i(x_{i,k}) + T_k(z).
- This adds no parameters, keeps one curve per ingredient for the poster, and lets "the environment arrives in 2 h" change the ranking.
- It needs a feature rebuild from the stored HRRR points for the development winters (a challenger only; the frozen model is untouched).

**Cheap check before any refit:** on one development winter, compute the 60→180-min increment AP ranked by the SSP at +2–3 h versus the SSP at +1 h. If the later-hour environment ranks later onsets better, the rebuild is worth it.

### 3. MAJOR: the gradient-boosting comparator in the live season and holdout is still the strawman

**Evidence**
- `pipeline.py:265` trains `GBM(seed=seed)`, the default recipe. `models/frozen/gbm.pkl` is the same 706,326-byte file as in the attempt-1 model folder. `live.py:48` and `:305` log `gbm_p_*` from it.
- In development that recipe scores AP 0.0065 at 60 min, about the SSP's level, while `lgbm_tuned` scores 0.042 (`compare_s1_lgbm.json`).
- The live log (`live.py:57-59`) stores probabilities and baseline inputs, **not** the 18 model inputs. A fair tree model cannot be scored on the live season afterwards unless features can be rebuilt from archived inputs (HRRR points are saved at `live.py:331`; METAR archiving was not checked).

**Expected effect:** any live-season "SquallNet beats LightGBM" line would be against a model the project itself has shown to be a strawman. A judge who reads `analysis_dev.md` §2(c) will see that.

**Fix**
- Never headline the live `gbm_p` comparison.
- Train `lgbm_tuned` and `lgbm_mono` on the development winters now, freeze them with hashes, and register them as secondary comparators (the holdout version is in `statistics_preregistration.md` weakness 1).
- For the live season, either confirm that archived HRRR points plus METARs can rebuild the features exactly, or add a **separate** input logger that does not touch the hashed `CODE_FILES` (`live.py:51`).

**Cheap check:** rebuild features for one archived live hour from the saved inputs and compare them with what the live job computed (needs the live job to have logged features at least once, or a dry run).

### 4. MAJOR: the monotone ingredient nets collapse to one to three effective units, which limits saturation and threshold shapes

**Evidence (frozen network, `inspect1.py`)**
- **Instability:** all 8 hidden units are effectively identical (softplus(w1) 0.54–0.55, b1 −0.84 to −0.87, softplus(w2) 0.86–0.88). The curve is a single 7·tanh(0.55z − 0.86).
- Over the data (z from −2.45 to 1.7) the pre-activation spans only −2.2 to 0.08. The learned instability effect is one convex rise of 7.3 log units (a factor of about 1,500) that never saturates within the data.
- RH has two distinct units; wind and wet-bulb about three each. The other saved v1 networks show the same collapse.
- **Causes:**
  - `w2` starts at a common −3 with noise of 0.1 (`model.py:52`), so units receive near-identical gradients;
  - `b1` is drawn from N(0, 0.5) in z units (`:49`), so no unit sits at the data's upper tail;
  - L2 on the raw parameters pulls units toward a common point (finding 1).
- The architecture *can* represent saturation and soft thresholds (a sum of bounded sigmoids). Wet-bulb does saturate at the cold end: 3 % of rows have saturated units, so the SSP's 1 °C gate became a smooth plateau as intended. But with collapsed units, a sharp threshold or a rise-then-plateau within the data is out of reach.

**Expected effect:** modest for AP. Larger for interpretability: the "learned SSP curves" are mostly one sigmoid each, partly shaped by the intercept the decay pushed into them.

**Fix**
- Replace `MonotoneNet` with a monotone I-spline (or piecewise-linear) basis, knots at the 2nd to 98th data quantiles, non-negative coefficients through softplus. It is convex in the coefficients, cannot collapse, places thresholds anywhere in the data, and plots exactly.
- Minimum change: initialise `b1_k = −softplus(w1_k)·q_k` with q_k spread over the data quantiles, and give `w2` a wider spread.

**Cheap check:** plot each learned curve against the binned empirical log onset rate (partial residuals) and against `lgbm_mono`'s partial dependence on the same fold. Where they disagree, the net could not bend.

### 5. MAJOR: the optimisation is very noisy, with about 0.36 positives per batch, and the model is small enough to train deterministically

**Evidence**
- Positives (τ ≤ 180) are 0.07 % of rows (2024–25), so a 512-row batch (`model.py:75`, `:276-281`) holds 0.36 positives on average. About 70 % of steps see none and only push hazards down; the rest get a ×20 spike.
- The batch loss is normalised by that batch's weight sum (`:155`). With non-event-day rows at weight 3.075 and positives at 20, the per-step scale varies.
- Seed-to-seed AP within a fold is as large as most candidate effects: fold 2020 at 60 min is 0.068 (seed 0) vs 0.056 (seed 1) (`compare_s0_seednoise.json`).
- The network has about 633 parameters. A full-batch forward and backward pass over 218k rows takes about 2.5 s on this laptop (`inspect2.py`).

**Expected effect:** single-seed comparisons (all of round 2) cannot resolve ΔAP below about 0.01. Early stopping on a noisy trajectory adds more variance.

**Fix (any one)**
- Full-batch L-BFGS (or Adam with full batches) with explicit regularisation chosen on the validation winter. This is deterministic and removes the batch noise.
- Stratified batches with a fixed number of positives each, reweighted to stay unbiased.
- Batch 4,096 with lr scaled.
- In every case, report seed-averaged (at least 3 seeds) predictions for any candidate that might become a shadow model. `EnsembleModel` already exists (`model.py:215`).

**Cheap check:** three seeds of v1 at batch 512 versus stratified batches on one fold; compare the between-seed sd of validation AP.

### 6. MAJOR: the trigger head is under-used, and it carries no ingredient-dependent gating

**Evidence**
- On 2024–25 the trigger term's sd is 0.74–0.93 log units against 2.9 for the ingredient sum (`inspect1.py`).
- At 30 min, where recent observations should dominate, v1's AP is 0.012 against 0.023 for `lgbm_tuned` (`analysis_dev.md:66`).
- **Head initialisation:** output weights start at std 0.01 (`model.py:121`); 16 tanh units (`:118`) take z-scored, heavy-tailed inputs (visibility in miles, counts, pressure changes), and all their weights are decayed (finding 1).
- **Seg/head redundancy:** `seg` (`:124`) and the head's output bias (`h[2].bias`) are exactly collinear. In all three saved networks they are identical to three decimals (for example −0.738, −0.459, −0.432, −0.268). They receive identical gradients and decay, so the offset is split in half, which also halves its penalty. This is harmless for predictions but non-identifiable.
- **No gating:** log-additivity makes the trigger shift the log hazard by the same amount whatever the environment, and vice versa. The additive AND already works (finding in the summary). The open question is whether "a pressure jump matters more in a primed airmass" adds skill. Monotone LightGBM ≈ unconstrained (0.041 vs 0.042), so the directions are not the gap; interactions might be.

**Fix**
- Drop `h[2].bias` (or `seg`).
- No decay on the output layer.
- Transform heavy-tailed trigger inputs (log visibility, signed log of pressure change, ranks).
- To test gating while keeping monotone physics: log h_k = b_k + a_k(z)·G(x) + T_k(z) with a_k(z) = softplus(small MLP(z)) > 0. Every ingredient stays monotone in its physical direction (a > 0, G monotone). a_k(z) reads as "how much the environment matters given the trigger", and it generalises `v2_seg`, whose a_k is a constant.

**Cheap diagnostic before building it:** refit `lgbm_mono` with LightGBM `interaction_constraints` that put each ingredient in its own group and the trigger features in one group (an additive tree GAM in ingredients). If AP falls to v1's level, interactions are the gap and the gated form is worth building. If it stays near 0.041, the gap is in curve shape, optimisation or the horizon issue (findings 1, 2, 4 and 5). This is one TunedGBM run (minutes per fold).

### 7. MINOR (matters for interpretation): the `v2_prior` start is mis-specified for the pos_weight-20 candidates, and its premise is contradicted

**Evidence**
- `model_v2.py:67-72` computes the prior from `weight` alone, ignoring `pos_weight`. Under the pos_weight-20 likelihood used by `v2_prior`, `v2_seg` and `v2_full`, the constant-hazard optimum is about log(20) higher (≈ −6.6, not −9.6). Those candidates therefore start about 20× too **low**.
- For v1, −4 was about 13× too high against its own weighted objective, not the 270× stated (`protocol.md:73`, `analysis_dev.md:50`).
- Finding 1 shows the bias drifts up toward 0 anyway under L2, so the starting value is largely erased.

**Effect:** the "no detectable difference" for `v2_prior` says almost nothing about initialisation.

**Fix:** compute the prior from the same weights the loss uses (`weight × pos_weight` for τ ≤ 180), and combine it with no decay on the bias. Correct the 270× figure in a dated note.

### 8. MINOR: early stopping uses a distorted criterion, the noisy alternative was chosen, and the stopping epoch is not recorded

**Evidence**
- v1 stops on the pos_weight-weighted validation NLL (`model.py:265`, `:284`). That is not a proper score for the real target and is not the endpoint.
- `v2` adds AP stopping (`model_v2.py:109-112`), but AP on about 40–60 validation onsets is very noisy, so the "best epoch" is partly chosen by chance on the same winter that later fits Platt.
- The tolerance is absolute (1e-5 at `model.py:285`, 1e-6 at `model_v2.py:115`), so its strictness changes with pos_weight.
- `challenger.py:88` passes `log=lambda m: None`. For v2, `m.best_epoch` is set (`model_v2.py:125`) but never saved. Nobody knows whether fits stop at epoch 5 or 180.

**Fix:** stop on the **unweighted** validation NLL (proper, smooth, endpoint-aligned in the limit), or on the log loss after a Platt refit. Use a relative tolerance. Write the best epoch and the final bias into the cache metadata.

**Cheap check:** read the best epochs for the existing folds by refitting one fold with logging on; if any fold stops in the first few epochs, the optimiser problem in finding 5 is acute.

### 9. MINOR: the event term loses precision for small hazards and has zero gradient below 1e-7

**Evidence:** `model.py:154` uses `log1p(-exp(-H).clamp(max=1-1e-7))` in float32 (`inspect2.py`):

| H | value | error | gradient |
|---|---|---|---|
| 1e-6 | −13.802 | 0.013 (exact −13.816) | about 1.3 % off |
| 1e-7 and below | — | — | exactly zero (clamped) |

A positive scored that low can never pull its hazard up. It does not bite for the frozen model (smallest positive segment hazard on 2024–25 is 4e-4), but it can early in training or with low-intercept starts (the 1 % quantile of the segment-0 log hazard is −15.7).

**Fix:** `torch.log(-torch.expm1(-H.clamp_min(1e-12)))`, which is exact to float32 precision with the correct 1/H gradient.

### 10. MINOR: calibration details

- **Platt on logit p is the wrong family for a cloglog model.** logit(1 − e^−H) ≈ log H for small H but ≈ H for large H, so a logit-linear map stretches the top tail exponentially. That is the structural cause of the 180-min overconfidence (`analysis_dev.md` §2(e)), and the log-cumulative-hazard Platt of §8(c) is the right family. Two qualifications for any claim:
  - the overconfident top bin rests on 18 onsets in about 101 station-hours (`panel_dev.json`, v1 180-min reliability), probably a handful of storms;
  - at 180 min, 88 of 662 onsets get p < 0.001, so the bottom of the ranking matters as much as the top tail.
- **Frozen Platt refit on 2023 + 2024** (`models/frozen/meta.json`): 2023 was the early-stopping winter, so raw scores there are slightly optimistic and Platt's slope is pulled toward overconfidence. Including the out-of-sample 2024 dilutes this. It is minor and needs no change to the frozen model, but say so if asked.
- **The running maximum** (`evaluate.py:85`) has no measurable effect: (a) and (b) are identical in `calibration_blend.json`. Sound.

### 11. MINOR: pooled AP is a different estimand from "one model, one season" (adds a number to `statistics_preregistration.md` weakness 5)

Pooled out-of-fold AP is below **every** per-fold AP:

| 60 min | per-fold mean | pooled after validation Platt | pooled after an oracle in-winter Platt |
|---|---|---|---|
| v1 | 0.054 | 0.038 | 0.041 |
| `lgbm_tuned` | 0.058 | 0.042 | 0.047 |

So cross-fold scale mismatch explains only part of the gap; the rest is mixing five different models and five winters' base rates in one ranking. The live season scores one model on one season, so per-fold AP is the closer analogue. The model ordering is the same either way (event-weighted per-fold AP: v1 0.053, `lgbm_tuned` 0.064, `v2_pw1_wd` 0.059).

## The LightGBM comparison: is it fair now?

In development, **mostly yes.** `TunedGBM` (`challenger.py:144-180`) follows LightGBM's own documentation for rare, noisy data. Both sides get the same inputs, folds, validation winter and Platt step. LightGBM's native NaN handling is equivalent to SquallNet's median imputation plus missing flags.

**Residual tilts toward LightGBM**
- It early-stops each horizon on validation AP, the endpoint itself (`:159`, `:173`). v1 stops on a weighted NLL.
- It fits each horizon separately on y_h, so its four models are tuned per target.

**Residual tilts toward SquallNet**
- v1's architecture and hyperparameters were developed while looking at these winters (two G2 attempts). The GBM recipe was fixed a priori with no search.
- The hazard model also uses the exact onset times (τ), which the per-horizon classifiers never see. That is a legitimate structural advantage.
- The frozen live and holdout comparator is the strawman (finding 3). This is the one that matters.

**Not a problem**
- No class weights for the GBM against pos_weight 20 for v1: each recipe uses its own defensible choice, and Platt removes the level.
- `min_child_samples` counts rows, not weight. With weights of 1 to 3.1 this is immaterial.

**Fairest next step:** give v1 the same endpoint-aligned stopping it is compared under, or give both an unweighted-NLL stop, and report a small, equal hyperparameter budget for both, for example 4 configurations each, chosen on the validation winters only.

## Structural changes most likely to raise AP while keeping the physics monotone (in order)

1. **Time-resolved ingredients per segment with shared monotone curves** (finding 2). It targets the 180-min gap directly, adds no parameters, and keeps one curve per ingredient.
2. **Fix the regularisation and the optimiser** (findings 1 and 5): no decay on intercepts, loss-relative λ, deterministic full-batch or stratified training, at least 3 seeds. Cheap. It probably closes part of the gap and makes every later comparison resolvable.
3. **Monotone I-spline ingredient curves** (finding 4). Better shapes, no unit collapse, exact plots.
4. **A stronger and cleaner trigger head** (finding 6): input transforms, no output-layer decay, no redundant offset. Targets the 30-min deficit (0.012 against 0.023).
5. **Monotone-preserving gating** a_k(z)·G(x), *only if* the interaction-constrained GBM diagnostic says interactions are the gap.
6. **Cloglog Platt** for any shadow model (already shown in §8).

Do 1 to 3 as one registered challenger with the round-2 rules, seed-averaged. Many single-seed variants would each be below the noise floor.

## Checked and found sound

**The survival likelihood (`model.py:147-155`)**
- The event term covers (lo, hi], matching y_h = τ ≤ h (`dataset.py:144`).
- τ is always > 0: the next onset strictly after issue (`dataset.py:131`); the minimum on 2024–25 is 8 min. Rows inside events are excluded.
- τ = ∞ is clipped to 1e6 and gives the correct right-censored term −ΣH_k. Onsets after 180 min are correctly treated as survivors of the window.
- P(onset within k) = 1 − exp(−cumulative H) is non-decreasing in horizon by construction.

**pos_weight on τ ≤ 180 rows** (`model.py:265`). It weights each whole row, survival terms of earlier segments included. That is a consistent case-weighted likelihood. With positives at risk at 0.07 % × 20 ≈ 1.4 % of the risk set, its distortion of the hazard shape across segments is about 1 %. Platt removes the level.

**Directions** (`model.py:38`)
- `instability = −dθe/dz` (`features.py:206`), so +1 means "more unstable, more risk". Correct.
- RH +, wind + and wet-bulb − all match the SSP.
- The learned wet-bulb curve plateaus at the cold end, a smooth version of the SSP's 1 °C gate.
- The monotone and unconstrained LightGBM agree within noise (0.041 vs 0.042), so the constraints are not costing ranking.

**The log-additive "environment × trigger" structure.** Ingredients alone give AP 0.0047 and the trigger alone 0.0124; together they give 0.052 at 60 min on 2024–25. The multiplicative AND is where the skill comes from.

**Standardizer** (`model.py:85-100`)
- Ingredients have 0 % missing in the feature rows (2024–25), so their median imputation never acts.
- Trigger columns get missing flags; `wshift_60` is 19.5 % missing, which the flag handles.
- The unweighted mean and sd are only an affine reparameterisation.

**Platt** (`evaluate.py:44-86`): weighted fit, tolerance fixed, and a convergence assertion (mean forecast equals event rate). Strictly increasing per horizon, so per-fold ranking is kept.

**Harness** (`challenger.py`)
- Leave-one-winter-out with the same folds for every candidate; holdout and live winters refused (`_guard`).
- Cache keys include the recipe source, `model_v2.py`, the options and frame hashes. Per-fold APs reproduced exactly from the cache (`pooled_vs_fold.py` matches the JSON per-fold values).
- `v2` early stopping reads only the validation winter.
- `subsample_negative_days` reweights by the realised sampling fraction (`:120-121`).

**Round-2 result reading that is justified:** `v2_pw1_wd` versus `v2_pw1_fix` isolates weight decay as the cause of the pos_weight-1 collapse (0.0396 against 0.0138, same everything else). Only the stated mechanism needs correcting (finding 1). All round-2 numbers are single-seed with 200 resamples and are labelled provisional, correctly.
