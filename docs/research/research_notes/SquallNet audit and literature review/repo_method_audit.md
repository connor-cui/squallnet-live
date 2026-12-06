AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Repository method audit: which SquallNet-Live decisions are research grade

Scope and rules followed. Read-only audit of `main` on 2026-12-06. No real-data script, training run or scoring command was run, and no repo file other than this one was written. The only computation was arithmetic on numbers already stored in committed or untracked development JSON files (`results/challengers/compare_round3.json`, `compare_round2.json`). The sealed data was not opened, listed or counted: `data/holdout_2025_26/`, raw 2025–26 station files, the `live-data` branch, and `live/log*`. Repo citations are `path:line`. "Verified" means this audit re-read the code or file. "Per critique" means the point comes from an earlier review and was not re-derived here. These are findings and requirements for Connor, not text for his paper.

Earlier critiques this builds on (the codes are used below):
- **[SP]** `docs/research/critiques/statistics_preregistration.md`
- **[LD]** `docs/research/critiques/label_data_leakage.md`
- **[MT]** `docs/research/critiques/model_training.md`
- **[LH]** `docs/research/critiques/live_holdout_plan.md`
- **[MC]** `results/method_critique_2026-12-02.md` and `docs/research/reports/SquallNet method critique.md`
- **[CR]** `docs/research/reports/SquallNet challenger methods review.md`
- **[BH]** `docs/isef/before_holdout_scoring.md`
- **[CA]** `docs/isef/compliance_audit.md`

---

## Stage-by-stage audit: what was decided, whether it holds up, and what research grade would need

### Takeaway
The engineering is above student standard: label hashing, issue-time features, day-sampled weights, a guarded one-shot holdout, and registrations that come before results. Five things keep it below research grade. (1) The label was never checked by a human and its recall was never measured. (2) The only confirmatory endpoint was chosen after the gate failed, and it has about coin-flip power. (3) Development comparisons ignore seed variance and multiplicity across rounds. (4) Several results can't be rebuilt from repo commands. (5) A new issue found in this audit: the round-3 regime features are computed over rows already filtered on future outcomes.

### Cited Findings

**1. Label and catalog**
- *Decision and stated reason.*
  - Strict squall rule: visibility ≥ 3 → ≤ 0.5 mi within 30 min; snow, with none in the prior 60 min; at least 2 of 3 surface signals; recovery within 90 min; not synoptic, not warm; radar-confirmed (≥ 15% echo in a 10 km disk, ≤ 40% in a 100 km disk); not lake-effect (100 km sector, wind share ≥ 0.3, lake − T850 ≥ 13 °C). Source: `docs/label_freeze.md:9-28`.
  - Frozen 2026-11-27 as `final-df7aa4e7ceb3`, "before any model output" (`docs/label_freeze.md:3-5`). 237 strict events (`docs/label_freeze.md:36`).
  - The radar rule was added after G1 failed on precision in all four rounds (`docs/stages.md:85-88`).
