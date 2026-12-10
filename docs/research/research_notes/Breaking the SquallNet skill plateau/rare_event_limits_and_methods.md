# Rare point-event nowcasts: skill ceilings, label-timing limits, and alternative formulations

*AI-assisted research notes (Claude), 2026-12-10. Searches run 2026-12-10. Items marked UNVERIFIED are bibliographic details recalled from memory that were not re-opened this session. Check them before citing. These are notes for Connor and the report writer, not project text.*

Context used throughout: SquallNet-Live, ASOS station-hours, base rate ~7e-5 at 60 min (~3e-4 at 180 min), ~200 onsets at 60 min over 5 winters, ~200 stations, current average precision (AP) 0.04–0.10.

---

## 1. How rare-event verification behaves at base rates ~1e-4, and what skill comparable hazards achieve

### Takeaway
At a base rate of ~1e-4, AP and CSI measure two things at once: how well the model discriminates and how rare the event is. An AP of 0.04–0.10 is about 500–1,400 times the no-skill value, which equals the base rate. Published 0–1 h hazard nowcasts that report CSI ~0.3–0.6 have base rates one to three orders of magnitude higher, or are verified on storm objects or neighbourhoods instead of points. So they are not a like-for-like ceiling for a point-and-onset target. Scores that do not depend on the base rate (SEDI, ROC-type measures), plus neighbourhood or object scores, are needed to compare fairly.

