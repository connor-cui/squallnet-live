AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# What must happen before the holdout is scored

The 2025–26 holdout can be scored only once (`results/stage2_revision_protocol.md` section 4). After that it can't be unseen, so everything below has to be settled first. This list combines the method critique's tier 1 (`results/method_critique_2026-12-02.md:31-41`, items #1–#9) with the ISEF items. **Owner:** "Connor" or "Claude". Items marked Connor are his to write, decide and run. Claude's items are code changes, done only where the critique already designed them and no registered protocol changes.

## Ordered checklist

| # | Item | Owner | Status | Why first / depends on |
|---|---|---|---|---|
| 1 | Find your ISEF-affiliated fair; read its AI policy, SRC timing and paperwork deadline | Connor | open (question 1) | Everything else depends on the fair's rules |
| 2 | Run the Rules Wizard (ruleswizard.societyforscience.org) | Connor | open | Confirms which forms apply |
| 3 | Create `.claude/settings.json` with deny rules for `git push` and reads of `data/holdout_2025_26/**` (the session prompt's setup step) | Connor | open (no such file on 2026-12-06) | Makes the sealed-data and no-push rules hard limits, not just requests |
| 4 | Decide whether the live job keeps running while the SRC question is open (`compliance_audit.md` item 33) | Connor | open | Changing the job needs your OK |
| 5 | Give your fair's SRC (and, if needed, `src@societyforscience.org`) the facts about AI-run work, and get its answer (`compliance_audit.md` item 8; facts in `start_date_options.md`) | Connor | open | The answer may change what the confirmatory tests can count as your work |
| 6 | Write and sign your research plan and Forms 1, 1A, 1B with true dates; choose the route in `start_date_options.md` | Connor (+ parent, adult sponsor) | open | The plan must exist before the confirmatory experiment |
| 7 | **Critique #1:** your own blind label audit, registered before you judge (`label_audit_requirements.md`) | Connor | open; tool ready (see step 5 in `PROGRESS.md`) | Gives your own label precision; every reported number becomes skill "against the rule-defined catalog" |
| 8 | **Critique #7:** gust-rule erratum. The code (frozen definition) uses OR, `src/squallnet/label.py:283-284`; the docs say AND, `docs/label_freeze.md:18` and `docs/plan.md:51`; 34 of 237 events (14%) would fail under AND (`results/method_critique_2026-12-02.md:39`) | Connor (dated notebook entry and erratum); Claude can code an AND-rule sensitivity check if you register it | open | The documented label must match the code that was frozen. `docs/label_freeze.md` is a registered record, so the erratum is a new dated note, not an edit |
| 9 | **Critique #8:** your dated notebook entries (label hash, G2 results, freeze, protocols), written now and dated now; go through `docs/decisions_to_confirm.md` | Connor | open | `notebook.md` is empty (`notebook.md:1-8`) |
| 10 | **Critique #4:** power statement and decision table (facts below) | Connor | open | A failed or inconclusive holdout must be interpreted by rules fixed beforehand |
| 11 | **Critique #5:** add the tuned LightGBM as a registered comparator | Connor registers; then Claude codes | **stopped** (it would add to the registered confirmatory analysis; see "Items stopped" below) | Needs your protocol section first |
| 12 | **Critique #6:** masked secondary scoring | Connor registers; then Claude codes | **stopped** (same reason) | Needs your protocol section first |
| 13 | **Critique #2:** crash-safe holdout scorer | Claude | **done** (see below) | — |
| 14 | **Critique #3:** `weekly_score` checks the report hash and refuses an empty endpoint | Claude | **done** (see below) | — |
| 15 | Update the README holdout command: `--warnings` is now required. The 2025–26 archive path in the code is `data/holdout_2025_26/sqw/sbw_2025.geojson` (`src/squallnet/download.py:165`) | Connor (README is outside this session's edit list) | open | The command in `README.md:119` would now stop with "the following arguments are required: --warnings" |
| 16 | **Rehearse** the exact holdout code path on 2024–25 (development data, already used): `& $py -m squallnet.cli holdout-score --model-dir models/frozen --g2-report results/tables/freeze_basis.json --warnings data/raw/sqw/sbw_2024.geojson --rehearse-winter 2024` (writes only to `results/tables/rehearsal_2024/`) | Connor | open | Finds crashes before the one real run (critique #2) |
| 17 | Your reproduction runs (`reproduction_runs.md`) | Connor | open | Turns "Claude's numbers" into your numbers |
| 18 | **Critique #8:** a public timestamp for the later protocols (push, or a Zenodo release) | Connor's OK | open | GitHub stops at the freeze `10a7d1c`; 13+ later commits are local only |
| 19 | **Critique #9:** live-season analysis plan (needed before live scoring, not before the holdout) | Connor | open | See the facts below |
| 20 | Score the holdout once | Connor | after 1–18 | — |

## Claude's items: what was done

**Critique #3 (`weekly_score`).** `src/squallnet/season.py`, `src/squallnet/cli.py`:
- `live-score` hashes the report file it is given, and `weekly_score` refuses it unless the hash equals `g2_report_sha256` in `freeze_record.json` (the frozen record names `freeze_basis.json`).
- It refuses a report that is neither a G2 pass nor a freeze basis, because the primary endpoint would come out empty, as it did with `g2_attempt1.json` (`results/method_critique_2026-12-02.md:35`).
- If the primary endpoint is still empty after scoring, it stops instead of writing a result.

**Critique #2 (holdout scorer).** `src/squallnet/season.py`, `src/squallnet/cli.py`. The new order:
1. Every check runs first: frozen files, the report hash against the freeze record, the 9 preparation fingerprints in `results/holdout_prep_record.md`, the frozen label (label column only), and that warnings were given.
2. A start marker `results/tables/holdout_2025_26.started.json` is written.
3. The computation runs, with tables and figures staged in a hidden folder.
4. They move into place, and the result JSON is written last.

What this changes:
- A crash after the marker still counts as the one run. A rerun is refused with "already started … record it in notebook.md".
- A failed check (wrong report, changed file, wrong label) stops **before** the marker, so it doesn't use up the holdout.
- Warnings are now required, because the NWS comparison is a registered secondary endpoint (`results/stage2_revision_protocol.md:52`).
- The CLI's `KeyError` on `brier_60` is fixed.
- `--rehearse-winter` runs the same path on a development winter, with no marker and no holdout file read.

**What wasn't changed.** No file in the frozen code hash was touched (`live.CODE_FILES`: features, hrrr, live, obs, thermo, model, gbm, evaluate, dataset, netclient, pipeline, config). The local code hash still equals `code_sha256` in `models/frozen/freeze_record.json` (checked 2026-12-06). The live job runs from the freeze tag, so it is unaffected either way.

**Not verified.** Whether all 9 fingerprinted files sit at the top level of `data/holdout_2025_26/`. The record says so, but the folder wasn't listed (sealed). If one is elsewhere, the real run stops before the marker with the file's name; the fix is a path, not a rescoring.

**Tests (2026-12-06, made-up inputs only):**
- `tests/test_season.py`: **22 passed**. Five tests are new or extended for these items: the report hash and empty-endpoint checks; every check refused before the marker; a crash counts as the one run; the rehearsal uses a development winter only; the success path, which now checks tables, figures and staging.
- Full suite: **301 passed, 1 skipped**. The skip is the dress rehearsal, which runs only with `REHEARSAL=1`.
- `tests/test_rehearsal.py` with `REHEARSAL=1` **fails at line 160**, before any changed code. The cause is a missing lake-outline file in its fake project. The failure is **pre-existing**: it fails the same way on a clean checkout of the previous commit. So the rehearsal's updated holdout steps are written but not exercised. That old failure is listed as a follow-up and was not fixed here.

Commit hash: see the step 8 row in `PROGRESS.md`.

## Items stopped: the change Connor would register

The session rule: if an item would change or add a registered protocol section, Claude stops and describes it, and Connor writes and registers it himself.

**#5: tuned LightGBM as a confirmatory comparator.**
- **The problem:** the holdout's LightGBM is the default recipe (`pipeline.py:265`), which the project calls a strawman (development AP 0.0065; `results/method_critique_2026-12-02.md:37`). `lgbm_tuned` reached 0.042 on development winters (`results/diagnostics/analysis_dev.md:15-16`).
- **What a registration would need to fix in advance:** which winters it is fitted on; that its fit is saved and hashed before scoring; whether it is a secondary "also reported" comparison or part of the success rule; and how its threshold is chosen.
- **Code consequence:** `pipeline.py` is in the frozen code hash, so the new code must live outside it (for example in `season.py` or a new module), or `verify_frozen` will refuse the holdout run.

**#6: masked secondary scoring.**
- **The problem:** hours before non-strict onsets (lake-effect, missing radar, data-quality rejects) are scored as "no squall" (`dataset.py:115-116`, `radar.py:240`; critique `label_data_leakage.md` #3–4).
- **What a registration would need to fix:** exactly which onset classes are masked; the mask window (for example the 3 h before such an onset); and that it is reported next to the primary result, not instead of it.
- **Code consequence:** `dataset.py` is in the frozen code hash, so the mask must be built in `season.py`/`report.py`. The label itself doesn't change.

## Facts for Connor's power statement (no wording)

| Fact | Source |
|---|---|
| Smallest detectable AP difference in one holdout winter is about 0.064; the expected v1 − SSP difference is 0.035–0.06; so roughly a 30–55% chance of passing even if the model is better | `results/method_critique_2026-12-02.md:36` |
| On the five development winters, the single-winter test against the SSP would have passed in 3 of 5 winters with day blocks, 2 of 5 with episode blocks | `docs/research/critiques/statistics_preregistration.md:23,202` |
| The three HRRR VIS comparisons pass in every development winter (v1 − HRRR VIS CI [+0.018, +0.064] on every fold set), so the SSP comparison is in practice the whole primary test | `docs/research/critiques/statistics_preregistration.md:46,202` |
| 60-min onset rows per development winter: 18, 61, 35, 41, 45 (the 18 is the partial 2020–21) | `docs/stages.md:111` via `docs/research/critiques/live_holdout_plan.md:144` |
| The holdout's own onset count is **unknown** and stays sealed until scoring | `results/holdout_prep_record.md:5` |
| Freeze-basis development AP at 60 min (2023–25 pooled): model 0.040, SSP 0.0055 | `results/freeze_basis_review.md:26-30` |
| These development numbers were computed by Claude, not reproduced by Connor | `provenance.md` |

The critique also contains suggested wording for a power statement (`docs/research/critiques/statistics_preregistration.md:213`). It is AI-written, so don't copy it.

## Decision table for holdout outcomes (facts only; the conclusion column is Connor's)

Primary success, as registered: the paired 95% CI of (model − method) for AP at 60 min is above zero for each of the SSP, HRRR VIS at the grid point, within 10 km and within 25 km (`results/stage2_revision_protocol.md:44`). Already fixed: "If the primary endpoint fails on the holdout, that is reported as the main result, with no further model changes and no rescoring" (`:55`), and the G2 failure is reported alongside (`:59`).

| Possible outcome | Facts bearing on it | Conclusion (Connor writes, before scoring) |
|---|---|---|
| All four CIs above zero (primary success) | Development: passes vs SSP in 3 of 5 single winters; expected chance about 30–55% | |
| All three HRRR VIS CIs above zero; SSP CI includes zero | HRRR VIS is near chance on this target (`results/method_critique_2026-12-02.md:36`); SSP is the binding comparison | |
| SSP CI below zero (model worse than the SSP) | Development: v1 beat the SSP in every winter (`docs/research/critiques/statistics_preregistration.md:23`) | |
| Any HRRR VIS CI includes or is below zero | Never happened on development winters (`statistics_preregistration.md:46`) | |
| Very few onsets in the holdout (underpowered) | No minimum-onset rule is registered for the holdout; a "quiet-winter rule" was proposed, not adopted (`statistics_preregistration.md:230`) | |
| Primary fails but the 180-min key secondary passes, or the reverse | 180 min is registered as the key secondary (`results/stage2_revision_protocol.md:45`); v1's 180-min forecasts are overconfident at the top (`results/method_critique_2026-12-02.md:77`) | |
| The scoring run crashes after the start marker | It counts as the one run (critique #2 code); nothing is published half-way | |
| A check fails before the marker (wrong report, changed file, wrong label) | The holdout is not used; fix the cause and run again | |

## Facts for Connor's live-season analysis plan (critique #9; no wording)

| Fact | Source |
|---|---|
| The freeze and first live run were 2026-12-02; `README.md:115` scores from 2026-12-15; the code counts the season from the freeze time | `10a7d1c`; `src/squallnet/season.py:181` |
| No data cutoff, minimum-onset rule, HRRR/RRFS change policy or sensor-change policy is registered | `results/method_critique_2026-12-02.md:41` |
| Weekly runs would compute the primary endpoint about 15 times | `results/method_critique_2026-12-02.md:41` |
| RRFS: SCN 26-48 (updated 2026-10-15, effective 2026-11-03); HRRR still supplies REFS members | `citation_check.md` C29 |
| Live and holdout count lead time differently (live counts onsets during downtime) | `docs/research/critiques/live_holdout_plan.md:137` |
| A proposed minimum: "≥ 20 onsets on ≥ 8 days, else inconclusive" (an AI suggestion, not a decision) | `results/method_critique_2026-12-02.md:41` |

---

**Note, 2026-12-06 (later; AI-assisted, Claude; appended).** The experiment code added today (`docs/experiments/`) is exploratory and never reads the holdout. None of it has to happen before `holdout-score`. Three points touch this checklist:
- **Round-3 results:** round-3 regime columns had a look-ahead leak through the row filter (`docs/experiments/variants.md` V1). Don't cite any round-3 number, or use it to motivate a registered decision, until the corrected rerun (`docs/experiments/run_sheet.md` step 7) is done.
- **Holdout scorer:** `holdout-score` now records the scorer's git commit and file hashes, and the row sets it scored (`season.scorer_provenance`, `season.row_sets`). The dress rehearsal (`REHEARSAL=1`) passes end to end again.
- **HRRR f04 latency:** the frozen features read the usable cycle's f04, so measuring its posting time (`hrrr-latency`, run sheet step 17b) is worth doing before the holdout score, so the result can be stated with the measured margin.
