AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Reproduction runs you make yourself

Every number so far came from runs Claude made (`provenance.md`; `CLAUDE.md:45-46`). Rerunning the commands yourself turns "Claude's number" into "my number, matching Claude's", or shows that it doesn't match. Either way, the number you report is the one from your run, with the command recorded in `notebook.md`.

**You don't need to re-download the 744 GB of HRRR.** The extracted inputs are cached on this laptop: `data/raw/hrrr_points` (1.6 GB), `data/raw/asos_1min` (1.6 GB), METAR, radar crops (87 MB), SQW warnings. The features, the frozen catalog and the models are tracked in git (`git ls-files data/processed models`).

## How to rerun safely: one throwaway checkout per step

`g2-report` and `freeze-basis` refuse to run if their output file exists (`src/squallnet/pipeline.py:383-384, 461-467`), and `cv-select` refuses to run twice. So each rerun happens in a separate **git worktree**: a second checkout of the repo at the commit *just before* that output existed. Your main folder stays untouched.

Setup for one step (PowerShell; replace `<name>` and `<commit>` from the table below):

```powershell
git -C "D:\Connor's_Drive\squallnet-live" worktree add "D:\claude\repro\<name>" <commit>
```
```powershell
cmd /c mklink /J "D:\claude\repro\<name>\data\raw" "D:\Connor's_Drive\squallnet-live\data\raw"
```
```powershell
Set-Location "D:\claude\repro\<name>"; $env:PYTHONPATH = "src"; $py = "D:\claude\venvs\squallnet\Scripts\python.exe"
```

- The second command links the cached raw data (gitignored) into the checkout without copying it. Don't run anything that writes into `data\raw` from a worktree.
- Afterwards, compare your output with the committed one (`git diff --stat` inside the worktree, or `git show <later commit>:<path>`).
- When you're finished: `git -C "D:\Connor's_Drive\squallnet-live" worktree remove "D:\claude\repro\<name>"`. Remove the junction folder first if git complains.
- Close other heavy programs first: the laptop has 5.8 GB of RAM (`CLAUDE.md`, Machine and storage), and an earlier analysis run ran out of memory (`results/method_critique_2026-12-02.md:85`).
- Training on a CPU may not be bit-for-bit repeatable (not verified). If your model differs slightly, your numbers will too. Report yours and note the difference.

## The runs

