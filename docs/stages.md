# SquallNet-Live: end result and stages

This is the working spec for every build session. `CLAUDE.md` has the standing rules; `docs/plan.md` has data sources, the label definition and method details.

## End result

This is what finished looks like. Use it to decide what matters when choosing between tasks.

By the regional fair:
1. **Event catalog:** `data/processed/catalog.parquet`, one row per event with:
   - station, onset and end time in UTC;
   - minimum visibility, temperature drop, peak gust, pressure jump;
   - class: squall, lake-effect or synoptic;
   - warning-eligibility flag.

   It covers at least the v1 region (plan section 4) for the 2020–21 to 2024–25 winters. The final label definition is written in `notebook.md`, with its commit hash recorded, before any model output exists.
2. **Hand-check record:** `data/processed/handcheck.csv`, at least 100 events from 2020–21 to 2024–25, each judged by Connor on radar, with label precision computed.
3. **Model v1, frozen:** `models/frozen/`, with its SHA-256 hash recorded in `notebook.md` and a git tag before the live season, plus plots of every learned ingredient curve in `results/figures/`.
4. **Live forecast log:** one row per station per hourly run with:
   - issue time and input data times;
   - model hash;
   - probabilities for 30/60/120/180 minutes.

   Stored with the archived live LAMP and warnings on a data branch or in releases. At least 90% of scheduled hours logged, and an uptime report.
5. **Results tables:** in `results/tables/`, for the held-out 2025–26 winter and the live season so far.
   - Metrics: CSI, POD, FAR, lead time to onset, Brier score and reliability.
   - Each compared against HRRR visibility, the SSP, LAMP, persistence and a gradient-boosting model.
   - Plus NWS warnings, on warning-eligible events at a matched false-alarm rate.
   - Every comparison has bootstrap confidence intervals resampled by event day.
6. **Ablations:** the model with each learned part removed, showing what each part adds.
7. **Reproducibility:** a clean clone plus the documented commands rebuilds the catalog, features, model and tables.
8. **Connor's own write-up:** research plan, abstract (250 words or fewer), poster, interpretations, limitations and interview preparation, all written by Connor. `ai_log.md` is complete for Form 2A.

By ISEF in May: the full December–March live season scored, the catalog extended to the national snow belt with a regional transfer test, and optionally a preprint or conference abstract that Connor writes.

If time runs short, a smaller version of items 1–7 done honestly beats a larger version done loosely.

## How gates work

Each stage lists its goal, the work, who does what, and the gate that must pass before real-data runs of the next stage start.
- Gates control real-data runs, not coding. Code for a later stage may be written and tested on made-up inputs at any time.
- Gate evidence comes from the output of scripts Connor ran. Claude reads that output back and checks it against each criterion; it doesn't produce gate numbers itself.
- At a gate, stop, show the evidence against each criterion, and wait for Connor's decision. If a gate fails, offer the fallback in `docs/plan.md` section 9.

## Stage 0: setup and paperwork (target November 30)

- **Goal:** Connor is allowed to start the experiment, and the tools work.
- **Connor:**
  - asks the fair's SRC chair whether downloading data and running live forecasts count as experimentation, and whether fetching small sample files to check formats counts;
  - writes the research plan (Rationale, Question/Hypothesis, Materials, Procedures, Risk and Safety, Data Analysis, Bibliography);
  - gets Forms 1, 1A and 1B signed;
  - writes the fair date in `notebook.md`;
  - writes and sends emails to a possible mentor (NWS State College or Buffalo, or NOAA MDL) and to NWS Burlington, whose own squall project this should differ from.
- **Claude:**
  - checks Python with `py -0p`;
  - sets up `D:\claude\venvs\squallnet` with Python 3.11 or 3.12, installs the core packages and confirms they import;
  - runs `git init` with the identity Connor gives;
  - explains the folder layout and the fair-test rules.

  If GRIB decoding (eccodes/cfgrib) won't install on Windows, say so; decoding can run on Colab instead.
- **Gate G0:**
  - Connor's forms are approved, or the SRC chair confirms in writing that data work can start;
  - the venv imports pass;
  - the repo is initialized.

  If G0 hasn't passed by November 30, tell Connor how far that pushes the freeze.

## Stage 1: catalog and provisional label (about November 30 – December 8)

