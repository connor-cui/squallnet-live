# Spatial, relational and clustered-event methods for a station-level snow-squall nowcast

Scope: methods that use cross-station and storm-day structure to cut regime-level false alarms (55% of false alarms on 5 storm days) and raise AP for SquallNet-Live (about 207 ASOS stations, 0-3 h hourly onset hazard, 237 onsets on about 85 event days over 5 winters). Constraints: development winters only, leave-one-winter-out (LOWO) evaluation, frozen live model unchanged, CPU (5.8 GB RAM) or free Colab.

Research date: 2026-12-02. Paywalled papers were judged from abstracts or snippets only and are marked as such. Arithmetic on project numbers is labelled "(own arithmetic)".

## 1. Graph neural networks over station networks: evidence, few-positive behaviour, smallest viable design

### Takeaway
Station-graph GNN post-processing works but the published gains are small: about 1-2% CRPS on a continuous, every-day target (temperature) with about 2,600 training days. No paper found tests a station GNN on a rare binary target with a few hundred positives. A full GNN is a poor bet here. The useful part, attention-weighted aggregation of neighbour features, can be copied cheaply as a one-layer, upstream-restricted aggregator or as hand-built neighbour features in the existing model.

### Cited Findings
- Feik, Lerch and Stühmer (2024) treat stations as graph nodes and use attention to draw predictive information from neighbouring stations. They report "substantial improvements" over a strong neural post-processing baseline for 2-m temperature over Europe (ICML 2024 ML4ESM workshop) — [arXiv 2407.11050](https://arxiv.org/abs/2407.11050)
- Design details from the full text: 122 EUPPBench stations; bidirectional edges between stations closer than d_max = 100 km (picked from preliminary tests); a GAT with 8 heads, residual connections and a Deep Sets aggregation over ensemble members; embedding dimension 20; 1-2 GNN layers with 64-265 hidden channels depending on lead time — [arXiv 2407.11050 HTML](https://arxiv.org/html/2407.11050v1)
- Data and gains: trained on 1997-2009 (2,611 days). CRPS of the GAT vs the DRN baseline was 0.60 vs 0.61 (24 h), 0.78 vs 0.79 (72 h) and 1.09 vs 1.11 (120 h), with station-level gains up to about 14%. Gains looked slightly larger at stations near the centre of the graph. Training used one NVIDIA P40 GPU: minutes for the DRN, up to about an hour for GAT models — [arXiv 2407.11050 HTML](https://arxiv.org/html/2407.11050v1)
- Later work builds on Feik et al. for multivariate post-processing (Lakatos, 2025) — [arXiv 2509.02784](https://arxiv.org/pdf/2509.02784v2.pdf). A 2026 paper uses GraphSAGE with edges between stations within 50 km for spatial interpolation of post-processed forecasts — [arXiv 2609.07512](https://arxiv.org/pdf/2609.07512) (abstract-level only)
- GraphCast (Lam et al., Science 382, 2023) is an encode-process-decode GNN with 36.7 M parameters on a six-times-refined icosahedral "multimesh" that keeps edges from every refinement level, so messages travel at several scales. It beat ECMWF HRES on about 90% of verification targets — [arXiv 2212.12794](https://arxiv.org/abs/2212.12794); [DeepMind publication page](https://deepmind.google/research/publications/graphcast-learned-global-weather-forecasting/). The arXiv abstract says 90.0% of 2,760 targets, while the DeepMind page gives 89.3%, a small discrepancy between the two sources.
- Spatio-temporal GNN precipitation nowcasting: a graph dual-stream model with separate spatial and temporal attention plus gated fusion, compared against persistence, SmaAt-UNet and RainNet — [arXiv 2401.07958](https://arxiv.org/html/2401.07958v3); a temporal GCN with a learned adjacency matrix — [arXiv 2309.05828](https://arxiv.org/pdf/2309.05828). Both use gridded radar targets, not rare station events.
- Anemoi-based GNN nowcasting for Switzerland fuses radar, satellite, station and NWP inputs, with stations and grid cells as nodes, and compares against MeteoSwiss INCA — [arXiv 2509.00017](https://arxiv.org/html/2509.00017v2). A Nordic ablation found that adding station observations to a deterministic GNN improves skill at station locations without consistently improving the gridded rain-rate map — [arXiv 2606.18436](https://arxiv.org/html/2606.18436v1) (preprints, not checked for peer review)

### Inferences
- Effective sample size is the binding limit. Feik et al. learned spatial attention from about 2,600 days × 122 stations of continuous targets. Here the signal that separates squall days from snowy, windy days comes from about 85 positive days, or about 17 per LOWO fold (own arithmetic). Attention weights and multi-layer message passing will mostly memorise which storms happened.
- Smallest viable design if one is tried: a single attention or mean-pool layer over a fixed set of at most k = 8 upstream neighbours (see section 5). Inputs would be a few physically named neighbour features (neighbour SSP-like ingredients, neighbour visibility tendency, neighbour onset flag), the output a scalar offset added to the station's log-hazard, hidden size at most 16, strong weight decay and early stopping on LOWO. That is essentially a learned version of the hand-built upstream features, and it should be compared head-to-head with them.
- CPU feasibility is fine. About 5 winters × 151 days × 24 h ≈ 18,100 hourly snapshots of a 207-node graph, about 3.75 M station-hours (own arithmetic). With about 50 float32 features that is about 750 MB, so it fits in 5.8 GB if loaded per winter and run in PyTorch on CPU. Colab is not required for a one-layer model.
- GraphCast-style multimesh ideas don't scale down usefully here. Their value is long-range multi-scale propagation over days, while a 0-3 h squall nowcast needs at most about 150-300 km of upstream context (consistent with the advection result in section 5).
- Expected gain: small (AP change likely within LOWO noise) unless the aggregator encodes advection. Overfitting risk: high for a multi-layer GAT, moderate for a one-layer upstream aggregator. Novelty: moderate (station GNNs exist; none for squalls or visibility onsets). **Verdict: do not build a general GNN. At most, a one-layer upstream aggregator as an ablation against hand-built upstream features.**

### Gaps
- No published study found on station-graph GNNs for rare binary events (a few hundred positives) or on how attention behaves under extreme class imbalance. This is an evidence gap, not evidence of failure.
- I couldn't verify the Feik et al. per-station AP-like metrics or any ablation of the attention vs the Deep Sets components.

## 2. Set and attention models over the regional field ("storm-day context" vector)

### Takeaway
Deep Sets and Set Transformer give principled, permutation-invariant ways to summarise all 207 stations, or a regional HRRR field, into a context vector fed to each station's hazard. This targets the "whole-storm regime over-scored" failure directly. With about 85 event days, the context must be very low-dimensional (1-4 numbers) and should start as hand-built regional aggregates before any learned pooling.

### Cited Findings
- Deep Sets (Zaheer et al., 2017): every permutation-invariant set function can be written as rho(sum over elements of phi(x)). Its noted limit is that it does not model interactions between set elements — [Set Transformer, arXiv 1810.00825](https://arxiv.org/pdf/1810.00825)
- Set Transformer (Lee et al., ICML 2019, PMLR 97:3744-3753) adds attention-based encoding of interactions between elements, pooling by multihead attention, and inducing points that cut self-attention cost from O(n²) to O(nm) — [arXiv 1810.00825](https://arxiv.org/pdf/1810.00825)
- Feik et al. already use a Deep Sets aggregation inside their station GNN (over ensemble members) — [arXiv 2407.11050 HTML](https://arxiv.org/html/2407.11050v1)
- A 2025 visibility-nowcasting preprint reports that domain-informed feature construction can beat architectural complexity for rare-event detection in tabular time series — [arXiv 2512.16967](https://arxiv.org/pdf/2512.16967) (abstract-level only)

### Inferences
- The project's failure mode is a day-level ranking error: the model ranks all stations high on 5 snowy, windy days. A context vector shared by all stations at issue time can only fix this if it carries information that separates squall days from non-squall stormy days. Candidates:
  - regional maximum or upper-quantile of the SSP and its ingredients;
  - the fraction of stations with a sharp HRRR visibility or reflectivity gradient along the flow;
  - whether any station has already had an onset or a sharp visibility drop in the past 1-3 h (the strongest candidate, overlapping with section 3).
- Recommended order:
  1. Hand-built regional aggregates (quantiles of ingredients over the domain or subregion, count of recent onsets or visibility drops) added to the existing model or to a separate day-level model.
  2. A Deep Sets pooled context of dimension 2-4, with phi as a tiny MLP over each station's ingredient vector and rho as a linear map.
  3. A Set Transformer only if step 2 helps, because its interaction modelling has the most parameters and the least data per parameter.
- Leakage check: context features must use only data available at issue time. Under LOWO, the context network must be refit per fold.
- CPU feasibility: trivial (207 elements per set, about 18 k sets). Expected gain: potentially the largest of the methods here for regime-level false alarms, *if* a discriminating regional signal exists. That is testable cheaply with the hand-built aggregates first. Overfitting risk: high for learned context with dimension above about 4. **Verdict: try hand-built regional context first (high priority, low cost). Learned Deep Sets context second. Skip the Set Transformer.**

### Gaps
- No weather application found that uses a learned set-pooled "regime context" for station hazard nowcasting. Searches returned only the generic ML papers.

## 3. Self-exciting point processes (Hawkes, ETAS-like) and neural point processes

### Takeaway
Hawkes and ETAS models formalise "an onset upstream raises nearby hazard soon after". They have been applied to hail and thunderstorm-wind reports, tornado clustering, extreme-precipitation indices and lightning. With 237 onsets, a small parametric spatio-temporal kernel (about 4-8 parameters), aligned with the flow, is fittable and interpretable. Neural point processes are far too data-hungry.

### Cited Findings
- ETAS (Ogata 1988; spatial version Ogata 1998) models earthquakes as a space-time point process in which every event can trigger further events. Its conditional intensity is equivalent to an epidemic branching process, i.e. a Hawkes process with a factorised triggering kernel (Omori-type temporal decay K/(t+c)^p, spatial decay in squared distance). It is a standard reference model in seismology — [Helmstetter & Sornette, arXiv cond-mat/0109318](https://arxiv.org/pdf/cond-mat/0109318v2); [arXiv 2310.02574](https://arxiv.org/pdf/2310.02574). The exact citation of Ogata (1988) as JASA 83:9-27 was not confirmed by these sources (UNVERIFIED).
- Any stationary self-exciting process with finite intensity can be read as a Poisson cluster process (Hawkes & Oakes 1974). Review of self-exciting spatio-temporal point processes and applications — [Reinhart, arXiv 1708.02647](https://arxiv.org/pdf/1708.02647); broader Hawkes review — [arXiv 2405.10527](https://arxiv.org/pdf/2405.10527)
- Severe weather: a 2023 paper in *Environmental and Ecological Statistics* fits marked spatio-temporal self-exciting (ETAS-type) models to US hail and thunderstorm-wind events, 1996-2022 — [doi 10.1007/s10651-023-00593-4](https://dx.doi.org/10.1007/s10651-023-00593-4) (paywalled; journal name, kernel form and fitted branching ratio NOT verified, abstract snippet only)
- Precipitation: a Hawkes-based geostatistical model for extreme-precipitation indices in Maranhão, Brazil uses excitation functions for temporal dependence between events — [GMD 19, 5689, 2026](https://gmd.copernicus.org/articles/19/5689/2026/)
- Lightning: a 2026 NHESS paper models strokes from two UK thunderstorms as spatio-temporal point events from a moving point source with stroke clusters — [NHESS 26, 4997, 2026](https://nhess.copernicus.org/articles/26/4997/2026/nhess-26-4997-2026.pdf) (whether it is formally Hawkes was not confirmed)
- Tornadoes: an earthquake-derived spatio-temporal clustering method applied to severe tornadoes found the 27 April 2011 outbreak (64 severe tornadoes) mostly random, while the 3 May 1999 outbreak showed linear features tied to supercells — [NHESS 16, 2823, 2016](https://nhess.copernicus.org/articles/16/2823/2016/nhess-16-2823-2016.pdf)
- Neural Hawkes (Mei & Eisner, NeurIPS 2017): a continuous-time LSTM whose state jumps at events and decays between them. It allows superadditive, subadditive or inhibitory effects of past events — [NeurIPS proceedings](https://proceedings.neurips.cc/paper/2017/hash/6463c88460bd63bbe256e495c63aa40b-Abstract.html); [arXiv 1612.09328](https://arxiv.org/pdf/1612.09328v3)
- Survey (Shchur et al., IJCAI 2021): neural TPPs encode event history into a fixed-length vector and can learn complex dependencies, whereas classical Hawkes models capture simpler patterns such as self-excitation — [arXiv 2104.03528](https://arxiv.org/abs/2104.03528); [IJCAI](https://www.ijcai.org/proceedings/2021/623)
- Neural spatio-temporal point processes exist for earthquakes and crime: transformer plus normalizing-flow multi-event forecasting — [arXiv 2211.02922](https://arxiv.org/pdf/2211.02922); multivariate spatio-temporal neural Hawkes with learned spatial decay — [arXiv 2602.23629](https://arxiv.org/html/2602.23629). Mohler et al. pioneered Hawkes crime forecasting (cited within the same sources).

### Inferences
- For squalls, "excitation" is a common moving forcing (a front or band passing over successive stations), not causation. A Hawkes term is still the right forecasting device: it converts "station A had an onset at t0" into a raised hazard at station B around t0 + travel time.
- Proposed minimal form: log-hazard_s(t) = f_frozen-ingredients(s,t) + log(1 + sum over past onsets j of alpha · g(Δt − d_js/v_js) · h(cross-flow offset)). Here d_js/v_js is the along-flow travel time using HRRR steering wind, g is a Gaussian or exponential in timing error, and h is a Gaussian in cross-flow distance. That gives about 4-6 parameters (alpha, timing width, cross-flow width, maximum range), fit by maximum likelihood on discrete station-hours (a Bernoulli or Poisson GLM with offset) on CPU in seconds.
- The most important practical twist: the trigger set should include not only labelled onsets but observed visibility drops or SPECI reports upstream, because those arrive sooner and more often than full onsets.
- With 237 onsets, a neural Hawkes or neural STPP with LSTM or transformer state has far more parameters than events. Overfitting risk is very high and interpretability for judges is poor.
- Expected gain: medium to high for the 0-1 h lead and for "second and later" stations in a line. Little help for the first station of a storm, or for days where no squall has started yet. Regime-level false alarms on non-squall days should *fall* relative to the ingredient model, because the excitation term stays near zero when nothing upstream has happened, so ranking shifts toward days with observed activity. Novelty: high (no snow-squall or station visibility Hawkes found). **Verdict: high priority as a small parametric flow-aligned kernel, LOWO-evaluated. Reject neural TPPs.**

### Gaps
- Could not read the full hail/wind ETAS paper. Its triggering kernel, branching ratio and whether excitation improved out-of-sample forecasts are unverified.
- No application of Hawkes or ETAS to precipitation onset at stations, snow bands or visibility drops was found.
- METAR reporting latency (hourly plus SPECI) limits how fast an upstream onset is "observed" at issue time. Latency figures for the project's feed were not researched here.

## 4. Hierarchical, day-level random effects, mixed-effects GBMs and matched within-day designs

### Takeaway
A storm-day random effect, or a within-day conditional design, cleanly separates "which day" from "which station on that day". That is useful for *diagnosis* and for keeping day-level confounding out of station-level effects. But a random effect for a *new* day is unknown at forecast time and defaults to its prior mean, and conditional logistic regression cannot predict absolute probabilities. So these methods must be paired with an issue-time day-level signal (sections 2, 3) to raise forecast AP.

### Cited Findings
- GPBoost (Sigrist, JMLR 2022, "Gaussian Process Boosting") combines tree boosting for the fixed-effects function F(X) with grouped random effects or Gaussian processes, relaxing both the linear-mean assumption of mixed models and the independence assumption of boosting. It handles nested and crossed random effects and high-cardinality categorical variables — [arXiv 2004.02653](https://arxiv.org/abs/2004.02653v7); [GitHub fabsig/GPBoost](https://www.github.com/fabsig/GPBoost)
- Non-Gaussian likelihoods are supported through y ~ p(y|m), m = G(F(X) + Zb) with a link function G. "Latent Gaussian Model Boosting" (IEEE TPAMI 2023) covers this. The CRAN package is at version 1.6.7 (2026-04-27), with a Python package in the repo — [GitHub fabsig/GPBoost](https://www.github.com/fabsig/GPBoost); [CRAN gpboost](https://stat.ethz.ch/CRAN/web/packages/gpboost/index.html). Specific Bernoulli logit or probit support is listed only in the linked parameter docs, which I did not open (UNVERIFIED here).
- Conditional logistic regression conditions on the number of cases per stratum, removing stratum intercepts. That eliminates day-level confounding, but the intercepts are nuisance parameters, so absolute predictions for new observations are impossible — [Wikipedia: Conditional logistic regression](https://www.Wikipedia.org/wiki/Conditional_logistic_regression); [penalizedclr, arXiv 2402.01398](https://arxiv.org/pdf/2402.01398)
- Tree ensembles for matched case-control data exist (conditional logistic regression trees and forests), mainly for variable selection — [PMC11292918](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11292918/)
- Severe-weather event days are heavy-tailed: tornado-day size follows a power law, and most days have none — [ERL, doi 10.1088/1748-9326/9/2/024018](https://dx.doi.org/10.1088/1748-9326/9/2/024018). A Bayesian model of tornado reports notes extra clustering from outbreaks beyond complete spatial randomness — [NOAA repository 32184](https://repository.library.noaa.gov/view/noaa/32184) (snippet only)

### Inferences
- Diagnostic use (cheap, high value): fit the current station features plus a random intercept per storm day (GPBoost, or a GLMM on the model's logit). A large day-effect variance confirms that the false alarms are a day-level problem. The fitted day effects for the 5 bad days show how much "regime" the ingredients miss. Feature effects estimated with day effects included are protected against "this feature is high on outbreak days" confounding.
- Forecast use: the probability factorises naturally as P(onset at s,t) = P(regional squall activity in window | issue-time regional state) × P(station s | activity, station state). Stage 2 can be trained with a within-day (conditional or matched) loss, which compares stations on the same storm day and directly teaches "which station". Stage 1 is a small day- or hour-level model (about 755 winter days × 24 issue hours, own arithmetic) using regional context (section 2) and observed upstream activity (section 3). The product is a proper probability, so AP and Brier are computable.
- Overfitting with about 85 event days: a day-level model can only afford a handful of predictors (rule of thumb about 10 events per parameter suggests at most about 8, a heuristic not sourced here). Stage 2 has 237 positives with within-day controls and is better conditioned.
- CPU: GPBoost and GLMMs fit easily on 3.75 M rows with few features, though GPBoost's Laplace approximation for Bernoulli with many groups may be slow. Subsample negatives per day and re-weight. Novelty: moderate to high in meteorology (no day-random-effect or within-day matched design for convective or visibility nowcasting was found). **Verdict: use day random effects as a diagnostic now (high value, low cost). Build the two-stage regional-activity × within-day model as a medium-priority challenger.**

### Gaps
- No meteorological paper found that uses mixed-effects boosting or within-day conditional likelihoods for station hazard nowcasting.
- Behaviour of GPBoost with about 755 day-groups, a Bernoulli likelihood and 3.75 M rows was not benchmarked. Runtime and memory are unknown.

## 5. Advection-aware relational features (steering-wind upstream selection, travel time, propagating visibility drops)

### Takeaway
Physical advection helps ML nowcasts mainly at longer leads and higher wind speeds. In a CNN thunderstorm study the benefit appeared after about 2 h and grew with wind speed, which matches a 0-3 h squall window with fast-moving bands. Replacing distance-only upstream neighbours with flow-aligned, travel-time-matched neighbours is the cheapest, most interpretable relational upgrade. It also serves as the input that a Hawkes kernel or a one-layer GNN would use.

### Cited Findings
- "Physical Scales Matter" (2025): adding advected inputs (dense Lucas-Kanade optical flow from the last two satellite frames) to a CNN thunderstorm nowcast gave a modest average benefit. Broken down by lead time and wind speed, the benefit appears after about 2 h and grows with wind speed. Receptive-field size also matters — [arXiv 2504.09994](https://arxiv.org/abs/2504.09994v2)
- The paper notes that operational nowcasting is still dominated by physically motivated advection and handcrafted rules — [arXiv 2504.09994](https://arxiv.org/html/2504.09994v1)
- In the Swiss thunderstorm-hazard work, radar was the most important predictor source, ahead of satellite, NWP, lightning and station data — [NHESS 22, 577, 2022](https://nhess.copernicus.org/articles/22/577/2022/nhess-22-577-2022.xml). Leinonen et al.'s recurrent-convolutional nowcasts (lightning, 5-min resolution, 60-min lead; multi-hazard lightning, hail, heavy precipitation) handle spatial context implicitly through convolution on a grid — [arXiv 2203.10114](https://arxiv.org/abs/2203.10114); [arXiv 2211.01001](https://arxiv.org/abs/2211.01001v1)

### Inferences
- Proposed features per station s at issue time t:
  - Steering wind V from HRRR (a 0-3 km or 850-700 hPa mean wind at s; the choice should be fixed before results).
  - Upstream cone: stations j within ±30° of the upwind direction and within about 300 km (own estimate, not sourced).
  - For each j: ETA_js = along-flow distance / |V|.
  - Features: (a) minimum ETA among upstream stations with a visibility drop or onset in the past 1-2 h; (b) count or fraction of the upstream cone with a drop; (c) the drop magnitude at the nearest-ETA station; (d) an indicator for "drop observed upstream but ETA already passed".
- These features are interpretable for judges ("the line is 40 minutes upwind") and give the model a station-specific within-day signal. That is exactly what separates squall-line stations from merely snowy stations on the same day.
- Risk: HRRR steering-wind errors and band-relative motion (squall lines often move with the front, not the mean wind) blur ETAs. Use wide timing tolerances, and possibly also an empirical motion estimated from the sequence of upstream onsets (a two-station "track" speed).
- CPU: trivial (a precomputed 207 × 207 bearing/distance table plus per-hour vector ops). Overfitting risk: low if features are fixed by physics, not tuned. Expected gain: medium to high at 1-3 h leads on line events. Novelty: moderate (advection in grid nowcasts is old; flow-aligned station-to-station visibility propagation for squalls was not found). **Verdict: highest priority, first to implement. It is a prerequisite for the Hawkes kernel and any GNN.**

### Gaps
- No published snow-squall propagation speed climatology was retrieved in this search, so the ±30° cone and 300 km range are not sourced.
- No study found comparing distance-based vs flow-aligned upstream station selection for station nowcasts.

## 6. Novelty: applications to snow squalls or station-level convective or visibility nowcasting

### Takeaway
No published ML snow-squall visibility nowcast was found, let alone one using cross-station, Hawkes or storm-day structure. Existing work is a 2026 thesis laying groundwork with satellite variables and a 2024 AMS proposal for an ML training database. Station-relational ML (GNN post-processing) exists only for continuous variables such as temperature.

### Cited Findings
- A 2026 UW-Madison MS thesis on Pennsylvania snow squalls argues that radar nowcasting over 0-3 h is limited by beam overshooting and coverage gaps. It finds CLAVR-x satellite variables identify most squall types except parallel "streamer" bands, and describes itself as groundwork for ML nowcasting — [Tillman MS thesis](https://meteor.wisc.edu/aosjournal/Volume48/Tillman_MS.pdf)
- A 2024 AMS Annual Meeting abstract and poster propose a training database of remote-sensing, in situ and model data for an AI/ML snow-squall product, including a ProbSevere-like severity tool — [AMS 104th, Paper 429178](https://ams.confex.com/ams/104ANNUAL/webprogram/Paper429178.html); [poster](https://ams.confex.com/ams/104ANNUAL/webprogram/Handout/Paper429178/Lapenta%20Poster.pdf)
- Visibility nowcasting ML exists for fog and aviation: SVR dense-fog nowcasts beat persistence (Frontiers in Earth Science 2024) — [doi 10.3389/feart.2023.1321422](https://www.frontiersin.org/journals/earth-science/articles/10.3389/feart.2023.1321422/pdf); a physics-informed lightweight ML for aviation visibility across climate regimes — [arXiv 2512.16967](https://arxiv.org/pdf/2512.16967). Neither uses cross-station relational structure (abstract-level check).
- Station GNNs: temperature post-processing (Feik et al. 2024) and multivariate follow-ups — [arXiv 2407.11050](https://arxiv.org/abs/2407.11050); [arXiv 2509.02784](https://arxiv.org/pdf/2509.02784v2.pdf)

### Inferences
- Any of these would be novel for snow squalls: flow-aligned upstream propagation features, a flow-aligned Hawkes kernel on visibility onsets, a regional storm-day context, or a within-day conditional design. The Hawkes/ETAS analogy (seismology aftershocks to squall-line passage) is especially explainable to judges and clearly novel in this domain.

### Gaps
- Searches were in English and limited to about 20 queries. Grey literature (NWS technical attachments, conference preprints) on squall propagation tools may exist and was not exhaustively searched.

## 7. Comparative verdicts (evidence, gain, CPU, overfitting with about 85 event days, novelty)

### Takeaway
Ranked by expected value per unit of risk: (1) flow-aligned upstream features, (2) a small parametric flow-aligned Hawkes term, (3) hand-built regional storm-day context plus a day-random-effect diagnostic, (4) a two-stage regional × within-day model, (5) a learned Deep Sets context, (6) a one-layer upstream GNN aggregator as an ablation. Reject multi-layer GNNs, GraphCast-style meshes, Set Transformers and neural point processes for this data size.

### Cited Findings
- Station GNN gains on dense continuous data are about 1-2% CRPS with GPU training — [arXiv 2407.11050 HTML](https://arxiv.org/html/2407.11050v1)
- Advection gains concentrate at more than 2 h leads and high wind speeds — [arXiv 2504.09994](https://arxiv.org/abs/2504.09994v2)
- Classical Hawkes models capture self-excitation with few parameters; neural TPPs learn richer dependencies but need more data — [Shchur et al. 2021](https://arxiv.org/abs/2104.03528)
- Within-stratum conditional likelihoods remove stratum confounding but cannot give absolute predictions — [arXiv 2402.01398](https://arxiv.org/pdf/2402.01398)
- GPBoost combines boosting with grouped random effects — [arXiv 2004.02653](https://arxiv.org/abs/2004.02653v7)

### Inferences

| Method | Evidence base | Expected AP gain / regime-FA cut | CPU (5.8 GB) | Overfit risk (85 event days) | Novelty (squalls) | Verdict |
|---|---|---|---|---|---|---|
| Flow-aligned upstream features (ETA, cone, propagated vis drops) | Advection helps after about 2 h, more at high wind (2504.09994) | Medium-high on line events; station-specific within-day signal | Trivial | Low (physics-fixed) | Moderate-high | **Do first** |
| Parametric flow-aligned Hawkes / ETAS term (4-6 params) | ETAS standard; applied to hail/wind (details unverified) | Medium-high at 0-2 h, for later stations in a line | Seconds | Low-moderate | High | **Do second** |
| Hand-built regional context (domain quantiles, recent-onset counts) | Generic; feature construction beats architecture (2512.16967) | Possibly largest regime-FA cut, if signal exists | Trivial | Moderate (keep 1-4 features) | Moderate | **Do (cheap test)** |
| Day random effect (GPBoost/GLMM) as diagnostic | GPBoost JMLR 2022 | None directly; quantifies the day-level error and de-confounds effects | Minutes to hours | Low | Moderate | **Do as diagnostic** |
| Two-stage: regional activity × within-day conditional station model | CLR theory; no met application found | Medium; targets the exact failure | Easy | Moderate (stage 1 small) | High | Challenger, medium priority |
| Learned Deep Sets context (dim 2-4) | Deep Sets theory only | Unknown; beats hand-built only if pooling finds new signal | Easy | High | Moderate | Only after hand-built test |
| One-layer upstream GNN aggregator | Feik 2024 (continuous, dense) | Small over hand-built upstream features | Easy on CPU | Moderate-high | Moderate | Ablation only |
| Multi-layer GAT / GraphCast-style mesh | Dense-data successes | Unlikely positive | Colab needed for tuning | Very high | Low-moderate | Reject |
| Set Transformer context | Generic ML | Unlikely over Deep Sets | Easy | Very high | Moderate | Reject |
| Neural Hawkes / neural STPP | Earthquake/crime benchmarks | Unlikely with 237 events | Colab | Very high | High but indefensible | Reject |

- Fair-test notes:
  - All of these are retrospective challengers on development winters with LOWO. The frozen live model is untouched.
  - The steering-wind level, cone angle, timing tolerance and regional-context feature list should be registered before LOWO results are seen, matching the project's pre-registration habit.
  - Report AP with day-block bootstrap intervals, because 85 event days make AP noisy. Also report the share of false alarms on the top-5 days, the metric this work targets.

### Gaps
- None of the expected-gain levels above come from a measured experiment on squall or visibility data. They are judgments from the cited analogues and must be confirmed by LOWO runs.
