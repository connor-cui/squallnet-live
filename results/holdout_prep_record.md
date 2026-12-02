# Held-out 2025–26 winter: preparation record (not scored)

AI-assisted (Claude), 2026-12-02, see `ai_log.md`. Connor asked Claude to start the longest necessary task alongside the challenger runs. Under the 2026-11-25 change in `CLAUDE.md`, Claude runs real-data steps itself.

**Status: prepared, not scored.** No holdout file was opened, and no event count or result was printed (the `--holdout` commands hide them on purpose). The single scoring run (`results/stage2_revision_protocol.md` section 4) is still to come, and is Connor's to start:

```
python -m squallnet.cli holdout-score --model-dir models/frozen --g2-report results/tables/freeze_basis.json
```

## What was run

Code commit `94cdca6` (scripts `D:\claude\scratch\holdout_chain_a.py`, `holdout_chain_b.py`, run with `python -I`). The commands are the README's holdout sequence, run on this laptop instead of Colab (same `hrrr-extract` command):

| Time (EST, 2026-12-02) | Command | Outcome |
|---|---|---|
| 03:52 | `download --winters 2025`, `metar-download --winters 2025` | 0 new files: the 1,036 station-months and 207 METAR files from 2026-11-26 were complete |
| 03:52 | `sqw-download --winters 2025 --holdout` | warning archive saved |
| 03:52–04:04 | `catalog --holdout` | frozen label; label-version check against training passed |
| 04:04–04:19 | `radar-label --holdout` | 372 radar crop files |
| 04:20–04:23 | `lake-tasks --holdout`, `hrrr-extract --holdout --tasks lake_hrrr_tasks.csv --workers 2`, `lake-temps-hrrr --holdout`, `lake-final --holdout --lake-temps data/holdout_2025_26/lake_temps_hrrr.csv` | 59 lake HRRR files, 0 failed; lake temperatures known for 100 % of lake candidates |
| 04:23 | `sample-days --holdout --seed 20261202` (default 40 non-event days, as in training) | seed fixed before anything was seen |
| 04:23–07:50 | `hrrr-tasks --holdout`, `hrrr-extract --holdout --tasks hrrr_tasks.csv --workers 3` | 6,144 HRRR files, 0 failed (retry pass: nothing left) |
| 07:50–08:09 | `build-features --holdout` | 247,494 station-hours |

## File fingerprints (SHA-256, `data/holdout_2025_26/`, gitignored)

These let anyone check that the files scored are the files prepared here.

| File | SHA-256 |
|---|---|
| catalog_station.parquet | `a985b4f45c5758adc27a51f9e6eb77ec44f1d769e9a42da6b9f7a0abec194aa6` |
| catalog.parquet (radar rule) | `2b1f4e6bba44d1f9157b5a3ffa513c4c5b770e011e94ab7aea6905764cc864c0` |
| catalog_final.parquet (final lake rule) | `b66ac3b58b25ad57b65738f372a6e714590d1f1c0d64f3406abf61218a84f6c0` |
| onemin_coverage.parquet | `4f7f073a71213a50048b4d6cc1f42f88b2c282d326cc1b6a50feb49867c3ba4b` |
| lake_hrrr_tasks.csv | `92588d8444091e313ed9b97039fa44fe443598a87c40f98bdf347cfe2cf85994` |
| lake_temps_hrrr.csv | `9851543a478263876f7dfa4739cad381d028ddb59790fdc7bde89b0108e0026a` |
| day_sample.csv | `2105e2028050bf68b89a376ffb300256e883380992b5a06edf980b6bd16e4039` |
| hrrr_tasks.csv | `2f5afc515d193b8b1f6199137a0720231fb2d8f220a07c25e43bef6b064c0d1e` |
| features_2025.parquet | `6656850732babbffe6bc2ae06f66a2a5bd160435eaa3fbef4f3f9946e003eb96` |

Size on disk: 729 MB.

## Notes

- `catalog` printed the standing warning about the full-circle lake sector at CMX, the same as for the training winters.
- The README's scoring command named `g2_attempt1.json`. `holdout_score` refuses it, because G2 failed and only the freeze basis of the revision protocol is accepted. The README now names `results/tables/freeze_basis.json`.
