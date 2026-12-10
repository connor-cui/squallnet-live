# Campaign plan: break the skill plateau (2026-12-10)

AI-assisted (Claude), 2026-12-10, see `ai_log.md`. This is an experiment plan written by Claude at Connor's instruction (quoted in `campaign_2026-12-10.md`). It is not Connor's research plan, and the conclusions are his to write.

Basis: `docs/research/reports/Breaking the SquallNet skill plateau.md` and the zero-fit diagnostic `results/challengers/diag_v1_60.json`.

## 1. Why the model plateaus (the hypothesis this plan tests)

**H1 (main): an information limit.**
- v1 sees whether conditions favour squalls (HRRR ingredients, METAR tendencies, a fixed upwind cone of stations). It never sees whether a band exists or where it is heading.
- So on a squall-favourable day it ranks all at-risk stations alike. The best achievable AP is then about the share of at-risk stations the band actually hits.
- Evidence so far:
  - eight learning-side changes made no detectable difference;
  - 97.7% of v1's false-alarm weight (at 10 alarms per event) falls on hours with no visibility collapse of any kind in the catalog. These are favourable environments with nothing happening, not near-misses;
  - the label itself requires radar echo near the station at onset, which the model cannot see.

**H1 predicts that observed radar, sampled where the band's own motion will carry it from:**
- (a) raises AP at 30–60 min clearly;
- (b) raises it less at 180 min;
- (c) keeps the gain on the fast-fall subset and on the station-only label (the strict label before the radar rule). Gains that vanish there would mostly be the model learning the label's own radar rule.

## 2. The ideal result

1. **A radar-informed challenger that is "better than v1" at 60 min** under the existing challenger rules (section 4). Its mechanism checks (a)–(c) must pass. It should keep the physics structure: monotone ingredient curves, with radar feeding the trigger.
2. **An explanation of the plateau that judges can check:**
   - the false-alarm breakdown;
   - an oracle ceiling;
   - the before/after radar gain split by lead time and squall type.
3. **A live path.** MRMS posts about 45 s after its timestamp on a public bucket, so the challenger can run live as a separately pre-registered shadow model. The frozen model is never changed. Whether and how it is registered, and whether the holdout run includes it, are Connor's decisions. Both must be settled before the holdout's single scoring run.

## 3. Approaches, in run order

Each approach is committed and pushed (`private`) when its result exists. A failed approach is recorded as failed.

| ID | Approach | Data | Falsifiable check |
|---|---|---|---|
| R0 | Zero-fit diagnostics on v1 (done: `diag_v1_60.json`) | — | — |
| R1 | MRMS radar crops for the 286 sampled development days; radar feature table (`radarfx`) | ~20 GB download, crops kept | Coverage ≥ 95% of issue times; the feature check on a known case (2022-01-15 or the 2022-03-28 known case) shows the band upstream before onset |
| R2 | Radar-only screening: per-feature AP and AP of a tiny LightGBM on radar features alone (no HRRR, no METAR) | R1 | Radar-only AP at 60 min above the SSP's on pooled out-of-fold data. If not, the radar features are broken or uninformative |
| R3 | `lgbm_radar`: tuned LightGBM (same settings as `lgbm_tuned`) on v1 inputs + radar | R1 | Better than `lgbm_tuned` and than v1 at 60 min (section 4); gain larger at 60 than at 180 min |
| R4 | `v1_radar`: the v1 recipe with the radar columns added to the trigger network (ingredients unchanged, still monotone) | R1 | Better than v1 at 60 min; ingredient curves keep their physical direction |
| R5 | `lgbm_mono_radar`: R3 with physics directions on the ingredients | R1 | Non-inferior to R3 (physics costs little) |
| R6 | Label-rule check for the best of R3–R5: score against (i) the fast-fall subset, (ii) the station-only label (radar rule removed) | catalog | Gain over v1 keeps the same sign and at least half its size |
| R7 | Lead-time and squall-type split of the best model's gain (frontal / lake-effect / other, from catalog columns) | — | Report only |
| R8 | Neighbourhood verification (onset at any station within 50 km during the horizon), reported beside point AP for v1 and the best model | — | Report only (evaluation, not a label change) |
| R9 | Built-but-unrun variants that need no new data: leak-free round-3 columns (run sheet steps 1, 7), V6 arrival features + Hawkes layer (steps 2, 10, 11), stacks (step 6). These run in the CPU gaps while R1 downloads | disk | As registered in `results/challengers/protocol.md` sections 9 and `docs/experiments/variants.md` |
| R10 | **Novel: band objects ("ProbSevere for squalls").** Label connected echo objects ≥ 25 dBZ in each crop, match them between frames, and give each station the arrival time, length, intensity trend and elongation of the nearest object heading toward it. The features go into the best model. | R1 | Better than the best of R3–R5 at 60 min |
| R11 | Blend of the best radar model and v1 (equal weight, nothing tuned) | — | As section 8 of the challenger protocol |

