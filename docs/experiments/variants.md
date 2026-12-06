AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Experiment register: variants built side by side

Connor asked (2026-12-06) that where the best option was unclear, both be built and committed, with a note on how each can be tested. Each entry below says what the variants are, why both are feasible, and the exact command that tests them. Nothing here touches the frozen live model, its calibrator, the frozen label or the sealed 2025–26 holdout. Every entry is a retrospective result on development winters (2020–2024). Under the authorship rules, Connor runs every command that trains a model or produces a reported number; Claude wrote the code and the tests on made-up inputs only.

Source of the plan: `docs/research/reports/SquallNet method combinations and new methods.md` (round 2) and `docs/research/reports/SquallNet audit and literature review.md` (round 1).

---

## V1. Regime features: rebuild only the removed rows, or rebuild every row (step 0)

- **Problem fixed:** the round-3 regime columns were averaged over rows already filtered by `in_event` and `label_ok` (`src/squallnet/pipeline.py:240`), so they used information from after the issue time. Module: `src/squallnet/features_xn.py`. Test: `tests/test_features_xn.py`. That test also shows the old columns change when only the catalog changes.
- **Variant A, fast:** reuse rows already in `features_<winter>.parquet` and rebuild only the rows the filter removed.
- **Variant B, full:** rebuild every station × issue row with `features.build_row`.
- **Why both are feasible:** they must give identical columns. The test checks this on made-up data. B is the independent check of A on real data and costs about one `build-features` run per winter. A costs a small fraction of that.
- **Test (Connor):**
  ```powershell
  Set-Location "D:\Connor's_Drive\squallnet-live"; $env:PYTHONPATH = "src"; $py = "D:\claude\venvs\squallnet\Scripts\python.exe"
  ```
  ```powershell
  foreach ($w in 2020..2024) { & $py -m squallnet.cli features-xn --winter $w }
  ```
  ```powershell
  foreach ($w in 2020..2024) { & $py -m squallnet.cli features-xn --winter $w --compare }
  ```
  For the full-rebuild check on one winter, rename the fast file first (for example `features_xn_2021.parquet` to `features_xn_2021_fast.parquet`), then run `features-xn --winter 2021 --full` and compare the two files column by column.
- **Then rerun round 3 on the corrected columns with seeds.** The cache key now includes the regime version, so nothing from the old run is reused:
  ```powershell
  & $py -m squallnet.cli challenger-compare --names "lgbm_x,lgbm_mono_x,lgbm_add_x,lgbm_aux_x,lgbm_tuned" --extended unfiltered --seeds 0,1,2 --n-boot 2000 --tag round3_unfiltered_s3
  ```
- **Old result kept for comparison:** `results/challengers/compare_round3.json` is the 2026-12-04 run on the leaky columns. Claude made that run, so it is exploratory and possibly optimistic, and must not be cited as a result.

---

## V2. Paired comparison: day-block bootstrap, or day-swap permutation test (audit item 9)

- **Module:** `src/squallnet/devstats.py`. **Tests:** `tests/test_devstats.py`.
- **Variant A, paired day-block bootstrap:** gives percentile and BCa intervals. This is what the project already uses; BCa is new.
- **Variant B, day-swap permutation test:** a different null model (the two forecasts are exchangeable within each day).
- **Why both are feasible:** both run in minutes on cached predictions. They answer slightly different questions: A gives an interval for the size of the gain, B a test of whether the two models are exchangeable. When they disagree, that disagreement is itself worth reporting. The Brier difference also gets a Diebold–Mariano test with a Newey–West (HAC) variance, because consecutive storm days are not independent.
- **Test (Connor):**
  ```powershell
  & $py -m squallnet.cli dev-pair --a v1 --b lgbm_tuned --horizon 60
  ```
  ```powershell
  & $py -m squallnet.cli dev-ledger
  ```
  ```powershell
  & $py -m squallnet.cli dev-power --a v1 --b ssp --horizon 60 --event-days 17,34,51,85
  ```
  `dev-power` also runs a null version: it swaps the two models at random within each day. That version's rejection rate should come out near 0.05; if it doesn't, the test itself is miscalibrated.

---

## V3. Physics-offset LightGBM: fixed SSP prior offset, or cross-fitted v1 offset (plan step 3)

