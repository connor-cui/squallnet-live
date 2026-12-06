AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Existing works closest to SquallNet-Live: snow squalls, visibility nowcasting, rare-event weather ML, and how they were evaluated

These notes are AI-assisted advice for Connor. They are not text for the paper, poster or bibliography. Connor must open, check and cite every source himself before using it. Anything I could not confirm from a primary page in this session is marked UNVERIFIED.

They build on the 2026-12-02 notes in `docs/research/research_notes/SquallNet challenger methods review/prior_work.md` and avoid repeating them. Works that were covered there (Banacos et al. 2014, Lukinbeal 2024, the Capella SNSQ work, the LAMP/HRRR meld, Dietz et al. 2019, FogNet, ProbSevere v3, Gagne et al. 2017, Hill et al. 2020, Flora et al. 2021 and 2026, Leinonen et al. 2022) are summarised briefly and marked "(prior notes)". I did not re-read their sources today.

Session method: web searches plus primary-page reads. Three PDFs (the McGovern et al. 2023 review, NWS Instruction 10-513 and the Lagerquist et al. 2020 tornado paper) were converted to text locally and read directly. Several AMS journal pages returned HTTP 403, so for those papers I relied on NOAA or university repository records and abstracts. Each such case is flagged.

## Q1. Snow squall science and operations: what predicts squalls, how well, and how warnings are defined and verified

### Takeaway
Snow squall science is a small literature of regional climatologies and one hand-built ingredient index (the SSP/SNSQ), checked on 36 events. Two newer studies change the framing for SquallNet:
- A 2024 radar climatology of central Pennsylvania found that frontal "linear" squalls are only about 5% of convective-snow occurrences. Multicell modes dominate.
- A 2022 crash study found that 42% of winter-weather road deaths followed worsening weather, mainly visibility drops of 25% or more.

The official Snow Squall Warning criteria are fixed in an NWS directive. That directive also forbids issuing a SQW during an ongoing Winter Storm or Blizzard Warning. This matters directly for SquallNet's "warning-eligible events" rule. I still found no published POD/FAR or lead-time verification of Snow Squall Warnings.

### Cited Findings

