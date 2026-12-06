AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Judging preparation: fact lists only

Nothing here is an answer, a limitation section or board text. The questions point to the files and lines to read so you can work out **your own** answers. The interview is 25 of 100 points, and the criteria include "degree of independence in conducting project" and "understanding interpretation and limitations of results" (Grand Award criteria page). Interview length: no official 2026–27 source was found.

Questions marked **(say-back)** are the "explain it, then say back why it matters" items that `CLAUDE.md` (Working style) would normally ask during work. They were skipped in this session and collected here.

## Interview questions (54), with where to look

### The label and the hand checks

| # | Question | Read |
|---|---|---|
| 1 | What exactly counts as a snow-squall onset in your label? | `src/squallnet/label.py:28-106`; `docs/label_freeze.md` |
| 2 | Why a fall from ≥ 3 mi to ≤ 0.5 mi within 30 minutes? | `src/squallnet/label.py:28-29,41`; `docs/plan.md` §5; `docs/handcheck_criteria.md:91` |
| 3 | Is the gust rule OR or AND, which one is frozen, and why do the documents disagree? | `src/squallnet/label.py:283-284`; `docs/label_freeze.md:18`; `docs/plan.md:51,56`; `results/method_critique_2026-12-02.md:39` |
| 4 | How were the radar thresholds (10 dBZ, ≥ 15% of 10 km, ≤ 40% of 100 km) chosen, and on what data? | `src/squallnet/radar.py:32,251-252`; `docs/handcheck_criteria.md:68-99` |
| 5 | Who judged the 222 hand-check panels, and what does that mean for your precision estimate? | `results/g1_report.md:5`; `results/stage2_audit_20261127.md:32`; `provenance.md` |
| 6 | G1 failed four times. Why did the project go on? | `results/g1_report.md:187,247`; `docs/stages.md:88` |
| 7 | What did your own blind audit find, for precision and for missed squalls? | `label_audit_requirements.md`; `results/label_audit_results.json` (after your audit) |
| 8 | Why a 100 km / 0.3 lake zone, and HRRR lake temperatures instead of GLSEA? | `results/stage2_lake_zone.md:23-31,58`; `results/stage2_lake_final.md:9-15` |
| 9 | What does "skill against the rule-defined catalog" mean, and why report it that way? **(say-back)** | `results/method_critique_2026-12-02.md:33` |
| 10 | Why calibrate visibility on automatic (AUTO) reports only? | commit `907045f`; `ai_log.md:16`; `src/squallnet/visibility.py` |
| 11 | Hours before lake-effect or missing-radar events count as "no squall". Is that fair to the baselines? | `results/method_critique_2026-12-02.md:38`; `src/squallnet/dataset.py:115-116` |

### Data and features

| # | Question | Read |
|---|---|---|
| 12 | Which HRRR run does a forecast issued at HH:20 use, and why the 75-minute margin? | `README.md` (Timing paragraph after the Stage 2 commands); `src/squallnet/hrrr.py` |
| 13 | Why sample event days plus 40 other days per winter, and what do the weights do? | `docs/label_freeze.md` (day sample); `README.md` (HRRR extraction cost) |
| 14 | How do you know no input can see the future? **(say-back)** | `tests/test_features.py`; `results/method_critique_2026-12-02.md:17` |
| 15 | Why only 18 inputs when far more HRRR data was extracted? | `results/method_critique_2026-12-02.md:47` |
| 16 | What gaps are there in the 1-minute data, and how do they affect the catalog? | `README.md` (Timing paragraph); `ai_log.md:19` |
| 17 | Why these stations and states? | `src/squallnet/config.py:30`; `src/squallnet/stations.py` |

### The model

