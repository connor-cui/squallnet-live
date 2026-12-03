# Method critique: what to fix, in what order (2026-12-02)

AI-assisted (Claude), 2026-12-02, see `ai_log.md`. Connor asked for deep research on improvements and limits, and for subagents to critique the logic behind every decision. This file combines:

- **Research report:** `docs/research/reports/SquallNet method critique.md` (5 research notes in `docs/research/research_notes/SquallNet method critique/`).
- **Four adversarial code-and-document reviews:** `docs/research/critiques/`:
  - `label_data_leakage.md`
  - `model_training.md`
  - `statistics_preregistration.md`
  - `live_holdout_plan.md`

Round-2 numbers here are provisional (200 resamples). The decision runs had not finished when this was written.

## Verdict in one paragraph

**The data handling is clean.**
- No feature leakage was found: no feature can see past issue time, and the model has no radar, lake-temperature or 850 hPa inputs.
- The survival likelihood and all four physics directions are correct.
- Every "registered before" claim holds against the git timestamps.

**The weak points are elsewhere:**
- what the label really measures;
- how much the one confirmatory test can prove;
- a crash-unsafe holdout scorer;
- a model that ignores most of its extracted data and uses one HRRR snapshot for every lead time.

The holdout is scored once, so **everything in tier 1 must be settled before `holdout-score` runs.**

## Tier 1: before the holdout is scored (protects the one confirmatory test)

| # | Problem | Evidence | Fix | Who |
|---|---|---|---|---|
| 1 | **No human has ever checked the label.** All 222 hand-check verdicts were made by Claude on the same IEM radar composite the radar rule uses, after the rule's thresholds had been tuned on those verdicts. The only fresh, pre-registered round scored 0.62 (0.47–0.75). Recall was never measured. | `results/g1_report.md:5`, `results/stage2_audit_20261127.md:32`; critique `label_data_leakage.md` #1 | **Connor** judges, blind, ≥ 50 frozen-label events plus a sample of non-events, on a second radar source where possible. Report every absolute number as skill "against the rule-defined catalog", with the measured precision. | Connor |
| 2 | **The holdout scorer isn't crash-safe.** The "scored once" guard is the final JSON, written last. Tables and figures are written earlier. Fingerprints aren't checked, the NWS comparison is optional, and a `KeyError` on `brier_60` makes a successful run look like a crash. | `season.py:225, 253, 269`; `cli.py:654`; critique `live_holdout_plan.md` #2 | Write a start marker before computing, write all outputs at the end, check the prep fingerprints and the freeze-record hash of `freeze_basis.json`, make warnings mandatory, fix the KeyError, and rehearse the exact code path on 2024–25. | Claude (code), then Connor's OK |
| 3 | **The live-score command dropped the primary endpoint without an error** (`g2_attempt1.json`: thresholds on the old calibrator scale, and `revision_endpoints` returns `{}`). | `README.md:117`, `season.py:83-84, 179-180` | **README fixed (this commit).** Still to do: `weekly_score` must refuse any report whose hash isn't the freeze record's, and raise if the endpoint is empty. | Claude |
| 4 | **The holdout test is underpowered and nothing says so.** Its smallest detectable AP difference is about 0.064, against an expected v1 − SSP difference of 0.035–0.06, so it has roughly a 30–55 % chance to pass even if the model is better. "Beat all four baselines" is in practice one test against the SSP: HRRR visibility is near chance on this target. | critiques `statistics_preregistration.md` #2, `evaluation_design` note; development check: v1's interval clears the SSP in 3 of 5 winters | Before scoring, commit: a power statement; a decision table for every holdout/live outcome, including what "inconclusive" means; fixed-sequence testing (live tested only if the holdout passes, or a pre-declared combined holdout + live secondary); the claim worded as "beats all four". | Claude drafts, Connor approves |
| 5 | **The tuned LightGBM is missing from the confirmatory run.** The holdout and live comparator is the default LightGBM, which the project itself calls a strawman (AP 0.0065). | `pipeline.py:265`, `live.py:305` | Add `lgbm_tuned` (fitted on development winters only, with its fit recorded before scoring) as a pre-registered comparator in the single holdout run. | Claude, registered first |
| 6 | **Scoring treats unknowns and excluded events as "no squall".** Hours before non-strict onsets (lake-effect, missing radar, data-quality rejects) are scored as negatives. Baselines that alarm there are charged false alarms. | `dataset.py:115-116`, `radar.py:240`; critiques `label_data_leakage.md` #3–4, `labeling` note | Pre-register a **masked secondary scoring** (those hours left out, as the fast-fall subset already does) and report both. The label itself doesn't change. | Claude, registered first |
| 7 | **The documented label doesn't match the frozen code.** The gust rule is OR in `label.py:283-284` but AND in `label_freeze.md:18` and `plan.md:51`; 34 of 237 events (14 %) would fail under AND. | critique `label_data_leakage.md` #2 | A dated erratum (the code is the frozen definition), plus the AND rule as a sensitivity check. | Claude drafts; Connor's notebook entry |
| 8 | **The pre-registration lives only in AI-written files and local git.** `notebook.md` has no entries, and the tags aren't pushed. | critiques `label_data_leakage.md` #6, `statistics_preregistration.md` | Connor's dated notebook entries (label hash, G2 result, freeze, protocols). A public timestamp of the protocols (push or Zenodo) **only with Connor's OK.** | Connor |
| 9 | **No live-season analysis plan.** There is no fixed window (the freeze was Dec 2, the README says Dec 15), no data cutoff, no minimum-onset rule, no policy for HRRR/RRFS or sensor changes, and weekly runs would compute the primary endpoint about 15 times. | critique `live_holdout_plan.md` #3, #9, #12 | Commit one plan covering the window, the data pull date, "≥ 20 onsets on ≥ 8 days, else inconclusive", the change policy, and the rule that weekly runs are monitoring only. | Claude drafts, Connor approves |

