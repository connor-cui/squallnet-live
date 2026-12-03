# Statistics and pre-registration integrity: an adversarial review

AI-assisted (Claude), 2026-12-02, see `ai_log.md`. This review reads like a methods referee, or an ISEF judge who checks pre-registration. It was written read-only. The only new numbers come from a small reviewer check on development winters (`percheck.py`, kept in the session scratchpad and not part of the project). They are labelled as reviewer checks, not results. Nothing in `data/holdout_2025_26/` was opened.

Sources read:
- `CLAUDE.md`, `docs/stages.md`, `docs/plan.md` §7;
- `results/g2_attempt1_review.md`, `results/g2_attempt2_review.md`, `results/stage2_revision_protocol.md`, `results/freeze_basis_review.md`, `results/holdout_prep_record.md`;
- `results/challengers/protocol.md` §1–8 and every `compare_*.json`, `results/diagnostics/analysis_dev.md`;
- `src/squallnet/evaluate.py`, `challenger.py`, `season.py`, `live.py` (`verify_frozen`, `CODE_FILES`), `models/frozen/freeze_record.json`;
- `git log` (60 commits) and file modification times.

---

## Summary verdict

The project's integrity machinery is better than most student and many published projects. It has a hash-pinned protocol, a scorer that refuses to run twice, a refusal guard on the holdout, an honest G2 failure record, and registrations that are timestamped before results in every case checked. The weaknesses are not cheating. They are four things a skeptical statistician would press on:

1. **The confirmatory endpoint was chosen after it was seen to work.** That is acceptable only if the write-up frames it as a new hypothesis generated on 2024–25 and tested on fresh data. The four-baseline "success" rule is also effectively one test, because three of the baselines have essentially zero ranking skill.
2. **The development statistics are less precise than they look.** The bootstrap treats days as independent, but storms span consecutive days and UTC midnight. It treats fitted models as fixed, so seed noise is ignored. The pooled leave-one-winter-out AP is not a pure ranking measure. The non-inferiority margin is smaller than the noise: v1's own two-seed ensemble fails it.
3. **Multiplicity accumulates across adaptive rounds.** About 16 recipes and calibrators have been compared with v1 at two horizons, each round designed after seeing the last one. Per-round Holm does not control that. The one "better" claim so far (the blend at 180 min) comes from the least protected family.
4. **Some loose ends could still let choices in.** The scoring code (`season.py`, `report.py`) is not hash-pinned. The thresholds file is not checked against the freeze record at scoring time. There is no rule for a crashed holdout run, and no rule for combining holdout and live outcomes.

A fifth point matters most for planning (weakness 7, which is ranked critical). On the five development winters, v1 beat the SSP in every winter by a similar margin. Yet the registered single-winter test would have passed in only **3 of 5 winters (2 of 5 with storm-episode blocks)**. A holdout failure is therefore quite likely even if the model is genuinely skilful, and that has to be said before the holdout is scored, not after.

None of these is fatal, and all can be fixed before the holdout is scored.

**Order of severity:** 1 and 7 are critical. Then come 2, 3, 4, 5, 6 and 8, which are major, and 9, which is major for small winters. The rest are minor. The sections keep the numbering in which they were written.

---

## Ranked weaknesses

### 1. CRITICAL: the AP endpoint was registered after seeing that it passes on the failed winter, and the "four baselines" rule is weaker than it sounds

**Evidence**
- `results/stage2_revision_protocol.md` §2 (commit `b13541b`, 2026-11-30 19:20) motivates AP partly with this sentence: "With 45 onsets, the paired average-precision difference already excludes zero against every baseline." That observation was made on 2024–25, the winter G2 failed on.
- The same document also re-selects the network:
  - it chooses model v1, which failed G2 attempt 1, over C3, the model the attempt-2 protocol had selected;
  - the reason given is that v1 "ranks best on both development winters" (AP 0.052 vs 0.015 on 2024–25);
  - Platt scaling and both thresholds are then refitted on 2023–25.

  So 2024–25 informed the endpoint, the model, the calibrator and the thresholds.
