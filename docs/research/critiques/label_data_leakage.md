# Adversarial review: label, data and leakage

AI-assisted (Claude), 2026-12-02, read-only review written as a strict referee / ISEF judge with a meteorology and ML background. No project file other than this one was changed. Nothing under `data/holdout_2025_26/` was opened. No training was run. The numbers marked **[checked]** come from small read-only Python snippets on the 2020–21 to 2024–25 development data (`catalog_final.parquet`, `features_2020..2024.parquet`, `day_sample.csv`, cached 1-minute and METAR files). They are review checks, not project results.

## Bottom line

The leakage engineering is careful: features cannot read data from after the issue time, and the label is not built from any model input. The weak point is the **label's validity**. The label failed its own pre-registered gate (G1). Its precision was never checked by a human: the AI that designed the radar rule judged it, using the same radar images the rule uses. Its recall was never measured. Every reported number should therefore be read as "skill at forecasting this rule-defined event", not "skill at forecasting snow squalls".

Three concrete defects are also worth fixing or disclosing before any holdout or live number is reported:
1. The frozen documentation states a different gust rule from the frozen code.
2. Missing radar is scored as "no squall", against the project's own rule.
3. The HRRR-visibility comparison is close to a strawman for this target.

---

## Ranked flaws

### 1. CRITICAL: the label's validity rests on AI judgment of the same radar product, after a failed gate

**Evidence**
- The verdicts were made by Claude, not Connor or any human:
  - `results/g1_report.md:5` ("judged blind ... by Claude");
  - `docs/handcheck_criteria.md:3`;
  - `results/stage2_audit_20261127.md:32` ("All 222 judged events were judged by Claude").
- The radar rule's thresholds were chosen on 180 events that the same judge had rated (`docs/handcheck_criteria.md:80,96-99`). The judge then rated round 4 from panels of the same IEM N0Q composite that the rule reads (`results/g1_report.md:289`: "The judge sees the same composite the label uses").
- The verdict criteria are the rule restated in words: "narrow, organized band", "not a broad shield" (`docs/handcheck_criteria.md:13-20`). The rule's numbers are the same idea: ≥ 15 % echo in the 10 km disk and ≤ 40 % in the 100 km disk (`src/squallnet/radar.py:248-252`).
  - So the hand checks are partly a self-consistency check of one judge against a numerical version of that judge's own criteria.
- G1 failed all four times: 0.66, 0.72, 0.70 and 0.62 (`results/g1_report.md:249`).
  - The only pre-registered fresh test, round 4, gave 26/42 = 0.62 (95 % interval 0.47–0.75; `results/g1_report.md:204`).
- The headline "0.74–0.84" precision has weak support:
  - It re-weights round 4 by fall-time stratum. The fast stratum holds only 6 fresh events (`results/g1_report.md:225-238`).
  - It rests on an assumption the report itself calls untestable (`:238`).
  - It describes the 244-event label, not the frozen 237-event label. Under the frozen label the raw round-4 figure is 24/37 = 0.65 (`results/stage2_lake_final.md:52`).
- Only label positives were ever judged, so the label's **recall** (real squalls it misses) is unknown. Flaws 3 and 4 show recall is below 1 for known reasons.
- The fast-fall "high-confidence subset" was chosen after the round-4 verdicts had been seen (`results/g1_report.md:256`). Its 0.89 precision is mostly in-sample.

**Why it matters**
- Every endpoint (AP, CSI, POD/FAR, lead time, the NWS comparison) is scored against this label.
- If about 1 in 4 to 1 in 3 "events" are broad shields, lake bands or fog, then:
  - absolute skill numbers mean "skill at forecasting the rule";
  - the noise is structured, not random. False positives cluster in slow-fall events (`results/g1_report.md:220-223`: 20/36 = 0.56 precision for slow falls) and in lake-shore regimes. A method can therefore gain or lose by being good at forecasting the false-positive type.
- A judge who asks "who confirmed these are squalls?" currently gets the answer "an AI, looking at the images its own rule reads". In a judging interview that is a critical weakness, even though the procedure was honest and blinded.

**Fix**
- Before scoring the holdout, Connor judges blind a random sample of at least 50 **frozen-label** strict events from 2020–24. They are fresh to him, and Claude's earlier verdicts stay hidden.
  - Use a second radar source for the panels (single-site NEXRAD Level II/III, or MRMS), so the judge does not see the exact pixels the rule thresholds.
  - Also judge a random sample of label **negatives**: non-strict collapses, and the rejected `prior_snow`, `coverage` and `gap` candidates. This estimates recall.
