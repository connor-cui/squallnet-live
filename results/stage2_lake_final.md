# Stage 2: the final lake-effect rule

Written 2026-11-27 (AI-assisted, Claude; see `ai_log.md`).

## The rule

An event is lake-effect when:
1. the provisional rule holds: the station has a lake sector at a 100 km reach, and at least 30% of 1-minute winds in the lake window blow from it (`results/stage2_lake_zone.md`);
2. **and** the lake surface is at least **13 °C** warmer than the HRRR 850 hPa temperature at the station (plan section 5; threshold set in the plan before any of this data, not tuned).

The HRRR values come from forecast hour 1 of the newest cycle usable at the onset (the same no-look-ahead rule as the model features).

## Lake surface temperature: HRRR instead of GLSEA

The plan names NOAA GLERL's GLSEA. Its server (`apps.glerl.noaa.gov`, also behind GLERL's ERDDAP) refused every connection on 2026-11-27, so the rule uses HRRR's own lake surface:

- **Points:** a lattice about 20 km apart inside each Great Lake (`data/processed/lake_points.csv`, 608 points).
- **Value:** f01 `TMP:surface` at each point, averaged per lake and day. Water under ice counts as 0 °C.
- **Ice:** HRRR marks ice in two ways.
  - `ICEC` ≥ 0.5.
  - `LAND` = 1 at a point that is water in other files. 535 of the 608 points flip between land and water, more often January–March. A point flagged as land never has `ICEC` ≥ 0.5 at the same time.
- **Land:** only the 17 points that are land in every training-winter file (islands, shore) are dropped. This list is saved (`lake_points_land.csv`) and reused for the holdout and live winters.
- **Source:** HRRRv4 is described as taking its Great Lakes temperature and ice from GLERL's FVCOM lake model. That this holds for the operational runs is **unverified**.
- **Range check** (227 files, 143 days):
  - median lake temperatures are 0.6 °C (Erie) to 3.8 °C (Ontario);
  - the maximum is 13 °C, on November days;
  - Erie is the iciest (median ice fraction 0.20, often above 0.9);
  - Ontario has the least ice.

  This matches what's known about the lakes in winter.

Commands: `lake-tasks`, then `hrrr-extract --tasks lake_hrrr_tasks.csv --workers 2` (227 files, 3.7 min, 0 failures), then `lake-temps-hrrr`, then `lake-final --lake-temps data/processed/lake_temps_hrrr.csv`.

## Result

| | Provisional (zone only) | Final (zone + ΔT) |
|---|---|---|
| Lake-effect events | 240 | 136 |
| Unknown temperatures | – | 0 |
| Strict events | 225 | **238** |
| Train / calibrate / G2 check | 130 / 44 / 51 | 135 / 47 / 56 |
| Fast-fall subset (≤ 10 min) | 147 | 153 (94 / 32 / 27) |
| Judged precision (in-sample) | 0.820 (109/133) | 0.818 (112/137) |
| Round 4, still strict | 24/37 | 24/37 |

Label version: `final-fc8ce3f6056f` (`data/processed/catalog_final.parquet`).

- **Strict events gained:** 104 provisional lake events fail ΔT ≥ 13 °C; 13 of them pass every other rule (including radar) and become strict.
- **Judged events the 100 km zone had flagged (14):**
  - 4 return to strict: 3 squalls (GLR 2021-02-24, CAK 2024-03-20, ROC 2025-02-07) and 1 unsure (PEO 2021-03-14);
  - 10 stay lake-effect: 5 squalls and 5 not squalls.
- **ΔT among the 240 provisional lake events:** median 14.0 °C, quartiles 9.1–18.6 °C.

So the ΔT test restores some of the squalls the longer zone removed, but does not separate lake bands from squalls among the events it keeps (5 of 10). Overall precision is unchanged.

## Caveats

- In-sample: these verdicts also guided the lake-zone choice.
- HRRR lake temperatures have not been compared with GLSEA. If GLSEA becomes reachable, compare on the same days and report both.
- The lake temperature is a whole-lake daily mean. The upwind part of a lake can be warmer or icier than the mean.