- `CLAUDE.md` fair-test rule: "The live model is the exact model that passed G2." No model passed, so this rule could not be met as written. That is a protocol deviation, not just an amendment.
- The HRRR VIS baselines have essentially no ranking skill on this endpoint:
  - pooled development AP is 0.0001–0.0002, against an event rate of about 0.00017, so their lift is 1–3× (`analysis_dev.md` §1: lift 3×);
  - v1 − HRRR VIS has a development CI of [+0.018, +0.064] on every fold set (`compare_*.json`).

  In practice the intersection-union rule ("beat all four") reduces to one test: v1 against the SSP. The SSP is the only baseline with real ranking skill (about 83× lift).
- The confirmatory LightGBM is the frozen `gbm.pkl`, the default model that `analysis_dev.md` §2(c) itself calls "a strawman comparison" (AP 0.0065). The fair comparator, `lgbm_tuned`, has a pooled development AP of 0.042, above v1's 0.038. It is not in the holdout scoring at all.

**Why a judge cares.** "You changed the success criterion after failing, to one you already knew you passed" is the first thing a pre-registration-minded judge will say. Beating HRRR visibility on a ranking metric is close to guaranteed: HRRR VIS is a gridded visibility forecast, not a ranking score. Beating a known-weak GBM is not evidence either.

**Fix**
- Use this framing in every write-up, and have Connor say it in his own words:
  > *The pre-registered test (CSI at 60 min, Gate G2) failed on both attempts. Analysis of the failed winter suggested the model ranks events well but its alarm threshold does not carry over. From that analysis we formed a new hypothesis, that the model ranks squall onsets better than the SSP and HRRR visibility (average precision). We registered it on 2026-11-30, before the 2025–26 holdout or any live forecast existed. Because the hypothesis came from 2024–25, that winter is not evidence for it. Only the holdout and the live season test it.*
- Report these five things together:
  1. the G2 failure, as the first result;
  2. the dates and commits of the switch (`b13541b`, `c142dac`, `a3ec0f6`);
  3. that v1 was re-chosen over the attempt-2 selection using 2024–25;
  4. the holdout CSI at both operating points, whatever it shows;
  5. AP lift over the event rate, so a reader can see that an AP of 0.04 means roughly 4 % average precision.
- Report the four primary comparisons separately, and say plainly that the HRRR VIS comparisons are near-certain. The informative test is the one against the SSP.
- Before the holdout is scored, pre-register `lgbm_tuned` (recipe fixed as it is now, trained on 2020–24 with 2024–25 or 2023–24 as validation) as a **key secondary comparator in the same single holdout run**. Report the result whatever it is. This is the one chance to have a fair machine-learning comparator on untouched data. The stated test is "v1 non-inferior to `lgbm_tuned` with margin X", with X fixed now.
- Add a dated protocol-deviation note: "No model passed G2. The frozen model is the freeze basis of `stage2_revision_protocol.md`, not a G2-passing model."

### 2. MAJOR: the multiplicity across rounds is not controlled, and the presentation invites cherry-picking

**Evidence**
- Round 1 had six candidates (§3), round 2 five (§7), and section 8 four calibrators plus a blend. Each forms its own Holm family. The blend is a "one-member family, so there is no Holm correction" (§8).
- Each round was designed after seeing the previous one, as `protocol.md` §7 and §8 say. That makes the process sequential and adaptive, not a fixed set of families.
- The blend was registered at 14:29 (`9ebc752`), after the panel (`panel_dev.json`, 13:07) had shown v1's and LightGBM's per-winter AP. Those showed complementary winners: v1 is better in 2020, 2022 and 2024, and LightGBM in 2021 and 2023. An equal average of two models with complementary fold winners is very likely to beat v1 in at least 3 folds. "Registered before computed" is true, but the inputs that largely decide the outcome had already been seen.
- The headline commit message `5daae75` reads "blend better at 180 min". The CI is [+0.002, +0.018], at the key-secondary horizon, from the uncorrected family. Counting about 16 comparisons at 180 min, a Holm threshold would need p ≤ 0.003. A CI lower bound of 0.002 on a skewed bootstrap is far from that.
- No round-1 decision run exists. `compare_all.json` with `decision_run: true` and 2,000 resamples is missing. Every round-1 and round-2 file is `PROVISIONAL` with 200 resamples. With 200 resamples, the smallest non-zero p is 0.01 and Holm's first threshold for six members is 0.0083, so the provisional Holm verdicts cannot pass anything.
- Round-2 results (five `compare_r2_*.json` files) exist but are **untracked in git**, and `analysis_dev.md` §6 still says "Fitting". The provisional numbers falsify most of the registered mechanism checks (see weakness 6). That needs to be written up now, not left in untracked files.

