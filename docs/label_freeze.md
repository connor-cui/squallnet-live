# Final label freeze (pre-registration)

Frozen 2026-11-27, before any model output exists (no model has been trained; `data/raw/hrrr_points/` holds only the lake-rule files). Done by Claude under Connor's standing "do whatever's best" (project CLAUDE.md note of 2026-11-25). Connor should confirm it in a dated `notebook.md` entry.

**Label version: `final-df7aa4e7ceb3`.** Code and data: commit `55b7790`, plus this file in the freeze commit tagged `label-final`.

## Definition

An event is a **strict squall** when all of these hold:

1. **Onset** (`src/squallnet/label.py`, `LabelParams`):
   - visibility falls from ≥ 3 mi (held for 10 of the 15 minutes before) to ≤ 0.5 mi within 30 minutes;
   - snow is reported within ±10 min of onset, with none in the 60 min before the fall starts;
   - ≥ 80% data coverage, and no visibility gap over 5 min.
   - One event per station per 3 h.
2. **At least 2 of 3 signals** within ±30 min of onset:
   - a temperature drop ≥ 1.5 °C in 30 min;
   - a gust peak ≥ 25 kt with a rise ≥ 10 kt over the baseline;
   - a pressure jump ≥ 0.5 hPa in 15 min.
3. **Recovery:** visibility back to ≥ 2 mi within 90 min, held for 5 min.
4. **Not synoptic:** visibility is not ≤ 1 mi for more than 60 min.
5. **Not warm:** the onset temperature (mean over ±5 min) is known and ≤ 2 °C.
6. **Radar-confirmed** (`src/squallnet/radar.py`): at onset, echo ≥ 10 dBZ covers ≥ 15% of the 10 km disk and ≤ 40% of the 100 km disk (IEM N0Q composite). Missing radar means not strict.
7. **Not lake-effect** (`results/stage2_lake_final.md`). An event is lake-effect when both hold:
   - the station has a lake sector at a 100 km reach, with ≥ 30% of 1-minute winds in the lake window from it;
   - the warmest lake within reach is ≥ 13 °C warmer than the HRRR 850 hPa temperature at the station.

   Both temperatures are HRRR f01 values from the cycle usable at the onset.

Full parameter values are in the code at the commit above; the label version hashes them. One stale comment: `label.py` says the lake rule needs "at least half" of the winds; the value in force is `lake_min_fraction = 0.3` (editing the comment would change the hash, so it is left).

## Counts (2020–21 to 2024–25)

| | Train (2020–22) | Calibrate (2023) | G2 check (2024) | Total |
|---|---|---|---|---|
| Strict events | 134 | 47 | 56 | 237 |
| Fast-fall subset (≤ 10 min) | 94 | 32 | 27 | 153 |

Measured label noise (G1 hand checks, `results/g1_report.md`):
- full-label precision estimates 0.74–0.84 (plausible range 0.62–0.88);
- 0.818 in-sample on judged events under this label.

The fast-fall subset is the pre-registered high-confidence subset (`docs/plan.md` section 7).

## SHA-256 of the files that define it

| File | SHA-256 |
|---|---|
| `data/processed/catalog_final.parquet` | `e1410368c71792fa0c5a1f124ad0d0dfc98dce0b7ca55d2bb7caab94216b2fc9` |
| `data/processed/catalog.parquet` | `65835448c89002fe4abee932bedb4c2f0b313d2954291ee0ad0e3e26835f7921` |
| `data/processed/lake_sectors.csv` | `e7d4097c10c97221996cbdd7501e8e8a85d25c12f642ca5e15d72ec09b2c9c8d` |
| `data/processed/lake_points.csv` | `a0b6414a34b964f07ba5f498bd20c89cdcb22f6e4d4bab4b8c70dc5423a71d47` |
| `data/processed/lake_points_land.csv` | `3caff9757fdac11b995af2e2fb745099b04966471ef047186a0a5cc337ee448f` |
| `data/processed/lake_temps_hrrr.csv` | `5cfcb8997fb5f326bda64c3b23f475967a19e890ad9d0d71acaadc9debfa2f34` |
| `src/squallnet/label.py` | `8158f3be5f88ccf7c1e085221eda2b888aab67aae29492a6ddc9310a6beae308` |
| `src/squallnet/radar.py` | `8e31786d9c709a8ff8c7c280a1d6721ca0be2d301022ac37b28fa46d75697701` |
| `src/squallnet/lakefinal.py` | `f91e1f8db7844f8d106aafc375a83cf3647ba35bd87b2a9705ff550902e080cb` |
| `src/squallnet/pipeline.py` | `d6c394e766bd86da48420c12fe795bfca1d4dcb9152d1a69a67f109723a00a30` |

## Rules from here

- Any change to the label needs a dated `notebook.md` entry with the reason, and results are reported for both versions.
- The 2025–26 holdout winter and the live 2026–27 season are labeled with exactly this definition. For the live season, run `lake-tasks --live` after it ends.
- Known limits, reported with the results: the label noise above; HRRR lake temperatures in place of GLSEA (unverified against it); the lake-zone choice and G1 verdicts include G2-check-winter events.

## Training day sample (drawn after the freeze, 2026-11-27)

`python -m squallnet.cli sample-days --seed 20261127` (seed = the freeze date, fixed before the draw; 40 non-event days per winter, plan default): 84 event days + 200 sampled days → `data/processed/day_sample.csv`. `hrrr-tasks` then lists 27,264 HRRR files (`data/processed/hrrr_tasks.csv`, about 27 MB each to fetch).

**Revised 2026-11-27, same day, before any HRRR training file or model output existed** (audit; AI-assisted (Claude), see `ai_log.md`). A UTC-day sample missed issue times late on the day before an onset just after midnight. For example, a 01:00 onset is forecast by the 22:20 and 23:20 issues of the previous day. The sampler now has three strata:
- **event:** 84 days with a strict onset, weight 1;
- **pre_onset:** 4 days before an onset at or before 02:20 UTC (the last issue time plus 180 min), always in, weight 1;
- **random:** the *same* seeded draw as before. The 2 draws that are pre-onset days move to that stratum, and the other 198 stand for every day in neither certain stratum: weight = pool size / days drawn.

All 284 original days are kept and 2 are added: 2022-02-23 and 2023-02-02. The weights still sum to the usable winter days (663). `hrrr-tasks` now lists **27,456** files; the original 27,264 are all still in it, plus 192 new ones. The old files are kept as `day_sample_v1_20261127.csv` and `hrrr_tasks_v1_20261127.csv`.

**Disclosed:** one strict onset day, ALB 2023-03-19 (train split), is not in the sample. Only 37% of network station-hours had usable 1-minute data that day, below the pre-set 50% day cut in `dataset.usable_days`, so the rule leaves it out.