- **Module:** `src/squallnet/hybrid.py` (`PhysicsOffsetGBM`). **Tests:** `tests/test_hybrid.py`. **Candidates:** `hyb_offset_ssp`, `hyb_offset_v1` in `src/squallnet/challenger.py`.
- **Shared idea:** LightGBM starts from a physics forecast's log-odds (`init_score`) and learns only a correction from the trigger inputs. It never sees the four SSP ingredients, so the physics part keeps them. At this base rate `exp(correction)` reads as a hazard ratio on the physics forecast. Base inputs only, so the regime-row leak doesn't apply.
- **Variant A, `ssp` offset:** a fixed prior, logistic in log(1+SSP) and 1{SSP>0}, with slopes ≥ 0. Three parameters per horizon, so no cross-fitting is needed. Minutes per fold.
- **Variant B, `v1` offset:** the frozen recipe's hazard, cross-fitted by winter on training rows (no winter is scored by a v1 trained on it; the test checks this). One v1 fit per training winter plus one, about 2.3 h per seed for five folds.
- **Why both are feasible:** A tests whether the published physics alone is a good enough base for boosting. B tests whether the learned physics is a better base. A runs on the laptop in minutes; B runs overnight or on Colab. The falsifiable check for either: within-day permutation of the trigger inputs should erase the correction's gain (if it doesn't, the gain isn't coming from the triggers).
- **Test (Connor):**
  ```powershell
  & $py -m squallnet.cli challenger-compare --names "hyb_offset_ssp,lgbm_tuned" --extended none --seeds 0,1,2 --n-boot 2000 --tag hyb_offset_ssp_s3
  ```
  ```powershell
  & $py -m squallnet.cli challenger-compare --names "hyb_offset_v1" --extended none --seeds 0,1,2 --n-boot 2000 --tag hyb_offset_v1_s3
  ```

---

## V4. Spline hazard: SSP-factor start, or flat start (plan step 2)

- **Module:** `src/squallnet/splinehazard.py`. **Tests:** `tests/test_splinehazard.py`. **Candidates:** `spline_ssp`, `spline_flat`.
- **Shared idea:** v1's structure, but each ingredient curve is a sum of fixed monotone I-spline basis functions with non-negative weights. That makes the curves monotone by construction, and they can't collapse onto 1–3 saturated tanh units the way v1's nets did.
- **Variant A, `ssp` start:** each curve starts at the log of its own factor in the SSP formula (for example, the RH curve starts at log((RH−60)/15)).
- **Variant B, `flat` start:** curves start flat, as v1 does.
- **Why both are feasible:** both cost about one v1 fit per fold and seed (CPU; overnight for 3 seeds × 5 folds). Comparing them tests physics-guided initialization, which Willard et al. 2022 call under-explored. Mechanism checks that don't need AP: `effective_basis()` above 3 for each curve; across 5 seeds, curve bands at most half as wide as v1's; held-out log-likelihood ≥ v1 in most folds.
- **Test (Connor):**
  ```powershell
  & $py -m squallnet.cli challenger-compare --names "spline_ssp,spline_flat,v1@3" --extended none --seeds 0,1,2 --n-boot 2000 --tag spline_s3
  ```

---

## V5. Stacks from cached predictions: linear pool + Platt, logit pool, or logistic stack; with or without day frailty (plan steps 1 and 8)

- **Module:** `src/squallnet/hybrid.py` (`fit_stack`, `stack_oof`, `day_context`). **Tests:** `tests/test_hybrid.py`. **Command:** `hybrid-stack`.
- **How it works:** for each fold, the stack is fitted on the validation winter's cached raw predictions and applied to the test winter. No model is refitted, so each run takes minutes.
- **Three combiners:**
  - `linear_platt`: the existing blend's recipe, kept as the reference.
  - `logit_pool`: one weight on the two members' logits.
  - `logistic_stack`: non-negative member slopes, and the stack itself calibrates.
- **Frailty on or off:** with `--frailty`, the stack also gets day-context meta-features known at issue time: the share of stations reporting snow with visibility ≤ 1 mi over the previous 6 hours, against the share HRRR expected to snow. These come only from the leak-free regime columns (`--extended unfiltered`), and a test checks they never use the current or later issues.
- **Why all are feasible:** each is a few parameters fitted on a validation winter with 35–61 weighted onsets. That's few enough parameters to avoid overfitting, and they cost minutes. Comparing frailty on and off is the direct test of whether "how the day is going" reduces the storm-day false-alarm cluster: the falsifier is a frailty slope with an interval that includes 0, or no fall in the late-day false-alarm share.
- **Test (Connor), after the members are cached:**
  ```powershell
  foreach ($k in "linear_platt","logit_pool","logistic_stack") { & $py -m squallnet.cli hybrid-stack --names "v1,lgbm_tuned" --kind $k --tag "v1_tuned_$k" }
  ```
  ```powershell
  & $py -m squallnet.cli hybrid-stack --names "v1,lgbm_tuned" --kind logistic_stack --extended unfiltered --frailty --tag v1_tuned_stack_frailty
  ```

