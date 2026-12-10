AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Provenance ledger: who did what in SquallNet-Live

This is the factual basis for Connor's Form 2A and for anything he claims as his own. It is meant to be exact and neutral. Nothing is credited to Connor without evidence. Where evidence is missing, the cell says **unknown**, and question 4 in `open_questions.md` asks Connor what to add. Reconstructed on 2026-12-06 from `git log` (`main`, 53 commits plus this session's), `ai_log.md`, the results files and code markers. No holdout file, live-season outcome or `live-data` commit was opened.

## How to read the evidence

- **Git author fields don't show who did the work.** All 53 commits up to `d1ae4b2`, and both tags, carry Connor's git identity (`connor-cui`). Every one of those commits also carries a `Co-Authored-By: Claude Opus 5.5` trailer. No commit lacks the trailer, so **no commit shows Connor working alone**. Who did what comes from `ai_log.md` and the trailers, not the author field.
- **The "What I asked" cells in `ai_log.md`** are Claude's short records of Connor's requests. The verbatim prompts are in the session transcripts (see `docs/isef/private/prompt_log_index.md`, kept out of git). No transcript exists for the 2026-11-23/24 planning sessions.
- **The "My check or changes" column** is empty in every row (`ai_log.md:7-44`). Row `ai_log.md:16` has only 5 cells, so that column is missing there.
- **`notebook.md`** has no entries (`notebook.md:1-8`, template only).
- **"Delegated"** below means Connor told Claude to decide, with words like "do what's best", and Claude chose. The quoted words are from `ai_log.md`. `docs/label_freeze.md:3` traces "do whatever's best" to the 2026-11-25 CLAUDE.md note, but that note doesn't contain the phrase; it appears only in the request cells `ai_log.md:18-21`.

## 1. Work items

