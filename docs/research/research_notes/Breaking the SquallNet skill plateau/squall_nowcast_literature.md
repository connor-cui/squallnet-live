# Nowcasting snow squalls, lake-effect bands and narrow winter convective bands at 0–3 h, and the limits on point-scale skill

Compiled 2026-12-10 for SquallNet-Live (research notes, AI-assisted; Claude). Sources were read in full where a PDF text layer could be extracted (marked "read in full"); the rest come from search-result summaries and are marked "(snippet only)". Nothing here comes from project data.

Project context these notes are written against: about 200 ASOS stations in the Great Lakes/Northeast; label = visibility collapse (squall onset) within 30/60/120/180 min; event rate about 7e-5 per station-hour at 60 min; about 200 onsets in 5 winters; out-of-sample AP at 60 min about 0.04–0.10; SSP alone about 0.005–0.02; HRRR visibility about 0.0002; no observed radar input.

---

## Q1. What do the Snow Squall Parameter papers and the Snow Squall Warning (SQW) literature report about skill and lead time, and how are SQWs actually issued?

### Takeaway
The SSP was built and verified as an *environment* diagnostic. Its inputs were NARR at 3-hourly, about 32 km resolution, and it was scored against a 36-event climatology. Its reported false-alarm ratio is 0.4–0.5 even at that coarse scale, and nobody has verified it as a point- and time-specific predictor. SQWs are radar- or satellite-detected, polygon-based, *observation-driven* warnings. The NWS states their lead time as about 20–30+ min ("an hour or less"). I found no published national POD/FAR/lead-time verification of SQWs.

