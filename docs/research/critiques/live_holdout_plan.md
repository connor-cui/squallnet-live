# Adversarial review: live-season and holdout plan

AI-assisted (Claude), 2026-12-02, see `ai_log.md`. This is a read-only review. No code, data or settings were changed. Nothing under `data/holdout_2025_26/` was opened; everything said about the holdout comes from `results/holdout_prep_record.md`. I did not run the live job and made no GitHub calls.

**Scope.** This covers what could invalidate the two confirmatory tests in `results/stage2_revision_protocol.md` section 4 (the 2025–26 holdout, scored once, and the 2026–27 live season), and what to fix or pre-specify **now**. The timing helps: the network, calibrators and code were frozen 2026-12-02 05:17 UTC, but no live row has been scored and the holdout has not been scored. Every fix below can still go in before the first confirmatory number exists.

**Checks I ran (read-only):**
- `git diff model-v1-frozen HEAD -- src/squallnet`: changes touch only `challenger.py`, `diagnostics.py` and `model_v2.py`. None of the frozen `CODE_FILES` changed.
- `git diff 651a59b model-v1-frozen` (training-feature build to freeze): `features.py`, `hrrr.py`, `obs.py` and `dataset.py` are unchanged.
- `git diff fe5d013 94cdca6` (Colab HRRR run to holdout prep): `hrrr.py`, `hrrr_runner.py`, `colab.py` and `thermo.py` are unchanged.
- Colab ran eccodes 2.50.1 with eccodeslib 2.50.0.34. Those are the versions `requirements.txt` pins for Actions.
- `freeze_basis.json` sha256 = `6bdcd1cb…`, which matches `freeze_record.json`.

## Ranked risks

### 1. CRITICAL: The documented live-score command scores the wrong thresholds and silently drops the primary endpoint

- **Evidence.**
  - `README.md:115-117`: the weekly command passes `--g2-report results/tables/g2_attempt1.json`.
  - `season.py:179-180`: `weekly_score` checks only that the report's `model_sha256` equals the frozen network hash. The network was copied byte for byte, so `g2_attempt1.json` passes. Both files carry `a41671a8…`.
  - `season.py:182` then takes thresholds from that file. The 60-min model threshold there is **0.530**, set on the old (unconverged) calibrator's scale. The freeze basis gives **0.1185** for the calibrator actually frozen.
  - `season.py:83-84`: `revision_endpoints` returns `{}` when `basis != "stage2_revision"`. **The pre-registered primary endpoint (paired AP at 60 min) would simply be missing from every weekly file, with no error.**
  - `cli.py:634-646` does no further check. Only the holdout README line was fixed (prep record, last note).
- **Effect on the claims.** Followed as written, the live season reports CSI at thresholds from a different calibrator and never computes the primary or key secondary endpoint. Anyone re-running from the README gets different numbers from a correct run.
- **Fix (scoring code only; the frozen `CODE_FILES` are not touched):**
  - In `weekly_score` and `cmd_live_score`, require `sha256(g2_report) == freeze["g2_report_sha256"]` (`6bdcd1cb…`).
  - Raise if `revision_endpoints` comes back empty for the frozen model.
  - Correct `README.md:117`. Better still, drop the `--g2-report` argument and read the file named in the freeze record.
  - Add a test that `g2_attempt1.json` is refused.

### 2. CRITICAL: The holdout "scored once" guard is not crash-safe, doesn't check its inputs, and runs unfrozen scoring code

- **Evidence.**
  - **Crash safety.** `season.py:224-226`: the only guard is "`results/tables/holdout_2025_26.json` exists". That file is written last (`season.py:269`). Before that, `report.full_report` (`season.py:253`) has already written result CSVs and a reliability figure (`report.py:166-168`). The primary endpoint (`season.py:260`), the DM test and the optional NWS comparison (`262-267`) run after those files exist. An exception in any of them, for example while parsing the warnings, leaves secondary results on disk and the guard open, so a second run would be allowed after results were seen.
  - **Inputs.** `holdout_score` never checks the SHA-256 fingerprints in `results/holdout_prep_record.md`. It only records `features_sha256` afterwards (`season.py:250`). The holdout preparation commands overwrite their outputs without refusing: `sample-days --holdout` rewrites `day_sample.csv` (`cli.py:400-402`), and the same goes for `catalog`, `lake-final` and `build-features`. A re-draw or rebuild would go unnoticed by the scorer.
  - **Frozen code.** `season.py`, `report.py` and `cli.py` are not in `CODE_FILES` (`live.py:51-52`), so the scoring rules can change at any commit up to the run.
  - **NWS comparison.** It is optional (`--warnings`). A run without it can never add it later, but the protocol lists it as a secondary.
  - **CLI bug.** `cli.py:654` prints `r["brier_60"]`, a key `holdout_score` never sets (it sets `probabilistic_60`). The CLI raises `KeyError` right after the JSON is written, which looks like a failed run and invites a "re-run".
