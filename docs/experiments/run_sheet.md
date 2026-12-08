AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Run sheet for the 2026-12-06 experiment code

**These are your commands to run.** Claude wrote the code and tested it only on made-up data. Under the project's rules (`CLAUDE.md`, authorship), every number that goes into the results or a gate comes from a run you make, with the command recorded in your `notebook.md`. Nothing here touches the frozen live model, its calibrator, the frozen label or the sealed 2025–26 holdout, and every command refuses holdout and live winters. Each experiment is a **retrospective, exploratory** result on development winters 2020–2024.

**Before any fit:** register what you will compare, the margin, the bootstrap and the mechanism check in `results/challengers/protocol.md`. You write that section; it's yours, not Claude's. The registration has to come before the run, or the result can't count as planned. The research reports say why: `docs/research/reports/SquallNet method combinations and new methods.md`, "Design the experiments around 85 event days".

Why each variant exists, and the test for it: `docs/experiments/variants.md` (V1–V8).

## Setup (once per PowerShell window)

```powershell
Set-Location "D:\Connor's_Drive\squallnet-live"; $env:PYTHONPATH = "src"; $py = "D:\claude\venvs\squallnet\Scripts\python.exe"; $env:TEMP = "D:\claude\scratch"; $env:TMP = "D:\claude\scratch"
```

Close other heavy programs first: the laptop has 5.8 GB of RAM.

## Order

Each step lists what it needs. Times marked "not measured" are guesses from similar runs.

| # | Step | Needs | Command(s) | Time on this laptop |
|---|---|---|---|---|
| 0 | Check the code on your machine | — | `& $py -m pytest tests -q` | about 9 min (301 + new tests) |
| 1 | Leak-free regime columns (V1) | features_x files (exist) | `foreach ($w in 2020..2024) { & $py -m squallnet.cli features-xn --winter $w }` | not measured; only rows the filter removed are rebuilt |
| 1b | How much the fix changed the columns | step 1 | `foreach ($w in 2020..2024) { & $py -m squallnet.cli features-xn --winter $w --compare }` | seconds |
| 2 | New-evidence columns (V6) | METAR + HRRR points on disk | `foreach ($w in 2020..2024) { & $py -m squallnet.cli features-new --winter $w }` | not measured; similar to `build-features` (about 15–20 min per winter) |
| 3 | Multiplicity ledger of every test so far (V2) | — | `& $py -m squallnet.cli dev-ledger` | seconds |
| 4 | Zero-fit diagnostics on v1 (V7) | v1 cached (it is) | `& $py -m squallnet.cli dev-diag --base v1 --horizon 60` | minutes |
| 5 | Power: v1 vs SSP at 17–85 event days (V2) | v1 cached | `& $py -m squallnet.cli dev-power --a v1 --b ssp --horizon 60` | not measured (200 seasons × 200 resamples per size); start with `--n-sim 50` |
| 6 | Stacks of cached members (V5) | v1 and lgbm_tuned cached | `foreach ($k in "linear_platt","logit_pool","logistic_stack") { & $py -m squallnet.cli hybrid-stack --names "v1,lgbm_tuned" --kind $k --tag "v1_tuned_$k" }` | minutes each |
| 7 | Round 3 rerun on corrected columns, 3 seeds (V1) | step 1 | `& $py -m squallnet.cli challenger-compare --names "lgbm_x,lgbm_mono_x,lgbm_add_x,lgbm_aux_x,lgbm_tuned" --extended unfiltered --seeds 0,1,2 --tag round3_unfiltered_s3` | LightGBM: about an hour or two; add `v3@3` only overnight |
| 8 | Frailty stack (V5) | steps 1, 6 | `& $py -m squallnet.cli hybrid-stack --names "v1,lgbm_tuned" --kind logistic_stack --extended unfiltered --frailty --tag v1_tuned_stack_frailty` | minutes |
| 9 | Physics-offset LightGBM, SSP offset (V3) | — | `& $py -m squallnet.cli challenger-compare --names "hyb_offset_ssp,lgbm_tuned" --extended none --seeds 0,1,2 --tag hyb_offset_ssp_s3` | under an hour (not measured) |
| 10 | New evidence in LightGBM (V6) | step 2 | `& $py -m squallnet.cli challenger-compare --names "lgbm_new,lgbm_tuned" --extended none --new-features --seeds 0,1,2 --tag new_lgbm_s3` | about an hour (not measured) |
| 11 | Hawkes layer on v1 (V6) | step 2 | `& $py -m squallnet.cli hawkes-layer --base v1` | minutes to an hour (100 bootstrap refits) |
| 12 | Forward-chaining check (V8) | — | `& $py -m squallnet.cli transfer-forward --names "v1,lgbm_tuned" --tag fwd_s0` | v1: 3 fits of about 7 min |
| 13 | Spline hazard, both starts (V4) — overnight | — | `& $py -m squallnet.cli challenger-compare --names "spline_ssp,spline_flat,v1@3" --extended none --seeds 0,1,2 --tag spline_s3` | about 30 fits of about 7 min each, roughly 3.5 h |
| 14 | Synthetic truth (V7) — overnight | — | `& $py -m squallnet.cli synth-truth --models "v1,spline_ssp,spline_flat,lgbm_tuned" --mults 1,3,10` | 3 rates × 5 folds × the models; overnight |
| 15 | Physics-offset LightGBM, cross-fitted v1 offset (V3) — overnight or Colab | — | `& $py -m squallnet.cli challenger-compare --names "hyb_offset_v1" --extended none --seeds 0,1,2 --tag hyb_offset_v1_s3` | about 2.3 h per seed |
| 16 | Region transfer, raw and station-rescaled (V8) — overnight | — | `& $py -m squallnet.cli transfer-region --names "spline_ssp,lgbm_tuned" --tag region_raw_s0` then the same with `--rescale station_z --tag region_z_s0` | spline: 25 fits per run |
| 17 | Spline with new evidence (V6) — overnight | steps 2, 13 | `& $py -m squallnet.cli challenger-compare --names "spline_ssp_new,spline_ssp" --extended none --new-features --seeds 0,1,2 --tag new_spline_s3` | about 3.5 h |
| 17b | HRRR f04 posting latency (audit item 8) | network (one request per cycle, polite) | `& $py -m squallnet.cli hrrr-latency --days 7` | about 6 min for 168 cycles at 2 s per request |
| 18 | Human label review list (V7) | v1 cached | `& $py -m squallnet.cli review-queue --base v1` | seconds. Review blind, before opening the key file |

