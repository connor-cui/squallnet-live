# Gate G1 report: blind hand checks (2026-11-26)

Label version: the one recorded in `data/processed/catalog.parquet` (`label_version` column), built 2026-11-26.
Criteria: `docs/handcheck_criteria.md`, written before any verdicts.
Verdicts: `data/processed/handcheck_blind_verdicts.csv` (80 panels, judged blind in id order, B001 to B080, by Claude).
Panels: `results/handcheck_panels/B001.png` to `B080.png`.

## Result: G1 fails on precision

| Criterion | Needed | Got | Pass? |
|---|---|---|---|
| Strict events, 2020–21 to 2024–25, v1 region | ≥ 200 | 365 (train 210, calibrate 84, G2 check 71) | yes |
| True squalls in the first 50 hand-checked events | ≥ 40 (80%) | 33 (66%) | **no** |

Of the 50 G1 events: 33 squall, 12 not a squall, 5 unsure (unsure counts as not a squall).
If all 5 unsure turned out to be squalls, precision would be 38/50 = 76%, which still fails.

Side samples (not part of G1):
- Near misses on recovery: 0 of 15 were squalls, so a looser recovery rule would not help.
- Near misses on the 2-of-3 signals: 4 of 15 were squalls.

## Why the 17 non-squalls got in

| Reason | Events | What the catalog shows |
|---|---|---|
| Synoptic snow shield | B012, B014, B026, B029, B038, B079 | low visibility 27–63 min. The synoptic rule only fires after 180 min at ≤ 1 mi, so these pass it. |
| Rain or mixed (too warm) | B016 (14 °C), B074 (11 °C), B053 (onset 1.8 °C, traces near 3 °C) | a single spurious snow code |
| No echo (fog or haze) | B051 (4.6 °C, no echo) | |
| Light snow or blowing snow | B048 | no organized band |
| Lake-effect band anchored on the shore | B059 | lake_wind_fraction is 0 at this station, so the lake rule missed it |
| Radar frames missing | B009, B034, B036, B078 (all Feb 19, 2022) | traces look squall-like |
| Ambiguous | B015 | |

## A consistency problem in the judging

The criteria say temperature above about +2 °C counts as rain or mixed. B001 and B047 (onset 3.0 °C) and B060 (2.3 °C) were judged squalls, because the panel traces showed a sharp band and a fast temperature drop.

Under a strict reading, B001 and B047 become non-squalls and precision falls to 31/50. Either way G1 fails. The rule should be stated precisely (onset temperature from the 1-minute data, a fixed cutoff) before the next draw.

## Candidate fixes, tested on the same 50 events (in-sample, so this is only a guide)

| Rule added | G1 events kept | Precision (unsure = no) | If unsure = yes | Strict catalog kept |
|---|---|---|---|---|
| none | 50 | 0.66 | 0.76 | 365 |
| onset ≤ 2 °C | 44 | 0.68 | 0.80 | 329 |
| low visibility ≤ 30 min | 44 | 0.70 | 0.82 | 317 |
| both | 38 | 0.74 | 0.87 | 282 |
| onset ≤ 2 °C and low visibility ≤ 20 min | 35 | 0.74 | 0.89 | 255 |

No single rule reaches 0.80 on its own. The strongest case for passing combines:
- a shorter synoptic limit;
- a temperature cap;
- a check of the 4 missing-radar days against another radar source (single-site NEXRAD Level III instead of the composite).

All of these keep more than 200 strict events.

**Fair-test note:** these numbers come from the same 50 events used to pick the rule, so they overstate precision. After any revision, G1 must be re-checked on a **fresh blind draw** (new seed, events not already judged).

## Fallback (`docs/plan.md` section 9, Stage 1)

"Tighten the label; restrict further (e.g., lake-shore and PA stations)."