- Report precision and recall with intervals in the results, and say plainly in the abstract that the target is a rule-defined event.
- Promote the fast-fall subset to co-primary only if it is validated on events fresh to the judge.

### 2. MAJOR: the frozen label record states a different gust rule from the frozen code

**Evidence**
- The code treats the gust signal as **peak ≥ 25 kt OR rise ≥ 10 kt** (`src/squallnet/label.py:283-284`).
- The freeze record says "a gust peak ≥ 25 kt **with** a rise ≥ 10 kt" (`docs/label_freeze.md:18`). `docs/plan.md:51` says explicitly that the frozen gust signal "needs a gust ≥ 25 kt **and** a rise ≥ 10 kt".
- The original plan said "or" (`docs/plan.md:56`).
- The code's hash matches the freeze record (`label.py` sha256 `8158f3be…`), so the code is what was frozen.
- **[checked]** 220 of the 237 strict events have the gust signal under OR, against 140 under AND. **34 strict events (14 %) would fail 2-of-3 under the documented AND rule.**

**Why it matters**
- The pre-registration text is what judges read. A referee who re-implements the label from `label_freeze.md` gets a different catalog.
- `plan.md:51` says the freeze record and the code are authoritative where the planning text differs, but here the freeze record and the code disagree with each other.
- With OR, "peak gust ≥ 25 kt" alone counts. In a Great Lakes winter this is a common synoptic-wind condition, so the gust leg is much weaker evidence of a squall than the documentation implies.

**Fix**
- Correct `label_freeze.md:18` and `plan.md:51` to OR in a dated, disclosed erratum. The code and hash stay unchanged.
- Report the AND variant as a sensitivity catalog: 237 − 34 events, with headline AP for both.

### 3. MAJOR: missing data is scored as "no squall", against the project's own rule

**Evidence**
- The project's rule says rows without a reliable label "must be dropped, not treated as 'no onset'" (`src/squallnet/dataset.py:115-116`).
- The radar rule breaks it: "Missing radar at onset → not strict" (`src/squallnet/radar.py:240,295`). Targets count only strict onsets as positives (`src/squallnet/dataset.py:127`). The issue times before a demoted event are therefore **negatives**, and only the event's own duration is masked (`:136-138`).
- **[checked]** All 8 `radar_missing` events are station-strict onsets on **2022-02-19**:
  - ORH, MHT, FOK, BED, LWM, PVD, OWD and UUU, between 21:30 and 22:50 UTC;
  - a sampled **event day** (weight 1) in the 2021–22 training winter;
  - round 1 had already noted these traces "look squall-like" (`results/g1_report.md:31`).

  So 8 probable squalls are training negatives.
- The label also rejects candidates for data quality before any class is assigned: `coverage` 776, `gap` 214, `prior_ptype_missing` 16, `outside_data` 15 (`data/processed/catalog_rejections.json`; `src/squallnet/label.py:240-262`). These never enter the catalog, so they are neither masked nor positive.
  - `label_ok` judges coverage from visibility minutes alone (`src/squallnet/catalog.py:55`, `dataset.py:90-109`), so it does not catch these cases.
  - How many were real squalls is not measured. By the acceptance rate of other candidates it is plausibly about 5–20 strict-quality events.
- Radar-coverage gaps and beam overshoot at border and coast stations make "no echo" partly a data artifact (`results/g1_report.md:288`). Those 36 `no_echo` events (30 on sampled days) are negatives as well.

**Why it matters**
- The project's own rule says unknown outcomes must not be counted as negatives. Station outages follow that rule; radar outages and label-code data rejections do not.
- In the holdout and the live season a radar outage during a squall outbreak will turn a cluster of real events into "misses avoided" for every method. The model is penalized for alarming correctly.

**Fix**
- Treat `radar_missing` and every candidate rejected for `coverage`, `gap`, `outside_data` or `prior_ptype_missing` as **unknown**: mask the issue times whose window contains such a candidate, as `subset_targets` already does for slow-fall onsets (`dataset.py:163-193`).
  - This needs `label_station` to output rejected candidates with their times. It is a scoring mask, so the frozen label definition is unchanged.
- Pre-register the mask before the holdout is scored, and report results with and without it.

### 4. MAJOR (physical soundness; small measured effect on scores): the lake rule removes frontal squalls in the most squall-prone setting, and demoted events become negatives