| # | Question | Read |
|---|---|---|
| 18 | What is a discrete-time hazard model, and why use one instead of a plain classifier? **(say-back)** | `src/squallnet/model.py`; Singer & Willett 1993 (`citation_check.md` C15) |
| 19 | What do the monotone ingredient networks guarantee, and why those four directions? | `src/squallnet/model.py` (`DIRECTION`); `docs/decisions_to_confirm.md:43` |
| 20 | What does the trigger network add to the SSP ingredients? | `src/squallnet/model.py`; `src/squallnet/season.py` (`ABLATIONS`) |
| 21 | Why weight positives 20×, and what went wrong at 1×? | `docs/decisions_to_confirm.md:41`; `results/method_critique_2026-12-02.md:83` |
| 22 | What is Platt calibration, and what was the convergence bug? | `ai_log.md:30`; `src/squallnet/evaluate.py` (`PlattCalibrator`) |
| 23 | How is the Snow Squall Parameter computed, and how does your model relate to it? | Banacos, Loconto & DeVoir 2014 (`citation_check.md` A1/A2); `src/squallnet/thermo.py` |
| 24 | What do your learned ingredient curves show physically? | `src/squallnet/season.py:339` (the figures aren't made yet) |
| 25 | A tuned gradient-boosting model scores about the same. What does the physics structure buy? | `results/diagnostics/analysis_dev.md:15-16`; `results/challengers/protocol.md` §9 |

### Evaluation and statistics

| # | Question | Read |
|---|---|---|
| 26 | Why average precision as the endpoint instead of CSI, and when was that decided? **(say-back)** | `results/stage2_revision_protocol.md:12-44`; commit `b13541b` |
| 27 | What is a paired day bootstrap, and why resample whole days? **(say-back)** | `src/squallnet/evaluate.py:207`; `results/stage2_revision_protocol.md:42` |
| 28 | HRRR visibility is near chance on your target. Is it a fair baseline? | `results/method_critique_2026-12-02.md:36,75` |
| 29 | Your holdout test is underpowered. What is its power, and what would a failure mean? | `results/method_critique_2026-12-02.md:36`; `docs/research/critiques/statistics_preregistration.md:23,202`; `before_holdout_scoring.md` |
| 30 | Why compare with NWS warnings only on warning-eligible events at a matched false-alarm rate? **(say-back)** | `CLAUDE.md` (fair-test rules); `results/method_critique_2026-12-02.md:76` |
| 31 | What does "scored once" mean, and how is it enforced? **(say-back)** | `src/squallnet/season.py` (`holdout_score`); `results/holdout_prep_record.md` |
| 32 | Why didn't the max-CSI threshold transfer between winters? | `results/g2_attempt1_review.md:29`; `results/freeze_basis_review.md` |
| 33 | You compared many recipes. How did you guard against false discoveries? | `results/challengers/protocol.md:57,79,121` (Holm families) |
| 34 | Are the probabilities calibrated? What about the 3-hour forecasts? | `results/method_critique_2026-12-02.md:77`; `results/diagnostics/analysis_dev.md` |
| 35 | Why report the per-winter mean AP next to the pooled AP? | `results/method_critique_2026-12-02.md:71` |

### Gates, the freeze and pre-registration

| # | Question | Read |
|---|---|---|
| 36 | G2 failed twice. Why freeze anyway, and who decided? | `results/stage2_revision_protocol.md:3`; `ai_log.md:33`; `provenance.md` |
| 37 | Is the live model "the model that passed G2"? | `CLAUDE.md:43`; `results/g2_attempt2_review.md:22` |
| 38 | How can a judge check that your pre-registrations came before the results? | tags `label-final`, `model-v1-frozen`; `compliance_audit.md` item 36 |
| 39 | Why did the live season start on 2 December instead of 15 December, and what is the scoring window? | `README.md:115`; `src/squallnet/season.py:181`; `results/method_critique_2026-12-02.md:41` |
| 40 | Why was the 3-day dry run replaced by a one-hour test? | commit `756b533`; `docs/stages.md:121-123` |
| 41 | Why can't the challenger results change the frozen model? **(say-back)** | `CLAUDE.md` (fair-test rules); `results/challengers/protocol.md` |
| 42 | How were the random seeds chosen, and by whom? | `provenance.md` (Decisions) |

### AI use and independence

| # | Question | Read |
|---|---|---|
| 43 | What did the AI do, and what did you do? | `provenance.md`; `ai_log.md`; your own statement (below) |
| 44 | Who ran the downloads, the labeling, the training and the scoring? | `provenance.md` table 1 |
| 45 | Which code did you write or change yourself? | `provenance.md` table 2 |
| 46 | How did you check the AI's work? | `ai_log.md` ("My check or changes" column); your audit; `reproduction_runs.md` |
| 47 | Why does every commit carry your name? | `provenance.md` (How to read the evidence) |
| 48 | What did your fair's SRC say about AI-run data collection? | `open_questions.md`; the SRC's reply |
| 49 | Did you reproduce the numbers yourself? | `reproduction_runs.md` |
| 50 | How do you know every citation on your board is real? | `citation_check.md`; your own bibliography |

### Impact and limits

| # | Question | Read |
|---|---|---|
| 51 | Who would use this forecast, and how? | `docs/plan.md`; `citation_check.md` A9 (NWS Burlington project) |
| 52 | How does it compare with LAMP? | `src/squallnet/lamp.py`; `src/squallnet/season.py` (LAMP scoring) |
| 53 | What happens when HRRR is replaced by RRFS? | `citation_check.md` C29 (SCN 26-48) |
| 54 | What would you do next? | Your own: AI-produced future steps are never acceptable (AIT p. 2) |

## Alternatives tried (facts; who decided each)

| What was tried | When | Outcome record | Who decided |
|---|---|---|---|
| Synoptic limit 180 → 30 → 60 min; warm class | 2026-11-26 | `results/g1_report.md:70-71,111` | Claude (delegated) |
| Fast-fall label (≥ 3 → ≤ 0.5 mi within 10 min) | 2026-11-26 | G1 round 3, 35/50 (`results/g1_report.md:122`) | Claude (delegated) |
| WI/IN/IL stations added | 2026-11-26 | `docs/handcheck_criteria.md:49` | Claude (delegated) |
| Radar-confirmed label | 2026-11-26/27 | G1 round 4, 26/42 (`results/g1_report.md:204`) | Claude (delegated) |
| Lake zone 50 km / 0.5 → 100 km / 0.3 | 2026-11-27 | `results/stage2_lake_zone.md:58` | Unknown (rule "stated in the session") |
| GLSEA → HRRR lake temperatures | 2026-11-27 | `results/stage2_lake_final.md:15` (GLSEA unreachable) | Claude |
| Laptop → Colab for HRRR extraction | 2026-11-27 | `ai_log.md:26` | Claude ("whichever produces better results") |
| G2 attempt 1: v1, seed 0 | 2026-11-30 | failed (`results/g2_attempt1_review.md`) | Claude ("do what's next") |
| G2 attempt 2: CV over C1–C4, C3 chosen | 2026-11-30 | failed (`results/g2_attempt2_review.md`) | Conflicting records (`provenance.md`) |
| Freeze basis: v1 network, Platt refit on 2023–25; endpoint switched to AP | 2026-11-30 | `results/freeze_basis_review.md` | Claude (delegated) |
| Round 1 challengers: tuned and monotone LightGBM, pos_weight 1, negative-day bagging, seed ensembles | 2026-12-02 | provisional only; no decision run (`results/method_critique_2026-12-02.md:85`) | Claude (overnight request) |
| Round 2: prior bias start, AP stopping, per-segment scales, weight-decay fix | 2026-12-02/03 | "no round-2 fix was better than v1" (`results/challengers/protocol.md:103`) | Claude (Connor asked for fixes, `ai_log.md:37`) |
| Section 8: hazard-form (cloglog) calibration; 50/50 blend | 2026-12-02 | `results/diagnostics/analysis_dev.md:111,127` | Claude |
| Round 3: extended inputs, monotone and additive LightGBM, two-stage any-collapse model, physics hazard v3 | 2026-12-02 to 12-04 | provisional `results/challengers/compare_r3_*.json`; decision run `compare_round3.json` (untracked, not written up) | Claude (Connor asked for new methods, `ai_log.md:39`) |

All of these are exploratory, on development winters, and none changes the frozen model (`CLAUDE.md`, fair-test rules).

## Limitation facts (you write the limitations section)

- No human has checked the label yet. Claude's only fresh round gave 0.62 (0.47–0.75) (`results/g1_report.md:204`).
- Recall was never measured (`results/method_critique_2026-12-02.md:33`).
- The radar rule and the hand-check panels use the same IEM composite (`results/method_critique_2026-12-02.md:33`).
- The documented gust rule (AND) doesn't match the frozen code (OR); 34 of 237 events would differ (`:39`).
- Unknown and excluded events are scored as "no squall" (`:38`).
- The holdout has about a 30–55% chance to pass even if the model is better (`:36`).
- Every lead time uses one HRRR snapshot, so the 180-minute forecast can't rank differently from the 60-minute one (`:53`).
- The model uses 18 inputs out of the many extracted (`:47`).
- The frozen model was chosen after G2 failed and after looking at 2024–25 (`results/stage2_revision_protocol.md:59`).
- The top 3-hour forecasts are overconfident by up to about 3× (`results/method_critique_2026-12-02.md:77`).
- The NWS comparison favours the model, and IEM warning verification exists only from October 2023 (`:76`).
- The live season started before any live analysis plan existed; G3 was skipped; uptime is unmeasured (`compliance_audit.md` items 34–35).
- Region: 207 ASOS stations in the NE US and Great Lakes states (`src/squallnet/config.py:30`).
- Data gaps: no 1-minute visibility in November–December 2020; a gap at IEM month boundaries (`README.md` Timing paragraph; `ai_log.md:19`).
- HRRR is being replaced by RRFS (SCN 26-48, `citation_check.md` C29).
- Seed noise of about 0.006 AP; training reproducibility on CPU is unverified (`results/method_critique_2026-12-02.md:74`; `reproduction_runs.md`).
- Most of the work was run by an AI agent (`provenance.md`).
- LAMP bulletin timing is UNVERIFIED (`docs/decisions_to_confirm.md:54`).

## Candidate key figures, and the credit each would need

The rule: each graphic needs "Graph created by Finalist using…" (RB p. 25 #1). An AI-made graphic must include "the date that a graphic was created and the AI used" (#3). The credit depends on who wrote the plotting code **and** who ran it.

| Figure | Exists? | Code | Credit facts |
|---|---|---|---|
| Station map with catalog events | No | None yet | Whoever writes and runs the code |
| An example squall: 1-minute visibility trace plus radar frames | 222 panels exist, made by Claude's runs | `src/squallnet/panels.py` (AI-written) | If you rerun it: made by you with AI-assisted code (cite `ai_log.md`). The existing panels were produced by Claude (2026-11-25 to 11-27) |
| Reliability diagram | 2 PNGs exist (`results/figures/g2_attempt*_reliability.png`, 2026-11-30), made by Claude's runs | `src/squallnet/report.py:131` (AI-written) | As above |
| Precision–recall curves: model vs SSP vs HRRR VIS (holdout and live) | No | `src/squallnet/report.py` | Made in your scoring runs |
| Learned ingredient curves | No | `src/squallnet/season.py:339` (AI-written); its caption is hard-coded "Graph created by Connor" (`:362`), which is only true if you run it | You run `curves` |
| Pre-registration timeline (commits and tags) | No | — | A table may be clearer than a figure |
| Live-system diagram | No | — | Whoever draws it; static, offline |

## Readiness checklists

**Notebook (`notebook.md`)**
- [ ] Entries dated the day they are written; nothing backdated
- [ ] A retrospective section at the top, plainly marked as written afterwards, citing commits (`start_date_options.md`)
- [ ] Your seed for the label audit, written before the draw
- [ ] Each decision in `docs/decisions_to_confirm.md`: agree or change, why, dated now
- [ ] Every reproduction run: command, date, output file, whether it matched
- [ ] The holdout scoring: date and result file name (the CLI prints a reminder)
- [ ] SRC contact: dates, and what was asked and answered (in your words)
- [ ] The regional fair date (`notebook.md:5` is blank)

**Data book** ("strongly recommended", RB p. 5 #12)
- [ ] Data sources with versions and dates (IEM 1-minute ASOS and METAR, NOAA HRRR on AWS, NWS SQW via IEM, Natural Earth lakes with its SHA-256, `README.md:57`)
- [ ] The frozen label: version, rules and erratum
- [ ] File fingerprints (`results/holdout_prep_record.md`; `data/provenance/`)
- [ ] Your results tables, each with the command that made it

**Research paper:** required or not depends on your fair (question 1). It is "strongly recommended" by ISEF (RB p. 5 #12).

## Mock-interview plan

| Session | With | Focus | When |
|---|---|---|---|
| 1 | A non-specialist adult (parent or teacher) | Explain the problem, the result and what the AI did, in plain words; use your 60-second statement | After your holdout result, February 2027 |
| 2 | An adult who knows machine learning | Methods, AP, the bootstrap, leakage, label noise, independence (questions 18–50) | February to March 2027 |
| 3 | Either, at the board, timed | A full run-through with surprise questions; note every question you couldn't answer, then look it up | 1–2 weeks before your fair |

Claude may play the judge in practice and ask these or new questions. Claude doesn't script or correct answers; it only asks follow-up questions.

## Your 60-second AI-use statement

Write, yourself, a statement under 60 seconds on what the AI did and what you did. It must match Form 2A, `provenance.md` and the board **exactly**. Inconsistency between them is the most visible red flag ("overstated their contributions", 2026 Integrity Report p. 2).

## Special-award targets

- **NOAA "Taking the Pulse of the Planet"**: offered at every ISEF-affiliated fair (NOAA judging page, updated 2023-07-13). NOAA gave no ISEF-level special award in 2026 (NOAA winners page, 2026-06-03).
- **American Meteorological Society**: no current official source for an AMS award at affiliated fairs or ISEF was found (2026-12-06; only a 2018 fair packet). Check your fair's own special-award list.
