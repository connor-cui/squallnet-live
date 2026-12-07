AI-assisted (Claude), 2026-12-07, see `ai_log.md`. Research notes for a report writer; advice, not text for Connor's paper, poster, plan or Form 2A.

# SquallNet-Live repository coverage audit: what exists, what has evidence, what is only planned (as of `main` @ `8699247`, 2026-12-07)

Method. A read-only pass over `main` (85 commits, clean tree; `git status` at session start). Sources are repo files, cited as `path:line` instead of URLs. No script, test or training was run. Sealed material was not opened, listed or counted: `data/holdout_2025_26/`, raw 2025–26 files, the `live-data` branch and `live/log*`. `results/` holds no file whose name contains `holdout_2025` or `live` (checked by name only). Status codes used throughout:

- **A**: implemented **and run on real development data**, with a result file in the repo. Every A result so far was produced by **Claude**, not Connor (see Q1).
- **B**: implemented and unit-tested on **made-up data only**. Claude's one-day "smoke" slices don't count as results (`scripts/smoke/README.md:5`).
- **C**: planned only (a design, requirements, commands or a checklist row; no code).
- **D**: not addressed (no code and no plan beyond the research report).

---

## Q1. Current stage, gate status, and which real-data results exist (and who ran them)

### Takeaway
The project is formally in **Stage 4: live season, frozen model running**. It got there by deviating from the gates. G0 is unresolved, G1 failed four times, G2 failed twice and G3 was replaced by a one-hour smoke test. The model was frozen on 2026-12-02 on a post-hoc "freeze basis". Every real-data number in the repo (catalog, hand checks, G1, G2, freeze basis, challenger rounds 1–3, diagnostics) came from Claude's runs. No number comes from Connor, and `notebook.md` is still an empty template.

### Cited Findings
**Stage and gates**
- **G0 (forms or written SRC approval): not met, open question.** No forms or SRC confirmation exist, yet real-data work began 2026-11-25 and the live job 2026-12-02 — `CLAUDE.md` (Gates section, 2026-12-06 note); `docs/isef/start_date_options.md:11-24`. Before-holdout checklist rows 1, 2, 5 and 6 (find the fair, Rules Wizard, SRC answer, research plan and forms) are all "open" — `docs/isef/before_holdout_scoring.md:156-161`. Fair date blank — `notebook.md:4`. Questions 1–5 to Connor all "pending" — `docs/isef/open_questions.md:9-13`.
- **G1: failed in all four rounds on precision** (33/50, 36/50, 35/50, 26/42). The ≥ 200-event criterion passed (244 strict at the time). Claude decided to proceed "under Connor's standing 'do whatever's best'" — `docs/stages.md:85-89`; `results/g1_report.md:13,43-48`.
- **Label frozen** 2026-11-27 as `final-df7aa4e7ceb3`: 237 strict events (train 134, calibrate 47, G2 56; 153 fast-fall), tag `label-final`. Done by Claude under the delegation — `docs/stages.md:94`; `docs/isef/provenance.md:29`.
- **G2: failed on both allowed attempts.** Attempt 1: model 1 hit / 14 false alarms / 44 misses, CSI 0.017, no paired CI above 0 — `results/g2_attempt1_review.md:13-23`. Attempt 2 (C3): 1/30/44, CSI 0.013 — `results/g2_attempt2_review.md:51-59`. Leakage test passed both times. Since then 2024–25 counts as a model-selection winter — `docs/stages.md:113`.
- **Freeze basis after the G2 failure.** It was pre-registered (`b13541b`) before computing. The v1 network is kept unchanged and Platt is refit on 2023–25. The new primary endpoint is the paired AP CI at 60 min against the SSP and HRRR VIS ×3 — `results/stage2_revision_protocol.md:132-157`. Development AP at 60 min: model 0.040, SSP 0.0055, LightGBM 0.0058, HRRR VIS ≤ 0.00019 — `results/freeze_basis_review.md:92-96`.
- **Freeze 2026-12-02 05:17 UTC**, tag `model-v1-frozen`, network sha256 `a41671a8…` — `docs/stages.md:122`. The CLAUDE.md rule "the live model is the exact model that passed G2" could not be met — `docs/research/reports/SquallNet audit and literature review.md:22`.
- **G3 (≥ 95% of 3-day dry-run hours logged) was never run.** A one-hour smoke test (2026-12-01 00:20 UTC, 207 stations in 173 s) took its place, and no decision was recorded — `docs/stages.md:121,165`; `docs/isef/provenance.md:38,103`.
- **Live job running** since 2026-12-02 on GitHub Actions from the freeze tag (`.github/workflows/live.yml:1-21`). Uptime has not been measured — `docs/isef/compliance_audit.md:106`.
- **Holdout 2025–26:** prepared and fingerprinted, **not scored** — `results/holdout_prep_record.md:1-5`. Prepared by Claude through scratch scripts — `docs/isef/provenance.md:40`.
- **Schedule:** freeze target 2026-12-15, latest 2027-01-05 (`CLAUDE.md`). The model is already frozen, so the schedule question has become "when to score", not "when to freeze".

**Real-data results in the repo (status A) and who ran them**