**Evidence**
- The lake test uses the **post-onset surface wind** (1-minute 2-minute-mean direction in [onset, onset + 30 min]) with only a 30 % share in a 100 km sector (`src/squallnet/label.py:301-303`). It adds lake − T850 ≥ 13 °C (`src/squallnet/lakefinal.py:18,29-31`).
- Behind an arctic front, the wind veers to NW–W and 850 hPa temperatures crash. That is exactly the ΔT ≥ 13 °C, lake-sector-wind situation, so classic frontal squalls downwind of the lakes are classified as lake-effect.
- The project's own numbers show it:
  - 8 of 14 judged events removed by the longer zone were squalls (`results/stage2_lake_zone.md:68`);
  - 5 of the 10 that stay lake-effect after the ΔT test are judged squalls (`results/stage2_lake_final.md:62-65`).
- **[checked]** 27 lake-class events pass **every other rule, radar included**, and 20 of them are on sampled days.
- Also on sampled days: 51 `broad_echo` and 30 `no_echo` collapses. In the 60–180 min before each of these demoted collapses, the target is 0.
- The demotion happens in a high-instability regime, while the ingredient networks must increase monotonically with instability (`src/squallnet/model.py:42-43`). The label thus asks the physics term to learn something its constraint forbids.
- Measured effect: these demoted collapses take only 0.04–5.5 % of false-alarm weight for every method (`results/diagnostics/panel_dev.json`, `false_alarm_share_on_nonstrict_vis_drop`). The distortion of comparisons is small, but the catalog misrepresents where squalls happen.

**Why it matters**
- The catalog (deliverable 1) under-represents lake-lee frontal squalls: the I-90/I-81 corridors, BUF, ERI and the like.
- The learned instability curve is fitted with these events counted as negatives, so the ingredient plots shown to judges partly reflect a label artifact.
- A meteorologist judge will ask why an arctic-front squall at BUF counts as "lake-effect".

**Fix**
- Judge the lake regime with the HRRR 0–2 km or 850 hPa flow at the usable cycle (already extracted as `wdir_0_2km`), not the post-frontal surface wind.
- Add a "band persists" condition, for example echo at the station at both −30 and +30 min (`radar.OFFSETS`), so a band must persist to count as lake-effect.
- These are label changes. Under the freeze they need a dated notebook entry, and results are reported for both versions.
- The cheaper step, which leaves the label unchanged: mask, rather than zero, the windows before `lake_effect`, `broad_echo`, `no_echo` and `radar_missing` collapses, and report it as a sensitivity analysis.

### 5. MAJOR (claims): the HRRR-visibility baseline has almost no skill on this target, so "beats HRRR VIS" says little

**Evidence**
- The target is a 1-minute, single-station transition (≥ 3 mi held, then ≤ 0.5 mi within 30 min, then recovery within 90 min) inside a 60-minute window. HRRR VIS is an hourly, instantaneous, diagnosed visibility.
- **[checked]** On 2020–24, HRRR VIS has AP 0.00011 (grid point) and 0.00019 (25 km minimum), against a weighted event rate of 0.00007: about 2–3× no-skill. Restricting to rows where the station is clear and snow-free at issue (vis_last ≥ 3 mi, no snow) leaves it almost unchanged (0.00013 and 0.00021). The SSP doubles on those rows (0.0060 → 0.0135).
- HRRR's lowest alarm set is already 8×, 42× and 176× the onset count (`results/freeze_basis_review.md`, "About HRRR at bias 3").
- Three of the four primary-endpoint comparators are HRRR VIS (`results/stage2_revision_protocol.md:44`).

**Why it matters**
- Not leakage, but a target and baseline mismatch. The primary confirmatory success criterion is close to guaranteed for three of its four arms, so the confirmatory test rests on the SSP alone.
- A judge will call this a strawman, which the 2026-11-27 audit was trying to prevent.

**Fix**
- Keep HRRR VIS as context.
- Add an HRRR baseline shaped like the target, scored as secondary and fixed before the holdout. For example:
  - the share of the 25 km neighbourhood with VIS ≤ 0.5 mi in f01–f02;
  - an HRRR transition score (VIS at the issue hour ≥ 3 mi and minimum VIS ≤ 0.5 mi in the next hour);
  - REFC plus CSNOW within 25 km (already extracted as `hrrr_refc_max_3h_n25` and `hrrr_csnow_max_3h_n25`).
- State in the write-up that the SSP comparison carries the claim.

### 6. MAJOR (credibility / process): the "pre-registration" exists only in AI-written files and local git history