### Cited Findings
- **Same model, same hazard, different base rate, very different CSI.** Lagerquist et al. (2020, *MWR*) built CNN next-hour tornado nowcasts per storm object. Both versions had ROC AUC > 0.9. The GridRad-trained model reached CSI 0.31 at a 3.52% event frequency. The MYRORSS-trained model reached CSI 0.17 at a 0.24% frequency. The authors attribute the gap mainly to base rate. — [NOAA repository PDF](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf); [UCAR record](https://data.ucar.edu/ne/dataset/deep-learning-on-three-dimensional-multiscale-data-for-next-hour-tornado-prediction)
- **Earlier version: CSI 0.08 at 0.1% event rate.** An AMS 2020 conference abstract for the same project reported AUC 0.96 but CSI only 0.08, with about 0.1% of storms tornadic in the next hour. — [AMS 2020 abstract](https://ams.confex.com/ams/2020Annual/webprogram/Paper366773.html)
- **Lagerquist's CNN vs ProbSevere.** The CNN's skill was described as comparable to the operational ProbSevere system. — [NOAA repository PDF](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf)
- **ProbSevere v2 (Cintineo et al. 2020, *WAF*).** Three naïve-Bayes classifiers (hail, wind, tornado) plus an any-hazard model, all verified on storm objects. v2 had higher CSI than v1 for every hazard, and the best probability threshold varied by region. — [CIMSS PDF of WAF paper](https://cimss.ssec.wisc.edu/severe_conv/training/wafd190242.pdf); [NOAA repository](https://repository.library.noaa.gov/view/noaa/43217)
- **ProbSevere v3.** Became operational at NOAA in August 2025, using gradient-boosted trees. CIMSS says its tornado model improved only modestly over v2. Even a large operational team with radar, satellite, lightning and NWP inputs found the tornado (rarest-hazard) ceiling hard to move. — [CIMSS ProbSevere v3 page](https://cimss.ssec.wisc.edu/probsevere/ps)
- **Lightning nowcasting (much higher base rate).** LightningCast (CNN on GOES-16 ABI, probability of lightning per pixel in the next 60 min) had max CSI 0.475 at p = 33% and AUC 0.97 in an offshore Atlantic evaluation. It often gives 20+ min lead time to new lightning. — [CIMSS satellite blog](https://cimss.ssec.wisc.edu/satellite-blog/archives/38136); [CIMSS LI blog](https://cimss.ssec.wisc.edu/satellite-blog/archives/51431)
- **NASA Lightning-AI (LSTM+CNN, lightning initiation to 15 min).** Max CSI 0.64 at a 40% threshold, about 80% POD and 20% FAR. Performance varied with season and storm mode. — [NASA NTRS](https://ntrs.nasa.gov/citations/20230009278)
- **Airport low visibility (station-based, far more frequent events).** A 30-min nowcast of visibility < 300 m at Poprad-Tatry, Slovakia, reached POD 0.89 and FAR 0.23. A camera-based minimum-visibility predictor helped, which shows how much near-real-time local observations are worth. — [MDPI Atmosphere 2022](https://mdpi.com/2073-4433/13/10/1684)
- **Multi-airport visibility preprint (Dec 2025, not peer reviewed).** Reports 2.5–4× higher recall than TAFs at 3 h, and argues the main limit is "alignment between model objectives and operational horizons", not model capacity. — [arXiv 2512.16967](https://arxiv.org/abs/2512.16967v1)
- **SEDI (Ferro & Stephenson 2011, *WAF*).** Traditional scores degenerate to trivial values as events get rarer. The Extremal Dependence Index (EDI) and the Symmetric EDI (SEDI) are proposed as non-degenerating scores for deterministic forecasts of rare binary events. — [Exeter repository record](https://ore.exeter.ac.uk/repository/handle/10871/8521?show=full). UNVERIFIED volume and pages: *Wea. Forecasting* 26, 699–713, doi:10.1175/WAF-D-10-05030.1.
- **Varying climatology can create fake skill (Hamill & Juras 2006, *QJRMS* 132, 2905–2923).**
  - Threat scores, the Brier skill score and the ROC skill score can all report skill when the samples pool locations or times with different climatologies.
  - Their synthetic example showed positive skill from forecasts that were random draws from two locations' climatologies.
  - [Preprint PDF (archived)](https://webarchive.library.unt.edu/web/20090115024627/http:/www.cdc.noaa.gov/people/tom.hamill/skill_overforecast_QJ_v2.pdf); [AMS 2006 abstract](https://ams.confex.com/ams/Annual2006/techprogram/paper_104434.htm)
- **Neighbourhood probabilities (Schwartz & Sobash 2017, *MWR* 145(9), 3397–3418).** Two kinds of neighbourhood probability are often confused:
  - grid-scale likelihoods (smoothed point probabilities);
  - probabilities that an event occurs anywhere within a radius (neighbourhood maximum ensemble probability, NMEP).

  The paper recommends being explicit about which one is forecast and verified. — [UCAR record](https://data.ucar.edu/tl/dataset/generating-probabilistic-forecasts-from-convection-allowing-ensembles-using-neighborhood-approa); [NCAR WRF workshop slides](https://www2.mmm.ucar.edu/wrf/users/workshops/WS2017/oral_presentations/Schwartx.pdf)
- **Fuzzy and neighbourhood verification frameworks.** UNVERIFIED, not re-opened this session:
  - Ebert (2008), "Fuzzy verification of high-resolution gridded forecasts: a review and proposed framework", *Meteorol. Appl.* 15, 51–64, doi:10.1002/met.25.
  - Roberts & Lean (2008), Fractions Skill Score, *MWR* 136, 78–97, doi:10.1175/2007MWR2123.1.
  - The CAWCR/JWGFVR verification site indexes both. — [CAWCR verification page](https://cawcr.gov.au/projects/verification)
- **PR curves under imbalance.** Saito & Rehmsmeier (2015), *PLoS ONE* 10(3): e0118432: the PR plot is more informative than ROC on imbalanced data, and a random classifier's PR baseline equals the positive fraction. UNVERIFIED citation details. The baseline-equals-prevalence property is standard.
- **Snow-squall predictability depends on the type of squall.**
  - A Central Pennsylvania thesis found the most skill (from cloud water path and reflectivity fits) for quasi-linear, synoptically forced squalls, less for discrete surface-based squalls, and none for streamer-band squalls. — [Tillman MS thesis, UW–Madison](https://meteor.wisc.edu/aosjournal/Volume48/Tillman_MS.pdf)
  - A 2020 Mountain Met presentation found the SNSQ parameter weaker for non-convective squalls, with 0–2 km instability a key ingredient. — [AMS Mountain Met handout](https://ams.confex.com/ams/19Mountain/webprogram/Handout/Paper376325/20200706_Capella_MtnMet.pdf)

### Inferences
- **What AP 0.04–0.10 means.** AP's no-skill value is the base rate (~7e-5), so this is 600–1,400× climatology. Compare skill using AP/base-rate or log-lift together with SEDI and ROC AUC. Raw AP across lead times (base rate 7e-5 vs 3e-4) is not comparable. It will also look tiny next to tornado or lightning CSI values, which were measured at base rates of 1e-3 to 1e-1.
- **The tornado numbers are the closest analogue in the literature found here.** Even with radar storm objects (so the "which storm" question is already answered), a ~0.1–0.2% event rate gave CSI 0.08–0.17. SquallNet's point base rate is 10–30× lower, and it has no storm-object conditioning. Seen that way, a plateau of AP ~0.05–0.1 is not an obvious failure.
- **Hamill & Juras applies directly.** Station-hours pooled across lake-effect and non-lake-effect stations, and across months, have very different climatologies. Part of the measured AP may be climatology discrimination ("this station, this month"). Report skill against a station-month climatology baseline, not a constant base rate.
- **How displacement destroys point scores.** A band that hits station B instead of neighbouring station A, or arrives 15 min after the window closes, counts as one miss plus one false alarm. That is the "double penalty" that neighbourhood and fuzzy methods (Ebert 2008; Roberts & Lean 2008) were designed to avoid. With ~200 stations and narrow bands, many of the model's "false alarms" may be near-hits.

### Gaps
- No published AP or PR-AUC for a point-and-onset snow-squall visibility nowcast was found. The closest work (Tillman thesis, Mountain Met presentation) is ingredient or parameter skill, not ML nowcast AP.
- Exact CSI/POD values for ProbSevere v2/v3 tornado, and published 0–1 h convective-initiation ML skill numbers, were not retrieved in this session.
- Citation details for Ebert 2008, Roberts & Lean 2008 and Saito & Rehmsmeier 2015 were not re-opened (marked UNVERIFIED).

---

## 2. Predictability bound from label noise and onset-time uncertainty

### Takeaway
No standard "noise ceiling" formula for rare-event AP was found in the literature. Simple arithmetic shows timing jitter alone costs a lot at 30 min and little at 180 min. Spatial uncertainty (which station a moving band hits) and the environment's limited predictability set a much lower ceiling than timing does. These ceilings can be estimated empirically with an "oracle" or "neighbour-oracle" experiment.

### Cited Findings
- **Range-based precision and recall (Tatbul et al. 2018, NeurIPS).** Point-based precision and recall can misrepresent detectors when anomalies span a time range. Their range-based generalisation has a tunable overlap function and positional bias, so partial or early or late detections can earn credit. Code: IntelLabs/TSAD-Evaluator. — [NeurIPS 2018 proceedings](https://proceedings.neurips.cc/paper/2018/hash/8f468c873a32bb0619eaeb2050ba45d1-Abstract.html); [arXiv 1803.03639](https://arxiv.org/abs/1803.03639)
- **Evaluating on test sets with noisy labels (IJCAI 2003).** Derives:
  - how many noisy test labels are worth one clean label;
  - upper and lower bounds on the true error rate when labeler and classifier errors are not independent;
  - precision and recall for both classifier and labeler, from the confusion matrix and class priors.

  — [IJCAI 2003 paper](https://ijcai.org/proceedings/2003/76)
- **Training on imperfect labels.** For a classifier trained on imperfect labels, excess risk is bounded by the excess risk for predicting the noisy label, times a constant that does not depend on the classifier. Some forms of label imperfection can even help. — [arXiv 1805.11505](https://arxiv.org/abs/1805.11505)
- **AP behaves "unusually" under label noise.** A 2025 JMIR study plotted ROC AUC and AP under increasing random label noise in train and test sets separately. — [PMC figure](https://pmc.ncbi.nlm.nih.gov/articles/PMC12377786/figure/F4)
- **Intrinsic predictability shrinks with scale (Germann & Zawadzki).**
  - Lagrangian persistence (advecting the observed radar field) has skill for several hours at large scales.
  - Predictability, measured as "lifetime" (the integral of the Lagrangian autocorrelation), shrinks quickly at small scales.
  - Lifetimes follow a power law in feature scale ("dynamic scaling") and vary with flow regime. The most intense rain rates are the least predictable.
  - [AMS conference paper](https://ams.confex.com/ams/32BC31R5C/webprogram/Paper64495.html); [MeteoSwiss record of Part II (JAM 43, 74–89, 2004)](https://www.meteosuisse.admin.ch/services-et-publications/publications/publications-scientifiques/peer-reviewed/scale-dependence-of-the-predictability-of-precipitation-from-continental-radar-images-part-ii-probability-forecastsj-appl-meteor-43-74-89.html); [HESS 2014 Australia study](https://hess.copernicus.org/articles/18/4671/2014/); [NPG 2024 revisit](https://npg.copernicus.org/articles/31/259/2024/)

### Inferences
These are derivations and suggestions, not sourced results. Check them before relying on them.

**Timing-jitter arithmetic**
- *Setup.* The forecast window is [t, t+W]. The true onset is uniform within the window, and the labeled onset has uniform error in [−J, +J] with J < W.
- *Positives lost.* The expected fraction of true positives whose labeled onset lands outside the window is J/(2W) (J/(4W) at each edge). About the same number of true negatives just outside the window get labeled positive.
- *Numbers.* For J = 15 min:
  - W = 30 → ~25% of positive labels are swapped;
  - W = 60 → ~12.5%;
  - W = 180 → ~4%.
- *Consequence.* Even a perfect oracle on true onsets would have precision and recall capped near 1 − J/(2W) against the noisy labels. Timing noise alone is therefore a serious ceiling only for the 30-min target.

**Spatial or "which station" ceiling (likely the dominant one)**
- *Setup.* Suppose a model knows perfectly that a squall-favourable environment covers N stations in an hour, but cannot know which k of them the band will cross.
- *Ceiling.* Its best point precision is about k/N at any recall level, so AP ≈ k/N.
- *Example.* A band crossing 4 of 40 "at-risk" stations caps AP near 0.1. That is the same order as the observed plateau.
- *How to measure this ceiling.* Two empirical oracles:
  - (a) give the model the true count of onsets in its region-hour and score how well it picks stations;
  - (b) score a neighbour-oracle that predicts an onset at a station whenever an onset occurred at any station within R km and ±X min.

  Both run on development data only, never the holdout.
- *Consequence.* Ingredient-based (environmental) features cannot by design separate stations inside one favourable environment. That is consistent with the plateau not moving under seed ensembles, reweighting, monotone NAMs, tuned LightGBM, lagged HRRR or regime context. Those all add environmental information, not information about where the band is.
- *Test label noise vs training label noise.* They should be kept apart. Timing noise in the test labels lowers the measured AP of any model, including a perfect one. Timing noise in the training labels mostly blurs the hazard but needn't lower the ceiling.

**Label-only checks**
- Measure the empirical onset-time disagreement between neighbouring 1-min stations, or between the visibility onset and the radar band arrival. That gives a data-based J instead of an assumed ±10–20 min. It is a label-quality check, done on training or calibration winters only.

### Gaps
- No published method was found that estimates an "irreducible" AP for rare-event meteorological classifiers. The oracle experiments above are a proposal, not a cited method.
- No source was found that quantifies ASOS 1-min visibility onset-time error for snow squalls.

---

## 3. Reformulations: neighbourhood/area targets, objects, multi-task, survival/hazard, ranking, conformal

### Takeaway
The best-supported reformulation for this problem is a neighbourhood or area target with matching verification: "onset within R km and ±X min". It directly removes the double penalty and fits how NWS Snow Squall Warnings are issued (polygons). Object-based targets are what ProbSevere and Lagerquist use, and that is where the published 0–1 h skill numbers come from. Survival/hazard, multi-task, ranking and conformal approaches have no comparable meteorological evidence in this search. They change how the model is trained or how uncertainty is reported, but not the information the model sees, so a large AP gain from them is unlikely.

### Cited Findings
- **Neighbourhood targets.** Probabilities "of event occurrence over spatial scales larger than the grid scale" (NMEP-style) are a separate, well-defined forecast product from point likelihoods. Schwartz & Sobash recommend stating which one is being forecast. — [UCAR record](https://data.ucar.edu/tl/dataset/generating-probabilistic-forecasts-from-convection-allowing-ensembles-using-neighborhood-approa)
- **Object targets.**
  - Both ProbSevere (naïve Bayes, then GBDT in v3) and Lagerquist's CNN predict per storm object, conditioned on the object already existing. The published CSI values come from that framing. — [CIMSS WAF PDF](https://cimss.ssec.wisc.edu/severe_conv/training/wafd190242.pdf); [CIMSS ProbSevere v3](https://cimss.ssec.wisc.edu/probsevere/ps); [Lagerquist PDF](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf)
  - In Lagerquist et al., the model input is a storm-centred radar image plus a proximity sounding. — [Lagerquist PDF](https://repository.library.noaa.gov/view/noaa/60124/noaa_60124_DS1.pdf)
- **Range-tolerant scoring.** Tatbul et al.'s range-based precision and recall gives a ready-made way to give partial credit for onsets that are early or late within a tolerance. — [arXiv 1803.03639](https://arxiv.org/abs/1803.03639)
- **Objective alignment.** The aviation-visibility preprint argues that aligning the training objective with the operational horizon mattered more than model capacity. — [arXiv 2512.16967](https://arxiv.org/abs/2512.16967v1)

### Inferences
- **Neighbourhood target.** Define the target as "a squall onset at any ASOS station within R km (e.g. 25–50 km) in the next W min". Report point AP alongside, not instead.
  - This raises the base rate (more positives, more stable training and scoring).
  - It removes much of the spatial ceiling from §2.
  - It can be compared with Snow Squall Warning polygons more naturally.
  - The fair-test rule still applies: it is a new target, so it must be defined before scoring on the G2 or holdout winters. It counts as a label change under the project's rules (dated entry, results for both versions).
- **Two-stage "object + conditional" formulation.** Copy ProbSevere's structure:
  - stage 1 is P(a squall band exists upwind, within reach), from radar/MRMS or upwind ASOS;
  - stage 2 is P(this station's visibility collapses | band approaching).

  This changes the information content, which is what the plateau evidence says is missing.
- **Survival/hazard with censoring.** This mainly enforces consistency across the 30/60/120/180 min windows (monotone cumulative probabilities), and the team already tried a neural additive hazard without gain. Expect better calibration and coherence, not higher AP.
- **Multi-task with continuous visibility or time-to-event.** May regularise with ~200 positives. The auxiliary "any visibility collapse" pretraining already gave no gain, which suggests the bottleneck is inputs, not representation.
- **Learning-to-rank / AP-surrogate losses.** These optimise the ranking directly. Gains are bounded by the same information ceiling, and with ~200 positives they risk overfitting.
- **Conformal intervals.** They give coverage guarantees on uncertainty, not discrimination. Useful for reporting; no AP effect. This is consistent with the project's cut order, where conformal intervals are an early cut.

### Gaps
- No meteorological paper was found comparing survival/hazard, learning-to-rank or conformal formulations against plain classification for rare-hazard nowcasts. Their value here is inferred, not evidenced.
- No source was found on neighbourhood-target ML training (as opposed to neighbourhood verification) for station-based hazards.

---

## 4. Novel approaches beyond tabular ML on NWP features

### Takeaway
The most promising direction is to give the model real-time information about where the band is and where it is moving. Options, from simplest to most complex:
1. upwind-station "arrival" features (a hand-built propagation model);
2. Lagrangian persistence/advection of observed visibility or radar reflectivity;
3. a graph neural network over the station network;
4. self-exciting (Hawkes) point-process models.

Station-network GNNs and Hawkes models for weather exist but are mostly recent preprints, with no snow-squall application found.

### Cited Findings
- **Lagrangian persistence.** Advecting observed radar echoes along a tracked motion field gives skilful forecasts for several hours at large scales, with predictability shrinking quickly at small scales and for the most intense features. — [AMS conference paper (Germann & Zawadzki)](https://ams.confex.com/ams/32BC31R5C/webprogram/Paper64495.html); [HESS 2014](https://hess.copernicus.org/articles/18/4671/2014/)
- **GNN over stations and grid (Switzerland).** A GNN (Anemoi-based) for high-resolution nowcasting in Switzerland fuses radar, satellite, station and NWP inputs, with stations and grid cells as graph nodes, and is compared with the operational INCA system. — [arXiv 2509.00017](https://arxiv.org/abs/2509.00017)
- **"Pointwise is Pointless?" (Nordic precipitation, arXiv 2604.10328).** In a multimodal GNN, station data improved local (point) verification but not necessarily the dense radar field. The authors say point skill and field skill are different targets. — [arXiv 2604.10328](https://arxiv.org/html/2604.10328)
- **GNN with virtual nodes for wind nowcasting.** Station-network GNN nowcasting of wind at unobserved locations in the Netherlands, using high-time-resolution station data; lower MAE reported. — [arXiv 2606.18436](https://arxiv.org/abs/2606.18436)
- **Temporal GCN with a learned adjacency** for precipitation nowcasting. — [arXiv 2309.05828](https://arxiv.org/pdf/2309.05828v1.pdf)
- **Hawkes processes in weather.**
  - A 2026 *GMD* paper builds a spatio-temporal Hawkes model for heavy-precipitation-day counts (R20mm, northern Maranhão, Brazil, 2013–2022). Its rationale is that an intense event at one location tends to trigger further events nearby within a short period. The preprint reports it beat non-homogeneous Poisson models in predictive accuracy. — [GMD 19, 5689 (2026)](https://gmd.copernicus.org/articles/19/5689/2026/); [EGUsphere preprint](https://egusphere.copernicus.org/preprints/2025/egusphere-2025-2542)
  - A covariate-driven Hawkes model with meteorological covariates in the baseline intensity found a short-term self-exciting component, and supports probabilistic forecasting through posterior predictive simulation (applied to plant epidemiology). — [arXiv 2610.03189](https://arxiv.org/pdf/2610.03189)
  - General review of Hawkes models. — [arXiv 2405.10527](https://arxiv.org/pdf/2405.10527)
- **Local real-time observations help visibility nowcasts.** At Poprad-Tatry, minimum camera visibility over eight directions improved 30-min low-visibility nowcasts. — [MDPI Atmosphere 2022](https://mdpi.com/2073-4433/13/10/1684)
- **Squall type affects predictability.** Quasi-linear synoptic squalls are the most predictable; streamer/lake-effect bands showed no skill in one study. — [Tillman MS thesis](https://meteor.wisc.edu/aosjournal/Volume48/Tillman_MS.pdf)

### Inferences
Candidates ranked by expected gain per unit of effort under the December 2026 freeze. This ranking is judgement, not evidence.
1. **Upwind-arrival features (low cost, likely the highest gain).**
   - For each station, compute features from stations 20–150 km upwind along the HRRR 850–700 hPa steering wind:
     - minimum 1-min visibility in the last 30/60/90 min;
     - time since their last onset;
     - an estimated arrival time = distance / steering speed.
   - This is a hand-built Hawkes/propagation term. It directly targets the "which station, when" ceiling in §2, and it fits the existing tabular/monotone framework (a monotone "upstream collapse" term is easy to explain to judges).
   - Must use only observations available at issue time, to avoid leakage.
   - Weakness: less useful for the first station a band hits, and for stationary lake-effect bands.
2. **Advected MRMS reflectivity or radar-derived band objects (medium cost).**
   - Lagrangian persistence of the observed band onto station locations for 0–60 min, used as a feature or as a separate baseline.
   - Good for quasi-linear squalls; weaker for developing or stationary bands.
3. **Spatio-temporal Hawkes model as a baseline or an extra term (medium cost, interpretable).**
   - Background intensity = current ingredient model; triggering kernel = past onsets at upwind stations, shifted by the steering wind.
   - With ~200 events, a parametric kernel (a handful of parameters) is feasible where a deep model is not.
4. **GNN over ASOS stations (high cost, high overfitting risk).** With ~200 positive onsets, a GNN is unlikely to beat hand-built arrival features. The "Pointwise is Pointless?" result also suggests point-station targets are hard for field-oriented models. Fits the project's existing cut list ("graph network" is already the second cut).
5. **Synthetic augmentation (rotating or advecting historical events) and transfer from other hazards.** No meteorological evidence found for either. Augmentation may teach the model artefacts (for example, lake-effect geometry is tied to the lake shore). Low priority.

### Gaps
- No published snow-squall or visibility nowcast using upwind-station arrival features, Hawkes processes or station GNNs was found.
- No sources were found on synthetic or augmented training data for rare meteorological events, or on transfer learning between hazards (for example lightning to squall).
- Hawkes applications to lightning or squall propagation were not found.
- The GNN papers are mostly arXiv preprints; their peer-review status was not checked.

---

## 5. Small-data concerns: detecting AP differences and over-fitting model selection with 5 winters

### Takeaway
With a few dozen positives per scoring winter, the sampling uncertainty of AP is comparable to the AP values themselves. A typical candidate change (+0.01–0.02 AP) cannot be told apart from noise, and bootstrap or cross-validation intervals undercover at small n. Many configuration trials scored on the same 1–2 development winters will select noise, so a model "winning" on the G2 winter is weak evidence unless the margin is large.

### Cited Findings
- **Boyd, Eng & Page (2013, ECML PKDD, LNAI 8190, 451–466).**
  - Compares estimators and confidence intervals for the area under the PR curve.
  - Cross-validation and bootstrap intervals "do not provide the advertised coverage for small data sets".
  - Simple parametric intervals do achieve coverage.
  - [Springer](https://link.springer.com/10.1007/978-3-642-40994-3_29); [author project page](https://pages.cs.wisc.edu/~boyd/projects/2013ecml_aucprestimation); [R package raucpr](https://github.com/kboyd/raucpr)
  - UNVERIFIED: that the recommended intervals are the binomial and logit intervals (the full text was not opened).
- **Uncertainty is large at low recall.** Urlus et al. (2023, AISTATS/PMLR): the joint uncertainty of precision and recall can be large and non-linear, especially at low recall. — [PMLR v206](https://proceedings.mlr.press/v206/urlus23a/urlus23a.pdf)
- **Noisy test labels.** Noisy test labels change how many test samples are needed to evaluate reliably. — [IJCAI 2003](https://ijcai.org/proceedings/2003/76)

### Inferences
- **Rough size of the noise.**
  - A binomial-style approximation gives SE(AP) ≈ sqrt(AP(1−AP)/n_pos). This is an approximation, not a cited formula.
  - With AP ≈ 0.07, n_pos ≈ 40 (one winter at 60 min): SE ≈ 0.04.
  - With n_pos ≈ 200 (all 5 winters, not allowed for evaluation under the split rules): SE ≈ 0.018.
  - So an AP difference of 0.02 between two models on one winter cannot be told apart from noise.
- **Paired tests are more powerful than comparing two separate intervals.** Use a paired bootstrap that resamples whole events or storm days (not station-hours), because onsets cluster within days. Resampling station-hours treats correlated events as independent and makes intervals too narrow. Hamill & Juras's point about pooled climatologies also applies to how resampling blocks are chosen.
- **Model selection over-fitting.** Every extra configuration scored on the calibration or G2 winter uses up that winter's independence. Keep a written log of how many variants were compared. Prefer a small set of pre-registered candidates, and expect the selected model's G2 AP to be optimistic. The project's fair-test rules (G2 on 2024–25, single-shot holdout) already guard against this. The risk is in the number of informal trials on 2023–24.
- **More stable decision metrics.** For decisions between candidates, consider metrics with lower variance than AP:
  - log-loss or Brier skill against a station-month climatology;
  - ROC AUC;
  - SEDI at a fixed warning rate;
  - the neighbourhood version of the target (more positives).

  Keep AP as the reported headline.
- **Where the effort should go.** Given the information ceiling argued in §2 and the variance here, further tuning of tabular models is unlikely to produce a detectable gain. A change in information (upwind arrivals, observed band position) or in target (neighbourhood) is the kind of change that could plausibly produce a difference large enough to detect.

### Gaps
- No published power analysis for AP differences at ~1e-4 base rates was found. The SE estimate above is an approximation.
- No meteorology-specific guidance was found on how many events are needed to distinguish two rare-hazard nowcast models. The verification literature (Hamill & Juras; Ferro & Stephenson) discusses bias and degeneracy, not sample size, in what was retrieved.
