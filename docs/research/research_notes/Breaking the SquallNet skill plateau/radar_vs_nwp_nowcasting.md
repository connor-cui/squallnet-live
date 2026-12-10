# Observation-based nowcasting (radar extrapolation, Lagrangian persistence, deep learning) versus NWP at 0–3 h, with emphasis on winter precipitation and narrow bands

Research notes compiled 2026-12-10 (AI-assisted research, Claude). These are notes for a report writer, not project results. Items marked UNVERIFIED were not confirmed against a primary source in this session. Several AMS and Nature full texts returned HTTP 403 or login redirects, so some figures come from abstracts, search-engine summaries or citing papers. Each such case is marked.

## Q1. Where does radar extrapolation beat NWP (HRRR), where is the crossover lead time, and what does scale-dependence imply for 5–20 km squall bands?

### Takeaway
In the published HRRR comparisons, which are mostly summer convection, simple radar extrapolation beats HRRR for roughly the first 2 h. The crossover falls at about 2–4 h, depending on the case, the region, the spatial scale and whether the model assimilates radar. How long extrapolation stays useful depends strongly on scale: small scales (under about 35 km) decorrelate within tens of minutes to about an hour, while large organized systems persist for hours. A 5–20 km squall band therefore sits in the fast-decorrelating range unless it is tied to a larger, longer-lived feature such as an arctic front.