| Item | Dates | Who ran it (evidence) | Who decided (evidence) | Reported numbers that depend on it |
|---|---|---|---|---|
| Project choice, research, planning docs (`plan.md`, `stages.md`, `CLAUDE.md`, `START_PROMPT.md`, `README.md`) | 2026-11-23 to 11-24 | Claude (`ai_log.md:7-8`); no transcript; files restored from a backup on 2026-11-25 (`ai_log.md:10`) | Who chose this project from the researched ideas: **unknown** (pending Q4). Plan contents: written by Claude (`ai_log.md:8`; `docs/plan.md:3` says it is not Connor's research plan) | All method choices trace to `plan.md` |
| Code for Stages 1–4, tested on made-up data | 2026-11-25 (`ac7a577` to `dc99e63`) | Claude (`ai_log.md:11-15`) | Connor asked to "continue the plan" (`ai_log.md:11-14`); design choices: Claude, from its own plan | All |
| Decision to set ISEF aside and let Claude run real-data work | 2026-11-25 | — | **Connor** ("Connor's decision", old CLAUDE.md note, commit `907045f`) | — |
| Real-data start: station list, 1-minute probe, visibility calibration, lake sectors | 2026-11-25 (first real file 19:49 local; `907045f` at 20:15) | Claude (`ai_log.md:16`) | Delegated ("ISEF set aside; 'you run them'", `ai_log.md:16`). Calibration months picked by Claude; `docs/decisions_to_confirm.md:30` says "You pick", and no pick by Connor is recorded. One explicit Connor choice: "Not done, at Connor's choice: a band-by-band calibration report" (`ai_log.md:16`) | Every visibility-based label |
| Downloads: 1-minute ASOS, METAR, lakes, radar crops, SQW, HRRR | 1-min 2026-11-26; METAR 11-26/27; radar 11-27; SQW 11-28; HRRR on Colab 11-29/30 (`data/provenance/*_manifest.csv`, `fe5d013`) | Claude; HRRR "on Colab in the browser pane", 27,456 files (`ai_log.md:28`). Whose Colab/Drive account: **unknown** | Delegated (`ai_log.md:16`); Colab vs laptop: "Whichever produces better results" (`ai_log.md:26`) | Everything downstream |
| Catalog builds | 2026-11-26 to 11-27 (`06a458b`, `601afdb`, `92a7a1c`, `c23ffe9`) | Claude (`ai_log.md:17-21`) | Delegated | Strict events 365 / 282 / 203 / 244 (`results/g1_report.md:12,73,115,195`) |
| Label rule revisions (synoptic limit, warm class, fast fall, region, radar rule) | 2026-11-26 to 11-27 | Claude | Delegated ("Do the best thing for the project", "Do what's best", "I always say do whatever's best", `ai_log.md:18-20`); radar rule tuned by Claude on 180 judged events (`docs/handcheck_criteria.md:68,80`) | All label counts |
| Hand checks, rounds 1–4 | R1 2026-11-26 (80 verdicts: 50 G1 + 30 near-miss side samples); R2 11-26 (50); R3 11-27 (50); R4 11-27 (42) | **Claude: all 222 verdicts** (`results/g1_report.md:5`; `docs/handcheck_criteria.md:3`; `results/stage2_audit_20261127.md:32`), entered through Claude's scratch scripts `D:\claude\scratch\record_verdicts*.py` | Delegated; criteria written by Claude (`docs/handcheck_criteria.md:3`). Verdicts by Connor: none recorded | G1 33/50, 36/50, 35/50, 26/42 = 0.62 (0.47–0.75) (`results/g1_report.md:13,80,122,204`); full-label precision estimate 0.74–0.84 (`results/g1_report.md:235`) |
| Gate G1 (failed four times) and the decision to proceed | 2026-11-26 to 11-27 (`56175cd`, `601afdb`, `b24f513`, `cc471cd`) | Claude | Delegated: "Claude, under Connor's standing 'do whatever's best'" (`results/g1_report.md:187,247`; `docs/stages.md:88`) | As above |
| Lake-effect rule (100 km / 0.3 zone, HRRR lake temperatures, 13 °C) | 2026-11-27 (`c9bf9e3`, `55b7790`) | Claude (`ai_log.md:24-25`) | Request "Audit and refine current work, then start it" (`ai_log.md:24`); selection rule "stated in the session", speaker not named (`results/stage2_lake_zone.md:25`); 13 °C from Claude's plan (`results/stage2_lake_final.md:9`) | 237 strict (`results/stage2_lake_final.md:46-48`); sensitivity 243 / 232 (`:68`) |
| Label freeze `final-df7aa4e7ceb3` (commit and tag `label-final`) | 2026-11-27 15:01 (`99459a6`) | Claude, under Connor's git identity | "Done by Claude under Connor's standing 'do whatever's best'" (`docs/label_freeze.md:3`); the Connor notebook confirmation it asks for: none | 237 strict events (train 134, calibrate 47, G2 56; `99459a6` message) |
| Training day sample (seed 20261127) and HRRR task list | 2026-11-27 (`10f5f01`) | Claude | Seed chooser not named (`docs/label_freeze.md:68`): **unknown**, run by Claude | Every training row |
| Pre-output audits and fixes | 2026-11-27 (`b8313f4`) | Claude (`ai_log.md:27`) | Request "get this to research-grade level" (`ai_log.md:27`) | — |
| SSP check against MetPy and the 2022-03-28 case | 2026-11-30 (`86dbd79`) | Claude (`ai_log.md:28`) | "Do what's next" (`ai_log.md:28`) | `results/tables/ssp_known_case_20220328.json` |
| Feature building 2020–2024 | 2026-11-30 (`6cd56d8`, `651a59b`) | Claude ("Ran `build-features` 2020–2024", `ai_log.md:30`) | "Do what's next" (`ai_log.md:29-30`) | 1,192,123 station-hours (`results/diagnostics/analysis_dev.md:5`) |
| Model v1 training | 2026-11-30 (`models/v1_20261130T105204`) | Claude (`train --seed 0`, `ai_log.md:30`) | Model settings: Claude's defaults; `docs/stages.md:140` says Connor chooses them; no record that he did: **unknown** | Every G2 and freeze number |
| G2 attempt 1 (failed on skill) | 2026-11-30 (`651a59b`) | Claude | "Gate decision is Connor's" (`results/g2_attempt1_review.md:3`); a recorded decision by Connor: none | Model 1 hit / 14 false alarms / 44 misses, CSI 0.017 (`results/g2_attempt1_review.md:15-16`) |
| G2 attempt 2 (Option A, failed on skill) | 2026-11-30 (`3784813` protocol, `1965793` CV, `cb38596`) | Claude (`ai_log.md:32`) | **Records conflict:** "Connor chose Option A" (`results/g2_attempt2_protocol.md:3`) vs "Claude chose Option A" (`ai_log.md:31`) and "chosen by Claude at Connor's request" (`docs/stages.md:113`). Connor's words: "do which one you think is" | 1 / 30 / 44, CSI 0.013 (`results/g2_attempt2_review.md:16`) |
| Freeze basis after G2 failed (protocol, code, run, review) | 2026-11-30 (`b13541b`, `c142dac`, `a3ec0f6`) | Claude (`ai_log.md:33`) | Delegated: "I don't know, is it good enough yet? Do what's best" (`ai_log.md:33`); "Connor asked Claude to decide" (`results/stage2_revision_protocol.md:3`) | Development AP at 60 min 0.040 vs SSP 0.0055 (`results/freeze_basis_review.md:26-30`) |
| One-hour live smoke test | 2026-12-01 00:20Z (`756b533`) | Claude (`docs/stages.md:121`); no `ai_log.md` row of its own | Replacing the 3-day G3 dry run with it: no recorded decision, **unknown** | 207 stations in 173 s (`docs/stages.md:121`) |
| Freeze (commit and tag `model-v1-frozen`), public repo, `FREEZE_REF`, first live run | 2026-12-02 00:18–05:22Z (`10a7d1c`) | Claude, under Connor's git identity (`ai_log.md:34`) | **Connor**: "Make it public", then "run autonomously" (`ai_log.md:34`). The freeze itself followed from those words (`docs/stages.md:122`) | Frozen model hash `a41671a8…` (`models/frozen/freeze_record.json`) |
| Holdout 2025–26 preparation (not scored) | Raw files downloaded 2026-11-26; prepared 2026-12-02 03:52–08:09 (`69f812a`) | Claude, via scratch scripts `holdout_chain_a/b.py` (`results/holdout_prep_record.md:13`) | "Along with the current workflow, start the longest necessary task" (`ai_log.md:36`) | None yet (sealed) |
| Challenger round 1 (protocol sections 1–6) | 2026-12-02 (`2385a7c`, `94cdca6`, `a6395bb`) | Claude (`ai_log.md:35`) | Overnight request (`ai_log.md:35`); "decide and proceed" (`results/challengers/protocol.md:3`, not in `ai_log.md`) | Provisional only; the decision run (`compare_all.json`) does not exist (`results/method_critique_2026-12-02.md:85`) |
| Diagnostics panel | 2026-12-02 (`eb2c950`, `a6395bb`) | Claude (scratch `run_diagnostics.py`, `results/diagnostics/analysis_dev.md:3`) | **Connor's explicit request** for "ROC, AUC, precision, recall, accuracy, weighted recall" (`ai_log.md:37`); which metrics and how: Claude | `results/diagnostics/analysis_dev.md` tables |
| Challenger round 2 (section 7) | 2026-12-02 to 12-03 (`eb2c950`, `fd73053`, `d81a677`; decision run `compare_round2.json`) | Claude (`ai_log.md:37`) | Request at `ai_log.md:37` | "No round-2 fix was better than v1" (`results/challengers/protocol.md:103`) |
| Section 8: calibration variants and blend | 2026-12-02 (`9ebc752`, `5daae75`) | Claude (scratch `run_calibration_blend.py`) | Same request | Brier skill −0.011 → +0.017 at 180 min (`results/diagnostics/analysis_dev.md:111`) |
| Challenger round 3 (section 9) | 2026-12-02 to 12-04 (`756bafe`, `d1ae4b2`; decision run `compare_round3.json`, run 2026-12-04 07:24Z, **untracked**) | Claude (`ai_log.md:39-40`; scratch `run_round3.py`, `run_round3b.py`) | Request at `ai_log.md:39` | Per-stage `compare_r3_*.json` (provisional); decision run not written up. The round-3 diagnostic panel (`panel_round3.json`) was never produced, although `ai_log.md:40` says it was rerun (correction row added 2026-12-06) |
| Method critique (four adversarial reviews) | 2026-12-02 (`d5fd8d7`) | Claude and its subagents (`results/method_critique_2026-12-02.md:3`) | Request at `ai_log.md:38` | Tier-1 list; "no leakage" is an AI-written claim |
| Deep-research reports | 2026-11-23/24; 2026-12-02; 2026-12-05 | Claude (header line of each report) | Requests at `ai_log.md:7,35,37-39,42` | Method choices |
| Figures | 2026-11-30 (`651a59b`, `cb38596`); hand-check panels 2026-11-25 to 11-27 | Claude ran the plotting code it wrote (`src/squallnet/report.py:131`, `panels.py`) | — | 2 reliability PNGs; 222 panel PNGs. Ingredient-curve figures never produced, but `src/squallnet/season.py:362` hard-codes the caption "Graph created by Connor" |
| ISEF alignment prompt and its research | 2026-12-05 to 12-06 | Claude (`ai_log.md:41-43`) | Connor's requests (`ai_log.md:41-43`) | — |
| Return to ISEF | 2026-12-06 (`3354c5c`) | Claude edited `CLAUDE.md` (`ai_log.md:44`) | **Connor** (his prompt, 2026-12-06) | — |

**Work Connor did himself, from the record:** the requests and the explicit decisions marked **Connor** above. Any other work (reading, checking, choosing, writing) has no record yet. Pending Q4.

## 2. Code

Every file below has an "AI-assisted (Claude)" marker, and every commit touching it carries the Claude trailer. **No file has a Connor-written or Connor-modified marker, and no evidence of Connor's own edits was found.** Some commits that touch code have no `ai_log.md` row of their own (`92a7a1c`, `9b04cd0`, `c142dac`, `3784813`, `756b533`, `d81a677`); each is covered by a nearby summary row.

| Files | Status | Marker | `ai_log.md` rows |
|---|---|---|---|
| `src/squallnet/__init__.py`, `gbm.py`, `netclient.py`, `thermo.py`, `obs.py`, `stations.py`, `visibility.py`, `sqw.py`, `lamp.py`, `glsea.py`, `asos1min.py`, `catalog.py`, `config.py`, `download.py` | AI-written | `:1`, dated 2026-11-25 | 11–17, 19, 27 |
| `label.py`, `lakefinal.py`, `lakes.py`, `handcheck.py`, `panels.py` | AI-written | `:1` | 11–12, 16, 18–24 |
| `hrrr.py`, `hrrr_runner.py`, `features.py`, `dataset.py`, `model.py`, `evaluate.py` | AI-written | `:1` (`evaluate.py` 7 markers) | 12, 16, 23–24, 27, 29–33 |
| `live.py`, `season.py`, `pipeline.py`, `cli.py` | AI-written | `:1` (`cli.py` 16 markers, `pipeline.py` 5, `season.py` 6) | 11–34 |
| `radar.py` | AI-written | `:1`, 2026-11-26 | 20–23 |
| `colab.py`, `lakepoints.py`, `provenance.py`, `report.py`, `lakezone.py` | AI-written | `:1`, 2026-11-27 | 24, 26, 27 |
| `sspcheck.py` | AI-written | `:1`, 2026-11-30 | 28 |
| `challenger.py`, `diagnostics.py`, `model_v2.py`, `features_x.py`, `model_v3.py` | AI-written | `:1` or `:3`, 2026-12-02 | 35, 37, 39, 40 |
| `notebooks/hrrr_extract.ipynb` | AI-written | cell line 8 | 12, 14, 26, 27 |
| `.github/workflows/live.yml`, `keepalive.yml`; `live/laptop_fallback.ps1` (never tested) | AI-written | `:1` | 13, 15 |
| All 33 files in `tests/` | AI-written | `:1` | 10–40 |

The Python files written outside the repo also matter, because results came from them: `D:\claude\scratch\` holds `record_verdicts*.py` (all 222 hand-check verdicts), `holdout_chain_a/b.py`, `diag_*.py`, `run_diagnostics.py`, `run_round2.py`, `run_calibration_blend.py`, `run_round3.py`, `run_round3b.py`. All are Claude's and none is in git.

## 3. Decisions

| Decision | Value | Recorded at | Who decided |
|---|---|---|---|
| Set ISEF aside; Claude runs real-data steps | 2026-11-25 | old `CLAUDE.md` note (`907045f`) | **Connor** |
| Make the repo public; run autonomously | 2026-12-02 | `ai_log.md:34`; `docs/decisions_to_confirm.md:55` | **Connor** |
| Return to ISEF | 2026-12-06 | `3354c5c` | **Connor** (text written by Claude) |
| Hand-check draw seeds | R1 20261126, R2 20261127, R3 20261128, R4 20261129; side queue seed+1, blind shuffle seed+2 | `results/g1_report.md`, `src/squallnet/cli.py:279,282,305`, `docs/handcheck_criteria.md:36,52,84` | **Unknown**; Claude ran the draws. `cli.py:712` asks for the seed in `notebook.md`; it isn't there |
| Training day-sample seed | 20261127 | `docs/label_freeze.md:68`; `10f5f01` | **Unknown**; run by Claude |
| Holdout day-sample seed | 20261202 | `results/holdout_prep_record.md:22` | Claude (`ai_log.md:36`) |
| Training seeds | v1 and C3: 0; LightGBM 0; C2/C4 0–4; ablations 0, 1, 2 | `cli.py:762`, `pipeline.py:265,287-290`, `cli.py:795` | Claude's defaults; Connor's choice not recorded |
| Challenger and bootstrap seeds | v3@3 0–2; v1@5 0–4; bootstrap seed 0 (1,000 or 2,000 resamples) | `results/challengers/protocol.md:18,25,30,118`; `evaluate.py:207` | Claude |
| Visibility thresholds | ≥ 3 mi → ≤ 0.5 mi within 30 min; recovery 2 mi; synoptic ≤ 1 mi for > 60 min | `src/squallnet/label.py:28-29,41,77,83,87` | Claude's plan (`ai_log.md:8`); later changes delegated (`results/g1_report.md:70,111`) |
| Warm rule | ≤ 2 °C | `label.py:106` | Delegated (`ai_log.md:18`) |
| Gust rule | Peak ≥ 25 kt **OR** rise ≥ 10 kt in code | `label.py:283-284`; `docs/plan.md:56` "or"; `docs/label_freeze.md:18` and `docs/plan.md:51` read as AND | Claude's plan; the documents disagree (`results/method_critique_2026-12-02.md:39`) |
| Radar rule | ≥ 10 dBZ covering ≥ 15% of the 10 km disk and ≤ 40% of the 100 km disk | `src/squallnet/radar.py:32,251-252`; `docs/handcheck_criteria.md:92-95` | Delegated (`docs/handcheck_criteria.md:68`); tuned by Claude |
| Round-4 G1 bar | ≥ 34/42 | `docs/handcheck_criteria.md:108` | Claude, delegated |
| Fast-fall subset | Fall ≤ 10 min, chosen after the round-4 verdicts | `results/g1_report.md:254-256` | Claude (`:247`) |
| Region | WI/IN/IL added | `docs/handcheck_criteria.md:49`; `92a7a1c` | Delegated (`ai_log.md:19`) |
| Lake fetch and wind cut | 50 km / 0.5 → 100 km / 0.3 | `results/stage2_lake_zone.md:23-31,58` | Selection rule "stated in the session", speaker **unknown** |
| Lake ΔT and warmest lake | 13 °C; warmest lake | `src/squallnet/lakefinal.py:18`; `results/stage2_lake_final.md:9,11` | Claude's plan |
| Final label version | `final-df7aa4e7ceb3` | `docs/label_freeze.md:5`; tag `label-final` | Claude, delegated (`docs/label_freeze.md:3`) |
| G2 attempt-2 option | Option A | `results/g2_attempt2_protocol.md:3` vs `ai_log.md:31` | Conflicting records (see table 1) |
| Freeze basis after two G2 failures | v1 network unchanged, Platt refit | `results/stage2_revision_protocol.md:32-33` | Claude, delegated (`:3`) |
| Platt refit window | 2023–24 + 2024–25 pooled | `results/stage2_revision_protocol.md:33`; `results/freeze_basis_review.md:10` | Claude, delegated |
| Operating thresholds | G2: max CSI on 2023; freeze: max CSI and bias 3 on 2023–25 (p ≥ 0.119 / 0.034) | `results/stage2_revision_protocol.md:35-36`; `results/freeze_basis_review.md:17-20` | Claude |
| Confirmatory primary endpoint | Paired AP CI at 60 min vs SSP and three HRRR VIS baselines | `results/stage2_revision_protocol.md:44` | Claude, delegated |
| Challenger margin and Holm families | m = max(0.005, seed noise); families of 6, 5, 1, 4 | `results/challengers/protocol.md:38,57,79,99,120-121` | Claude |
| Live start date | First run 2026-12-02; season counted from the freeze time 2026-12-02T05:17:35Z (`season.py:181`); `README.md:115` says 2026-12-15 | as cited | **Unknown**; no live analysis window committed (`results/method_critique_2026-12-02.md:41`) |
| G3 dry run replaced by a one-hour smoke test | — | `docs/stages.md:121,123,165`; `756b533` | **Unknown**; no decision recorded |

## Addendum, 2026-12-06 (later the same day): experiment code session

AI-assisted (Claude), 2026-12-06. Connor's request: "do what's best for this project and work until precisely 12:00 at noon … make every decision yourself … commit to github at every stage and make the private repo if it doesn't already exist … don't be scared to just try both". The rows below follow the same rules as the tables above.

**Work items**

| Item | Date | Who ran it | Who decided | Reported numbers that depend on it |
|---|---|---|---|---|
| Two deep-research reports (audit and literature review; method combinations and new methods) | 2026-12-06 (`050a074`) | Claude and research subagents | Connor's request | None (advice) |
| Private GitHub repo `connor-cui/squallnet-live-private` created, Actions disabled, all of `main` and both tags pushed; the public repo was not changed | 2026-12-06 | Claude | Connor asked for a private repo; Claude chose a separate repo over making the public one private (the live job's Actions minutes, and not publishing the ISEF files) | — |
| Experiment code (below), tests on made-up data only | 2026-12-06 (`a362db5` onwards) | Claude | Delegated ("make every decision yourself") | None: no real-data run was made. Every number from this code must come from Connor's runs (`docs/experiments/run_sheet.md`) |
| Dress rehearsal fixed (fake world only) | 2026-12-06 | Claude | Delegated | — |
| `.claude/settings.json` deny rules for the sealed data | 2026-12-06 | Claude | Delegated; it was on Connor's to-do list | — |

**Code (all AI-written, marker on line 1, `ai_log.md` rows dated 2026-12-06)**

| Files | What |
|---|---|
| `src/squallnet/features_xn.py`, `tests/test_features_xn.py` | Leak-free regime columns (fixes the round-3 row-filter leak) |
| `src/squallnet/devstats.py`, `tests/test_devstats.py` | Ledger, permutation test, HAC Diebold–Mariano, BCa, power simulation, winner's curse |
| `src/squallnet/hybrid.py`, `tests/test_hybrid.py` | Physics-offset LightGBM, stacks, day frailty |
| `src/squallnet/splinehazard.py`, `tests/test_splinehazard.py` | I-spline hazard (SSP or flat start) |
| `src/squallnet/newfeatures.py`, `tests/test_newfeatures.py` | Travel-time arrivals, station-network lift, lagged HRRR |
| `src/squallnet/hawkes.py`, `tests/test_hawkes.py` | Self-exciting layer |
| `src/squallnet/devdiag.py`, `tests/test_devdiag.py` | False-alarm breakdown, economic value, noise ceiling, review queue |
| `src/squallnet/synthtruth.py`, `tests/test_synthtruth.py` | Synthetic-truth recovery test |
| `src/squallnet/transfer.py`, `tests/test_transfer.py` | Forward-chaining folds, region transfer |
| `tests/test_colab_exp.py`, `notebooks/experiments_colab.ipynb`, `scripts/make_experiments_notebook.py` | Colab route |
| Changes in `challenger.py`, `cli.py`, `season.py`, `colab.py`, `tests/test_season.py`, `tests/test_rehearsal.py`, `README.md` | Cache keys, commands, scorer provenance, rehearsal fixes |
| `scripts/archive/*.py` | Copies of the scratch scripts listed above (the previous paragraph's list), now in git unchanged |

None of the twelve frozen code files (`live.CODE_FILES`) was changed.

**Decisions Claude made in this session (delegated)**

| Decision | Recorded at |
|---|---|
| Separate private repo instead of making the public one private | this table; `ai_log.md` |
| Build both variants wherever the better choice was unclear, and test each | `docs/experiments/variants.md` V1–V8 |
| Keep `features_x.py` unchanged and version the cache key, so old round-3 results stay identifiable | `src/squallnet/features_xn.py:1-35` |
| Not to run any real-data fit or scoring (the authorship rules restored this morning say Connor runs them) | `docs/experiments/run_sheet.md` |

## Addendum, 2026-12-10: model-improvement campaign (radar)

AI-assisted (Claude), 2026-12-10. Connor's request is quoted in `docs/experiments/campaign_2026-12-10.md`; it includes "don't ask me for permission because you have it". Unlike 2026-12-06, this request explicitly includes running experiments, so Claude ran the real-data development runs below. All of them use the development winters 2020–21 to 2024–25 only. None touches the frozen model, the live season or the sealed 2025–26 holdout. Every number is exploratory, and Connor reruns any number that is reported.

| Item | Date | Who ran it | Who decided | Reported numbers that depend on it |
|---|---|---|---|---|
| Deep-research report on the skill plateau (4 research tracks, one writer) | 2026-12-10 (`fd6ac53`) | Claude and research subagents | Connor's request | None (advice) |
| Campaign plan and round-4 registration (protocol section 10), written before any radar data existed | 2026-12-10 (`c252856`, `9fa0923`) | Claude | Delegated | — |
| `dev-diag --base v1 --horizon 60` (zero-fit diagnostics) | 2026-12-10 | Claude | Delegated | Exploratory only |
| MRMS radar download for the sampled development days (`mrms-fetch`, public AWS bucket, polite sequential requests in three processes) | 2026-12-10 | Claude | Delegated (the download-command rule is set aside by Connor's explicit instruction; recorded here) | All round-4 results |
| Radar feature tables, R2 screen, R6–R8 scorer, round-4 comparison, R9 reruns (run sheet steps 1, 2, 7, 10, 11) | 2026-12-10 onwards | Claude | Delegated | Exploratory only, until Connor reruns them |