| Result | File | Ran it |
|---|---|---|
| Catalog builds, label revisions, lake rule, frozen label (237 strict) | `data/processed/catalog_final.parquet`; `results/stage2_lake_final.md` | Claude (`docs/isef/provenance.md:24-29`) |
| 222 hand-check verdicts (R1–R4), G1 precision | `data/processed/handcheck_blind_verdicts*.csv`; `results/g1_report.md:5` | **Claude: all 222**; no verdict by Connor (`docs/isef/provenance.md:26`) |
| SSP check against MetPy and the 2022-03-28 case | `results/tables/ssp_known_case_20220328.json` | Claude (`provenance.md:32`) |
| Features 2020–2024 (1,192,123 station-hours) | `data/processed/features_20{20..24}.parquet` | Claude (`provenance.md:33`) |
| Model v1, G2 attempts 1–2, CV selection | `models/v1_*`, `results/tables/g2_attempt*.json` | Claude (`provenance.md:34-36`) |
| Freeze basis | `results/tables/freeze_basis.json`, `models/v1r_20261201T002708` | Claude (`provenance.md:37`) |
| Diagnostic panel, calibration blend, challenger rounds 1–3 | `results/diagnostics/*`, `results/challengers/compare_*.json` | Claude, partly through scratch scripts now copied to `scripts/archive/` (`provenance.md:41-45`) |
| Experiment code of 2026-12-06 (11 modules) | — | **No real-data run**; only one-day smoke checks with no metric (`docs/isef/provenance.md:115`; `scripts/smoke/README.md:5-11`) |

- Commit authorship doesn't show who did the work. All 53 commits up to `d1ae4b2` carry Connor's git identity **and** a Claude co-author trailer, so no commit shows Connor working alone — `docs/isef/provenance.md:9`.
- The `ai_log.md` "My check or changes" column is empty in every row — `docs/isef/provenance.md:11`.
- `notebook.md` has only the template (8 lines) — `notebook.md:1-8`.

### Inferences
- From the gates' point of view the project is past the point where the gates were meant to control. Every downstream artifact (label, model, live log) exists, but none of the gate criteria was met as written. The only clean evidence left is the two pre-registered confirmatory tests: the sealed holdout and the live season.
- For ISEF, "current stage" really has two parts. Scientifically it is Stage 4 (frozen and live). For compliance it is pre-Stage 0 (no research plan, forms or SRC answer).

### Gaps
- Live uptime and the number of logged hours are unknown here (live logs are sealed by instruction).
- Whose Google account ran the Colab HRRR extraction is recorded as **unknown** — `docs/isef/provenance.md:23`.
- Whether Connor did any unrecorded work (reading, checking, deciding) is pending question 4 — `docs/isef/open_questions.md:12`.

---

## Q2. Coverage of the research reports' recommendations

### Takeaway
The 2026-12-06 session turned most **code-able** recommendations from round 1 and round 2 into tested modules (status B). **None has been run on real data**, so not one recommendation has new evidence behind it. The recommendations that need Connor (blind audit, erratum, SSP sign decision, registration package, power statement, live analysis plan, reproduction runs) are all still open. Several smaller design elements of round 2 were also not built: the overlap diagnostic, the within-day permutation falsifier, the Poisson variant, the factorial screening, online FDR, and the planted day effect in synthetic truth.

### Cited Findings

#### 2a. Round 1 (`docs/research/reports/SquallNet audit and literature review.md`): 17 research-grade upgrades (lines 83–101)

