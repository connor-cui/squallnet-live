AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Start-date options: facts for Connor's decision

This file lays out the honest routes and the facts each one rests on. **It does not choose one, and it contains no wording for the SRC.** The choice and every message to the SRC are Connor's.

**Under every option, no date is ever backdated.** "The dates of the signatures reflect when the approval or consent is given" (CG p. 14), and forgery is misconduct (RB p. 3). Nothing below depends on an earlier date than the real one.

## Facts every option starts from

| Fact | Date (local, EST) | Source |
|---|---|---|
| Planning sessions (idea research, plan, stages, CLAUDE.md); no transcript | 2026-11-23 to 11-24 | `ai_log.md:7-9` |
| First commit (code tested on made-up data only) | 2026-11-25 16:54 | `ac7a577` |
| Connor's decision to set ISEF aside; Claude runs real-data steps | 2026-11-25 20:15 | `907045f` (old CLAUDE.md note) |
| First real data file (1-minute ASOS, ERI, January 2022) | 2026-11-25 19:49 | file timestamp (repo fact check, 2026-12-05) |
| Raw 2025–26 (holdout) 1-minute files downloaded | 2026-11-26 | `results/holdout_prep_record.md:17` |
| Label frozen (`final-df7aa4e7ceb3`, 237 strict events) | 2026-11-27 15:01 | `99459a6`, tag `label-final` |
| G2 failed twice; freeze basis pre-registered and computed | 2026-11-30 | `651a59b`, `cb38596`, `b13541b`, `a3ec0f6` |
| Model frozen; repo made public; live job started | 2026-12-02 00:18–00:22 | `10a7d1c`, tag `model-v1-frozen`, `ai_log.md:34` |
| Holdout 2025–26 prepared, **not scored** (file fingerprints recorded) | 2026-12-02 03:52–08:09 | `69f812a`, `results/holdout_prep_record.md` |
| Challenger rounds 1–3 and method critique (exploratory, development winters only) | 2026-12-02 to 12-04 | `provenance.md` |
| Connor returns the project to ISEF | 2026-12-06 | `3354c5c` |
| GitHub shows the repo up to the freeze; 13 later commits are local only; both tags are public | checked 2026-12-06 | `git ls-remote` |
| Who did each piece | — | `provenance.md` |

## What the rules settle and what only the SRC can decide