---

## V6. New physical evidence: arrival counts as model inputs, or a Hawkes layer; used by LightGBM, or by the spline hazard (plan steps 5–7)

- **Modules:** `src/squallnet/newfeatures.py` (travel-time arrivals, station-network lift, lagged HRRR) and `src/squallnet/hawkes.py`. **Tests:** `tests/test_newfeatures.py` (includes a leakage test that scrambles the future, and a check that the leakage test catches a feature that peeks ahead) and `tests/test_hawkes.py` (recovers a planted excitation and line speed). **Candidates:** `lgbm_new`, `spline_ssp_new`. **Commands:** `features-new`, `hawkes-layer`.
- **Data:** only data already on disk (METAR files and HRRR station points). Values use only data available at the issue time. Upstream sources are METAR/SPECI spells, never catalog onsets.
- **Variant pair A, where the arrival information enters:**
  - **A1, as model inputs:** counts of projected arrivals per forecast segment (`up_tt_n_*`) and the nearest ETA.
  - **A2, as a Hawkes layer:** three parameters (α, line-speed factor s, timing spread σ) multiply a cached base model's per-segment hazard by (1 + α × expected arrivals). Fitted leave-one-winter-out. Never retrains the base.
- **Why both are feasible:** A1 lets a flexible model use arrivals however it likes. A2 is a three-parameter physical statement that can fail on its own terms: α's interval should exclude 0 and s should come out near 0.5–1.5 if lines really move with the 0–2 km wind. A2 runs in minutes on a cached base; A1 needs refits.
- **Variant pair B, which model uses the new inputs:**
  - **B1, `lgbm_new`:** LightGBM, minutes per fold.
  - **B2, `spline_ssp_new`:** the spline hazard with the new columns in its trigger, about one v1 fit per fold.
- **Why both are feasible:** B1 shows whether the evidence carries signal at all. B2 shows whether the interpretable model can use it.
- **Mechanism checks (no AP needed):**
  - Spearman(p60, p180) should fall if lagged HRRR and arrival timing make the model lead-time aware.
  - The share of false alarms on the top five storm days should fall if lift and arrival timing separate the clusters.
- **Test (Connor):** first build the columns (one run per winter, roughly a `build-features` run each; not timed):
  ```powershell
  foreach ($w in 2020..2024) { & $py -m squallnet.cli features-new --winter $w }
  ```
  ```powershell
  & $py -m squallnet.cli challenger-compare --names "lgbm_new,lgbm_tuned" --extended none --new-features --seeds 0,1,2 --n-boot 2000 --tag new_lgbm_s3
  ```
  ```powershell
  & $py -m squallnet.cli challenger-compare --names "spline_ssp_new,spline_ssp" --extended none --new-features --seeds 0,1,2 --n-boot 2000 --tag new_spline_s3
  ```
  ```powershell
  & $py -m squallnet.cli hawkes-layer --base v1
  ```

---

## V7. Diagnostics that need no fitting (round-1 ranks 2, 4, 5, 6) and the synthetic-truth test (round-1 rank 1)

- **Modules:** `src/squallnet/devdiag.py` and `src/squallnet/synthtruth.py`. **Tests:** `tests/test_devdiag.py` and `tests/test_synthtruth.py`.
- **False-alarm breakdown (`dev-diag`):** at alarm rates of 5×, 10× and 20× the event rate, it reports:
  - the share of false alarms that are near misses, by catalog class;
  - the share matching a blowing-snow proxy (wind ≥ 20 kt or gust ≥ 30 kt, no snow reported, HRRR no snow);
  - the share on the top five days.
  This decides whether the label-changing track (ordinal targets or a multiclass target) is worth building. If both the near-miss and blowing-snow shares are small, it isn't.
- **Relative economic value, two variants:**
  - **Actual:** act when the calibrated p ≥ cost/loss ratio.
  - **Potential:** the best threshold for each ratio.
  - **Why both:** actual value includes calibration error, while potential value isolates ranking. Each comes with 90% day-bootstrap bands, against SSP, HRRR visibility and persistence.
