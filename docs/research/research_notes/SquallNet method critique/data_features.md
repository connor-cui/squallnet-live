# Data and feature design improvements for SquallNet-Live (ranking and clustered false alarms)

Research notes, 2026-12-02. AI-assisted literature lookup (Claude); every source should be opened and read before it is cited in project writing. "Inference" lines are reasoning by the researcher, not findings from the sources. Project facts are cited to project files.

**Ranked summary (inference, details and sources in the sections below).** Costs assume the current pipeline: HRRR is fetched only for the 286-day sample (84 event, 4 pre-onset, 198 random days), 96 files per day at about 27 MB, about 750 GB in total, and the neighbourhood fields are computed from the same files ([README.md](../../../../README.md), line 85).

| Rank | Change | New download? | Expected gain | Fair-test risk | Verdict |
|---|---|---|---|---|---|
| 1 | Time-lagged HRRR features (previous cycle valid at the same time: spread, trend, agreement) | None (already extracted f01–f04 for every hourly cycle on sampled days) | Medium for ranking; possibly larger for clustered FAs | Low | Do |
| 2 | Regional/domain "regime" aggregates of existing HRRR and METAR fields at issue time | None | Medium to high for clustered FAs | Low, if issue-time only | Do |
| 3 | Hard-negative day stratum: snowy non-event days chosen by a METAR pre-screen, Horvitz–Thompson weights | About 2.6 GB of HRRR per added day (Colab) | High for clustered FAs; little for event-side power | Low if the stratum rule and seed are registered before any fit | Do if Colab time allows; otherwise retrospective |
| 4 | Column derived fields from extracted values (lapse rates, θe differences, gust factor, REFC peakedness, HRRR VIS trend) | None | Low for LightGBM, low to medium for the physics model | Low | Do (cheap) |
| 5 | Advection-matched upstream observations (lead-matched distance along the 0–2 km wind) | None | Low to medium | Low | Try, as one registered variant |
| 6 | Station/region base-rate covariates (continuous climatology, lake-belt flag, region offsets with shrinkage) | Small METAR history if pre-2020 climatology is used | Low to medium | Low if climatology uses only training winters or pre-2020 years | Try; no per-station free intercepts |
| 7 | Frontal diagnostics needing horizontal gradients (850 hPa T advection, frontogenesis, θe gradient) | Full re-extraction (~750 GB re-fetch) | Unknown, plausibly medium | Low | Defer; bundle with any re-extraction |
| 8 | More stations (national snow belt) | Bundled with a re-extraction pass (stations are nearly free once files are fetched) | Highest power per GB of any "more data" option | Medium (domain shift; must keep holdout untouched for new stations too) | Defer to retrospective |
| 9 | More winters (pre-2020) | ~150 GB+ per winter of HRRR plus 1-minute data | Medium power, but HRRR v3 to v4 non-stationarity | Medium | Defer |
| 10 | Radar (MRMS/N0Q) upstream reflectivity | New radar archive | Possibly high for 0–1 h | Low | Defer (not feasible before freeze) |

---

## 1. Regime and day-level features: synoptic pattern, fronts and arctic boundaries, convective mode, storm-day normalization

### Takeaway
The snow-squall literature says the discriminating ingredients are a cold or arctic front with low-level frontogenetic forcing, small but non-zero CAPE, steep near-surface lapse rates and strong low-level flow; the SSP captures convectively driven squalls and misses dynamically forced ones. In severe-weather ML, spatially aggregated environment features matched point features in skill and let models use regime context, which is the cheapest direct attack on false alarms that cluster on a few whole-storm days.

