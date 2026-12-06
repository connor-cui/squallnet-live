AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# ISEF alignment: progress

Session prompt: `docs/isef_alignment_prompt.md`. If this session is compacted or resumed: re-read that prompt, then this file and `git log -15`, and continue from the first step not done. This file stands in for a `STATUS.md` (the repo has none).

Work order (from the prompt): 1 → 2 → 3 → 4, then 8 → 5 → 11, then 6 → 7, then 9 → 10.

| Step | Status | Files | Commit | Open questions / notes |
|---|---|---|---|---|
| 1 Restore rules | done | `CLAUDE.md`, `.gitignore`, `open_questions.md` | `3354c5c` | — |
| 2 Provenance ledger | done | `provenance.md`; private `prompt_log_index.md` (gitignored) | `12b139c` | Q4 (what Connor did himself); conflicting Option A records |
| 3 Compliance audit | done (lever scores added in step 9) | `compliance_audit.md` | `8f6d952` | Item 8 (AI agent ran the work) is for the fair SRC; Q1–Q3, Q5 |
| 4 Start-date options | done | `start_date_options.md` | `fb512d4` | The choice is Connor's; the SRC decides the open parts |
| 8 Before holdout scoring | done (#2, #3 coded; #5, #6 stopped and described) | `before_holdout_scoring.md`, `season.py`, `cli.py`, tests | `426e01f` | test_season 22 passed; full suite 301 passed, 1 skipped; dress rehearsal fails at line 160 (pre-existing, confirmed on a clean checkout) |
| 5 Label-audit prep | done (tool tested on made-up inputs; no real queue) | `label_audit_requirements.md`, `labelaudit.py`, `cli.py`, `tests/test_labelaudit.py` | `426e01f` (one commit: both touch `cli.py`) | test_labelaudit 5 passed |
| 11 Timeline | done | `timeline.md` | step 11 commit | Fair-dependent dates marked (Q1) |
| 6 Citations | done (out of order, to save the subagent's results before any compaction) | `citation_check.md` | `441bc1a` | 1,326 found = 182 confirmed + 3 corrected + 1 not found + 1,140 background |
| 7 Reproduction runs | done | `reproduction_runs.md` | step 7 commit | Run times mostly unmeasured; training determinism unverified |
| 9 Lever scores | done | `compliance_audit.md` (last section) | step 9 commit | — |
| 10 Judging prep | not started | `judging_prep.md` | | |

## Conflicts and precedence notes

- The prompt's pre-paste setup (a `.claude/settings.json` denying `git push` and reads of `data/holdout_2025_26/`) was not done: no such file exists (checked 2026-12-06). Claude is following both rules anyway; creating the file is Connor's step.
- `CLAUDE.md` asks for say-back questions and an end-of-session recap; per the prompt, the say-back questions go into `judging_prep.md` and the final message replaces the recap.
- Round 3: `results/challengers/compare_round3.json` (written 2026-12-04 04:41) is the finished decision run. A later attempt to build the round-3 diagnostic panel (`results/diagnostics/panel_round3.json`) never finished; that file does not exist. Under the restored rules Claude does not rerun it.
