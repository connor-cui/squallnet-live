AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Archived scratch scripts (historical record, not tools)

These are the scripts Claude ran from `D:\claude\scratch\` between 2026-11-25 and 2026-12-04. Several reported results came from them, not from repo commands (`docs/isef/provenance.md`, `docs/isef/reproduction_runs.md`, "Results that came from scripts outside the repo"). They are copied here unchanged on 2026-12-06 so the record is complete and reviewable.

- They are kept for provenance only. Don't run them as they are: several have hard-coded paths, and some (for example `record_verdicts*.py`) entered Claude's own hand-check judgements.
- The repo commands added on 2026-12-06 replace the challenger runners: `challenger-compare`, `dev-*`, `hybrid-stack`, `hawkes-layer`, `transfer-*`. See `docs/experiments/run_sheet.md`.
- Under the project's rules, every number in the results must come from a run Connor makes with a recorded command.

| Script | What it produced |
|---|---|
| `record_verdicts.py`, `_r2`, `_r3`, `_r4` | The 222 hand-check verdicts entered for Claude's judgements (G1 rounds 1–4) |
| `holdout_chain_a.py`, `holdout_chain_b.py` | Holdout 2025–26 preparation (downloads and builds; prints no counts) |
| `diag_2024_ranking.py`, `diag_threshold_power.py` | The diagnosis behind the switch to average precision |
| `run_challengers.py`, `run_round2.py`, `run_round3.py`, `run_round3b.py`, `build_features_x.py` | Challenger rounds 1–3 (round 3 used the regime columns with the row-filter leak; see `docs/experiments/variants.md` V1) |
| `run_diagnostics.py`, `run_calibration_blend.py` | Diagnostic panel and the calibration/blend section |
| `peek_g2.py`, `peek_g2b.py` | Printing the keys and values of the G2 attempt-1 result file |
| `lblres_apsim.py`, `lblres_extract.py` | Label-research simulations and extraction (research notes) |
