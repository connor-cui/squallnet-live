# Operational baselines and event labels: making the comparison and labels credible to expert reviewers

Research notes, compiled 2026-12-07 (AI-assisted research by Claude; see ai_log.md). No project data was downloaded. Four public PDFs (Banacos et al. 2014; Lukinbeal 2024; NWSI 10-513; SCN 26-48) were fetched and text-extracted to read them. Items marked UNVERIFIED were not confirmed against a primary source in this session.

## 1. Snow Squall Parameter (SSP/SNSQ) and Snow Squall Warnings (SQW)

### Takeaway
The SSP comes from a 36-event, 3-station, NARR-based composite study (Banacos et al. 2014). Its only published verification is a POD/FAR curve against those 36 cases and one control winter, and the authors say SNSQ runs higher on finer-resolution input, so NARR-calibrated thresholds do not carry over to HRRR. SQWs (pilot 2017–18) are a forecaster-judgment product whose criteria and exclusions are set by NWSI 10-513. I found no peer-reviewed POD/FAR/lead-time verification of SQWs. IEM's Cow tool verifies them only against snow-squall LSRs from 1 Oct 2023 onward.

### Cited Findings
**SSP definition and origin**
- Citation: Banacos, P. C., A. N. Loconto, and G. A. DeVoir, 2014: Snow squalls: Forecasting and hazard mitigation. *J. Operational Meteor.*, 2(12), 130–151, doi:10.15191/nwajom.2014.0212. — [NWS BTV PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- Event set:
  - METAR archives were searched over 10 cool seasons (2001–02 to 2010–11) at KBTV, KMPV and KMSS, giving 36 events (6 "hybrid" lake-effect + front).
  - Event definition: moderate or heavy snow with visibility ≤0.8 km (≤0.5 mi), any increase in wind speed within 1 h before and including onset, and wind direction 190–360°.
  - Each candidate was hand-checked against 2-km radar composites to confirm narrow convective bands rather than stratiform/WAA snow.
  - The paper says no formal AMS or WMO snow-squall definition exists. The FMH-1 "squall" wind criterion (increase ≥16 kt, sustained ≥22 kt for ≥1 min) was rarely met in known impactful events.
  - Source: [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- SNSQ construction:
  - Three factors are multiplied: mean RH in the 2 m–2 km AGL layer, the |Δθe| between the surface and 2 km AGL, and the mean surface–2 km AGL wind speed.
  - Each factor was calibrated so that a value between the 25th and 50th percentile of the squall cases gives 1.0.
  - The SNSQ is set to zero if either of the first two factors is negative, and it is "zeroed out" where the 2 m wet-bulb temperature exceeds 1 °C.
  - Lift is not included; it is assessed separately (isallobaric couplets, frontogenesis).
  - Source: [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- The commonly quoted numeric form is SNSQ = [(RH̄₀₋₂ₖₘ − 60%)/15%] × [(4 − Δθe₀₋₂ₖₘ)/4] × [V̄₀₋₂ₖₘ / 9 m s⁻¹].
  - UNVERIFIED: the equation in the fetched PDF did not extract as text, and the SPC mesoanalysis help page (https://www.spc.noaa.gov/exper/mesoanalysis/help/help_snsq.html) and the NOAA VLab SSP page (https://vlab.noaa.gov/web/snow-squalls-and-snow-squall-warnings/snow-squall-parameter) both returned HTTP 403.
  - Check the constants against the PDF figure of Eq. (1) or the SPC page before relying on them.

**Published SSP verification**
- Results:
  - The median SNSQ across the 36 cases was 1.0; the 2005–06 control (all 3-h NARR steps, 1 Nov–31 Mar, minus squall days) had a median of 0.
  - POD (from the 36 cases) is near 1 at SNSQ = 0.1 and falls as the threshold rises.
  - FAR (from the control winter) is 0.4–0.5 for SNSQ < 1.0 at the 0.5 mi visibility criterion, and drops to 0.1–0.25 when the event threshold is relaxed to <3 mi. The authors read many false alarms as "near misses" (convective snow showers just above 0.5 mi).
  - Source: [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- Resolution caveat (footnote 2): for similar environments, SNSQ values "generally are greater when higher spatial and/or temporal resolution data are used as input". — [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- The authors recommend the SNSQ "as a first step" before deeper assessment, and note that high FARs are a general problem with multivariable composite parameters. — [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- Predecessor: Lundstedt (1993) WINDEX (Wintertime Instability Index), NOAA/NWS Eastern Region Tech. Attach. 93-11A. It was calibrated at Concord, NH, for <4.8 km (3 mi) visibility in snow, i.e., an IFR criterion. This is the "Lundstedt" in the brief; it is a technical attachment, not a journal paper. — cited in [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- A search snippet mentions an operational SNSQ threshold of 0.6 ("lower bound IQR of cases"). The source document could not be pinned down. UNVERIFIED. — search result pointing to [Capella CSTAR slides](https://www.ametsoc.org/2021/assets/File/Capella_CSTAR_SNSQ%20.pdf)

**SQW program history and criteria**
- History:
  - NWS began issuing SQWs in the 2017–18 cool season. Before that there was no practical way to highlight squalls, given the snow-accumulation-based advisory and warning criteria. — [Lukinbeal 2024, JOM 12(2), 18–26, doi:10.15191/nwajom.2024.1202](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf)
  - Note: the PDF header says "Lukinbeal, A. 2022", but the DOI, volume and the "12 March 2024" page date indicate publication in 2024.
  - Nationwide availability from 1 Nov 2018 is per search summaries of a 2018 NWS notice; the primary notice was not fetched. UNVERIFIED. — [weather.com 2018 article](https://weather.com/storms/winter/news/snow-squall-warning-national-weather-service-winter-2018)
- Current specification: NWSI 10-513 "WFO Winter Weather Products Specification", dated **6 Nov 2024**, which supersedes the 28 Nov 2023 version. Section 7 is the SQW. — [NWSI 10-513](https://www.weather.gov/media/directives/010_pdfs/pd01005013curr.pdf)
  - Issuance basis: radar or satellite indication and/or reliable reports (DOTs, webcams, road networks) of squalls meeting:
    - Condition 1: "Visibility 1/4SM or less in snow with sub-freezing ambient road temperatures"; or
    - Condition 2: "Plunging temperatures sufficient to produce flash freezes, along with a significant reduction in visibility from falling and/or blowing snow."
    - "Forecaster judgment regarding impacts including time of day, day of week, and other societal factors should be considered". A Special Weather Statement may be issued instead for lesser impacts.
  - Timing and geometry:
    - Valid times are 30–60 min. Squalls lasting longer get a new warning.
    - The UGC is county-based.
    - The polygon has 3–20 vertices at 0.01° precision.
    - A TIME...MOT...LOC tracking line is included.
  - Exclusion: "Snow Squall Warnings will not be issued during" ongoing Winter Storm or Blizzard Warnings. They may be issued during Winter Weather Advisories.
  - Tags:
    - Source tag: RADAR INDICATED or OBSERVED (OBSERVED includes "in situ visibility observations").
    - Impact tag: SIGNIFICANT, which triggers Wireless Emergency Alerts. Only SIGNIFICANT SQWs activate WEA.
- No set wind or gust criterion exists for SQWs; wind is left to forecaster judgment. — [Lukinbeal 2024](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf)

**Published SQW verification**
- I found no peer-reviewed (BAMS, WAF, JOM) study reporting national or regional SQW POD, FAR or lead time for 2018–2026. Searches returned only the SSP paper, generic warning-verification methods, and the IEM tool below.
- IEM "Cow" storm-based warning verification:
  - Snow Squall warnings (2018+) are selectable, and SQ verification was added 28 Nov 2023.
  - Snow-squall LSRs exist only from Oct 2023, so "verification with LSRs is only available for events after 1 October 2023". Earlier SQWs show as unverified.
  - The API `phenomena` list does not include SQ.
  - Lead time = issuance to first verifying LSR.
  - LSRs are buffered 15 km and polygons 1 km by default.
  - IEM labels its output "unofficial".
  - Source: [IEM Cow](https://mesonet.agron.iastate.edu/cow/)
- Pitfalls in report-based warning verification:
  - Official lead time is "initial lead time" to the first report.
  - Sparse reports can inflate POD and lead time.
  - Source: [Stumpf, NSSL EWP blog](https://inside.nssl.noaa.gov/ewp/topic/experimental-warning-thoughts/)
- Wilson & Giles (2013) propose an index combining accuracy and timeliness of warnings. It is a candidate framework for scoring lead time fairly. — [Met. Apps. doi:10.1002/met.1404](https://rmets.onlinelibrary.wiley.com/doi/10.1002/met.1404) (author list UNVERIFIED)

**Obtaining SQW polygons**
- The IEM watch/warning download page provides VTEC event geometries (zipped shapefile + CSV, KML, Excel), with polygons archived back to 2002. "Polygon updates in the SVS statements are ignored." — [IEM watchwarn](https://mesonet.agron.iastate.edu/request/gis/watchwarn.phtml); dataset notes at [IEM VTEC datasets](https://mesonet.agron.iastate.edu/info/datasets/vtec.html)
- Individual SQW events have stable URLs of the form `/vtec/event/YYYY-O-NEW-KXXX-SQ-W-NNNN` (phenomenon SQ, significance W). — [IEM VTEC event example](https://mesonet2.agron.iastate.edu/vtec/event/2025-O-NEW-KDMX-SQ-W-0003)
- SQW counts by WFO (Oct 2017–May 2022), made with the IEM plotter: SQWs were issued across the Intermountain West, Four Corners, High Plains, Great Lakes and the Northeast. — [Lukinbeal 2024](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf)

### Inferences
- **Recompute SSP from HRRR.** Because SNSQ magnitude depends on input resolution (Banacos footnote 2), NARR-derived thresholds (median 1.0 in cases) should not be used directly on HRRR. A fair SSP baseline should be recalibrated on the training winters. The fairest approach is to choose the threshold, or fit a monotone logistic mapping SSP→probability, on 2020–23 and score on later winters, exactly as the learned model is treated. Otherwise reviewers can say the baseline was handicapped.
- **Define "warning-eligible" carefully.** An event should count as SQW-eligible only if it:
  - meets Condition 1 (≤1/4 mi in snow with sub-freezing temperature),
  - occurs outside an active Winter Storm or Blizzard Warning polygon or zone, and
  - occurs in a WFO and period after SQW adoption.

  The WSW/BZW exclusion is a directive rule, so counting events under those warnings as SQW "misses" would be unfair.
- **SQW false alarms are not purely meteorological.** SQWs are issued on radar indication with societal-impact judgment, and many are verified by DOT or webcam reports, not an ASOS. A polygon that crossed no ASOS station cannot be judged a false alarm from ASOS data alone. Station-based FAR for SQWs is therefore best defined only for polygons that contain at least one study ASOS, and the station-sampling limitation should be stated.
- **Limit SQW comparisons to 0–1 h.** SQWs are valid only 30–60 min, so a fair SQW comparison applies only to the 0–1 h lead. Comparing them at 1–3 h would set up a straw man.
- **The ASOS-based verification is new work.** There is no published SQW skill baseline, so an ASOS-based SQW verification is itself a novel, citable result. It should be presented as such, with a caveat that it measures performance at point stations, not along the warned highways.

### Gaps
- The exact SSP constants (60/15, 4/4, 9 m s⁻¹) and the layer used by SPC versus the paper (the paper text says surface–2 km mean wind) could not be confirmed (SPC/VLab 403).
- No peer-reviewed SQW POD/FAR/lead-time statistics were found. It is unknown whether NWS publishes SQW performance in its GPRA or "Stats on Demand" verification. UNVERIFIED.
- Whether any SQW criteria changed after the Nov 2024 directive (for example, in a 2025 or 2026 revision) was not checked. Re-check the NWS directives page before the final write-up.

## 2. HRRR visibility diagnostic and the HRRR→RRFS transition

### Takeaway
HRRR visibility is a post-processed diagnostic, not a prognostic variable. It is an extension of the Stoelinga–Warner (1999) hydrometeor-extinction method, with RH, day/night and wind dependencies, and (per secondary sources) no blowing-snow term. RRFS v1 replaced NAM/HREF/SREF/HiresW with an effective date of 3 Nov 2026, but HRRR is **not** retired. A live 2026–27 comparison can keep HRRR, though the RRFS cutover should be documented.

### Cited Findings
**Diagnostic method**
- RAP/HRRR visibility is a "RUC/RAP extension of Stoelinga-Warner (JAM, 1999) algorithm", with:
  - modified attenuation coefficients by hydrometeor type;
  - an added graupel term;
  - day/night dependence of the coefficients (credited to R. Rasmussen, NCAR);
  - an additional RH dependency;
  - a wind-speed dependency (from E. Kuchera's M.S. work).

  Snow-based visibility is also used to lower the ceiling in falling snow. — [NOAA GSL RAP/HRRR variable diagnosis](https://rapidrefresh.noaa.gov/RAP_var_diagnosis.html)
- Secondary-source points (search snippet of Benjamin et al. / NOAA repository, not fully read):
  - HRRR visibility "includes attenuation effects from cloud droplets and falling snow but not from blowing snow".
  - Low visibility (<3 mi) requires non-zero hydrometeor mixing ratios in the lowest two model levels.
  - Source: [HRRR overview paper, NOAA repository](https://repository.library.noaa.gov/view/noaa/53529/noaa_53529_DS1.pdf); a separate NOAA report treats [blowing snow visibility reduction in a model](https://repository.library.noaa.gov/view/noaa/65901/noaa_65901_DS1.pdf). Partly UNVERIFIED (snippet only).
- Visibility, ceiling and precipitation-type diagnostics for multi-species microphysics were added to the NCEP Unified Post Processor. — [Benjamin et al. 2016, WAF 31(2)](https://journals.ametsoc.org/view/journals/wefo/31/2/waf-d-15-0136_1.xml)
- Rasmussen et al. (1999), "The estimation of snowfall rate using visibility", *J. Appl. Meteor.*, 38, 1542–1563, is the basis for day/night differences in snow extinction. — reference list of [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- A 2025 WAF paper derives snow intensity from radar-derived extinction. It is an alternative "observed visibility" source, not an HRRR verification. — [WAF 40(11), 2025](https://journals.ametsoc.org/view/journals/wefo/40/11/WAF-D-25-0070.1.xml)
- No dedicated peer-reviewed study quantifying HRRR visibility bias specifically in snow or snow squalls was found. HRRR papers report visibility RMSE and day/night bias against METARs in aggregate. — search summary of [HRRR overview](https://repository.library.noaa.gov/view/noaa/53529/noaa_53529_DS1.pdf)

**Data latency**
- From the 2014 operational notice:
  - HRRR runs start ~24 min past the hour.
  - f00 files arrive ~47 min after cycle time.
  - The final f15 files arrive ~82 min after cycle time.
  - Source: [NWS TIN 14-32](https://www.weather.gov/media/notification/tins/tin14-32hrrr_aaa.pdf)
- HRRRv4/HRRRDAS (2020) delayed analysis products by ~5–8 min. — [SCN 20-46](https://www.weather.gov/media/notification/pdf2/scn20-46rap_v5_hrrr_v4_aab.pdf) (via search summary)
- PNS 26-70 proposed HRRR/HRRRDAS NOMADS product changes, with comments due 30 Oct 2026. Its final status is unknown. — [PNS 26-70](https://www.weather.gov/media/notification/pdf_2026/pns26-70_HRRR_HRRRDAS_NOMADS_Product_Changes.pdf)

**RRFS status (as of Dec 2026)**
- SCN 26-48 Updated (issued 15 Oct 2026):
  - "Implementation of the Rapid Refresh Forecast System (RRFS) and RRFS Ensemble Forecast System (REFS): Effective November 3, 2026."
  - RRFS/REFS replace NAM, HREF, SREF and HiresW (retirement list in SCN 26-47).
  - The parallel feed has been on NOMADS since 12 Aug 2026.
  - The **HRRR provides two members of REFS** (current and 6-h-old cycles), so HRRR continues.
  - The 15 Oct update replaced the microphysics-based instantaneous precipitation type with a diagnosed thermodynamic one, because RRFS over-forecast freezing rain.
  - Source: [SCN 26-48 Updated (.aaf)](https://www.weather.gov/media/notification/pdf_2026/scn26-048_Updated_RRFS_and_REFS_Implementation.aaf.pdf)
- Earlier target dates were 31 Aug, then 6 Oct, then 14 Oct 2026. — [search summary of SCN 26-48 series](https://www.weather.gov/media/notification/pdf_2026/scn26-48_RRFS_and_REFS_Implementation.pdf)
- NWS webinar Q&A (25 Jun 2026): HRRR and RAP "are not being retired at this time". HRRR retirement is expected with a later RRFS upgrade that changes the dynamical core (the MPAS-based RRFS v2 per GSL). — [RRFS webinar notes](https://www.weather.gov/media/wrn/calendar/RRFS_REF-Webinar&RegistrationFormQANotes.pdf); [GSL RRFS page](https://gsl.noaa.gov/rrfs/)
- NAM MOS is retired with NAM. — [SCN 26-47](https://www.weather.gov/media/notification/pdf_2026/scn26-47_Retirement_of_NAM_SREF_HREF_HiresW_NAM_MOS.pdf)

### Inferences
- **Match the scales.** HRRR visibility is continuous, with an upper cap that is UNVERIFIED (often seen near 24 km in GRIB). ASOS visibility is quantized and capped at 10 SM. Before any comparison, HRRR values should be mapped to ASOS reporting increments and capped at 10 SM, or the comparison should be done only at the event thresholds (≤1/4, ≤1/2 mi).
- **Expect HRRR to miss blowing-snow events.** If HRRR has no blowing-snow extinction, it should systematically miss squalls dominated by blowing snow. Stratifying results by whether BLSN or DRSN was reported is a fair and informative diagnostic, not cherry-picking.
- **Account for the latency.** With f00 at ~47–55 min after cycle time and f01 shortly after, a forecast issued at clock time T can use at most the T−1 h cycle. The "HRRR f01" valid at T is therefore available only around T, i.e., roughly 0 h of real lead time. Lead time should be labeled by issuance-to-valid time, with each baseline using the newest cycle actually available at issuance (e.g., HRRR cycle T−1 h, f01–f04 valid T…T+3 h). The scheme should state whether the 0 h "nowcast" uses f01 of the cycle 1 h old, and use the same rule for the learned model's HRRR inputs.
- **Keep HRRR and log the cutover.** For the live 2026–27 season, HRRR continues, so the frozen model's HRRR inputs remain valid. The RRFS cutover on or near 3 Nov 2026 and any HRRR NOMADS changes (PNS 26-70) should be logged as possible confounders. Adding RRFS visibility as an extra (non-frozen) comparison would be a strength, not a requirement.

### Gaps
- No published HRRR or RRFS visibility verification specific to snow squalls or falling snow was found.
- The HRRR visibility cap value and the exact extinction coefficients are not documented on the GSL page.
- No confirmation was found that the 3 Nov 2026 RRFS implementation actually happened on that date; it may have slipped again. Check NCEP production status.

## 3. LAMP visibility and ceiling guidance

### Takeaway
Station LAMP is the natural baseline for a station-level 0–3 h comparison. Published MDL work shows station LAMP ceiling and visibility beat interpolated NWP. LAMP updates ceiling and visibility every 15 min (v2.6+). The IEM archives LAMP (LAV) only from 12 Jul 2020 and only at 00/06/12/18 UTC (per the IEM status table), which constrains a fair hourly hindcast comparison.

### Cited Findings
- Update cycle and archive:
  - LAMP updates ceiling and visibility every 15 min beginning with v2.6.
  - Outputs include ceiling, conditional ceiling, visibility and conditional visibility.
  - The IEM MOS archive lists LAMP (LAV) runs at 0, 6, 12 and 18 UTC from 12 Jul 2020 to real time, served via `/api/1/mos.txt`.
  - Source: [IEM MOS archive](https://mesonet.agron.iastate.edu/mos/) (via search summary; table not fetched directly)
- The LAMP :00, :15 and :45 runs go to 3 h; the :30 run goes to 38 h. An FAA-funded project is moving gridded ceiling and visibility to 15-min steps. — [MDL IWAWS 2024 LAMP presentation](https://vlab.noaa.gov/documents/6609493/7858387/IWAWS%202024%20LAMP%20presentation-cleared.pdf) (search summary)
- Ghirardelli & Rudack (2010): LAMP station-based categorical forecasts of ceiling, visibility and IFR-or-lower are more accurate than RUC20 and WRF-NMM forecasts interpolated to stations. — [Ghirardelli & Rudack 2010](https://www.weather.gov/media/mdl/pub/Ghirardelli_Rudack_LAMPvNWP_2010.pdf)
- MDL has worked on melding HRRR into LAMP and reported "very encouraging" results. — [MDL LAMP-HRRR 2016](https://www.weather.gov/media/mdl/pub/lamp_hrrr_ams_new_orleans_1_6_16_final.pdf)
- Gridded LAMP (GLMP) v2.7 user-evaluation slides are dated April 2025, so a version change around 2025 is likely. — [GLMP v2.7 slides](https://vlab.noaa.gov/documents/6609493/7858387/LAMP_GLMP_v2.7_User_Evaluation_Slides_April_2025.pdf); [MDL LAMP upgrade notice](https://vlab.noaa.gov/web/mdl/-/mdl-lamp-and-gridded-lamp-glmp-upgraded-at-nws)
- MDL keeps a LAMP change log, technical notices and archived bulletins (pages returned 403 to automated fetch). — [LAMP change log](https://vlab.noaa.gov/web/mdl/lamp-change-log); [LAMP archived bulletins](https://vlab.noaa.gov/web/mdl/lamp-archived-bulletins); [LAMP technical notices](https://vlab.noaa.gov/web/mdl/lamp-technical-notices)

### Inferences
- **Station LAMP, not gridded LAMP.** Station LAMP is the right baseline because it is regressed directly to ASOS observations at the same sites the study scores. Gridded LAMP is an analysis of station LAMP and adds interpolation error at station points.
- **Match LAMP cycles to issuance.** If the IEM archive holds only 4 cycles per day, a fair hindcast must use, for each issuance time T, the most recent archived LAMP cycle available before T. Otherwise LAMP leads become 0–9 h rather than 0–3 h, which would penalize LAMP. Alternatively, compare only at issuance times matching the archived cycles, or obtain hourly LAV bulletins from the MDL archive. This choice must be stated.
- **Lowest category limits the comparison.** The LAV text bulletin reports visibility in categories (UNVERIFIED: lowest category is <1/2 mi). If so, LAMP cannot distinguish ≤1/4 mi from ≤1/2 mi, so the LAMP comparison should be done at the ≤1/2 mi threshold, or LAMP's category probabilities (where archived) should be used. Comparing LAMP at 1/4 mi would be unfair to it.
- **LAMP inputs differ by season.** LAMP uses GFS MOS, so the NAM retirement should not directly affect it. Whether LAMP versions changed during 2020–2026 (v2.6→v2.7) matters, because the hindcast baseline is then not one fixed system. This should be stated.

### Gaps
- LAMP visibility category definitions, which cycles IEM archives, and whether probabilistic visibility categories are archived anywhere public were not confirmed (MDL pages 403).
- No recent (2020–2026) published LAMP visibility skill scores in snow were found.
- The LAMP version history 2020–2026 (dates of v2.6 and v2.7 going operational) is unconfirmed.

## 4. ASOS visibility observations and building visibility-event labels

### Takeaway
ASOS visibility comes from a forward-scatter sensor sampling a ~0.75 ft³ volume. It is quantized to fixed increments and capped at 10 SM. It reads higher at night for the same snowfall, and snow can block or shield the optics. Published snow-squall climatologies all build labels from METAR visibility thresholds (≤0.5 mi rather than the SQW's 1/4 mi, partly because of the night bias), plus wind criteria, **plus manual radar confirmation**. Squall durations are typically 15–40 min, so hourly METARs alone miss onsets.

### Cited Findings
**The sensor**
- Design and sampling:
  - The ASOS sensor "operates on a forward scatter principle". A pulsed xenon flash lamp (blue spectrum) fires twice a second.
  - The sample volume is 0.75 ft³, a sample is taken every 30 s, and the response time is 20 s.
  - Projector and detector are canted 15° downward to prevent snow blockage, and the detector faces north to reduce sun glare.
- Reporting:
  - Increments are M1/4, 1/4, 1/2, 3/4, 1, 1 1/4, 1 1/2, 1 3/4, 2, 2 1/2, 3, 4…10 SM.
  - Values halfway between are rounded down; ≥10 mi is reported as 10SM.
  - A discontinuity-sensor remark is added only if the second sensor reads <3 mi and is ≥1/2 mi below the primary.
- Source: [NWS ASOS Visibility page](https://www.weather.gov/asos/Visibility.html)
- Snow errors:
  - Irregular snow crystals produce large-angle forward scattering that "contaminates" forward-scatter visibility. — [USPTO patent 5444530](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5444530)
  - Snowfall can lead to underestimated extinction because snow partly shields the scattering volume, and large sensor disagreements were traced to sensors clogged by snow. — [AMS conference paper](https://ams.confex.com/ams/pdfpapers/134135.pdf) (authors UNVERIFIED; via search summary)
- Night bias: "visibility is higher at night for the same intensity snowfall owing to different coefficient of extinction measurements by ASOS (Rasmussen et al. 1999)". This may have reduced night-time event counts. — [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- SPECI criteria: visibility decreasing to less than, or increasing to equal or exceed, **3, 2 and 1 mi**. They apply only to stations able to evaluate the event. The source is an archived FMH-1 chapter; FMH-1 was revised July 2019, so confirm against the current edition. — [FMH-1 Ch. 2 (archived)](https://webarchive.library.unt.edu/eot2008/20090114194653/http:/www.ofcm.gov/fmh-1/pdf/B-CH2.pdf); [FAA JO 7900.5E](https://www.faa.gov/documentLibrary/media/Order/Order_JO_7900.5E.pdf)

**How published studies built labels**
- Banacos et al. (2014):
  - Criteria: ≤0.5 mi with snow, any wind increase within 1 h, wind 190–360°, and a manual radar check of each candidate.
  - Durations: continuous heavy snow (≤1/4 mi) had an IQR of 14–23 min (max 47 min); ≤1/2 mi had an IQR of 15–38 min.
  - Timing: 69% of events occurred 1300–2300 UTC.
  - Source: [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- Lukinbeal (2024), western Montana:
  - METAR data came from the Synoptic API.
  - Criteria: gust ≥26 kt and visibility ≤0.5 mi, with radar cross-checks.
  - The 0.5 mi threshold was chosen over the SQW's 1/4 mi "because ASOS visibility data has a higher bias at night compared to day for snowfall intensities (Rasmussen et al. 1999)".
  - Result: 74 events at 3 sites (2000–2020); median heavy (moderate) snow duration 26 (34) min.
  - Wind criteria in other studies: Capella (2021) ≥0 kt; Banacos et al. (2014) any increase; Colby et al. (2022) ≥7 kt (100 events, southern New England, 1994–2018).
  - Source: [Lukinbeal 2024](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf)
- Other cited squall literature: Pettegrew et al. 2009 (WAF 24, 121–139); Milrad et al. 2011 (WAF 26, 301–318); DeVoir & Ondrejik 2008; Capella 2021. — reference lists in [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf) and [Lukinbeal 2024](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf); [Capella CSTAR slides](https://www.ametsoc.org/2021/assets/File/Capella_CSTAR_SNSQ%20.pdf)

### Inferences
- **Hand-check against radar.** Every published squall climatology includes a human radar check to separate convective squalls from stratiform or nor'easter snow. An automated label with 0.62–0.84 precision is credible to reviewers only if paired with a documented hand-audit that uses radar (e.g., IEM NEXRAD composites) as the reference, following the same protocol.
- **Defend the 1/4 mi threshold.** A strict 1/4 mi threshold matches SQW Condition 1 but is most affected by the ASOS night high bias. Reporting results at both ≤1/4 and ≤1/2 mi, and stratifying by day and night, pre-empts the obvious reviewer question.
- **Use SPECIs and 1-minute data.** With squall cores lasting 15–40 min, onset timing from hourly METARs alone is unreliable. Visibility SPECIs fire at the 3, 2 and 1 mi crossings, so drops below 1 mi are normally caught by SPECIs. Using SPECIs (and 1-minute data where available) should be stated as part of the label method. The ASOS reported visibility is (UNVERIFIED) a 10-minute running harmonic mean updated each minute. That smoothing delays the reported onset by several minutes and should be acknowledged as a timing limit.
- **Exclude flagged observations.** Observations flagged for maintenance ($ in METAR) or with missing visibility should be excluded from both labels and negatives, and the excluded fraction reported.

### Gaps
- The ASOS User's Guide was not fetched, so the following remain UNVERIFIED: the 10-minute harmonic-mean averaging, day/night photometer handling, the exact meaning of the `$` maintenance flag, and the 1/4 and 1/2 mi SPECI rules for stations with approach minima.
- IEM 1-minute ASOS (NCEI DSI-6405/6406) availability and visibility fields were not checked in this session.
- No published study quantifying ASOS visibility label noise (false onsets, sensor-clog events) for snow squalls was found.
- Colby et al. (2022) full citation and methods were not retrieved.

## 5. Evaluating against noisy labels

### Takeaway
There is an established verification literature for scoring against imperfect observations: Bowler (2006) for categorical scores and Ferro (2017) for error-corrected proper scores. Combined with a stratified hand-audit and binomial confidence intervals, this gives a defensible way to report how much the label noise (precision 0.62–0.84) could change the conclusions.

### Cited Findings
- **Bowler (2006):**
  - Citation: "Explicitly Accounting for Observation Error in Categorical Verification of Forecasts", *Mon. Wea. Rev.* 134(6), 1600–1606, doi:10.1175/MWR3138.1.
  - Method: observation errors are modeled as additive noise independent of the truth. With an accurate error model, their effect can be removed from categorical scores.
  - Result: correction "generally" improves apparent forecast performance.
  - Source: [Bowler 2006 record](https://www.scilit.net/publications/65f84f7dbf7c08392747c94eaf06c178); [ECMWF 2007 workshop paper on observation error in verification](https://www.ecmwf.int/sites/default/files/elibrary/2007/15465-accounting-effect-observation-errors-verification.pdf)
- **Ferro (2017):** "Measuring forecast performance in the presence of observation error" defines "error-corrected" proper scoring rules that give unbiased estimates of the score that would be obtained against the truth. — [Exeter ORE record](https://ore.exeter.ac.uk/repository/handle/10871/28275) (journal QJRMS and DOI 10.1002/qj.3115 UNVERIFIED)
- Score distributions under imperfect observations. — [arXiv:1806.03745](https://arxiv.org/pdf/1806.03745)
- Standard statistical references (real, but not fetched this session):
  - Brown, Cai & DasGupta (2001), *Statistical Science* 16(2), 101–133, doi:10.1214/ss/1009213286: recommends Wilson or Agresti–Coull intervals over the Wald interval for binomial proportions.
  - Cohen (1960), doi:10.1177/001316446002000104: kappa for inter-rater agreement.

### Inferences
- **Size the audit with Wilson intervals.** Worked numbers (computed here, not from a source): at an observed precision of 0.70, a 95% Wilson interval is about [0.56, 0.81] with n = 50 audited positives, [0.60, 0.78] with n = 100, and [0.63, 0.76] with n = 200. So ≥100 audited positives per reported stratum (e.g., per region or season) is needed to quote precision to roughly ±0.09.
- **Audit negatives as well as positives.** Auditing only label-positives gives precision but not recall. A credible design also audits a stratified sample of label-negatives, oversampling near misses (e.g., minimum visibility 1/2–1 mi in snow, or a drop that was not rapid enough). That allows recall to be estimated with inverse-probability weights.
- **Report inter-rater agreement.** A second rater (ideally an outside meteorologist) on a random subset, with Cohen's kappa reported, addresses "the student labelled their own data".
- **Present corrected scores as a sensitivity analysis.** Given audited precision and recall, Bowler-style corrections can show whether the model-vs-baseline ranking survives label noise. The key point to report is whether the *difference* between methods is robust, since all methods are scored against the same noisy labels. Corrected scores should not replace the raw headline numbers.
- **Freeze the audit sample.** The audit sample should be drawn before seeing model scores (fixed seed, recorded), so the audit cannot be tuned to favor the model.

### Gaps
- No snow-squall or visibility study was found that applied Bowler or Ferro corrections. Their use here would be novel and needs careful explanation.
- The Ferro (2017) DOI and formulas were not confirmed in full text.

## 6. Fair comparison of a probabilistic nowcast against deterministic NWP and binary warnings

### Takeaway
The main fairness levers are:
- compare at matched operating points (matched POFD/FAR or matched frequency bias) rather than raw hit rates;
- use the same time-tolerance window for every method;
- account lead time from when each product is actually available.

The SSP paper itself shows that relaxing the visibility threshold (0.5→3 mi) cut FAR from 0.4–0.5 to 0.1–0.25, which illustrates how strongly threshold and "near-miss" choices change apparent skill.

### Cited Findings
- Threshold sensitivity: the SNSQ's FAR at a 0.5 mi event threshold was 0.4–0.5 versus 0.1–0.25 at <3 mi, with many false alarms being near misses. — [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- Warning lead time is conventionally measured from issuance to the first verifying report. Report sparsity inflates POD and lead time. — [IEM Cow](https://mesonet.agron.iastate.edu/cow/); [NSSL EWP blog](https://inside.nssl.noaa.gov/ewp/topic/experimental-warning-thoughts/)
- Cow's fixed buffers show how spatial tolerance is imposed by convention (LSR 15 km buffer; warning 1 km buffer, needed because polygons are given to 0.01°). — [IEM Cow](https://mesonet.agron.iastate.edu/cow/)
- SQW valid periods are 30–60 min. — [NWSI 10-513](https://www.weather.gov/media/directives/010_pdfs/pd01005013curr.pdf)
- HRRR file availability is ~47 min (f00) to ~82 min (f15) after cycle time, plus ~5–8 min since HRRRDAS. — [TIN 14-32](https://www.weather.gov/media/notification/tins/tin14-32hrrr_aaa.pdf); [SCN 20-46](https://www.weather.gov/media/notification/pdf2/scn20-46rap_v5_hrrr_v4_aab.pdf)
- A timeliness-plus-accuracy index for warnings exists. — [Met. Apps. doi:10.1002/met.1404](https://rmets.onlinelibrary.wiley.com/doi/10.1002/met.1404)

### Inferences
These are recommended practices. They are standard in forecast verification, but no single source was fetched for each.
- **Deterministic baselines are points on the ROC plot.** HRRR visibility at a threshold, SSP above a threshold, LAMP category and SQW yes/no each give one (POFD, POD) point, or a curve when the threshold is swept (HRRR visibility, SSP). The probabilistic model gives a full curve. Report the model's POD at each baseline's own FAR or POFD (and the reverse); this is the "matched false-alarm rate" comparison. Also report the Brier skill score and reliability for the model, plus for baselines turned into probabilities by calibration on the calibration winter. That keeps the Brier comparison from unfairly punishing 0/1 forecasts. Sweeping HRRR visibility and SSP thresholds, rather than fixing one, avoids accusations of picking a bad threshold for the baseline.
- **Apply one time-tolerance window to every method.** For example, "an event at the station within the valid hour ±30 min". The window must be stated, and results reported with and without tolerance. A deterministic NWP field that is right but 30 min early is otherwise double-penalized (a miss plus a false alarm).
- **Lead-time accounting.** Each forecast record should store issuance time (when it could actually have been produced), data cutoff, and valid window. Baselines use the newest data available at issuance: the HRRR cycle at least 1 h old, the most recent LAMP cycle, persistence from the last METAR or SPECI. Report skill against issuance-to-valid lead time, not against model forecast hour.
- **SQW comparison set.** Restrict to warning-eligible events (Section 1): ≤1/4 mi in snow, below freezing, outside active WSW or BZW, in an SQW-issuing WFO. Use the 0–1 h lead only. A "hit" is a station inside an active SQW polygon at event onset; lead time is SQW issuance to ASOS onset. A false alarm is an SQW polygon containing a study station that recorded no qualifying event during the valid time. Polygons containing no station are excluded and counted separately.
- **Persistence.** At a 0–3 h horizon, persistence (current visibility or event state) is a strong baseline. The model's advantage over it at onset (as opposed to continuation) should be shown separately, since onset is the hard and valuable case.

### Gaps
- No published study comparing a probabilistic visibility nowcast against SQWs at matched FAR was found. This is a methods gap the project could fill.
- An authoritative current figure for HRRR f01 availability on AWS versus NOMADS was not found. The project's own live logs would give the best estimate, but under the sealed-data rule only Connor may summarize those.