**Why a judge cares.** Sixteen tries with one "win" at the secondary horizon is exactly what multiplicity corrections exist for. A judge who counts the tries will discount the win. A judge who finds untracked results will ask what else was not committed.

**Fix**
- Commit the five `compare_r2_*.json` files now, unchanged, with a message saying when they were produced.
- Run the round-1 decision run and the round-2 decision run exactly as registered. Commit them before writing any interpretation.
- Add a **development ledger** table (`results/challengers/ledger.md`). It has one row per recipe or calibrator ever compared with v1, including crashed and stopped ones (`v1@5`), with these columns:
  - round, registration commit, ΔAP at 60 and 180 min with 95 % CI, folds won;
  - per-round Holm p, and a **project-wide Holm p** across every row at that horizon;
  - the registered mechanism check and whether it passed.

  Present only the ledger, never a selected subset.
- Pre-register this sentence: "All challenger results are exploratory. The only confirmatory evidence for any challenger is a live-season shadow model with its own registration." Remove "better" from the blend's headline. Use "CI above zero at 180 min, uncorrected; not significant after correcting for the 16 development comparisons", or whatever the project-wide Holm actually gives.
- Label the blend as a **data-informed hypothesis**: it was formed after its components' per-winter results were seen.

### 3. MAJOR: the day bootstrap ignores multi-day storms and has few, very unequal clusters

**Evidence (reviewer check on `data/processed/catalog_final.parquet`, development winters)**
- The 237 strict onsets fall on 85 event days. **27 of those 85 event days are the day after another event day**, so about a third of event days belong to multi-day episodes.
- 28 % of onsets fall between 21 and 03 UTC, so evening squall lines are often split across two "independent" UTC days.
- Each winter has only **10–21 event days**. The top two days carry **34–50 %** of a winter's onsets (2020–21: 10 days, 2 days carry 50 %). One day has 22 onsets.
- `evaluate.day_bootstrap` (`evaluate.py:207–224`) and `FastAPBootstrap` (`challenger.py:345–406`) resample single UTC days. Resampling whole days does correctly handle the correlation across stations on the same day, which is good.
- **Day-block versus episode-block CIs (table under weakness 7):**
  - chaining consecutive event days leaves only 8–13 episodes per winter;
  - it lowers the lower bound of v1 − SSP in 4 of 5 winters;
  - it flips 2022–23 from passing (+0.0003) to failing (−0.0009).

  The effect is modest, but it decides borderline cases.

**Why a judge cares.**
- Splitting one storm into two "independent" days makes intervals too narrow.
- With roughly 18 clusters dominated by two, percentile-bootstrap coverage is known to fall below its nominal level.
- The effective sample size is event days, not 45 onsets.

**Fix**
- Pre-register, before the holdout, a sensitivity analysis with an **episode-block bootstrap**: consecutive event days are chained into one block. A 12:00–12:00 UTC day boundary would be a further check.
- Pre-register a **leave-one-event-day-out check** for the primary endpoint, worded as "the conclusion holds after removing the single most influential day". Report the minimum Δ over all deletions.
- Report the number of event days and episodes alongside every CI.

### 4. MAJOR: the outcome-based bootstrap strata are kept for the holdout, although the project's own audit rejected them for the live season

**Evidence**
- `season.py:123–125` and `plan.md` §7 use one stratum in the live season: "strata taken from outcomes made intervals too narrow".
- The development runs, G2, the challenger runs and the holdout all keep event-day and non-event-day strata (`evaluate.py:216–222`).
- The holdout is a day sample: event days are taken with certainty, plus 40 random non-event days (seed 20261202, `holdout_prep_record.md`), each weighted about 3×.

