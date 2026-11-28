# SquallNet-Live: project roadmap

Prepared 2026-11-24 from two independent audits. This is a planning reference: what to build, in what order, and how to check it. **It is not your ISEF research plan.** ISEF 2026–27 rules forbid using generative AI to write the research plan, abstract, poster or citations. Write those yourself, in your own words, and use this only as background.

Sources this plan rests on:
- `docs/research/audit2_squallnet.md` (second audit: novelty, labels, baselines)
- `docs/research/audit_squallnet_live.md` (live-run and catalog audit, feeds measured 2026-11-24)
- `docs/research/grand_award_patterns.md` (what 1st-place projects have)
- Sample data and scripts from the audits: `D:\claude\research_downloads\audit2_squall\` and `D:\claude\research_downloads\grand_award\squall_live\`

---

## 1. The project in one paragraph

Snow squalls are short bursts of heavy snow and wind that drop visibility from clear to near zero in minutes, often with a flash freeze, and they cause deadly highway pileups (I-81, Pennsylvania, 28 March 2022: about 80 vehicles, 6 dead, before any warning was issued). Only 5–10% of sudden visibility collapses at weather stations happened inside an NWS Snow Squall Warning. SquallNet-Live builds a physics-structured model that predicts, 0–3 hours ahead, the chance that visibility collapses at each ASOS station. It starts from the NWS Snow Squall Parameter (SSP) and turns each ingredient into a learned function that can't violate physics. It runs live through winter 2026–27, and every forecast is logged before the weather happens and scored against HRRR visibility, the SSP, NOAA's LAMP guidance and the NWS warnings actually issued.

## 2. The four deliverables (in priority order)

1. **Squall event catalog:** multi-winter, multi-region, from 1-minute ASOS data, with a label fixed in advance and checked by hand on radar.
2. **Physics-structured nowcast model:** learned SSP ingredients plus a learned trigger, outputting a calibrated probability of collapse within 30/60/120/180 minutes.
3. **Live season:** hourly forecasts from mid-December to March, frozen model, append-only timestamped log, weekly scoring.
4. **Simple public page:** a static map or table regenerated each hour. Lowest priority; cut it first if time runs short.

## 3. Research question (draft direction only; write your own)

Can a physics-structured model with learned Snow Squall Parameter ingredients forecast snow-squall visibility collapse at ASOS stations 0–3 h ahead more skillfully than HRRR visibility, the SSP and LAMP, both on a held-out past winter and in live forecasts issued before the events?

## 4. Data sources (verified by the audits unless marked)

| Need | Source | Notes |
|---|---|---|
| 1-minute ASOS (labels, training targets) | Iowa Environmental Mesonet (IEM) 1-minute ASOS request service | Visibility is an extinction coefficient (`vis1_coeff`); convert to miles. About 2.7 MB per station-month raw; 500 stations × 5 winters ≈ 34 GB raw, 4 GB gzipped. IEM throttles fast requests: one request at a time, sleep between calls. Lags about 4.5 days, so it is for scoring, not live inputs. |
| 5-minute ASOS / METARs | IEM HFMETAR and ASOS services; aviationweather.gov METAR API (live, minutes); MADIS public HFMETAR hourly netCDF (live) | Live inputs come from aviationweather.gov or MADIS. |
| HRRR forecasts | AWS public bucket `noaa-hrrr-bdp-pds` (`hrrr.YYYYMMDD/conus/hrrr.tHHz.wrfsfcfFF.grib2` plus `.idx`) | Fetch only needed fields by byte range using the `.idx` file. The sfc file has every SSP ingredient (T/Td/wind at 1000/925/850/700 mb, 2 m and 10 m fields, VIS, GUST, REFC, CSNOW, PRATE). 42 fields ≈ 38.5 MB per forecast hour. f01 posts about 52–63 min after the cycle. Decoding needs eccodes/cfgrib (or Herbie); use Colab or a D: venv. HRRR version 4 has been operational since December 2020 (check the exact date), so the 2021–26 training and test winters come from one model version. Check NWS service-change notices for any HRRR change or retirement during the 2026–27 season (RRFS); the audit found HRRR continuing but did not verify the RRFS schedule. |
| NWS Snow Squall Warnings | IEM watch/warning archive (phenomenon SQ) for history; api.weather.gov alerts (`event=Snow Squall Warning`) live | 252–458 warnings per winter nationally (2021–26). |
| LAMP baseline | IEM MOS archive/API (`model=LAV`) for history; NOMADS `lmp.YYYYMMDD` live | NOMADS keeps about 2 days, so archive LAMP yourself during the season (about 2 GB). Check how far back IEM's LAV archive goes (UNVERIFIED). If it doesn't cover the training and held-out winters, compare against LAMP in the live season only, and say so. |
| Validation of labels | IEM Local Storm Reports; NCEI Storm Events (narratives); mPING; archived radar composites for the hand review | Storm Events has no "snow squall" event type; use narratives. |

All data goes on D: (`D:\Connor's_Drive\squallnet-live\data\...`). Nothing on C:.