### Cited Findings
**Banacos, Loconto & DeVoir (2014), "Snow squalls: Forecasting and hazard mitigation," *J. Operational Meteor.* 2(12), 130–151, doi:10.15191/nwajom.2014.0212** (NWA JOM, *not* Weather and Forecasting; read in full) — [PDF via NWS BTV](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- Climatology: 10 cool seasons at 3 ASOS sites (KBTV, KMPV, KMSS); a squall was defined as visibility ≤0.8 km (0.5 mi) with upper troughs and cold fronts. They found 36 squalls, 21 of them at KBTV. Median heavy (moderate) snow duration was 17 (26) min, and median accumulation at KBTV was 2.5 cm.
- Duration at a point: continuous heavy snow (vis ≤0.4 km) lasted 14–23 min for the middle 50% of events (max 47 min). Visibility ≤0.8 km lasted 15–38 min (IQR).
- Diurnal cycle: 69% of events occurred 1300–2300 UTC. The authors note that ASOS reports *higher* visibility at night for the same snowfall intensity, because the extinction coefficient is computed differently (citing Rasmussen et al. 1999). This instrument effect may have cut the number of night events that met the criterion.
- Environment: every event was on the cyclonic-shear side of an upper jet streak. Median CAPE was <50 J/kg, with high 0–2 km RH, frontogenesis and strong isallobaric couplets. "The presence of CAPE was the best discriminator between the snow squall cases and the control."
- SSP formula: the product of three normalized factors (0–2 km mean RH, 0–2 km θe lapse, 0–2 km mean wind). Each factor is scaled so that the 25th–50th percentile of the event distribution equals 1. The SSP is zeroed where 2 m wet-bulb >1 °C or either of the first two factors is negative. Lift is *not* in the SSP; it is assessed separately (isallobaric couplets, frontogenesis).
- SSP skill, computed from NARR, 36 events vs a 2005–06 control winter: median SSP was 1.0 for events and 0 for the control. "Nearly all events are captured at a value of 0.1," and POD falls as the threshold rises. **FAR is 0.4–0.5 at SSP <1.0** for the 0.8 km visibility criterion and drops to **0.1–0.25** if the verification threshold is relaxed to 4.8 km (3 mi). The authors read this as many false alarms being "near misses." "High FARs are a general problem with these types of multivariable parameters." They recommend the SSP "as a first step" before deeper diagnosis.
- Footnote: SSP values generally run higher with higher-resolution input (because convective-scale processes are better resolved). This means SSP thresholds are not portable between NARR and HRRR.
- On lead time: short-fused warnings "may not be particularly beneficial unless the lead time exceeds that typically associated with other types of convective warnings." The authors argue for longer-lead decision support (IDSS) such as road pretreatment.
- Physical note: the isallobaric-wind convergence is "an indicator of linear organization and substantial downwind propagation (faster forward motion)". Temperature falls and pressure jumps follow in the next 1–2 h.

**Banacos et al. (2018), "R2O: Development of NWS Snow Squall Warnings," AMS 9th Conf. on Transition of Research to Operations, extended abstract** (read in full) — [PDF](https://www.weather.gov/media/btv/research/AMS%20R2O%20Conf._Snow%20SquallExtendedAbstract.pdf)
- Official issuance criterion (quoted): "WFOs should issue SQWs when there is radar or satellite indication and/or reliable reports of snow squalls meeting or exceeding: Visibility 1/4SM or less, sub-freezing ambient road temperatures or plunging temperatures along and behind an arctic front sufficient to produce flash freezes, gusty winds and blowing snow."
- SQW is the roughly 1-h tier of a "Ready-Set-Go" scheme. Hours-to-days lead time is handled by AFD, HWO, SPS and briefings.
- Six WFOs ran an operational demonstration in 2017–18, and the program went national in winter 2018–19.
- "Verification of snow squall warnings presents several challenges owing to gaps in observations and non-meteorological factors influencing impact; further attention to verification will be needed."
- Before 2014, research on non-lake-effect squalls was limited to WINDEX (Lundstedt 1993, NWS ER Tech. Attach. 93-11A) and a handful of case studies.
- Conceptual model: squalls behave as a QLCS / low-CAPE, high-shear mesoscale convective system, by analogy to low-dewpoint derechos.

**Lee & Arnold, NWS Detroit/Pontiac, "Snow Squall Warnings: An Overview"** (TIM workshop slides, about 2018–19; read in full) — [PDF](https://www.itsmichigan.org/resources/upload/514/NWS%20TIM%20workshop%20LEE%20Snow%20Squall.pdf)
- Warnings are valid "for up to 60 minutes" over 1–3 county areas. "Lead time will generally be 20 to 30 minutes or longer." They are "Issued by WarnGen in a Polygon Format… Similar in format to Severe Thunderstorm Warnings," i.e. a storm-motion-projected polygon.
- **SQWs are "Not issued if a Winter Storm Warning is in effect"** but may be issued under a Winter Weather Advisory. DTX leans toward an SPS between 11 pm and 5 am.

**Klein (NWS Binghamton), "Lessons Learned from the First Two Years of NWS Snow Squall Warnings," NROW XXI (Nov 2020) abstract** (read in full) — [Book of abstracts](https://www.weather.gov/media/aly/NROW/Bookofabstracts_NROW_XXI.pdf)
- 437 SQWs had been issued nationwide by October 2020. Two-thirds (293) were in the Northeast and northern Mid-Atlantic, and NY had 126 (29%). WFO BGM issued the most (52).
- **"A higher frequency of SQWs issued along interstates and in close proximity to WSR-88D radars… a relative minimum in SQWs in areas of poor radar coverage (e.g., where the beam overshoots these shallow convective squalls farther away from the radar or where beam blockage is an issue)."**
- In the Northeast, SQW frequency peaks at 2–6 pm. Squalls produce "a brief burst (lasting 15-30 minutes in most cases)."

**O'Brien (NWS Mount Holly), "The January 30, 2019 Northeast US Snow Squall Event: An Operational Perspective"** (poster; read in full) — [PDF](https://www.weather.gov/media/phi/Meetings/The%20January%2030,%202019%20Northeast%20US%20Snow%20Squall%20Event%20An%20Operational%20Perspective.pdf)
- The SQW was "still issued with 30+ minute lead time for Philly/suburbs," with downstream warnings based on the upstream squall.
- Squall potential was mentioned 4 days ahead. The event was "well handled by global and hi-res models, likely due in part to strong forcing."

**Other items**
- An NWS PNS describes SQWs as typically issued with "an hour or less" lead time — [NWS product](https://forecast.weather.gov/product.php?site=NWS&amp=&product=PNS&amp=&issuedby=OKX) (snippet only; the product page rotates).
- The Iowa Environmental Mesonet "Cow" storm-based warning verification tool can verify SQWs (POD, FAR, lead time), with LSR-based verification available from about Oct 2023 — [IEM Cow](https://mesonet2.agron.iastate.edu/cow/) (snippet only; I did not open the tool).
- Since 2023–24, only "Significant" SQWs trigger Wireless Emergency Alerts — [NWS Lincoln/DMX winter safety](https://www.weather.gov/dmx/wintersafety) (snippet only).
- A CSTAR study (Capella et al., AMS 2021 / Mountain Met 2020) reports that the SSP works for convectively driven squalls but "struggles with squalls not driven by convection." It suggests adding dynamic-instability terms and notes that the SSP can be computed from HRRR — [AMS 2021 PDF](https://www.ametsoc.org/2021/assets/File/Capella_CSTAR_SNSQ%20.pdf); [Mountain Met handout](https://ams.confex.com/ams/19Mountain/webprogram/Handout/Paper376325/20200706_Capella_MtnMet.pdf) (snippet only; file too large to fetch, so no numbers verified).

### Inferences
- The SSP's design target is "is this a squall-favourable environment within roughly 3 h and 32 km," not "will station X drop below 1/2 mi in the next 60 min." A FAR of 0.4–0.5 at the environment level implies a very low per-station-hour precision. SquallNet's measured SSP-only AP of about 0.005–0.02 is consistent with this. It does not suggest a bug.
- SQWs are fundamentally radar/satellite *extrapolation* products, and forecasters advertise about 20–30+ min lead. So the operational state of the art for minutes-scale timing is observation-driven, and nothing operational claims useful point timing at 60–180 min.
- The comparison with SQWs has two caveats. SQWs are suppressed under Winter Storm Warnings, and they are spatially biased toward radar-covered areas and interstates. SquallNet's onsets under a Winter Storm Warning or in radar gaps cannot be "missed" by SQWs in a fair sense. This supports the existing "warning-eligible events only" rule.
- SSP thresholds tuned on NARR should not be reused on HRRR (Banacos footnote). Any SSP baseline in SquallNet should be thresholded or calibrated on the HRRR-derived values.

### Gaps
- I found no peer-reviewed national SQW verification with POD, FAR, CSI or mean lead time. The IEM Cow tool could produce one, but that would be a new computation, not a literature number.
- The Lundstedt (1993) WINDEX ER Tech. Attach. 93-11A and DeVoir (2004/2008) papers were not retrieved, so their skill numbers (if any) are unverified.
- I could not open the Capella CSTAR SSP evaluation numbers (file >10 MB).
- I did not find "NWS State College SQW verification" as a standalone study.

---

## Q2. Is point squall onset mainly a radar-trackable advection problem in the first 60–90 min? Typical band speed, width, lifetime?

### Takeaway
Yes for frontal/arctic-front squall lines. They are linear, fast-moving systems (about 35–55 mph, roughly 30–50 kt) that are visible on radar or satellite well upstream, and forecasters warn downstream areas by projecting polygon motion. At 40–50 kt, a 60–90 min lead corresponds to roughly 75–140 km upstream. The big caveat is that squalls are shallow (tops about 2–3 km). Radar overshoots them at range, and documented "radar dropouts" have lasted up to about 90 min. Lake-effect bands are a different case: they are quasi-stationary and fetch-controlled, so onset at a point depends on small shifts in wind direction more than on advection.

### Cited Findings
- **Speed:** the 7 Oct 2020 shallow-topped QLCS that organized over Lake Ontario "moved eastward at 40-50 kt" — [NROW XXI abstracts](https://www.weather.gov/media/aly/NROW/Bookofabstracts_NROW_XXI.pdf). That was a severe-wind QLCS, not a snow squall, but it is the same shallow-convection regime.
- **Speed (snow squalls):** SQW texts and news reports cite squalls moving at 35–55 mph in PA, e.g. 55 mph on I-80 near Brookville and 35–50 mph in eastern PA — [WTAE](https://www.wtae.com/article/pennsylvania-snow-squall-warning-february-6/70273249); [AccuWeather I-81](https://www.accuweather.com/en/winter-weather/pileup-shuts-down-interstate-81-pennsylvania-snow-squall/1163901) (snippet only; media, not peer-reviewed).
- **Propagation mechanism:** isallobaric-wind convergence drives "substantial downwind propagation (faster forward motion)," while non-linearly forced cases form cellular convection instead — [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf).
- **Point lifetime:** visibility ≤0.5 mi lasts 15–38 min (IQR) and heavy snow 14–23 min (IQR) — [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf). Burst durations are "15-30 minutes in most cases" — [Klein, NROW XXI](https://www.weather.gov/media/aly/NROW/Bookofabstracts_NROW_XXI.pdf). Snow squalls in general last "less than 30 minutes at any point along its path but the motion of the line can cover large distances" — [Wikipedia: Snow squall](https://en.wikipedia.org/wiki/Snow_squall) (tertiary).
- **System lifetime:** the 30 Jan 2019 squalls were "intense, long lived" and crossed PA into the Philadelphia area, so SQWs could be issued downstream with 30+ min lead — [O'Brien poster](https://www.weather.gov/media/phi/Meetings/The%20January%2030,%202019%20Northeast%20US%20Snow%20Squall%20Event%20An%20Operational%20Perspective.pdf).
- **Radar appearance:** a "'Classic' snow squall appearance on radar: Sharp, narrow line of higher reflectivity with short burst of heavy snow" — [O'Brien poster](https://www.weather.gov/media/phi/Meetings/The%20January%2030,%202019%20Northeast%20US%20Snow%20Squall%20Event%20An%20Operational%20Perspective.pdf).
- **Radar limits:** "Squalls too shallow (~7-10kft) to be seen by either KCCX or KDIX radar for an extended period over PA… ~90 minute 'radar drop out' in which squalls became invisible to radar." There were "Dramatic changes in radar appearance even as squall intensity didn't change; satellite presentation much more consistent" — [O'Brien poster](https://www.weather.gov/media/phi/Meetings/The%20January%2030,%202019%20Northeast%20US%20Snow%20Squall%20Event%20An%20Operational%20Perspective.pdf).
- **Radar limits (lake effect):** "Due to the shallow vertical structure of the snowfall bands, the radar beam can overshoot the top of the snowfall bands at long distances from the radar." Satellite (GOES-R) helps "where radar horizon issues limit the ability to observe the rather shallow snow squall precipitation structures" — Fujisaki-Manome et al. (2022), *WIREs Water* 9:e1594, doi:10.1002/wat2.1594 — [NOAA repository PDF](https://repository.library.noaa.gov/view/noaa/53200/noaa_53200_DS1.pdf) (read in full).
- **The I-81 March 2022 pileup site** "is on the outer edge of radar ranges," and low tops may have let the squall elude radar — [Inquirer](https://www.inquirer.com/weather/snow-squall-pennsylvania-81-philadelphia-weather-20220329.html) (snippet only; media).
- **Lake-effect band physics:** the most intense bands occur when wind aligns with the long axis of the lake. Directional shear between the surface and 1–3 km produces less intense, broken bands (Niziol 1987). Some bands are <5 km wide, which "challenges numerical model's ability to simulate the updraft size and strength of the band" at 3 km grid spacing — [Fujisaki-Manome et al. 2022](https://repository.library.noaa.gov/view/noaa/53200/noaa_53200_DS1.pdf).
- **Lake-effect radar nowcasting:** a STEPS-extension for lake-effect snow (Finland, C-band dual-pol) notes that radar/NWP methods suited to stratiform snow are "insufficient" for lake-effect snow, because growth and decay depend on open water and steering-wind shifts. The method targets the near range (<50 km) — [EGU2018-16338 abstract](https://meetingorganizer.copernicus.org/EGU2018/EGU2018-16338.pdf) (snippet only; conference abstract).
- **Larger synoptic snowbands** (a different phenomenon from snow squalls): HRRR-verified observed bands average about 356–402 km long and about 80–90 km wide; the detection required ≥250 km length and 3:1 aspect ratio — [Radford, Lackmann & Baxter 2019, WAF 34, 1477–](https://repository.library.noaa.gov/view/noaa/60360/noaa_60360_DS1.pdf) (read in full).

### Inferences
- With a squall line moving at about 15–25 m/s, the 30/60 min horizons correspond to about 30–90 km upstream, which is within NEXRAD/MRMS range of most Great Lakes/Northeast ASOS sites. An upstream radar-object feature (distance and time-to-arrival along the steering flow, reflectivity, line orientation) should therefore carry much of the 30–60 min skill. SquallNet's upstream-METAR features are a sparse proxy for this, so the missing radar input is a plausible main cause of the plateau.
- The 120–180 min horizons need squalls 150–400 km upstream, or not yet formed. Initiation and growth/decay then dominate, so radar's added value should fall off sharply beyond about 90 min.
- Radar dropouts mean a radar feature will have structured missingness, correlated with distance from the radar and beam height. The model should be given beam-height or distance-to-radar as a feature, or use satellite (GOES IR/visible) as a backup, so that "no echo" is not read as "no squall."
- Lake-effect onsets at a point are mostly band *shifts*, governed by small changes in wind direction. Their 0–3 h predictability comes from wind-direction trends (upstream METARs, HRRR boundary-layer wind) more than from advection.

### Gaps
- I found no peer-reviewed climatology of snow-squall line speed, width or lifetime (as distinct from point duration). Speeds above come from case studies and media reports.
- I found no published study that quantifies "fraction of point squall onsets visible on radar N minutes upstream."
- I found no peer-reviewed skill numbers for lake-effect band nowcasts (STEPS-type or otherwise).

---

## Q3. Are there object-based or ProbSevere-style methods, or MRMS/NBM/WPC/SPC products, for snow squalls?

### Takeaway
I found no operational ProbSevere-style object-based probabilistic product for snow squalls. ProbSevere v3 covers hail, wind and tornado only. MRMS has no documented snow-squall product that I could verify. The operational aids are the SSP (environment, computed from RAP/HRRR) and forecaster interpretation of radar and satellite. The FACETs/Warn-on-Forecast vision anticipates probabilistic squall warnings but has not delivered them.

### Cited Findings
- **ProbSevere v3** provides ProbHail, ProbWind, ProbTor and ProbSevere. All are convective-hazard models, operational at NOAA from about Aug 2025 — [CIMSS ProbSevere v3](https://cimss.ssec.wisc.edu/probsevere/ps); [v3 file description](https://cimss.ssec.wisc.edu/satellite-blog/wp-content/uploads/sites/29/2025/11/ProbSevere_v3_FileDescription.docx.pdf) (snippet only). I found no winter or snow-squall model.
- **NSSL experimental winter tools (2021):** an Experimental Road Hazards Product and ProbSR (probability of subfreezing road temperatures), which pairs road temperature with precipitation type. These are not squall-specific — [NSSL news 2021](https://inside.nssl.noaa.gov/nsslnews/2021/03/researchers-developing-experimental-winter-forecasting-tools/) (snippet only).
- **Future direction:** FACETs "may ultimately make all warnings more probabilistic, and have aspects of rapidly refreshing numerical models as input (e.g., the 'Warn-on-Forecast' concept)… including the SQW" — [Banacos et al. 2018 R2O](https://www.weather.gov/media/btv/research/AMS%20R2O%20Conf._Snow%20SquallExtendedAbstract.pdf).
- **Generic ML + object tracking** exists for warm-season convection (e.g. ThunderCast with tobac tracking) — [Ortland PhD, UW-Madison](https://www.aos.wisc.edu/aosjournal/Volume45/Ortland_PhD.pdf) (snippet only). I found nothing applied to snow squalls.
- **The SSP is available on SPC mesoanalysis and in HRRR-based displays** — [NOAA VLab SSP page](https://vlab.noaa.gov/web/snow-squalls-and-snow-squall-warnings/snow-squall-parameter) (snippet only; the page returned 403). Capella et al. note that the SSP can be represented in HRRR — [AMS 2021](https://www.ametsoc.org/2021/assets/File/Capella_CSTAR_SNSQ%20.pdf) (snippet only).

### Inferences
- A ProbSevere-style object approach for winter seems open: MRMS reflectivity objects tracked along the steering flow, plus HRRR environment (SSP ingredients), giving a calibrated probability of visibility collapse at points in the object's path. It could be a genuine novelty claim for SquallNet if built with only operationally available inputs. This needs a check that no 2025–26 paper has done it (see Gaps).

### Gaps
- I could not confirm whether MRMS has any experimental snow-squall, visibility or "snow rate" product suited to squalls. The MRMS v12.x release notes ([NWS MRMS v12.3 supplemental](https://www.weather.gov/idp/MRMS_v12.3_Supplemental)) were not opened.
- I did not research whether the NBM has a snow-squall or visibility-probability element at hourly resolution.
- I found no WPC/SPC snow-squall probability product beyond SSP displays.
- My searches cannot rule out 2026 conference preprints (AMS Annual 2026) on squall ML; none surfaced.

---

## Q4. What does HRRR get wrong for squalls and snowbands, and at what lead does NWP beat observation-based extrapolation?

### Takeaway
HRRR captures the *environment* for banding but not band timing or placement. For Northeast snowbands, CSI is only 0.06–0.14 at exact time, rising to about 0.25 with ±3 h tolerance, and skill does not improve at shorter leads (spin-up). For precipitation in general, radar-assimilating NWP overtakes extrapolation at roughly 2–3 h. Older systems put the crossover near 6 h, and over complex terrain it is about 2.5 h. So within 0–90 min, observation-based features should dominate, and NWP should mainly supply environment and context.

### Cited Findings
**Radford, Lackmann & Baxter (2019), "An Evaluation of Snowband Predictability in the High-Resolution Rapid Refresh," *Wea. Forecasting* 34, starting p. 1477 (end page UNVERIFIED), doi:10.1175/WAF-D-19-0089.1** (read in full) — [NOAA repository PDF](https://repository.library.noaa.gov/view/noaa/60360/noaa_60360_DS1.pdf)
- Method: three winters (2015/16–2017/18), east of the Rockies. Automated band detection on observed NEXRAD base reflectivity vs HRRR 1000 m simulated reflectivity, at forecast leads of 3, 6, 9, 12 and 15 h. Dichotomous and object-based (MODE-like interest score) verification.
- HRRR has a "significant positive frequency bias" in banding, partly due to radar coverage gaps.
- Dichotomous: POD was 37–43% depending on lead and FAR about 66–71.5%. **CSI was 0.20 (3-h lead) to 0.22 (9-h lead)**: "forecast bands rarely corresponded to observed bands and there is little variation with lead time." 73% of observed bands were forecast at *some* lead.
- **Northeast bands are less predictable: CSI 0.06–0.14**, vs 0.19–0.22 elsewhere.
- Timing tolerance: the across-lead mean POD rose from 39.9% to 55.1% (±1 h window), 61.8% (2 h) and 66.6% (3 h). FAR fell from 69.2% to 57.5%, 51.6% and 48.3%. **CSI rose from 0.21 to 0.32 (1 h), 0.37 (2 h) and 0.41 (3 h).** For the Northeast, CSI went from about 0.10 to 0.25 with a 3 h window.
- Object-based: 30% of forecasts were "well-predicted" (interest ≥0.70), and 69% of cases had at least one lead with skill. "There was no improvement with shorter forecast leads, a counterintuitive conclusion. There is perhaps some trade-off between model spinup impacting shorter leads and greater uncertainty impacting longer leads."
- Conclusion: HRRR "is best suited for the identification of regions of elevated snowband risk and not precise timing or location information." The authors recommend probabilistic/ensemble use.
- Caveat: these are large (≥250 km) synoptic bands, so snow squalls (narrower, shorter) are likely harder.

**HRRR general cold-season and snowband notes**
- The DTC summary says HRRR "lacks forecast precision in location and timing" for banded snow — [DTC news 2019](https://dtcenter.org/news/2019/02/forecast-skill-high-resolution-rapid-refresh-hrrr-model-banded-snowfall-events) (snippet only).
- Timing and location mismatches make neighbourhood verification appropriate for HRRR cold-season precipitation — [Ikeda et al. 2013, WAF 28(4)](https://journals.ametsoc.org/view/journals/wefo/28/4/waf-d-12-00085_1.xml) (snippet only; author attribution from memory, UNVERIFIED).
- In a Denver probabilistic snow evaluation, onset/cessation timing errors were examined and cessation errors exceeded onset errors (HRRRE worse than NBM for cessation) — [WAF 38(8), WAF-D-22-0170.1](https://journals.ametsoc.org/downloadpdf/view/journals/wefo/38/8/WAF-D-22-0170.1.pdf) (snippet only).
- Some lake-effect bands are <5 km wide, below what 3 km models resolve — [Fujisaki-Manome et al. 2022](https://repository.library.noaa.gov/view/noaa/53200/noaa_53200_DS1.pdf).
- The 30 Jan 2019 strongly forced arctic-front squall was "Well handled by global and hi-res models, likely due in part to strong forcing" — [O'Brien poster](https://www.weather.gov/media/phi/Meetings/The%20January%2030,%202019%20Northeast%20US%20Snow%20Squall%20Event%20An%20Operational%20Perspective.pdf). This suggests HRRR skill is regime-dependent: better for strongly forced fronts, worse for weakly forced or cellular cases.

**Extrapolation vs NWP crossover**
- "NWP and Radar Extrapolation: Comparisons and Explanation of Errors," *Mon. Wea. Rev.* 148(12), 2020: NWP beats extrapolation after about 2–3 h when radar reflectivity and radial velocity are assimilated. HRRRv2 beat extrapolation for rain amounts beyond about 2 h in a 60 km radius around one radar — [AMS MWR](https://journals.ametsoc.org/view/journals/mwre/148/12/MWR-D-20-0221.1.xml) (snippet only; page returned 403; authors UNVERIFIED).
- Over Alpine terrain, the crossover was about 2.5 h (2–3 h depending on score and threshold). An earlier US study (Lin et al. 2005) put it near 6 h — [Mandapaka et al. 2012, WAF 27(1)](https://journals.ametsoc.org/view/journals/wefo/27/1/waf-d-11-00050_1.xml) (snippet only; author attribution from memory, UNVERIFIED).
- Review: extrapolation skill "decreases rapidly with increasing forecast length." Blending systems give full weight to extrapolation in the first hour, then ramp toward NWP (e.g. STEPS scale-dependent weights) — [Sun et al. 2014, BAMS 95(3)](https://journals.ametsoc.org/bams/article/95/3/409/60426/Use-of-NWP-for-Nowcasting-Convective-Precipitation) (snippet only).
- A probabilistic extrapolation ensemble was useful only to about 60 min for light-rain thresholds and 30–40 min at 3 mm/h — [Atmos. Res. 2017](https://www.sciencedirect.com/science/article/abs/pii/S0169809516305142) (snippet only).

### Inferences
- HRRR visibility AP of about 0.0002 in SquallNet is consistent with this literature. A displacement of tens of km or tens of minutes turns a correct squall forecast into a miss plus a false alarm at a point (the "double penalty"). Neighbourhood/time-window maxima of HRRR fields (which SquallNet already partly uses) are the literature-endorsed way to extract signal.
- For narrow, intense, rapidly evolving convective features, the crossover is probably at the short end of 2–3 h. Expect radar-based features to dominate at 30–60 min, and HRRR environment to matter relatively more at 120–180 min, though absolute skill will be low there.
- There is no evidence that HRRR improves at 1–2 h vs 3–6 h for bands (spin-up), so the most recent HRRR run is not necessarily the best one. Time-lagged ensembles of several HRRR inits are a cheap way to get probabilistic, de-noised features.

### Gaps
- I found no study verifying HRRR specifically on *snow squalls* (sub-100 km, sub-hour) at 0–3 h.
- I found no measured crossover lead time for winter convective bands or snow (all crossover numbers above are for rain).
- HRRRv4 (Dec 2020) and RRFS changes since 2019 may have changed snowband skill. I found no updated band verification.

---

## Q5. Are there published ML or statistical point nowcasts of visibility drops (especially in snow), and how skilful are they?

### Takeaway
Point visibility nowcasting exists: LAMP is the operational statistical baseline, and there are recent METAR-only gradient-boosting studies. But nearly all of it targets fog and IFR, or pools all low-visibility causes. Reported skill is relative (e.g. "2.5–4× recall vs TAF") rather than snow-squall-specific POD, FAR or AP. I found no peer-reviewed point nowcast specifically of snow-squall visibility collapse with reported AP or CSI.

### Cited Findings
- **LAMP visibility:** separate regression probability equations for visibility below 1/2, 1, 2, 3, 5 and 6 mi. Stations are pooled regionally so rare low-visibility events have enough cases. Category thresholds are chosen to maximize Threat Score — [LAMP vis paper, AMS 2005](https://vlab.noaa.gov/documents/6609493/7858387/LAMP_vis_paper_AMS2005_final.pdf); [LAMP verification FAQ](https://vlab.noaa.gov/web/mdl/lamp-verification-faq) (snippet only).
- LAMP ceiling and visibility probabilities showed better reliability and skill than SREF for the 0900 and 2100 UTC cycles — [Ghirardelli & Rudack 2010](https://www.weather.gov/media/mdl/pub/Ghirardelli_Rudack_LAMPvNWP_2010.pdf) (snippet only). There is also an HRRR-in-LAMP integration study — [MDL AMS 2016](https://www.weather.gov/media/mdl/pub/lamp_hrrr_ams_new_orleans_1_6_16_final.pdf) (not opened).
- **Cerda Castillo (Dec 2025), arXiv:2512.16967**, "Physics-Informed Lightweight ML for Aviation Visibility Nowcasting Across Multiple Climatic Regimes": XGBoost on METAR-only physics-guided features at 11 airports (incl. KJFK, KORD, KDEN), 2000–2024, 3 h horizon. It reports 2.5–4.0× higher recall than TAFs with fewer false alarms. It does not report AP or CSI, does not separate snow cases, and is a preprint, not peer-reviewed — [arXiv](https://arxiv.org/abs/2512.16967).
- **South Korea visibility nowcasting (arXiv 2605.21507, 2026):** LightGBM on ASOS data, with an explicit focus on class imbalance and distribution shift for rare low-visibility events. It is not snow-specific — [arXiv](https://arxiv.org/pdf/2605.21507) (snippet only).
- **Blowing snow / blizzard:** a Random Forest combining METAR and NWP to predict severe blowing-snow events in Canada. The report notes that ASOS visibility sensors sit above 2 m at varying heights — [NOAA repository 65901](https://repository.library.noaa.gov/view/noaa/65901/noaa_65901_DS1.pdf) (snippet only).
- **ASOS visibility measurement:** a 1-min average extinction coefficient, reported as a running 10-min harmonic mean updated each minute — [ASOS User's Guide](https://www.weather.gov/media/asos/aum-toc.pdf) (snippet only; consistent with the standard ASOS spec).

### Inferences
- The likely ceiling for METAR-only point nowcasting is modest. Published gains are expressed as relative recall at 3 h for persistent phenomena (fog), whereas squalls are brief (15–38 min) and advective. SquallNet's AP of 0.04–0.10 at a base rate of about 7e-5 per station-hour is 500–1400× climatology. That is a strong relative result with no direct published comparator.
- The 10-min harmonic mean smooths and delays the observed onset by several minutes. This sets an observational floor on onset-timing precision at 30 min horizons, and makes METAR "tendency" features partly lagged copies of the target.

### Gaps
- I found no published AP, CSI or POD for snow-squall-specific point visibility nowcasting, and no Canadian (ECCC) snow-squall nowcasting skill paper (Ontario "snow squall" warnings are lake-effect oriented).
- I did not obtain LAMP's actual verification numbers for visibility <1/2 mi in snow.

---

## Q6 (objective c). Why is point-scale skill fundamentally limited? (synthesis of physical and observational reasons)

### Takeaway
Point skill is capped by several factors together: (1) short point duration (about 15–40 min) and narrow lines, so small timing or location errors become double penalties; (2) weakly forced, convective initiation that NWP places poorly and misses at short leads because of spin-up; (3) shallow echo tops that radar overshoots at range; (4) sparse surface observations and smoothed, night-biased ASOS visibility; (5) regime dependence (strongly forced fronts are predictable, cellular and lake-effect shifts much less so). The literature supports observation-driven, object-tracking features for 0–90 min and NWP environment for context.

### Cited Findings
- Point duration 15–38 min (vis ≤0.5 mi, IQR); median heavy-snow duration 17 min — [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf).
- Night ASOS visibility runs higher for the same snowfall (extinction-coefficient effect) — [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf).
- HRRR band CSI is about 0.06–0.14 for the Northeast at exact time; skill depends heavily on time tolerance, with no gain at shorter leads — [Radford et al. 2019](https://repository.library.noaa.gov/view/noaa/60360/noaa_60360_DS1.pdf).
- Squalls are 7–10 kft deep, with a 90-min radar dropout documented — [O'Brien poster](https://www.weather.gov/media/phi/Meetings/The%20January%2030,%202019%20Northeast%20US%20Snow%20Squall%20Event%20An%20Operational%20Perspective.pdf). There are fewer SQWs in poor radar coverage — [Klein NROW XXI](https://www.weather.gov/media/aly/NROW/Bookofabstracts_NROW_XXI.pdf).
- "Limited observations (especially ASOS/AWOS) over interior PA, few spotter/public reports" — [O'Brien poster](https://www.weather.gov/media/phi/Meetings/The%20January%2030,%202019%20Northeast%20US%20Snow%20Squall%20Event%20An%20Operational%20Perspective.pdf).
- SSP FAR is 0.4–0.5, even when verified at environment scale. Many false alarms are "near misses" just above the visibility threshold — [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf).
- The SSP struggles with non-convective squalls — [Capella CSTAR](https://www.ametsoc.org/2021/assets/File/Capella_CSTAR_SNSQ%20.pdf) (snippet only).
- Lake-effect: sub-5 km bands are below 3 km NWP resolution, and over-water observations are scarce — [Fujisaki-Manome et al. 2022](https://repository.library.noaa.gov/view/noaa/53200/noaa_53200_DS1.pdf).
- Extrapolation skill decays rapidly with lead, and NWP overtakes it at about 2–3 h for precipitation — [MWR 2020](https://journals.ametsoc.org/view/journals/mwre/148/12/MWR-D-20-0221.1.xml); [Sun et al. 2014 BAMS](https://journals.ametsoc.org/bams/article/95/3/409/60426/Use-of-NWP-for-Nowcasting-Convective-Precipitation) (snippets only).

### Inferences
- Many "false alarms" will be near misses: squalls that passed within a few km, or visibility that bottomed at 0.6–1 mi. Two ways to quantify this ceiling, for the plateau diagnosis: (a) score with a spatial or temporal neighbourhood (e.g. any station within X km, or onset within ±15 min); (b) look at the visibility distribution of false-alarm hours. Both are analysis ideas only; they need Connor's runs on non-holdout data.
- The biggest untapped information source for 30–90 min is observed radar or satellite (MRMS reflectivity, GOES IR/visible), used as tracked objects or upstream-along-flow features. Radar should carry a "beam can see it" covariate.
- At 120–180 min, the literature implies low achievable point skill for anyone. A flat or low AP there is a physical result to explain to judges, not necessarily a model failure.

### Gaps
- I found no quantitative published "predictability limit" (e.g. a decorrelation time) for snow-squall occurrence at a point.
- I found no study separating squall predictability by regime (arctic-front QLCS vs cellular vs lake-effect) with skill numbers. This is a possible original contribution for the project.