| # | Number to reproduce | Where it is now | Checkout (`<commit>`) | Command(s) | Time on this laptop | What you should see | Priority |
|---|---|---|---|---|---|---|---|
| 1 | Frozen label identity | `docs/label_freeze.md:5` | main folder (no worktree; read-only test) | `& $py -m pytest tests/test_label_identity.py -q` | about 1 min | test passes | **Must** |
| 2 | **237 strict events** (train 134, calibrate 47, G2 56) | `99459a6` message; `docs/label_freeze.md:36` | main folder | `& $py -c "import pandas as pd; c=pd.read_parquet('data/processed/catalog_final.parquet'); s=c[c.strict.astype(bool)]; print(len(s), s.split.value_counts().to_dict(), c.label_version.unique())"` | seconds | `237 {'train': 134, 'g2_check': 56, 'calibrate': 47} ['final-df7aa4e7ceb3']` | **Must** |
| 3 | The frozen catalog rebuilt from raw 1-minute data | `data/processed/catalog_final.parquet` at `99459a6` | `99459a6` | `catalog`, then `radar-label`, then `lake-final --lake-temps data/processed/lake_temps_hrrr.csv` (`README.md:50-51,65`) | about 1 h (catalog about 1.5 s per station-winter, `README.md:146`; the rest not measured) | `git status` in the worktree shows `catalog_final.parquet` unchanged, or the same 237 strict events if the bytes differ | Optional (strong evidence) |
| 4 | G1 rounds: 33/50, 36/50, 35/50, 26/42 | `results/g1_report.md:13,80,122,204` | main folder, **only after your own audit is finished** (these read Claude's verdicts) | `& $py -m squallnet.cli handcheck-results --round 1` (then 2, 3, 4) | seconds | those counts and the Wilson intervals | Optional; they stay Claude's verdicts whoever runs the count |
| 5 | Features for 2020–2024 | `data/processed/features_*.parquet` at `651a59b` | `651a59b` | `& $py -m squallnet.cli build-features --winter 2020` (repeat for 2021–2024) | about 1–1.5 h for five winters (about 12 h before a 9× speed-up, `ai_log.md:29`; not measured since) | `git status` shows the feature files unchanged | Optional (needed if you want run 6 from your own features) |
| 6 | **G2 attempt 1 failed** (model 1 hit / 14 false alarms / 44 misses, CSI 0.017) | `results/g2_attempt1_review.md:15-16`; `results/tables/g2_attempt1.json` | `6cd56d8` (code before the Platt fix, as used for attempt 1; `ai_log.md:30`). Features don't exist at this commit, so run 5's commands first in the same worktree | `build-features` ×5, then `train --seed 0`, then `pytest tests/test_features.py -q`, then `g2-report --model-dir models/v1_<time> --attempt 1` (`README.md:75-78`) | features as run 5; training not measured (probably under 2 h); report minutes | Same counts and "failed on skill" | **Must** (a gate result you will be asked about) |
| 7 | **G2 attempt 2 failed** (C3 chosen; 1 / 30 / 44, CSI 0.013) | `results/g2_attempt2_review.md:16`; `results/tables/g2_attempt2_cv.json`, `g2_attempt2.json` | `da411d7` (before the CV result `1965793`) | `cv-select` (`ai_log.md:31`), then `train --seed 0 --no-upstream`, then `g2-report --model-dir models/v1_<time> --attempt 2` | several hours (many trainings; not measured) | C3 chosen; same counts | **Must** |
| 8 | **Freeze-basis development AP at 60 min: model 0.040 vs SSP 0.0055** | `results/freeze_basis_review.md:26-30`; `results/tables/freeze_basis.json` | `c142dac` (code and protocol in place; output not yet made) | `& $py -m squallnet.cli freeze-basis --model-dir models/v1_20261130T105204` (`results/freeze_basis_review.md:7`) | not measured (a Platt refit plus a 1,000-resample bootstrap; probably under an hour) | The same AP values and CIs. The bootstrap seed is fixed (0), so with identical inputs the CIs should match exactly | **Must** (the number the frozen model rests on) |
| 9 | Round-3 challenger results (exploratory) | `results/challengers/compare_r3_*.json` (provisional); `compare_round3.json` (untracked) | not reproducible from the repo | Ran from scratch scripts outside the repo (`D:\claude\scratch\run_round3.py`, `run_round3b.py`); `cli.py` has no challenger command | about 20 h of fitting (one v3 fit took 17,177 s; `provenance.md`) | — | Optional; report as exploratory or not at all. Reproducible only if those scripts are added to the repo (your call) |
| 10 | Rehearsal of the holdout code path on 2024–25 | none yet | main folder | `& $py -m squallnet.cli holdout-score --model-dir models/frozen --g2-report results/tables/freeze_basis.json --warnings data/raw/sqw/sbw_2024.geojson --rehearse-winter 2024` | not measured | Writes only `results/tables/rehearsal_2024/`; no holdout file is read | **Must** (before 11) |
| 11 | **Holdout 2025–26 (confirmatory, once)** | not scored (`results/holdout_prep_record.md:5`) | main folder, after everything in `before_holdout_scoring.md` | `& $py -m squallnet.cli holdout-score --model-dir models/frozen --g2-report results/tables/freeze_basis.json --warnings data/holdout_2025_26/sqw/sbw_2025.geojson` (`README.md:119`; `--warnings` is now required, `before_holdout_scoring.md`) | not measured | `results/tables/holdout_2025_26.json`; it refuses a second run | **Must**, last |
| 12 | Live season (confirmatory) | not scored | main folder, after your live analysis plan | `live-score …` as in `README.md:115-117`, with the window your plan fixes | minutes per run | `results/tables/live_<start>_<end>.json` | **Must**, after the season |

## Results that came from scripts outside the repo

These can't be rerun from repo commands as the repo stands. All the scripts are Claude's, in `D:\claude\scratch\` (`provenance.md`, Code):

| Result | Script |
|---|---|
| All 222 hand-check verdicts (entered for Claude's judgements) | `record_verdicts.py`, `_r2`, `_r3`, `_r4` |
| Holdout preparation | `holdout_chain_a.py`, `holdout_chain_b.py` |
| The diagnosis behind the switch to average precision | `diag_2024_ranking.py`, `diag_threshold_power.py` (`results/stage2_revision_protocol.md:12`) |
| Diagnostic panel, round 2, section 8, round 3 | `run_diagnostics.py`, `run_round2.py`, `run_calibration_blend.py`, `run_round3.py`, `run_round3b.py` |