Stage 0–1 details to look up in the official docs before relying on them:
- **v1 region:** the Great Lakes + Northeast states NY, PA, OH, MI, NJ, VT, NH, ME, MA, CT, RI, WI, IN and IL. WI, IN and IL were added 2026-11-26 after G1 round 2 (`results/g1_report.md`): the fast-fall label rule needs more stations to keep ≥ 200 strict events.
- **Winter:** November 1 to March 31. "2020–21" means 2020-11-01 to 2021-03-31. HRRR version 4 started in early December 2020, so HRRR-based features for 2020–21 begin then (check the exact date); the catalog itself can include November 2020.
- **Station list for the v1 region:** IEM lists ASOS stations by state network (e.g., NY_ASOS, PA_ASOS, OH_ASOS, MI_ASOS); keep federal ASOS sites that return 1-minute data from IEM's 1-minute service. The audit estimated 450–550 such sites nationally but couldn't verify, because the NCEI 1-minute directory was down.
- **Precipitation type:** the audit's 1-minute sample (KERI, January 2026) included a precipitation-type field alongside temperature, dewpoint, wind, gust, visibility coefficient and pressure. Confirm the field name and codes in IEM's documentation.
- **Radar for the hand checks:** use an archived radar composite (IEM keeps historical NEXRAD composites). Look up the current archive and its time resolution before starting the checks.
- **Regional fair date:** record it in `notebook.md`.

## 5. Labels (pre-register before training)

> The exact frozen definition is in `docs/label_freeze.md` (label `final-df7aa4e7ceb3`); where this planning text differs, the freeze record and the code are authoritative. For example, the frozen synoptic class is visibility ≤ 1 mi for more than **60 min** (not 3 h), and the gust signal needs a gust ≥ 25 kt **and** a rise ≥ 10 kt.

Write this definition in `notebook.md`, commit it to git, and record the commit hash before you look at any model results.

- **Onset:** 1-minute visibility falls from ≥3 mi to ≤0.5 mi within 30 min, precipitation type is snow, and no snow in the prior 60 min (sudden onset).
- **Plus at least 2 of:** temperature drop ≥1.5 °C within 30 min; peak gust ≥25 kt or a gust rise ≥10 kt; pressure jump ≥0.5 hPa within 15 min.
- **Recovery:** visibility back to ≥2 mi within 90 min.
- **Separate classes (not squalls):**
  - *Synoptic:* visibility ≤1 mi lasting more than 3 h.
  - *Lake-effect, provisional (Stage 1, station data only):* the station is within about 50 km downwind of a Great Lake and the wind during the event blows from that station's lake sector. Keep a per-station sector table in `data/processed/`.
  - *Lake-effect, final (Stage 2, before any model output):* add a lake-to-850 hPa temperature difference of 13 °C or more, using HRRR 850 hPa temperature and a lake surface temperature analysis such as NOAA GLERL's GLSEA (check access).
    - **Added 2026-11-27 after G1 round 4:** also extend the lake zone well beyond 50 km downwind. The round-4 lake-band false alarms were:
      - PEO, PBG and GSH: stations with no lake sector;
      - FZY (twice): has a sector, but the wind fractions were 0.26 and 0.45, under the 0.5 cut;
      - APN: has a Lake Huron sector, but the band came from Lake Michigan.
      - So the sector reach and the wind cut both matter.
      - 3 of these 6 events are from the G2-check winter (disclosed in `results/g1_report.md`).
    - Its effect on the judged events is in-sample. Report results with and without it.
    - **Chosen 2026-11-27 (Stage 2):** 100 km reach, wind cut 0.3 (was 50 km, 0.5), by the rule in `results/stage2_lake_zone.md`. Label `a6444211365bb0e8`, 225 strict events. Most judged events the longer zone removes were real squalls, so the ΔT test below matters.
    - **Lake surface temperature source changed 2026-11-27:** GLSEA's server (`apps.glerl.noaa.gov`, also behind GLERL's ERDDAP) refused every connection. The rule uses HRRR's own lake surface instead: f01 `TMP:surface` at the usable cycle, averaged over a 20 km lattice inside each lake (`lake_points.csv`). Ice (`ICEC` ≥ 0.5) counts as 0 °C; water points with `LAND` = 1 (an unknown model state, not ice) are left out (`results/stage2_lake_final.md`). HRRRv4 is described as taking its Great Lakes temperatures and ice from GLERL's FVCOM lake model (UNVERIFIED for the operational runs). The same source is used for every winter (`lake-temps-hrrr`). If GLSEA comes back, compare the two on the same days before choosing.
