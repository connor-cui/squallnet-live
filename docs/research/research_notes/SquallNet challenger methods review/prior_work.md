# Prior work: snow-squall, low-visibility and short-range rare-hazard ML nowcasting (for SquallNet-Live positioning)

Research notes compiled 2026-12-02. Scope: station-based snow-squall / low-visibility forecasting and ML post-processing of convection-allowing models (HRRR, WoFS, HREF). The general method review for monotonic/constrained ML is covered by another agent. Anything not read directly from a primary source is marked UNVERIFIED.

## Q1. Snow squall forecasting: SSP formula and thresholds, SSP verification and variants, NWS Snow Squall Warning verification, NWS Burlington work, ML snow-squall papers

### Takeaway
The Snow Squall Parameter (SNSQ/SSP) comes from a 36-event, three-station composite study (Banacos et al. 2014). Its only published verification is a POD/FAR curve on those same 36 events plus one control winter. That curve shows high false-alarm ratios (0.4-0.5), and many of the false alarms are near misses with visibility under 3 mi. I found no peer-reviewed ML snow-squall forecasting paper and no published Snow Squall Warning POD/FAR/lead-time statistics. SquallNet-Live's station-level, ML-calibrated squall probability therefore appears to fill an empty niche.

### Cited Findings

**Banacos, Loconto and DeVoir (2014): the original SNSQ paper**
- Citation: Banacos, P. C., A. N. Loconto, and G. A. DeVoir, 2014: Snow squalls: Forecasting and hazard mitigation. *J. Operational Meteor.*, 2(12), 130-151, doi:10.15191/nwajom.2014.0212 — [NWS BTV PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- Climatology: 10 years of snow squalls producing surface visibility ≤0.8 km (0.5 mi) with upper troughs and cold fronts at three sites in northern NY and VT. That gave 36 events, 21 of them at KBTV. Median duration of heavy (moderate) snow was 17 (26) min. Median accumulation at KBTV was 2.5 cm (1.0 in). — [same PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- Composite (NARR) findings:
  - All events were on the cyclonic-shear side of a mid/upper jet streak.
  - Surface-based CAPE was small (median <50 J/kg).
  - 0-2 km AGL relative humidity was high.
  - Frontogenesis and strong isallobaric couplets were common.
  - "The presence of CAPE was the best discriminator between the snow squall cases and the control."
  - 69% of events occurred between 1300 and 2300 UTC.
  — [same PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- SNSQ structure (paper text):
  - Three multiplied factors: mean RH in the surface (2 m) to 2 km AGL layer, the surface-to-2 km equivalent potential temperature difference, and the mean surface-to-2 km wind speed.
  - Each factor was calibrated to equal 1.0 at a value between the 25th and 50th percentiles of the squall-event distribution.
  - If either or both of the first two factors are negative, SNSQ is set to zero.
  - SNSQ is "zeroed out" where the 2 m wet-bulb temperature exceeds 1 °C.
  - Lift is assessed separately and is not part of the parameter.
  — [same PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
  - Note: Eq. (1) itself is an image in the PDF and could not be text-extracted. The constants below come from the NWS page in the next item.
- SNSQ formula with constants, as published by NWS: Snow Squall = ((0-2 km mean RH − 60%)/15%) × ((4 − 2km_delta_theta-e)/4) × (0-2 km mean wind / 9 m s⁻¹).
  - Δθe is the change in θe (K) from the surface to 2 km AGL; negative values mean potential instability.
  - Areas with 0-2 km RH <60% are filtered out of the colour-fill plots.
  — [NWS BOX winter diagnostics page](https://www.weather.gov/zbw/zbw_winter_diag); same text at [NWS BIS](https://www.weather.gov/bis/zbw_winter_diag)
  - Consistent with this, the Banacos paper text mentions 9 m/s (18 kt) as a 0-2 km wind percentile value: "was 9 m s-1 (18 kt) and 12.5 m s-1 (25 kt), respectively". The paper text also writes the θe term with absolute-value bars (|Δθe|), and the NWS page uses (4 − Δθe)/4. The sign convention should be confirmed against SPC/AWIPS code before relying on it (UNVERIFIED which form AWIPS/SPC implement).
- SNSQ skill in the paper:
  - Median SNSQ was 1.0 for the 36 squall cases and 0 for the 2005-06 control.
  - POD (all 36 cases) and FAR (2005-06 control) were computed at SNSQ thresholds. Nearly all events are captured at 0.1, and FAR is 0.4-0.5 for SNSQ <1.0.
  - With a 4.8 km (3 mi) visibility threshold instead of 0.8 km, FAR drops to 0.1-0.25. The authors conclude that many false alarms are "near misses" with convective snow showers just above the 0.5 mi threshold.
  - The authors note that "high FARs are a general problem with these types of multivariable parameters". They recommend SNSQ as "a first step" before full diagnosis.
  — [same PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- Snow-squall definition used: mesoscale, visibility ≤0.5 mi, lasting ≤3 h — [search summary of Banacos 2014; see PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)

**Snow Squall Warnings: history, criteria and verification**
- SQW program history: the NWS introduced SQW as an operational demonstration in winter 2017-18, at WFOs including BTV, State College, Blacksburg and Binghamton. It was implemented nationally at all WFOs for winter 2018-19. — [Banacos, DeVoir, Watson, Loconto, Nicosia, AMS R2O extended abstract 5B.3](https://www.weather.gov/media/btv/research/AMS%20R2O%20Conf._Snow%20SquallExtendedAbstract.pdf); [Wikipedia: operational 1 Nov 2018](https://en.wikipedia.org/wiki/Snow_squall_warning)
- SQW issuance criteria, quoted in the R2O abstract: WFOs should issue SQWs when there is radar or satellite indication and/or reliable reports of snow squalls meeting or exceeding "Visibility 1/4SM or less, sub-freezing ambient road temperatures or plunging temperatures along and behind an arctic front sufficient to produce flash freezes, gusty winds and blowing snow." The 61 public survey responses rated the product favourably (8.5 and 8.7 out of 10). — [R2O extended abstract](https://www.weather.gov/media/btv/research/AMS%20R2O%20Conf._Snow%20SquallExtendedAbstract.pdf)
- SQWs are short-fused (about 30-60 min) — [NWS Snow Squall IBW sheet](https://www.weather.gov/media/safety/Snow-Squall-IBW.pdf)
- The NWS has no set SQW wind/gust criterion and relies on forecaster judgment. SQW counts by WFO (Oct 2017 - May 2022) can be plotted from the IEM archive. — [Lukinbeal 2024, JOM 12(2), doi:10.15191/nwajom.2024.1202](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf)
- SQW verification: I found no published POD/FAR/lead-time statistics for Snow Squall Warnings, peer-reviewed or NWS technical report. Searches returned only general NWS verification definitions and winter-storm grade sheets. — [NWS MPX grade summary example](https://www.weather.gov/mpx/24Feb2018grade)

**Later SNSQ verification and variants**
- Capella (University of Wyoming CSTAR, with NWS Cheyenne):
  - Used 3-km HRRR to test SNSQ against surface- and radar-observed squalls at Cheyenne (KCYS) / High Plains.
  - Found SNSQ skilful for squalls driven by convective instability, but weak for dynamically forced squalls (symmetric instability, frontogenesis).
  - Proposed adding dynamic-instability terms such as EPV.
  - A 2022 AMS abstract reports that "a proposed EPV-based parameter better characterizes the environment".
  - The number of seasons differs between summaries: four cool seasons, 2016-17 to 2019-20, in one; five in another (UNVERIFIED which is final).
  — [Capella 2020 Mountain Met handout](https://ams.confex.com/ams/19Mountain/webprogram/Handout/Paper376325/20200706_Capella_MtnMet.pdf); [2022 AMS abstract via ADS](https://ui.adsabs.harvard.edu/abs/2022AMS...10297990C/abstract); [Capella CSTAR SNSQ poster](https://www.ametsoc.org/2021/assets/File/Capella_CSTAR_SNSQ%20.pdf)
  - Note: I could not open these PDFs (redirect, 10 MB limit, empty ADS page). The content above comes from search-result summaries, so treat the details as UNVERIFIED.
- The 2020 Capella presentation reportedly states that 230 SQWs were issued by 29 WFOs in 2019-2020 — UNVERIFIED (search summary only) — [Capella 2020 handout](https://ams.confex.com/ams/19Mountain/webprogram/Handout/Paper376325/20200706_Capella_MtnMet.pdf)
- Lukinbeal (2024), Western Montana climatology: a 20-year climatology (2000-2020) at three ASOS sites (KMSO, KGPI, KBTM) with criteria of gusts ≥26 kt and visibility ≤0.8 km (0.5 mi). It found 74 events, with median heavy (moderate) snow duration of 26 (34) min, and identified three patterns: orographic bands, Pacific cold fronts and Canadian arctic fronts. — [NOAA IR PDF](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf)
- Other regional climatologies cited by Lukinbeal: southern New England (Colby et al. 2022), Midwest (DeVoir and Ondrejik 2008; Pettegrew et al. 2009), Canada (Milrad et al. 2011, 2014) — [Lukinbeal 2024](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf)

**NWS Burlington GitHub repo (nwsmatthewclay/BTV-SnowSquall)**
- The README calls it an "Experimental BTV CWA snow-squall detection/probability project". Only Phase 1 is implemented: a watcher that measures how quickly new KCXX/KTYX NEXRAD Level II volumes arrive from the `unidata-nexrad-level2` S3 bucket.
- The following are listed as planned but not built: Py-ART field extraction, MRMS precipitation type, RAP/MetPy SNSQ, object tracking, and a probability model.
- No ML and no verification numbers yet.
— [GitHub repo](https://github.com/nwsmatthewclay/BTV-SnowSquall)

**ML snow-squall forecasting**
- No peer-reviewed or conference ML snow-squall forecasting paper was found after several searches combining snow squall with machine learning, random forest, neural network, HRRR and AMS. Nearby ML work covers other winter targets:
  - precipitation type with neural networks (AMS 2017) — [AMS 97th abstract](https://ams.confex.com/ams/97Annual/webprogram/Paper311486.html)
  - snow-to-liquid ratio with random forest, applied to HRRR (WAF 2026) — [WAF 41(2)](https://journals.ametsoc.org/view/journals/wefo/41/2/WAF-D-25-0124.1.xml)
  - snowfall prediction combining NWP, observations and ML (AMS 2022) — [ADS](https://ui.adsabs.harvard.edu/abs/2022AMS...10297512K/abstract)
- 2026 snow-squall literature found was about communication, not prediction (virtual-reality risk communication, WCAS 18(4)) — [WCAS](https://journals.ametsoc.org/view/journals/wcas/18/4/WCAS-D-26-0081.1.xml)

### Inferences
- The SNSQ ramps are fixed linear terms calibrated by hand at the 25th-50th percentile of 36 events, with hard zeroing rules. SquallNet's "learned monotonic ingredient functions" are a direct, defensible generalisation of it. The same three ingredients, plus the 2 m wet-bulb gate (Banacos uses 1 °C), are retained, and the shapes and calibration are learned from about 237 events instead of 36.
- Banacos's finding that SNSQ false alarms shrink sharply at a 3 mi threshold is evidence that a model with a trigger and observation-trend term (which SNSQ lacks; "lift is assessed independently") has room to cut FAR. That is the clearest physical story for SquallNet's learned trigger.
- Event-rate sanity check:
  - Banacos found 36 events in 10 years at 3 sites, about 1.2 per site per winter.
  - Lukinbeal found 74 in 20 years at 3 sites, also about 1.2 per site per winter.
  - SquallNet's roughly 45 onsets per winter across 207 stations is about 0.2 per station per winter, roughly 5× lower.
  - Plausible reasons: those studies picked squall-prone sites and only required visibility ≤0.5 mi, while SquallNet requires a transition from ≥3 mi. Lukinbeal also requires gusts ≥26 kt, and the SQW criterion is ¼ mi rather than ½ mi.
  - SquallNet's label documentation should acknowledge and explain this rate difference, since judges may ask about it.
- Because no SQW POD/FAR is published, SquallNet's matched-FAR comparison against SQWs (built from the IEM SQW archive) would be, as far as I found, the first independent quantitative SQW verification. That is a positioning strength, and it is also a reason to describe the method very carefully.

### Gaps
- Exact Eq. (1) typography in Banacos 2014 (image only). Whether SPC/AWIPS implement |Δθe| or signed Δθe was not verified.
- No SQW POD/FAR/lead-time statistics were located. The NWS Performance Management system may hold them (UNVERIFIED; not publicly accessible in my searches).
- The Capella 2021 dissertation and the 2022 EPV parameter formula and skill numbers could not be opened.
- No ML snow-squall paper was found. A search of the 2024-2026 AMS Annual Meeting programs directly on confex was not completed.

## Q2. Visibility ML/statistical forecasting: LAMP visibility, HRRR visibility biases, station ML visibility papers, important inputs, skill for rare low-visibility events

### Takeaway
At 0-3 h, observations and persistence dominate visibility skill. MDL found raw HRRR visibility worse than persistence for the first ~2 h, and LAMP, the LAMP/HRRR meld and persistence nearly tied at 1 h. Model fields add value mainly from about 3-4 h onward. Published station-ML visibility studies (Vienna boosting, FogNet, marine fog) work at base rates of about 1-10%, roughly 100× more common than SquallNet's ~1e-4. They report HSS/PSS around 0.5-0.6 with tuned thresholds, which SquallNet should not expect to match in absolute terms.

### Cited Findings
**LAMP and the LAMP/HRRR meld (MDL)**
- LAMP runs hourly, gives station guidance for 1-25 h, and supports aviation including ceiling/visibility — [Ghirardelli & Glahn 2010 (MDL)](https://www.weather.gov/media/mdl/pub/Ghirardelli_Glahn_MDLsLAMP_2010.pdf); [search summary of MDL docs](https://www.weather.gov/media/mdl/pub/Ghirardelli_Glahn_LAMPforAviation_2011.pdf)
- Glahn, Schnapp, Ghirardelli and Im, "Improved aviation guidance with a LAMP/HRRR meld" (AMS 2016, New Orleans, paper 1.1). Method:
  - REEP (Regression Estimation of Event Probabilities) on cumulative binary predictors, chosen because ceiling and visibility have "violently non-normal distributions".
  - Observations at initial time are included in the regression.
  - Categorical thresholds are chosen so that category bias stays within prescribed limits and, within those limits, threat score (TS) is maximised.
  — [MDL PDF](https://www.weather.gov/media/mdl/pub/lamp_hrrr_ams_new_orleans_1_6_16_final.pdf)
- Meld results:
  - Categorical forecasts "improve over LAMP alone by a substantial amount for projections 4 through 17 hours" (TS), in both cool and warm seasons.
  - Cool-season visibility was verified at <3 mi and <1 mi. TSs are lower for visibility than for ceiling, but the same conclusions hold.
  - At 1 h, LAMP, Meld and persistence are nearly equal. Persistence decays fastest.
  - Uncalibrated HRRR "is not competitive for several hours from start time". In the warm season, HRRR visibility TS is "not as good as persistence" for the first 2 hours.
  — [MDL PDF](https://www.weather.gov/media/mdl/pub/lamp_hrrr_ams_new_orleans_1_6_16_final.pdf)
- Exact TS values are only in figures (not extracted) — [MDL PDF](https://www.weather.gov/media/mdl/pub/lamp_hrrr_ams_new_orleans_1_6_16_final.pdf)
- An earlier MDL verification found LAMP and SREF probabilistic ceiling/visibility more accurate than RUC20 and WRF-NMM ceiling/visibility interpolated to stations — [Ghirardelli & Rudack 2010](https://www.weather.gov/media/mdl/pub/Ghirardelli_Rudack_LAMPvNWP_2010.pdf) (search summary)
- The meld was later extended to the Alaska NBM domain. It reportedly works well for temperature but less well for ceiling/visibility — [MDL Alaska meld note](https://www.weather.gov/media/mdl/pub/lamp_rap_meld_alaska_on-19-1_2_9_20.docx) (search summary, UNVERIFIED detail)

**HRRR visibility diagnostic**
- HRRRv4/RRFS output includes surface visibility, ceiling and blowing-snow effects on visibility as diagnostic fields — [NOAA GSL publication listing (search summary)](https://publications.gsl.noaa.gov/articles/2172)
- A WAF study of HRRR-based blowing-snow visibility diagnostics (12 Wyoming events, 2018-2023) found visibility reductions are overpredicted. It attributes this to assuming a fully erodible snowpack and refines the reservoir-ageing step. — [NOAA IR record from search (exact record UNVERIFIED; one of)](https://repository.library.noaa.gov/view/noaa/65901)
- ASOS snow intensity is derived from visibility, and the visibility-to-snow-rate relationship is "problematic at times" — [WPC HMT seminar, Rosenow 2023](https://origin-west-www-wpc.woc.noaa.gov/hmt/hmt_webpages/seminars/wwe/2024/20231212_Rosenow_Snow_Acc.pdf)
- No peer-reviewed quantification of HRRR surface-visibility bias in falling snow against ASOS was found.

**Station ML visibility studies**
- Dietz, Kneringer, Mayr and Zeileis (2019), Vienna airport, *ASCMO* 5, 101-114, doi:10.5194/ascmo-5-101-2019:
  - Component-wise gradient boosting with a proportional-odds model and tree base learners, forecasting a 4-category low-visibility-procedure state.
  - Inputs were airport observations plus ECMWF HRES/ENS output.
  - Boosting beat persistence and climatology at all lead times and beat ordered logistic regression at most. Obs+NWP was about 10% better than OLR at short leads.
  - Observation-based models beat persistence beyond about +2 h. HRES-based models beat persistence only up to about +2 h.
  - The observed state dominates at +1 h: permuting it worsened performance by about 107%. NWP dew-point depression dominates from +8 h.
  - Severe states occur about 10% of the cold season. No explicit rebalancing was used; uncertainty came from CV plus bootstrap.
  — [ASCMO](https://ascmo.copernicus.org/articles/5/101/2019/)
- Kamangir et al. (2021), FogNet, *Machine Learning with Applications* 5, 100038, doi:10.1016/j.mlwa.2021.100038:
  - A 3D CNN on NAM fields plus MUR SST predicts visibility ≤1600/3200/6400 m at an airport on a Texas barrier island.
  - Training 2009-2017: 8,789 cases, with 145 at ≤1600 m (about 1.6%), 201 at ≤3200 m and 483 at ≤6400 m.
  - Independent test 2018-2020: 2,229 cases, with 67 at ≤1600 m.
  - The decision threshold was chosen to maximise HSS.
  - At 6 h, mean PSS was 0.62 and HSS 0.60 (POD about 0.65). At 12/24 h, scores were 0.51-0.56. FogNet beat HREF on 8 metrics.
  — [NWS CRP-hosted PDF](https://www.weather.gov/media/crp/Kamangir-et-al-2021.pdf)
- Cordeiro, França, Albuquerque Neto and Gultepe (2021), *Atmosphere*: ML visibility/ceiling up to 1 h ahead. Categorical methods were "satisfactory" only up to 15 min for visibility (POD >85%). — [MDPI Atmosphere 12(12) 1657](https://www.mdpi.com/2073-4433/12/12/1657) (search summary)
- Gultepe group, marine fog (Frontiers 2024): the selected predictors were wind speed, RH and dew-point depression. Least-squares boosting was best at 60 min. — [Frontiers in Earth Science](https://www.frontiersin.org/journals/earth-science/articles/10.3389/feart.2023.1321422/pdf) (search summary)
- Two further papers were seen only at abstract level, with no snow focus: a 2026 preprint on METAR-only XGBoost for aviation visibility across climates, and a study of visibility ensemble post-processing with MLP/GBM/RF — [arXiv 2512.16967](https://arxiv.org/pdf/2512.16967); [ResearchGate](https://www.researchgate.net/publication/375049026_Statistical_post-processing_of_visibility_ensemble_forecasts)
- No ML study was found that targets visibility in falling snow or snow squalls at ASOS stations.

### Inferences
- The MDL and Vienna results both say the same thing for SquallNet's 0-3 h window: METAR-trend and persistence features will carry most of the 1 h skill, and HRRR adds value more at 2-3 h. SquallNet should report skill by lead time (f01/f02/f03) and expect HRRR-VIS to trail persistence at the shortest lead.
- LAMP's design is a direct template for a strong baseline at about 207 stations: REEP or logistic regression on binarised predictors, initial observations as predictors, and thresholds chosen to hold bias within limits while maximising TS. LAMP is a regression/MOS system, so it is not built for rare onsets and does not target the onset transition (≥3 mi → ≤0.5 mi).
- Published HSS/PSS of about 0.6 (FogNet) come at base rates about 160× higher than SquallNet's, with thresholds tuned on the test set. SquallNet should report base-rate-aware metrics (AP relative to climatology, or a normalised performance-diagram area as in Flora 2026) rather than comparing raw CSI.

### Gaps
- Numerical TS values for LAMP/HRRR visibility <1 mi at 1-3 h (figures only).
- Formal HRRR visibility-diagnostic documentation (how VIS is computed from hydrometeor mixing ratios) was not retrieved; check the GSL/HRRR documentation.
- Herman & Schumacher's fog/visibility work was not found in this search pass (UNVERIFIED whether it exists as recalled).

## Q3. Short-range rare-hazard ML post-processing (ProbSevere, Gagne/NCAR, CSU-MLP, WoFS ML/Flora): lessons that transfer

### Takeaway
The proven operational recipe has five parts:
- storm-object or neighbourhood features from CAM/radar fields, plus near-storm environment and morphology;
- tree ensembles (RF/GBT);
- a simple physics-based baseline (UH exceedance, NMEP) that ML must beat;
- isotonic calibration;
- performance-diagram verification with bootstrapping.

GBT has become the default: ProbSevere v3 has been operational since August 2025.

### Cited Findings
- **ProbSevere (NOAA/CIMSS)**:
  - v3 consists of four ML models (severe hail ≥1 in, severe wind ≥50 kt, tornado, any-severe) on identified storms. It has been operational at NOAA since August 2025. — [CIMSS ProbSevere v3](https://cimss.ssec.wisc.edu/probsevere/ps)
  - v3 paper: "ProbSevere Version 3: Improved Exploitation of Data Fusion and Machine Learning for Nowcasting Severe Weather", WAF 39(12), WAF-D-24-0076.1. It uses multiplatform, multiscale storm-object tracking plus gradient-boosted decision trees and was trained, validated and tested on 2018-2023. It improved over v2 for most of the US in all seasons, with the largest gains for hail, wind and any-severe and modest gains for tornado. — [AMS](https://journals.ametsoc.org/view/journals/wefo/39/12/WAF-D-24-0076.1.xml); [NOAA IR record](https://repository.library.noaa.gov/view/noaa/67694) (search summary)
  - Earlier versions: WAF 2014 (WAF-D-13-00113.1), 2018 (total lightning; WAF-D-17-0099.1) and 2020 (v2: ProbHail/ProbWind/ProbTor) — [CIMSS citation list](https://cimss.ssec.wisc.edu/probsevere/ps)
  - That v1/v2 used a naive Bayesian classifier is from recall (UNVERIFIED in this pass).
- **Gagne et al. (2017)**, WAF 32(5), 1819-1840, doi:10.1175/WAF-D-17-0010.1: storm-object identification and tracking in convection-allowing ensemble output and radar. ML predicts hail probability and hail-size distribution parameters per storm. ML had higher CSI at most probability thresholds and better reliability for severe and significant hail than other methods. — [NOAA IR](https://repository.library.noaa.gov/view/noaa/48301); [CAPS PDF](https://twister.caps.ou.edu/papers/GagneEtalWAF2017.pdf)
- **Hill, Herman and Schumacher (2020)**, "Forecasting Severe Weather with Random Forests", MWR 148, 2135-2161: RF trained on GEFS reforecast fields plus reports. Tested April 2012 - Dec 2016, the RF outlooks outperform SPC outlooks alone for Days 1-3. — [NOAA IR](https://repository.library.noaa.gov/view/noaa/55526)
  - DOI 10.1175/MWR-D-19-0344.1 is from recall (UNVERIFIED). Medium-range follow-up: [arXiv 2208.02383](https://arxiv.org/abs/2208.02383v1)
- **Flora et al. (2021)**, MWR, doi:10.1175/MWR-D-20-0194.1 (arXiv 2012.00679):
  - WoFS 0-150 min forecasts every 5 min over 81 dates of the 2017-2019 HWT experiments.
  - Ensemble storm-track objects, with predictors from intra-storm state, near-storm environment and storm-track morphology.
  - RF, GBT and logistic regression all discriminated well and were more reliable than a tuned 2-5 km UH-exceedance baseline.
  — [arXiv](https://arxiv.org/abs/2012.00679)
  - Notable for SquallNet: logistic regression was competitive (exact scores not in abstract).
- **Flora, Varga, Potvin and Lang (2026)**, arXiv 2603.20250, WoFS 2-6 h "watch-to-warning":
  - 108 cases (75 train / 33 test) and 1,121 forecasts. 21 WoFS fields were coarsened to 9 km, giving 175 tabular features.
  - Models: HistGradientBoosting (tuned on AUPDC via hyperopt) vs a ~32M-parameter U-Net vs an NMEP baseline (UH >125 m²/s² within 45 km).
  - All three were isotonic-calibrated.
  - Metrics: normalised area under the performance diagram (NAUPDC), normalised max CSI, BSS and reliability, with block bootstrap and permutation tests.
  - Both ML models beat the baseline (p<0.0001 NAUPDC; p<0.001 BSS). HGBT was slightly ahead of the U-Net. The U-Net was the least calibrated.
  - Small search radii (9-18 km) gave little skill in earlier tests.
  — [arXiv](https://arxiv.org/html/2603.20250v1)
- The related-work list in Flora 2026 gives the lineage: Gagne 2017 WAF; Burke 2019 WAF; Loken 2020/2022 WAF; Sobash 2020 WAF; Flora 2021 MWR; Clark & Loken 2022 WAF; Hill 2023 WAF; McGovern 2023 AIES; Schmidt 2024 AIES; Potvin 2024 AIES; Flora 2024/2025 WAF — [arXiv 2603.20250](https://arxiv.org/html/2603.20250v1)
- GBTs are reported to be as skilful as RF but much faster to train (cited prior work, not tested in Flora 2026) — [arXiv 2603.20250](https://arxiv.org/html/2603.20250v1)

### Inferences
- What transfers most directly to SquallNet:
  - Neighbourhood statistics (SquallNet already uses 10/25 km min-VIS and max-REFC; Flora found small radii weak for severe storms, so a 25-50 km option is worth testing).
  - A tuned "physics-only" baseline that ML must beat (the SSP plays the role of UH-exceedance/NMEP).
  - Isotonic calibration on a separate calibration year (SquallNet uses 2023-24).
  - NAUPDC / normalised CSI plus block bootstrap by event-day, which handles rarity and autocorrelation.
- ProbSevere's storm-object tracking from radar is the main capability SquallNet lacks. Radar/MRMS squall objects are also what the BTV repo plans. These are a natural "future work" line, not a freeze-blocker.
- The ML-vs-simple-baseline margins in these papers come from thousands of storm objects. With about 45 events per winter, SquallNet's differences will carry wide bootstrap intervals, so pre-registered endpoints and paired tests matter more than headline gains.

### Gaps
- Exact skill numbers for ProbSevere v3, Gagne 2017 and Flora 2021 were not extracted (figures/tables only, or not fetched).
- The Sobash et al. 2020 WAF (neural network vs surrogate-severe from CAM) details were not fetched.
- Loken et al. RF-on-CAE details were not fetched.

## Q4. Monotonic / physically constrained / interpretable ML in these operational applications

### Takeaway
I found no snow-squall, visibility or severe-weather ML system in this literature that builds monotonic constraints into the model itself. Monotonicity appears only after the fact: isotonic calibration of output probabilities. Interpretability appears as permutation importance and ingredient-based composite indices. SquallNet's learned monotonic ingredient functions are therefore new in this application niche, as far as these searches show.

### Cited Findings
- Isotonic regression (a non-decreasing fit) is used to calibrate GBT/RF/U-Net probabilities in WoFS ML guidance. The constraint is applied to the output after training, not built into the predictor functions. — [Flora et al. 2021 arXiv](https://arxiv.org/pdf/2012.00679); [Flora et al. 2026](https://arxiv.org/html/2603.20250v1)
- A search for monotone-constrained gradient boosting in weather post-processing returned only distributional/boosting post-processing (EMOS-GB, wind-gust ML) with no monotone constraints stated — [arXiv 2412.09583](https://arxiv.org/pdf/2412.09583); [arXiv 2106.09512](https://ar5iv.arxiv.org/html/2106.09512)
- Permutation importance is the standard interpretability tool in station visibility work (Dietz et al. 2019) — [ASCMO](https://ascmo.copernicus.org/articles/5/101/2019/)
- Composite ingredient parameters (SNSQ, STP/SCP) are explicitly hand-built, interpretable products. Banacos notes such composites "do not have physical meaning" by themselves but have diagnostic utility when validated. — [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)

### Inferences
- SquallNet can position itself as "SNSQ with learned shapes": it keeps the operational interpretability and ingredient logic forecasters already trust, and it is built to tackle the high FAR that Banacos documented.
- The ML/constraint literature generally belongs to the other agent's scope. I did not search LightGBM `monotone_constraints` usage in meteorology exhaustively.

### Gaps
- Possible monotone-constrained work in NBM/MDL or in the ECMWF ecPoint system was not checked.

## Q5. Which reported skill comparisons a 207-station, ~45-events-per-winter project could credibly match; most transferable methods

### Takeaway
The closest like-for-like comparator is Banacos 2014: a POD/FAR curve from 36 events against a control winter. SquallNet can reproduce that curve on its own data, using HRRR rather than NARR, and beat it at a matched FAR. The LAMP-style "beat persistence and raw HRRR by lead time" comparison and Flora-style NAUPDC with bootstrap are also matchable. Absolute HSS/CSI from fog/visibility papers are not comparable because base rates differ by about 100×.

### Cited Findings
- Banacos 2014 reports POD (36 events) and FAR (one control winter) vs SNSQ threshold, with FAR 0.4-0.5 below SNSQ 1.0 — [PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- FogNet's independent test had 67 events at ≤1600 m, a sample size similar to SquallNet's holdout winter (~45). Its scores (HSS 0.60, PSS 0.62 at 6 h) used a threshold chosen to maximise HSS — [FogNet](https://www.weather.gov/media/crp/Kamangir-et-al-2021.pdf)
- The LAMP/HRRR meld uses bias-constrained, TS-maximised thresholds and compares against persistence and raw HRRR by projection — [MDL](https://www.weather.gov/media/mdl/pub/lamp_hrrr_ams_new_orleans_1_6_16_final.pdf)
- Vienna boosting found the obs+NWP model about 10% better than OLR at short leads, with persistence hard to beat before about 2 h — [ASCMO](https://ascmo.copernicus.org/articles/5/101/2019/)
- Flora 2026 uses NAUPDC, normalised CSI, BSS, block bootstrapping and permutation tests on 33 test cases — [arXiv](https://arxiv.org/html/2603.20250v1)

### Inferences
- **Credible to match:**
  1. SNSQ POD/FAR curve vs SquallNet at the same FAR (direct successor claim).
  2. Skill by lead time vs persistence and raw HRRR-VIS (MDL pattern). Expect HRRR to trail at f01.
  3. AP/NAUPDC relative to climatology, with event-day block bootstrap (Flora pattern).
  4. Reliability after isotonic or Platt calibration.
- **Not credible to match:** absolute HSS/CSI from fog or airport-visibility papers (base rates of 1.6-10% vs about 1e-4), and ProbSevere/WoFS sample sizes.
- **Most transferable methods:**
  - neighbourhood min/max features of CAM fields;
  - observation-trend predictors at initial time (LAMP, Vienna);
  - a tuned physics-only baseline;
  - isotonic calibration on a held-out year;
  - bias-constrained threshold choice for any categorical output;
  - permutation importance for the interview story.

### Gaps
- No published SQW skill numbers exist to anchor the NWS-warning comparison, so SquallNet must build its own from the IEM SQW archive.
- No published benchmark exists for a 0-3 h station squall-onset probability. A positive result cannot be framed as "beating state-of-the-art X"; only "beating SNSQ, HRRR-VIS, LAMP, persistence and SQWs on the same data" can be claimed.
