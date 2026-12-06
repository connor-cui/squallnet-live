AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Experiment register: variants built side by side

Connor asked (2026-12-06) that where the best option was unclear, both be built and committed, with a note on how each can be tested. Each entry below says what the variants are, why both are feasible, and the exact command that tests them. Nothing here touches the frozen live model, its calibrator, the frozen label or the sealed 2025–26 holdout. Every entry is a retrospective result on development winters (2020–2024). Under the authorship rules, Connor runs every command that trains a model or produces a reported number; Claude wrote the code and the tests on made-up inputs only.

Source of the plan: `docs/research/reports/SquallNet method combinations and new methods.md` (round 2) and `docs/research/reports/SquallNet audit and literature review.md` (round 1).

---

## V1. Regime features: rebuild only the removed rows, or rebuild every row (step 0)

- **Problem fixed:** the round-3 regime columns were averaged over rows already filtered by `in_event` and `label_ok` (`src/squallnet/pipeline.py:240`), so they used information from after the issue time. Module: `src/squallnet/features_xn.py`. Test: `tests/test_features_xn.py`. That test also shows the old columns change when only the catalog changes.
- **Variant A, fast:** reuse rows already in `features_<winter>.parquet` and rebuild only the rows the filter removed.
- **Variant B, full:** rebuild every station × issue row with `features.build_row`.
- **Why both are feasible:** they must give identical columns. The test checks this on made-up data. B is the independent check of A on real data and costs about one `build-features` run per winter. A costs a small fraction of that.
- **Test (Connor):**
  ```powershell
  Set-Location "D:\Connor's_Drive\squallnet-live"; $env:PYTHONPATH = "src"; $py = "D:\claude\venvs\squallnet\Scripts\python.exe"
  ```
  ```powershell
  foreach ($w in 2020..2024) { & $py -m squallnet.cli features-xn --winter $w }
  ```
  ```powershell
  foreach ($w in 2020..2024) { & $py -m squallnet.cli features-xn --winter $w --compare }
  ```
  For the full-rebuild check on one winter, rename the fast file first (for example `features_xn_2021.parquet` to `features_xn_2021_fast.parquet`), then run `features-xn --winter 2021 --full` and compare the two files column by column.
- **Then rerun round 3 on the corrected columns with seeds.** The cache key now includes the regime version, so nothing from the old run is reused:
  ```powershell
  & $py -m squallnet.cli challenger-compare --names "lgbm_x,lgbm_mono_x,lgbm_add_x,lgbm_aux_x,lgbm_tuned" --extended unfiltered --seeds 0,1,2 --n-boot 2000 --tag round3_unfiltered_s3
  ```
- **Old result kept for comparison:** `results/challengers/compare_round3.json` is the 2026-12-04 run on the leaky columns. Claude made that run, so it is exploratory and possibly optimistic, and must not be cited as a result.

---

## V2. Paired comparison: day-block bootstrap, or day-swap permutation test (audit item 9)

- **Module:** `src/squallnet/devstats.py`. **Tests:** `tests/test_devstats.py`.
- **Variant A, paired day-block bootstrap:** gives percentile and BCa intervals. This is what the project already uses; BCa is new.
- **Variant B, day-swap permutation test:** a different null model (the two forecasts are exchangeable within each day).
- **Why both are feasible:** both run in minutes on cached predictions. They answer slightly different questions: A gives an interval for the size of the gain, B a test of whether the two models are exchangeable. When they disagree, that disagreement is itself worth reporting. The Brier difference also gets a Diebold–Mariano test with a Newey–West (HAC) variance, because consecutive storm days are not independent.
- **Test (Connor):**
  ```powershell
  & $py -m squallnet.cli dev-pair --a v1 --b lgbm_tuned --horizon 60
  ```
  ```powershell
  & $py -m squallnet.cli dev-ledger
  ```
  ```powershell
  & $py -m squallnet.cli dev-power --a v1 --b ssp --horizon 60 --event-days 17,34,51,85
  ```
  `dev-power` also runs a null version: it swaps the two models at random within each day. That version's rejection rate should come out near 0.05; if it doesn't, the test itself is miscalibrated.