**Assessment.** For a stratified day sample, resampling within strata is correct for the design. The strata really are part of the sampling. But the CI is then **conditional on this winter's number of event days**. It says nothing about how a quieter or more active winter would come out, and it is narrower than an unconditional interval. The live season, by contrast, is unconditional. The two kinds of interval are not comparable, and the write-up does not say so.

**Fix**
- Keep the stratified interval as registered. Add this wording: "intervals for the holdout are conditional on its observed event days (design-stratified bootstrap). Live-season intervals are unconditional."
- Add an **unstratified weighted day bootstrap** as a pre-registered sensitivity for the holdout primary (the weights travel with their days).
- Because AP's false-alarm mass on non-event days rests on only 40 sampled days (and `analysis_dev.md` §3 found 55 % of false alarms fall on 5 days), state that the sampled-day variance is included in the interval but rests on 40 days.

### 5. MAJOR: pooled leave-one-winter-out AP mixes ranking with cross-fold calibration and is not the same estimand as the confirmatory endpoint

**Evidence**
- v1's pooled 60-min AP is 0.0381, **below every fold's AP**: 0.068, 0.060, 0.039, 0.049 and 0.052, with a simple mean of 0.054 (`compare_s0_seednoise.json`).
- Pooling puts together five score scales from five separately fitted Platt maps, and five base rates. A fold's top-ranked false alarms can then outrank another fold's onsets. Forman & Scholz (2010, *SIGKDD Explorations* 12(1)) describe the same effect for pooled AUC.
- Direct proof that the endpoint is not ranking-only: calibrator (c) is strictly increasing within each fold, yet it raises pooled AP from 0.0381 to 0.0390 (`analysis_dev.md` §5, "because the folds combine better"). A pure ranking metric could not change.
- The choice of estimator reorders candidates (reviewer arithmetic from the `per_fold_ap` fields):

  | Recipe (60 min) | Pooled AP | Mean of per-fold AP |
  |---|---|---|
  | v1 | 0.0381 | 0.0537 |
  | `v2_pw1_wd` | 0.0396 | **0.0608** (highest) |
  | `lgbm_tuned` | 0.0422 | 0.0581 |
  | blend | 0.0423 | 0.0574 |
  | `v2_full` | **0.0427** (highest) | 0.0543 |
  | `v2_prior` | 0.0417 | 0.0504 (below v1) |
- Inconsistency: `folds_won` uses raw per-fold scores (`challenger.py:470`), while the pooled AP uses calibrated scores with a running maximum across horizons.
- The confirmatory endpoints are each **one winter scored with one calibrator**. Their development analogue is per-fold AP, not pooled AP.

**Why a judge cares.** Pooled AP as the primary is a defensible pre-registered choice, and it was registered. But it measures "ranking plus calibration stability across winters". Reporting only that number hides that the conclusion depends on the estimator.

**Fix**
- Keep pooled AP as the registered primary. Add, as a pre-registered co-report, the **mean of per-fold AP** with a bootstrap that resamples days within each winter and averages the five fold APs. Also report the per-fold paired differences, as five numbers.
- Compute `folds_won` and the per-fold numbers on the same (calibrated) scores as the pooled AP, or state the difference.
- In the write-up, say which estimand each number answers: "expected AP in one new winter" (per-fold mean) versus "AP over five winters scored as one stream" (pooled).

### 6. MAJOR: the seed-noise non-inferiority margin is arbitrary and smaller than the noise, and the bootstrap ignores training randomness

