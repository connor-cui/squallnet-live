# Stage 2 pre-output audit, 2026-11-27

Three independent read-only audits checked the code against `docs/plan.md` and `docs/stages.md`: (1) evaluation and statistics, (2) features, baselines and model, (3) data integrity and reproducibility. Claude then made the fixes (AI-assisted, see `ai_log.md`).

**When this happened:** before any HRRR training file, feature table or model output existed, and after the label freeze (`final-df7aa4e7ceb3`, unchanged by any of this). Every change below is a method decision made without seeing results, and it is recorded here for that reason.

Full test suite after the fixes: see the commit message.

## Fixed

| # | Finding | Why it mattered | Change |
|---|---|---|---|
| 1 | The provisional label hash covers the whole `lakes.py`. Adding `lake_points()` to that file changed the station label version (`b8d248b75df8c876` became `141277c533cd2620`). | `catalog --holdout` and `catalog --live` would refuse to run, and a clean rebuild would give a different label ID. | `lake_points` moved to `lakepoints.py`, and `lakes.py` is byte-identical to its pre-Stage-2 version. `tests/test_label_identity.py` recomputes the station, radar and final versions from the current code. |
| 2 | The label hash depended on the OS: `to_csv()` uses the platform line ending. | A Linux or macOS clone could not reproduce the label ID. | The line ending is pinned to CRLF in `catalog.label_version`, so the hash value is the same as before on Windows. `.gitattributes` marks `data/processed/*` as `-text`. |
| 3 | The max-CSI threshold came from a 200-quantile grid ending at the 99.99th percentile. Squall onsets are about 0.02% of rows. | The grid lost up to 0.06 CSI, by a different amount for each method, which could flip G2. | Exact search over every distinct score (`evaluate._sweep`), checked against brute force (`tests/test_threshold_sweep.py`). |
| 4 | HRRR was kept only at the nearest grid point. | A band displaced 10–30 km counts as a total HRRR miss, a strawman baseline. Neighbourhood values can't be added later without downloading the files again. | The extraction also stores min visibility and max reflectivity and snow flag within 10 and 25 km (`hrrr.NBHD_*`). G2 must beat all three HRRR visibility versions (`evaluate.G2_MUST_BEAT`). Real check, 2022-03-28 17Z: AVP point visibility 54 km, 25 km minimum 1.2 km. |
| 5 | The day sample used UTC days. The late issues on the day before an onset just after midnight could be missing or carry a random-day weight. | Lead-up rows are the most useful training positives. | Three strata (event, pre-onset, random), with the original random draw kept: +2 days, +192 HRRR files (`docs/label_freeze.md`). |
| 6 | Isotonic calibration on about 47 events collapsed model and LightGBM scores into a few tied steps. SSP and HRRR kept their full ranking. | CSI was compared unevenly. | Platt (logistic) calibration: strictly increasing, 2 parameters per horizon (`evaluate.PlattCalibrator`). |
| 7 | One trigger output scaled a fixed hazard shape. | The model could not express "front arrives in 2 h, not now". | The trigger outputs one value per horizon segment. The ingredient terms stay shared (the SSP structure). |
| 8 | Ingredients were taken at the forecast hour with the highest SSP. | For a 30-min forecast this could use the environment 3 h ahead, and ties at SSP = 0 picked the first row. | Ingredients now come from the hour valid nearest issue + 60 min. |
| 9 | Training used METARs up to the issue minute; the live job often has not received reports from about :15–:20 yet. | Training and live inputs differed. | One 10-min cutoff in both (`features.OBS_CUTOFF_MIN`), with tests. |
| 10 | The NWS comparison counted NWS false alarms per warning and model false alarms per station-hour. Onsets with no model row counted as model misses. | The "matched false-alarm rate" was not matched, and the comparison was biased against the model. | The model's false alarms are counted per alert object, both sides use the same scoreable eligible onsets, and the threshold is the highest-POD one at or below the NWS FAR (`season.alert_object_far`). |
| 11 | The pre-registered fast-fall subset was never scored. Lead time was model-only, using the 60-min threshold on P(180). There were no POD/FAR intervals and no tables. | Pre-registered outputs and end-result items were missing. | `report.full_report` is used by both G2 and the holdout run. It gives the subset, per-method lead time (own 180-min thresholds; the holdout reuses G2's), POD/FAR/CSI intervals, Brier with a climatology reference, CSV tables and a reliability figure. |
| 12 | Live bootstrap strata came from outcomes. | The intervals were too narrow. | One stratum. |
| 13 | There was no Snow Squall Warning history. | Needed for the NWS comparison and the baselines. | `sqw-download`: 94 / 243 / 257 / 329 / 270 warnings for 2020–21 to 2024–25 (the 2024–25 count matches the earlier audit's 270). |
| 14 | There was no record of raw-data provenance. The Colab bundle did not record its code version. | Not enough for a methods section. | `provenance` writes manifests (size, SHA-256, time) to `data/provenance/`. The bundle includes `BUNDLE_VERSION.json` (git commit) and refuses uncommitted code. The notebook saves Python, `pip freeze` and the log to Drive. `hrrr-import` refuses files without the neighbourhood fields. |
| 15 | Smaller fixes. | | Every G2 run is logged (`results/tables/g2_runs.log`), RH capped at 100%, a guard for an early stop that is never finite, the README commands corrected (`vis-calibrate --fit …`, `sectors --fetch-km 100`, hand-check commands), and `plan.md` §5 points to the freeze record. |

## Open: reported as limitations or to check later

- **SSP vertical resolution.** The wrfsfc file has only 1000/925/850/700 mb, so θe at 2 km is interpolated across about 1.5 km. More levels (wrfprs) would be a separate large download. The known-case check (Banacos et al. 2014 formula; the 2022-03-28 I-81 case, which is in the sample) runs after extraction.
- **Hand-check verdicts.** All 222 judged events were judged by Claude, not Connor (`docs/handcheck_criteria.md`). The draws came from earlier label versions, so the 0.818 precision under the final label is in-sample. A fresh random draw of final-label strict events, judged by Connor, would make this independent.
- **Missing HRRR inputs.** They become the median ingredient with no missing flag, and upstream counts read 0 when HRRR is missing. All methods are scored on the same rows, so this affects training, not the comparison.
- **The `_60` station features use a 90-min window** (the name is historical). `has_snow` counts drifting snow (DRSN) as snow.
- **Persistence is a weak baseline by design**, because strict onsets need ≥ 3 mi beforehand. The Brier climatology reference is the honest floor.
- **The Diebold–Mariano test treats days as independent.** Multi-day outbreaks could make it slightly optimistic. G2 itself rests on the paired bootstrap.
- **G2 uses one training seed.** `ablations` runs 3 seeds, which gives the seed spread.
- **UNVERIFIED:** IEM METAR temperature resolution against live (whole °F vs 0.1 °C), and IEM's encoding of M1/4 visibility. Check before the live season.
- **One event day is excluded by the pre-set coverage rule:** ALB 2023-03-19 (`docs/label_freeze.md`).
- **2020–21 has fewer Snow Squall Warnings (94).** Warning use was still growing. Matters only for the NWS comparison on training winters, which is not a gate.
