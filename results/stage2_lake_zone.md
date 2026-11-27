# Stage 2: how far downwind the lake rule reaches

Written 2026-11-27 (AI-assisted, Claude; see `ai_log.md`). Command: `python -m squallnet.cli lake-zone-table` (repo root, `PYTHONPATH=src`). Output: `results/stage2_lake_zone_table.csv`.

## Why

In G1 round 4, 6 of the 16 false alarms were lake-effect bands that the 50 km lake rule missed (`results/g1_report.md`):
- PEO, PBG and GSH have no lake sector at 50 km;
- FZY had wind fractions under the 0.5 cut;
- APN's band came from a lake outside its sector.

The plan (section 5) therefore extends the lake zone in the Stage 2 lake rule.

## What the table measures

- **Events:** every event that passes the station rules except the lake rule and passes the radar test (264 radar-ok candidates).
- **Lake-wind fraction:** for each upwind reach (50–300 km), the share of 1-minute winds in the lake window that blow from the station's lake sector at that reach.
- **Wind cut:** an event is lake-effect when the fraction is at least the cut (0.5, 0.3 or 0.1).
- **Precision:** each event is matched to a hand-check verdict from rounds 1–4 (same station, within 30 minutes of the onset). Precision is the share of matched events still strict that were judged squalls.

**This is in-sample.** The verdicts are the same ones that showed the problem, so the table guides the choice but is not a test of it. The verdicts include G2-check-winter (2024–25) events, among them three of the six round-4 lake misses, so G2 is not fully independent of this choice; the holdout winter and the live season are.

## Selection rule

The rule was stated in the session while the analysis was running, before its results had been looked at. It was not written into the project files beforehand: an edit adding it to the criteria document was blocked by the session's permission check, so it is recorded here instead.

1. Keep at least 200 strict events (the G1 count criterion).
2. Among those, take the highest pooled precision.
3. Within 0.02 of the best, take the shortest reach, then the highest wind cut (the smallest change from the current rule).

The rule is coded as `lakezone.pick`.

## Result

| Reach (km) | Wind cut | Strict | Judged | Squalls | Precision | Flagged judged | Flagged squalls | Round 4 |
|---|---|---|---|---|---|---|---|---|
| 50 | 0.5 | 244 | 147 | 117 | 0.796 | 0 | 0 | 26/42 |
| 50 | 0.3 | 242 | 145 | 116 | 0.800 | 2 | 1 | 26/41 |
| 50 | 0.1 | 239 | 142 | 115 | 0.810 | 5 | 2 | 26/40 |
| 100 | 0.5 | 227 | 134 | 109 | 0.813 | 13 | 8 | 24/38 |
| **100** | **0.3** | **225** | **133** | **109** | **0.820** | **14** | **8** | **24/37** |
| 100 | 0.1 | 220 | 129 | 107 | 0.829 | 18 | 10 | 22/33 |
| 150 | 0.5 | 216 | 127 | 104 | 0.819 | 20 | 13 | 22/34 |
| 150 | 0.3 | 211 | 124 | 102 | 0.823 | 23 | 15 | 22/33 |
| 150 | 0.1 | 206 | 122 | 102 | 0.836 | 25 | 15 | 22/32 |
| 200 | 0.5 | 205 | 119 | 99 | 0.832 | 28 | 18 | 22/32 |
| 200 | 0.3 | 197 | 114 | 95 | 0.833 | 33 | 22 | 22/31 |
| 200 | 0.1 | 189 | 111 | 95 | 0.856 | 36 | 22 | 22/30 |
| 250 | 0.5 | 190 | 110 | 92 | 0.836 | 37 | 25 | 20/28 |
| 250 | 0.3 | 183 | 107 | 90 | 0.841 | 40 | 27 | 19/27 |
| 250 | 0.1 | 170 | 100 | 85 | 0.850 | 47 | 32 | 19/27 |
| 300 | 0.5 | 181 | 106 | 89 | 0.840 | 41 | 28 | 19/27 |
| 300 | 0.3 | 169 | 99 | 82 | 0.828 | 48 | 35 | 17/25 |
| 300 | 0.1 | 154 | 91 | 76 | 0.835 | 56 | 41 | 16/24 |

"Flagged" means judged events the lake rule removes at that setting. "Round 4" is squalls / judged among round-4 events still strict.

- **Picked:** 100 km reach, 0.3 wind cut.
  - 225 strict events (train 130, calibrate 44, G2 check 51).
  - Pooled precision 0.820, against 0.796 for the 50 km rule (in-sample).
  - The best setting with ≥ 200 events was 150 km / 0.1 at 0.836. The picked setting is within 0.02 of it with a shorter reach.
- **New label version:** `a6444211365bb0e8`.
  - 330 station-strict events; the radar test keeps 225.
  - Fall-time strata: 147 fast (≤ 10 min: train 92, calibrate 30, G2 25), 78 slow.

## The trade-off

A longer lake zone mostly removes real squalls, not lake bands. At the picked setting, 8 of the 14 judged events it removes were judged squalls; at 200 km / 0.5, 18 of 28. Distance and wind direction alone barely separate lake bands from squalls downwind of the lakes. Precision still rises, slowly, because the removed events are judged squalls less often (8/14 = 0.57) than the events kept (0.82).

The final lake rule (ΔT = lake surface − 850 hPa temperature ≥ 13 °C) can only move events *back out* of the lake class, never add new ones. It keeps the lake label only where lake-effect conditions held. So it may restore some of these squalls. Its effect is in `results/stage2_lake_final.md`: it returns 3 of the 8 judged squalls (and 1 unsure event) to strict.

## Caveats

- In-sample, as above; the clean tests are the 2025–26 held-out winter and the live season.
- The judged events were not a random sample of these candidates (round 3 drew fast-fall events; round 4 mostly slow-fall).
- The 30-minute matching window can attach a verdict to a neighbouring onset at the same station; this affects at most a few events.