**Not planned:** lightning, satellite, graph networks, deep radar nowcasters, and more tuning or ensembles of the same inputs. The research ranks them low per unit of effort.

## 4. Rules (the existing challenger protocol, unchanged)

- **Folds:** leave-one-winter-out over 2020–21 … 2024–25. The next winter is used for early stopping and Platt calibration (`challenger.fold_plan`). The 2025–26 holdout and the live season are never read.
- **Metrics:** primary is pooled out-of-fold AP at 60 min; key secondary is the same at 180 min. Paired storm-day bootstrap, 2,000 resamples. Margin m = 0.005.
- **"Better":** the CI lies above 0, the candidate wins at least 3 of 5 folds, and it passes Holm over the round's family.
- **Registration:** the round-4 family (R3, R4, R5, R10) is written into `results/challengers/protocol.md` as section 10 before any R3–R10 fit. Candidates are not added, dropped or changed after their results are seen. A crashed run is reported as crashed.
- **Status of these results:** every winter here has been looked at, so results are exploratory development evidence, not confirmation.

## 5. Budget and order

- **R1 download and crops:** about 6 h with 2 worker processes; it runs in the background.
- **While it runs:**
  - R9's cheap steps;
  - the radar feature builder and the R10 object code, tested on made-up inputs.
- **Then:**
  - R1 features take about 1–3 h;
  - R2 takes minutes;
  - R3 and R5 take about 1–2 h each with 3 seeds;
  - R4 takes about 15 fits × 7 min;
  - then R6–R8 and R10–R11.
- **Resuming:** after any crash, resume from `campaign_2026-12-10.md`. Every downloader and builder is resumable.

## 6. Stop rules

- If R2 shows radar-only AP at or below the SSP's, stop the radar track. Debug alignment (time, position, sign of motion) on one known case before anything else.
- If R3 is not better than v1, R4 and R5 still run (they are registered), and R10 runs as the last radar attempt. After that, the honest result is "observed radar does not break the plateau at point scale", and R8's neighbourhood scores are the main finding.

## 7. Refinements before running (2026-12-10, after reading the code)

- **Joining radar features.** They are joined like the V6 columns. `radarfx.build_winter` writes `data/processed/radar_features_<winter>.parquet` with the same rows as `features_<winter>` and a version stamp; `join_radar` checks both. `challenger._frame_sha` adds the radar columns and version to the cache key for recipes that read them, so no cached prediction is reused across radar versions.
- **R4.** This is the frozen v1 recipe with `ModelConfig.trigger = TRIGGER + radar columns`. Nothing else changes: ingredients, monotone curves, pos_weight and early stopping are the same. R3 and R5 are `TunedGBM` with the radar columns appended (R5 with `monotone=True`).
- **Missing radar.** If a frame is missing, the row's radar columns are NaN (LightGBM handles that natively; the v1 trigger uses its existing NaN handling). Motion-dependent columns are NaN when the motion check fails; `radar_motion_ok` and `radar_eta_min` (180 + 60 = "nothing arriving") carry that information.
- **Timing check before any fit.** Every frame used for issue time t is stamped at or before t − 2 min, checked from `index.csv`. The motion frame is about 20 min earlier.
- **CPU.** While the three download processes run, at most one other CPU job runs at a time.
- **R7 split, fixed before any radar result.** Strict events are by definition not synoptic, and only 5% have lake-wind. So the type split is the catalog's signal count: three signals (temperature drop, gust rise and pressure jump; the classic frontal squall) against two.
- **Smoke test of the R6–R8 scorer** on cached v1 and `lgbm_tuned` (`radar_alt_targets_smoke_v1_tuned.json`). Strict 60 min reproduces v1's known AP of 0.0379.
  - At 180 min, `lgbm_tuned` is above v1 on every target, by +0.015 to +0.022 AP.
  - At 60 min, no target separates them, the 50 km neighbourhood included: v1 0.048 vs 0.049, against 0.038 on the strict point target.
  - So a neighbourhood target alone adds only about 0.01 AP at 60 min. Location tolerance is not the main limit at 50 km, which is consistent with H1: the model does not know which squall-favourable hours actually hold a band.