- **Label-noise ceiling:** the AP a perfect ranker would get against labels with precision q ∈ {0.62, 0.73, 0.84} and recall r ∈ {0.5, 0.7, 0.9}, by simulation, shown beside q×r.
- **Review queue (`review-queue`):** a blind list (IDs only) of suspect labels for a human review, with strata and scores in a separate key file under the gitignored `data/interim/review_queue/`. It never relabels anything. Any label change needs your dated notebook entry and results under both label versions.
- **Synthetic truth (`synth-truth`):** plants a known hazard (the SSP factors plus fixed trigger effects) on the real development inputs at 1×, 3× and 10× the real event rate, then reports each model's AP against the oracle's and the correlation of its learned curves with the planted ones.
  - **Variant pair:** the spline hazard with the SSP start, against v1's monotone nets and the flat-start spline.
  - **Why it's feasible:** it uses the same fits as a normal comparison, at the 3 rates. Run v1 and the splines overnight; LightGBM takes minutes.
  - **Reading:** curves recovered at 3–10× but not at 1× means the problem is mainly too little data. Curves never recovered means the model's parameterisation is at fault.
- **Test (Connor):**
  ```powershell
  & $py -m squallnet.cli dev-diag --base v1 --horizon 60
  ```
  ```powershell
  & $py -m squallnet.cli review-queue --base v1
  ```
  ```powershell
  & $py -m squallnet.cli synth-truth --models "v1,spline_ssp,spline_flat,lgbm_tuned" --mults 1,3,10
  ```

---

## V8. Evaluation designs: forward-chaining folds, and leave-region-out transfer with raw or station-rescaled inputs (round-1 ranks 3 and 10)

- **Module:** `src/squallnet/transfer.py`. **Tests:** `tests/test_transfer.py`.
- **Folds, variant pair:**
  - **Leave-one-winter-out:** the existing folds, which also train on later winters.
  - **Forward-chaining:** train only on winters before the validation and test winters, so 2022, 2023 and 2024 are the test winters.
  - **Why both:** forward folds have less training data, so absolute AP should drop. What matters is whether the ranking of models stays the same. If it flips, that's a finding to disclose.
- **Region transfer:** for each region (west lakes WI/IL/MI; Ohio valley OH/IN; NY/PA; northeast coast MA/ME/CT/NH/VT/RI/NJ), each recipe is fitted once on all stations and once on the other regions only. Both versions are scored on that region's stations in the test winter.
  - The transfer gap is AP(in) − AP(out). The test checks that out-of-region fits never see the region's stations.
  - The physics claim predicts a smaller gap for the physics-structured models than for LightGBM. `gap_difference` gives a day-bootstrap interval for the difference between the two models' gaps.
- **Inputs, variant pair:**
  - **`--rescale none`:** raw inputs.
  - **`--rescale station_z`:** each ingredient becomes a z-score against its own station's training-winter climatology. This is a simple climate-invariant input in the spirit of Beucler et al. 2024 (a simplification of their physical rescaling, labelled as such).
  - **Why both:** if rescaling shrinks LightGBM's gap but not the physics model's, the physics structure was already supplying that invariance.
- **Cost:** region transfer needs one in-region fit per fold, plus one out-of-region fit per region per fold, per seed: 5 + 20 fits. That's minutes for LightGBM and an overnight or Colab run for v1 or the splines. "Extra regions" is on the plan's cut list, but this uses only regions already in the data.
- **Test (Connor):**
  ```powershell
  & $py -m squallnet.cli transfer-forward --names "v1,lgbm_tuned,spline_ssp" --tag fwd_s0
  ```
  ```powershell
  & $py -m squallnet.cli transfer-region --names "spline_ssp,lgbm_tuned" --tag region_raw_s0
  ```
  ```powershell
  & $py -m squallnet.cli transfer-region --names "spline_ssp,lgbm_tuned" --rescale station_z --tag region_z_s0
  ```

---

## V9. Auxiliary collapse offset in the spline hazard; spline hazard as a distilled student with mimic weight 0.3 or 1.0 (plan steps 4 and 9)

