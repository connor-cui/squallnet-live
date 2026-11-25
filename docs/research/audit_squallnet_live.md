# Audit: SquallNet-Live (expanded SquallNet), 2026-11-24

Builds on `High novelty ML ideas\audit2_squallnet.md` (novelty 6, range 5-7). This audit is deliberately skeptical, since earlier first screens ran 1-2 points high.

Working files are in `D:\claude\research_downloads\grand_award\squall_live\`:
- `data_hrrr`, `data_asos`, `data_alerts`, `data_lamp`, `data_isef`, `data_web` (downloads)
- `scripts\hrrr_ranges.py` (stdlib byte-range fetcher)
- `scripts\isef_parse.py` (parses ISEF results)

All tests ran on 2026-11-24 between 05:35 and 05:50 UTC.

## A. Novelty re-check (what changed)

### 1. NWS Burlington `nwsmatthewclay/BTV-SnowSquall` has grown far beyond "phase 1"

This is the biggest change since the last audit.
- Created 2026-09-22. Last push 2026-11-24 05:37Z: it is live and pushing data while this audit ran.
- 18 commits on main since 2026-10-15, and 24 branches.
- The `snow-squall-model-foundation` branch holds 60+ GitHub Actions workflows, including:
  - `national-sqw-inventory` and `national-sqw-radar-pretraining`
  - `snow-squall-live-shadow` and `snow-squall-live-watchdog`
  - `case-heldout-model-gate`
  - `snow-squall-iem-lsr-harvest`
- The code includes `asos_iem.py`, `processing/snsq.py` and `snsq_profile.py` (Banacos SSP from RAP), `acquire_ncei_storm_events.py`, and `label_sqw_warning_object_scans.py`.
- The design is a tracked-radar-object probability at 15-60 min for the BTV CWA only (KCXX/KTYX), with SSP as one predictor among many.
- A GitHub Pages viewer is live (`live.html`). It runs a "calibrated candidate model" in an "isolated research shadow feed", and the operational feed is probability-free. It publishes no skill numbers and says operational release is gated.
- Its own summary lists "larger independent historical populations ... false-alarm, miss, lead-time evaluation" as remaining work.
- Its commit history ("re-arm schedule", "watchdog", "ignore abandoned queued runs", "bound live tracking batches to avoid timeout loops") is direct evidence that a GitHub Actions cron pipeline breaks often.

**Overlap with SquallNet-Live:** both are live, both use SSP as a predictor, both build a "living" dataset, and both verify against SQW/LSR/Storm Events.

**Differences:** SquallNet-Live targets station visibility collapse rather than radar objects, is multi-region rather than one CWA, puts learned SSP ingredient functions inside the model, and has 0-3 h lead.

**Risk:** BTV may present at AMS (January 2027) or NWA with skill numbers before the student's fair.

### 2. National ASOS catalog precedent: Hunter (2022, NWC REU, OU/NSSL mentors)

Hunter used 5-min ASOS at about 398 commercial airports across CONUS to study sudden snow-induced visibility drops, with an objective suddenness definition and threshold sensitivity. Requiring suddenness cut events by 66-90% at 1/4 mi.

So "first national ASOS squall climatology" is false. "First released, multi-winter, 1-min, multi-signal (temperature/gust/pressure), SQW-cross-referenced catalog" is probably still true.

Regional ASOS climatologies also exist:
- Lukinbeal (Montana, 74 events, 2000-20)
- Bender (South Dakota)
- AMS 2020 Northeast work (hourly ASOS)

### 3. Other competitors and products

- **Penn State/NOAA (Tillman/Kulie):** nothing new beyond the 2024 AMS abstracts and the 2026 thesis. No product has launched.
- **SquallCast (sean838432):** pushed 2026-11-06. It is a multi-day GEFS outlook, not a competitor at 0-3 h.
- **GitHub search ("snow squall", pushed after 2026-05):** only BTV and SquallCast.
- **NOAA products:** none found from NWS/MDL/GSL/WPC/SPC for squalls.
  - WPC snowband probability prototype: bands, not squalls.
  - LAMP/GLMP v2.6-2.7: 15-min "High Impact Weather" ceiling/visibility to 6 h. This is the real baseline.
  - HRRR is not retired with RRFSv1 (NWS June 2026 webinar). The RRFSv1 implementation was set for November 3, 2026, and was not verified here.
  - The HRRR sfc file still has no native SNSQ field.
- **Literature:** no ML snow-squall nowcast or ML squall-visibility paper in 2025-26 searches.

### 4. ISEF database, 2014-2026 (form POSTed, all years)

Zero hits for "snow squall", "squall", "whiteout", "blizzard", "ASOS" or "road weather". The keyword search appears to match titles only.

Weather-ML comparators:
- Tyagi 2025, lake-effect QPF (no award)
- Casey 2021, "ML to improve NWP" (EAEV 2nd)
- Nuthakki 2023, HRRR temperature (no award)
- Kotla 2026, Storm-Graph ViT nowcasting
- Agrawal 2024, TC track (4th)

### Novelty score: 5.5 (range 4.5-6.5), moderate confidence. Down from 6.

- The BTV live system and the Hunter catalog precedent take away two of the four "firsts".
- At ISEF itself the topic is still uncrowded, and prospective live verification is rare.
- **What would lower it to 4-5:** a BTV AMS/NWA abstract with skill numbers; MDL adding a squall flag to LAMP HIW; a Penn State/NOAA gridded visibility product.

## B. Live-operation feasibility (measured)

### HRRR on AWS (`noaa-hrrr-bdp-pds`)

Today's cycles t00-t04z were all present.
- f00 posts at cycle + 50-52 min.
- f01 posts at cycle + 52-63 min (t04z f01 took 63 min).
- f03 posts at cycle + 55-66 min.

So an issue at about H+05 can only use cycle H-1. The 0-3 h forecast needs f01-f04 (lead +1 to +4).

The sfc file alone holds what an SSP approximation needs:
- TMP/DPT/U/V at 1000/925/850/700 mb
- 2 m T/RH/DPT/POT, 10 m and 80 m wind, PRES
- VIS, GUST, REFC, CSNOW, PRATE, ceiling, 0-1 km shear

A 42-field byte-range fetch (15 HTTP requests) returned 38.5 MB in 13.4 s from the laptop and produced a valid GRIB file. No prs file is needed.

| Scale | HRRR data |
|---|---|
| Per hourly run (f01-f04) | about 155 MB |
| Per season (Dec-Mar, 2,904 runs) | about 450 GB streamed |

Only station point extracts need storing: under 1 GB per season.

### ASOS in real time

| Source | Measured latency or status |
|---|---|
| aviationweather.gov METAR API (routine + specials) | minutes |
| MADIS public HFMETAR hourly netCDF (`madisPublic1/data/LDAD/hfmetar/netCDF/`) | about 1.2 MB per hour for CONUS; the current-hour file updates during the hour (05Z file stamped 05:32) |
| IEM HFMETAR (5-min) | lagged about 40 min (DLH latest 04:55 at 05:37) |
| IEM 1-min | lagged about 4.5 days (latest 2026-11-19 17:00) |

IEM 1-min is not usable live, but it works for weekly prospective scoring. IEM throttled me after one rapid request ("Too many requests"), so batch the stations and sleep between calls.

### SQW feed

- api.weather.gov `?event=Snow Squall Warning` returned 5 products since November 1: GJT on 11-20 and MSO on 11-22/23.
- The IEM watchwarn CSV (`phenomena=SQ`) agrees.
- The season has already started in the Rockies.

### LAMP

- NOMADS `lmp.YYYYMMDD` posts lavtxt (648 KB) at about cycle + 0-1 min.
- 15-min fltcat (2.9-4.3 MB) posts at about cycle + 2 min, and GLMP GRIB2 at about cycle + 7 min.
- IEM `api/1/mos.json?model=LAV` had the 05Z run at 05:37.
- NOMADS keeps only about 2 days, so the student must archive LAMP themselves (about 0.6 MB per hour, or 2 GB per season).

### Compute

About 2-4 min per run on a GitHub Actions runner: download about 1 min, eccodes decode plus point extraction about 1 min, inference in milliseconds. That is 2,904 runs per season.

GitHub Actions on a public repo has free minutes, but:
- Cron is best-effort, with 5-30+ min delays at the top of the hour and dropped runs.
- Schedules are disabled after 60 days without repo activity.
- Committing an archive bloats the repo, so use releases or a data branch.

### What breaks

- Cron drift and drops (BTV's history proves it).
- HRRR late or missing cycles.
- NOMADS outages; NCEI returned 503 today.
- IEM throttling.
- Laptop sleep.

**Recommendation:** GitHub Actions plus a laptop or Raspberry Pi fallback. Write a hash-stamped forecast log (issue time, inputs' cycle times) to an append-only public repo, which gives timestamp integrity, and run a watchdog.

**Live score: 7/10.** Feasible and cheap. Uptime of 90% or more takes real engineering (2-3 weeks).

## C. Catalog feasibility

### Stations and data volume

- IEM networks in 25 snow-belt states have 1,058 active ASOS/AWOS sites.
- 1-min data exists only for federal ASOS. I estimate 450-550 of those sites; this is unverified because the NCEI 1-min directory returned 503.
- KERI, January 2026, 7 variables (T, Td, wind, gust, vis1_coeff, ptype, pres1): 2.7 MB raw / 0.34 MB gzipped, 41,137 rows (92% complete), served in 4 s.

| Scope | Raw | Gzipped |
|---|---|---|
| One station-winter (Nov-Mar) | about 13.5 MB | about 1.7 MB |
| 500 stations x 5 winters | about 34 GB | about 4 GB |

That is about 12,500 month-requests, or 15-20 h of throttled download. Feasible.

### Label (pre-register it)

Onset rule: 1-min visibility falls from 3 mi or more to 0.5 mi or less within 30 min, with ptype snow, and no snow in the previous 60 min (Hunter-style suddenness). The onset must also meet at least 2 of:
- temperature drop of 1.5°C or more within 30 min
- peak gust of 25 kt or more, or a gust rise of 10 kt or more
- pressure jump of 0.5 hPa or more within 15 min

The visibility must also recover to 2 mi or more within 90 min.

Classes:
- **lake-effect:** a fetch-aligned wind and lake-850 hPa ΔT of 13°C or more
- **synoptic:** visibility of 1 mi or less lasting more than 3 h
- **squall:** everything else

### Expected volume

The prior audit found 280-335 loose events per winter at 28 lake-heavy stations. Nationally (about 500 stations) that suggests about 2,500-5,000 loose collapses, and about 400-1,200 strict squall events per winter on about 40-70 squall days. This is an extrapolation, not a count.

### Validation

- SQW polygon overlap (expect a low share; the prior audit found 5-10% even before strict filtering)
- IEM LSRs
- mPING
- NCEI Storm Events narrative text (there is no squall event type)
- A hand radar-loop review of 100 or more random events. This review is the key test that the label is valid.

**Catalog score: 7/10.** The data is easy; making the label credible is the real work.

## D. Grand Award assessment

### Levers hit

| Lever | Strength | Notes |
|---|---|---|
| Prospective/external validation | strong | rare at ISEF |
| New dataset | moderate | Hunter and BTV precedents |
| Physics inside the model | moderate | about 25% chance it beats a GBM, so it may read as "interpretable but not better" |
| Deployable tool | moderate | BTV already has a live viewer |
| Uncrowded at ISEF | strong | |
| Factor-level win over a named baseline | partial | see below |

Expected factor-level wins:
- vs HRRR VIS: CSI x2 or more is plausible (85-90%).
- vs SSP threshold: x1.5 or more (75-80%).
- vs LAMP: probably at most x1.2, about 40-50% to win at all.
- vs fair SQW: about 50%, on a small sample.

The headline would be "2x HRRR, 1.5x SSP, roughly equal to LAMP". A judge who knows LAMP will press on that last point.

### Schedule to a February-March 2027 regional fair

| Dates | Work |
|---|---|
| Nov 24 - Dec 20 | Catalog download plus labels, train on 2021-25, live pipeline up |
| Dec 20 - Feb 15 | Live season; regional fair shows about 8 weeks with 10-25 national squall days and wide CIs |
| May (ISEF) | Full Dec-Mar season, 25-45 squall days |

This is a lot of scope for one student. Cut the live map to a static page that updates hourly.

### Top risks

1. A quiet or warm winter (SQW counts ranged 252-458 per year).
2. Pipeline downtime of more than 10%.
3. A label judges call "just low visibility".
4. BTV or Penn State publishing first.
5. A LAMP tie.
6. Overextension across four deliverables.

### Probabilities

Base rates: EAEV gives about 2 firsts and 4 seconds from about 85-90 projects, so P(1st or 2nd) is about 7% and P(1st) about 2.2%. Weather-ML in EAEV has topped out at 2nd (2021) and mostly lands 3rd-4th.

With execution (about 50% that all of it lands well):
- **P(1st or 2nd | qualifies) ≈ 12%** (range 7-20%)
- **P(1st | qualifies) ≈ 3.5%** (range 2-6%)

### Biggest raisers

1. An NWS/MDL or university mentor; CTP State College or BUF would be ideal. A formal tie-in or letter from a WFO that uses the output would help, as would contacting BTV to differentiate rather than collide.
2. An arXiv/ESS Open Archive preprint plus an AMS student conference poster (January 2027).
3. The frozen model plus forecast log hash-committed on December 1, before the season.
4. Beating LAMP on squall onset specifically (lead time to first collapse) rather than on all-hour CSI.

## Overall rubric

| Criterion | Score |
|---|---|
| Novelty | 5.5 (4.5-6.5) |
| Significance | 7 |
| ISEF fit | 6.5 (prospective validation adds 0.5) |
| Live feasibility | 7 |
| Catalog feasibility | 7 |
| Execution risk | high, from scope |

**Verdict:** Go, but descope. The core is national catalog + live prospective scoring at ASOS + learned-SSP. The map is secondary. Freeze the model by about December 15.