## Tier 2: model improvements (development winters only; shadow models need their own registration)

Ranked by expected gain per unit of laptop time:

1. **Use the data already extracted.** The models train on 18 inputs: the 4 ingredients plus 14 METAR trigger features. HRRR reflectivity, snow type, visibility, the neighbourhood fields and earlier HRRR cycles are on disk but unused. Add:
   - regional "regime" summaries known at issue time (share of stations with SSP > 1, CSNOW or REFC ≥ 35 dBZ; the station's SSP minus the regional mean);
   - run-to-run HRRR agreement;
   - cheap derived fields (lapse rates, θe differences, gust factor, REFC peakedness).

   This aims straight at the false alarms that cluster on a few days. One check comes first: whether the "55 % of false alarms on 5 days" figure partly reflects random days weighted about 3×.
2. **Lead-time-matched ingredients.** Every segment now reads the HRRR snapshot nearest issue + 60 min (`features.py:183-207`), so 180 min cannot rank differently. Give each segment the ingredients valid at its own lead, through the same monotone curves, with a non-negative scale per ingredient per segment shrunk toward a shared value (12 parameters). `v2_seg` failed its registered mechanism check (Spearman rose, 0.990 → 0.992), which confirms the bottleneck is in the features, not the scale.
3. **A clean training recipe**, to replace scattered single fixes:
   - no weight decay on biases and offsets (or AdamW);
   - intercepts started at the observed base hazard;
   - pos_weight 1;
   - stratified or full batches (now about 0.36 positives per batch);
   - I-spline monotone curves (the current nets collapse to 1–3 effective units);
   - at least 3 seeds averaged in log-hazard space.

   Register it as **one** seed-averaged challenger, not many single-seed variants: changes under about 0.02 AP can't be detected on development data.
4. **Residual monotone LightGBM on the physics model's out-of-fold log-hazard** (`init_score`), with interaction constraints and the correction reported separately. This is the principled version of the 50/50 blend that already wins at 180 min. Run a quick test first: LightGBM with no cross-ingredient interactions shows whether interactions are what the physics model is missing.
5. **Hazard-form calibration (Platt on log cumulative hazard) for any shadow model.** It is the exact link for a grouped-time hazard model. The Brier-skill gain (−0.011 → +0.017 at 180 min) rests on 18 top-bin onsets and still needs an event-day bootstrap.
6. **Later, on Colab:** a hard-negative day sample (snowy, windy days with no squall; about 300 GB), and a re-extraction for gradient fields (frontogenesis, θe gradient) bundled with extra snow-belt stations.

**Skip:** co-teaching and other large-network noise-robust losses, Saerens prior-shift correction, isotonic or beta calibration, unshrunk per-station intercepts, and using Snow Squall Warnings to build labels (they are a baseline).

## Tier 3: reporting fixes (cheap, all from existing results)

- **AP summaries:** report the per-winter mean AP next to the registered pooled AP. Pooling separately calibrated folds pulls AP below every single winter's, and it reorders the candidates.
- **Bootstrap checks:** add episode-block (consecutive storm days) and unstratified bootstrap sensitivity checks. 27 of 85 event days follow another event day.
- **Comparison ledger:** keep one ledger of every development comparison (about 16 recipes and calibrators so far) with a project-wide Holm column. Label all of it exploratory.
- **Seed-noise margin:** recompute it from 5 seeds, not 1. Five seeds on one fold have an sd of about 0.006, the reference seed is the luckiest of the five, and v1's own two-seed ensemble fails the current margin.
- **HRRR baseline:** add an HRRR baseline shaped like the target (simulated reflectivity with snow type), so HRRR is not a strawman.
- **NWS comparison:** state that it is biased toward the model (warnings verified only at ASOS strict onsets, recall unknown). IEM warning verification exists only from October 2023.
- **Frozen model:** declare in advance that its top 180-min forecasts are expected to be overconfident by up to about 3×. Its calibrator is not changed.

## Corrections to what I wrote earlier

- **Label precision.** The documented estimate is 0.74–0.84, but it rests on Claude's own judgements. The only fresh pre-registered round gave 0.62. "About 70 %" was neither.
- **"Starting bias about 270× too high".** That ignored pos_weight. With pos_weight 20 the gap is about 13×.
- **Why pos_weight 1 failed.** I wrote "Adam ignores the loss scale" (protocol section 7). The cause is the size of the weight-decay penalty relative to the loss: at pos_weight 1 it is 2.7× the data term, against 0.15× at pos_weight 20. The decay also applies to the intercepts, which hid the true baseline inside the ingredient curves. The fix that worked (weight decay ÷ 20) is unchanged.
- **The horizon fix (`v2_seg`).** It did not do what it was registered to do. See tier 2, item 2.
- **Round 1 decision run.** None exists yet: it ran out of memory on 2026-12-02 and must be rerun. The round-2 decision run is in progress.

## What stays as it is

- The frozen live model, its calibrator and the 2025–26 holdout files: unchanged and unopened.
- One reviewer's directory listing printed the holdout folder's file names. They are already listed in `results/holdout_prep_record.md`. Nothing was opened.
- Any change to a recorded `notebook.md` decision, any push or publication, and the holdout scoring itself need Connor's OK.