### Cited Findings
- **Wilson, Megenhardt & Pinto (2020), MWR 148(12), 4783–4798, "NWP and Radar Extrapolation: Comparisons and Explanation of Errors."** Summer 2017, Colorado Front Range, HRRRv2 against extrapolation of KFTG WSR-88D data.
  - Short-range HRRR precipitation nowcasts were less skillful than radar extrapolation at a 120 km spatial scale. — [UCAR IMPACTS listing](https://impacts.ucar.edu/en/publications/nwp-and-radar-extrapolation-comparisons-and-explanation-of-errors/); [UCAR data record](https://data.ucar.edu/dataset/nwp-and-radar-extrapolation-comparisons-and-explanation-of-errors)
  - A search-engine summary of the same paper says HRRRv2 was more skillful for rain amounts beyond about 2 h within 60 km of KFTG. That summary also says the paper cites an earlier HRRR study without radar data assimilation that put the crossover near 4 h, and later work with radar assimilation that improved HRRR. UNVERIFIED: the full text returned 403, and the 60 km and 120 km figures may refer to different analyses. — [MWR article page](https://journals.ametsoc.org/view/journals/mwre/148/12/MWR-D-20-0221.1.xml)
  - HRRR precipitation amounts were off by more than a factor of 2 about 50% of the time. The authors blame overestimates in stratiform events on the data assimilation possibly treating the radar bright band as heavier precipitation aloft. They blame underestimates on the model failing to resolve low-level convergence along small, narrow boundaries. — [UCAR IMPACTS listing](https://impacts.ucar.edu/en/publications/nwp-and-radar-extrapolation-comparisons-and-explanation-of-errors/)
- **Hwang, Clark, Lakshmanan & Koch (2015), WAF 30(5), 1201–1217.**
  - Abstract, read from the NOAA repository PDF: because of model spin-up, relatively simple extrapolation beats HRRR on average at 0–2 h. Nowcasting systems therefore weight extrapolation heavily at 0–2 h and shift toward NWP later. Their "salient cross dissolve" blend significantly improved on linear cross-dissolve and on HRRR at 2–5 h, scored on echo-top heights of at least 18 dBZ with neighborhood methods. — [NOAA IR PDF](https://repository.library.noaa.gov/view/noaa/32133/noaa_32133_DS1.pdf); [WAF abstract](https://journals.ametsoc.org/doi/abs/10.1175/WAF-D-15-0057.1)
  - The paper's introduction notes that extrapolation is "oftentimes quite skillful at 1–2-h lead times" but cannot depict initiation, dissipation, or changing intensities and motions. — [NOAA IR PDF](https://repository.library.noaa.gov/view/noaa/32133/noaa_32133_DS1.pdf)
- A practitioner review says Mandapaka et al. (2012) found extrapolation more skillful up to about 2.5 h. The same review says the exact crossover depends on local weather and on the radar network's range. (Secondary source.) — [Water NZ 2019 conference paper](https://www.waternz.org.nz/Attachment?Action=Download&Attachment_id=3956)
- **Germann & Zawadzki, scale-dependence of predictability.**
  - The series is: Part I, methodology (MWR 130, 2859–2873, 2002); Part II, probability forecasts (JAM 43, 74–89, 2004); Part III, the MAPLE operational implementation (Turner, Zawadzki & Germann 2004); Part IV, limits to prediction (Germann et al. 2006). — [MeteoSwiss Part I page](https://www.meteoschweiz.admin.ch/service-und-publikationen/publikationen/wissenschaftliche-publikationen/peer-reviewed/scale-dependence-of-the-predictability-of-precipitation-from-continental-radar-images-part-i-description-of-the-methodologymon-wea-rev-130-12-2859-2873-doi-10-1175-1520-0493.html); [MeteoSwiss Part II page](https://www.meteosuisse.admin.ch/services-et-publications/publications/publications-scientifiques/peer-reviewed/scale-dependence-of-the-predictability-of-precipitation-from-continental-radar-images-part-ii-probability-forecastsj-appl-meteor-43-74-89.html)
  - Conference paper (Germann & Zawadzki, AMS 31st Radar Conference, 2003): in one large case (domain 2720 km on a side, precipitation area about 6×10^5 km², 30 July 1998), correlation fell below 1/e after roughly 4 h for Eulerian persistence, 7 h for Lagrangian persistence, and 8 h for Lagrangian persistence low-pass filtered at a 64 km cutoff. "Lagrangian persistence on large scales" had significant skill for several hours. This is a single, very large-scale case. — [AMS confex 64495](https://ams.confex.com/ams/32BC31R5C/techprogram/paper_64495.htm)
  - A 2014 review defines lifetime as the time for a given scale to decorrelate to 1/e in coordinates moving with the precipitation. It says lifetime increases with scale and becomes more case-dependent at larger scales, citing the 1,424-hour US composite in Germann et al. (2006). — [HESS 2014 (18, 4671)](https://hess.copernicus.org/articles/18/4671/2014/hess-18-4671-2014.pdf) (manuscript also at [HESS preprint](https://hess.copernicus.org/preprints/11/7733/2014/hess-2014-284-manuscript-version2.pdf))
- **Mandapaka et al. (2012), JAMC 51(5).** On high-resolution composite radar, Lagrangian lifetimes exceeded Eulerian ones and grew as spatial and temporal resolution coarsened. One summary figure gives lifetimes of about 14–15 min (Eulerian) and 20–21 min (Lagrangian) for that study's fine-resolution setup. — [JAMC 2012](https://journals.ametsoc.org/view/journals/apme/51/5/jamc-d-11-069.1.xml)
- **pySTEPS GMD paper (Pulkkinen et al. 2019).** Small scales (0–35 km) have short lifetimes; larger scales have lifetimes over 2 h. In the AR(2) cascade model, predictability loss usually appears only after about 2 h. — [GMD 12, 4185, 2019](https://gmd.copernicus.org/articles/12/4185/2019/gmd-12-4185-2019.html)
- **Deep-learning nowcasts against HRRR.**
  - MetNet-3 (Andrychowicz et al., arXiv 2306.06079, 2023) reports beating HRRR and ENS over CONUS for up to 24 h. For 4 mm/h precipitation CSI it beats the baselines for the first 18 h, and on CRPS it beats ENS and HREF for the first 19 h. — [arXiv 2306.06079](https://arxiv.org/abs/2306.06079); [Google Research blog](https://research.google/blog/metnet-3-a-state-of-the-art-neural-weather-model-available-in-google-products/?hl=de)
  - Caveat: a 2026 arXiv paper reportedly notes that MetNet-3's code and forecasts are not public. It also says its own reproduction gave HRRR baseline scores well below those in the MetNet-3 paper. UNVERIFIED: seen only in a search summary. — [arXiv 2610.38775](https://arxiv.org/pdf/2610.38775)
  - Per a search summary, a 2024 hybrid physics-AI study (arXiv 2407.11317) found that HRRR and plain advection beat NowcastNet at longer lead times. It also says NowcastNet placed extreme-rain hotspots better than HRRR, and at 3 h tracked a convective line that HRRR missed. The study used 30 heavy-rain events, January 2021 to April 2024. UNVERIFIED in detail. — [arXiv 2407.11317](https://arxiv.org/pdf/2407.11317)

### Inferences
- For the station problem, the evidence predicts the largest gain from observed radar at 0–1 h, a smaller gain at 1–2 h, and little or none by about 3 h, where HRRR (which assimilates radar) should match or beat pure extrapolation. The project's 0–3 h window straddles the crossover, so a model whose weight on radar features changes with lead time is the natural design.
- Scale: a 5–20 km band, taken as its own spectral component, falls in the 0–35 km range where lifetimes are tens of minutes (pySTEPS; Mandapaka 2012). Exact placement of a band at a point becomes unpredictable from extrapolation alone after about 30–60 min. Squalls along arctic fronts are forced at a larger (meso-alpha) scale, though, so the band as an organized feature may persist and translate coherently for 1–2 h. That fits operational nowcasting practice for frontal squalls. This is reasoning, not a measured result for snow squalls.
- The crossover numbers come almost entirely from warm-season convection. Winter squalls have weaker, shallower echoes, and HRRR's spin-up problem for them is unknown. The crossover lead time for snow squalls is not established in the literature found (see Gaps).

### Gaps
- No study found that measures a radar-extrapolation-vs-HRRR crossover for winter precipitation or snow squalls.
- Exact lifetime-vs-scale figures from Germann et al. (2006, Part IV) and Turner et al. (2004, MAPLE) were not read; their full texts were not reached.
- DGMR (Ravuri et al. 2021, Nature): the "5–90 min" lead range and forecaster-preference numbers could not be confirmed directly (the Nature page redirected to login). The NowcastNet paper reports that in a Met Office forecaster evaluation DGMR ranked first in 89% of cases. That figure is second-hand. — [NowcastNet, Nature 2023 (PMC)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10356617/)

## Q2. Winter- and snow-specific nowcasting results

### Takeaway
Quantitative skill results for winter, snow-band or lake-effect nowcasting are sparse. The evidence that exists says extrapolation suits stratiform and frontal snow, struggles with lake-effect snow (growth and decay are tied to the surface, and bands are anchored), and is limited by radar overshooting shallow bands far from the radar. One recent paper links MRMS precipitation rate directly to visibility, which is the project's target.

### Cited Findings
- **EGU 2018 abstract (Finland, C-band dual-pol, lake-effect events 2014–2017).**
  - Existing radar and NWP methods handle stratiform snowfall reasonably well but are "insufficient" for lake-effect snowfall, because growth and decay depend strongly on the underlying surface.
  - An extended STEPS (flow-, scale- and geography-dependent) gave "promising results" within about 50 km of the radar. No skill scores were seen. — [EGU2018-16338](https://meetingorganizer.copernicus.org/EGU2018/EGU2018-16338.pdf)
- **"Nowcasting winter precipitation with radar" (RainCast-era work; older; year not confirmed).** Radar detects moderate snowfall nearly 100% of the time, so short-term extrapolation of moderate snow should be reliable. Melting snow (bright band) is a major error source. — [ResearchGate](https://www.researchgate.net/publication/228410289_Nowcasting_winter_precipitation_with_radar)
- **Shallow bands and overshooting.**
  - Lake-effect bands are shallow, 1–2 km deep. — [NWA Journal of Operational Meteorology 2017-JOM5](http://nwafiles.nwas.org/jom/articles/2017/2017-JOM5/2017-JOM5.pdf)
  - Shallow bands can be missed at higher elevation angles, especially at mid-to-long range. — [York University thesis, C- vs S-band in snow](https://yorkspace.library.yorku.ca/server/api/core/bitstreams/1c409fe7-cff3-4a07-bda0-0ebde5758d4e/content)
  - A vendor case study says a WSR-88D overshot low-level Lake Erie bands and missed several inches of snow. (Vendor material, not independent.) — [Climavision PDF, Nov 2025](https://climavision.com/wp-content/uploads/2025/12/Horizon-AI-HIRES-RaaS-Nov-2025-Lake-Effect-Snow-Performance-videos-linked.pdf)
- **Radar-derived visibility (WAF 40(11), 2025).** MRMS precipitation rate plus surface pressure gives an extinction estimate, from which visibility and snow-intensity category are derived. This beat using reflectivity alone. The paper notes that the MRMS precipitation footprint is smaller than the reflectivity echo, and that snow can sublimate or drift before reaching the ground. — [WAF-D-25-0070.1](https://journals.ametsoc.org/view/journals/wefo/40/11/WAF-D-25-0070.1.xml)
- **San Luis Valley snow squall (MWR 146(8), 2018).** Visibility fell from at least 16 km to 1.4 km within 15 minutes, and HRRR missed the squall's organization. Gap-filling mobile radar was merged into MRMS. — [MWR 2018](https://journals.ametsoc.org/view/journals/mwre/146/8/mwr-d-17-0323.1.xml)
- **Lake-effect nowcasting tool (GOES-R Risk Reduction proposal, FY17).** It combines GOES-R, NEXRAD and other inputs. This is an abstract only, without results. — [GOES-R abstract](https://www.goes-r.gov/users/risk-reduce/FY%2017%20Starts/480_Kulie_abstract.pdf)
- **Operational squall practice.** Nav Canada's aviation guidance says forecasters "now-cast" frontal snow squalls by projecting radar and satellite motion over the next few hours. — [NAV CANADA AvMet](https://avmet.navcanada.ca/en/snow-squall.aspx)

### Inferences
- Frontal or arctic-front snow squalls, the SSP-type events, are the case where extrapolation should help most: a coherent line moving with a front. Lake-effect bands are the case where naive translation hurts most, because the pattern is quasi-stationary while the snow inside it moves.
- The WAF 2025 extinction approach suggests a radar-derived "current visibility proxy" at or upstream of a station could be a strong feature. It also suggests that MRMS precipitation rate may beat raw reflectivity as the variable to advect.
- Beam overshoot of shallow squalls far from a radar means a "no echo upstream" signal is less trustworthy at long range. A feature giving the distance to the nearest radar, or the lowest beam height over the station, would let an ML model learn this.

### Gaps
- No published crossover or CSI-by-lead-time result was found for snow squall or lake-effect extrapolation against HRRR.
- No operational NWS documentation was found on how MRMS extrapolation feeds snow squall warnings.
- Canadian MAPLE or other European winter verification against NWP specifically for snow was not found in this pass.

## Q3. Practical CPU methods for point features at about 200 stations (6 GB RAM laptop)

### Takeaway
pySTEPS gives open-source Lucas–Kanade, VET and DARTS motion estimation plus semi-Lagrangian advection. The choice of motion method changes skill by less than about 2%, so the cheapest method (Lucas–Kanade on two frames over a cropped regional grid) is defensible. A cheaper alternative needs no advection of whole fields: estimate one motion vector near each station, then sample reflectivity or precipitation rate at the upstream point (station position minus motion × lead). No paper was found that uses exactly this "upstream radar along the advection vector" as ML point features, though the closest relatives (radar-derived motion applied to other fields; lookback along a motion vector) exist.

### Cited Findings
- **pySTEPS (Pulkkinen et al. 2019, GMD 12, 4185–4219).** — [GMD article](https://gmd.copernicus.org/articles/12/4185/2019/gmd-12-4185-2019.html); [PDF](https://gmd.copernicus.org/articles/12/4185/2019/gmd-12-4185-2019.pdf)
  - It includes three motion methods (local Lucas–Kanade, global VET, spectral DARTS) and a backward-in-time semi-Lagrangian advection scheme that is "robust against numerical diffusion."
  - Lucas–Kanade and VET use two images; DARTS uses nine.
  - Rain rates are log-transformed to dBR, with rates below 0.1 mm/h set to −15 dBR.
  - Benchmarks ran on a 12-core Xeon E5645 at 2.4 GHz. The FMI domain is 760×1226 at 1 km. The timing table values were not readable in the text extraction.
  - The choice of optical-flow method changed skill by less than 2%. S-PROG (scale-filtered extrapolation) gave about 20% higher CSI and about 40% lower MAE than plain extrapolation after 2 h (MeteoSwiss data).
  - Probabilistic STEPS at 0.1 mm/h was reliable and sharp to about 2 h (ROC area over 0.85) and lost sharpness after 3 h. At 5 mm/h, reliability degraded after about 45 min.
- **FuXi-Nowcast** (described in search results; primary paper not read, UNVERIFIED). It estimates motion with Lucas–Kanade optical flow from consecutive composite-reflectivity images, then applies that radar-derived motion to reflectivity, precipitation and wind-gust fields. It reported beating operational NWP, persistence and extrapolation baselines. This is a close precedent for "radar motion vector → sample other fields." — source surfaced in search; not fetched (see Gaps)
- **Nowcast3D (arXiv 2511.04659, 2025)** models reflectivity change as advection plus diffusion plus a microphysical source term, with a learned 3D velocity field. Its inferred winds correlated well with wind-profiler measurements. This supports the physics framing of "advection plus a learned growth/decay term." — [arXiv 2511.04659](https://arxiv.org/html/2511.04659)
- **Germann & Zawadzki (2003 conference paper):** echo motion from variational echo tracking (VET) is the motion used for Lagrangian persistence. That is pattern motion, not a model wind. — [AMS confex 64495](https://ams.confex.com/ams/32BC31R5C/techprogram/paper_64495.htm)

### Inferences
- **Cheapest viable recipe (no pySTEPS needed):**
  1. For each station and each issue time, take two radar mosaics 5–15 min apart and crop a box of about 150×150 km around the station.
  2. Estimate one motion vector, either by cross-correlating the two crops (phase correlation, which is a few FFTs on a 150×150 array) or with pySTEPS Lucas–Kanade on a regional crop.
  3. For leads of 15, 30, 60, 90, 120 and 180 min, sample the maximum or mean reflectivity (or MRMS precipitation rate) in a small disc (radius about 5–10 km, to absorb position error) centred at station minus motion × lead.
  4. Add "distance to nearest echo of at least 20 or 30 dBZ along the upwind ray" and "time of arrival" features.

  For about 200 stations this is a few thousand small-array operations per issue time. That is trivial on a CPU, and memory stays far below 6 GB if only regional crops are loaded. A full CONUS 1 km grid is about 7000×3500, roughly 100 MB as float32, so only load crops.
- **Use the radar-derived pattern motion as the primary advection vector, and HRRR 700/850 hPa or 0–2 km mean wind only as a fallback or second feature.** Pattern motion and steering wind differ in exactly the two cases that matter. Frontal squalls move with the front, which often differs from the 700 hPa wind. Lake-effect bands can be nearly stationary while 850 hPa winds blow at 15–20 m/s. Sampling "upstream along the wind" would wrongly predict that a stationary band will leave, or that a band will arrive. Giving the model both vectors, plus their difference, lets it learn which applies. This is reasoning based on the pattern-motion vs wind distinction above; it was not tested in any source found.
- Using a disc maximum or neighbourhood rather than a single upstream pixel is consistent with the scale finding: at 0–35 km scales the exact position is lost within tens of minutes, so a neighbourhood whose radius grows with lead is the honest feature.
- Data access (UNVERIFIED in this session; check official docs before relying on it): MRMS products on the NOAA Open Data AWS bucket, and IEM's archived NEXRAD composite imagery. Both are candidate sources for 2020–2025 history. Under the project rules, any download of project radar data is Connor's command, and the 2025–26 holdout radar must not be opened by Claude.

### Gaps
- No paper was found that uses "reflectivity sampled at the upstream point along an advection vector" as tabular ML features for station forecasts. This seems to be an unpublished or practitioner technique (closest: FuXi-Nowcast's motion reuse; operational time-of-arrival tools).
- pySTEPS timing numbers (GMD Table 6) were not readable, so no measured seconds-per-nowcast on CPU can be quoted.
- Neither the format, resolution and archive length of MRMS on AWS nor those of the IEM composites were verified here.

## Q4. How ML nowcasts and blending systems combine radar and NWP

### Takeaway
There are two patterns.
- **Classical blending** (CoSPA, the Hwang 2015 SalCD method, STEPS blending) puts lead-dependent weights on extrapolation and NWP: extrapolation dominates at 0–2 h and NWP later, often after calibrating the NWP and correcting its position (phase correction).
- **ML nowcasters** either feed NWP state as an input channel (MetNet-2 used the HRRR analysis state; HRRR precipitation was an input in its "Hybrid" variants) or drop NWP entirely (MetNet-3 default, DGMR, NowcastNet: radar-only or radar plus stations).

For a tabular station model, the analogue is to put radar-derived features and HRRR features side by side, with lead time as an input or a separate model per lead, so the learned weights can shift as they do in classical blending.

### Cited Findings
- **CoSPA blending, as described in the Hwang et al. 2015 search snippets:** (1) calibrate HRRR to remove intensity bias; (2) apply a spatial (phase) correction to align HRRR with observations; (3) take a weighted average of extrapolation and HRRR. CoSPA's blend follows extrapolation for the first 2–3 h, then converges toward HRRR skill. A bias near 0.6 at 3–4 h shows the blend underpredicts convective coverage. — [Hwang et al. 2015, NOAA IR](https://repository.library.noaa.gov/view/noaa/32133/noaa_32133_DS1.pdf); [Pinto et al., AMS 2015 blending paper](https://ams.confex.com/ams/95Annual/webprogram/Paper267364.html)
- **Hwang et al. 2015:** weights depend on both intensity and lead time ("salient cross dissolve"). This beat linear cross-dissolve and HRRR at 2–5 h. — [NOAA IR PDF](https://repository.library.noaa.gov/view/noaa/32133/noaa_32133_DS1.pdf)
- **MetNet-2 (Espeholt et al., arXiv 2111.07470; 2021–22).**
  - Inputs: MRMS instantaneous rate (about every 2 min, 1 km) and hourly gauge-corrected accumulation; 16 GOES channels; the HRRR atmospheric state at t0 from the hourly data-assimilation system; latitude, longitude, elevation and time features.
  - The HRRR precipitation forecast is an extra input only in the "Postprocess" and "Hybrid" variants.
  - Data span July 2017 to August 2020, with 12 h blackout gaps between splits. MetNet-2 is reported to beat HREF up to 12 h. — [arXiv 2111.07470](https://arxiv.org/pdf/2111.07470); [Google blog](https://research.google/blog/metnet-2-deep-learning-for-12-hour-precipitation-forecasting/)
  - UNVERIFIED: the Nature Communications publication venue was not confirmed.
- **MetNet-3 (2023):** uses dense radar plus sparse station data (942 station points for non-precipitation variables). The Google blog says no NWP forecasts are in its default inputs. Ground truth is MRMS. — [arXiv 2306.06079](https://arxiv.org/pdf/2306.06079); [Google blog](https://research.google/blog/metnet-3-a-state-of-the-art-neural-weather-model-available-in-google-products/?hl=de)
- **NowcastNet (Zhang et al., Nature 619, 2023):** "physics-conditional" generative model. A learned evolution network (advection plus intensity change) conditions a generative network. It gives skilful extreme-precipitation nowcasts up to 3 h and ranked first in 71% of cases in an evaluation by 62 Chinese meteorologists. — [Nature](https://www.nature.com/articles/s41586-023-06184-4); [PMC full text](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10356617/); [Berkeley summary](https://engineering.berkeley.edu/news/2023/07/nowcasting-model-enables-forecasting-of-extreme-precipitation/)
- The NowcastNet paper also says DGMR can show unnatural motion and intensity, high location error and dissipation at longer leads. — [PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10356617/)

### Inferences
- The robust lesson across systems is that the best weight on observations decays with lead time. In a gradient-boosting or monotone tabular model, include lead time as a feature, or train per-lead heads, so this decay can be learned rather than imposed.
- MetNet-2 used the NWP analysis state, not just NWP precipitation, as context. That is analogous to the project's use of HRRR SSP ingredients. Adding radar features to those ingredients matches the MetNet-2 "radar plus NWP state" design more than the radar-only MetNet-3, DGMR and NowcastNet designs.
- A cheap analogue of CoSPA's phase correction: compare HRRR's 0 h or 1 h forecast reflectivity with observed radar around the station, and give the offset (or a "HRRR displacement error") as a feature. Not tested in any source found.

### Gaps
- No quantitative "optimal blend weight vs lead" curve for winter precipitation was found.
- The STEPS/pySTEPS NWP-blending module (Bowler et al. 2006 lineage) was not read in this pass.

## Q5. Typical extrapolation errors: growth and decay, band orientation, stationary lake-effect bands

### Takeaway
Extrapolation's dominant error is that it cannot represent initiation, growth, decay or changes in motion. Lake-effect snow is singled out as a case where growth and decay tied to the surface defeat standard methods. Stationary or back-building bands also break any scheme that equates pattern motion with wind. HRRR's own errors in this lead range come from spin-up and from unresolved convergence along narrow boundaries, which are the same small-scale features squalls form on.

### Cited Findings
- Extrapolation "suffer[s] from the obvious shortcoming" of not depicting initiation, dissipation, or changing intensities and motions. — [Hwang et al. 2015](https://repository.library.noaa.gov/view/noaa/32133/noaa_32133_DS1.pdf)
- Lake-effect snowfall: growth and decay depend strongly on the underlying surface, so standard radar and NWP methods are insufficient. — [EGU2018-16338](https://meetingorganizer.copernicus.org/EGU2018/EGU2018-16338.pdf)
- HRRR nowcast errors trace to failure to resolve convergence along outflow boundaries and other narrow, terrain-influenced mesogamma-scale flows; underestimates are linked to new initiation or growth along these. — [UCAR IMPACTS listing of Wilson et al. 2020](https://impacts.ucar.edu/en/publications/nwp-and-radar-extrapolation-comparisons-and-explanation-of-errors/)
- Bright-band contamination: melting snow gives strong echoes that do not match surface snowfall (extrapolation) and may be misread by data assimilation as heavier precipitation (HRRR). — [ResearchGate winter nowcasting](https://www.researchgate.net/publication/228410289_Nowcasting_winter_precipitation_with_radar); [UCAR IMPACTS listing](https://impacts.ucar.edu/en/publications/nwp-and-radar-extrapolation-comparisons-and-explanation-of-errors/)
- Snow sublimates or drifts between the radar beam and the surface, and the MRMS precipitation footprint is smaller than the reflectivity footprint. — [WAF 2025](https://journals.ametsoc.org/view/journals/wefo/40/11/WAF-D-25-0070.1.xml)
- In pySTEPS, Lagrangian persistence keeps the full small-scale structure but small scales lose predictability quickly. S-PROG filters them out as lead increases, improving CSI by about 20% after 2 h. — [GMD 2019](https://gmd.copernicus.org/articles/12/4185/2019/gmd-12-4185-2019.html)

### Inferences
- **Band orientation:** for a narrow, elongated band, a small error in motion direction moves the band across a station more than along it. Sampling a neighbourhood elongated along the band, or simply widening the disc with lead, reduces this. The band-normal component of motion is what matters for arrival time.
- **Lake-effect stationarity:** an ML model should get a "pattern speed" feature (radar optical-flow magnitude) next to "wind speed." When pattern speed is about 0 and wind speed is high, Eulerian persistence ("is it snowing hard over or near the station now") is the right predictor, not upstream sampling.
- **Growth and decay** is where HRRR and the SSP ingredients (instability, moisture, trigger) add value over radar. This supports the project's design: radar supplies position and timing at 0–1 h, while the physics ingredients supply whether echoes will form or intensify. That division of labour matches NowcastNet's advection-plus-intensity-change structure and the classical blending results.
- **Expected gain:** radar plausibly raises skill mainly in the first 30–90 min for moving frontal squalls with radar coverage below about 1.5 km AGL. It may add little for lake-effect events far from radars or for squalls that initiate during the forecast window. A per-event-type and per-lead breakdown would show this. This is a reasoned expectation from the sources, not a measured result.

### Gaps
- No quantitative study of motion-direction error for narrow winter bands was found.
- No verification of extrapolation specifically on stationary lake-effect bands (for example Lake Ontario or Lake Erie single bands) was found.