- **Effect on the claims.** "Scored once" is the holdout's whole value. Today it rests on nothing crashing, the files not changing, and the scoring code staying the same. None of these is checked.
- **Fix, before the holdout command is run:**
  - **(a) Record the start first.** Before any computation, write and commit `results/tables/holdout_2025_26.started.json` (time, code commit, input hashes). Refuse to run if it exists. If a crash ever needs a re-run, require a dated `notebook.md` entry and identical input and code hashes.
  - **(b) Write everything at the end.** Compute all results in memory, then write every file.
  - **(c) Check the inputs.** Put the prep-record fingerprints in a committed JSON (`catalog_final`, `features_2025`, `day_sample`, `onemin_coverage`). Refuse if any file differs.
  - **(d) Make the warnings mandatory.** Require `--warnings`, or an explicit `--no-nws` that is recorded in the output.
  - **(e) Fix `cli.py:654`.**
  - **(f) Freeze the scoring code.** Tag a scoring-code commit (for example `scoring-v1`), record its hash in `notebook.md`, and have `holdout_score` and the live final score write the hashes of `season.py`, `report.py` and `evaluate.py` into the output.
  - **(g) Rehearse on a development winter.** Run the exact `holdout_score` path on 2024–25 features with a scratch output (a `--rehearse-winter 2024` flag), so the real run cannot hit a code path that was never run on the freeze-basis route. The synthetic dress rehearsal predates that route.

### 3. MAJOR: The live season has no fixed analysis window, data cutoff, interim rule or minimum event count

- **Evidence.**
  - The season start is ambiguous. Stage 4 says "December 15 – March 31" (`docs/stages.md:168`) and the README uses `--start 2026-12-15`. But `live_frame` counts every row written after the freeze, 2026-12-02 (`season.py:112-117`), so dry-run rows count if `--start` is earlier.
  - No end date, label-data cutoff or download freeze date is written down.
  - `weekly_score` computes the confirmatory endpoints every week (`season.py:189`). The README advises committing each weekly result to `main` for the keepalive (`README.md:135`, `keepalive.yml:7-8`), so the primary endpoint would be computed and published about 15 times.
  - The regional fair falls mid-season, and nothing says which number goes on the poster.
  - The protocol has no rule for a quiet winter (`stage2_revision_protocol.md:40-55`).