| Settled by the official rules | Only Connor's fair SRC (or `src@societyforscience.org`) can decide |
|---|---|
| The research plan must be written before experimentation (RB p. 32) | What counts as "experimentation" or "collecting data" for a computational project that downloads public data. No computational definition exists (CG p. 15; ISEF FAQ) |
| Forms 1, 1A, 1B are dated before experimentation (RB pp. 30–33) | How forms signed after real-data work began are treated when that is disclosed |
| Form 2A may be completed before or after experimentation (RB p. 34) | Whether an AI agent running downloads, labeling, training and scoring is acceptable. The AI Use Table has no row for it, and its closest row ("collect data and write research plan") is never acceptable (AIT p. 2) |
| No prior SRC approval is needed for this kind of project; the SRC reviews after experimentation and before competition (RB p. 5 #4, #13) | Whether AI-run development work can be presented as preliminary or pilot work, with the confirmatory phase as the project |
| Plan changes go in a research plan addendum or project summary (RB p. 5 #3; CG p. 10) | What Connor may truthfully certify on the abstract (RB p. 29, Q2) |
| The 12-month window starts no earlier than January 2026 (RB p. 4) | Whether Google Colab and GitHub Actions are virtual work sites on Form 1A (RB p. 31 #6) |
| No changes after the affiliated fair, except more data by the same method (RB p. 5 #8) | Whether a fair's own rules are stricter (pending question 1) |

## Option A: full disclosure of the true history

**What it is.** True dates on every form. Form 1A's actual start date is the real start of data collection (2026-11-25 or 11-26, depending on what the SRC counts). Connor writes an honest Form 2A now. He makes a written disclosure to his fair's SRC of who did what, and the project is presented as it happened.

| | |
|---|---|
| **Risks** | Forms 1, 1A, 1B and the plan would carry dates after the start date, which breaks RB pp. 30–33 on its face; the SRC decides whether disclosure is enough. Item 8 of the audit (AI agent collected data) is fully visible and could lead the SRC to rule the project ineligible. The abstract certification must then exclude everything Claude did (RB p. 29) |
| **Cost to the science** | None. All data, the frozen model, the holdout and the live season stay as they are |
| **Rules settle** | No backdating; 2A after is fine; addendum route for changes |
| **SRC decides** | Whether forms after the start date are acceptable; whether AI-collected data is acceptable; what Connor can certify |
| **Facts the SRC would need** | The table above; `provenance.md` (all three tables); the empty notebook and check column (`compliance_audit.md` items 13–14); that the holdout is unscored, with fingerprints (`results/holdout_prep_record.md`); that the live job has run since 2026-12-02; the AI tool (Claude Code, model Opus 5.5) and the prompt-log situation (`compliance_audit.md` item 15) |

## Option B: a plan written before the confirmatory tests

**What it is.** Connor writes and signs his research plan and forms now, before the holdout is scored and before any live-season scoring. The plan covers the confirmatory phase: his own blind label audit, his reproduction runs, the single holdout scoring and the live-season scoring. The AI-run development work (2026-11-25 to 12-04) is presented with true dates as preliminary work, described in the plan's background or an addendum.

| | |
|---|---|
| **Risks** | The SRC may not accept the split between preliminary and confirmatory work, since "collecting data" began 2026-11-25 (CG p. 15). It is close to item 8 again if the preliminary data counts as the project's data collection |
| **What B can't cover** | (1) **The live log has run since 2026-12-02** (`ai_log.md:34`), before any plan existed. The logging was started by Claude, and the season's forecasts are being made now. (2) **The frozen model was built and frozen by Claude** (`10a7d1c`; `provenance.md`). The model under test is not Connor's work, however the testing is organised. (3) The label being audited was designed and frozen by Claude (`99459a6`). (4) The raw holdout files were downloaded by Claude on 2026-11-26, before any plan |
| **Cost to the science** | None if the plan adopts the existing frozen model, label and endpoints. Connor's plan must not change registered decisions (`results/stage2_revision_protocol.md`, the freeze tag, `docs/label_freeze.md`); it can add his own audit and analysis plans |
| **Rules settle** | Plan before experimentation (here: before the confirmatory experiment); 2A at any time; addendum route |
| **SRC decides** | Whether the confirmatory phase can be "the experiment"; whether a live log started before the plan can be part of it; whether testing a model built by an AI counts as Connor's research |
| **Facts the SRC would need** | As option A, plus: the date Connor's plan is signed; proof that the holdout is unscored (`results/holdout_prep_record.md` fingerprints; no `results/tables/holdout_2025_26.json` exists); the live job's start (2026-12-02) and that no live-season score has been computed; which parts of the plan are new (label audit, live plan) |

## Option C: restart from Stage 0

**What it is.** As the old note said ("To return to ISEF, remove this note and restart from Stage 0", `907045f`). Connor writes the plan and forms first, then reruns the work himself from the beginning.

**What restarting would actually change:**
- Connor, not Claude, would run the downloads, catalog, label, training and freeze, after his forms are signed, so Forms 1/1A/1B and the plan could be dated before experimentation.
- The data would be the same. It is public (IEM 1-minute ASOS and METAR, HRRR on the NOAA AWS bucket, NWS warnings), so re-downloading gives the same files, unless a provider has revised its archive since November (not checked).

**What it would not change, or would lose:**
- Connor has already seen how every choice turned out: the G1 failures, the radar rule, both G2 failures, the freeze basis and the challenger results (`provenance.md`). A restarted plan would not be made blind to those results. That is a scientific weakness in its own right, and it should be disclosed.
- The code is still AI-written (`provenance.md`, Code), so the AI Table's code rule applies either way (AIT p. 2).
- **The live season since 2026-12-02 would be lost** as a pre-registered test, unless the new frozen model is byte-identical, which needs training to be deterministic on this laptop (not verified). A new freeze would restart the season later. The freeze target is 2026-12-15 and the latest acceptable date is 2027-01-05 (`CLAUDE.md`, Schedule).
- Time: the HRRR extraction was 27,456 files on Colab (`ai_log.md:28`). Reusing the cached files would mean the downloads weren't Connor's; redoing them costs about two Colab sessions. Feature building and training take hours on the laptop.
- The holdout prep (2026-12-02) would be redone by Connor. That is possible because it hasn't been scored.
- The hand checks would have to be redone by Connor anyway (step 5).

| | |
|---|---|
| **Risks** | Losing December's live data; schedule pressure (cut order in `CLAUDE.md`, Schedule); results not blind to earlier ones; the history still has to be disclosed (it is public up to `10a7d1c`) |
| **Cost to the science** | The live season shortened or restarted; possibly a different model if training isn't reproducible |
| **Rules settle** | Forms dated before the restarted experimentation would be compliant on their face |
| **SRC decides** | Whether a restart erases the earlier AI-run data collection, given that it is public and Connor has seen its results; whether the start date is the restart or 2026-11-25 |
| **Facts the SRC would need** | As option A, plus the restart date, and which earlier outputs (if any) were reused |

## Combinations

These options are not exclusive. Option A's disclosure is needed under B and C too: the history is public on GitHub up to `10a7d1c`, and Form 2A must describe the AI use. B and C differ in what Connor presents as his experiment.

## Two pieces of honest history Connor writes himself

Both are Connor's writing. Claude supplies only the dates, changes and commit references below.

### 1. A retrospective section at the top of `notebook.md`

Dated the day Connor writes it, with a heading that says it was written afterwards. It cites commit hashes and `ai_log.md` rows, so it never looks contemporaneous. Material to draw on:

| Date | What happened | Commits / rows |
|---|---|---|
| 2026-11-23 to 11-24 | Planning with Claude (no transcript) | `ai_log.md:7-9` |
| 2026-11-25 | Code written on made-up data; ISEF set aside; real data started | `ac7a577` to `907045f`; `ai_log.md:11-16` |
| 2026-11-26 to 11-27 | Catalog; G1 rounds 1–4 failed (Claude's verdicts); label revisions; radar rule; lake rule; label frozen | `06a458b`, `56175cd`, `601afdb`, `92a7a1c`, `b24f513`, `9b04cd0`, `cc471cd`, `c9bf9e3`, `99459a6`; `ai_log.md:17-25` |
| 2026-11-27 to 11-30 | Colab HRRR extraction; features; model v1; G2 attempt 1 failed; attempt 2 failed; freeze basis | `d7752b7`, `fe5d013`, `651a59b`, `3784813`, `cb38596`, `b13541b`, `a3ec0f6`; `ai_log.md:26-33` |
| 2026-12-02 | Freeze; repo public; live job; holdout prepared (not scored); challenger round 1 | `10a7d1c`, `69f812a`, `2385a7c`; `ai_log.md:34-36` |
| 2026-12-02 to 12-04 | Diagnostics; challenger rounds 2–3; method critique | `eb2c950` to `d1ae4b2`; `ai_log.md:37-40` |
| 2026-12-06 | Return to ISEF; this audit | `3354c5c` onward |

What Connor himself decided at each point is his to record (question 4). `provenance.md` shows which decisions were his explicit choice and which were delegated.

### 2. A research plan addendum or project summary

"Any changes to the original research plan should be addressed in a research plan addendum" (RB p. 5 #3); a project summary "that explains what was done is required" for changes (CG p. 10). It lists changes from the plan, with dates. Facts available:

| Change | Date | Record |
|---|---|---|
| Label revisions after G1 failures (synoptic limit, warm class, fast fall, region, radar rule) | 2026-11-26 to 11-27 | `601afdb`, `92a7a1c`, `9b04cd0`, `c23ffe9`; `docs/handcheck_criteria.md` |
| Lake rule: 100 km / 0.3 zone; HRRR lake temperatures instead of GLSEA | 2026-11-27 | `c9bf9e3`, `55b7790`; `results/stage2_lake_zone.md`, `results/stage2_lake_final.md` |
| HRRR extraction moved to Colab | 2026-11-27 | `d7752b7`; `ai_log.md:26` |
| G2 attempt 2 protocol (after attempt 1 failed) | 2026-11-30 | `3784813`; `results/g2_attempt2_protocol.md` |
| Freeze after two G2 failures, under a protocol written after the second failure | 2026-11-30 to 12-02 | `b13541b`, `a3ec0f6`, `10a7d1c`; `results/stage2_revision_protocol.md` |
| Confirmatory endpoint changed to average precision | 2026-11-30 | `b13541b` |
| G3 three-day dry run replaced by a one-hour smoke test | 2026-12-01 | `756b533` |
| Live job started 2026-12-02 instead of the planned 2026-12-15 freeze | 2026-12-02 | `ai_log.md:34`; `README.md:115` |
| Challenger protocols (exploratory, development winters only) | 2026-12-02 | `2385a7c`, `94cdca6`, `eb2c950`, `fd73053`, `9ebc752`, `756bafe` |
| Return to ISEF | 2026-12-06 | `3354c5c` |
