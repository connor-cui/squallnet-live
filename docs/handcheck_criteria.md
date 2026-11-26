# Hand-check criteria (fixed before any verdicts)

Written 2026-11-25, before any hand-check verdicts. Each event is judged from its panel in `results/handcheck_panels/`. A panel shows five archived NEXRAD composite frames (−30 to +30 min, station at the magenta crosshair) and the station's 1-minute traces. Verdicts go into `data/processed/handcheck.csv` with a short note. Verdicts are by Claude (ISEF paused; see the CLAUDE.md note). Anyone can re-judge from the saved panels.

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