**Evidence**
- `notebook.md` has no entries at all (`notebook.md:1-8`).
- The fair-test rule still in force says "Connor commits the final definition and records the hash" (project `CLAUDE.md`, "The label"). `docs/label_freeze.md:3` says "Connor should confirm it in a dated `notebook.md` entry". That has not been done.
- The G1 continuation, the G2 retry, the revised endpoint and the day-sample seed were all decided by Claude under a standing delegation (`results/g1_report.md:187,247`; `results/stage2_revision_protocol.md:3`).
- The freeze table's `pipeline.py` sha256 (`docs/label_freeze.md:58`, `d6c394e7…`) no longer matches the file (now `9bc9afea…`).
  - The label is still reproducible through `label_version`: `label.py`, `radar.py` and `lakefinal.py` are byte-identical to the freeze, and the post-freeze edits to `catalog.py` and `lakes.py` are hash-neutral.
  - But a reader checking the table will find a mismatch.
- The `label-final` tag (2026-11-27 15:01 −05:00) and `model-v1-frozen` are local. Git history on a private machine can be rewritten, so the timestamps are not independent evidence.

**Why it matters**
- The project's integrity claim is "fixed before results". At present only the AI's documents assert it, and the student has recorded none of it.

**Fix**
- Connor writes the dated notebook entries now: the label hash, the G1 outcome and decision, the seeds, the protocol hashes and the holdout-prep date, each saying when it was decided.
- Push the tags to a public remote, or deposit the freeze files on OSF or Zenodo, **before** the holdout score.
- Add an erratum line to `label_freeze.md`: the `pipeline.py` hash changed, the label identity was verified by `test_label_identity`, and the gust wording is corrected (flaw 2).

### 7. MAJOR (secondary endpoint): the NWS comparison inherits the label's recall problem, which favours the model

**Evidence**
- A warning counts as a false alarm when no **strict** onset occurs at the v1 stations inside the polygon while it is in effect (`src/squallnet/season.py:412-423`).
- The model's threshold is the most lenient one whose alert-object FAR is at or below that NWS FAR (`:446-451`).
- Area warnings are verified at a few ASOS points against a label with unknown recall. Lake bands, broad shields, radar outages, data-quality rejects and squalls between stations all count against NWS.

**Why it matters**
- An inflated NWS FAR gives the model a more lenient matched threshold, and so a higher POD. The bias runs in the model's favour.

**Fix**
- Also verify warnings against **any** catalog collapse (all classes) and against Local Storm Reports, and report NWS FAR under both rules.
- Make sure the model's matched threshold does not change much between the two (a sensitivity row).

### 8. MINOR: the in-event mask selects on the future, dropping about 15 % of onsets' 60-min positives, twice as often for slow falls

**Evidence**
- Issue times with drop_start ≤ issue < end are removed (`src/squallnet/dataset.py:136-138`). drop_start lies after the issue time in the 1-minute record, so a future quantity decides which rows are kept.
- `label_ok` requires coverage for 4 clock hours (`dataset.py:102`) even at the 30 and 60 min horizons.
- **[checked]** Of 236 strict onsets on sampled days, 32 lose their only 60-min positive row to `in_event` (issue during the fall) and 4 to `label_ok`. Those 4 all had full coverage in the 60-min window; coverage failed later. Masking hits 24 % of slow-fall onsets and 10.5 % of fast-fall onsets.

**Why it matters**
- The mask is the same for every method and for the live season, so paired AP is fair.
- But POD and lead time describe a population that excludes the forecasts issued while visibility was already falling. Those are operationally the most useful hours.
- Masking rows on future information is a red flag for an ML judge, even when it is symmetric.

**Fix**
- Mask on an issue-time-observable condition instead: the latest METAR at issue − 10 min shows vis < 3 mi, or issue ≥ onset.
- Use per-horizon `label_ok` (coverage through issue + h only).
- Report how many onsets each mask removes.

### 9. MINOR: the leakage test checks the code against itself on HRRR latency, and on made-up data only

**Evidence**
- The "independent" definition of availability in the test hard-codes the same 75-min latency as the code (`tests/test_features.py:79` vs `src/squallnet/hrrr.py:33`). If the real AWS posting time of f04 exceeds 80 min on some cycles, the test cannot notice.
- Training has no missing forecast hours (27,456 files, 0 failures). Live skips a forecast hour that has not arrived and still forecasts (`src/squallnet/live.py:212-214`), which creates a train/live mismatch in the `_3h` features.
- Training METARs come from the IEM archive. Some reports there may be corrected (COR) after the fact, while live uses what was received by the issue time (`live.py:189`).
- The whole-°F (archive) vs 0.1 °C (live) question is open (`results/stage2_audit_20261127.md:38`).