### Cited Findings
- **SSP definition (as already recorded in the project):** SSP = ((mean RH sfc–2 km − 60%)/15%) × ((4 K − (θe(2 km) − θe(sfc)))/4 K) × (mean wind sfc–2 km / 9 m s⁻¹), set to 0 if either of the first two factors is negative or the 2 m wet-bulb temperature is above 1 °C. Source: Banacos, Loconto & DeVoir 2014, *NWA Journal of Operational Meteorology* 2(12), 130–151, DOI 10.15191/nwajom.2014.0212 — [docs/plan.md §13](../../../plan.md); [NWS BTV PDF of the paper](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- The Banacos et al. 10-year climatology and 36-event composite (NARR) found all events in cyclonic-gradient flow, squalls organised along a cold front with **low-level frontogenetic forcing**, modest mixed-layer CAPE and steep near-surface lapse rates; **CAPE was the best single discriminator** between squall cases and controls (search summary of the paper; full text not machine-readable this session) — [NWS BTV PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- The SSP is described by its authors as a situational-awareness tool; values above 1 indicate a favourable environment — [MetEd: Satellite Applications for Winter Weather, Snow Squalls](https://www.meted.ucar.edu/satmet/sat_winter_apps_snow_squalls/print.php)
- NWS conceptual model: the most intense, long-lived squalls are **quasi-linear convective systems near cold/arctic fronts**, with a surface **pressure rise/fall couplet across the front**, the vertical-motion maximum near ~1 km AGL, SBCAPE typically only 50–100 J/kg, and strong 850 hPa background flow (search snippet; the page returned HTTP 403 to the fetch tool) — [VLab: QLCS Snow Squall Conceptual Model](https://vlab.noaa.gov/web/snow-squalls-and-snow-squall-warnings/qlcs-snow-squall-conceptual-model)
- A CSTAR study testing HRRR SNSQ (SSP) on Mountain West cases found it **works as a predictor for convective-instability-driven squalls**, while non-convective squalls are less frequent but "may be captured" by adding **dynamic instability variables** (preliminary conference result) — [Capella et al., AMS 19th Mountain Meteorology Conf. 2020](https://ams.confex.com/ams/19Mountain/webprogram/Paper376325.html)
- A southern New England climatology identified 100 squall events (1994–2018) in four categories (category definitions not seen; attribution to Colby et al. 2022 is from a search snippet and the document was not opened, UNVERIFIED) — [NOAA IR document 69419](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf)
- HRRR snowband verification (3 winters, east of the Rockies): banding frequency resembles observations but with a **significant positive frequency bias** (more bands than observed); case-by-case skill is limited, much of it from **timing errors**; ~30% of forecasts score as well predicted but 69% of cases have at least one skilful lead; authors recommend probabilistic/ensemble use and using HRRR to flag regions of elevated risk rather than exact timing — [Radford, Lackmann & Baxter 2019, WAF 34(5) 1477–1494, DOI 10.1175/WAF-D-19-0089.1](https://repository.library.noaa.gov/view/noaa/60360)
- Spatially averaged GEFS reforecast features gave **similar skill** to the traditional point-based CSU-MLP random forest **and allowed prior-day information** to inform forecasts (medium-range severe weather) — [Hill, Schumacher & Jirak, arXiv 2208.02383](https://arxiv.org/abs/2208.02383)
- CSU-MLP predictors (UFS seminar slides) include APCP, CAPE, CIN, MSLP, PWAT, Q2M, T2M and updraft helicity — [UFS seminar, June 2021](https://ufs.epic.noaa.gov/wp-content/uploads/2021/06/ufs_seminar_jun2021.pdf)
- Tree-interpreter feature contributions were used to diagnose CSU-MLP forecasts in time and space by meteorological feature (Mazurek et al.) — [Dryad dataset, DOI 10.5061/dryad.0rxwdbs7w](https://datadryad.org/dataset/doi:10.5061/dryad.0rxwdbs7w)
- Front detection: Lagerquist & McGovern's CNN on gridded data **drastically outperformed a thermal-front-parameter (TFP; Renard & Clarke 1965) baseline**, but was computationally expensive — [Lagerquist & McGovern 2019, WAF, DOI 10.1175/WAF-D-18-0183.1 (AMS 2019 abstract)](https://ams.confex.com/ams/2019Annual/webprogram/Paper352857.html); classic automated methods compute horizontal Laplacian-type fields of a surface thermal parameter — [Biard & Kunkel 2019, ASCMO 5, 147](https://ascmo.copernicus.org/articles/5/147/2019/)
- Lagerquist, McGovern & Smith (2017) predicted damaging straight-line wind per storm cell up to 90 min ahead from **radar, storm motion, storm shape and near-storm soundings** (431 predictors), comparing logistic regression, elastic net, neural nets, random forests and gradient-boosted trees — [WAF 32(6) 2175–2193, NOAA IR](https://repository.library.noaa.gov/view/noaa/48311); [AMS 2017 abstract](https://ams.confex.com/ams/97Annual/webprogram/Paper316107.html)
- Project facts: false alarms cluster (55% on 5 days) and are not near-misses of real or excluded events (from the task brief); FA analysis is in the project's diagnostic panel (commit a6395bb).

### Inferences
- **Why day-level features should help the clustered FAs.** A station-hour model sees each row in isolation; if a whole storm (for example a widespread synoptic snow with high RH, wind and weak instability) pushes every station's SSP-like ingredients up, the model scores every station on that day. A feature describing the whole regime ("how widespread and how convective is the snow right now") lets the model learn that this regime produces collapse rarely. Hill et al.'s result that spatial averages are as skilful as point features is the closest published support.
- **Concrete regime features computable now from existing data (no re-extraction), all available at HH:20:**
  - Fraction of the ~207 stations (and of the station's region) with HRRR CSNOW = 1, with REFC ≥ 30/35 dBZ, with SSP > 1, with HRRR VIS < 1 mi, for f01–f04 of the issue cycle.
  - Regional mean and 90th percentile of SSP and of each SSP ingredient.
  - Fraction of METAR stations reporting snow, and the regional median visibility, at issue time.
  - The station's SSP minus the regional mean SSP ("is this station anomalous within the storm?"). This is the safe form of "storm-day normalization".
  - **Not allowed:** normalising by the realised day's events or by quantities known only after the issue time. That is leakage and would also be impossible live.
- **Convective-mode proxies from existing neighbourhood fields:** REFC max minus mean (or max/mean) in the 10 and 25 km boxes (cellular or linear convection is "peaky"; stratiform snow is flat), PRATE neighbourhood max/mean, gust factor (HRRR GUST minus 10 m wind, a proxy for convective momentum transport), and CSNOW × REFC peakedness. The QLCS conceptual model and the "CAPE is the best discriminator" composite result both point to the convective/stratiform distinction as the key separator of squalls from ordinary heavy snow.
- **Frontal proxies without horizontal gradients:** a forecast frontal passage can be read from the HRRR time series at the point: f01→f04 change in 2 m and 925 hPa temperature, wind-direction veer, and θe drop. Observed: 1-minute pressure rise and temperature fall at upstream stations (the conceptual model's pressure couplet). True 850 hPa temperature advection, frontogenesis and θe gradient need gradients across the box (section 4).
- **Discrete synoptic classification (k-means/SOM regimes)** is a poor fit: 84 event days spread over k regimes gives very few events per class. Continuous aggregates are preferable.

| Item | Evidence | Expected gain | Cost | Fair-test risk | Verdict |
|---|---|---|---|---|---|
| Regional aggregates and station-minus-region anomalies | Hill et al. 2022; project FA clustering | Medium–high for FA clustering, low–medium for ranking | Code only, ~1 day | Low; issue-time inputs only; choose on training-winter day-blocked folds | Do |
| Convective-mode proxies (REFC/PRATE peakedness, gust factor) | Banacos et al. 2014 (CAPE discriminator); QLCS model | Medium | Code only | Low | Do |
| Point-time-series frontal-passage proxies | QLCS model; Capella 2020 (dynamic forcing) | Low–medium | Code only | Low | Do |
| Gradient-based frontogenesis / T advection | Banacos 2014; Lagerquist 2019 (TFP is a weak baseline) | Unknown | Re-extraction | Low | Defer |
| Categorical synoptic regimes | None found for squalls | Low (too few events) | Medium | Low | Skip |

### Gaps
- No published study found that quantifies how much day-level or regional aggregate features reduce clustered false alarms in a station nowcast; the gain is an inference.
- I could not read the full Banacos et al. text (PDF not machine-readable here), so composite values of frontogenesis, CAPE and lapse rates are not quoted.
- No Northeast-wide, multi-season composite quantifying frontogenesis for arctic-front squalls was found.
- The Colby et al. (2022) categories are unverified.

---

## 2. Advection-aware upstream features (steering-wind travel time; upstream radar or HRRR reflectivity)

### Takeaway
Operational nowcast systems that beat persistence at 0–3 h rely on advection: LAMP advects observed visibility and weather, and ProbSevere and Lagerquist's wind system use tracked storm objects and storm motion. A lead-matched upstream feature (stations whose distance along the 0–2 km wind matches the lead time) is a cheap reformulation of the upstream features that were dropped without loss; upstream reflectivity needs data not on disk.

### Cited Findings
- LAMP visibility/ceiling predictors are GFS MOS probabilities, the latest METAR and **advection model output**; LAMP advects analysed ceiling, visibility, sky cover and present weather (Glahn & Unger 1986) to gain short-range skill; GFS MOS probabilities of obstruction and visibility were the most useful predictors; equations are REEP regressions developed by region — [LAMP visibility paper, AMS 2005](https://vlab.noaa.gov/documents/6609493/7858387/LAMP_vis_paper_AMS2005_final.pdf); [Ghirardelli & Glahn 2010](https://www.weather.gov/media/mdl/pub/Ghirardelli_Glahn_MDLsLAMP_2010.pdf)
- MDL planned LAMP redevelopment with HRRR and MRMS radar inputs (2015 presentation) — [Ghirardelli et al. 2015 slides](https://www.weather.gov/media/mdl/pres/AMSGlahnSymp2015_Ghirardelli_ppt.pdf); HRRR-in-LAMP work — [LAMP/HRRR AMS 2016 paper](https://www.weather.gov/media/mdl/pub/lamp_hrrr_ams_new_orleans_1_6_16_final.pdf) (not opened)
- ProbSevere v3 uses multi-platform, multi-scale **storm-object identification and tracking** to collect storm features, then gradient-boosted trees; trained/validated/tested on 2018–2023; improved over v2 for most of the US, largest gains for hail, wind and any-severe; operational at NOAA in August 2025 — [CIMSS ProbSevere v3](https://cimss.ssec.wisc.edu/probsevere/ps); [Cintineo et al. 2024, WAF (NOAA IR)](https://repository.library.noaa.gov/view/noaa/67694)
- ProbSevere v3 adds GOES-only predictors (0.64 µm reflectance, 10.3 µm BT, GLM flash-extent density) and total lightning — [Cintineo slide deck (Google Slides, from search)](https://docs.google.com/presentation/d/1OhgrpqLku1boli8yWrhx9iCUqOFTcNvNVf_SjKtEJjU/htmlpresent)
- Lagerquist et al. (2017) used **storm motion** and near-storm soundings among predictors for a 0–90 min per-storm wind forecast — [NOAA IR 48311](https://repository.library.noaa.gov/view/noaa/48311)
- QLCS snow squalls carry a surface pressure rise/fall couplet across the front and strong 850 hPa flow — [VLab QLCS conceptual model](https://vlab.noaa.gov/web/snow-squalls-and-snow-squall-warnings/qlcs-snow-squall-conceptual-model)
- The IEM N0Q radar composite archive starts 13 Nov 2010 at 5-minute spacing (project lookup) — [docs/plan.md §13](../../../plan.md)
- **Live-availability fact:** the IEM 1-minute ASOS archive is not real time; it lags 18–36 h or more because of NCEI availability — [IEM 1-minute request page](https://mesonet.agron.iastate.edu/request/asos/1min.phtml); the project's weekly scoring runs about 5 days behind for this reason — [README.md line 109](../../../../README.md)

### Inferences
- **Lead-matched upstream feature (design sketch).** For lead window L (0–30, 30–60, 60–120, 120–180 min) and 0–2 km mean wind vector U (already computed for the SSP), take stations inside an upstream cone (for example ±30° of the upwind direction) whose along-wind distance d satisfies d ≈ |U|·L. Features: minimum visibility, maximum 1-hour visibility drop, maximum pressure rise, maximum temperature fall and "snow reported" among those stations, plus the travel time to the nearest station that already collapsed. At 15–20 m/s, 1–3 h corresponds to roughly 55–215 km upstream, which matches typical ASOS spacing in the domain. This is the station-network analogue of LAMP's advection and ProbSevere's object tracking.
- **Why the earlier upstream drop may not be the last word:** fixed-neighbour upstream features ignore wind direction and speed, so on most hours they point at the wrong stations; a negative result for them does not rule out a lead-matched version. It should still be tested as one registered variant, given the earlier null result.
- **FA relevance:** on a widespread-snow day, the upstream cone will show snow everywhere; the useful signal is a sharp *transition* upstream (visibility drop plus pressure jump), which steady synoptic snow lacks. Combine with the regime aggregates of section 1.
- **Live mismatch check:** observation features in the live model must come from sources available at HH:20 (METAR/SPECI), not the delayed 1-minute archive. If training uses 1-minute trends, the live inputs must be built the same way from what is available live, or train/live skew follows.
- **HRRR reflectivity "upstream along the wind":** the HRRR itself advects its storms, so the station's REFC at f(lead+1) and the 25 km box max already carry much of this; an explicit upstream-sector REFC requires directional box values (re-extraction).

| Item | Evidence | Expected gain | Cost | Fair-test risk | Verdict |
|---|---|---|---|---|---|
| Lead-matched upstream METAR features | LAMP advection; ProbSevere/Lagerquist storm motion | Low–medium (earlier upstream null result) | 1–2 days code, no download | Low | Try as one registered variant |
| Upstream-sector HRRR REFC/VIS | Radford 2019 (timing errors), LAMP | Low–medium | Re-extraction | Low | Defer, bundle |
| Radar (N0Q/MRMS) upstream reflectivity | ProbSevere, LAMP redevelopment plans | Possibly high at 0–1 h | New archive + live feed; not feasible before Dec 15 | Low | Defer |

### Gaps
- No study found that compares travel-time-matched versus fixed-neighbour upstream station features for visibility or snow nowcasting.
- I did not open the ProbSevere v3 paper's full predictor table or skill numbers.
- Whether the live pipeline's observation trends match the training trends (1-minute vs METAR) was not checked in code here; flagged for a code review.

---

## 3. Station climatology and base-rate offsets (per-station or per-region effects, lake proximity) and overfitting risk

### Takeaway
With 237 strict onsets over ~207 stations (about one per station), free per-station intercepts would overfit; LAMP itself develops equations by region. Use continuous station covariates (climatology computed from training winters or pre-2020 METAR, lake-belt exposure, the lake–850 hPa ΔT and fetch rules) and, at most, shrunken region offsets.

### Cited Findings
- 237 strict events after the final lake rule (train 134, calibrate 47, G2 check 56), plus 139 lake-effect events excluded from the strict label — [docs/stages.md line 94](../../../stages.md)
- LAMP ceiling/visibility forecasts use REEP equations **developed on a regional basis** (pooling stations) — [LAMP visibility paper, AMS 2005](https://vlab.noaa.gov/documents/6609493/7858387/LAMP_vis_paper_AMS2005_final.pdf); LAMP v2.7 briefly used station-specific visibility thresholds (16 Sep–9 Oct 2025), then reverted to national thresholds — [docs/plan.md §13](../../../plan.md)
- Lake-effect rule of thumb: lake-surface minus 850 hPa temperature of at least ~13 °C (about dry adiabatic over that layer), with longer fetch increasing the chance and intensity of lake-effect snow (Niziol 1987; Niziol et al. 1995) — [Univ. at Albany course notes](https://www.atmos.albany.edu/facstaff/landin/f311/Lakesnow.html); [Hegyi, OU REU 2008](https://reu.caps.ou.edu/reu08/finalpapers/Hegyi-finalpaper.pdf); NWS Duluth gives the threshold as "13 F", probably a units typo — [NWS DLH lake snow](https://weather.gov/dlh/lakesnow)
- The project's lake surface temperature comes from HRRR TMP:surface at lake points (GLSEA was unreachable) — [README.md line 81](../../../../README.md)
- The King & Zeng intercept-bias result: the bias depends on the event proportion and sample size, so it is largest where events are fewest (as at the station level) — [King & Zeng 2001, Political Analysis 9(2) 137–163](https://gking.harvard.edu/publication/logistic-regression-in-rare-events-data/); [explanation](https://www.r-bloggers.com/2018/06/bias-adjustment-for-rare-events-logistic-regression-in-r/amp/)

### Inferences
- **Per-station intercepts:** with ~1 event per station (many stations with 0 in training), a free intercept for each station is just memorising which stations had events in 2020–23, which will not repeat in 2024–25 or live. Do not add.
- **Safer covariates (all static or slowly varying, computable before any model output):**
  - *Station visibility climatology:* fraction of winter hours with METAR visibility < 1 mi and frequency of rapid drops, per station. Pre-2020 METAR winters are outside every split, so a climatology from, say, 2014–2020 is fair-test-safe and cheap (IEM `asos.py`, 1 request per second; project lookup in [docs/plan.md §13](../../../plan.md)). This also absorbs sensor and siting differences.
  - *Lake exposure:* distance to the nearest Great Lake shoreline upwind, and a lake-belt flag derived from the training-winter locations of the 139 excluded lake-effect events (training winters only).
  - *Lake instability:* lake-surface minus 850 hPa temperature and an over-lake fetch proxy along the 850 hPa wind direction, both from already-extracted HRRR fields; useful mainly to *lower* scores where low visibility is lake-effect (excluded from the label) rather than a squall.
  - *Elevation and region* (by WFO or a few climate regions).
- **Region offsets with shrinkage:** in LightGBM, region as a categorical with a strong `min_data_per_group`/`cat_smooth`; in the physics model, a small additive region term with an L2 penalty. With ~6 regions and ~20–40 events each, the offset is estimable; it should be checked on day-blocked folds, not on the G2 winter.
- **Overfitting check:** compare the station-level calibration (observed vs predicted events per station, pooled across the development folds) before and after adding the covariates; any gain that appears only in training winters is memorisation.

| Item | Evidence | Expected gain | Cost | Fair-test risk | Verdict |
|---|---|---|---|---|---|
| Per-station free intercepts | King & Zeng (small-sample bias) | Negative (overfit) | Low | Medium (memorises training stations) | Skip |
| Station visibility climatology (pre-2020 METAR) | LAMP regional/station experience; inference | Low–medium | Small METAR download | Low | Try |
| Lake exposure, lake–850 ΔT, fetch | Niziol rules | Low–medium (mainly FA suppression in lake belts) | Code only | Low | Try |
| Shrunken region offsets | LAMP regional equations | Low | Code only | Low | Try |

### Gaps
- No published example found of random-effect or target-encoded station offsets for a rare-event station nowcast with ~1 event per station; the recommendation follows from statistical reasoning.
- Whether the lake–850 ΔT and fetch features help is untested here; the FAs are reported as not near excluded lake events, so their effect on the clustered FAs may be small.

---

## 4. Cheap derived HRRR fields, SSP variants, HRRR reflectivity and visibility trends, time-lagged HRRR as uncertainty

### Takeaway
Many useful derived quantities (layer lapse rates, θe differences over sub-layers, gust factor, VIS and REFC trends, SSP sub-products) can be computed from the 42 fields already extracted. Time-lagged HRRR members are free: each valid time already has forecasts from several consecutive cycles on disk. The literature finds time-lagged HRRR ensembles underdispersive but useful, and HRRR banding has a high frequency bias with timing errors, which favours "agreement across cycles" features.

### Cited Findings
- Extracted HRRR fields: T, Td and wind at 1000/925/850/700 hPa, 2 m and 10 m fields, VIS, GUST, REFC, CSNOW, PRATE (42 fields, about 38.5 MB per forecast hour) — [docs/plan.md](../../../plan.md) (line 34)
- Each hourly issue uses the previous hour's cycle, f01–f04 (96 files/day on sampled days) — [README.md lines 83–85](../../../../README.md)
- HRRR v4 became operational with the 12 UTC run of 2 December 2020 — [docs/plan.md §13](../../../plan.md)
- Time-lagged ensembles are often **underdispersive**; the HRRR-TLE uses spatial filtering and post-processing to widen spread and improve reliability — [NOAA IR 47684](https://repository.library.noaa.gov/view/noaa/47684); [Jirak et al. SLS 2018 HRRR-TLE poster](https://ams.confex.com/ams/29SLS/webprogram/Handout/Paper348703/jirak_sls18_hrrr-tle_poster.pdf)
- In SFE 2018, HRRR time-lagged ensembles fared well in subjective ratings, often outperforming the formal HRRRE; WoFS was rated above HRRR-TLE variants in SFE 2019 — [Roberts et al. AMS 2020 handout](https://ams.confex.com/ams/2020Annual/webprogram/Handout/Paper368157/ams20-roberts-wofshrrrtl.pdf); [NOAA IR 47684](https://repository.library.noaa.gov/view/noaa/47684)
- MDL's LAMP/RAP meld for Alaska uses **3-lag RAP MOS** forecasts plus current observations and LAMP probabilities as its inputs, i.e. an operational use of time-lagged model guidance — [MDL ON 19-1 (docx)](https://www.weather.gov/media/mdl/pub/lamp_rap_meld_alaska_on-19-1_2_9_20.docx)
- HRRR snowbands: positive frequency bias, skill limited mainly by timing; better used probabilistically — [Radford et al. 2019](https://repository.library.noaa.gov/view/noaa/60360)
- SSP works best for convectively driven squalls; dynamic forcing variables suggested for others — [Capella et al. 2020](https://ams.confex.com/ams/19Mountain/webprogram/Paper376325.html)

### Inferences
- **Time-lagged features (rank 1, no download):** for valid time V, cycles C−1 (issue cycle, f01–f04) and C−2 (its f02–f05; only f02–f04 are on disk, so coverage of the last lead window needs care) and C−3 give 2–3 members for most lead windows. Features: member mean and spread of REFC, VIS, SSP and CSNOW; the fraction of members with VIS < 1 mi or REFC ≥ 35 dBZ; the cycle-to-cycle change ("is the HRRR trending toward a squall?"). On the FA days, a convective band that the HRRR keeps placing differently from run to run will show large spread and low agreement; the model can learn to discount it. Data availability: all members are older than the issue cycle, so they exist live at HH:20.
- **Caveat:** HRRR-TLE spread is underdispersive, so spread should be a feature for the model to weight, not a calibrated uncertainty. Check that the sampled days contain the consecutive cycles needed: on a day boundary the C−2/C−3 cycles fall on the previous day, which is only extracted if that day was sampled (pre-onset stratum covers some; inference, verify in `hrrr_tasks.csv`).
- **Column derived fields from extracted values (rank 4):**
  - Lapse rates sfc–925, 925–850, 850–700 hPa (the SSP uses only the sfc–2 km θe difference).
  - θe(925) − θe(2 m) as a ~0–1 km version of the SSP instability term; minimum θe lapse across sub-layers.
  - Gust factor: HRRR GUST minus 10 m wind speed.
  - HRRR VIS trend f01→f04 and minimum VIS over f01–f04; REFC max over f01–f04 and its timing.
  - SSP sub-products with relaxed thresholds (each factor separately and pairwise, without the zero clamp), so the model can see "near-squall" ingredients; the clamp currently throws away information on how far each ingredient is from its threshold.
  - Wet-bulb 0 °C proximity (already an SSP condition) as a continuous margin.
  - For LightGBM, trees can approximate some of these from raw inputs, so gains will be smaller than for the physics model, whose structure fixes which combinations it can form.
- **Gradient-based fields (rank 7):** 850 hPa temperature advection (−V·∇T), Petterssen frontogenesis, |∇θe| at 925/850 hPa, and the TFP all need horizontal differences. If the extraction stored only box mean/max, they need a re-extraction pass that saves 4 directional points (N/S/E/W at 10 and 25 km) or small subgrids. Re-fetch is about 750 GB, a few Colab hours per the README (throughput UNVERIFIED). Bundle with stations and upstream-sector fields in one pass, after the freeze.

| Item | Evidence | Expected gain | Cost | Fair-test risk | Verdict |
|---|---|---|---|---|---|
| Time-lagged HRRR mean/spread/agreement | HRRR-TLE papers; LAMP/RAP 3-lag meld; Radford 2019 | Medium | Code only (check cycle coverage) | Low | Do |
| Column derived fields and unclamped SSP factors | Banacos 2014; Capella 2020 | Low (LightGBM) / low–medium (physics model) | Code only | Low | Do |
| VIS/REFC trends over f01–f04 | Radford 2019 (timing errors) | Low–medium | Code only | Low | Do |
| Gradient fields (frontogenesis, T advection, θe gradient) | Banacos 2014; Lagerquist 2019 | Unknown, plausibly medium | Re-extraction (~750 GB) | Low | Defer, bundle |

### Gaps
- No verification of HRRR SSP for Northeast/Great Lakes squalls was found (only preliminary Mountain West results).
- No published skill numbers for HRRR time-lagged spread as a predictor of winter convective hazards were found; the evidence is from warm-season SFE ratings.
- Whether the box statistics already include anything directional was not checked in code; this decides whether gradient features need re-extraction.

---

## 5. More data: more winters, more stations, and the event-sampling design

### Takeaway
For rare events, statistical power comes almost entirely from the number of events; extra non-events add little unless they are *informative* negatives. The cheapest high-value change is to sample the non-event days that look like squall days (snowy, windy, unstable) with known inclusion probabilities. More stations give more events per GB than more winters, because download cost is per file, not per station, but both need a re-extraction pass and are retrospective work.

### Cited Findings
- King & Zeng: standard logistic regression can underestimate rare-event probabilities; common data collection is inefficient for rare events; case-control (choice-based) sampling with **prior correction** or **weighting** recovers population probabilities — [King & Zeng 2001](https://gking.harvard.edu/publication/logistic-regression-in-rare-events-data/); [PDF](https://dash.harvard.edu/bitstream/handle/1/4125045/relogit%20rare%20events.pdf)
- "If there are few 1's, additional 0's have little influence on the estimation" — [Arnold, Bayesian notes, Rare Events](https://jrnold.github.io/bayesian_notes/rare-events.html)
- **Local case-control sampling** uses a pilot estimate to preferentially keep examples whose response is conditionally rare given features (an accept–reject scheme); it is consistent under misspecification when the pilot is, unlike standard case-control; with a correct model its asymptotic variance is exactly twice that of the full-data fit; it outperformed standard case-control on simulated and real data — [Fithian & Hastie 2014, Ann. Statist. 42(5) 1693–1724, DOI 10.1214/14-AOS1220](https://arxiv.org/abs/1306.3706)
- IEM 1-minute ASOS archive: NCEI data from many sites back to 2000 for some stations, best-effort ingest of a mostly undocumented format — [IEM 1-minute page](https://mesonet.agron.iastate.edu/request/asos/1min.phtml); [IEM news item](https://www.mesonet.agron.iastate.edu/onsite/news.phtml?id=1407)
- IEM has no 1-minute visibility for November–December 2020, so the first catalogued onset is 2021-01-01 (coverage gaps exist even in recent winters) — [README.md line 83](../../../../README.md)
- Current sample: 84 event days + 200 random days (40 non-event days per winter, seed 20261127), later 2 pre-onset days added; ~27,456 HRRR files, ~750 GB — [docs/label_freeze.md](../../../label_freeze.md); [docs/stages.md](../../../stages.md); [README.md line 85](../../../../README.md)
- HRRR v4 started 2 Dec 2020; earlier winters are HRRR v3 or older — [docs/plan.md §13](../../../plan.md)

### Inferences
- **Why the FA days are probably under-sampled negatives.** 40 random non-event days per winter out of ~150 means each random day carries a weight of about 3; most random days are dry, so the training set contains only a handful of "snowy, windy, unstable, but no squall" days. The model has had few chances to learn that such regimes do not collapse visibility, and one such day in evaluation carries a large weight, which also makes the FA statistic noisy. (Inference: check how many of the 5 FA days are random-stratum days and their weights.)
- **Recommended design: a hard-negative stratum.** Before any new fit, register a rule using data that exist for all days without HRRR, e.g. "non-event day with snow reported in METAR at ≥ N stations and regional max 10 m wind ≥ X", and sample those days at a higher rate (or all of them) with a fixed seed. Weight each day by 1/(inclusion probability) (Horvitz–Thompson). This is standard stratified case-control sampling; it keeps probabilities unbiased after weighting and spends the HRRR budget on the informative negatives. The local case-control variant (pilot model selects days) is more efficient but needs a pilot fit from other folds to avoid leakage; the METAR rule is simpler to defend.
- **Cost:** about 2.6 GB of HRRR per added day (96 files × 27 MB). 30 extra hard-negative days per development winter ≈ 4 winters × 30 × 2.6 GB ≈ 310 GB, a Colab session or two at the README's estimate (UNVERIFIED). The holdout winter's sample was already drawn with the old design ([results/holdout_prep_record.md](../../../../results/holdout_prep_record.md)); the holdout must not be redrawn, so the new stratum must change only training data, and the evaluation weights must stay consistent with each winter's own design.
- **More stations vs more winters (power per GB):**
  - *More stations:* point extraction from files already fetched costs CPU, not download. Adding, say, 100 snow-belt stations in the Upper Midwest during a re-extraction pass adds events in proportion to station-hours for no extra download, but brings regime and climate shift (more plains blizzards and blowing snow), new label hand checks, and new 1-minute downloads. The holdout winter's data for new stations must stay unopened.
  - *More winters:* each pre-2020 winter needs ~57 sampled days × 2.6 GB ≈ 150 GB of HRRR plus 1-minute downloads, gives roughly 40–60 more events (if the event rate is similar), but on HRRR v3 or older, so the HRRR inputs are non-stationary relative to v4 and to the live season. Usable for a retrospective model, risky for the frozen one.
  - Events, not station-hours, determine power; doubling non-event rows changes little (King & Zeng; Arnold).
- **Fair-test status:** all of this is development-winter data. Adding training days changes the training set, so a model trained on it is a new registered variant, compared to v1 on the same day-blocked folds; it cannot replace the frozen live model mid-season (project rule).

| Item | Evidence | Expected gain | Cost | Fair-test risk | Verdict |
|---|---|---|---|---|---|
| Hard-negative day stratum (METAR pre-screen, HT weights) | King & Zeng 2001; Fithian & Hastie 2014 | High for FA clustering; low for event-side power | ~2.6 GB/day HRRR; ~300 GB for 30 days/winter | Low if registered before fits; holdout sample unchanged | Do (if time before freeze), else first retrospective item |
| More random non-event days | King & Zeng; Arnold | Low | 2.6 GB/day | Low | Skip |
| More stations (snow belt) | Power ∝ events | Medium–high (retrospective) | Re-extraction pass + 1-minute downloads + hand checks | Medium | Defer, bundle |
| More winters (pre-2020) | Power ∝ events; HRRR version change | Medium, with non-stationarity | ~150 GB+/winter + label work | Medium | Defer |

### Gaps
- The pre-2020 1-minute *visibility* coverage for the project's stations was not checked; the IEM says "some stations" back to 2000 and recent winters have gaps.
- The AWS HRRR archive start date and HRRR v3 field availability for older winters were not verified this session.
- Colab throughput for re-extraction is UNVERIFIED (README).
- Whether the 5 FA days are random-stratum days (and their weights) is a project-data check, not answered here.

---

## 6. CPU-feasible feature-importance and redundancy checks (grouped permutation importance, SHAP on LightGBM)

### Takeaway
On correlated meteorological features, single-feature permutation importance is unreliable; Flora et al. found SHAP-type methods more faithful until correlated features were reduced, after which permutation importance was most faithful. The practical recipe is: cluster correlated features, then run grouped permutation (or drop-group refits) on day-blocked held-out folds with a tail-sensitive metric, plus TreeSHAP on LightGBM restricted to hits and FA-day rows.

### Cited Findings
- Flora, Potvin, McGovern & Handler (2022): before dimensionality reduction, SHAP, LIME, ALE variance and LR coefficients were generally **more faithful than permutation importance** because of correlated features; after reducing correlated features, **traditional permutation importance became the most faithful**; limiting correlated features reduced ranking uncertainty by a factor of 2–10 (WoFS severe-weather and other datasets; arXiv preprint) — [arXiv 2211.10378](https://arxiv.org/abs/2211.10378); Part 1 — [arXiv 2211.08943](https://arxiv.org/abs/2211.08943)
- Permuting a feature that is correlated with others forces the model to **extrapolate** into unrealistic combinations, which distorts importance (Hooker, Mentch & Zhou; authors from memory, not checked on the page) — [arXiv 1905.03151](https://arxiv.org/abs/1905.03151)
- Tree interpreter / feature-contribution analysis applied in time and space to CSU-MLP forecasts — [Mazurek et al., Dryad](https://datadryad.org/dataset/doi:10.5061/dryad.0rxwdbs7w)
- TreeSHAP computes exact SHAP values for tree ensembles in polynomial time, including interaction values — Lundberg et al. 2020, *Nature Machine Intelligence* 2, 56–67, DOI [10.1038/s42256-019-0138-9](https://doi.org/10.1038/s42256-019-0138-9) (from prior knowledge; not fetched this session)
- Grouped permutation importance for blocks of correlated variables — Gregorutti, Michel & Saint-Pierre 2015, *Computational Statistics & Data Analysis* 90, 15–35, DOI [10.1016/j.csda.2015.04.002](https://doi.org/10.1016/j.csda.2015.04.002) (from prior knowledge; not fetched this session, UNVERIFIED)
- The project's evaluation uses a paired storm-day bootstrap with event/non-event day strata, 2,000 resamples — [results/challengers/protocol.md](../../../../results/challengers/protocol.md)

### Inferences
- **Recipe (fits in 5.8 GB RAM):**
  1. *Redundancy map:* Spearman correlation on a 200k-row subsample, hierarchical clustering at |ρ| ≥ 0.8; define groups by family as well (HRRR thermodynamic, HRRR precip/VIS/REFC, neighbourhood, METAR trends, upstream, SSP ingredients, new regime aggregates, time-lagged).
  2. *Grouped permutation importance:* on held-out day-blocked folds within the training winters (and optionally the calibration winter), permute whole groups **by day** (shuffle a day's block of rows with another day's) so within-day structure is preserved; score the drop in average precision and in the top-1% hit rate. Repeat 5–10 times; report the spread. LightGBM prediction on ~1.2 M rows is seconds, so this is cheap.
  3. *Drop-group refits* for the top 3–4 groups with LightGBM (minutes each) to separate "important" from "replaceable".
  4. *TreeSHAP* on all positive rows, all rows from the top FA days, and a 50k random sample of negatives (float32; ~200 features × 100k rows ≈ 80 MB of SHAP values). Compare mean |SHAP| on FA-day rows vs hit rows: features that push FA-day rows up are the candidates for regime correction.
  5. *Physics model:* the same grouped permutation works on it; also inspect each learned monotone ingredient curve on FA days vs hit days.
- **Pitfalls:** do all importance work on development folds, never on the G2 winter after it has been used for a model choice, and never on the holdout. Importance computed on the same rows the model was trained on overstates the importance of features LightGBM overfits (station-like features especially).
- **Interpretation for the interview:** grouped importance answers "which kinds of information matter", which is easier to defend than a ranking of 200 correlated columns.

| Item | Evidence | Expected gain | Cost | Fair-test risk | Verdict |
|---|---|---|---|---|---|
| Correlation clustering + grouped (day-block) permutation | Flora et al. 2022; Hooker et al. | Diagnostic (guides feature work) | Minutes–hours on CPU | Low on development folds | Do |
| Drop-group LightGBM refits | Standard practice | Diagnostic | ~10 min per group | Low | Do for top groups |
| TreeSHAP on hits vs FA-day rows | Lundberg et al. 2020; Mazurek et al. | Diagnostic for FA regimes | Minutes | Low | Do |
| Single-feature permutation on raw correlated features | Flora et al. (unfaithful) | Misleading | Low | Low | Skip |

### Gaps
- Flora et al. is an arXiv preprint (peer-review status not shown on the page); the grouped/multipass permutation details are in the full PDF, not read.
- Gregorutti et al. and Lundberg et al. citations are from prior knowledge and were not fetched this session; verify before citing.
- No published example of day-block permutation for station nowcasts was found; it is a design inference that matches the project's storm-day bootstrap.