**Evidence**
- m = max(0.005, |AP(v1#1) − AP(v1)|). The observed seed difference is 0.0004 (`compare_s0_seednoise.json`), so **m is entirely the 0.005 floor**, which no document justifies.
- One alternate seed is a single draw. Per-fold seed differences reach 0.012 (2020 fold: 0.0683 vs 0.0563).
- The reviewer check read the five cached v1 seeds for the 2020 fold. These are the stopped `v1@5` fits, read for this review only and used for no decision:
  - their AP was 0.0683, 0.0563, 0.0612, 0.0636 and 0.0535, with a standard deviation of 0.0059;
  - **the reference seed 0 is the luckiest of the five.** Comparing every candidate with a lucky single-seed reference biases `folds_won` and ΔAP against the challengers in that fold;
  - two seed SDs (about 0.012) is more than double the margin.
- **v1@2, v1's own two-seed ensemble, fails non-inferiority to v1 at 60 min**: the CI is [−0.0057, +0.0020] and its lower bound is below −0.005.
- The paired CIs between closely related recipes are about ±0.010–0.015 (for example `v2_prior` [−0.0101, +0.015], `v2_pw1_wd` [−0.0102, +0.0099]). With m = 0.005, no realistic candidate can ever be "non-inferior", so "no detectable difference" is the expected verdict for everything.
- The bootstrap resamples test days with the fitted models held fixed (`challenger.py:465–482`). The question being asked is whether recipe A beats recipe B, but each recipe is one seed. Seed variance, the Bouthillier et al. (2021) point, is not in the interval.
- Round 2's registered checks, applied to the provisional files:

  | Candidate | Registered check | Provisional outcome |
  |---|---|---|
  | `v2_prior` | non-inferior at 60 min | **fails** (lower bound −0.0101) |
  | `v2_pw1_fix` | better than `v1_pw1` | **fails** (0.0138 vs 0.014; worse than v1) |
  | `v2_pw1_wd` | non-inferior | **fails** (lower bound −0.0102) |
  | `v2_pw1_wd` | better than `v2_pw1_fix` | **no paired test exists** (the harness compares only with v1) |
  | `v2_seg` | better than v1 at 180 min | **fails** (CI [−0.0024, +0.0046]) |
  | `v2_seg` | Spearman(p60, p180) lower | not computed in the JSON |

**Why a judge cares.**
- A non-inferiority margin has to be fixed in advance on substantive grounds. A floor value that binds every time is effectively arbitrary.
- A margin a model cannot pass against itself certifies nothing.
- Mechanism claims such as "weight decay was the cause" are going to be made from point estimates, because the registered paired test was never implemented.

**Fix**
- Re-justify m in a dated amendment, before any decision run. Use effect preservation: for example, m = 25 % of v1's development advantage over the SSP (0.25 × 0.032 ≈ 0.008). Or estimate the seed SD from at least 3 seeds and set m to two seed SDs. Say plainly that the decision runs will be read with the new m, and report the old-m verdicts as well.
- Fit at least 3 seeds for v1 and for any candidate that might be proposed as a shadow model. Compare seed-averaged predictions. Alternatively, add the between-seed variance to the bootstrap variance (a Nadeau–Bengio style correction).
- Implement candidate-versus-candidate paired tests for the registered mechanism checks (`v2_pw1_wd` vs `v2_pw1_fix`, `v2_pw1_fix` vs `v1_pw1`) and the Spearman check. Report every check as passed or failed. Write up now that most of the round-2 hypotheses are provisionally falsified.

### 7. CRITICAL (second in importance after weakness 1): the primary endpoint has about a coin-flip chance of success on one winter, and nobody has said so

**Reviewer check (development winters only, single-seed v1 raw scores within each winter, 500 day resamples)**

The model scores reproduce the `per_fold_ap` values in the JSON files exactly (0.0683, 0.0598, 0.0394, 0.0487, 0.0521), which checks the script.

| Winter | Onsets (60 min) | Event days / episodes | v1 − SSP AP | 95 % CI, day blocks | 95 % CI, episode blocks | Bootstrap bias of v1 AP |
|---|---|---|---|---|---|---|
| 2020–21 | 18 | 10 / 8 | +0.047 | **−0.015 to +0.246** | **−0.007 to +0.191** | **+0.027 (+40 %)** |
| 2021–22 | 61 | 24 / 13 | +0.050 | +0.010 to +0.089 | +0.007 to +0.081 | +0.001 |
| 2022–23 | 35 | 18 / 11 | +0.035 | +0.0003 to +0.096 | **−0.001 to +0.077** | +0.001 |
| 2023–24 | 41 | 18 / 13 | +0.042 | **−0.002 to +0.104** | **−0.003 to +0.103** | −0.002 |
| 2024–25 | 45 | 18 / 13 | +0.047 | +0.018 to +0.107 | +0.017 to +0.085 | +0.004 |

How to read the table:
- **The primary endpoint would have passed against the SSP in 3 of 5 development winters with day blocks, and in 2 of 5 with episode blocks.** The HRRR VIS comparisons pass in every winter, so this is the whole primary test.
- This happens even though v1 beats the SSP by a similar margin (+0.035 to +0.050) in every winter. The skill is consistent, but one winter cannot always show it.
- The quiet winter (10 event days) gives a useless interval. Its bootstrap mean AP sits 40 % above the point estimate, so a percentile interval is not trustworthy there.
- On the same data, `lgbm_tuned` beats v1 in 2021–22 and 2023–24. In 2023–24 the CI of v1 − `lgbm_tuned` is −0.071 to +0.0002.

In plain terms: **if v1's development skill carries over unchanged, the pre-registered primary endpoint still has only about a 40–60 % chance of success on the holdout.** The same holds for each live season of similar size.

**Why a judge cares.** A single winter with 10–20 event days may simply not have the power to exclude zero against the SSP, even if the model is truly better. If the holdout fails, the project needs to have said in advance whether that was likely and what it would mean.

**Fix (register before the holdout is scored)**
- **A power statement.** Connor reruns the check above as a recorded script and commits the wording first:
  > "On the five development winters, the per-winter paired AP CI against the SSP excluded zero in 3 of 5 winters (2 of 5 with episode blocks). We therefore expect roughly a 40–60 % chance of primary success even if the model's development skill holds. A holdout failure would not by itself show that the skill is absent."
- **A replication framing, not a single-winter verdict.** The point estimate of v1 − SSP was positive in 5 of 5 development winters. Pre-register as a key secondary the *sign and size* of Δ on the holdout and in the live season. For example, a pre-registered meta-analytic statement: "the point estimate is positive and within the development range". Then a near-miss on the CI is not read as "no skill".
- **A decision table for the combined outcomes:**

  | Holdout primary | Live primary | Conclusion |
  |---|---|---|
  | pass | pass | replicated |
  | pass | fail | not replicated; report both |
  | fail | pass | report both, without pooling |
  | fail | fail | no support |

  State which one is the "main result" in each case. `stage2_revision_protocol.md` §4 covers only a holdout failure.
- **Order of claims:** 60 min first, then 180 min. A 180-min success with a 60-min failure is reported as secondary only.
- **Other threats, each with a rule stated in advance:**
  - **HRRR or RRFS changes mid-season.** These affect the model's inputs and two of the baselines at the same time. Log the date, score before and after separately as a secondary, and keep the primary on the whole season.
  - **Label lag and revisions.** IEM 1-minute data arrives about 4.5 days late and can be back-filled. Freeze each weekly score's input files by hash, and run the final season score once, on a stated date after March 31 plus the lag.
  - **Uptime gaps.** Rows missing for any method are dropped for all of them. If outages cluster in stormy weather (HRRR latency, Actions load), the scored set is selected on the outcome. Report onsets that had no on-time forecast at all as a separate count, and add a sensitivity that treats those hours as misses for the model only.
- **Quiet-winter rule:** if the holdout or live season has fewer than N event days (N fixed now, for example 8), report the result as underpowered, give the CI, and draw no pass or fail conclusion.

### 8. MAJOR: the holdout scorer still has gaps where choices could leak in

**Evidence**
1. `holdout_score` (`season.py:217–272`) and `weekly_score` (`season.py:175–214`) check the G2 report's model hash and its protocol hash. They **do not** check the report file's own hash against `freeze_record.json` → `g2_report_sha256` (`6bdcd1cb…`, which currently matches `freeze_basis.json`). A different JSON with the same model hash, protocol hash and `basis` field would be accepted. That file carries the thresholds for every secondary CSI, POD, FAR, lead-time and bias-3 result.
2. `verify_frozen` hashes `CODE_FILES` (`live.py:51`). That set includes `evaluate.py` and `dataset.py`, but **not `season.py` or `report.py`**. `season.py` holds the success rule, the row-dropping (`dropna` over every method) and the endpoint definitions. These could be edited before scoring without any check firing. Labelling and catalog code is also outside the hash, although the catalog file fingerprints in `holdout_prep_record.md` cover the holdout catalog itself.
3. The "scored once" guard is only `out.exists()` (`season.py:226`). `report.full_report` writes tables to `results/tables/` (line 253) **before** the JSON is written (line 271). A crash after line 253 leaves visible holdout outputs and allows a rerun. No rule covers that case.
4. The result JSON does not record the git commit of the scoring code.

**Why a judge cares.** "Scored once" is the project's strongest claim. Each of these gaps lets a later reader ask "how do we know?"

**Fix**
- In `holdout_score` and `weekly_score`, refuse unless `sha256(g2_report_path) == freeze_record["g2_report_sha256"]`.
- Before scoring, tag the scoring commit (for example `holdout-scorer`). Record `git rev-parse HEAD`, a clean-tree flag and the hashes of `season.py` and `report.py` in the result JSON. Alternatively, add those files to a separate `SCORER_FILES` hash that is checked at run time.
- Write a "holdout started" marker file and commit it *before* computing anything.
- Pre-register a crash rule: "If the run stops after any holdout output is written, those outputs are kept and committed, the crash and its fix are logged with the diff, and the rerun changes nothing except the fix."

### 9. MAJOR for small winters, MINOR otherwise: the percentile CI and the p-value convention for AP

**Evidence**
- AP is bounded, skewed and nonlinear. The bootstrap distributions are visibly off-centre. For v1#1 − v1 the point is +0.0004 but the CI is [−0.008, +0.0041]. For v1 itself the point is 0.0381 and the CI [0.018, 0.064].
- In the quiet 2020–21 winter (10 event days), the bootstrap mean of v1's AP is **0.095, against a point estimate of 0.068**, a bias of +40 %. The interval for v1 − SSP runs from −0.015 to +0.246. In winters with 18 or more event days the bias is at most 0.004. A quiet holdout or a short live season would sit in the regime where the percentile interval is unreliable.
- The p-value is p = 2 × share(Δ ≤ 0) (`challenger.py:481, 510`). That is the percentile-test p, consistent with the two-sided percentile CI, and it is acceptable for Holm. But:
  - it can be exactly 0, so it should be reported as (k + 1)/(B + 1);
  - with B = 200 it cannot reach Holm's thresholds;
  - non-inferiority and "worse" verdicts are not adjusted;
  - the reported CIs are not Holm-adjusted while the verdicts are, so a reader sees an "above 0" CI with a "not confirmed" verdict.

**Fix**
- Report BCa or basic-bootstrap intervals alongside the percentile intervals for the primary and the decision runs. Flag any case where the sign conclusion differs.
- Use (k + 1)/(B + 1).
- Show Holm-adjusted p-values next to the unadjusted CIs.
- For the primary against the SSP, the margin is large enough that this will not matter. For challenger non-inferiority it does.

### 10. MINOR: the section 8 calibrator rule has open ends

**Evidence**
- Two variants passed. The tie-break, (c) over (d), was chosen after the results and is disclosed (`analysis_dev.md` §5).
- The rule uses point estimates of pooled log loss with no uncertainty. The differences are in the fourth significant figure (0.000475 vs 0.000472).
- "AP does not fall by more than m" also uses point estimates.
- Part of (c)'s AP gain comes from the pooling artefact described in weakness 5.

**Fix**
- Add a paired day-bootstrap CI for the log-loss differences.
- Register a tie-break rule now for any future calibrator choice: strictly increasing first, then lower log loss.
- Report that the (c)/(d) choice was made after the results.

### 11. MINOR: secondary operating point (b) is at risk of being promoted after the fact

**Evidence.** `analysis_dev.md` §2(a) says "(b) is the one that transfers". The revision protocol says neither operating point is used to claim a win.

**Fix.** Add one line to the plan: "Operating point (b) stays secondary on the holdout and in the live season, whatever the development panel showed."

### 12. MINOR: provenance gaps

- Analysis scripts live outside the repository: `D:\claude\scratch\diag_threshold_power.py`, `run_diagnostics.py`, `run_calibration_blend.py`, `holdout_chain_*.py`. The evidence behind the AP switch and section 8 therefore cannot be reproduced from a clone.
- `protocol.md` §1 cites `compare_reference.json`, which is not in `results/challengers/`.
- The research report cited as the source of the metric choices (`docs/research/reports/Rare event forecast diagnostic metrics.md`) is untracked, so its timing cannot be shown.
- `v1@5` was stopped under the open-ended rule "run only if time allows" (§3), and 3 of its fits sit in the cache.

**Fix**
- Copy the scripts into `scripts/dev/` and commit them.
- Commit the report and fix the `compare_reference.json` reference.
- State in the ledger that `v1@5` is permanently "not run" for round 1, and that any later run is a new registration.

---

## What is done well

- **Registrations precede results in every case checked:**
  - Revision protocol `b13541b` (11-30 19:20) → code `c142dac` (19:26) → freeze-basis run, whose output folder is time-stamped `20261201T002708` UTC (19:27 EST) → commit `a3ec0f6` (19:28).
  - Challenger protocol `2385a7c` (01:10) and amendment `94cdca6` (01:22) come before the first challenger result (`compare_s0`, run 07:30 UTC = 02:30 EST).
  - Round 2 (`eb2c950`/`fd73053`, 12:45–12:47) comes before the first round-2 result (`v2_full`, run 23:44 UTC = 18:44 EST).
  - Section 8 (`9ebc752`, 14:29) comes before `calibration_blend.json` (16:25).
  - Neither protocol file has been edited after its registration: `git log` shows additions only. The hash of `stage2_revision_protocol.md` matches the `protocol_sha256` in `freeze_basis.json`.
- **The G2 failure is reported as it is,** twice, with "the criterion was pre-registered and is not changed after the fact". Its power limitation was diagnosed without changing the test.
- **The scorer enforces the protocol:** it refuses a second holdout run, refuses a model that is neither G2-passing nor the hash-matched freeze basis, verifies the frozen files and the forecasting-code hash, and `challenger.py` refuses the holdout and live winters (`_guard`).
- **The holdout was prepared blind:** counts are hidden, the day-sample seed was fixed before anything was seen, and the files are fingerprinted.
- **The family includes crashed and unrun members with p = 1,** and the family is hard-coded. That prevents quietly shrinking it.
- **Same rows for every method, and a paired bootstrap from the same resamples.** HRRR VIS is scored at three neighbourhoods so it is not a strawman, and the high-confidence label subset is scored alongside the full label.
- **The live season uses one stratum,** having recognised that outcome strata narrow intervals.
- **Exploratory and confirmatory work are separated in language throughout,** and a challenger can never replace the frozen model.
- **The reasoning is honest:** the default LightGBM is identified as a strawman, and the ranking-versus-threshold diagnosis is sound.

---

## Before the holdout is scored: checklist

1. Add the reframing paragraph and the protocol-deviation note (weakness 1).
2. Pre-register `lgbm_tuned` as a key secondary comparator in the single holdout run (weakness 1).
3. Pre-register the episode-block bootstrap, leave-one-day-out and unstratified sensitivities (weaknesses 3 and 4).
4. Pre-register the per-fold-mean co-report for development work (weakness 5).
5. Write the power statement, the decision table and the quiet-winter rule (weakness 7).
6. Make the scorer fixes: check the thresholds-file hash, record the scorer commit, write a start marker, adopt the crash rule (weakness 8).
7. Commit the round-2 JSONs, the scripts and the report. Run the round-1 and round-2 decision runs. Write the ledger with project-wide Holm (weaknesses 2 and 12).
8. Re-justify m with a dated amendment, and add multi-seed comparisons for any shadow candidate (weakness 6).