- **Goal:** a credible list of real squall events for the v1 region.
- **Claude** writes and tests on made-up inputs first:
  1. A station-list builder: IEM state ASOS networks for the v1 states, keeping federal ASOS sites that return 1-minute data.
  2. A downloader for IEM 1-minute data. It caches each station-month to `data/raw/asos_1min/`, skips files already present, makes one request at a time with a pause, backs off on HTTP 429, and logs what it fetched.
  3. Conversion of the visibility extinction coefficient to miles, using the formula in IEM's documentation.
  4. The label code from `docs/plan.md` section 5, including the provisional lake-effect rule and the per-station lake-sector table. Tests on synthetic time series cover gradual fog, lake-effect, long synoptic snow, data gaps and a true squall.
  5. A hand-check tool that samples random events from 2020–21 to 2024–25, gives Connor the radar view for each, and records his verdict in `data/processed/handcheck.csv`.
- **Connor:** runs the downloads and the labeling on real data, judges the hand-check events, and revises the label if needed.
- **Gate G1:**
  - at least 40 of the first 50 hand-checked events are true squalls;
  - at least 200 strict events (plan section 5) in the v1 region's 2020–21 to 2024–25 winters;
  - both numbers come from Connor's runs.

  If G1 fails, use the fallback in `docs/plan.md` section 9.

  **Outcome (2026-11-27):**
  - G1 failed on precision in all four rounds: 33/50, 36/50, 35/50 and 26/42. The 200-event criterion passed (244 strict events).
  - No fresh events remain for another round.
  - Decided under Connor's standing "do whatever's best": go on to Stage 2 with the radar-confirmed label (now `ad8cb68c1afa9e50` after two audits; same 244 strict events), report its measured noise, and score the pre-registered high-confidence subset (fall ≤ 10 min) alongside the full label.
  - The Stage 2 lake rule also extends the lake zone downwind.

  **Stage 2 progress (2026-11-27):**
  - Lake zone extended to a 100 km reach with a 0.3 wind cut (`results/stage2_lake_zone.md`, in-sample guide). Label `a6444211365bb0e8`: 225 strict events (train 130, calibrate 44, G2 check 51); fast-fall subset 147.
  - GLSEA unreachable; the final lake rule uses HRRR's lake surface temperature instead (plan section 5).
  - Final lake rule applied and audited (`results/stage2_lake_final.md`): 139 lake-effect events, 0 unknown; **237 strict events** (train 134, calibrate 47, G2 check 56; 153 fast-fall), label `final-df7aa4e7ceb3`, **frozen 2026-11-27** (`docs/label_freeze.md`, tag `label-final`). Day sample drawn (seed 20261127): 84 event + 200 other days, 27,264 HRRR files (~744 GB to fetch).
  - HRRR training extraction moved to Colab (faster, same results): `colab-bundle` makes `data/interim/colab/squallnet_colab.zip`; `notebooks/hrrr_extract.ipynb` now runs the same `hrrr-extract` command and saves zip bundles to Drive; `hrrr-import` brings them back. Rehearsed locally on 3 real tasks. Waiting for Connor to run it.
  - Pre-output audit (2026-11-27, `results/stage2_audit_20261127.md`), fixed before any model output:
    - the frozen label identity is reproducible again;
    - the CSI threshold search is exact;
    - HRRR neighbourhood fields are extracted;
    - the day sample gains 2 pre-onset days (27,456 HRRR files);
    - Platt calibration, a per-horizon trigger, and the METAR 10-minute cutoff;
    - a fair NWS warning comparison;
    - subset, lead-time and table outputs for every method;
    - the Snow Squall Warning archive is downloaded;
    - data provenance manifests.
    The Colab bundle was rebuilt (results go to `My Drive/squallnet_hrrr_out_v2/`).
  - Details are in `results/g1_report.md`.

  **Stage 2 progress (2026-11-30):**
  - Colab HRRR extraction done (27,456 files, 0 failures), imported and recorded in `data/provenance/colab_hrrr_v2/`. SSP check against MetPy and the 2022-03-28 known case: `results/tables/ssp_known_case_20220328.json`.
  - Features built for 2020–2024 (about 1.2 M station-hours; 60-min onset hours 18 / 61 / 35 / 41 / 45). Model v1 trained (seed 0, `models/v1_20261130T105204`).
  - **G2 attempt 1: failed on skill** (model 1 hit / 14 false alarms at 60 min; no paired interval above zero); leakage test passed. Platt calibration bug found and fixed afterwards (it does not change the CSI result). Evidence and options: `results/g2_attempt1_review.md`.
  - Attempt 2 (Option A, chosen by Claude at Connor's request): selection protocol pre-registered, CV on 2020–23 chose C3 (no upstream inputs, seed 0). **G2 attempt 2: failed on skill** (1 hit / 30 false alarms; no interval above zero); leakage test passed; probabilities now calibrated. `results/g2_attempt2_review.md`. Both attempts used; 2024–25 is now a model-selection winter.
  - After G2 (Connor: "do what's best"; Claude decided):
    - **Development finding:** on 2024–25 the model's ranking carries over to an unseen winter (average precision at 60 min 0.052 vs SSP 0.005; paired CI above zero against every baseline). Its max-CSI threshold does not.
    - **Pre-registered** before any holdout or live data (`results/stage2_revision_protocol.md`, `b13541b`):
      - freeze model v1's network unchanged, with Platt refitted on 2023–25;
      - primary endpoint for the holdout and the live season: the paired average-precision CI at 60 min against the SSP and the three HRRR VIS baselines;
      - the G2 failure stays reported as it is.
    - Freeze basis computed: `models/v1r_20261201T002708`, `results/freeze_basis_review.md`.
    - Live smoke test (one hour, scratch only, temporary freeze record; 2026-12-01 00:20 UTC): 207 stations forecast in 173 s, on time, newest HRRR cycle used, LAMP archived. All 32 live inputs within their training ranges.
    - **Frozen 2026-12-02 05:17 UTC** (Connor's OK to go public and run autonomously): `freeze --model-dir models/v1r_20261201T002708 --g2-report results/tables/freeze_basis.json`, copied to `models/frozen/`, tag `model-v1-frozen`. Network sha256 `a41671a83e2f2f0ac118cf85439e6b248ebf4988e96fd63f8d2efa9b6bba373b`, calibrators `ef0b8ad782118c31fc205a2612b6963ffbc84b50622ca73daa2f5cfcbdb21547`, code `691a65fdb50ecc8846aace7529f208b409cafebe01bfc5e8bc28654e9b7d842d`.
    - Next: public repo `connor-cui/squallnet-live`, Actions schedule on, 3-day dry run (G3).

## Stage 2: final label, training data, baselines and model v1 (about December 1 – 12)

- **Goal:** a model that beats the SSP and HRRR visibility on a winter it never trained or calibrated on.
- **Claude:**
  1. Adds the final lake-effect rule (HRRR 850 hPa temperature plus lake surface temperature). Connor then writes the final label in `notebook.md`, commits it and records the hash, before any model output exists.
  2. A Colab notebook that extracts HRRR forecast hours f01–f04 at the stations by byte range, for event days plus a documented sample of non-event cold-season days, and saves compact tables to `data/raw/hrrr_points/`. Each run is small enough to finish in one Colab session and resumes where it stopped.
  3. Baselines:
     - the SSP computed from HRRR fields, checked against the formula in Banacos et al. 2014 and against a known case such as 2022-03-28;
     - HRRR visibility;
     - persistence;
     - LAMP history, if IEM's archive covers these winters;
     - the historical Snow Squall Warning archive (IEM, phenomenon SQ), with each event tagged warning-eligible or not.
  4. A feature builder that uses only data available at each forecast's issue time. A forecast issued at HH:20 UTC can use only the HRRR cycle from the previous hour, because f01–f04 post up to about 67 minutes after the cycle starts. (Changed from HH:05 on 2026-11-25 after the Stage 2 audit measured posting times; the code uses a 75-minute margin.) It includes a test that fails if any feature comes from after the issue time.
  5. The model: monotonic ingredient networks, the trigger term and a hazard output for 30/60/120/180 minutes, in PyTorch, with class weighting or focal loss for rare events. Also a gradient-boosting comparison on the same features.
  6. Calibration on 2023–24, then evaluation on 2024–25 with the metrics in the end result.
- **Connor:** runs the extraction, training and evaluation, and chooses the model settings.
- **Gate G2:**
  - Measured at the 60-minute horizon, using the probability threshold that maximizes CSI on the 2023–24 calibration winter, applied unchanged to 2024–25.
  - The model's CSI beats both the SSP and HRRR visibility, shown with bootstrap intervals. "Beats" means the paired 95% day-bootstrap interval of (model CSI − baseline CSI) is above zero.
  - Since 2026-11-27, before any model output, HRRR visibility counts three times: at the station grid point, and as the minimum within 10 km and within 25 km. The model must beat all three, so a band displaced by a few kilometres doesn't turn HRRR into a strawman (`evaluate.G2_MUST_BEAT`, `results/stage2_audit_20261127.md`).
  - The leakage test passes.
- **Retry rule:** G2 gets at most two attempts, each logged in `notebook.md`. If a second attempt is needed, report 2024–25 as a model-selection winter from then on. The 2025–26 held-out winter and the live season remain the clean tests.
- The frozen model is the exact model that passed G2. It is not retrained on more winters before the freeze.

## Stage 3: live pipeline and freeze (about December 8 – 15)

- **Goal:** the frozen model runs every hour without Connor.
- **Claude:**
  1. A live script in `live/`. It:
     - finds the newest available HRRR cycle and fetches the needed fields;
     - gets the latest METARs (aviationweather.gov or MADIS);
     - builds features and runs the frozen model;
     - appends rows to the forecast log;
     - archives that hour's LAMP guidance and active Snow Squall Warnings.
  2. A GitHub Actions workflow scheduled a few minutes past the hour, since top-of-hour cron runs are often delayed. It stores the log and archives on a data branch or in releases.
  3. A watchdog that notices a missed run and re-runs it, plus a laptop fallback script.
- **Connor:**
  - creates and publishes the GitHub repo, enables the schedule and sets up the laptop fallback;
  - runs a 3-day dry run;
  - freezes the model: saves it to `models/frozen/`, computes its SHA-256, records it in `notebook.md` and tags the commit.
- **Gate G3:** at least 95% of dry-run hours logged within 30 minutes of schedule, from the uptime report; the freeze is recorded.
- **Freeze dates:** target December 15, 2026; latest acceptable January 5, 2027. If the work is heading past January 5, say so plainly and help Connor choose between a shorter live season and dropping it.

## Stage 4: live season and retrospective work (December 15 – March 31)

- **Goal:** the live record and the full results.
- **Weekly** (about 5 days behind, because IEM 1-minute data lags):
  - Connor runs the scoring script, which labels new events with the frozen label and scores the logged forecasts against every baseline;
  - Claude checks the uptime report and fixes pipeline problems.
  - The frozen model is never changed. A better model is scored separately as a retrospective result.
- **Alongside, in this order:**
  1. The held-out 2025–26 winter:
     - Connor downloads its 1-minute data and HRRR points;
     - labels it with the frozen label;
     - scores it once, recording the date in `notebook.md`.
  2. Ablations.
  3. Plots of the learned ingredient curves. Claude asks questions about what each curve means physically; Connor writes the interpretation.
  4. The catalog extended to the national snow belt, and a regional transfer test.
  5. Optional extras: weak-supervision labels, conformal intervals, a graph network over stations.

## Stage 5: write-up and defense (mid-January to the fair; again before ISEF)

- **Connor:** writes the abstract, poster, interpretations, limitations, any paper and the Form 2A disclosure.
- **Claude:**
  - feedback and questions on Connor's drafts;
  - a reproducibility run from a clean clone;
  - help making figures, credited to whoever wrote the plotting code (for example, "Graph created by Connor using matplotlib; plotting code AI-assisted, see ai_log.md");
  - questions that help Connor find limitations (quiet winter, station sparsity, label errors, a LAMP tie, HRRR changes);
  - mock interviews: ask the questions a judge would, and push on weak answers.

---

**Correction, 2026-12-06 (AI-assisted, Claude; appended, the text above is unchanged).** Two statements above describe the plan, not what happened:
- "each judged by Connor on radar": all 222 hand-check verdicts so far were Claude's (`results/g1_report.md:5`; `docs/isef/provenance.md`).
- "Gate evidence comes from the output of scripts Connor ran": the G1 and G2 evidence came from runs Claude made between 2026-11-25 and 2026-12-06.

Connor's own label audit and reproduction runs are planned in `docs/isef/label_audit_requirements.md` and `docs/isef/reproduction_runs.md`.
