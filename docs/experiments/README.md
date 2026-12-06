AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Experiments (retrospective, development winters only)

Code written on 2026-12-06 from the two research reports:
- `docs/research/reports/SquallNet audit and literature review.md`
- `docs/research/reports/SquallNet method combinations and new methods.md`

All of it was tested only on made-up data. No real-data run has been made, and under the project's rules you make every run that produces a number.

| File | What it is |
|---|---|
| `run_sheet.md` | Every command, in dependency order, with time estimates; also the Colab route for the long runs |
| `explainers.md` | Plain-language explanation of each method with a question to answer in your own words (interview preparation; not text for your paper) |
| `variants.md` | Each place where two (or more) options were built, why each is feasible, and the command that tests them (V1–V10, plus what was deliberately not built) |

**Fixed before anything else:** the round-3 regime columns used rows filtered with information from after the issue time (V1). Don't cite any round-3 number until the corrected run (run sheet step 7) is done.

**Not affected:** the frozen live model, its calibrator, the frozen label and the sealed 2025–26 holdout. Every new command refuses holdout and live winters, and `.claude/settings.json` stops Claude's file tools from opening the sealed folders.

**What to expect:** five development winters can detect AP differences of about 0.014–0.021 at best, and most ideas here promise less. So each variant comes with a mechanism check that can fail on its own, which is usually more informative than the AP difference.
