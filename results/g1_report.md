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

**Geography error (found 2026-11-26 after unblinding):** I judged B059 "lake-effect, anchored on the Lake Superior shore". The station is actually FVE (Frenchville, northern Maine). The "shoreline" was the Maine–Canada border, and the blue water was the St. Lawrence. The verdict stands as recorded, because the first verdict stands. Round-2 panels now show the station's latitude and longitude.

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

---

# Round 2 (2026-11-26): revised label, fresh blind draw

**Label version:** `a893a93f5bd70673`.
- Synoptic now means more than 30 low-visibility minutes (was 180).
- New class "warm": onset temperature above +2 °C, or missing.

Strict events fell from 365 to 282 (train 166, calibrate 57, G2 check 59).

**Draw:** seed 20261127, 50 G1 events. All 80 round-1 events were excluded. Two events were skipped because the national radar image was blank at onset (both Feb 19, 2022), as logged in `data/processed/handcheck_radar_skipped_r2.csv`. Panels are in `results/handcheck_panels_r2/`, and verdicts in `data/processed/handcheck_blind_verdicts_r2.csv`.

| Criterion | Needed | Got | Pass? |
|---|---|---|---|
| Strict events | ≥ 200 | 282 | yes |
| True squalls in 50 | ≥ 40 | 36 (72%) | **no** |

**Not squalls (11):**
- broad shields with short low-visibility spells of 11–28 min: B007, B024, B028, B036, B037, B047;
- no radar echo at the station: B001, B009, B040, B041;
- anchored lake-connected streamers: B019.

**Unsure (3):** B031 (missing radar frames), B002 and B045 (quasi-stationary bands).

## What separates squalls from false alarms (both rounds pooled, 88 events strict under this label)

The length of the low-visibility spell doesn't separate them. How fast visibility collapses does: the minutes from the drop start (≥ 3 mi) to onset (≤ 0.5 mi).

| Fall time | Judged events | Precision | Round 1 | Round 2 | Strict catalog |
|---|---|---|---|---|---|
| ≤ 8 min | 48 | 0.85 | 0.82 | 0.88 | 152 |
| ≤ 10 min | 58 | 0.85 | 0.83 | 0.85 | 179 |
| ≤ 12 min | 66 | 0.82 | 0.82 | 0.82 | 200 |
| ≤ 15 min | 70 | 0.80 | 0.81 | 0.79 | 216 |
| any (≤ 30) | 88 | 0.73 | | | 282 |

With fall time ≤ 10 min and synoptic relaxed to 60 min, there are 192 strict events at 0.85 (in-sample).

These are in-sample numbers, so a fresh blind round would be needed to confirm any rule. The two G1 criteria pull against each other: a fast-fall rule strict enough to reach about 85% precision leaves fewer than 200 events in the current 11-state region.

---

# Round 3 (2026-11-26): fast-fall label, 14 states, fresh blind draw

**Label version:** `3fe7634976f24e52`.
- Onset needs a fall from ≥ 3 mi to ≤ 0.5 mi within 10 minutes, measured from the top of the fall.
- Synoptic means more than 60 low-visibility minutes (missing minutes no longer count).
- The warm rule is unchanged.
- WI, IN and IL were added (14 states, 207 stations with 1-minute coverage).

Strict events: 203 (train 127, calibrate 45, G2 check 31).

**Draw:** seed 20261128, 50 G1 events. Every event within ±3 h and 500 km of any of the 130 events judged in rounds 1–2 was excluded. No event was skipped for missing radar; the check covers all five panel times. Panels are in `results/handcheck_panels_r3/`, and verdicts in `data/processed/handcheck_blind_verdicts_r3.csv`.

| Criterion | Needed | Got | Pass? |
|---|---|---|---|
| Strict events | ≥ 200 | 203 | yes |
| True squalls in 50 | ≥ 40 | 35 (70%) | **no** |

If all 5 unsure events were squalls, precision would be 40/50, exactly the bar. Counting unsure as not a squall, as the criteria say, it fails.

**Blinding note:** while checking the draw output I printed the first two rows of the blind file, which showed that B001 is FIG and B002 is PEO. Every G1 event has the same class, so no label information was exposed. Panel titles already give each station's location.

**Not squalls (10):**
- Broad snow shield, or a band that covers the station and doesn't pass: B026, B042, B044, B046, B050.
- Lake-connected band staying in place: B009, B022, B043.
- No radar echo (fog or ice crystals): B023, B031.

**Unsure (5):**
- B002: scattered light showers.
- B008: far from radar, only specks of echo.
- B011: echo stays west of the station.
- B020: leading edge of a broad area.
- B040: quasi-stationary band.

## The fast-fall rule did not hold up on fresh events

Here are the rounds 1–3 events that are strict under the current label (109 events):

| Round | Events | Precision |
|---|---|---|
| 1 (used to choose the rule) | 25 | 0.84 |
| 2 (used to choose the rule) | 34 | 0.85 |
| 3 (fresh) | 50 | **0.70** |

The 0.85 from the round-2 analysis was an in-sample number. On fresh events it fell to 0.70. This is the overfitting the fair-test note warned about.

**What still separates squalls (pooled, in-sample, only a guide):**
- All three signals (temperature drop, gust rise, pressure jump) instead of two of three:
  - 0.83 pooled (76 events);
  - 0.79 in round 3 (34 events);
  - but only 146 strict events, below 200.
- Gust rise ≤ 8 kt: 0.47 (15 events). Peak gust ≤ 20 kt: 0.53 (17 events).

The station signals can't separate squalls from the main false alarms (broad shields, lake bands, no-echo fog) well enough to reach 80% with 200 events. Those false alarms look like squalls at the station. They are only distinguishable on radar.

## Data limitations found in the Stage 1 audit

- **Month-boundary gap:** IEM's 1-minute archive is missing about 13 hours at every month boundary at all stations. A single request spanning the boundary confirmed it (ERI, Jan 31 15:58 to Feb 1 05:00 UTC). Squalls in those hours are missing from the catalog. NCEI raw 1-minute files might fill the gap (UNVERIFIED).
- **Precipitation code "ER":** it is treated as a known, non-snow type. It may be a sensor-error code. This is open.
- **Round 2 storm clustering:** 20 of the 50 round-2 events shared a storm with round-1 events, so round 2 was less independent than it looked. Round 3 excludes whole storms.
- **Round 2 B031** was unsure because some radar frames were missing. The old check only looked at onset; the radar check now covers all five frames.

## Options (Gate G1 has failed three times; Connor decides)

1. **Radar-confirmed label (recommended).**
   - Add an objective radar test at onset from the national composite:
     - echo at the station;
     - limited echo coverage in a box around it, so broad shields are excluded;
     - lake-effect still handled by the lake rule.
   - It targets the three false-alarm types directly.
   - Cost:
     - one composite image per candidate event (~500 images, about 2–3 h of throttled IEM requests);
     - code and tests;
     - a fresh round 4.
   - The model's inputs stay station and HRRR data, so this changes only the label.
2. **Accept the measured label noise.**
   - Keep the current label.
   - Report its precision: 0.70 on the fresh round 3, the only unbiased estimate. Change G1 to measuring and reporting precision instead of an 80% bar.
   - Fastest for the freeze, but it changes a recorded gate.
3. **Plan fallback:** restrict to lake-shore and PA stations. This would leave far fewer than 200 events, so it doesn't fit both criteria.