## After each run

- Copy the command and the `-> results/...` path it printed into a dated `notebook.md` entry, with what you registered beforehand.
- Run `dev-ledger` again so the new tests join the project-wide Holm and BH columns.
- A result file from your run replaces nothing Claude made earlier. Both stay, with dates. If your number differs from an earlier one, report yours and note the difference.

## What these runs can and can't show

- Realistic gains from re-mixing the same inputs (about 0.005–0.01 AP) are below what five winters can detect (about 0.014–0.021). Expect "no detectable difference" for most AP comparisons; that's an honest result, not a failure. Each variant in `variants.md` has a mechanism check that can fail on its own, for example α's interval in the Hawkes layer, curve recovery in synthetic truth, or the gap difference in region transfer.
- None of these runs touches the holdout. If you decide a challenger deserves a confirmatory test, that needs fresh data: a new region or earlier winters (round-2 report).

## Running the overnight steps on Colab instead (steps 13–17)

The laptop's CPU makes the neural-model steps slow. `notebooks/experiments_colab.ipynb` runs them on free Colab, and each fold and seed is cached on your Google Drive, so a disconnected session picks up where it stopped.

1. Commit first. The bundle records the commit and refuses uncommitted code.
   ```powershell
   & $py -m squallnet.cli exp-bundle
   ```
2. Upload `D:\claude\scratch\squallnet_exp.zip` to My Drive, open the notebook in Colab, edit `TASKS` if you like, then Runtime > Run all.
3. Afterwards, copy `My Drive/squallnet_exp_out/results/` into `results/challengers/` and `cache/` into `D:\claude\scratch\challenger_cache\`. Copy the commands from `log/` into `notebook.md`.

The bundle contains only development-winter files: `colab.experiment_files` refuses anything from the holdout, and a catalog holding a sealed winter.

## Phase 1 code added 2026-12-07 (round-3 research report)

AI-assisted (Claude), 2026-12-07, see ai_log.md. This is code only. You decide which of these outputs become registered endpoints, and you run every command yourself. None of them reads the holdout or the live logs.

| What | Command | Notes |
|---|---|---|
| Second human rater for the blind audit | `& $py -m squallnet.cli label-audit-verdict --id C001 --verdict squall --rater b` | Rater b judges the same ids, in order, into `verdicts_rater_b.csv`. `label-audit-results` then reports Connor-vs-b agreement (Cohen's kappa and Gwet's AC1, overall and by kind) once b has judged every id. An AI can't be rater b. |
| Recall of the label | (in `label-audit-results`) | The draw now records how big each pool was. Recall needs strict, non-strict **and** random items. Without random items it's reported as an upper bound only. For random items, judge "is there a squall **onset** inside the window shown" (the panels show -30 to +30 min), not "is a squall in progress"; the estimator assumes that. Hours within 3 h of a catalogued drop are never sampled, so recall is biased upward; the result reports how many hours that leaves out. |
| Climatology reference, calibrated SSP, BSS intervals, consistency bars | `& $py -m squallnet.cli verify-extras --eval-winter 2024` | Development winters only. `--scores file.parquet --prob-col v1=p_60` adds a model's probabilities (columns station, issue, ...). Writes `results/tables/verify_extras_2024_y60.json`. BSS intervals come in two kinds: blocks of whole days, and blocks of storm episodes. |
| Snow Squall Warning eligibility options | `holdout-score ... --exclude-intervals ws_bz.csv --max-vis-mi 0.25` (also `warnings-compare`) | Use them only if your registration names them. `ws_bz.csv` has columns station, begin, end. Build it with `sqw.station_exclusion_intervals` from the IEM zone-warning archive after the season. Rename that archive's columns first: their names are UNVERIFIED. Rehearse on 2024 first (`--rehearse-winter 2024`). |