- **Module:** `src/squallnet/splineplus.py` (and `linear` / `mimic_weight` in `splinehazard.py`). **Tests:** `tests/test_splineplus.py`. **Candidates:** `spline_aux`, `spline_student_w03`, `spline_student_w1`.
- **`spline_aux`:**
  - **What it adds:** an "any visibility collapse within 180 min" LightGBM, trained on every catalogued collapse (far more positives than strict squalls). Its log-odds enters the hazard with one learned coefficient κ (`AuxSpline.kappa()`).
  - **Leakage protection:** it is cross-fitted by winter (the test checks no winter is scored by a model trained on it) and uses base inputs only, so the round-3 regime leak can't enter. This is the interpretable version of round 3's best exploratory idea.
  - **Falsifier:** κ's interval across folds and seeds includes 0, or the gain disappears when the auxiliary model is trained on as many events as there are strict onsets (a follow-up variant not built yet).
- **Students, two mimic weights:** the spline hazard is trained on the labels plus a term pulling its logits toward a LightGBM teacher's logits, cross-fitted by winter.
  - **Why both:** 0.3 mostly keeps the student's own fit to the labels; 1.0 pushes harder toward the teacher. Comparing them shows how much of the teacher's ranking an additive, monotone model can hold.
  - **Mechanism checks:** `StudentSpline.fidelity()` (R² of student logits against the teacher's on the test winter), and curve bands narrower than v1's.
- **Cost:** spline fits plus cheap LightGBM cross-fits, about one v1 fit per fold and seed. Run overnight or on Colab.
- **Test (Connor):**
  ```powershell
  & $py -m squallnet.cli challenger-compare --names "spline_aux,spline_student_w03,spline_student_w1,spline_ssp" --extended none --seeds 0,1,2 --tag splineplus_s3
  ```

**V6 correction, 2026-12-06 (later):** the lagged-HRRR columns no longer read the usable cycle's f04, because its posting time at the issue was never measured (the 75-min latency covers f01–f03, `src/squallnet/hrrr.py:10-13`). The usable cycle now contributes up to f03, and older cycles may still contribute their f04. The trend column is `ssp_trend_f1_f3` (it was f02→f04). `newfeatures.VERSION` is now `newfeatures-v2`, so nothing cached from v1 is reused; nothing had been run yet. `tests/test_newfeatures.py::test_usable_cycle_f04_is_never_read` checks this.

---

## V10. Trigger across forecast segments: free per-segment outputs, or one signal with non-increasing segment weights (plan step 7)

- **Module:** `src/squallnet/splinehazard.py` (`trigger_structure`). **Test:** `tests/test_splinehazard.py::test_decreasing_trigger_structure`. **Candidates:** `spline_ssp` (free) and `spline_ssp_dec` (decreasing).
- **`free`:** the trigger network gives one output per segment, as v1 does.
- **`decreasing`:** one trigger signal multiplied by segment weights s₃₀ ≥ s₆₀ ≥ s₁₂₀ ≥ s₁₈₀ ≥ 0. This encodes "recent observations matter most at short leads" (Dietz et al. 2019: observations dominate up to about 2 h, NWP after).
- **Why both are feasible:** they cost the same. The decreasing version has fewer free directions, so it may be steadier with few positives. The free version can show whether the data agree with the constraint: in fitted free models, compare each segment's trigger effect size.
- **Mechanism check:** with `decreasing`, the fitted weights (`net.segment_weights()`) should fall steeply after 60 min. If they stay flat, observations are not adding lead-specific information.
- **Test (Connor):**
  ```powershell
  & $py -m squallnet.cli challenger-compare --names "spline_ssp_dec,spline_ssp" --extended none --seeds 0,1,2 --tag spline_dec_s3
  ```

---

## Not built, on purpose: ordinal or multiclass targets and hard negatives (plan step 10)

- **Decision (Claude, delegated, 2026-12-06):** wait for the `dev-diag` false-alarm breakdown (V7) before building the label-changing track. These methods change or reweight the training target, so the project's rules require your dated `notebook.md` entry and results under both label versions. That's a cost worth paying only if the diagnostic shows the false alarms they would fix are common.
- **Stop rule from the round-2 report:** if the near-miss share and the blowing-snow share among the top false alarms are both small (the report suggests about 10% as the bar; you set it), skip the track.
- **Already covered without changing the label:** `spline_aux` (V9) uses every catalogued collapse as an auxiliary signal. That's most of what an ordinal target would add.
- **Can't be built from current data:** a "blowing snow" class, because the catalog has no such label (its classes are squall, synoptic, lake effect, broad echo, warm, no echo, radar missing, other). A multiclass model would first need a labelling rule, and labelling rules are yours to define.
- **On the plan's cut list:** "weak-supervision labels" (one-sided smoothing of doubtful positives belongs there).

---

## Code review fixes, 2026-12-06 (later)

An independent review of today's code (`git diff 050a074..` on `src` and `tests`) found no look-ahead leakage, no holdout-safety hole and no silent reuse of stale cached predictions. It did find the following, all now fixed with tests:

1. **Cache keys:**
   - **The bug:** the corrected and new-feature frames changed the cache key of *every* candidate, v1 included. So `dev-diag`, `hybrid-stack` and `hawkes-layer` would have found no cached v1 after a `challenger-compare` on those frames, and v1 would have been refitted.
   - **The fix:** only recipes that read those columns (`_uses_extra`: round-3 and `*_new`) have them in their key. A test checks v1 gets one key on all three frame types, and the existing cached v1, `lgbm_tuned` and `lgbm_aux_x` fits are still found.
2. **Memory:** the frame-hash memo held every frame forever, which could exhaust memory during region transfer. It now uses weak references.
3. **Forward folds:** recipes that cross-fit by winter can't run on the first forward fold, which has one training winter. They're now recorded as skipped instead of aborting the run.
4. **Economic value:** "actual" value is reported only for calibrated probabilities (the model). Raw baseline scores get "potential" value only.
5. **Recipe hashes:** they now cover `thermo.py` (SSP prior) and the v1 recipe used by `hyb_offset_v1`.
6. **Station-z rescaling:** `--rescale station_z` refuses recipes that apply the SSP formula to raw units.
7. **The ledger:**
   - it counts only real candidates, not the baseline methods in each compare file;
   - it no longer flags leak-free runs as leaky. `compare` now records the frame versions it used.
8. **Synthetic truth:** fills missing ingredients with pooled medians, and sets `event_day` from the planted outcomes.
9. **Small fixes:**
   - the power simulation refuses `n_boot=0`;
   - bootstrap p-values count only finite replicates;
   - a docstring corrected.

**V6 correction 2, 2026-12-06 (later):** a smoke check of `features-new` on one real development day (2021-11-12, output not kept) showed the 120–180 min lagged-HRRR columns were empty on every row. With the usable cycle capped at f03, no member was valid within 45 min of the window's middle. That window now takes the latest available members, valid at about issue + 100 min, with a 60-min tolerance (`SEG_TOL_MIN`). Version is now `newfeatures-v3`. The same check confirmed that `features-xn` rebuilt 356 filtered rows that day and that all 4,612 kept rows matched the feature file exactly.

---

## Second code review fixes, 2026-12-06 (later)

A second independent review covered the code written after the first review (`git diff 87f06ed..`). It found no leakage, no holdout path and no stale-cache reuse. Fixed, with tests:

1. **V6 correction 3:** the 120–180 min lagged-HRRR columns are **dropped**. With the usable cycle capped at f03, every member near that window was valid at about issue + 100 min, so those columns were exact copies of the 60–120 min ones (the earlier "fill" fix was wrong). Reaching 120–180 min would need f05 or later from older cycles, which isn't extracted. Version is now `newfeatures-v4`. Each `features_new` file records the version that built it, and loading refuses a mismatch or rows whose issue times don't line up.
2. **V9 students:**
   - The mimic term is now a soft-target cross-entropy toward the teacher's probabilities, on the same scale as the survival likelihood.
   - The student trains without positive reweighting (`pos_weight` 1), because the teacher's probabilities are unweighted. Before, the squared-logit term was about 10× the likelihood and pulled toward a different probability scale, so weights 0.3 and 1.0 would have behaved almost the same.
3. **`spline_aux` cache key** now covers the catalog file and `diagnostics.py`, which define its auxiliary target. The older `lgbm_aux_x` recipe has the same gap. It was left unchanged so its cached fits stay identifiable, and its round-3 rerun on corrected columns refits anyway.
4. **Forward folds:**
   - recipes that cross-fit by winter are flagged and skipped before fitting;
   - only the dedicated "needs two winters" error counts as a skip, and every other error stops the run.
5. **Station-z** no longer refuses `spline_flat` (no SSP formula), but still refuses the SSP-start and SSP-offset recipes.
6. **`compare`** p-values ignore resamples with no positives.

**Note on the frozen features (not changed):** `features.hrrr_window_features`, one of the twelve frozen files, still reads the usable cycle's f04 for its 3-hour window. Only the new columns are capped at f03. `hrrr-latency` (run sheet step 17b) measures whether f04 is posted by the issue time.