- *Defensible?* Partly.
  - The precision evidence is weak. All 222 verdicts were Claude's (`docs/isef/provenance.md:26`). The judge saw the same composite the rule thresholds (`results/g1_report.md:289`). The only fresh, pre-registered round gave 26/42 = 0.62 (0.47–0.75) (`results/g1_report.md:204`). G1 failed four times (`results/g1_report.md:249`).
  - The 0.74–0.84 figure (`docs/label_freeze.md:40`) is a model-based reweighting that rests on 6 fresh fast-fall events ([LD] #1).
  - Recall was never measured ([LD] #1).
  - The fast-fall "high-confidence subset" was picked after the round-4 verdicts were seen (`results/g1_report.md:256`).
  - The frozen documentation still states the gust rule as AND (`docs/label_freeze.md:18`), while the frozen code uses OR. 34 of 237 events would fail under AND ([LD] #2; [BH] item 8, still open). Verified: line 18 is unchanged.
  - The event rate is about 0.2 per station-winter, against about 1.2 in published site climatologies ([CR] lines 61-63, citing Banacos 2014 and Lukinbeal 2024). Under-detection is possible.
- *Research grade would need:*
  - a blind human audit of at least 50 frozen-label events plus a sample of non-events (for recall), on a second radar source, registered before judging (`docs/isef/label_audit_requirements.md`; tool `src/squallnet/labelaudit.py`, `ai_log.md:51`);
  - a dated gust-rule erratum, with the AND rule as a sensitivity catalog;
  - a threshold-sensitivity table (0.25 / 0.5 / 1 mi) ([MC] report line 19).
- *Raised before / fixed?* [LD] #1, #2, #6 and [MC] tier 1 #1, #7. **Not fixed.** The audit tool exists. The audit itself and the erratum are Connor's and are open ([BH] rows 7–8).

**2. Scoring targets and masks**
- *Decision.* `targets()` scores only strict onsets as positives. Rows inside any catalogued event (`in_event`: drop_start ≤ issue < end) are dropped, and so are rows without 1-minute coverage over the next 4 clock hours (`label_ok`) (`src/squallnet/dataset.py:112-145`). Feature files keep only rows with `~in_event & label_ok` (`src/squallnet/pipeline.py:240`, verified).
- *Defensible?*
  - Dropping outage rows follows the project's own rule (`dataset.py:115-116`).
  - Radar-missing events and lake / broad-echo / no-echo demotions, however, become negatives ([LD] #3–4). All 8 `radar_missing` events fall on one training event day, 2022-02-19 ([LD] #3).
  - `in_event` selects rows using a future quantity. It removes the only 60-min positive row for 32 of 236 onsets ([LD] #8).
  - The measured effect on comparisons is small: 0.04–5.5% of false-alarm weight ([LD] #4, from `results/diagnostics/panel_dev.json`).
- *Research grade would need:*
  - a masked secondary score (non-strict and unknown onsets masked), registered before the holdout;
  - an issue-time-observable in-event mask (for example, the last METAR shows vis < 3 mi);
  - a per-horizon `label_ok`.
- *Raised / fixed?* [LD] #3, #4, #8; [MC] #6. **Stopped**, pending Connor's registration ([BH] row 12, lines 72-75).

**3. Features and timing**
- *Decision.*
  - Issue at HH:20 with the HRRR cycle floor(issue − 75 min) (`src/squallnet/hrrr.py:33-34, 60-63`).
  - METARs only up to issue − 10 min (`src/squallnet/features.py:35-38, 99`).
  - Ingredients from the single forecast hour nearest issue + 60 min (`features.py:179-207`).
  - 18 model inputs: `INGREDIENTS + TRIGGER` (`features.py:25-29`).
- *Defensible?* Mostly yes.
  - Code reading found no look-ahead ([LD] "Checked and found sound"; [MC] verdict line 17).
  - The leakage test hard-codes the same 75-min latency as the code (`tests/test_features.py:64, 79` vs `hrrr.py:33`). So it cannot detect a late f04 ([LD] #9, verified).
  - The latency note cites measurements for f01–f03 only ("f02–f03 up to ~67 min", `hrrr.py:10-13`). That f04 is posted within 80 min is **UNVERIFIED**. This matters more now, because the round-3 inputs use f04 directly (`src/squallnet/features_x.py:9-12, 32`).
  - A single +60 min snapshot for every segment makes the 60- and 180-min rankings nearly the same (Spearman 0.984, `results/diagnostics/analysis_dev.md:66`) ([MT] #2).
- **New in this audit: outcome-filtered regime features.**
  - `features_x.regime_features` (`src/squallnet/features_x.py:73-114`) computes "share of stations with snow and vis ≤ 1 mi", HRRR snow and reflectivity shares, and regional SSP. It averages over the rows of `features_<winter>.parquet` (`features_x.py:122, 133`).
  - Those rows were already filtered on `~in_event & label_ok` (`pipeline.py:240`).
  - So stations under an ongoing catalogued collapse, and stations whose *future* 1-minute coverage is incomplete, are left out of the regime averages in training.
  - The live job would average over all stations.
  - The result is a train/live mismatch, plus a mild dependence on outcomes, in exactly the features meant to explain clustered false alarms. Direction and size are **UNVERIFIED**.
- *Research grade would need:*
  - an S3 `LastModified` check of the 99th-percentile f04 latency;
  - live logging of feature coverage;
  - regime features recomputed over the unfiltered station × issue grid before any round-3 candidate is locked;
  - a leakage test that perturbs future outcomes and checks that every *input* column is unchanged. The current test perturbs future observations and HRRR only.
- *Raised / fixed?* f04 latency and test circularity: [LD] #9, **not fixed**. Single snapshot: [MT] #2, addressed only in the challenger `v3@3`. The frozen model is unchanged by design. Regime-row filtering: **not raised before**.

**4. Day sample and splits**
- *Decision.*
  - Every event day and pre-onset day, plus 40 random non-event days per winter, weighted by inverse inclusion probability (`docs/label_freeze.md:66-75`; `dataset.py:80-87`).
  - Splits: train 2020–22, calibrate 2023, G2 2024, holdout 2025 (`CLAUDE.md` fair-test rules; `docs/plan.md:92-93`).
- *Defensible?*
  - The case–control day design with weights is standard. Weights sum to the 663 usable days ([LD] sound list).
  - But AP's false-alarm mass rests on about 40 random days per winter. The holdout uses the same design (`results/holdout_prep_record.md:24`).
  - 2024–25 shaped the radar thresholds, the lake zone, the endpoint, the network choice and the calibrator. It is development data from now on (`results/stage2_revision_protocol.md:12, 28`; [SP] #1).
- *Research grade would need:* the bootstrap stated as conditional on the design strata, plus an unstratified sensitivity ([SP] #4).
- *Raised / fixed?* [SP] #4. **Not fixed** (nothing registered).

**5. Model structure**
- *Decision.*
  - Log-additive discrete-time hazard over 4 segments: monotone tanh ingredient nets with physics directions (`src/squallnet/model.py:38`) plus a trigger MLP.
  - `pos_weight` 20, Adam with weight decay 1e-4 on all parameters, batch 512 (`model.py:70-76, 270-277`).
- *Defensible?*
  - The survival likelihood and the four directions are correct ([MC] verdict; [CR] lines 9-11).
  - Weaknesses ([MT] #1, #4, #5, #6):
    - decay on the intercepts;
    - units collapse to 1–3 effective units;
    - about 0.36 positives per batch;
    - a weak trigger head;
    - a redundant offset.
  - The physics structure has not shown a skill advantage. `lgbm_tuned` (same 18 inputs) scores pooled 60-min AP 0.042 against v1's 0.038 (`compare_round3.json` pooled), and v1 is not non-inferior to it (`ladder_v1_noninferior_to_lgbm_tuned: false`, same file).
  - Round 3's additive monotone GBM (`lgbm_add_x`, 0.056) scores at least as well as its interaction versions (`lgbm_mono_x` 0.045, `lgbm_x` 0.048). That is exploratory support for an additive structure, but not for v1's learner.
- *Research grade would need:*
  - the ablations promised in `docs/stages.md:30` and `docs/plan.md:115`: remove the ingredients, trigger, monotonicity and upstream inputs, with at least 3 seeds each;
  - ingredient-curve figures with bootstrap bands.
  
  Neither was ever produced. `season.ablations` exists (`src/squallnet/season.py:386`), but no result was found ([CA] L3, line 103; `docs/isef/provenance.md:48`).
- *Raised / fixed?* [MT] #1–#6. Fixed only inside the challengers (`model_v2.py`, `model_v3.py`). The frozen model is unchanged by design.

**6. Training and selection**
- *Decision.*
  - v1: seed 0, early stopping on 2023 (`models/frozen/meta.json`: train 2020–22).
  - G2 attempt 2 chose C3 by pooled CSI in leave-one-out CV (`results/g2_attempt2_protocol.md:27-31`).
  - The freeze then went back to v1, because v1 "ranks best on both development winters" (`results/stage2_revision_protocol.md:32`).
- *Defensible?*
  - Re-choosing v1 used 2024–25, the failed G2 winter ([SP] #1). It is disclosed (`stage2_revision_protocol.md:59`).
  - Single-seed training: within one fold, seed alone moved AP from 0.068 to 0.056 (`compare_round3.json` per-fold, v1 vs v1#1). Five cached seeds on one fold had sd about 0.006, and seed 0 was the luckiest ([SP] #6).
- *Research grade would need:* seed-averaged references, and seed variance added to every paired interval (Bouthillier et al. 2021 show that ignoring initialization and data-sampling variance distorts benchmark conclusions: [arXiv 2103.03098](https://arxiv.org/abs/2103.03098)).
- *Raised / fixed?* [SP] #6, [MT] #5. **Not fixed for v1.** `v3@3` averages 3 seeds. The GBM challengers are single-seed.

**7. Calibration**
- *Decision.*
  - Two-parameter Platt on logit p with a running maximum across horizons, convergence bug fixed (`src/squallnet/evaluate.py:59-85`).
  - The frozen calibrator was refitted on 2023 + 2024 (`models/frozen/meta.json`: `calibration_winters [2023, 2024]`).
- *Defensible?*
  - Two parameters suit about 86 onsets ([CR] lines 53-55).
  - 2023 was the early-stopping winter, so raw scores there are optimistic ([MT] #10).
  - The logit link is the wrong family for a cloglog hazard. Top 180-min forecasts of 0.3–1 verified at 0.18 (`analysis_dev.md:76-78`).
  - The cloglog Platt "fix" (180-min BSS −0.011 → +0.017) rests on 18 top-bin onsets and has no event-day interval ([MC] tier 2 #5).
- *Research grade would need:*
  - an event-day bootstrap of the BSS gain;
  - an advance declaration that the frozen model's top-tail forecasts will be overconfident ([MC] tier 3);
  - CORP reliability on log axes.
- *Raised / fixed?* [MT] #10; [MC]. **Not fixed.** The declaration is not registered.

**8. Gates and freeze**
- *Decision.*
  - G2 = paired day-bootstrap CI of the CSI difference at 60 min above zero against the SSP and three HRRR VIS variants (`docs/stages.md:141-145`).
  - It failed twice: 1/14/44 and 1/30/44 (`results/g2_attempt1_review.md:15`; `results/g2_attempt2_review.md:16`).
  - The model was frozen on the "freeze basis" (`results/stage2_revision_protocol.md:30-38`; `docs/stages.md:122`).
- *Defensible?*
  - Honest reporting of the failure is a strength ([SP] "done well").
  - The rule "the live model is the exact model that passed G2" (`CLAUDE.md`) could not be met. That is a protocol deviation, not an amendment ([SP] #1).
  - G3 (a 3-day dry run at ≥ 95% on time) was replaced by a one-hour smoke test (`docs/stages.md:121`; [CA] L6).
  - Whether G0 was met is an open question (`CLAUDE.md` note of 2026-12-06).
- *Research grade would need:* a dated deviation log in CONSORT 6b style (dates, commits, reasons) ([MC] report line 123).
- *Raised / fixed?* [SP] #1, [MC] #8. **Open.**

**9. Evaluation metrics and statistics**
- *Decision.*
  - After G2: primary = paired AP at 60 min, "beat all four" of the SSP and HRRR VIS ×3; key secondary = 180 min; 1,000 day resamples, event/non-event strata (`results/stage2_revision_protocol.md:42-45`; `season.py:78-103`, verified).
- *Defensible?*
  - AP is threshold-free and driven by the positives (Saito & Rehmsmeier, cited in [CR] line 13). That choice is sound.
  - Problems:
    - the endpoint was registered after it was seen to pass on 2024–25 ([SP] #1);
    - HRRR VIS has AP lift of 1.6–2.7× over the event rate (`compare_round3.json`), so three of the four arms are near certain and the test is in practice v1 vs SSP ([LD] #5);
    - single-UTC-day blocks; 27 of 85 event days follow another event day ([SP] #3);
    - percentile intervals are biased in quiet winters ([SP] #9);
    - pooled cross-validated AP is a different estimand from one model scored on one winter ([SP] #5, [MT] #11).
  - Published guidance: verification scores need confidence intervals or tests ([Jolliffe 2007, via CAWCR](https://cawcr.gov.au/projects/verification/Inference.php)). Resampling tests for competing forecasts must handle spatial correlation and frequency bias (Hamill 1999, abstract via [scilit](https://scilit.com/publications/633e10aec0d8ada3f6437c02188e8c0a)).
- *Research grade would need:*
  - a power statement;
  - a decision table covering holdout × live outcomes;
  - a quiet-winter rule;
  - episode-block and unstratified sensitivity analyses;
  - leave-one-event-day-out;
  - BCa or basic bootstrap intervals beside the percentile ones;
  - p reported as (k+1)/(B+1).
- *Raised / fixed?* [SP] #3–#9, [MC] #4.
  - **Not fixed.** The facts are compiled in [BH] lines 77-104, and the wording is left to Connor.
  - The p-value convention is still 2 × share(Δ ≤ 0), which can print 0.0 (`src/squallnet/challenger.py:555-557`; `compare_round3.json` shows `lgbm_aux_x` 180-min p = 0.0).

**10. Challenger rounds**
- *Decision.*
  - Leave-one-winter-out over 2020–24. The validation winter is the *next* winter (the previous one for 2024) (`compare_round3.json` folds).
  - Primary pooled AP at 60 min.
  - Holm within each round.
  - Margin m = max(0.005, |seed difference|) (`results/challengers/protocol.md:15-44`).
  - Round 3 added lead-matched HRRR, unused fields and regime context (`protocol.md:101-128`).
- *Defensible?* As exploratory work, yes. Registrations precede committed results: round 3 at `756bafe` (2026-12-02 23:44), stage results at `d1ae4b2` (2026-12-04). That no fit started before `756bafe` was not checked against cache timestamps (**UNVERIFIED**).
- *Weaknesses:*
  - m equals its 0.005 floor (`compare_round3.json` `margin_m`), which is below seed noise ([SP] #6).
  - The round-1 decision run was never produced ([CA] item 38).
  - The round-3 decision run is untracked (git status).
  - The round-3 panel, the blend and the candidate-vs-`lgbm_tuned` comparisons promised in `protocol.md:122-123` were never written (`ai_log.md:45`).
  - The candidate-vs-candidate mechanism checks were never computed. For example, "`lgbm_aux_x` AP above `lgbm_mono_x`" (`protocol.md:117`): the harness compares only with v1 ([SP] #6).
  - The folds train on winters *after* the test winter. That is acceptable only if winters are exchangeable. Kapoor & Narayanan list temporal leakage as a distinct type ([Patterns 2023, PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10499856)). The confirmatory tests are forward in time, which mitigates it.
- *Raised / fixed?* [SP] #2, #6, #12. Round-2 JSONs are now committed (git status shows only round 3 untracked). The rest is **not fixed**.

**11. Live pipeline**
- *Decision.* Hourly frozen model on Actions, append-only log, HRRR points / LAMP / SQW archived (`src/squallnet/live.py:285-340`). The code hash is pinned in `CODE_FILES` (`live.py:51`).
- *Defensible?*
  - METARs are not archived (`live.py:328-340` saves HRRR points, alerts and LAMP only).
  - The live log stores probabilities, not the 18 inputs ([MT] #3).
  - Train/live feature parity was never measured ([LH] #4).
  - The live gradient-boosting comparator is the strawman default (`pipeline.py:265`; [MT] #3).
  - No live analysis plan exists: no window, data cutoff, minimum-onset rule or change policy ([LH] #3, #9, #12; [BH] lines 106-115).
- *Research grade would need:* a committed live analysis plan; a parity check on a few rebuilt hours; a rule that the weekly runs are monitoring only.
- *Raised / fixed?* The weekly-score report hash and the empty-endpoint refusal are **fixed** (`season.py:177-209`; [BH] lines 34-37). The rest is **open**.

**12. Holdout scorer**
- *Fixed 2026-12-06* (verified in code): report hash against the freeze record (`season.py:177-186`); 9 preparation fingerprints (`season.py:241-262`); start marker before computing (`season.py:294-327`); warnings required; rehearsal mode ([BH] lines 39-50).
- *Still open:*
  - the scorer's own commit and the hashes of `season.py`/`report.py` are not recorded (no `commit` field in `season.py`; [SP] #8.2, #8.4);
  - the row set drops a row if *any* method is NaN, persistence and LightGBM included (`season.py:91, 354`; [LH] #15);
  - the rehearsal test fails before the changed code (`REHEARSAL=1` fails at `tests/test_rehearsal.py:160`; [BH] line 59).

**13. Reproducibility**
- *State.*
  - Every number came from Claude's runs (`docs/isef/provenance.md:26-45`).
  - The 222 verdicts, the holdout preparation, the diagnosis behind the AP switch, the panel, section 8 and rounds 2–3 came from scratch scripts outside git (`docs/isef/provenance.md:72`; `docs/isef/reproduction_runs.md:48-57`).
  - `cli.py` has no challenger command (`reproduction_runs.md:43`).
  - CPU training determinism is not verified (`reproduction_runs.md:29`).
- *Strengths:* pinned package versions and code/feature hashes in `models/frozen/freeze_record.json` and `meta.json`; worktree-based rerun instructions (`reproduction_runs.md:9-29`).
- *Published standard:* REFORMS is a 32-item reporting checklist for ML-based science from 19 authors ([arXiv 2308.07832](https://arxiv.org/abs/2308.07832)). Kapoor & Narayanan propose "model info sheets" to expose leakage ([PMC10499856](https://pmc.ncbi.nlm.nih.gov/articles/PMC10499856)).
- *Research grade would need:* the scripts committed (or ported into `cli.py`); Connor's reruns of the "Must" rows (`reproduction_runs.md:35-46`); a clean-clone rebuild (`docs/stages.md:31`).
- *Raised / fixed?* [SP] #12, [CA] items 37–38. **Not fixed.**

### Inferences
- Research grade today:
  - label hashing and identity checks;
  - feature causality for the 18 frozen inputs;
  - the day-sample weighting;
  - the survival likelihood;
  - registration-before-result ordering;
  - honest G2 reporting;
  - the guarded holdout scorer.
- Not yet research grade:
  - label validity;
  - the confirmatory design (power, post hoc endpoint, quiet-winter rule, decision table);
  - development inference (seed variance, multiplicity, block structure, estimand);
  - a fair ML comparator in the confirmatory run;
  - ablations;
  - reproducibility from repo commands;
  - live-season pre-specification.
- Most fixes are pre-registration and reporting work that costs hours, not new modelling. They have to land before `holdout-score` runs, because the holdout is scored only once.

### Gaps
- Whether HRRR f04 is always posted within 80 min of the cycle: no measurement in the repo.
- The size and sign of the bias from outcome-filtered regime features: not measured. That needs a rebuild on the unfiltered grid, which counts as a real-data run (Connor's).
- Whether any round-3 fit started before `756bafe`: cache timestamps not checked.
- The SSP Δθe sign convention is still unresolved. `src/squallnet/thermo.py:114` uses the signed form (4 − Δθe)/4. [CR] lines 61 flags that the paper's text shows absolute-value bars. No notebook entry settles it.

---

## Which reported numbers rest on weak statistics?

### Takeaway
Every headline development number does. They come from 18–61 onsets per winter on 10–24 event days, from single seeds, from pooled leave-one-winter-out AP, and from about 22 recipes compared with v1 across four adaptive rounds with no project-wide control. The paired v1 − SSP gap is the sturdiest result: +0.035 to +0.050 in every development winter. The "physics beats tuned ML" and "challenger beats v1" claims are not supported.

### Cited Findings
- **Event counts.** 60-min onsets per development winter: 18, 61, 35, 41, 45 (`compare_round3.json` per-fold `onsets`). Event days per winter: 10–24. The top two days carry 34–50% of a winter's onsets ([SP] #3; table at [SP] lines 193-199).
- **v1 headline AP 0.0381** (pooled, 60 min, CI 0.0196–0.0638; `compare_round3.json`).
  - It sits below every per-fold AP (0.068, 0.060, 0.039, 0.049, 0.052; mean 0.054). That is a pooling artefact of five separately calibrated folds ([SP] #5).
  - This audit's arithmetic on per-fold values: the per-fold mean reorders candidates. Round 3 at 60 min: `lgbm_add_x` 0.075, `v3@3` 0.070, `lgbm_x` 0.065, `lgbm_mono_x` 0.064, `lgbm_tuned` 0.058, v1 0.054.
- **v1 vs SSP.** Single-winter paired AP CIs would have excluded zero in 3 of 5 winters with day blocks, and 2 of 5 with episode blocks ([SP] lines 193-207). The holdout's power is about 30–55% ([MC] tier 1 #4; [MC] report lines 127-133).
- **v1 vs tuned LightGBM.**
  - Pooled 60-min: `lgbm_tuned` − v1 = +0.004 (CI −0.012 to +0.018).
  - Per-fold: v1 wins 3 of 5. Per-fold `lgbm_tuned` ranges 0.031–0.093 (`compare_round3.json`).
  - At 180 min `lgbm_tuned` is better than v1: +0.015 (CI +0.0003 to +0.032).
  - So "physics costs little accuracy" is untested at 60 min (v1 is not non-inferior at m = 0.005). At 180 min v1 is worse.
- **Seed noise.**
  - v1#1 − v1 at 60 min: +0.0004 (CI −0.0065 to +0.0043).
  - Per-fold seed differences up to 0.012 (`compare_round3.json`).
  - m = 0.005 is a floor that binds every time. v1's own two-seed ensemble fails non-inferiority ([SP] #6).
- **Multiplicity.** Recipes compared with v1, per horizon:
  - G2 CV: 4 (`g2_attempt2_protocol.md:11-16`);
  - round 1: 6 plus a default-LightGBM context row (`protocol.md:23-30`);
  - round 2: 5 (`protocol.md:71-77`);
  - section 8: 3 alternative calibrators plus a blend (`protocol.md:92-99`);
  - round 3: 4 plus a diagnostic (`protocol.md:112-121`).
  
  About 22 recipes, or about 44 tests over two horizons. Each round was designed after seeing the last ([SP] #2). Holm is applied per round only (`challenger.py:548-560`). Wilks calls testing many outcomes without multiplicity control "statistically unprincipled" ([AMS 2016 abstract](https://ams.confex.com/ams/96Annual/webprogram/Paper276937.html)).
- **Selection bias.** Cawley & Talbot show that over-fitting a model-selection criterion on finite data produces selection bias "comparable in size to performance differences between learning algorithms" ([JMLR 2010](https://www.jmlr.org/papers/v11/cawley10a.html)). Here the same five winters served for diagnosis, design and selection.
- **Section 8 blend "better at 180 min"** (commit `5daae75`). It was registered after the per-winter panel showed complementary fold winners. CI [+0.002, +0.018]. It is not significant after project-wide correction ([SP] #2).
- **Brier and calibration gains.** The cloglog 180-min BSS gain rests on 18 top-bin onsets, with no interval ([MT] #10; [MC]).
- **Freeze basis 0.040 vs SSP 0.0055** (`results/freeze_basis_review.md:26-30`). Pooled over 2023–25, which includes the winter used to re-choose v1. It is development data, explicitly not a result (`freeze_basis_review.md:26`).
- **G2 CSI numbers.** They rest on 1 hit (`g2_attempt1_review.md:15-22`). The CSI-difference CI is about ±0.05 (`g2_attempt1_review.md:31`).

### Inferences
- Defensible to state: v1 ranks onsets far above the SSP and HRRR VIS on every development winter (direction consistent 5/5). Every absolute AP is "against the rule-defined catalog".
- Not defensible to state: v1 beats tuned ML; any challenger is "better" at 60 min; the blend or calibrator "fixes" anything; any single-winter CI for v1 − SSP proves skill.
- The cheapest upgrade:
  1. one development ledger with a project-wide Holm column and the per-fold mean beside the pooled AP ([SP] #2, #5);
  2. seed-averaged references (at least 3–5 seeds) with seed variance added to the interval (Nadeau & Bengio's correction for overlapping training sets is a precedent: [NIPS 1999 / ML 2003](https://papers.nips.cc/paper/1661-inference-for-the-generalization-error)).

### Gaps
- Project-wide Holm p-values were not computed here. The count of about 22 recipes is this audit's tally from protocol sections and may miss crashed or stopped runs (for example `v1@5`, `protocol.md:67`).
- No power simulation on development day blocks exists in the repo. The 30–55% figure is an approximation ([MC] report line 127).

---

## Where could leakage or optimistic bias enter?

### Takeaway
No direct feature leakage into the 18 frozen inputs was found. The real risks are elsewhere:
- round-3 regime features averaged over outcome-filtered rows (new);
- unverified f04 latency in the newly used lead features;
- the endpoint, network and calibrator all chosen on 2024–25;
- a frozen calibrator fitted partly on the early-stopping winter;
- the `in_event` mask on future information;
- the scoring of unknowns as negatives;
- an NWS comparison tilted toward the model.

### Cited Findings
- **Feature timing (sound for the frozen inputs).** METAR cutoff at issue − 10 (`features.py:38, 99`). HRRR from `usable_cycle` (`hrrr.py:60-63`). Bookkeeping and target columns are banned as inputs (`tests/test_features.py:325`). Leakage tests cover station, upstream, cycle and extra peeks (`tests/test_features.py:101-139`) ([LD] sound list).
- **HRRR snapshot timing.**
  - Latency is 75 min, from posting measurements for f01–f03 (`hrrr.py:10-13, 33`). The test reuses the same constant (`tests/test_features.py:79`).
  - Training had no missing forecast hours. Live skips missing ones ([LD] #9).
  - Round-3 lead features take f02–f04 from the same usable cycle (`features_x.py:9-12, 64-66`). An f04 that is often posted late live would show up as missing at prediction time, but never in training.
- **Regime features (new).**
  - `regime_features` averages over the feature-file rows (`features_x.py:93-113`). Those rows exclude `in_event` and `~label_ok` (`pipeline.py:240`). `label_ok` depends on 1-minute coverage up to 4 h *after* the issue time (`dataset.py:90-109`). `in_event` depends on catalog membership and event end times.
  - The station itself is in its own 250 km neighbourhood (`features_x.py:82`).
  - Kapoor & Narayanan's taxonomy counts features that are unavailable or different at deployment as leakage ([PMC10499856](https://pmc.ncbi.nlm.nih.gov/articles/PMC10499856)).
- **Catalog building.** The label uses radar, HRRR T850 and lake temperatures. None of these are inputs to v1 or `lgbm_tuned` ([LD] sound list; [MC] report line 23).
- **Two-stage `lgbm_aux_x`.**
  - Its first stage learns "any catalogued collapse", lake-effect included (`src/squallnet/model_v3.py:76-83, 96-104`).
  - Cross-fitting is done properly: the catalog is limited to the training winters (`challenger.py:235-238`) and the training rows' `init_score` is out of fold (`model_v3.py:116-122`). No leak found.
  - But the round-3 inputs now include HRRR reflectivity, snow-type and regime fields that overlap with the label's radar and lake rules. [MC] report line 23 warns that adding lake or 850 hPa inputs lets the model learn the label's exclusion rule, which makes masked scoring mandatory. `t850_c` is in `EXTRA`, and `EXTRA` is in `HRRR_CONTEXT` (`model_v3.py:41-43`; `features.py:34`). So **`t850_c` is an input to every round-3 GBM.** This is the exact case the earlier critique flagged, and no masked score exists.
- **Threshold selection.** The operating-point thresholds were set on 2023–25 pooled (`freeze_basis_review.md:13-24`), never on the holdout. That is sound. Max-CSI thresholds move 13.6× between winters (`analysis_dev.md:31`). Operating point (b) risks being promoted after the fact ([SP] #11).
- **Calibration on the evaluation split.**
  - The frozen Platt map was fitted on 2023 (early stopping) + 2024 (`models/frozen/meta.json`). The holdout is not touched.
  - Inside the challenger harness, each fold's validation winter does early stopping (on AP for the GBMs, `challenger.py:173`), Platt fitting and the 60-min max-CSI thresholds. The test winter is untouched. Pooled AP then depends on how well calibration transfers across folds ([SP] #5).
  - GBMs early-stop on the endpoint itself while v1 stops on weighted NLL. That tilts toward LightGBM ([MT] "LightGBM comparison").
- **Selection on 2024–25.** The endpoint, the network re-choice and the calibrator were all informed by 2024–25 ([SP] #1). Disclosed at `stage2_revision_protocol.md:57-59`.
- **NWS comparison.** Warnings are verified only against strict onsets at ASOS points, and the matched-FAR threshold is set on the scored data ([LD] #7; [LH] #10). Both biases favour the model.
- **Station list.** Built with a probe day that includes 2026-01-15 from the holdout winter. This uses availability only, not outcomes ([LD] #12).

### Inferences
- Before any round-3 candidate is locked for a confirmatory test:
  1. recompute the regime features on the unfiltered station × issue grid;
  2. register a masked score (because `t850_c` and the reflectivity/snow fields are now inputs);
  3. measure the f04 latency.
- For the frozen v1, the main optimistic bias is not leakage. It is that 2024–25 chose the model and the endpoint. The fix is framing: the holdout and the live season are the only evidence.

### Gaps
- Whether `t850_c` actually carries the lake-exclusion signal in the round-3 GBMs: no importance or SHAP analysis exists. The round-3 panel was never produced (`ai_log.md:45`).
- The live HRRR posting times recorded in `posted` (`live.py:215`) sit in the sealed live logs and were not examined.

---

## Which round-3 results are exploratory, and what would a confirmatory test of the best one need?

### Takeaway
All round-3 results are exploratory: they were designed, run and selected on five winters that had already been looked at. At 60 min, the best candidate `lgbm_aux_x` (pooled AP 0.076) clears zero against v1 only before multiplicity correction (CI +0.0012 to +0.077, two-sided p 0.044; it fails Holm within its own round). It loses the 2024 fold and is single-seed. Its 180-min "better" verdicts, like the other three candidates', are against a reference that is structurally weak at 180 min. A confirmatory test needs data no one has used: the live season as a separately registered shadow, or a new region or earlier winters. Each needs the recipe locked, seed-averaged and hashed first.

### Cited Findings
- **Decision run** (`compare_round3.json`, `decision_run: true`, 2,000 resamples, run 2026-12-04 07:24Z, **untracked**):

  | Candidate | AP at 60 min | Δ vs v1 (95% CI) | Two-sided p | Folds won | Verdict |
  |---|---|---|---|---|---|
  | `lgbm_aux_x` | 0.0760 | +0.038 (+0.0012, +0.077) | 0.044 | 4 | "CI above 0, not confirmed" |
  | `v3@3` | 0.0575 | +0.019 (−0.0049, +0.047) | 0.121 | — | "non-inferior" |
  | `lgbm_x` | 0.0482 | +0.010 (−0.014, +0.042) | 0.43 | — | no detectable difference |
  | `lgbm_mono_x` | 0.0447 | +0.007 (−0.014, +0.038) | 0.53 | — | no detectable difference |

  - Holm in a family of four needs p ≤ 0.0125 for the first member (`challenger.py:553-560`), so `lgbm_aux_x` fails at 60 min.
  - At 180 min all four are "better than reference". `lgbm_aux_x` 0.071, Δ +0.033 (+0.012, +0.055), 5/5 folds.
- **Fold pattern** (this audit's arithmetic from `compare_round3.json`). `lgbm_aux_x` at 60 min per fold: 0.101 / 0.143 / 0.100 / 0.056 / 0.045 against v1's 0.068 / 0.060 / 0.039 / 0.049 / 0.052. It loses the 2024 fold. Per-fold mean gain +0.035, so the effect is not a pooling artefact.
- **Reference handicap at 180 min.** `lgbm_tuned`, with the base 18 inputs, already beats v1 at 180 min (+0.015, CI +0.0003 to +0.032; `compare_round3.json`). v1's 180-min weakness is by construction (single +60 min snapshot, `features.py:183-207`; [MT] #2).
- **Missing comparisons.**
  - Candidate vs `lgbm_tuned` and the round-3 blend were promised (`protocol.md:122-123`) and never produced (`ai_log.md:45`).
  - The registered mechanism check for `lgbm_aux_x` ("AP above `lgbm_mono_x`", `protocol.md:117`) has no paired CI, because the harness compares only with v1 (`challenger.py:474-545`).
  - The `v3@3` Spearman ≤ 0.95 mechanism check is not in the JSON.
- **Interaction diagnostic.** `lgbm_add_x` (monotone, no interactions) 0.0565 ≥ `lgbm_mono_x` 0.0447 at 60 min. The registered rule "additive physics justified if AP(mono_x) − AP(add_x) ≤ m" (`protocol.md:116`) is met on point estimates.
- **Live readiness.** The live job does not compute the extended inputs (`protocol.md:128`). Live archives keep HRRR points, alerts and LAMP, but not METARs (`live.py:328-340`).
- **Provenance.** The fits ran from scratch scripts `run_round3.py` / `run_round3b.py` outside git (`docs/isef/reproduction_runs.md:43`), by Claude (`docs/isef/provenance.md:45`). About 20 h of fitting.

### Inferences
- **Exploratory, all of them:** every round-3 verdict, the 0.076 / 0.071 headline, `lgbm_add_x`'s "interactions don't help", and `v3@3`'s gains.
  - Expect winner's-curse shrinkage. `lgbm_aux_x` is the best of four on the same folds (Cawley & Talbot, [JMLR 2010](https://www.jmlr.org/papers/v11/cawley10a.html)).
  - The CI lower bound of +0.0012 is within seed noise (per-fold seed differences up to 0.012).
- **Confirmatory test of `lgbm_aux_x` without the holdout.** The 2025–26 holdout is reserved for the frozen v1 (`stage2_revision_protocol.md:40-55`). [LD] #12 also recommends declaring that no challenger is ever scored on it. Before any fresh data is touched, Connor would need to:
  1. **Fix the recipe.** Recompute the regime features on the unfiltered grid. Decide whether `t850_c` stays. Freeze the features, hyperparameters, aux-stage catalog (training winters only), training winters (2020–24) and the validation/early-stopping rule.
  2. **Average seeds.** At least 5 seeds for `lgbm_aux_x` and for its comparators (v1 frozen recipe or the frozen model itself, `lgbm_tuned`, `lgbm_mono_x`). Hash the fits.
  3. **Write the registration himself** (authorship rules):
     - primary: paired AP at 60 min, `lgbm_aux_x` vs frozen v1;
     - key secondary: vs `lgbm_tuned` (the mechanism question: do extended inputs plus the aux stage beat tuned trees on base inputs?), then 180 min;
     - fixed-sequence or Holm across these;
     - the margin;
     - episode-block day bootstrap with event days reported;
     - a minimum-onset or quiet-season rule;
     - a decision table;
     - fast-fall and masked secondaries.
  4. **Choose fresh data:**
     - **(a) Live 2026–27 as a shadow model.** Needs its own workflow, log and freeze record, never sharing a job with the frozen model ([LH] #16), plus live computation of the extended features and a parity check. Power is poor: one winter's paired CI is roughly √5 ≈ 2.2× wider than the five-winter CI, which was 0.076 wide. That puts a single-winter half-width near ±0.08, against an expected gain probably below 0.038 after shrinkage. Report it as estimation, with the predicted direction stated in advance.
     - **(b) Spatial holdout.** Stations outside the v1 region on the same 2020–25 winters (plan already lists "held-out regions", `docs/plan.md:94`). Label them with the frozen label and extract HRRR on Colab. Storms should be largely independent of v1-region days if the region is distant (for example, Plains or Rockies). Lake-rule irrelevance and climate shift must be disclosed.
     - **(c) Pre-v4 winters (2018–19, 2019–20).** HRRRv3 inputs (v4 began 2020-12-02, `docs/plan.md:191`), so domain shift. IEM 1-minute visibility coverage for those winters is **UNVERIFIED**: the repo notes IEM has no visibility in Nov–Dec 2020 (commit `978367a` message).
  5. **Score once.** Connor runs the scoring and commits the result whatever it shows.
- (b) is the only option with a realistic chance of adequate power before the fair. It costs Colab extraction time and needs G0/SRC clearance like every real-data step.

### Gaps
- The seed variance of `lgbm_aux_x` is unknown (single seed; subsample and extra-trees randomness, `challenger.py:156-159`).
- No power calculation specific to `lgbm_aux_x` exists.
- IEM 1-minute archive coverage before 2020 and station availability outside the v1 region were not checked.
- The unweighted share of the aux-stage "any collapse" positives that are lake-effect was not counted here.

---

## What is the single biggest threat to the project's scientific claims?

### Takeaway
**Target validity.** Every endpoint is scored against a rule-defined catalog that:
- failed its own precision gate four times;
- scored 0.62 on its only fresh, pre-registered check;
- was judged only by the AI that designed the rule, on the same radar product the rule reads;
- has unknown recall, and an event rate about 5× below published climatologies.

Its errors are structured (slow falls, lake regimes, broad shields, radar outages), so they can move method rankings, not just shrink absolute scores. A close second is the confirmatory design. The one registered claim (v1 > SSP in AP) was chosen after the gate failed and has about a 30–60% chance of reaching significance even if v1 is genuinely better. That makes "inconclusive" the modal outcome unless reading rules are fixed in advance.

### Cited Findings
- Precision evidence: 26/42 = 0.62 (0.47–0.75) fresh (`results/g1_report.md:204`). G1 failed 0.66 / 0.72 / 0.70 / 0.62 (`results/g1_report.md:249`). All 222 verdicts by Claude (`docs/isef/provenance.md:26`). The judge saw the composite the label uses (`results/g1_report.md:289`).
- Structured noise: slow-fall precision 20/36 = 0.56 ([LD] #1, citing `results/g1_report.md:220-223`). 8 radar-missing probable squalls are training negatives ([LD] #3). Lake-lee frontal squalls are demoted ([LD] #4).
- Label noise that tracks the inputs can flip which model wins (Northcutt et al. 2021 and Flora et al. 2025, as summarised in [MC] report line 23). Paired comparisons are protected only if the noise is neutral between methods ([MC] report line 21).
- Recall: never measured ([LD] #1). Event rate about 0.2 per site-winter vs about 1.2 published ([CR] lines 61-63).
- Confirmatory power and design: 3/5 (day blocks) and 2/5 (episode blocks) development winters would pass ([SP] #7). The endpoint was registered after being seen to pass on 2024–25 ([SP] #1). In practice it is one test against the SSP ([LD] #5).
- Remedies ready: the label-audit tool exists (`ai_log.md:51`; `docs/isef/label_audit_requirements.md`). The audit is open ([BH] row 7).

### Inferences
- The label threat outranks the power threat. A power problem produces an honest "inconclusive". A validity problem can make a clean pass mean "forecasts the rule's artefacts".
- A blind human audit of at least 50 frozen-label positives and a non-event sample, with precision and recall intervals, is the single highest-value step. It is also the step that most raises Connor's own authorship of the evidence ([CA] L2, L4).
- Even after the audit, claims should be worded as skill at forecasting "squall-like visibility collapses at ASOS sites with radar support" ([MC] report line 27), with the measured precision and recall attached.
- A third, non-statistical threat sits outside this audit's scope but affects whether any claim can be presented: most real-data work was run by an AI agent before G0 was confirmed (`docs/isef/provenance.md`; [CA] item 8).

### Gaps
- How far label noise would shift the v1 vs SSP comparison depends on whether the SSP or v1 is better at forecasting the false-positive types. The fast-fall subset keeps the method order (`analysis_dev.md`, cited in [LD] "What every reported number means"), but that subset was chosen after the verdicts. No independent check exists.
