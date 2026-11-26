# Hand-check criteria (fixed before any verdicts)

Written 2026-11-25, before any hand-check verdicts. Each event is judged from its panel in `results/handcheck_panels/`. A panel shows five archived NEXRAD composite frames (−30 to +30 min, station at the magenta crosshair) and the station's 1-minute traces. Verdicts are by Claude (ISEF paused; see the CLAUDE.md note). Anyone can re-judge from the saved panels.

**Blind judging** (revised 2026-11-26 after the Stage-1b audit):
- G1 events and the near-miss side samples are shuffled into one queue (`data/processed/handcheck_blind.csv`).
- Each panel shows only an anonymous id (`Event B017`): no label class, no signal count, no minimum visibility.
- No NWS warning polygons are drawn, since NWS warnings are a baseline the model is later scored against.
- Verdicts are recorded per id, in id order, once each (`handcheck_blind_verdicts.csv`). The first verdict stands.
- The id-to-event mapping isn't consulted until all verdicts are in.

**Squall (y)**, when all of these hold:
1. Within ±15 min of onset, a **narrow, organized band or cell** of reflectivity (roughly ≤ 50 km across) is over the crosshair or arriving at it.
2. It **moves**: its position changes clearly across the frames, and it passes the station within about an hour.
3. The visibility drop in the traces **lines up with its arrival**.

**Not a squall (n)**, when any of these holds:
- **Synoptic:** a broad, fairly uniform snow shield covers the station for the whole hour, with no band arriving.
- **Lake-effect:** a band anchored downwind of a Great Lake that stays put across the frames.
- **No real precipitation echo** near the station (fog, blowing snow or a sensor artifact).
- **Rain or mixed precipitation:** temperature above about +2 °C, or rain reported.

**Unsure (u)**, when any of these holds:
- Radar frames are missing.
- Echoes may be undetected because the station is far from a radar (beam overshooting shallow snow).
- The evidence points both ways.

Unsure counts as **not** a squall in precision (`handcheck.precision_first`).

Gate G1: at least 40 of the first 50 queue positions judged "squall".

## Round 2 (written 2026-11-26, before any round-2 verdicts)

Round 1 failed G1 (33/50; `results/g1_report.md`). The label was revised: synoptic after more than 30 low-visibility minutes (was 180), and class "warm" when the onset temperature is above +2 °C or missing. Round 2 re-checks it:

- **Fresh draw:** G1 events only (no side samples), seed 20261127. Every event judged in round 1 is excluded.
- **Missing radar:** before judging, the national composite at onset is fetched. If it is blank or missing (a data outage), the event is skipped and logged in `handcheck_radar_skipped_r2.csv`. The skip depends only on radar availability, never on the label or a verdict.
- **Location:** panel titles now give the station's latitude and longitude. Round 1 misread a northern-Maine panel (B059) as Lake Superior. The B059 verdict stands as recorded, since the first verdict stands.
- **Temperature, made precise:** "rain or mixed" means the orange temperature trace is above +2 °C at onset (the red line). A clear rain report counts too. Panel judgment is not otherwise loosened.
- Everything else above is unchanged. Files: `handcheck_blind_r2.csv`, `handcheck_blind_verdicts_r2.csv`, `results/handcheck_panels_r2/`.