**Fix**
- During the dry run and the season, check that every HRRR forecast hour in the live log has `last_modified` ≤ the issue time (already recorded in `posted`).
- Pull S3 `LastModified` for a few hundred 2023–24 cycles, report the 99th-percentile f04 latency, and confirm a 75-min margin covers it.
- Log which forecast hours were missing live, and report feature coverage.

### 10. MINOR: undocumented precip-type codes before the drop

**Evidence**
- 176 of the 237 strict events (74 %) have `prior_unknown_precip` = True.
- **[checked]** In a 61-event sample, codes ?0–?3, P? and P fill about 20 % of the 60 minutes before the drop. Median 7 minutes per event, 90th percentile 42, maximum 60.
- But METAR present weather reports snow in the hour before the drop for only 16 of 237 events (6.8 %).

**Why it matters**
- The "no snow in the previous hour" (sudden-onset) claim mostly holds, but it rests on treating undocumented codes as "not snow" (`src/squallnet/asos1min.py:24-27`).

**Fix**
- Report the 16 METAR-snow events.
- As a sensitivity analysis, exclude events with ≥ 30 unknown-code minutes before the drop.

### 11. MINOR: the visibility conversion is mostly corroborated, with weaker support for very short events

**Evidence**
- One power law per day and night, fitted on 5 station-months (`data/processed/vis_calibration.json`).
- **[checked]** METARs during the event confirm ≤ 1 mi for 92.8 % of strict events and ≤ 0.5 mi for 70.0 %. For events with ≤ 5 low minutes (n = 53), only 83 % are confirmed ≤ 1 mi.
- The fitted day/night ratio near 3 mi is about 0.67. The ASOS guide says 1/2–1/3 (`src/squallnet/visibility.py:7-9`), so day/night flag switches at twilight are a possible artifact source.

**Fix**
- Report METAR corroboration in the methods.
- Add the share of onsets within ±30 min of a D/N flag change.

### 12. MINOR: holdout hygiene: small gaps, none of them a leak found

**Evidence**
- The station list kept stations that had 1-minute visibility on a holdout day (`src/squallnet/stations.py:49-53`, `PROBE_DAYS` includes 2026-01-15). This uses data availability only, not outcomes.
- The holdout 1-minute and METAR files were on disk from 2026-11-26, while the label was still being revised in rounds 3–4 and the lake zone chosen (`results/holdout_prep_record.md:17`). Nothing shows they were read: the code refuses to read the holdout unless `allow_holdout` is passed (`config.assert_not_holdout`, `pipeline._guard`), the holdout files live in their own folder, and the `--holdout` commands hide counts.
- The 2024–25 G2 winter shaped the radar thresholds, the lake zone and the endpoint choice (disclosed: `results/g1_report.md:291-292`, `results/stage2_lake_zone.md:21`). From here on it is development data.
- The challenger programme (`results/challengers/protocol.md`) lets a "better model" be a "retrospective result". It does not say that challengers will never be scored on 2025–26.

**Fix**
- State in the protocol that no challenger or shadow model is ever scored on 2025–26, so the holdout is used once.
- Add the station-probe note to the methods.

### 13. MINOR: smaller label details

- Declustering suppresses any candidate within 3 h of an earlier **accepted** event of any class (`src/squallnet/label.py:233`). A real squall after a 1-signal "other" event is lost and becomes a negative. The prior-snow rule makes this rare.
- `warning_eligible` ignores the synoptic flag (`src/squallnet/lakefinal.py:56`). This only matters for non-strict events, because the NWS comparison filters to strict ones.
- The stale "at least half" comment in `label.py:89` is disclosed. Keep the disclosure in the methods.

---

## What every reported number means, given G1

- **Was continuing after G1 defensible?** Yes, as a research decision, but only if the claim is scoped:
  - the plan's fallback (restrict to lake-shore and PA stations) could not meet the 200-event bar;
  - the radar rule was a principled tightening, fixed before round 4;
  - stopping would have ended the project.

  What is **not** defensible is presenting the results as squall forecasts with 80 %-class label precision.