- **Effect on the claims.** The model can't change, so the threat is a free choice of window and reporting date: "the season through week 9" when week 12 looks worse, or a fair-date interim presented as the result. Judges will ask how the window was chosen.
- **Fix: one dated, committed addendum to the protocol, before G3:**
  - **Window.** Confirmatory live period = issue times from `<fixed date and time, e.g. the first HH:20 after G3 passes, or 2026-12-15 00:20 UTC>` up to and including 2027-03-31 23:20 UTC. No extension and no early stop.
  - **Data cutoff.** 1-minute data, radar crops and the warning archive are downloaded once on a fixed date (for example 2027-04-20). Their hashes are recorded, then the final live score runs once. Later IEM backfills don't change it.
  - **Weekly runs are operational only:** uptime, row counts, label coverage, and onset counts by station and day. If the AP difference is computed weekly at all, it stays out of `main` and off the poster.
  - **Interim for the regional fair.** One pre-dated interim, labelled interim, descriptive only. If it is ever presented as a test, use a stricter interval (for example a 99.5% interval, O'Brien–Fleming style) so the final 95% test keeps its meaning.
  - **Minimum events** (see risk 9). If fewer than N scoreable 60-min onsets, or fewer than M distinct onset days, are in the window, the live primary endpoint is reported as **inconclusive (too few events)**: not a pass and not a fail, with all numbers still shown.

### 4. MAJOR: Train/live feature parity has never been measured, and the live log can't be audited for it

- **Evidence.**
  - **What is shared.** The feature function (`features.build_row`), the HRRR cycle rule (`hrrr.usable_cycle`, fixed and not "newest available") and the 10-minute METAR cutoff (`features.py:38`) are the same in training and live.
  - **What differs:**
    - **METAR source.** Training uses IEM `asos.py` CSV (`obs.py:24-42`); live uses aviationweather.gov JSON (`obs.py:83-108`). The two may differ in temperature and altimeter precision, which feeds `dtemp_60`, `dpres_60` and `dpres_180`. They also differ in visibility coding: `parse_visib` turns `M1/4` into 0.25 (`obs.py:69`), and what IEM stores for M1/4 is UNVERIFIED. Visibility enters `vis_last`, `vis_min_60` and the persistence baseline.
    - **Duplicate handling.** Live keeps the "last" duplicate after an unstable `sort_index` (`obs.py:102-107`); IEM keeps the last in file order (`obs.py:41`).
    - **Receipt filter.** Live drops reports received after the issue time (`live.py:189`); training can't apply that filter.
    - **Look-back window.** `hours=4` is counted back from the request time, not the issue time (`live.py:47,164`). It covers the needed 210 min only while the fetch happens within about 30 min of the issue time, so late runs lose the reference reports.
    - **HRRR hours.** A forecast hour that fails live is skipped and the run continues (`live.py:212-214`). The ingredients then come from a different hour than training would use (nearest to issue + 60 min, `features.py:205`), while training had 0 failed files.
    - **Package versions.** Training extraction ran on Colab with numpy 2.4.6 and pandas 2.2.3; live and the holdout run numpy 2.5.5 and pandas 3.1.1. The effect should be tiny but is unchecked.
  - **What the log can't show.** It stores probabilities and the baseline inputs but **not the model inputs or the raw METARs** (`live.py:57-59`). The 2026-12-01 smoke test kept only "inputs within training ranges" (`docs/stages.md:121`, commit `756b533` changed docs only), which is a range check, not a distribution or row-by-row check. No test compares live and historical features on the same hour.
- **Effect on the claims.** If live features differ systematically, the live season tests a different model from the one validated. Without stored inputs, that can't be disproven afterwards.
- **Fix:**
  - **(a) Parity audit, pre-specified, as an extra G3 criterion.** For the dry-run days (and then weekly, once IEM's METAR history covers them), rebuild features for the logged issue times from IEM METARs plus the archived HRRR station values (`live/archive/hrrr/*.parquet`, already saved, `live.py:325-333`) with the frozen code. Compare them with the logged `p_*` values.
    - Report the share of rows with |Δlogit p_60| > 0.1 and the rank correlation.
    - Set a pass bar in advance (for example 99% of rows within 0.1).
    - Report it for the whole season.
  - **(b) Archive the inputs.** Save each run's raw aviationweather JSON and the 207-row feature frame to the archive. This touches `live.py`, so do it now, before G3, as a single documented code re-freeze: new code hash and tag, network and calibrator hashes unchanged. That is better than a mid-season patch. If you won't touch the frozen code, a separate workflow step can at least save its own copy of the METAR JSON.
  - **(c) Pre-specify the degraded-input rule.** Rows with a missing HRRR forecast hour or no station METAR are scored (that is the operational system), and a sensitivity analysis without them is also reported. The log already records `hrrr_fh_used` and `stations_without_metar`.

### 5. MAJOR: The frozen-model check in Actions is anchored to itself, and the run doesn't record what actually ran

- **Evidence.**
  - **Self-referencing check.** `verify_frozen` (`live.py:142-155`) compares the files with `models/frozen/freeze_record.json` **from the same checkout**. A different ref with its own model and freeze record passes.
  - **Unset FREEZE_REF.** `live.yml:35-38`: if the variable is unset or mistyped as empty, `actions/checkout` silently uses the default branch.
  - **Wrong commit logged.** `code_commit` is `GITHUB_SHA` (`live.py:269`). For `schedule` events that is the newest commit on the default branch, **not** the checked-out tag, so the logged commit doesn't identify the code that ran.
  - **What scoring checks.** It filters rows by network hash only (`season.py:178,181`). The code hash and calibrator hash are not logged per row.
  - **Unfrozen workflow.** The workflow file always runs from `main` (`live.yml`), and it is neither frozen nor hashed.
  - **Unpinned environment.** The runner is `ubuntu-latest` and Python is "3.12" (`live.yml:32,42`), so the image can change mid-season. Package versions are pinned but not checked at run time (`requirements_sha256` is only recorded).
  - **Untested on Actions.** The freeze was smoke-tested only on Windows. The first Linux run will be the dry run.
- **Effect on the claims.** Today's protection against a changed model is real (any change to `CODE_FILES` or model files makes the run fail loudly). But the record can't *prove* which code produced each row, and a pinning failure after an image update would show up as downtime in the middle of the season.
- **Fix:**
  - Hard-code in `live.yml` the expected tag commit and the three file hashes plus the code hash. Assert `git rev-parse HEAD` equals that commit before running. Fail if `FREEZE_REF` is empty.
  - Add a workflow step that appends `{run_id, HEAD, code_sha256, freeze_record sha, python -VV, pip freeze hash}` to `_livedata/live/log/checkouts.jsonl`. This needs no change to frozen code. Scoring then keeps only rows whose `run_id` maps to the frozen HEAD.
  - Pin `runs-on: ubuntu-24.04` and `python-version: "3.12.10"`.
  - Record the hash of `live.yml` in `notebook.md`, and log any change to it.

### 6. MAJOR: Append-only and on-time are self-reported; the uptime metric is generous

- **Evidence.**
  - **Self-stamped times.** `written_utc` comes from the runner's or laptop's own clock (`live.py:306`), and git commit dates are set by the same machine. `uptime()` itself notes that commit times must be compared by hand (`live.py:377`).
  - **Edits still possible.** Branch protection (if set; UNVERIFIED) blocks force-push and deletion but not an ordinary commit that edits rows. Nothing checks that the log's history is append-only.
  - **Laptop fallback.** It runs from the working tree on `main`, not the tag (`laptop_fallback.ps1:22-27`). That is fine while `CODE_FILES` match, but `cli.py`, which applies the `covers_study` filter (`cli.py:559`), isn't hashed. Its rows are committed "weekly" (`laptop_fallback.ps1:15`), so they have no outside timestamp for up to a week, and its HRRR archive stays on the laptop, which matters for risk 7.
  - **Generous uptime.** An hour counts as up when every station has a row (`live.py:371-372`), even if the row was built with missing HRRR hours or no METAR.
  - **Fragile log file.** A truncated CSV line would make `logged_pairs` fail on every later run (`live.py:79-83`), and the only repair would be editing the append-only log.
- **Effect on the claims.** "≥ 90% of hours logged, append-only, before the weather" is the live season's main credibility claim. At the moment it can be checked only from evidence the system produces about itself.
- **Fix:**
  - **(a) Append-only verifier.** Write a script that walks the `live-data` history and fails if any commit removes or changes an existing line in `forecasts_*.csv` or `runs.jsonl`. Run it before every score and report its result.
  - **(b) Outside timestamps.** Each week, export `gh run list --json databaseId,createdAt,updatedAt,status,conclusion` (server-side times, matched to `run_id` in `runs.jsonl`) and commit it. Also make a GitHub release or Zenodo snapshot of `live-data`, or OpenTimestamps its head hash. The README suggests this (`README.md:138`); make it a rule.
  - **(c) Laptop rows.** They count only if pushed to `live-data` within, say, 60 minutes, or only with an outside timestamp. Otherwise report them separately.
  - **(d) Uptime reporting.** Report uptime and the share of degraded hours side by side.
  - **(e) Robust writes.** Write each run's rows to a temporary file and append them in one step, and make `logged_pairs` tolerate a trailing partial line by logging the line and skipping it.

### 7. MAJOR: The live label's lake rule is built differently from training and the holdout, and depends on pipeline uptime

- **Evidence.**
  - **Training and holdout route.** The final lake rule there uses HRRR f01 at `usable_cycle(onset)`, extracted from the AWS archive by `lake-tasks` → `hrrr-extract` → `lake-temps-hrrr` (`pipeline.py:44-55`; prep record lines 21-22).
  - **Live route.** The README instead uses the live run's own HRRR archive (`README.md:114`; `cli.py:368-371`). That archive exists only for hours the Actions job completed, and the laptop's archive isn't included.
  - **Lake temperatures.** For live, the source is `--lake-temps <lake_temps.csv>`, which is unspecified. `lake-temps-hrrr` has no live mode, and if pointed at `data/processed` it rewrites the tracked training `lake_temps_hrrr.csv` (`cli.py:626-627`).
  - **Consequence.** A missing archive hour leaves the lake-effect rule unknown for onsets in that hour. So the label depends on whether the forecaster was running.
- **Effect on the claims.** The frozen label would not be applied the same way across winters, and missed hours would change which onsets count as squalls. That couples the outcome to the system being scored.
- **Fix:** pre-specify that the live label uses the holdout route.
  - After the season (or weekly), run `lake-tasks --live` → `hrrr-extract` from AWS → `lake-temps-hrrr --live`, writing to a separate `*_live` folder, which needs a small CLI addition.
  - The live archive is then a cross-check, not an input.
  - Report the share of lake candidates with unknown temperature.

### 8. MAJOR: Live scoring doesn't compute the protocol's live-season secondaries

- **Evidence.**
  - **What the protocol lists.** `stage2_revision_protocol.md:46-53` lists the fast-fall subset, Brier skill, lead time with CIs, LightGBM AP plus a DM test, and CSI at both operating points.
  - **What `weekly_score` computes.** CSI at (a), the revision endpoints (AP and CSI at (b)), raw Brier, reliability and a median lead time with no CI (`season.py:175-210`). It never calls `report.full_report`, which hard-codes the `model_p60`/`gbm_p60` column names (`report.py:158-164`), so there is no subset and no DM test.
  - **Lead-time inconsistency.** Live lead time counts every strict onset in the window, including onsets during downtime (`season.py:201-208`). The holdout counts only scoreable onsets (`report.py:42-53, 65`).
- **Effect on the claims.** Holdout and live results wouldn't be like for like, and secondaries added after the season would look chosen after the fact.
- **Fix:** write and test now a `live_final_score` that renames `p_{h}` to `model_p{h}` and reuses `report.full_report`, `revision_endpoints`, `diebold_mariano` and `scoreable_onsets`, exactly as `holdout_score` does. Include it in the scoring-code tag from risk 2(f).

### 9. MAJOR: Power for one winter is modest, and a quiet winter isn't planned for

- **Evidence.**
  - **Event counts.** 60-min onset rows per development winter were 18, 61, 35, 41 and 45 (`docs/stages.md:111`; the 18 is the partial 2020–21). The live window, December 15 to March 31, is about 70% of a November–March winter. Uptime losses and the `label_ok`/`in_event` masks (`dataset.py:90-109`, which needs all 4 clock hours of 1-minute data) remove more. A realistic live count is about 20–40 scoreable onsets, fewer in a quiet winter.
  - **Development effect size.** On 2024–25 (45 onsets) the AP difference against the SSP was +0.047, CI +0.018 to +0.106 (`stage2_revision_protocol.md:18`). The lower side implies a standard error near 0.015.
  - **Rough power** (normal approximation, standard error scaled by 1/√onsets, one-sided at the CI's lower bound; a sketch only):

    | True effect | 45 onsets | 30 onsets | 20 onsets |
    |---|---|---|---|
    | As on 2024–25 (0.047) | ≈ 0.88 | ≈ 0.75 | ≈ 0.57 |
    | Half of it, after regression to the mean | ≈ 0.36 | — | ≈ 0.19 |

    v1 was chosen partly on 2023–24 and 2024–25, so some regression to the mean is expected.
  - **What the four-way rule really tests.** HRRR VIS's AP is about the event rate (≤ 0.0002), so in practice the test is "model AP > SSP AP". AP is also carried by a handful of top-ranked hits, so one or two event days can move the result.
- **Effect on the claims.** A live "fail" in a quiet winter may just reflect too few events. Without a rule fixed in advance, deciding afterwards to call it inconclusive looks like special pleading.
- **Fix (pre-specify now):**
  - **(a) Minimum events.** For example ≥ 20 scoreable 60-min onsets on ≥ 8 distinct onset days. Below that, "inconclusive".
  - **(b) A pooled secondary, registered before either test is scored.** A paired AP difference on holdout plus live, each winter a stratum, bootstrapped by day within winter. The protocol forbids pooling with development data, not between the two confirmatory sets.
  - **(c) Report the event counts and onset days** next to every live number.
  - **(d) Never pool the dry run or pre-window rows into the live set.**

### 10. MAJOR: The NWS warning comparison is asymmetric and tuned on the scored data

- **Evidence** (`season.py:387-462`):
  - **NWS false alarms.** A warning counts as false if no strict onset happened at a v1 ASOS station inside its polygon while it was in effect (`419-422`). Most squall warnings that verify do so between stations, so this NWS FAR is inflated well above official NWS verification.
  - **Model false alarms.** The model's FAR is counted per station alert object, so one polygon covering three stations is one NWS unit but up to three model units.
  - **Threshold choice.** The model's threshold is the highest-POD threshold whose FAR is at or below the NWS FAR, **searched on the very data being scored** (`445-451`). That selection is optimistic, especially with few eligible events.
  - **Few events.** NWS POD on station events is about 5–10% (`plan.md:15`), so a season may contain only a few warned eligible events.
- **Effect on the claims.** A "beats NWS warnings" headline could come from point verification and in-sample threshold choice. Judges with NWS backgrounds will spot this.
- **Fix (pre-specify):**
  - Label this comparison descriptive.
  - Use a symmetric unit: warning-station pairs against model station objects, or verify both against polygons.
  - Also report it at a threshold fixed in advance: matched on development winters to the development NWS FAR, or the freeze-basis (a) threshold.
  - Quote official NWS SQW verification for context.
  - Apply a minimum count, as in risk 9.

### 11. MAJOR: The LAMP comparison rules are still open and live in unfrozen code

- **Evidence.**
  - **Open choice.** `LIVE_LAMP_CATEGORY = 2` is marked "Connor confirms before the season" (`season.py:8-9,28`) and listed as open (`README.md:132-134`). `season.py` is not hash-frozen, so the choice could still be made after seeing LAMP results.
  - **Mismatched operating points.** The model is compared at the max-CSI threshold (a) against LAMP at a fixed category (`season.py:195-196`).
  - **Longer window.** LAMP's window is (issue, issue + 100 min] for a 60-min target (`season.py:165`).
  - **Mixed sources.** Rows from IEM's 6-hourly fallback runs are scored together with hourly rows and only counted (`season.py:170-171`).
  - **Latency.** The 30-min LAMP latency is UNVERIFIED (`season.py:29`).
- **Effect on the claims.** LAMP is the strongest operational baseline (the audit estimate is a 40–50% chance of beating it, `plan.md:116`). Its rules must be fixed before any LAMP data are scored.
- **Fix:** lock now, in the scoring-code tag:
  - the category;
  - comparison at matched alarm frequency, plus AP with −category as an ordinal score;
  - the valid-time window (state why 100 min, or use (issue, issue + 60] rounded to LAMP hours);
  - exclusion of 6-hourly fallback rows from the main LAMP comparison;
  - the latency, measured from the archived files during the dry run.

### 12. MAJOR: No pre-specified handling of changes in HRRR, feeds, ASOS sensors or LAMP

- **Evidence.**
  - `plan.md:157` says only "log the date, keep scoring, and report the change".
  - RRFS became operational on or about 2026-11-03, with HRRR continuing (`plan.md:191`, partly UNVERIFIED). An HRRR retirement, a field or grid change, a move of the AWS bucket path, an aviationweather.gov API change (the path is already UNVERIFIED, `live.py:43`), or a LAMP upgrade (MDL changed LAMP visibility thresholds in Sep–Oct 2025, `plan.md:195`) would each break the run or change its inputs.
  - Any code fix changes `code_sha256` and stops the job (`live.py:153-154`). The README says any fix creates a new, separately scored version (`README.md:136`), but there is no rule for an infrastructure-only fix.
  - ASOS visibility or present-weather sensor replacements would shift the 1-minute label inputs (the visibility calibration was fitted on 2021–22 station-months). Whether replacements are planned for 2025–27 is UNVERIFIED; check NWS ASOS service-change notices.
- **Effect on the claims.** A mid-season outage or patch forces a post-hoc decision about which rows count. A sensor change would make the label noisier or biased in the test winters only.
- **Fix: add a change policy to the protocol now:**
  - **(a) Infrastructure patches.** An allowed patch changes only a URL or a parser for an unchanged quantity. It must reproduce byte-identical features on archived inputs from before the change, and it gets its own tag and freeze record. Rows from it count toward the confirmatory season only if that equivalence test passes. Otherwise the season ends at the change date and later rows are reported separately.
  - **(b) HRRR changes.** If HRRR is retired or changes version, the confirmatory window ends at the last unchanged cycle.
  - **(c) Label-input drift monitor.** Track the label inputs only, never model scores: the monthly fit of 1-minute visibility against METAR by station, and the precipitation-type mix. Pre-define a drift threshold. Drifting stations are reported and a sensitivity analysis excludes them; the label itself is not changed.

### 13. MINOR: Holdout day sample: valid design, but not like for like with the live season

- **Evidence.**
  - **Design.** `sample_days` (`dataset.py:48-87`) takes all event and pre-onset days at weight 1, plus 40 random other days weighted by pool size over number drawn. That matches training (prep record line 23), and the weighted AP (`evaluate.py:267-277`) is a consistent estimate of whole-winter AP.
  - **Variance.** Every false alarm on a random day counts several times, which raises variance for every method.
  - **Bootstrap strata.** The holdout bootstrap keeps the design strata (`evaluate.py:207-224`), so the number of event days is fixed in each resample. The live season uses one stratum (`season.py:124-125`), which the 2026-11-27 audit chose because outcome-defined strata make intervals too narrow. The holdout CI is therefore conditional on its event-day count and somewhat narrower than the live one. This is pre-registered ("as in G2"), so leave the primary endpoint as it is.
  - **Download timing.** The holdout 1-minute and METAR data were downloaded 2026-11-26, the day before the label freeze (prep record line 17). The code guards stopped label tuning from reading them, but nothing records that no one opened them.
  - **Indirect information.** The record's station-hour total (line 24), together with the sampling design, says something indirect about the holdout's event-day count. Don't work it out.
- **Fix:**
  - Before scoring, add a one-stratum bootstrap as a declared sensitivity analysis, and say in the write-up that holdout and live AP are estimated under different designs.
  - Add a line to the prep record (or `notebook.md`) on how the 2026-11-26 files were kept unopened. The fetch log and code guards are the evidence.

### 14. MINOR: Late and failed hours are dropped from scoring

- **Evidence.** Rows written more than 30 min after the issue time are excluded (`season.py:114`). The :50 run is always late by construction (`live.yml:20`). A failed HRRR or METAR fetch drops the whole hour (`live.py:216-217`; `netclient.py:68`).
- **Effect on the claims.** Late rows use only data from before the issue time (fixed cycle and receipt filter), so excluding them is conservative. But the dropped hours aren't random: they cluster around HRRR or GitHub delays.
- **Fix:** pre-specify a sensitivity analysis that includes late rows, and report missed hours by weather condition (event day or not).

### 15. MINOR: The paired row set depends on persistence and LightGBM

- **Evidence.** `revision_endpoints` drops rows where *any* listed method is missing (`season.py:87-89`), including persistence, which needs a METAR. A METAR feed outage live therefore removes rows from the primary endpoint. That is consistent with G2.
- **Fix:** report the primary endpoint also on the rows where only the model, SSP and the three HRRR VIS columns are present, as a declared sensitivity analysis.

### 16. MINOR: Shadow-model work could disturb the frozen job

- **Evidence.** The challenger protocol allows a pre-registered "shadow model" (`results/challengers/protocol.md:10,44,82`). Adding it to `live.yml` or `live.py` would change the frozen job's code, run time and failure modes.
- **Fix:** a shadow model gets its own workflow, log folder and freeze record, and never shares a job with the frozen model.

### 17. MINOR: Smaller gaps

- **`cli.py` isn't hashed.** `cmd_live_run` applies the `covers_study` station filter but is outside `CODE_FILES` (`live.py:51-52`; `cli.py:555-561`). Move that logic into `live.py` at the next code re-freeze.
- **Slow checkouts.** `fetch-depth: 0` plus fetching the full `live-data` history each run (`live.yml:38,53`) makes runs slower as the season goes on, which raises the risk of late rows. Use a shallow fetch.
- **Docs disagree.** `docs/stages.md:154` says "finds the newest available HRRR cycle". The code correctly uses the fixed training rule. Fix the doc so a reader doesn't assume a different input.
- **Old freeze command.** `README.md:91` still shows the freeze command with `g2_attempt1.json`. It is historical, but could be copied by mistake.

## What is done well

- **The same feature code everywhere.** `features.build_row` serves training, holdout and live. The HRRR cycle rule is fixed (75-min margin, HH:20 issue) instead of "newest available". The 10-min METAR cutoff and the leakage test apply in both training and live, and live adds a receipt-time filter. Model inputs come only from METARs, never from 1-minute data, and `check_spacing` refuses 5-minute METARs in training.
- **The frozen code really hasn't changed.** It is unchanged since the freeze and since the training-feature build. HRRR extraction code is identical between the Colab training run and the holdout prep, and the GRIB decoder versions match Actions.
- **Failures are loud.** `verify_frozen` hashes the network, calibrators, LightGBM, station list and forecasting code, and refuses to write any row on a mismatch.
- **Forecasts can't be backfilled.** Only the current issue time is forecast. Rows are deduplicated per (issue, station), every run including failed ones is recorded in `runs.jsonl`, late rows are flagged, and the merge rule between Actions and the laptop (earliest written wins) was fixed in advance. Uptime requires every station to be on time.
- **Baselines are logged in real time.** Their inputs (SSP, the three HRRR VIS variants, persistence) are stored with every forecast, so the live comparison uses only what was known before the weather. HRRR posting times, hourly LAMP with its source and active warnings are archived.
- **Outages aren't scored as "no squall".** Live scoring refuses to run without 1-minute coverage, and `label_ok` masks hours without label data in every winter. The frozen label version is checked for each catalog.
- **The holdout was prepared carefully.** Counts were hidden, the seed was fixed first, fingerprints were recorded, the README's wrong G2 file was caught for the holdout, and `holdout_score` refuses the failed-G2 report.
- **Honest pre-registration.** The endpoints were fixed before the holdout or live data were looked at, the G2 failure is reported, AP is justified, the live bootstrap uses one stratum, and the interpretation was fixed in advance ("no further model changes and no rescoring").
- **Challenger work is fenced off.** It refuses the holdout and live winters, is labelled exploratory, and a shadow model needs its own pre-registration.

## Pre-specification checklist (commit before G3 / the first scored live row / the holdout run)

1. Fix the live scoring to use the freeze-basis report, and refuse an empty primary endpoint (risk 1).
2. Make the holdout guard crash-safe: start marker, write at the end, fingerprint check, mandatory warnings, CLI `KeyError` fix, rehearsal on 2024–25 (risk 2).
3. Tag the scoring code and record its hash in `notebook.md` and in every output (risks 2, 8, 11).
4. Fix the live window, data cutoff, interim rule, minimum events and inconclusive rule (risks 3, 9), plus any pooled secondary (risk 9b).
5. Parity audit with a pass bar as a G3 criterion, plus raw METAR and feature archiving (one documented code re-freeze before the dry run) (risk 4).
6. Workflow anchors: hard-coded tag commit and hashes, `checkouts.jsonl`, pinned runner and Python (risk 5).
7. Append-only verifier, weekly outside timestamps, laptop-row rule, degraded-hour reporting (risk 6).
8. Live lake-rule route identical to the holdout's (risk 7).
9. NWS comparison: symmetric unit, threshold fixed in advance, descriptive label (risk 10). LAMP rules locked (risk 11).
10. Change policy for HRRR, feeds and sensors, plus the label-input drift monitor (risk 12).
11. Declared sensitivity analyses: one-stratum holdout bootstrap, late rows included, primary on the endpoint-only row set, degraded rows excluded (risks 13–15).