| # | Recommendation | Status | Evidence |
|---|---|---|---|
| 1 | Blind human label audit (precision and recall, 2 raters, kappa and AC1, Wilson CIs, second radar source) | **B (tool) / not done** | `src/squallnet/labelaudit.py:74` (`draw`, dev winters only, non-strict and random non-events), `:207` (Cohen's kappa against Claude's verdicts), `:216` (`results`); 5 tests (`tests/test_labelaudit.py`); requirements in `docs/isef/label_audit_requirements.md:19-30`. No draw made (`:56`). **No second radar source** (`:26`); no second human rater; Gwet's AC1 not implemented (kappa only) |
| 2 | Gust-rule erratum (doc AND, code OR; 34/237 differ) and label sensitivity catalogs | **C** | Checklist row 8 "open" (`docs/isef/before_holdout_scoring.md:163`); code still OR at `src/squallnet/label.py:283-284`. No AND-rule catalog or 0.25/0.5/1 mi count table exists |
| 3 | Resolve the SSP Δθe sign convention | **D** | `src/squallnet/thermo.py:114` still `f2 = (4.0 - dth) / 4.0` (signed); no recorded decision found in `docs/` or `results/` |
| 4 | Power simulation on development day blocks | **B** | `src/squallnet/devstats.py:218` (`power_by_resampling`, with a null variant); CLI `dev-power`; test `tests/test_devstats.py:78`. Not run (`docs/experiments/run_sheet.md:52`) |
| 5 | Confirmatory registration package (claim type, decision table, quiet-winter rule, masked/fast-fall/CSI secondaries, event-level onset POD/FAR, SQW eligibility, live analysis plan) | **C** (facts only, Connor writes) | Facts tables with empty "conclusion" column at `docs/isef/before_holdout_scoring.md:222-260`; rows 10 and 19 "open" (`:165,174`) |
| 6 | Holdout scorer gaps (record commit and hashes; fix rehearsal; complete-case vs per-method rows) | **B** (code done; Connor's rehearsal not run) | `season.scorer_provenance`, `season.row_sets` (`docs/isef/before_holdout_scoring.md:266`); dress rehearsal passes with `REHEARSAL=1` (`docs/isef/PROGRESS.md:243-248`); rehearsal on 2024 (row 16) "open" (`before_holdout_scoring.md:171`) |
| 7 | Deviation log (CONSORT 6b style) | **Partial / D** | No dedicated deviation table; `docs/isef/provenance.md` (decisions table, `:76-103`) and `docs/stages.md:197-202` record parts piecemeal |
| 8 | Recompute round-3 regime features on the unfiltered grid; catalog and coverage perturbation leakage test; f04 latency; `t850_c` decision; masked score; round-3 rerun with ≥ 3 seeds | **B (partial)** | `src/squallnet/features_xn.py:53` (`grid_rows`), `:106` (`build_winter`, fast/full), `:143` (`compare_winter`); test that the new regime ignores the catalog and the old one didn't (`tests/test_features_xn.py:49`); cache key versioned (`:69,82`). Smoke check: 356 filtered rows rebuilt and 4,612 kept rows matched exactly on 2021-11-12 (`docs/experiments/variants.md:262`). f04 tool `src/squallnet/hrrrlatency.py:64` **not run**. **No `t850_c` decision, no masked score, no 3-seed rerun** (run sheet step 7) |
| 9 | Dev ledger and stats upgrades (project-wide Holm/BH, (k+1)/(B+1), BCa, episode/stationary blocks, leave-one-event-day-out, day-swap permutation, HLN Diebold–Mariano) | **B (partial)** | `devstats.py:81` (ledger: project-wide Holm and BH per horizon), `:76` ((k+1)/(B+1)), `:171` (BCa), `:123` (day-swap test), `:144` (HAC Diebold–Mariano), `:273` (best-of-K bias), `:263` (shrinkage). **Not found:** episode-block or stationary bootstrap, leave-one-event-day-out. The ledger reads only `results/challengers/compare_*.json` (`:87`), so stopped or crashed runs and the section-8 blend are not counted |
| 10 | Seed variance in every comparison (≥ 5 for v1 and finalists, seed term carried into the intervals) | **B (partial)** | Run-sheet commands use `--seeds 0,1,2` (`docs/experiments/run_sheet.md:54-64`). Two-stage seed-plus-day resampling not found in `devstats.py` or `challenger.py`; no 5-seed v1 run scheduled |
| 11 | Ablation ladder (no monotone, matched MLP, no trigger, trigger only, fixed SSP + learned trigger; 3–5 seeds; data-efficiency curves; curve bands) | **B (pre-existing, never run)** | `src/squallnet/season.py:411-416` (`full`, `no_ingredients`, `no_trigger`, `no_monotone`, `no_upstream`, seeds 0–2), CLI `ablations` (`cli.py:1114`). Never run. **No** matched-capacity MLP arm, fixed-SSP-plus-trigger arm or data-efficiency curve. `curves` CLI exists (`cli.py:1120`), but **no ingredient-curve figure exists** (`results/figures/` holds only the 2 G2 reliability PNGs) |
| 12 | Calibration evidence with intervals (event-day bootstrap of BSS, CORP with consistency bars) | **D** (beyond the pre-existing point CORP) | CORP point decomposition in `src/squallnet/diagnostics.py:91-117`; no BSS interval or consistency-bar code found |
| 13 | No-skill station or region climatology baseline; stratified scores | **D** | No climatology reference baseline in `evaluate.py:104-118` (`add_baseline_scores`, `methods`) |
| 14 | Live logging and parity (archive METARs and the 18 inputs, HRRR version per cycle, offline parity) | **D** (no change; live code is frozen) | Live log stores probabilities, baseline inputs, cycle, `fh_used`, METAR latest time, model and code hash (`src/squallnet/live.py:53-59`); HRRR points archived per issue (`:328`); LAMP and SQW archived (`:335-336`). **Raw METARs, the 18 model inputs and the HRRR version are not logged**; no parity test |
| 15 | Reproducibility from repo commands; Connor's reruns | **Partial** | Scratch scripts copied unchanged to `scripts/archive/` (`docs/isef/PROGRESS.md:252`); `challenger-compare` CLI now exists (`cli.py:1129`); `compare_round3.json` committed (`PROGRESS.md:250`). **No Connor rerun** (`docs/isef/reproduction_runs.md:33-46`, all to do). `reproduction_runs.md:43` still says "`cli.py` has no challenger command" (now stale) |
| 16 | Leakage sheet and REFORMS checklist | **D** | No such file in the tracked tree |
| 17 | Model card, catalog datasheet, Zenodo DOI, `CITATION.cff` | **D** | None present (`ls` checked `CITATION.cff` and a model card: absent) |

#### 2b. Round 1: 22 ranked future-work candidates (lines 109–132; corrections at 144–151)

| Rank | Candidate | Status | Evidence |
|---|---|---|---|
| 1 | Synthetic-truth recovery test | **B** | `src/squallnet/synthtruth.py:55` (`plant`), `:88` (`curve_recovery`), `:111` (`run`); 4 tests; CLI `synth-truth`. **No planted day random effect** (grep found none), so the day-bootstrap coverage check proposed in round 2 isn't possible yet |
| 2 | Label-noise ceiling plus confident-learning review queue | **B** | `src/squallnet/devdiag.py:151,167` (ceiling sim for q ∈ {0.62, 0.73, 0.84}, r ∈ {0.5, 0.7, 0.9}); `:173` (`review_queue`, blind IDs, never relabels) |
| 3 | Leave-region-out transfer, raw vs rescaled | **B** | `src/squallnet/transfer.py:140` (`region_transfer`, 4 regions), `:47` (`station_z`, a simplification of Beucler rescaling, `docs/experiments/variants.md:181`), `:186` (`gap_difference`) |
| 4 | Relative economic value against SSP, LAMP, SQW | **B (partial)** | `devdiag.py:121` (`relative_value`, actual and potential, day-bootstrap bands) against SSP, HRRR VIS and persistence only (`variants.md:149`); **no LAMP or SQW** |
| 5 | Near-miss diagnostic, then ordinal hazard | **B / C** | Near-miss shares in `devdiag.py:64` (`fa_breakdown`); ordinal model deliberately not built (`variants.md:231-237`) |
| 6 | Blowing-snow diagnostic, then multiclass | **B / C** | `devdiag.py:54` (proxy: wind ≥ 20 kt or gust ≥ 30 kt, no snow); multiclass not built, and no blowing-snow class in the catalog (`variants.md:236`) |
| 7 | Lift ingredient (round-1 correction: the tendency is already a v1 input) | **B (partial)** | `src/squallnet/newfeatures.py:142` (`lift`: METAR divergence, upwind-minus-local tendency, HRRR T850 gradient frontogenesis proxy). Tier C (Colab 3 km frontogenesis) not built. Lift enters the trigger (`variants.md:117`), **not as a 5th monotone ingredient** as round 2 proposed |
| 8 | Travel-time upstream drops plus a Hawkes term | **B** | `newfeatures.py:90` (`upstream_tt`, ±45° sector); `src/squallnet/hawkes.py:54,86,113,126` (α, s, σ; leave-one-winter-out; bootstrap α interval). Kernel is a 3-parameter timing window, not the 4–6-parameter cross-flow, decay and severity form; test recovers a planted α and speed (`tests/test_hawkes.py:44`) |
| 9 | Monotone I-splines with physics-guided start | **B** | `src/squallnet/splinehazard.py:43` (`ispline_basis`), `:69` (`ssp_log_factor`), `:208` (`effective_basis`); candidates `spline_ssp`, `spline_flat` |
| 10 | Forward-chaining evaluation | **B** | `transfer.py:36` (`forward_plan`), `:113` (`forward_compare`) |
| 11 | Per-segment trigger weights | **B** | `splinehazard.py:152-155` (`trigger_structure="decreasing"`, `segment_weights`); `spline_ssp_dec` |
| 12 | Radar-crop band features | **D (deliberately)** | Crops are selected on the outcome (`SquallNet audit and literature review.md:148`); no code |
| 13 | Convective-mode-stratified skill | **D** | — |
| 14 | Squall-line object catalog and object verification | **D** | — |
| 15 | Hard negatives plus one-sided smoothing | **D (deliberately deferred)** | `variants.md:231-237` |
| 16 | Time-lagged and exceedance-fraction HRRR | **B (partial)** | `newfeatures.py:195` (`lagged`); capped at f03 for the usable cycle (`variants.md:213`); **the 120–180 min window was dropped** (`variants.md:270`), so no lagged member reaches the 180-min segment; exceedance fraction not built |
| 17 | Fixed station base-rate offset | **D** | — |
| 18 | Labeling functions (Snorkel) | **D** (on the cut list) | `CLAUDE.md` Schedule |
| 19 | HRRR version logging; RRFS comparison | **D** | Not in `live.py:57-59` log columns |
| 20 | Development-winter benchmark release | **D** | Needs Connor's OK to publish |
| 21 | Lake-effect ingredient (lake − T850, fetch) | **D** | — |
| 22 | Isotonic vs Platt per horizon | **A (exploratory, Claude-run, 2026-12-02)** | Section 8 calibration variants (`results/challengers/protocol.md:98`; `results/diagnostics/calibration_blend.json`); beta calibration lowered AP 0.038 → 0.034 (`SquallNet method combinations and new methods.md:97`) |

#### 2c. Round 2 (`docs/research/reports/SquallNet method combinations and new methods.md`): Step 0 plus the ten-step plan (lines 245–258) and design recommendations

| Item | Status | Evidence |
|---|---|---|
| Step 0: regime rebuild, leakage test, f04, `t850_c`, masked score, 3-seed rerun | **B (partial)** | As round-1 item 8. A new T850 dependence is introduced: `lift_gradT850` uses HRRR `t850_c` (`src/squallnet/newfeatures.py:175,187`), and no lake-masked score exists (grep for masked or lake-mask scoring found only the fast-fall mask at `dataset.py:168`) |
| 1. Zero-fit diagnostics plus cache-only logit pool or stack | **B (partial)** | Pools: `src/squallnet/hybrid.py:174` (`fit_stack`: `linear_platt`, `logit_pool`, `logistic_stack`), `:236` (`stack_oof`). Diagnostics: `devdiag.py:92` (top-5-day false-alarm share). **Not built:** the v1–LightGBM false-alarm **overlap** (Jaccard of top-500, Yule's Q) that the report called "the single most useful unknown"; top-5-day share at equal day weights |
| 2. I-spline curves with SSP start | **B** | `splinehazard.py` (above) |
| 3. Physics-offset LightGBM (plus Poisson person-period variant) | **B (partial)** | `hybrid.py:102` (`PhysicsOffsetGBM`; SSP prior `:88`, cross-fitted v1 offset); candidates `hyb_offset_ssp`, `hyb_offset_v1`. **Not built:** the Poisson person-period variant; the within-day permutation falsifier (no permutation code in `hybrid.py` or `challenger.py`); the unit test of `eval_init_score` with AP early stopping (no test mentions it) |
| 4. Aux offset in the hazard, three-way decomposition | **B (partial)** | `src/squallnet/splineplus.py:72` (`AuxSpline`, base inputs, cross-fitted, `kappa()` `:90`). The aux model **subsampled to the strict count** is "not built yet" (`variants.md:203`) |
| 5. Upstream travel-time plus Hawkes on the spline offset | **B** | Hawkes sits on a cached v1 base (`run_sheet.md:58`), not on the spline offset |
| 6. Station-network lift as a 5th spline ingredient (Tiers A/B) | **B (partial)** | Tiers A and B in part; enters the trigger, not a monotone ingredient; Tier C not built |
| 7. Lagged HRRR, NMEP, trends, per-segment weights | **B (partial)** | `newfeatures.lagged` with `ssp_trend_f1_f3` (`variants.md:213`); uses the `hrrr_csnow_n25` neighbourhood (`newfeatures.py:220-221`); no 120–180 member; decreasing weights built |
| 8. Online day frailty | **B** | `hybrid.py:263` (`day_context`); `--frailty` stack option (`variants.md:95`) |
| 9. Physics-student distillation | **B** | `splineplus.py:97` (`StudentSpline`, mimic weights 0.3 and 1.0), `:123` (`fidelity`); EBM cross-check not built |
| 10. Near-miss or blowing-snow diagnostic, then ordinal or multiclass, plus hard negatives | **B (diagnostic) / C** | Deliberately deferred until `dev-diag` runs (`variants.md:231-237`) |
| Fractional-factorial screening with a placebo factor; Lenth PSE | **D** | No factorial or placebo code (grep) |
| Online-FDR (LORD++) column; confirmatory gatekeeping family | **D** | Ledger has Holm and BH only (`devstats.py:109-114`) |
| Comparable tuning budgets or expected-best-validation curves | **D** | — |
| Seed rules (≥ 3 screening, ≥ 5 finalists, seed-bagged better member as comparator) | **B (partial)** | 3 seeds in commands; no 5-seed or seed-bagged comparator scheduled |
| Proper-score secondaries: per-day log/Brier, component held-out log-likelihood, within-event-day station AP, storm-day share by an issue-time rule | **B (partial)** | `devstats.dm_hac` (daily Brier); within-event-day AP not found; storm-day definition by an issue-time rule not found |
| Spatial holdout region; pre-2020 winters | **D** (cut list; needs G0 and Connor's decision) | `SquallNet method combinations and new methods.md:259-269` |
| Conformal or Learn-then-Test threshold | **D** (cut list) | — |
| Feature store, prediction cache keyed by recipe, fixed bootstrap index | **B (partial)** | Recipe-hash cache (`results/challengers/protocol.md:56`; per-recipe keys fixed, `variants.md:245-247`); a saved shared bootstrap index array not verified |
| Colab route for long runs | **B** | `notebooks/experiments_colab.ipynb`, `exp-bundle`, `tests/test_colab_exp.py` (3 tests) |

#### 2d. Other reports, briefly
- **Method critique tier 1** (`results/method_critique_2026-12-02.md:31-41`):
  - #2 crash-safe scorer and #3 `weekly_score` hash check: **done in code** (B), `docs/isef/before_holdout_scoring.md:177-205`.
  - #1 blind audit, #4 power and decision table, #7 erratum, #8 notebook and public timestamp, #9 live plan: **open**.
  - #5 tuned LightGBM as a confirmatory comparator and #6 masked secondary scoring: **stopped** pending Connor's registration (`before_holdout_scoring.md:166-167,212-220`).
- **Challenger methods review / Rare-event diagnostics / ML weak-spots reports (2026-12-02):** their recommendations were run by Claude as challenger rounds 1–3 and the diagnostic panel (status A, exploratory).
  - Round 1: tuned LightGBM 0.042 vs v1 0.038 AP at 60 min (`results/diagnostics/analysis_dev.md:15-16`).
  - Round 2: "no round-2 fix was better than v1" (`docs/isef/provenance.md:43`).
  - Round 3: leaky, not to be cited (`docs/experiments/README.md:17`).
- **ISEF alignment prompt gaps** (`docs/research/reports/SquallNet ISEF alignment prompt gaps.md`) is **gitignored** (`.gitignore:27`), so it isn't part of the tracked record.

### Inferences
- **Code coverage of the round-1 and round-2 recommendations is high; evidence coverage is zero.** Roughly 20 of the code-able items have tested modules. Not one has a real-data output, so every research-grade claim they would support ("physics transfers better", "splines don't collapse", "α > 0") is still a hypothesis. They become evidence only when Connor runs `docs/experiments/run_sheet.md` steps 1–18 after registering each test in `results/challengers/protocol.md`.
- The items most important to research grade (round-1 items 1, 2, 3, 5, 7, 12, 13, 16, 17) are exactly the ones still at C or D. They are writing, deciding or documentation tasks, mostly Connor's under the authorship rules.
- Some round-2 mechanism falsifiers were specified but not coded: the v1–LightGBM overlap, the within-day permutation for the offset GBM, the subsampled-aux control and the day random effect in synthetic truth. Without them, several experiments can report AP but cannot fully run the "prove its mechanism" test the report's headline asks for.
- `lift_gradT850` brings T850 back into an experimental model while no lake-masked score exists. That recreates, for the new-feature track, the label-overlap risk the reports flagged for `t850_c`.

### Gaps
- The run-time cost of each experiment is mostly "not measured" (`docs/experiments/run_sheet.md:44-66`).
- Whether a shared, saved bootstrap index array (round 2, line 279) exists was not verified by reading `challenger.py` in full.
- Test pass status for today's tree was not re-run (by instruction). The last recorded full suite was 301 passed and 1 skipped, before the experiment code (`docs/isef/PROGRESS.md:216`). 344 `def test_` functions exist now (count over `tests/*.py`); the outcome of the newest ones on a full run isn't recorded in the docs read.

---

## Q3. Research-grade dimensions: what exists vs what is missing

### Takeaway
The pipeline, registrations and safeguards are strong, and the guarded one-shot holdout scorer, hashes and pinned environment stand out. The evidence layer is thin. All real numbers are Claude's development-winter numbers. The label has no human audit. The operational comparisons (LAMP, NWS warnings) and the physics-interpretability products (curves, ablations) have code but no output. Out-of-sample proof is entirely pending.

### Cited Findings

**Verification metrics and baselines**
- *Exists:*
  - Baselines in the scorer: SSP, HRRR VIS at the grid point, within 10 km and within 25 km, persistence and default LightGBM (`results/freeze_basis_review.md:92-96`; `src/squallnet/live.py:55-56`).
  - Metrics: AP primary (`results/stage2_revision_protocol.md:146`); CSI, POD and FAR at max-CSI and bias-3 operating points; Brier and reliability; lead time; Diebold–Mariano (`:148-155`; `src/squallnet/evaluate.py:121-347`).
  - SEDI, partial AUC and CORP in the diagnostics (`src/squallnet/diagnostics.py:16-24,91,162`).
  - SSP implementation checked against MetPy and one known case (`results/tables/ssp_known_case_20220328.json`).
- *Missing:*
  - **The tuned LightGBM is not a confirmatory comparator**; the holdout and live use the default (AP 0.0065, "strawman") (`docs/isef/before_holdout_scoring.md:212-215`).
  - No station-climatology reference.
  - SSP Δθe sign unresolved (`thermo.py:114`).
  - No hourly LAMP on past winters, so the LAMP comparison is live-season only (`docs/plan.md:189`; `results/stage2_revision_protocol.md:155`).

**Statistical significance and multiplicity**
- *Exists:*
  - Paired day bootstrap, 1,000–2,000 resamples, seed 0 (`results/challengers/protocol.md:18`).
  - Holm per round with a seed-noise margin (`:38-39,57`).
  - New code: project-wide Holm and BH ledger, (k+1)/(B+1), BCa, day-swap permutation, HAC Diebold–Mariano, power simulation and winner's-curse tools (`src/squallnet/devstats.py:49-283`). Unit tests only.
- *Missing:*
  - No power statement or decision table written by Connor (`before_holdout_scoring.md:165,236-249`).
  - The holdout's chance of passing is about 30–55% even if the model is better; the minimum detectable ΔAP is about 0.064 (`:226`).
  - No quiet-winter or minimum-onset rule (`:246`).
  - The ledger has never been run.
  - About 44 development tests are corrected only within rounds (`SquallNet method combinations and new methods.md:227`).
  - No seed term in the intervals.

**Label quality and audit**
- *Exists:*
  - 222 Claude verdicts.
  - G1 precision 0.66, 0.72, 0.70 and 0.62 (fresh round 26/42, 0.47–0.75).
  - Whole-label estimate 0.74–0.84, plausible 0.62–0.88, resting on 6 fresh fast-fall events (`results/g1_report.md:23-35,45`).
  - Pre-registered fast-fall subset scored alongside (`:49-56`).
  - Blind-audit tool ready (`src/squallnet/labelaudit.py`).
- *Missing:*
  - **No human verdict at all** (`docs/isef/provenance.md:26`).
  - Recall never measured.
  - Claude judged the same IEM N0Q composite the radar rule uses, after the thresholds were tuned on those verdicts (`results/method_critique_2026-12-02.md:33`).
  - No second radar source.
  - The gust rule is AND in the docs but OR in the code (34/237).
  - Non-strict onsets are scored as negatives, with no masked secondary (`before_holdout_scoring.md:217-220`).
  - The catalog has about 0.2 events per station-winter, against about 1.2 in published site climatologies, which makes recall essential (`SquallNet audit and literature review.md:29`).

**Reproducibility**
- *Exists:*
  - Label hash with an identity test (`docs/isef/reproduction_runs.md:35`).
  - Frozen network, calibrator and code sha256 in `models/frozen/freeze_record.json` (`docs/stages.md:122`).
  - `requirements.txt` with 77 exact pins (pip freeze 2026-11-25, Python 3.12.10).
  - Provenance manifests for every download (`data/provenance/*_manifest.csv`).
  - Colab extraction logs and zip sha256s (`data/provenance/colab_hrrr_v2/`).
  - Recipe-hash prediction cache.
  - The holdout scorer records its commit and file hashes.
  - 344 test functions.
  - Scratch scripts archived (`scripts/archive/`).
- *Missing:*
  - **No Connor reproduction run**: every "Must" row in `docs/isef/reproduction_runs.md:35-46` is open.
  - Round 3 is not reproducible from repo commands as originally run (`:43`).
  - Training determinism is unverified (`:29`).
  - No commands recorded in `notebook.md`.
  - No clean-clone rebuild.
  - The public repo stops at the freeze: `main` is 45 commits ahead of `origin/main`, and all later protocols are timestamped only in the private repo (`git rev-list`; checklist row 18, `before_holdout_scoring.md:173`).

**Physical interpretability**
- *Exists:*
  - Monotone SSP-ingredient nets plus a trigger in the frozen model.
  - `curves` and `ablations` commands (`src/squallnet/season.py:416,490-503`).
  - I-spline alternative with an SSP start and an effective-basis count (`splinehazard.py:69,208`).
  - Synthetic-truth curve recovery (`synthtruth.py:88`).
- *Missing:*
  - **No ingredient-curve figure and no ablation run** (`docs/isef/compliance_audit.md:103`).
  - v1's nets use only 1–3 effective units (same source).
  - The physics model does not beat tuned LightGBM on skill (0.038 vs 0.042 at 60 min; `results/diagnostics/analysis_dev.md:15-16`).
  - v1's 60- and 180-min rankings are nearly identical (Spearman 0.984, `:66`).

**Out-of-sample proof**
- *Exists:* Two pre-registered confirmatory tests, untouched: the 2025–26 holdout (prepared, fingerprinted, scorer crash-safe) and the 2026–27 live season (running from the freeze tag) (`results/stage2_revision_protocol.md:142-157`; `results/holdout_prep_record.md:5`).
- *Missing:*
  - G2 failed on its pre-registered criterion, so 2024–25 is development data.
  - The AP endpoint was registered after AP was seen to pass on 2024–25 (`SquallNet audit and literature review.md:31`).
  - No holdout or live result yet.
  - No live analysis plan: no window, data cutoff, minimum-onset rule or HRRR/RRFS change policy (`before_holdout_scoring.md:251-260`).
  - The holdout rehearsal on 2024 has not been run.
  - The spatial-transfer code exists but no fresh region is planned (cut list).

**Operational comparisons**
- *Exists:*
  - HRRR VIS ×3 and SSP scored in G2 and the freeze basis.
  - NWS SQW comparison code at a matched false-alarm rate on warning-eligible events (`src/squallnet/season.py:529-560`; eligibility = non-lake, recovered, onset ≤ freezing, `src/squallnet/lakefinal.py:56`).
  - SQW archive downloaded (`data/provenance/sqw_manifest.csv`).
  - Live job archives LAMP and active SQWs hourly (`live.py:335-336`).
  - LAMP scoring code (`season.py:132-216`; `LAMP_LATENCY_MIN` marked UNVERIFIED, `:31`).
- *Missing:*
  - The **SQW comparison has never been run** on any winter.
  - Eligibility doesn't exclude hours under Winter Storm or Blizzard Warnings (no WSW or Blizzard logic in `sqw.py`/`season.py`), as NWS Instruction 10-513 requires (`SquallNet audit and literature review.md:49`).
  - No ¼ SM sub-label for SQW's stricter threshold.
  - NWS false alarms are counted per warning polygon and the model's per station-hour, so the match is approximate (`season.py:536-545` docstring).
  - The LAMP comparison is limited to the live season.

### Inferences
- The project meets the "design" half of research grade (splits, sealed test, registrations, hashes, guarded scorer) better than most student work. It misses the "evidence" half: human-validated labels, results run by the student, interpretable outputs, operational comparisons actually computed.
- The single most consequential missing evidence is the human label audit. Every absolute number is skill "against the rule-defined catalog" until it exists (`results/method_critique_2026-12-02.md:33`).

### Gaps
- Whether `tests/test_features.py` (the frozen leakage test) perturbs catalog or coverage wasn't read. Round 1 says it perturbs future observations and HRRR but not the catalog or coverage, and it hard-codes the same 75-min latency as the code (`SquallNet audit and literature review.md:16,39`).
- No recorded HRRR f04 posting latency exists. The frozen `features.hrrr_window_features` still reads the usable cycle's f04 (`docs/experiments/variants.md:281`).

---

## Q4. Open integrity and provenance problems

### Takeaway
The open problems are mainly about authorship and process, not data. The biggest are:
1. G0 is unresolved, with real-data work, the freeze and the live log all before any research plan or form.
2. Every reported number and gate check was made by Claude, against the project's own rule.
3. All 222 label verdicts are Claude's.
4. There are no notebook entries or human checks.

Technical integrity items are open too: the round-3 leak (fixed in code, not rerun), unmeasured f04 latency, the gust-rule doc/code mismatch, the SSP sign, and conflicting records on who chose G2 Option A.

### Cited Findings
- **G0 and start date.** Real data from 2026-11-25 19:49, holdout raw files 2026-11-26, live job 2026-12-02. No plan or forms (`docs/isef/start_date_options.md:13-24`). Three routes are laid out (A full disclosure, B plan before the confirmatory tests, C restart), none chosen. Route B can't cover the live log started 2026-12-02, the Claude-built frozen model, the Claude-designed label or the Claude-downloaded holdout (`:51-60`). Whether an AI agent running downloads, labeling and training is acceptable is for the SRC; the AI Use Table has no row for it (`:33`).
- **"Every reported number from Connor's run" was broken.** All reported numbers and gate checks from 2026-11-25 to 2026-12-06 came from Claude's runs (`CLAUDE.md` fair-test rules, 2026-12-06 note; `docs/stages.md:197-200`). None has been reproduced by Connor (`docs/isef/reproduction_runs.md:5`).
- **Delegated decisions.** The label rules, radar thresholds, fast-fall subset, lake zone, label freeze, seeds, freeze basis, primary endpoint, Holm families and the G3 substitution were all decided by Claude under "do what's best" (`docs/isef/provenance.md:76-103`). The G2 Option A choice has **conflicting records**: "Connor chose" (`results/g2_attempt2_protocol.md:3`) vs "Claude chose" (`ai_log.md:31`; `docs/stages.md:113`) (`provenance.md:36,96`).
- **Pre-registration lives only in AI-written files.** `notebook.md` is empty. The label commit and the freeze commit were made by Claude under Connor's identity (`provenance.md:29,39`). Later protocols are not public (`before_holdout_scoring.md:173`).
- **Round-3 leak.** Regime features were averaged over rows filtered by `label_ok` (1-minute coverage up to about 3 h 40 min after issue) and `in_event` (`SquallNet audit and literature review.md:37-41`). `features_xn.py` fixes this, but the rerun hasn't been made, and round-3 numbers (`lgbm_aux_x` +0.038) must not be cited (`docs/experiments/README.md:17`; `before_holdout_scoring.md:265`). The frozen v1 is unaffected (its 18 inputs have no regime features) (`SquallNet audit and literature review.md:103`).
- **f04 latency.** Never measured. The tool is built but not run (`src/squallnet/hrrrlatency.py`; `run_sheet.md:65`). It matters for the frozen model, which reads f04, and the checklist asks for it before holdout scoring (`before_holdout_scoring.md:267`).
- **Label documentation mismatch.** Gust OR in code vs AND in docs, 34 of 237 events (`before_holdout_scoring.md:163`).
- **Interview risk.** Twenty-five of 100 points score independence, and the lever scores note that "A high lever score doesn't help if the work can't be shown to be Connor's" (`docs/isef/compliance_audit.md:97`).
- **Smaller open items:**
  - figure captions: the hard-coded "Graph created by Connor" caption was corrected (`season.py:499-503`);
  - citation fixes listed in `docs/isef/citation_check.md`;
  - a username path in public `docs/research/audit2_squallnet.md:5` (Q5);
  - the scratch worktree `D:\claude\scratch\wt_rehearsal_check` still to remove (`docs/isef/PROGRESS.md:254-258`);
  - `.claude/settings.json` deliberately does not deny `git push` (`PROGRESS.md:249`);
  - whether the live job keeps running while the SRC question is open is undecided (`before_holdout_scoring.md:159`).
- **Live season.** Counted from the freeze time (2026-12-02T05:17:35Z), while `README.md:115` says 2026-12-15. No analysis window is registered (`docs/isef/provenance.md:102`).

### Inferences
- The integrity problems are ordered by reversibility. The SRC answer and route choice decide what can still count as Connor's work. The blind audit, erratum, decision table and live plan have to land **before** the one-shot holdout scoring. Reproduction runs and the experiment runs can follow, but must be his runs with commands recorded.
- The technical items are each small and bounded. None invalidates the frozen model or the sealed tests, provided round-3 numbers stay uncited and the f04 latency is measured and disclosed.

### Gaps
- The SRC's view (route A/B/C, eligibility of AI-collected data) is unknowable from the repo.
- The fair identity and deadlines are unknown (Q1), so the timeline can't be fixed (`docs/isef/timeline.md:9-15`).
- Whether Connor has already seen Claude's verdict files (which would weaken his blind audit) is unknown (`docs/isef/label_audit_requirements.md:15`).