- **The honest primary label number is the pre-registered round-4 result,** 0.62 (0.47–0.75). The 0.74–0.84 estimate is model-based and rests on 6 fresh fast-fall events.
- **Paired comparisons** (model − SSP AP) stay valid as comparisons on the same noisy target. Their meaning shifts if one method is better at forecasting the false-positive types: broad shields, lake bands, fog.
  - The fast-fall subset scores are the best available check, and the diagnostics show the same method order (`results/diagnostics/analysis_dev.md:94`).
  - The subset was chosen after seeing verdicts, so it is a robustness check, not a clean test.
- **Absolute numbers** (AP ≈ 0.04, POD, lead time) are bounded by label precision and distorted by the unknown recall. Report them as "against the rule-defined catalog".
- **NWS comparison:** biased toward the model by the recall problem (flaw 7).

## Checked and found sound

- **No look-ahead in features (code read, plus spot checks):**
  - METARs are used only up to issue − 10 min (`features.py:38,99`);
  - the upstream group uses the same cut-off features (`features.py:163-164`, `obs_features_at`);
  - HRRR uses only `usable_cycle(issue)` = floor(issue − 75 min) (`hrrr.py:60-66`), with valid hours in [issue hour, issue + 180 min] (`features.py:200-213`);
  - live drops reports observed **or received** after the issue time (`live.py:189`);
  - bookkeeping and target columns are banned as inputs (`tests/test_features.py:325`);
  - the leakage test does catch station, upstream, HRRR-cycle and HRRR-extra peeks (`tests/test_features.py:113-139`).
- **No direct circularity between label and features:**
  - the model and LightGBM use only `INGREDIENTS + TRIGGER` (`gbm.py`, `model.py:62-63`);
  - radar, HRRR REFC and CSNOW, T850 and lake temperatures are not model inputs (`features.EXTRA` is unused);
  - **[checked]** short-lead positives (τ < 20 min, n = 45) do not carry the label's 2-of-3 signals in the trigger features: a temperature drop ≤ −1.5 °C in 2 % of them, against 6.6 % of negatives.
  - The 2-of-3 signals and the trigger inputs measure the same physics, which is legitimate, but say so in the write-up.
- **Day sample and weights:**
  - the strata (event, pre-onset, random) give correct inverse inclusion probabilities;
  - **[checked]** the weights sum to the 663 usable days (83 + 145 + 144 + 150 + 141);
  - by construction, random days hold no positives;
  - pre-onset days fix the after-midnight gap;
  - the `event_day` and `weight` columns are not model inputs;
  - **[checked]** kept-row fractions are similar on event and pre-onset days (0.852) and random days (0.845), so station-outage masking is not strongly outcome-linked;
  - the NWS alert-object FAR is day-weighted (`season.py:465-490`).
- **Precip-type availability:** **[checked]** in January 2022, every one of the 207 stations reported precip type for ≥ 75 % of the minutes with visibility (median 99.9 %). No station is silently unable to produce events.
- **Prior-snow rule:** **[checked]** METARs show snow in the hour before the drop for only 6.8 % of strict events.
- **Visibility conversion:** **[checked]** 93 % METAR corroboration at ≤ 1 mi (flaw 11 gives the caveats).
- **Label identity:**
  - `label.py`, `radar.py` and `lakefinal.py` are byte-identical to the freeze;
  - the post-freeze edits to `catalog.py` and `lakes.py` are hash-neutral (`tests/test_label_identity.py`);
  - the lake-temperature look-ahead was fixed (keyed on the usable cycle, `pipeline.py:74-81`);
  - the holdout catalog's label-version check passed (`results/holdout_prep_record.md:19`).
- **Holdout handling in code:**
  - guards in `config.py:83-88` and `pipeline._guard`;
  - a separate folder;
  - the holdout day-sample seed was fixed before the draw;
  - the land-point list and the visibility calibration come from development winters only;
  - the hand checks are restricted to `HANDCHECK_WINTERS` (`config.py:43`).
- **Non-strict collapses as negatives:** principled concern (flaws 3 and 4), but **measured** small: 0.04–5.5 % of false-alarm weight for every method (`panel_dev.json`).

## Priority order before the holdout score

1. Connor's blind re-judging, with a second radar source and a recall sample (flaw 1).
2. Erratum for the gust wording (flaw 2), and Connor's notebook entries plus public timestamps (flaw 6).
3. A pre-registered "unknown" mask for radar-missing and data-rejected candidates, reported both ways (flaw 3).
4. A pre-registered target-shaped HRRR baseline and a lenient NWS verification row (flaws 5 and 7).
5. The rest as disclosures or sensitivity analyses.
