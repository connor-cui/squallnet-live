# Stage 2: the final lake-effect rule

Written 2026-11-27 (AI-assisted, Claude; see `ai_log.md`). Revised the same day after an independent audit (section "Audit").

## The rule

An event is lake-effect when:
1. the provisional rule holds: the station has a lake sector at a 100 km reach, and at least 30% of 1-minute winds in the lake window blow from it (`results/stage2_lake_zone.md`);
2. **and** the lake surface is at least **13 °C** warmer than the HRRR 850 hPa temperature at the station (plan section 5; threshold set in the plan before any of this data, not tuned).

Both temperatures come from forecast hour 1 of the newest HRRR cycle usable at the onset (onset − 75 min, the same no-look-ahead rule as the model features), read from the same file. If a station has more than one lake within its reach, the **warmest** of them is used: one lake warm enough is enough for lake effect. 66 events have more than one lake. Using the coldest instead would flip 5 events (audit).

## Lake surface temperature: HRRR instead of GLSEA

The plan names NOAA GLERL's GLSEA. Its server (`apps.glerl.noaa.gov`, also behind GLERL's ERDDAP) refused every connection on 2026-11-27, so the rule uses HRRR's own lake surface:

- **Points:** a lattice about 20 km apart inside each Great Lake (`data/processed/lake_points.csv`, 608 points).
- **Value:** f01 `TMP:surface`, averaged over a lake's points for that cycle.
- **Ice:** `ICEC` ≥ 0.5 counts as 0 °C, the water under the ice. In these files `ICEC` is 0 or 1, and `ICEC` = 1 points are at or below 0.06 °C.
- **`LAND` = 1 at a water point:** treated as missing and left out of the mean.
  - HRRR's `LAND` field flips to 1 at many lake points: 535 of 608 flip, more often January–March, and never together with `ICEC` = 1.
  - It is not an ice flag: 32% of those values are above freezing, up to 19.6 °C.
  - The reason is unknown. Such points are a median of 0–2% of a lake's points per cycle, up to 71%.
- **Land:** the 17 points HRRR marks as land in every lake file (islands, shore) are dropped. The list is made once from all 2020–21 to 2024–25 lake files (train, calibrate and G2-check winters; no holdout), saved as `lake_points_land.csv`, and reused for the holdout and live winters.
- **Source:** HRRRv4 is described as taking its Great Lakes temperature and ice from GLERL's FVCOM lake model. That this holds for the operational runs is **unverified**.
- **Range check** (227 cycles):
  - median lake temperatures are 0.9 °C (Erie) to 4.1 °C (Ontario);
  - the maximum is 13 °C, on November days;
  - Erie has the most ice (mean ice fraction 0.36);
  - Ontario has the least (0.03).

  This matches what's known about the lakes in winter.

**Commands:**
1. `lake-tasks`
2. `hrrr-extract --tasks lake_hrrr_tasks.csv --workers 2` (227 files, 4 fields each, 3.7 min, 0 failures)
3. `lake-temps-hrrr`
4. `lake-final --lake-temps data/processed/lake_temps_hrrr.csv`

For the live season, run `lake-tasks --live` after the season and extract those files the same way, so the live label uses the same lake temperatures.

## Result

| | Provisional (zone only) | Final (zone + ΔT) |
|---|---|---|
| Lake-effect events | 240 | 139 |
| Unknown temperatures | – | 0 |
| Strict events | 225 | **237** |
| Train / calibrate / G2 check | 130 / 44 / 51 | 134 / 47 / 56 |
| Fast-fall subset (≤ 10 min) | 147 | 153 (94 / 32 / 27) |
| Judged precision (in-sample) | 0.820 (109/133) | 0.818 (112/137) |
| Round 4, still strict | 24/37 | 24/37 |

Label version: `final-df7aa4e7ceb3` (`data/processed/catalog_final.parquet`).

The label version now pins the lake-temperature method too:
- the code of `lake_final`, `lake_temps_from_hrrr` and `static_land_points`;
- the product description and the field list;
- both lake-point files.

**Events and judged verdicts:**
- 101 provisional lake events fail ΔT ≥ 13 °C. 12 of them pass every other rule (including radar) and become strict.
- Of the 14 judged events the 100 km zone had flagged:
  - 4 return to strict: 3 squalls (GLR 2021-02-24, CAK 2024-03-20, ROC 2025-02-07) and 1 unsure (PEO 2021-03-14);
  - 10 stay lake-effect: 5 squalls and 5 not squalls.
- ΔT among the 240 provisional lake events: median 14.2 °C, quartiles 9.1–18.6 °C.
  - 12 events are within 0.5 °C of the threshold and 33 within 1 °C.
- **Sensitivity to the lake temperature:** shifting every lake temperature by −1 / −0.5 / +0.5 / +1 °C gives 243 / 239 / 236 / 232 strict events, against 237. HRRR and GLSEA could plausibly differ by about this much.

So the ΔT test restores some of the squalls the longer zone removed, but does not separate lake bands from squalls among the events it keeps (5 of 10). Overall precision is unchanged.

## Audit (2026-11-27)

An independent read-only audit reproduced every number in the first version of this file and in `stage2_lake_zone.md`. It found three problems, all fixed before the label freeze:

1. **`LAND` = 1 was wrongly counted as ice at 0 °C.** It is now missing. Effect: FZY 2023-02-03 (ΔT 12.87 → 13.20) returns to lake-effect, so strict goes from 238 to 237. Two non-strict events also flip.
2. **The label version did not pin the lake-temperature method.** Fixed as above.
3. **Look-ahead:** the lake temperature was a daily mean that included cycles after the onset. Keying on the usable cycle flipped no events, but it is now the rule. This also removes a previous-day fallback.

It also asked for the threshold sensitivity, the warmest-lake choice and the live-season path to be documented (above).

## Caveats

- In-sample: these verdicts also guided the lake-zone choice. They include G2-check-winter (2024–25) events, so G2 is not fully independent of the label choices; the holdout winter and the live season are.
- HRRR lake temperatures have not been compared with GLSEA. If GLSEA becomes reachable, compare them on the same days and report both.
- The lake temperature is a whole-lake mean. The upwind part of a lake can be warmer or icier than the mean.
