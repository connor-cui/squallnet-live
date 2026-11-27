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

**Decision (2026-11-27, Claude, under Connor's standing "do whatever's best"):** option 1, the radar-confirmed label. The rule was fixed in `docs/handcheck_criteria.md` before any round-4 data existed.

# Round 4 (2026-11-27): radar-confirmed label, fresh blind draw

**Label version:** `de54b82af3517ed3` (station label `9d3724045576a2c0` plus the radar rule).
- Station label: 2-of-3 signals, recovery required, synoptic over 60 low minutes, warm rule, fall-time limit back to 30 minutes.
- Radar rule at onset: echo (≥ 10 dBZ) covers ≥ 15% of the 10 km disk and ≤ 40% of the 100 km disk.

Strict events: 353 before radar, **244** after (train 140, calibrate 47, G2 check 57). The radar rule removed 66 broad shields and 43 no-echo events; no radar frame was missing.

**Draw:** seed 20261129. Every event within ±3 h and 500 km of any of the 180 events judged in rounds 1–3 was excluded, which left only **42** events. The rule for a short draw (judge all 42, pass at ≥ 34/42) was written down before any panel was built. Panels are in `results/handcheck_panels_r4/`, and verdicts in `data/processed/handcheck_blind_verdicts_r4.csv`.

| Criterion | Needed | Got | Pass? |
|---|---|---|---|
| Strict events | ≥ 200 | 244 | yes |
| True squalls in 42 | ≥ 34 (80%) | 26 (62%; 95% interval 0.47–0.75) | **no** |

Even if all 6 unsure events were squalls, the count would be 32/42, still short.

**Not squalls (10):**
- Lake-effect bands, anchored or persistent over the station: B001, B034 (FZY, Lake Ontario shore band), B007 (APN, Lake Michigan cloud streets), B010 (PEO), B020 (PBG), B041 (GSH, Lake Michigan streamers).
- Broad echo, low visibility for an hour with no discrete arrival: B030, B031, B035, B037.

**Unsure (6):** B006, B033 (lake-connected bands that do move), B008, B017 (wide areas of showers), B038 (weak echo), B039 (band at the edge of radar coverage).

## Why round 4 scored lower than round 3

**The draw was not a random sample of the label.** Round 3 drew from the fast-fall catalog, so its storm exclusion removed mostly fast-fall storms. Round 4's leftover pool was therefore mostly slower-fall events: 36 of 42, against 87 of 244 (36%) in the whole label.

Fall time is the strongest separator found so far. Fall time is `onset − drop_start`, already in the catalog. Here are the judged events strict under the current label:

| Fall time | Share of the 244 | Rounds 1–2 | Round 3 | Round 4 (fresh) |
|---|---|---|---|---|
| ≤ 10 min | 157 (64%) | 43/45 | 35/43 | 6/6 |
| > 10 min | 87 (36%) | 13/17 | none drawn | 20/36 = 0.56 |

Rounds 1–3 were used to choose the radar thresholds, so only round 4 is fully fresh. Weighting each group by its share of the 244 gives an estimated label precision of about **0.74–0.79**. The range depends on whether in-sample rounds are included. That is close to the 80% bar but probably below it. Round 4's 0.62 is biased low by the sampling, but it was the pre-registered test, and it fails.

**Remaining false alarms:**
- All 6 lake-effect misses are slow-fall events at stations more than 50 km downwind of a lake. The provisional lake sectors only reach 50 km, so PEO, PBG, GSH, FWA, AZO and MSS have no lake sector at all.
- The two FZY events had lake-wind fractions of 0.26 and 0.45, just under the 0.5 cut.
- Persistent regimes with fluctuating visibility also escape the synoptic test, because the low spell is cut short whenever visibility briefly rises.

## Decision after round 4 (2026-11-27, Claude, under Connor's standing "do whatever's best")

Gate G1 is recorded as **failed** in four rounds (0.66, 0.72, 0.70, 0.62). No further fresh round is possible: after round 4, **0 of the 244 strict events** fall outside the storms already judged. Tuning the label again on judged events overfit twice (fresh results 0.85 → 0.70 and 0.87 → 0.62), so it is stopped.

What happens instead:
1. **Training label:** the radar-confirmed label `de54b82af3517ed3` (244 events), now `7ad059cc6034da0c` after the Stage-1 audit fixes below (same 244 strict events). Its measured noise is reported: precision about 0.74–0.79 by the estimate above, and 0.62 on the pre-registered round.
2. **High-confidence subset, pre-registered now, before any model output:**
   - It is the strict events with fall time ≤ 10 min: 157 events (train 98, calibrate 33, G2 check 26), with hand-checked precision 0.84–0.89.
   - Every headline comparison (G2, the holdout, the live season) is also scored on this subset. Slow-fall event windows are masked: they count as neither hits nor misses.
   - Both results are reported. The subset is fixed by a rule on catalog columns, not by hand checks, so it also applies to the holdout and live seasons.
3. **Stage 2 final lake rule:**
   - The planned final lake rule will extend the lake zone downwind beyond 50 km, as well as adding the lake − 850 hPa test.
   - It is revised in Stage 2 as the plan allows. Its effect on the 222 judged events is reported as in-sample. Results are given for the label with and without it.
4. The plan's fallback (restrict to lake-shore and PA stations) is not used. The lake-shore stations are where the remaining false alarms are.

## Stage 1 audit (2026-11-27, independent read-only review)

An independent review checked the radar label and the round-4 procedure. It found no error in the crop geometry, the dBZ mapping, the event join, the storm exclusion, the blinding or the G1 arithmetic. It recomputed 8 events from the saved crops and they matched. It found these problems, all now fixed with tests:

1. **Blank composite frames were labelled "no echo."**
   - IEM sometimes serves a national frame with no echo anywhere (an outage, 2022-02-19 21:30–23:10 UTC).
   - Such frames are now logged as blank and count as missing radar.
   - Already-saved all-zero crops were rechecked against the national image: 17 frames were blank, 1 was not.
   - Effect: 8 events moved from `no_echo` to `radar_missing`. Both classes are not strict, so the strict set is unchanged.
   - PWM 2022-02-19 23:19 stays `no_echo`: its national frame had echo elsewhere, so a partial outage can't be told apart from no echo.
2. **Events the Stage-2 lake rule releases would never have become strict.**
   - The radar test was only computed for station-strict events.
   - It is now computed for every event that passes all station rules except the lake rule: 388 events, including 35 provisional lake events (20 pass, 9 broad echo, 6 no echo).
   - The final lake rule now refuses to release an event that has no radar result.
3. **Holdout radar crops would have been saved with the training crops.** They now go to the holdout folder. No 2025–26 crops existed.
4. **Smaller fixes:** the national image size is checked, and the label hash is computed once per version instead of once per row.

New label version: `7ad059cc6034da0c`. It is the same 244 strict events as `de54b82af3517ed3`; the hash changed because the radar code changed.

**Caveats the review raised, reported rather than fixed:**
- **Radar coverage gaps.** Areas outside radar coverage (Canada, the ocean) look the same as "no echo." This biases the 100 km coverage low at border and coast stations (FVE, MLT, BML, MSS), so the broad-shield test rejects less there. It would need a coverage mask.
- **The judge sees the same composite the label uses,** so hand checks are partly a consistency check. That biases toward passing, yet the round still failed.
- **Every round-4 event was label-positive,** so blinding hid the event identity but not the class.
- **31 of the 180 judged events behind the radar thresholds are from 2024–25,** the G2-check winter. The rules allow it, but it is disclosed here.
- **The label hash covers the code and thresholds, not the saved crops.** If IEM later backfills frames, the same hash could give a different label. The crops are kept with the project.