**Banacos, Loconto & DeVoir 2014 (SSP/SNSQ origin) (prior notes)**
- Problem and data: 10-year climatology of squalls with visibility ≤0.5 mi at three northern NY/VT sites. 36 events; NARR composites. — [NWS BTV PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- Method: three multiplied factors (0–2 km RH, 0–2 km Δθe, 0–2 km mean wind), each set to 1.0 between the 25th and 50th percentile of event values, and zeroed when the 2 m wet-bulb exceeds 1 °C. — [same PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- Evaluation design: POD on the same 36 events; FAR on one control winter (2005–06). No independent test set, no significance testing. — [same PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- Headline: FAR was 0.4–0.5 for SNSQ below 1.0. With a 3 mi visibility threshold, FAR fell to 0.1–0.25 ("near misses"). — [same PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)

**Schneider, Lombardo, Kumjian & Bowley 2024, "A Radar-Based 10-Year Climatology of Convective Snow Events in Central Pennsylvania", *Wea. Forecasting* 39(7), 965–994, doi:10.1175/WAF-D-23-0187.1** — [Penn State Pure record](https://pure.psu.edu/en/publications/a-radar-based-10-year-climatology-of-convective-snow-events-in-ce/)
- Problem: earlier work studied mainly frontal "snow squalls", leaving out other convective-snow (CS) modes. CS is described as a leading cause of weather-related road deaths in Pennsylvania. — [Pure record](https://pure.psu.edu/en/publications/a-radar-based-10-year-climatology-of-convective-snow-events-in-ce/)
- Data and method:
  - A new radar-based CS detection algorithm, applied to 10 cold seasons of WSR-88D data over central PA.
  - Flagged scans were classified by hand into four modes: linear (frontal) squalls, single cells, multicells and streamer bands.
  - Environments came from model analyses and were compared with null cases.
  — [Pure record](https://pure.psu.edu/en/publications/a-radar-based-10-year-climatology-of-convective-snow-events-in-ce/)
- Headline:
  - 159 CS cases.
  - Frontal squalls were about 5% of occurrences; multicell modes dominated.
  - CS environments typically had a nearby 500 hPa trough, low-level conditional instability and enough moisture.
  - Modes differed significantly in trough-axis position, surface-based CAPE and unstable-layer depth.
  - The paper gives a decision tree for forecasting CS mode.
  — [Pure record](https://pure.psu.edu/en/publications/a-radar-based-10-year-climatology-of-convective-snow-events-in-ce/)
- Data release: supporting files are listed on Penn State Data Commons. — [PSU Data Commons listing](https://www.datacommons.psu.edu/download/meteorology/schneider-et-al-a-radar-based-10-year-climatology-of-convective-snow-events-in-central-pennsylvania-2024)
- UNVERIFIED: a search snippet (ResearchGate) said the authors call ASOS limited for identifying squalls and therefore used radar. The Pure record I read does not mention ASOS. — [ResearchGate listing](https://www.researchgate.net/publication/379384271_A_Radar-Based_10-year_Climatology_of_Convective_Snow_Events_in_Central_Pennsylvania)

**Southern New England climatology (MWR 2022)**
- "A Climatology of Snow Squalls in Southern New England 1994–2018", *Mon. Wea. Rev.* 150(7) (MWR-D-21-0082.1). It is cited by Lukinbeal 2024 as Colby et al. 2022. — [AMS page (403 in this session)](https://journals.ametsoc.org/view/journals/mwre/150/7/MWR-D-21-0082.1.xml); [Lukinbeal 2024 citing it](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf)
- UNVERIFIED: its definition, event counts and findings. The page could not be opened.

**Lukinbeal 2024, Western Montana (prior notes)**
- 20 years (2000–2020), 3 ASOS sites, gusts ≥26 kt plus visibility ≤0.5 mi. 74 events in three synoptic patterns. — [NOAA IR PDF](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf)

**Tobin, Reeves, Gibson & Rosenow 2022, "Weather conditions and messaging associated with fatal winter-weather-related motor-vehicle crashes", *Wea. Climate Soc.* 14(3), 835–848, doi:10.1175/WCAS-D-21-0112.1** — [NOAA IR record](https://repository.library.noaa.gov/view/noaa/47683)
- Data: US motor-vehicle fatalities 2008–2019, matched to nearby weather reports. NWS winter products (WSW) issued before each crash were also reviewed. — [NOAA IR](https://repository.library.noaa.gov/view/noaa/47683)
- Headline:
  - About half of fatalities occurred in snow, 75% of those during ongoing snowfall.
  - 41% of freezing-precipitation fatalities occurred near its onset.
  - 42% of fatalities followed deteriorating weather, mainly visibility reductions of ≥25%.
  - Only about one-third of fatal crashes had an associated WSW.
  — [NOAA IR](https://repository.library.noaa.gov/view/noaa/47683)
- An earlier, related paper is Tobin, Kumjian & Black 2019, *Wea. Climate Soc.* 11, 935–952, "Characteristics of Recent Vehicle-Related Fatalities during Active Precipitation in the United States". I did not read its findings. — [CU Boulder listing](https://vivo.colorado.edu/display/pubid_339252)

**NWS Snow Squall Warning definition: NWS Instruction 10-513, "WFO Winter Weather Products Specification", 6 Nov 2024 (supersedes the 28 Nov 2023 version)** — [NWS directive PDF](https://www.weather.gov/media/directives/010_pdfs/pd01005013curr.pdf)
- Issuance criteria (Sec. 7.2.2): radar or satellite indication and/or reliable reports of squalls meeting one or more of these conditions:
  - "Condition 1: Visibility 1/4SM or less in snow with sub-freezing ambient road temperatures"
  - Condition 2: plunging temperatures sufficient for flash freezes, plus a significant visibility reduction from falling and/or blowing snow.
  - Forecaster judgment about impacts (time of day, day of week) "should be considered".
  — [NWSI 10-513](https://www.weather.gov/media/directives/010_pdfs/pd01005013curr.pdf)
- Valid time should be 30–60 min from issuance; longer squalls get a new warning. Issued with WarnGen; county UGC; at most 12 counties. — [NWSI 10-513](https://www.weather.gov/media/directives/010_pdfs/pd01005013curr.pdf)
- "Snow Squall Warnings will not be issued during these ongoing events" (Winter Storm and Blizzard Warnings). SQWs may be issued during Winter Weather Advisories. — [NWSI 10-513](https://www.weather.gov/media/directives/010_pdfs/pd01005013curr.pdf)
- Source tags are RADAR INDICATED or OBSERVED, and an impact tag can be SIGNIFICANT. — [NWSI 10-513](https://www.weather.gov/media/directives/010_pdfs/pd01005013curr.pdf)

**Programme history and counts**
- Demonstration began in January 2017 (six northeastern WFOs plus one in Wyoming, per a 2026 WCAS paper). National availability came in November 2018. — [WCAS 18(4) 2026](https://journals.ametsoc.org/view/journals/wcas/18/4/WCAS-D-26-0081.1.xml) (search snippet); [R2O extended abstract (prior notes)](https://www.weather.gov/media/btv/research/AMS%20R2O%20Conf._Snow%20SquallExtendedAbstract.pdf)
- UNVERIFIED (search snippet): the WCAS 2026 paper cites county SQW totals of 21 for Pittsburgh, 32 for Plattsburgh and 47 for State College. — [WCAS](https://journals.ametsoc.org/view/journals/wcas/18/4/WCAS-D-26-0081.1.xml)
- UNVERIFIED (search snippet): one office (Mount Holly) issued 39 SQWs in four events in one winter. — [NROW 2024 Book of Abstracts](https://www.weather.gov/media/aly/NROW/NROW24/Book%20of%20Abstracts%202024.pdf)
- The NOAA VLab hosts per-WFO SQW count graphics by cool season, 2017–18 onward. — [VLab Snow Squall training page](https://vlab.noaa.gov/web/snow-squalls-and-snow-squall-warnings/training-references)

**SQW verification**
- IEM "Cow" storm-based warning verification. A search summary says it added SQW verification in November 2023, verifying only against Local Storm Reports after 1 Oct 2023 (UNVERIFIED; confirm on the page). — [IEM Cow](https://mesonet.agron.iastate.edu/cow/)
- Closest published analogue: NWS Eastern Region Technical Attachment 2021-01 (Church), "Lake Effect Snow Warning Polygon Experiment: Verification" (WFO Buffalo, 2015–16 to 2017–18).
  - It built a spatial verification scheme that scores zone and polygon warnings fairly with POD, FAR and CSI, plus population savings and "unnecessary warning time".
  - Polygons showed a "statistically significant increase in skill" and cut unnecessary warning time by about half.
  — [NOAA IR PDF](https://repository.library.noaa.gov/view/noaa/67502/noaa_67502_DS1.pdf)
- I again found no peer-reviewed or NWS-published POD/FAR/lead-time statistics for SQWs (searches on SQW verification, lead time and POD). One NWS workshop slide set gives typical SQW lead times as about 20–30 min or more (UNVERIFIED; snippet only). — [ITS Michigan NWS workshop slides](https://www.itsmichigan.org/resources/upload/514/NWS%20TIM%20workshop%20LEE%20Snow%20Squall.pdf)

**Lake-effect vs frontal squalls**
- NWS directive wording treats "lake-induced snow squalls" within Lake Effect Snow products, separate from SQWs (the phrase appears in NWSI 10-513's lake-effect section). — [NWSI 10-513](https://www.weather.gov/media/directives/010_pdfs/pd01005013curr.pdf)
- Lake-effect forecast research centres on physical model coupling (HRRR with FVCOM lake temperatures), not ML. In retrospective tests of the November 2014 Buffalo event, coupling changed snowfall by up to 0.5 m. — [NOAA GLERL blog](https://www.glerl.noaa.gov/blog/2018/12/06/improving-lake-effect-snow-forecasts-by-making-models-talk-to-each-other); [NOAA IR, one-way air–lake coupling](https://repository.library.noaa.gov/view/noaa/31927)
- I found no ML lake-effect band forecasting paper (one search). — [search result set, e.g. CIGLR](https://ciglr.seas.umich.edu/?p=28092)

### Inferences
- **What predicts squalls.** Across Banacos and Schneider, the common predictors are low-level conditional instability (CAPE or Δθe), deep low-level moisture and a nearby upper trough or jet. Banacos also has strong low-level wind. Schneider's modes differ in CAPE and unstable-layer depth. That supports SquallNet's ingredient terms. It also suggests that mode (linear vs cellular vs streamer) could be a useful stratification for error analysis. A single SSP ramp may fit frontal squalls better than cellular ones.
- **SquallNet's label.** The label (an ASOS visibility collapse) catches all convective-snow modes, not only frontal squalls. In the interview, the honest framing is "visibility-collapse events in convective snow", with the frontal-squall share unknown unless it is measured. This also bears on the about 5× lower event rate than Banacos and Lukinbeal noted in the challenger review.
- **The SQW directive gives SquallNet two concrete rules for its warning comparison:**
  1. Station-hours inside an ongoing Winter Storm or Blizzard Warning are, by directive, not SQW-eligible. They should be excluded from the warning-eligible subset.
  2. SQW Condition 1 (≤¼ SM, sub-freezing roads) is stricter than SquallNet's visibility threshold. The comparison needs either a ¼ SM sub-label or an explicit statement that SQWs target a stricter event.
  Both strengthen the "fair to forecasters" claim. Whether `docs/plan.md` already does this should be checked.
- **Motivation.** Tobin et al. 2022 gives peer-reviewed support for "sudden visibility drops kill drivers" and for warnings being missing for most fatal crashes. That is fine to use as motivation, with Connor's own citation and wording.
- **No published SQW verification.** SquallNet's matched-FAR SQW comparison is still, as far as these searches found, among the first quantitative SQW verifications. The Buffalo LES-polygon TA is the best methodological template, because it scores area-based warnings against point or zone truth with POD/FAR/CSI and significance testing.

### Gaps
- Colby et al. 2022 (MWR): definition, counts and the share of squalls by synoptic type could not be read (403).
- Schneider et al. 2024: per-mode counts and whether ASOS visibility was compared with radar modes (the full text was not read).
- Pettegrew et al. 2009 (Midwest), DeVoir & Ondrejik 2008, and Milrad et al. 2011/2014 (Canada) were not checked.
- No SQW POD/FAR/lead-time numbers were found anywhere.
- The Capella HRRR-SNSQ verification numbers remain UNVERIFIED (prior notes).

## Q2. Visibility forecasting with statistics and ML: which methods won and by how much

### Takeaway
In every short-range visibility study found, the observed state at issue time carries most of the 0–2 h skill, and persistence is hard to beat. Raw NWP visibility (HRRR included) is weak at short leads. Its visibility is a diagnostic of humidity and hydrometeors, it omits blowing snow, and HRRR snowband timing is poor without a time tolerance.

Statistical and ML methods win by modest margins, about 10% over ordered logistic regression in Vienna, and no single method dominates (Herman & Schumacher 2016). The most relevant methodological warning is Vorndran et al. 2022: blockwise or random cross-validation inflates fog-nowcast scores, and persistence-like models look good on common scores. Their fix is a temporally ordered expanding-window split. In falling snow, the visibility–snowfall-rate relation itself scatters by a factor of 3–10.

### Cited Findings

**LAMP and the LAMP/HRRR meld (MDL) (prior notes)**
- REEP on binary predictors with initial observations included; categorical thresholds keep bias within limits while maximising TS.
- At 1 h, LAMP, the meld and persistence are nearly equal. Raw HRRR visibility was worse than persistence for the first ~2 h in the warm season. The meld improves on LAMP from 4–17 h.
— [MDL PDF](https://www.weather.gov/media/mdl/pub/lamp_hrrr_ams_new_orleans_1_6_16_final.pdf)
- Gridded LAMP ceiling and visibility have been operational since 2012. Verification is done at stations, because "no gridded ceiling/visibility verifying observations" exist other than GLMP itself. — [MDL GLMP 2011 presentation](https://www.weather.gov/media/mdl/pres/GLMP_Aviation_2011.pdf); [Ghirardelli et al. 2015 MDL paper](https://www.weather.gov/media/mdl/pub/AMS_glmp_newdatasets_ghirardelli_etal_2015_final.pdf) (search summary; not opened)

**HRRR visibility and snowband skill**
- HRRR visibility is diagnosed, not predicted. It depends on low-level RH and precipitating hydrometeors (plus smoke from v4). It includes attenuation from cloud droplets and falling snow, but not blowing snow. — [Blowing-snow visibility paper, NOAA IR](https://repository.library.noaa.gov/view/noaa/65901)
- That study scored HRRR and RRFS visibility against stations at five thresholds using HSS. A new blowing-snow diagnostic "shows limited improvements in forecasting skill" over the full-driftability assumption. — [NOAA IR 65901](https://repository.library.noaa.gov/view/noaa/65901) (HSS values not extracted)
- HRRR Part II forecast-performance paper: *Wea. Forecasting* 37(8), 2022, WAF-D-21-0130.1. Verification uses about 1,800 METAR stations, including visibility and ceiling. — [AMS page (403)](https://journals.ametsoc.org/view/journals/wefo/37/8/WAF-D-21-0130.1.xml); [NOAA IR Part I/II PDF](https://repository.library.noaa.gov/view/noaa/53529/noaa_53529_DS1.pdf) (search summary). The authors and visibility numbers are UNVERIFIED.
- **Radford, Lackmann & Baxter 2019, "An Evaluation of Snowband Predictability in the HRRR", *Wea. Forecasting* 34(5), 1477–1494, doi:10.1175/WAF-D-19-0089.1**
  - Data and method: 3 years of simulated vs observed reflectivity east of the Rockies; automated band detection; climatology comparison; case-by-case scores with and without timing tolerance; object-based verification.
  - Results:
    - HRRR has a significant positive frequency bias for bands.
    - Strict-matching skill is limited, but small timing tolerances "dramatically" improve scores.
    - About 30% of forecasts were well predicted by objects.
    - 69% of cases had at least one skilful lead.
    - The authors recommend probabilistic or ensemble use. The deterministic HRRR suits "identification of regions of elevated snowband risk", not precise timing.
  - Limitation: radar coverage gaps.
  — [NOAA IR record](https://repository.library.noaa.gov/view/noaa/60360)
- **"Improving HREF Mesoscale Snowband Forecasts with Random Forests", *Wea. Forecasting* 38(9), 1695–1706, 2023** (authors UNVERIFIED; likely the same NC State group)
  - Four models: an HREF threshold-probability model; an RF on explicit band features; an RF on snowband ingredients; and a combined RF.
  - The threshold-probability model gave CSI 27% above the average HREF member, and the explicit-feature RF added 11% more.
  - "Statistics of the reflectivity field" were most predictive.
  - The ingredient-based and combined RFs slightly underperformed, "perhaps due to a large number of noisy, correlated features".
  — [AMiner listing](https://aminer.org/pub/65243279939a5f408233b2c7/improving-high-resolution-ensemble-forecast-href-system-mesoscale-snowband-forecasts-with-random) (search summary); [NOAA IR candidate record](https://repository.library.noaa.gov/view/noaa/60383)

**Station visibility ML and statistics**
- **Kneringer, Dietz, Mayr & Zeileis**, "Probabilistic Nowcasting of Low-Visibility Procedure States at Vienna International Airport During Cold Season", *Pure Appl. Geophys.* (2019; working paper 2017).
  - Ordered logistic regression at lead times from 30 min.
  - It outperformed persistence and was "competitive with human forecasters" (conference abstract).
  — [Springer](https://link.springer.com/article/10.1007/s00024-018-1863-4); [Innsbruck working paper](https://www2.uibk.ac.at/downloads/c4041030/wpaper/2017-21.pdf) (search summaries)
- **Dietz et al. 2019, ASCMO (prior notes)**
  - Boosted proportional-odds trees; obs + ECMWF.
  - About 10% better than ordered logistic regression at short leads.
  - Permuting the current observed state worsened performance by about 107% at +1 h.
  — [ASCMO](https://ascmo.copernicus.org/articles/5/101/2019/)
- **Herman & Schumacher 2016**, "Using Reforecasts to Improve Forecasting of Fog and Visibility for Aviation", *Wea. Forecasting*, doi:10.1175/WAF-D-15-0108.1.
  - 15-year GEFS reforecasts; flight-rule categories at 15–36 h at selected airports; cross-validated statistical models (SAFM).
  - A citing paper says they found no single method best overall.
  — [AMS 2016 abstract](https://ams.confex.com/ams/96Annual/webprogram/Paper286982.html); [NOAA IR](https://repository.library.noaa.gov/view/noaa/54949); [citing paper, Springer](https://link.springer.com/article/10.1007/s00024-018-1993-8) (journal text not opened)
- **FogNet (Kamangir et al. 2021) (prior notes)**
  - A 3D CNN; independent test years 2018–2020 with 67 events at ≤1600 m; threshold chosen to maximise HSS.
  - HSS 0.60 at 6 h.
  — [NWS CRP PDF](https://www.weather.gov/media/crp/Kamangir-et-al-2021.pdf)
- **Vorndran, Schütz, Bendix & Thies 2022, "Current training and validation weaknesses in classification-based radiation fog nowcast using machine learning algorithms", *Artif. Intell. Earth Syst.* 1, e210006, doi:10.1175/AIES-D-21-0006.1.** Citation details taken from the reference list of McGovern et al. 2023. — [McGovern et al. 2023, NOAA IR](https://repository.library.noaa.gov/view/noaa/54050)
  - Method: an XGBoost fog model used to demonstrate evaluation pitfalls.
  - Claims:
    - Blockwise and leave-many-out CV "might inflate the validation scores" and are less suitable than a temporally ordered expanding-window split.
    - If persistence behaviour is simulated, common scores are insufficient.
  — [Marburg LCRS publication summary](https://lcrs.geographie.uni-marburg.de/lcrs/publications.do?citid=481); [EGU24-8449 follow-up](https://meetingorganizer.copernicus.org/EGU24/EGU24-8449.html) (secondary summaries; full text not read)
- METAR-only lightweight "physics-informed" classifiers for 0–6 h low visibility exist as 2025–26 preprints. They are not peer-reviewed. — [arXiv 2512.16967](https://arxiv.org/pdf/2512.16967v1)

**Visibility in snow (the physics behind the label)**
- **Rasmussen, Vivekanandan, Cole, Myers & Masters 1999, "The estimation of snowfall rate using visibility", *J. Appl. Meteor.* 38**
  - For a given liquid-equivalent snowfall rate, visibility varied by a factor of 3 to 10 depending on crystal type, riming, aggregation and wetness.
  - Night visibility can be twice daytime visibility for the same intensity.
  — [UCAR OpenSky record](https://impacts.ucar.edu/en/publications/the-estimation-of-snowfall-rate-using-visibility/) (search summary)
- ASOS snow intensity is derived from visibility, and that relation is "problematic at times". — [WPC seminar (prior notes)](https://origin-west-www-wpc.woc.noaa.gov/hmt/hmt_webpages/seminars/wwe/2024/20231212_Rosenow_Snow_Acc.pdf)

**Road-weather visibility**
- No ML study was found that nowcasts highway visibility in snow. Nearby work:
  - Camera-based road-condition classification on NYSDOT images, about 22,000 labelled images, 81.5% accuracy on unseen cameras for weather classes. — [arXiv 2510.06440](https://arxiv.org/pdf/2510.06440)
  - An ML subfreezing road-temperature nowcast, *Wea. Forecasting* 38(12), 2023, doi:10.1175/WAF-D-23-0137.1. — [AMS DOI link](https://doi.org/10.1175/WAF-D-23-0137.1) (not opened)

### Inferences
- **Which methods won.**
  - Tree boosting or ordered logistic regression on current observations plus NWP beat persistence by modest margins.
  - The NWP-only route loses at the shortest leads.
  - In the HREF snowband work, an RF on explicit storm fields (reflectivity statistics) beat an RF on ingredients.
  This mirrors SquallNet's design: ingredients set the environment, and an observation-based trigger finds the event. It gives a judge-ready reason why an ingredient-only model (the SSP) should trail. It is also a warning that many correlated ingredient features can hurt a tree model, which matters for the tuned-LightGBM baseline.
- **HRRR timing.** The snowband and timing-tolerance results explain why HRRR visibility at a single point and hour scores near zero AP in SquallNet. Neighbourhood and time-window HRRR features are the literature-supported remedy. SquallNet already uses neighbourhood min-VIS and max-REFC; adding a time window would be a later challenger, not a freeze change.
- **Vorndran's warning matches SquallNet's choices.** Whole-winter splits and in-event exclusion are the right ones. A judge may ask why random CV was not used, and Vorndran is the citation-level answer, once Connor has read it.
- **Label noise from visibility physics.** Rasmussen's factor of 3–10 scatter, plus the 1/4 SM vs 1/2 SM thresholds, mean visibility thresholds are physically noisy proxies for snowfall intensity. This supports reporting label precision (0.62–0.84) next to scores. The day/night factor applies to human-eye visibility, which could bias webcam and spotter SQW confirmations. Whether it affects ASOS forward-scatter readings is unclear (UNVERIFIED).

### Gaps
- Numerical HRRR visibility HSS/CSI in snow (blowing-snow paper tables; HRRR Part II) were not extracted.
- Author list of the 2023 HREF RF snowband paper not confirmed.
- Full text of Vorndran et al. 2022 not read: the size of the score inflation is unknown.
- No ML study targets visibility in falling snow at ASOS, or squall onset specifically.

## Q3. Rare-event ML nowcasting in meteorology: how few positives are handled, and how models are evaluated

### Takeaway
The mature rare-hazard ML systems all evaluate on held-out years, report performance diagrams or CSI together with the event frequency, give bootstrap confidence intervals, and compare against a physics or operational baseline. They do this for tornado, hail, wind and lightning (ProbSevere, WoFS ML, Gagne hail, Lagerquist tornado CNNs). Lagerquist et al. 2020 shows directly that CSI depends on base rate: CSI 0.31 at 3.52% event frequency against 0.17 at 0.24%, both with AUC above 0.9. They also caution that their ProbSevere comparison "is not completely fair".

The 2023 AIES review recommends focusing verification on hazard onset and cessation, because persistence dominates otherwise. That is SquallNet's design. Few-positive handling is mostly simple: object-based sampling, no exotic losses, and calibration after training.

### Cited Findings

**McGovern, Chase, Flora, Gagne, Lagerquist, Potvin, Snook & Loken 2023, "A Review of Machine Learning for Convective Weather", *Artif. Intell. Earth Syst.* 2, e220077, doi:10.1175/AIES-D-22-0077.1** (PDF text read) — [NOAA IR](https://repository.library.noaa.gov/view/noaa/54050)
- Covers ML for tornado, hail, wind and lightning, both traditional and deep learning. — [NOAA IR](https://repository.library.noaa.gov/view/noaa/54050)
- On labels: hail reports are biased toward cities and highways, tornado reports are biased, and wind reports cluster at values ending in 0 or 5. "If a developer does not handle the data bias issues, the ML model may not be able to be trained to be a reliable predictor", and evaluation is "similarly … inhibited by data bias". — [same](https://repository.library.noaa.gov/view/noaa/54050)
- On persistence and transitions: most lightning skill comes from prior lightning. "We therefore recommend that lightning model verification place more focus on lightning onset and cessation to provide a truer assessment of operational value". The same point is linked to fog nowcasting (Vorndran et al. 2022). — [same](https://repository.library.noaa.gov/view/noaa/54050)
- It calls for testbeds that validate ML in operational settings (for example, NOAA HWT). — [same](https://repository.library.noaa.gov/view/noaa/54050)

**Lagerquist, McGovern, Homeyer, Gagne & Smith 2020, "Deep Learning on Three-Dimensional Multiscale Data for Next-Hour Tornado Prediction", *Mon. Wea. Rev.* 148(7), 2837–2861, doi:10.1175/MWR-D-19-0372.1** (PDF text read) — [NOAA IR PDF](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf)
- Data: storm-centred radar images (MYRORSS or GridRad) plus RAP proximity soundings.
- Splits are by time period: MYRORSS training 2005–2008, validation 2009–2010; GridRad training 2011 (selected days), validation 2012–2014, plus a separate test period. Normalisation statistics come from training data only.
- Hyperparameters were chosen on validation, then evaluated once on testing.
- Metrics: AUC, CSI, POD and performance/attributes diagrams, with "95% confidence interval, determined by bootstrapping 1000 times". Scores are also broken down by hour and by 100 km grid cell. Cells with no tornadic examples are dropped because scores "degenerate".
— [same](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf)
- Headline: AUC above 0.9 for both models. CSI was 0.31 (GridRad, 3.52% event frequency) and 0.17 (MYRORSS, 0.24%); "the difference is due primarily to event frequency". — [same](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf)
- Baseline caveat: compared with ProbSevere (CSI 0.27, POD 0.55 at 4.94% frequency), "the comparison is not completely fair", because ProbSevere predicts all severe weather and uses less quality-controlled real-time data. — [same](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf)

**Rare-event metrics in convective-initiation ML**
- AUC is "overly optimistic and less informative for rare event predictions" because it weighs events and non-events equally; CSI is favoured. — [arXiv 2310.16015, GOES-16 CI nowcasting](https://ar5iv.labs.arxiv.org/html/2310.16015)

**Operational and WoFS ML systems (prior notes)**
- ProbSevere v3 (WAF 39(12), 2024): GBDT on storm objects, trained, validated and tested on 2018–2023; operational since Aug 2025. — [CIMSS](https://cimss.ssec.wisc.edu/probsevere/ps)
- ProbSevere v2: the "optimal probability threshold varies by region". — [Cintineo et al. 2020, NOAA IR](https://repository.library.noaa.gov/view/noaa/43217) (cited in the challenger review)
- Gagne et al. 2017 (WAF 32(5)): storm-object hail ML, higher CSI and better reliability than other methods. — [NOAA IR](https://repository.library.noaa.gov/view/noaa/48301)
- Flora et al. 2021 (MWR): RF, GBT and LR on WoFS storm objects across 81 dates; all more reliable than a tuned UH baseline; LR competitive. — [arXiv 2012.00679](https://arxiv.org/abs/2012.00679)
- Flora et al. 2026 (arXiv): 75 train / 33 test cases; NAUPDC, BSS, block bootstrap and permutation tests; HGBT ≥ U-Net > NMEP baseline; isotonic calibration. — [arXiv 2603.20250](https://arxiv.org/html/2603.20250v1)
- Leinonen et al. 2022 (lightning): focal loss only slightly better than CE; equal weights beat inverse-frequency weights; ensembles help. — [arXiv 2203.10114](https://ar5iv.labs.arxiv.org/html/2203.10114)

**Winter precipitation-type ML**
- An evidential neural network for four precipitation types (rain, snow, freezing rain, ice pellets) gives calibrated probabilities and epistemic uncertainty from a single model (2025 arXiv preprint; not peer-reviewed). — [arXiv 2512.13899](https://arxiv.org/abs/2512.13899)
- "Probabilistic Forecasting Methods of Winter Mixed-Precipitation Events in New York State Utilizing a Random Forest", *AIES* 2(3), 2023 (AIES-D-22-0080.1). — [AMS page (403)](https://journals.ametsoc.org/view/journals/aies/2/3/AIES-D-22-0080.1.xml). Design and results UNVERIFIED.
- A NCAR SIParCS project found small ECE for rain, snow and freezing rain but larger ECE for ice pellets, the rarest class (informal, not peer-reviewed). — [UCAR SIParCS 2022](https://www.cisl.ucar.edu/siparcs-2022-justin-willson)

### Inferences
- **Few positives.** These systems handle few positives with sampling around objects or events, simple losses and post-hoc calibration, not exotic imbalance losses. This matches the challenger review's verdict. SquallNet's day-level sampling plus Platt calibration is in line with practice.
- **CSI depends on base rate (Lagerquist).** This is the key evidence for why SquallNet's CSI or AP cannot be compared with tornado, fog or hail papers. Raw AP is not comparable across winters either. SquallNet should always print the event rate next to every score.
- **Fair comparisons.** The ProbSevere caveat ("not completely fair": different target and data) is a model for how to describe the SQW and LAMP comparisons. State plainly where the target or inputs differ.
- **Onset focus.** The review's onset/cessation recommendation gives literature backing for SquallNet's choice to score strict onsets and exclude in-event issue times. It is worth Connor reading that paragraph himself.
- **Event counts.** SquallNet has about 237 strict onsets in 5 winters (about 45 per winter). That is smaller than every ML system above, which use thousands of storm objects or dozens of case days with many grid points. Bootstrap CIs and pre-declared endpoints are therefore not optional.

### Gaps
- ProbSevere v3 skill numbers, Gagne 2017 tables and Sobash et al. 2020 were not extracted.
- The NYS precipitation-type RF design is unread (403).
- Lagerquist & Ebert-Uphoff 2022 (CI) was not read.

## Q4. Physics-guided or interpretable ML in weather: monotonic constraints, additive models and explainability evaluation

### Takeaway
Physics constraints in weather ML mostly mean output plausibility (no negative precipitation) or soft loss penalties. Monotonic constraints appear in hydrology (a 2025 HESS flood LSTM). In this session and the 2026-12-02 one, I found no rare-hazard weather paper that builds monotone ingredient functions into the model. The interpretability literature in atmospheric science instead stresses checking explanations. XAI attribution methods often disagree and lack ground truth (Mamalakis et al. 2022), so built-in structure, such as SquallNet's additive log-hazard, is a stronger interpretability claim than post-hoc attribution, if it is shown not to cost skill.

### Cited Findings
- A survey of interpretable ML for weather and climate recommends using explainability to find physics violations, then adding constraints to training or architecture. — [arXiv 2403.18864](https://arxiv.org/pdf/2403.18864)
- Monotone inequality constraints between rainfall, ET, soil moisture and runoff in an LSTM improved accuracy and physical consistency in flood forecasting. — [HESS 29, 5955, 2025](https://hess.copernicus.org/articles/29/5955/2025/)
- ECMWF's AIFS update reports that constraints enforcing physical realism (for example, non-negative precipitation) improve skill. — [arXiv 2509.18994](https://arxiv.org/pdf/2509.18994)
- **Mamalakis, Barnes & Ebert-Uphoff 2022, "Investigating the Fidelity of Explainable Artificial Intelligence Methods for Applications of Convolutional Neural Networks in Geoscience", *AIES*, doi:10.1175/AIES-D-22-0012.1**
  - The fidelity of XAI methods "is difficult to assess and often done subjectively, since there is no ground truth".
  - The authors use synthetic benchmarks with known input–output relations.
  — [arXiv 2202.03407](https://arxiv.org/abs/2202.03407v2); [NOAA IR](https://repository.library.noaa.gov/view/noaa/53972)
- **Chase et al. 2022, "A Machine Learning Tutorial for Operational Meteorology, Part I", *Wea. Forecasting* 37(8), 1509–1529, doi:10.1175/WAF-D-22-0070.1**
  - Aimed at the "black box" perception; covers linear and logistic regression, trees, RF, GBT, naive Bayes and SVM.
  - All code is released as notebooks.
  — [arXiv 2204.07492](https://arxiv.org/abs/2204.07492); [GitHub](https://github.com/ai2es/WAF_ML_Tutorial_Part1)
- Prior notes found that WoFS ML uses isotonic calibration (monotone in the output only), visibility ML uses permutation importance, and composite indices (SNSQ, STP) are hand-built interpretable products. — [Flora et al. 2021](https://arxiv.org/pdf/2012.00679); [Dietz et al. 2019](https://ascmo.copernicus.org/articles/5/101/2019/)
- Explainability tutorial for atmospheric science (ALE, SHAP, permutation importance) (prior notes). — [Flora, McGovern & Handler 2024](https://par.nsf.gov/biblio/10485041-machine-learning-explainability-tutorial-atmospheric-sciences)

### Inferences
- SquallNet's claim, "learned monotone ingredient curves inside a log-additive hazard", has no direct precedent in rare-hazard meteorology as far as two search passes found. Connor should phrase it as "to my knowledge", since absence of evidence after two AI-assisted searches is not proof.
- Mamalakis gives a principled reason to prefer interpretable-by-construction models over post-hoc attributions. Judges may still ask, "do the learned curves match physics, and how certain are they?" Bootstrap bands on the curves (already recommended in the challenger review) answer that.
- The literature's interpretability standard is to show that the explanation is stable and physically plausible. A glass-box comparator (EBM or GAM) is the closest published-style check.

### Gaps
- No search of ECMWF ecPoint or NBM for monotone components.
- I did not find a weather paper that uses Explainable Boosting Machines or monotone GBMs and reports their skill cost.

## Q5. Which works release reusable catalogs or datasets, and how

### Takeaway
Reusable releases in this field are of three kinds:
1. Large ML benchmark datasets with code and weights (TorNet).
2. Supplementary files on institutional repositories (the Schneider PA climatology on PSU Data Commons).
3. Public archives that others build from (IEM SQW/VTEC, MYRORSS/GridRad).

No snow-squall or visibility-onset event catalog was found. AMS requires an availability statement but not open data. A 2025 BAMS audit found data at least partly open in about 75% of AIES/MWR-type articles that produced data, with code shared less often and links broken in about 15% of statements.

### Cited Findings
- **TorNet** (Veillette et al. 2024, arXiv 2401.16437):
  - Full-resolution polarimetric Level-II WSR-88D data sampled from 10 years of reported storm events.
  - The dataset, source code and DL baseline weights are freely available.
  - MIT reports more than 200,000 images, 13,587 of them tornadic.
  — [arXiv](https://arxiv.org/abs/2401.16437); [MIT News](https://news.mit.edu/2024/tornet-ai-dataset-carves-new-paths-tornado-detection-0429). Code location given by secondary reports as github.com/mit-ll/tornet (UNVERIFIED).
- Schneider et al. 2024 supporting files are on PSU Data Commons. — [PSU Data Commons](https://www.datacommons.psu.edu/download/meteorology/schneider-et-al-a-radar-based-10-year-climatology-of-convective-snow-events-in-central-pennsylvania-2024)
- The Lagerquist et al. 2020 paper notes that the radar datasets are available (a footnote says hourly data are publicly available via the Research Data Archive). There is also a UCAR data record for the paper. — [NOAA IR PDF](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf); [UCAR data record](https://data.ucar.edu/ne/dataset/deep-learning-on-three-dimensional-multiscale-data-for-next-hour-tornado-prediction)
- Chase et al. 2022 tutorial: notebooks on GitHub. — [GitHub](https://github.com/ai2es/WAF_ML_Tutorial_Part1)
- AMS policy: an availability statement immediately after the Acknowledgments; data need not be open, but authors must explain how to access them or why they cannot. Embargoes are discouraged. — [AMS data policy](https://www.ams-web.org/data-policy); [AMS availability statement examples](https://ametsoc.org/ams/publications/author-information/formatting-and-manuscript-components/availability-statement-examples) (search summary)
- **Jones, McClung, Fawad & McGovern 2025, "The Observed Availability of Data and Code in Earth Science and Artificial Intelligence", *BAMS*, doi:10.1175/BAMS-D-24-0147.1**
  - About 75% of articles that produced data and had a statement shared at least some data openly.
  - Code was open less often than data in three of four journals.
  - About 15% of statements with links had blocked access.
  — [NSF PAR](https://par.nsf.gov/biblio/10596315-observed-availability-data-code-earth-science-artificial-intelligence)
- The IEM archive holds SQW records (per-WFO counts plotted from it in Lukinbeal 2024; prior notes). — [Lukinbeal 2024](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf)

### Inferences
- A versioned, documented SquallNet onset catalog would fill a real gap. To be judged "reusable" by the standards above, it needs:
  - a DOI'd archive (Zenodo or similar), with label rule, version hash and code;
  - a clear licence;
  - an availability statement that resolves.
  Jones et al. 2025 suggests that broken links and missing code are common failures, so testing the links matters.
- The holdout and live-season parts of any catalog fall under the project's sealing rules until Connor scores them. Releasing the training/development portion first is consistent with those rules.

### Gaps
- SEVIR, WoFS ML datasets and ProbSevere training data releases were not checked.
- I did not confirm whether IEM provides a ready SQW-polygon download beyond its VTEC browser.

## Q6. What research grade looks like in this field: the evaluation and reporting standards these papers meet

### Takeaway
Across the works above, nine standards recur. A study that meets them is comparable with published operational-ML work. A study that misses them invites the objections reviewers raise most often (leakage, strawman baselines, base-rate-inflated scores, no uncertainty).
1. An independent, temporally separated test set.
2. Named physical and operational baselines, tuned fairly.
3. Base-rate-aware probabilistic metrics with event counts printed.
4. Resampling CIs or significance tests that respect day-level dependence.
5. Reliability and calibration evidence.
6. Stratified scores (lead time, region, time of day, mode).
7. Explicit discussion of label bias.
8. Onset-focused scoring where persistence would otherwise dominate.
9. An availability statement, ideally with code and data.

### Cited Findings
- **Temporal independence.**
  - Lagerquist et al. 2020 split by multi-year periods, normalised with training statistics only, and evaluated once on test data. — [NOAA IR PDF](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf)
  - FogNet used independent test years (prior notes). — [FogNet](https://www.weather.gov/media/crp/Kamangir-et-al-2021.pdf)
  - Vorndran et al. 2022: blockwise or random CV inflates scores; use an expanding temporal window. — [Marburg summary](https://lcrs.geographie.uni-marburg.de/lcrs/publications.do?citid=481)
- **Baselines.**
  - MDL compares against persistence and raw HRRR by projection. — [MDL](https://www.weather.gov/media/mdl/pub/lamp_hrrr_ams_new_orleans_1_6_16_final.pdf)
  - WoFS ML uses a tuned UH/NMEP physics baseline. — [Flora 2026](https://arxiv.org/html/2603.20250v1)
  - Lagerquist compares with an operational ML system and states where the comparison is unfair. — [NOAA IR PDF](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf)
  - The HREF RF snowband study scored against the average ensemble member and a threshold-probability model. — [AMiner](https://aminer.org/pub/65243279939a5f408233b2c7/improving-high-resolution-ensemble-forecast-href-system-mesoscale-snowband-forecasts-with-random)
- **Metrics for rare events.**
  - CSI and performance diagrams, with event frequency stated, because CSI depends on frequency. — [Lagerquist 2020](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf)
  - AUC alone is "overly optimistic" for rare events. — [arXiv 2310.16015](https://ar5iv.labs.arxiv.org/html/2310.16015)
  - Area under the performance diagram (normalised), BSS and reliability. — [Flora 2026](https://arxiv.org/html/2603.20250v1)
  - Fixed-frequency-bias comparisons and extremal-dependence scores (Ferro & Stephenson 2011; prior review). — [Exeter repository](https://ore.exeter.ac.uk/repository/handle/10871/8521)
- **Pooling across stations inflates skill.** Hamill & Juras 2006, "Measuring forecast skill: is it real skill or is it the varying climatology?", *Q. J. R. Meteorol. Soc.* 132, 2905–2923, doi:10.1256/qj.06.25.
  - Pooled samples across locations can show positive threat-score, BSS and ROC skill even for random draws from two locations' climatologies.
  — [Croatian bibliography record](https://www.bib.irb.hr/493347); [author preprint archive](https://webarchive.library.unt.edu/web/20090115024627/http:/www.cdc.noaa.gov/people/tom.hamill/skill_overforecast_QJ_v2.pdf) (search summary; abstract-level)
- **Uncertainty and significance.**
  - Bootstrap 95% CIs from 1,000 resamples. — [Lagerquist 2020](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf)
  - Block bootstrap plus permutation tests. — [Flora 2026](https://arxiv.org/html/2603.20250v1)
  - Hamill 1999 (*Wea. Forecasting* 14) resampling tests, applied in later work with one day as the block. Citing papers stress controlling for frequency bias when comparing contingency scores. — [secondary descriptions, NOAA IR](https://repository.library.noaa.gov/view/noaa/28479/noaa_28479_DS1.pdf) (the original paper was not opened; UNVERIFIED details)
  - The LES polygon TA reports statistical significance of the skill differences. — [ER TA 2021-01](https://repository.library.noaa.gov/view/noaa/67502/noaa_67502_DS1.pdf)
- **Calibration.**
  - Isotonic calibration on held-out data with reliability diagrams. — [Flora 2021](https://arxiv.org/abs/2012.00679); [Flora 2026](https://arxiv.org/html/2603.20250v1)
  - Calibrated probabilities with ECE in precipitation-type ML. — [arXiv 2512.13899](https://arxiv.org/abs/2512.13899)
- **Stratification.** Lagerquist breaks scores down by hour and by 100 km cell and warns that cells with few events give large sampling error. — [NOAA IR PDF](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf)
- **Label bias.** McGovern et al. 2023 make label-database bias a central limitation that must be discussed and, where possible, corrected. — [NOAA IR](https://repository.library.noaa.gov/view/noaa/54050)
- **Onset-focused scoring.** McGovern et al. 2023 recommend focusing verification on onset and cessation. — [NOAA IR](https://repository.library.noaa.gov/view/noaa/54050)
- **Operational testing.** McGovern et al. 2023 call for testbed validation. ProbSevere and Lagerquist's wind system were evaluated in the HWT. — [NOAA IR](https://repository.library.noaa.gov/view/noaa/54050)
- **Availability.** AMS requires an availability statement; open code and data are increasingly expected. — [AMS data policy](https://www.ams-web.org/data-policy); [Jones et al. 2025](https://par.nsf.gov/biblio/10596315-observed-availability-data-code-earth-science-artificial-intelligence)

### Inferences
A checklist SquallNet must meet to be comparable. This is my synthesis; it is advice, not text for the paper.

| Standard | What the papers do | SquallNet status (from the brief and the challenger review) | Gap to close |
|---|---|---|---|
| Temporal independence | Year-blocked train/val/test; test used once | Train 2020–23, calibrate 2023–24, G2 2024–25, sealed 2025–26 holdout, frozen live season | Met by design. Keep holdout use to one scoring run |
| Strong, fair baselines | Persistence, raw NWP, physics index, operational guidance, tuned ML | HRRR-VIS, SSP, LAMP, persistence, GBM, SQW | Tune the GBM fairly (the challenger review's #1). Verify the SSP Δθe sign. State where targets differ (SQW ¼ SM; no SQW during WSW/Blizzard warnings) |
| Base-rate-aware metrics | Performance diagram/AUPDC, CSI with event frequency, BSS, reliability; AUC alone discouraged | AP primary, CSI at fixed frequency bias, CORP reliability planned | Print event rate and onset count beside every score. Avoid AUC-only claims |
| Pooling caveat | Hamill & Juras: pooled skill can be inflated by varying climatology | Scores pooled over 207 stations | Add a station-climatology baseline (per-station or per-region event rate) as the "no-skill" reference, or report skill within regions |
| Resampling CIs | 1,000+ bootstrap resamples; day blocks; permutation tests | Paired storm-day bootstrap | Use ≥2,000 resamples for reported intervals (challenger review). Report the number of event days, not only event hours |
| Calibration | Isotonic or Platt on held-out year; reliability diagrams | Platt on 2023–24; calibration-in-the-large | Met; show reliability on log axes |
| Stratification | By lead, hour, region | Planned by horizon | Add frontal vs lake-effect or cellular modes (Schneider modes) and time of day (Rasmussen day/night) as exploratory strata |
| Label-bias discussion | Report-database biases discussed | Label precision 0.62–0.84 from hand checks | Report precision with scores. Discuss the event-rate gap vs climatologies |
| Onset focus | Recommended for persistence-dominated hazards | Strict onsets; in-event issue times excluded | Met; this is a strength worth stating |
| Operational test | HWT testbeds | Frozen live season 2026–27 | Met in spirit; document the run log |
| Availability | Statement; code and data ideally open | Repo plus planned catalog | DOI'd catalog with versioned label rule; check links |

- **Comparability caution.** No published benchmark exists for 0–3 h station squall-onset probability. SquallNet can claim "better than these named baselines on the same data" but cannot claim "beats state-of-the-art X". Lagerquist's base-rate example shows why cross-paper CSI comparisons are invalid.
- **Event counts.** About 45 onsets per winter is similar to FogNet's 67 test events and Flora 2026's 33 test cases. That is a respectable small-sample regime if CIs are shown, but far below ProbSevere-scale samples.

### Gaps
- I did not read full texts of Hamill 1999 or Hamill & Juras 2006. Their procedures are summarised from secondary sources and abstracts.
- No formal community "checklist" paper for weather-ML evaluation was located in this pass. The standards above are inferred from the practice of the papers read.
- AMS pages for several key papers (Colby 2022, HRRR Part II, NYS precipitation-type RF) returned 403, so their designs are unverified.