- **Strict event:** meets the onset, 2-of-3 and recovery rules, and is in neither the synoptic nor the lake-effect class. Gate G1 counts strict events, using the provisional lake-effect rule.
- **Weak-supervision option (the advanced version):** treat each rule (visibility, temperature, gust, pressure, SQW overlap, storm report) as a separate labeling function and fit a small label model that learns how much to trust each one (Snorkel-style). Compare it with the hand-written rule.
- **Hand check:** review randomly chosen events from the 2020–21 to 2024–25 winters on radar loops and record precision: 50 for Gate G1, then 100+ in total before the write-up. This is what makes the label credible to judges. Don't draw hand-check events from the held-out 2025–26 winter.
- **When the label is fixed:** you may revise the label during the Stage 1 hand checks and when the final lake-effect rule is added at the start of Stage 2. Before any model output exists, write the final definition in `notebook.md`, commit it yourself and record the hash. After that, any change needs a dated notebook entry with the reason, and results are reported for both versions.

Expected volume (extrapolated, not counted): about 400–1,200 strict squall events per winter nationally on 40–70 squall days. The earlier 28-station count found 280–335 loose collapses per winter, dominated by lake-shore stations (ERI, BUF, JHW, ROC).

## 6. The model

- **Base structure:** SSP-like product of ingredients (low-level instability, low-level moisture, wind), each replaced by a small neural network.
  - Constrain each ingredient curve to be monotonic where physics says so (more instability can't lower risk), using monotone networks or penalty terms.
  - Additive/product structure (neural additive model style) so every learned curve can be plotted and checked against meteorology.
- **Trigger term:** a learned function of recent changes (pressure tendency, wind shift, temperature drop, upstream station observations) that detects the arriving front.
- **Output:** a hazard rate over 0–3 h, giving P(collapse within 30/60/120/180 min).
- **Rare events:** squalls are about 1% of station-hours. Use class weights or focal loss and evaluate on event days.
- **Calibration:** isotonic or Platt scaling on a validation winter.
- **Unconstrained comparison:** a gradient-boosting model (e.g., LightGBM) on the same inputs. The physics model beats it only about 25% of the time; if it ties, the finding is "explainable at little cost in accuracy."
- **Optional extensions (only after the core works):** conformal prediction intervals; a graph neural network over the station network so upwind stations pass information downwind.

## 7. Evaluation

- **Data splits:** train on 2020–21 to 2022–23; calibrate on 2023–24; check Gate G2 on 2024–25; hold out 2025–26. Keeping calibration and the G2 check on different winters avoids grading the model on the winter it was calibrated on.
- **Held-out past winter:** 2025–26. It may be downloaded and labeled with the frozen label definition, but it is never used for hand checks, label tuning, training, calibration or model choices, and it is scored once, at the end.
- **Held-out regions:** e.g., train on Great Lakes + Northeast, test on Plains or Rockies.
- **Live season:** 2026–27, forecasts logged before the weather.
- **Baselines:** HRRR visibility; SSP threshold; LAMP; persistence; NWS SQW compared only on SQW-eligible events (non-lake, transient, sub-freezing) at a matched false-alarm rate.
- **Metrics:** POD, FAR, CSI; lead time to squall onset; Brier score and reliability diagrams.
- **High-confidence subset (pre-registered 2026-11-27, before any model output; `results/g1_report.md`, round 4):**
  - Every headline comparison is also scored on the strict events with a fall time (`onset − drop_start`) of 10 minutes or less.
  - **Hand-checked precision:** 0.89 over all rounds, mostly in-sample. The fresh evidence is only 6/6 in round 4. The full label's estimate is 0.74–0.84, with a plausible range of 0.62–0.88.
  - **When it was chosen:** after the round-4 verdicts, but before any model output.
  - **Scoring (`dataset.subset_targets`):** at horizon h, an issue time is positive if a fast-fall strict onset falls in (issue, issue + h]. It is masked if only a slower-fall strict onset does: a masked time counts as neither a hit, a miss nor a false alarm. The in-event and data-outage masks still apply.
  - Report both the full-label and the subset results. The rule uses only catalog columns, so it applies unchanged to the G2 check, the holdout and the live season.
- **Statistics:** bootstrap confidence intervals resampled by event day; Diebold–Mariano test for paired comparisons.
- **Method revisions pre-registered 2026-11-27, before any model output** (audit, `results/stage2_audit_20261127.md`; AI-assisted, see `ai_log.md`):
  - **Thresholds:** max-CSI thresholds are searched exactly over every distinct score. The 200-quantile grid stopped at the 99.99th percentile, where rare-event optima lie.
  - **HRRR visibility baseline:** scored at the grid point and as the minimum within 10 and 25 km. G2 must beat all three.
  - **Calibration:** Platt (logistic), not isotonic. It is strictly increasing, so it keeps the ranking used for CSI, and with about 47 calibration events it has 2 parameters per horizon.
  - **Model:** the trigger has one output per horizon segment, so it can shift risk between horizons, not only scale it. Ingredients are taken at the HRRR hour valid nearest issue + 60 min.
  - **METARs:** reports in the 10 minutes before the issue time are not used, in training or live.
  - **Lead time:** reported for every method, each at its own 180-min threshold chosen by max CSI on 2023–24, with day-bootstrap intervals.
  - **NWS comparison:** both sides use the same eligible onsets. The model's false-alarm rate is counted per alert object (a run of consecutive alerting hours at a station) and matched to the NWS per-warning rate.
  - **High-confidence subset:** scored in the same run as the full label.
  - **Live bootstrap:** one stratum (strata taken from outcomes made intervals too narrow).
- **Ablations:** remove learned ingredients, trigger, monotonic constraints, upstream inputs.
- **Expected results (audit estimates):** CSI ≥2× HRRR visibility (85–90% chance); ≥1.5× SSP (75–80%); about a tie with LAMP (40–50% to beat it). If LAMP ties, lead with lead time to onset and interpretability.

## 8. Live system

- **Where it runs:** GitHub Actions on a public repo (free minutes), with the laptop as fallback. Runs take about 2–4 min each.
- **Each hourly run:** fetch the newest available HRRR cycle (f01–f04), latest METARs, LAMP; build features; run the frozen model; append forecasts with issue time and input cycle times to an append-only log. Each run also archives that hour's LAMP guidance and any active Snow Squall Warnings, because NOMADS keeps LAMP for only about 2 days and Actions runners are temporary. Store the log and both archives together on a data branch or in releases, not in `data/raw/`.
- **Integrity:** freeze the model before the season, record its file hash in `notebook.md` and in a git tag, and never change it during the season. This is effectively pre-registration. If you build a better model mid-season, score it separately as a retrospective result; it does not replace the live record.
- **Reliability:** GitHub cron is best-effort (delays and dropped runs), and schedules switch off after 60 days without repo activity. Add a watchdog that checks the last log time and re-runs; keep the laptop job ready.
- **Scoring:** weekly, when IEM 1-minute data for that week arrives (about 4.5-day lag).

## 9. Timeline and gates

Record your regional fair date in `notebook.md`.

Gates control real-data runs, not coding. Code for a later stage can be written and tested on made-up inputs at any time; running it on real data waits for the earlier gate.

**Critical path.** The live season is the strongest evidence, so everything before December 15 serves one goal: a frozen model v1 running live. Model v1 covers one region (Great Lakes + Northeast, roughly 60–100 federal ASOS stations). The national catalog, other regions and the held-out evaluation keep growing during the season, because they don't change the frozen model.

**Freeze dates.** Target December 15, 2026. The latest acceptable freeze is January 5, 2027, which still leaves about 12 live weeks before the end of March. After that, decide between a shorter live season and dropping it.

| Dates | Stage | Gate (must pass to continue) | Fallback |
|---|---|---|---|
| Nov 24 – Nov 30 | **0. Setup and paperwork.** Ask your fair's SRC chair whether downloading data and running live forecasts count as experimentation. Write your research plan; get Forms 1, 1A, 1B signed. Set up the repo, D: venv, `notebook.md`, `ai_log.md`. Write and send emails to a possible mentor (NWS State College or Buffalo, or MDL) and to NWS Burlington (to differentiate the projects). | **G0:** forms approved (or SRC confirms data work can start); repo and venv working. | If approval takes longer, keep reading and building code on made-up data; move the freeze toward January 5. |
| Nov 30 – Dec 8 | **1. Catalog (v1 region first).** Station list for Great Lakes + Northeast federal ASOS with 1-min data, throttled download, label code, pre-registered label, first 50 hand checks. Extend to the national snow belt during the season. | **G1:** at least 40 of the first 50 hand-checked events are true squalls (80% precision), and ≥200 strict events in the v1 region's 2020–21 to 2024–25 winters. | Tighten the label; restrict further (e.g., lake-shore and PA stations). |
| Dec 1 – Dec 12 | **2. Training data and baselines.** HRRR point extraction for training winters (Colab), SSP, HRRR VIS, LAMP history. First learned-SSP model. | **G2:** model beats SSP and HRRR VIS on the 2024–25 validation winter. | Fewer regions; drop upstream inputs. |
| Dec 8 – Dec 15 | **3. Live pipeline.** GitHub Actions job, watchdog, append-only log, 3-day dry run. Freeze and hash the model. | **G3:** ≥95% of dry-run hours logged on time. | Run from the laptop with a scheduled task. |
| Dec 15 – Mar 31 | **4. Live season.** Weekly scoring. Meanwhile: held-out 2025–26 evaluation (once), ablations, interpretability plots, optional weak-supervision labels. | Uptime ≥90%. | Report downtime honestly; score only logged hours. |
| Mid-Jan – fair | **5. Write-up.** You write the abstract, poster and paper; Claude gives feedback only. Mock interviews. | Results table with confidence intervals. | — |
| After fair – May | Full-season results for ISEF; optional preprint and AMS/AGU abstract. | — | — |

## 10. Risks and responses

| Risk | Response |
|---|---|
| NWS Burlington or Penn State/NOAA publishes squall skill numbers first | Contact Burlington early; emphasize station visibility, multi-region, learned ingredients, 0–3 h, live public log. |
| LAMP ties the model | Lead with lead time to onset and interpretable ingredient curves. |
| Quiet or warm winter | Pool regions nationally; the held-out past winter still stands. |
| Pipeline downtime | Watchdog, laptop fallback, honest uptime reporting. |
| Judges call the label "just low visibility" | Pre-registered multi-signal label plus the 100-event radar check. |
| Too much scope | Cut in this order: public page, graph network, conformal intervals, weak-supervision label model, extra regions. |
| ISEF timing rules | Nothing that counts as experimentation before forms are approved. |
| HRRR changes or is retired mid-season (RRFS) | Watch NWS service-change notices; if inputs change, log the date, keep scoring, and report the change. |
| Freeze slips past December 15 | Latest acceptable freeze January 5; shrink v1 to fewer stations rather than delay further. |

## 11. What would raise the odds most

1. A mentor at an NWS office or MDL, ideally with a letter saying they looked at or used the output.
2. Differentiating from NWS Burlington rather than colliding.
3. A frozen, hashed model before the season, so the live results can't be questioned.
4. A preprint and a student poster (check AMS/AGU deadlines; AMS 2027's has probably passed).
5. Many mock interviews.

Honest odds (audit estimate, judgment not sourced): if you qualify for ISEF and deliver the core, about 12% for 1st or 2nd (range 7–20%) and about 3.5% for 1st.

## 12. Reading list

- Banacos et al. 2014, the Snow Squall Parameter (Weather and Forecasting).
- Tillman 2026 MS thesis, UW-Madison AOS Journal vol. 48 (GOES and radar in PA squalls; future work calls for an ML nowcast).
- Colbert, AMS 2020 (squall days and crash statistics in Pennsylvania).
- Hunter 2022, NWC REU paper (national ASOS sudden-visibility-drop study, the catalog precedent).
- MDL LAMP / GLMP documentation (the baseline you must understand well).
- Ratner et al., Snorkel / data programming (weak supervision).
- Agarwal et al. 2021, Neural Additive Models.
- NWS Burlington repo `nwsmatthewclay/BTV-SnowSquall` (read it to know how your project differs).

## 13. Facts checked against official docs (2026-11-25, AI-assisted lookup, see ai_log.md)

Read the sources yourself before citing any of these.

- **1-minute visibility:** the NCEI DSI-6405 documentation gives `vis1_coeff` only as an "extinction coefficient", with a day/night flag (`vis1_nd`, D/N), and no units or formula. The ASOS User's Guide (section 4.2) says the day and night equations differ (for the same coefficient, day gives 1/2 to 1/3 of the night value). It also says reported visibility is a 10-minute harmonic mean, rounded down to a reportable value. The constants are not published, so the code **fits** V = a/coeff^b per day/night against METAR on one station-month of real data (`vis-calibrate`). The label won't run until that calibration exists.
- **1-minute precip type (`ptype`):** officially only NP, R and S, with -/+ for intensity (DSI-6406). P, P? and ?0 to ?3 appear in the data but aren't documented (UNVERIFIED). The code treats them as unknown precip, not snow, and records `prior_unknown_precip` per event for the hand checks.
- **Other 1-minute fields:** `pres1` is station pressure in inHg; `gust_sknt` is the max 5-second wind in knots; `sknt`/`drct` are 2-minute averages; `tmpf`/`dwpf` are whole °F. Whole-°F temperatures mean the 1.5 °C drop rule really needs a 3 °F drop.
- **IEM services:** 1-minute data comes from `cgi-bin/request/asos1min.py` (3-letter station IDs, `sts`/`ets` ISO UTC, `sample=1min`). The list of stations with 1-minute data is network `ASOS1MIN` (`geojson/network.py?network=ASOS1MIN`). No rate limit is documented; stay throttled anyway. Snow Squall Warnings come from `cgi-bin/request/gis/watchwarn.py` (`phenomena=SQ`, `significance=W`, `limit1=1` for polygons; CSV has no geometry, so use the shapefile or `api/1/vtec/sbw_interval.geojson`).
- **LAMP at IEM:** the LAV archive starts 12 Jul 2020 but keeps **only the 00/06/12/18Z runs**, not hourly LAMP. A fair 0–3 h comparison on past winters needs hourly LAMP from somewhere else (UNVERIFIED). Otherwise compare against hourly LAMP only in the live season, which we archive ourselves, and say so.
- **SSP source:** Banacos, Loconto & DeVoir 2014, *NWA Journal of Operational Meteorology* 2(12), 130–151 (not *Weather and Forecasting*). SSP = ((mean RH sfc–2 km − 60%)/15%) × ((4 K − (θe(2 km) − θe(sfc)))/4 K) × (mean wind sfc–2 km / 9 m s⁻¹). It is set to 0 if either of the first two factors is negative, or if the 2 m wet-bulb temperature is above 1 °C.
- **HRRR:** version 4 became operational with the 12 UTC run of December 2, 2020 (SCN 20-46). RRFS went operational on or about November 3, 2026 and replaces NAM/HREF/SREF/HiresW, but **HRRR is not retired**. HRRR stays a valid baseline for 2026–27, though there's no post-implementation notice yet (UNVERIFIED).
- **More checks (2026-11-25, second lookup):**
  - **METAR history:** IEM `asos.py` uses `report_type` 3 = routine and 4 = SPECI (1 = 5-minute HFMETAR, excluded), and allows 1 request per second per IP.
  - **Radar for the hand checks:** the IEM N0Q composite archive goes back to 13 Nov 2010 at 5-minute spacing. The hand-check tool links to RadMap (radar, counties and warning polygons in a box around the station).
  - **Hourly LAMP:** NOMADS bulletins are `lmp.tHH30z.lavtxt.ascii`, kept about 2 days. VIS categories: 1 = <1/2 mi, 2 = 1/2 to <1, 3 = 1 to <2, 4 = 2 to <3, 5 = 3–5, 6 = 6, 7 = >6. LAMP v2.7 used station-specific visibility thresholds from 16 Sep to 9 Oct 2025, then went back to national thresholds.
  - **Live METARs:** aviationweather.gov returns at most 400 reports per call, so the live job asks for 40 stations at a time.
  - **GLSEA:** the daily lake-average files are whitespace text (year, day of year, then six lakes, °C). The yearly files switch to GLSEA3 in 2023. Use one product for every winter.
  - **GitHub Actions:** the 60-day "no activity" disable probably ignores data-branch pushes. That's why the keepalive workflow exists and weekly results get committed to main.
- **Live feeds:** api.weather.gov alerts (`/alerts/active?event=Snow Squall Warning`, or `code=SQW`) require a User-Agent. aviationweather.gov's METAR API allows 100 requests per minute; JSON gives `visib` in miles (may be "10+") and `altim` in hPa. The docs disagree on `/api/data/metar` vs `/api/site/metar`, so test which one works before relying on it.
