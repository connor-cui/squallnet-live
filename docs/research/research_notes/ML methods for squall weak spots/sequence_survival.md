# Sequence models and deep survival models for lead-time-aware squall nowcasting

Scope: how to make SquallNet-Live's 30/60/120/180-min onset probabilities lead-time aware (so the 180-min forecast can rank stations differently from the 60-min one) and raise AP, using deep survival / hazard models and sequence architectures, with feasibility on a 5.8 GB RAM CPU (Colab acceptable for small training jobs). Development winters only. Items marked "(not re-fetched this session)" are well-known papers cited from prior knowledge with their DOI/arXiv ID; the specific claims attributed to them should be spot-checked before they go in anything Connor presents.

Why the current model cannot separate the horizons (structural diagnosis, used throughout): log h_k = g(x) + b_k + t(z), with the same x (one HRRR snapshot valid at issue + 60 min) for every segment k. Then the cumulative hazard is H_K = exp(g(x) + t(z)) * sum_k exp(b_k) (times segment widths), i.e. every horizon is the same station score times a horizon constant. P = 1 - exp(-H) is a monotone function of that score, so the ranking at 30, 60, 120 and 180 min is mathematically identical up to whatever part of the model is not shared. The observed Spearman 0.984 is what this structure predicts, and a per-segment scale on the same inputs only bends the score monotonically, which is why it did not help. Only inputs (or interactions) that differ by segment can change the ranking.

## Which deep survival models handle covariates that change over the prediction window (segment-specific HRRR values), and how do they behave with few events?

### Takeaway
Almost none of the named deep survival models (DeepSurv, DeepHit, Nnet-survival, pycox LogisticHazard/PC-Hazard, Dynamic-DeepHit, survival transformers) take covariates that vary across the future prediction window; they use baseline covariates or a covariate history up to the prediction time. The family that does is the discrete-time / piecewise-exponential hazard in "long" (person-period) format, where each interval row carries its own covariate values; SquallNet is already a model of this family, so the fix is to feed each segment its own lead-matched HRRR ingredients rather than to switch architectures.

### Cited Findings
- Kvamme & Borgan (Lifetime Data Analysis 2021, vol. 27, 710–736) compare discrete-time neural survival parameterizations: the hazard form (Logistic-Hazard, as in Gensheimer & Narasimhan's Nnet-survival) "typically performs better than the PMF parametrization" (DeepHit-style) for both discrimination and calibration; PC-Hazard (piecewise-constant continuous hazard) is highly competitive — [Kvamme & Borgan 2021, PMC open access](https://pmc.ncbi.nlm.nih.gov/articles/PMC8536596); [Springer DOI 10.1007/s10985-021-09532-6](https://link.springer.com/article/10.1007/s10985-021-09532-6)
- Same paper: "the choice of discretization has a larger impact on performance than the choice of method"; on the smallest simulated training set (n = 3000) a 25-point grid did best and 100–250 points did much worse, attributed to coarser grids needing fewer parameters; a 5-point grid worked well only for interpolated/PC-Hazard estimates — [Kvamme & Borgan 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8536596)
- Same paper: DeepHit had strong concordance but poor integrated Brier score, because it is "designed for discrimination rather than well-calibrated estimates"; MTLR is equivalent to a PMF model and adds no known benefit — [Kvamme & Borgan 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8536596)
- Same paper explicitly does not address time-varying covariates; it uses only information available at the start, and names landmarking as future work for dynamic prediction — [Kvamme & Borgan 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8536596)
- Event counts in the Kvamme & Borgan real-data benchmarks were roughly 560 (NWTCO) to ~6,000 (SUPPORT) events (derived from Table 1 sizes and censoring rates), all larger than SquallNet's 237 positives — [Kvamme & Borgan 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8536596)
- DeepHit (Lee et al., AAAI 2018) parameterizes the probability mass over a discrete time grid and adds a ranking loss; it was the first PMF-form neural survival model — [Lee et al. 2018, AAAI](https://ojs.aaai.org/index.php/AAAI/article/view/11842); description of PMF lineage in [Kvamme & Borgan 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8536596)
- Dynamic-DeepHit (Lee, Yoon & van der Schaar, IEEE TBME 2019/2020) uses a shared RNN (with attention) over the longitudinal measurement history up to the prediction time, feeding cause-specific heads; an auxiliary loss makes it predict the next covariate values. It conditions on the past history, not on covariate values inside the future prediction window — [NSF PAR copy](https://par.nsf.gov/servlets/purl/10099761); later transformer extension TraCeR (competing risks with longitudinal covariates) — [arXiv 2512.18129](https://arxiv.org/html/2512.18129v1)
- Gensheimer & Narasimhan (PeerJ 2019, doi 10.7717/peerj.6257): discrete-time survival network with one hazard output per time interval, non-proportional hazards allowed — (not re-fetched this session) [PeerJ DOI](https://doi.org/10.7717/peerj.6257); the hazard-per-interval description is confirmed in [Kvamme et al. JMLR 2019](https://jmlr.org/papers/volume20/18-424/18-424.pdf)
- DeepSurv (Katzman et al., BMC Med Res Methodol 2018, doi 10.1186/s12874-018-0482-1) is a neural Cox proportional-hazards model with baseline covariates — (not re-fetched this session) [DOI](https://doi.org/10.1186/s12874-018-0482-1). Cox-Time (Kvamme, Borgan & Scheel, JMLR 2019) relaxes proportionality by putting time into the network input — [JMLR 2019](https://jmlr.org/papers/volume20/18-424/18-424.pdf)
- Bender, Rügamer, Scheipl & Bischl (ECML PKDD 2020) reduce survival analysis to a Poisson-likelihood problem by data augmentation (piecewise exponential model, PEM); any learner that optimizes a Poisson likelihood (gradient boosted trees, neural networks, model-based boosting) can then be used, and the framework includes time-varying features — [arXiv 2006.15442](https://arxiv.org/abs/2006.15442v2); a 2025 follow-up implements these reductions inside standard ML workflows — [Piller et al., arXiv 2508.05715](https://arxiv.org/html/2508.05715)
- DeepPAMM (Kopper, Wiegrebe, Bischl, Bender & Rügamer, PAKDD 2022) combines a structured, interpretable additive predictor with neural components inside the piecewise-exponential framework; its stated scope includes time-varying features; reported competitive with other ML approaches "while maintaining interpretability" — [arXiv 2202.07423](https://arxiv.org/abs/2202.07423); precursor semi-structured deep PEM — [arXiv 2011.05824](https://arxiv.org/pdf/2011.05824)
- Small-data evidence: a large neutral benchmark of ~18–19 survival models on 32–34 low-dimensional datasets found that on discrimination "no method significantly outperforms the Cox model" — [Burk et al., arXiv 2406.04098](https://arxiv.org/html/2406.04098v2); journal version noted on [PubMed 41992491](https://pubmed.ncbi.nlm.nih.gov/41992491/). A late-2025 preprint argues deep methods are under-represented in such benchmarks — [arXiv 2611.24837](https://arxiv.org/pdf/2611.24837)
- Review of deep survival methods (catalogue, not a benchmark) — [Wiegrebe et al., Artificial Intelligence Review 2024](https://oa-fund.ub.uni-muenchen.de/1331/1/s10462-023-10681-3.pdf)
- Discrete-time hazard models with time-varying covariates in person-period format are standard statistics (Singer & Willett 1993, doi 10.3102/10769986018002155; Tutz & Schmid 2016, *Modeling Discrete Time-to-Event Data*, doi 10.1007/978-3-319-28158-2) — (not re-fetched this session)

### Inferences
- SquallNet already is a discrete-time hazard network (Logistic/PC-Hazard family). The Kvamme & Borgan evidence says that family is the right one (better calibrated than DeepHit's PMF form), and that a coarse grid (SquallNet's 4 segments) is the right choice at small n. Switching to DeepHit, DeepSurv or Nnet-survival would not by itself fix the 180-min ranking because none of them feeds segment-specific covariates.
- The direct fix is the PEM/long-format move: one row per (station, issue, segment k) with that segment's own covariates x_k (HRRR ingredients valid at the segment's lead), and log h_k = g(x_k) + b_k + t(z, x_k, k). The shared monotone curve g stays one curve, so interpretability is kept: "the same physics, evaluated at the time the squall would happen."
- These HRRR values are "known-at-issue future covariates" (forecasts issued before the forecast time), not realized future observations. This matters for the fair test: METAR values after issue time must never enter a segment's row; only HRRR cycles that had actually arrived by issue time may be used. Check HRRR latency on AWS before fixing which cycle feeds which segment (UNVERIFIED here).
- Because segments then have different x_k, H_K no longer factorizes into "station score × horizon constant", so the 180-min ranking can differ from the 60-min ranking. This is the mechanism the per-segment scale lacked.
- Dynamic-DeepHit-style history encoders are relevant only to the METAR-history side (replace hand trends), not to the segment-HRRR side; see next question for whether that is worth it at 237 positives.
- With 237 positives and ~4 segments, the long-format expansion multiplies rows by up to 4 (each issue contributes rows up to its event segment, or all 4 if no event). Memory is tiny for tabular rows; this is CPU-feasible.

### Gaps
- No benchmark found of deep survival models with fewer than ~500 events; the 237-positive regime is below all the cited evaluations.
- Did not verify whether the Nnet-survival paper discusses time-varying covariates explicitly.
- DeepPAMM full text and code availability were not checked.

## Do TCNs, GRUs or small transformers over the METAR history and HRRR f01–f04 trajectory beat hand-made trend features on small tabular time series?

### Takeaway
Evidence says probably not at this data size: tree models on well-built windowed/lag features match or beat deep sequence models on medium-sized tabular and forecasting problems, and simple linear models beat transformer forecasters on standard benchmarks. With 237 events and sequences only 1–4 h long (METAR) or 4 steps long (HRRR f01–f04), a learned sequence encoder has little to discover that explicit trend/lag features do not already give; the cheap, low-risk sequence option is random-convolution features (ROCKET/MiniRocket) or simply adding per-lead HRRR values as features.

### Cited Findings
- Elsayed et al. (2021): a gradient-boosted regression tree with a window-based input transformation (flattened lagged targets plus exogenous features) outperformed all eight state-of-the-art deep forecasting models they compared on nine datasets; naively configured GBRT did worse, so the input windowing was the key factor — [arXiv 2101.02118](https://arxiv.org/abs/2101.02118)
- Grinsztajn, Oyallon & Varoquaux (NeurIPS 2022 Datasets & Benchmarks): tree-based models remain state of the art on medium-sized tabular data (~10k samples), and neural networks are hurt by uninformative features and by being biased toward overly smooth functions — (not re-fetched this session) [arXiv 2207.08815](https://arxiv.org/abs/2207.08815)
- Zeng et al. (AAAI 2023), "Are Transformers Effective for Time Series Forecasting?": a one-layer linear model (LTSF-Linear) beat Transformer-based long-horizon forecasters on their benchmarks — (not re-fetched this session) [arXiv 2205.13504](https://arxiv.org/abs/2205.13504)
- Temporal Fusion Transformer (Lim et al., IJF 2021, vol. 37, 1748–1764) is the standard deep architecture that explicitly separates static covariates, past-observed inputs and "future-known" time-varying inputs for multi-horizon forecasts, using variable selection networks, recurrent local processing and interpretable attention — [EconPapers record, DOI 10.1016/j.ijforecast.2021.03.012](https://econpapers.repec.org/RePEc:eee:intfor:v:37:y:2021:i:4:p:1748-1764); [arXiv 1912.09363](https://arxiv.org/abs/1912.09363v3)
- ROCKET (Dempster, Petitjean & Webb, Data Min. Knowl. Disc. 2020) uses thousands of random convolutional kernels as fixed features plus a linear classifier, reaching state-of-the-art time-series classification accuracy at a small fraction of the compute of deep models — (not re-fetched this session) [arXiv 1910.13051](https://arxiv.org/abs/1910.13051)
- TCNs (Bai, Kolter & Koltun 2018) are dilated causal 1-D convolutions reported to match or beat LSTMs/GRUs on sequence benchmarks — (not re-fetched this session) [arXiv 1803.01271](https://arxiv.org/abs/1803.01271)
- Leinonen, Hamann & Germann (AIES 2022) used a recurrent-convolutional network for lightning nowcasting at 5-min steps to 60 min, but on gridded radar/satellite/lightning/NWP fields over Switzerland, i.e. a large spatial dataset, not a small station table — [arXiv 2203.10114](https://arxiv.org/abs/2203.10114); DOI 10.1175/AIES-D-22-0043.1

### Inferences
- METAR sequences: SquallNet's 60–180 min trend features are already the "windowing" that Elsayed et al. found decisive. A GRU/TCN over the same 3 hours of hourly METARs sees about 3–4 time steps, which is too short for learned temporal filters to beat differences/slopes. Expected AP gain: small or negative; overfitting risk: high at 237 positives.
- HRRR f01–f04: this "trajectory" is 4 values per ingredient. Its useful content is "ingredient at the segment's own lead" (handled by the long-format hazard) plus maybe "max over the window" and "change from f01 to f04". These are 2–3 hand features; no sequence model needed.
- If a learned sequence encoder is tried at all, the cheapest defensible one is MiniRocket-style random-kernel features over higher-frequency METAR (5-min/1-min ASOS, if available) fed to a regularized linear/hazard layer: no backprop through the encoder, CPU-fast. Treat as an optional ablation, not critical path.
- TFT's input taxonomy is useful vocabulary for the write-up even if TFT itself is not used: METAR history = past-observed, HRRR f01–f04 = future-known, station climatology/terrain = static.

### Gaps
- No found benchmark specific to rare-event classification (prevalence well under 1%) on short meteorological station sequences comparing GRU/TCN against trend features.
- Did not verify ROCKET's behaviour on extremely imbalanced labels.

## Which lead-time-aware designs from nowcasting (per-lead heads, lead-time embeddings as in MetNet, monotone-in-lead constraints) are portable to a small station model?

### Takeaway
MetNet conditions one network on lead time by concatenating a one-hot lead vector to the inputs; MetNet-2/3 instead let a lead-time embedding scale and shift every layer (FiLM-style). Both are portable to a small station hazard model as "segment index modulates the trigger MLP", but they only help when the inputs themselves contain lead-relevant information; the bigger portable idea is giving each lead its own lead-matched NWP input. Monotone-in-lead consistency is automatic in a cumulative-hazard model.

### Cited Findings
- MetNet (Sønderby et al. 2020): lead time is encoded as an integer then a one-hot vector, tiled over space and concatenated with input features so the computation is "aware of the lead time of the prediction from the very outset"; one model covers targets from 2 to 480 min in 2-min steps; each forward pass predicts one lead time as a 512-way categorical distribution over precipitation rate; no joint modeling across leads is described and no comparison to per-lead models is reported — [ar5iv 2003.12140](https://ar5iv.labs.arxiv.org/html/2003.12140)
- MetNet-2 (Espeholt et al. 2022): lead time is passed through dense layers producing a scale and a bias applied after each convolutional layer, making each layer's output depend strongly on lead time (FiLM-like, though not named so in the snippet seen) — [arXiv 2111.07470](https://arxiv.org/pdf/2111.07470) (detail from search snippet of the appendix; not read in full)
- MetNet-3 (Andrychowicz et al. 2023) follows MetNet-2, embedding lead time into 32 dimensions applied as additive and multiplicative factors before each activation/attention block — [arXiv 2306.06079](https://arxiv.org/pdf/2306.06079) (from search snippet; not read in full)
- Leinonen et al. (2022) lightning nowcasting: skill fell from CSI 0.75 at 5 min to 0.32 at 60 min; focal loss gave only a small benefit over cross-entropy, which the authors say is viable when recalibration is impractical; they also give guidance on class weighting and calibration — [arXiv 2203.10114](https://arxiv.org/abs/2203.10114)
- SuMo-net (Rindt et al., AISTATS 2022) enforces monotonicity in time through monotone time-dependent weights, so the survival curve is valid by construction and the model can be trained on the right-censored log-likelihood (the proper scoring rule); reports state-of-the-art log-likelihood with 20–100x faster inference — [PMLR v151](https://proceedings.mlr.press/v151/rindt22a.html); [arXiv 2103.14755](https://arxiv.org/abs/2103.14755)
- Same paper shows time-dependent concordance, integrated Brier score, binomial log-likelihood and survival-CRPS are not proper scoring rules, while the right-censored log-likelihood is — [arXiv 2103.14755](https://arxiv.org/abs/2103.14755)

### Inferences
- Portable designs, in increasing complexity, for SquallNet:
  1. Lead-matched inputs (the long-format change above): g(x_k) with x_k = HRRR ingredients interpolated to segment k's mid-time. Keeps one monotone ingredient curve. Highest expected gain, near-zero compute cost.
  2. Segment-conditioned trigger: t(z, x_k, e_k), where e_k is a one-hot or small embedding of segment k concatenated to the trigger MLP input (MetNet-1 style). Lets trigger effects (e.g. a current pressure jump) matter at 30 min but fade by 180 min. Roughly 4–8 extra parameters per hidden unit; fine.
  3. FiLM-style modulation (MetNet-2/3): segment embedding produces scale/shift for the trigger MLP hidden layer. More flexible than (2) but more parameters; with 237 positives use only with strong weight decay, and only if (2) is clearly insufficient.
  4. Lead-dependent weighting of the monotone ingredient term, e.g. log h_k = a_k * g(x_k) + b_k with a_k > 0. Keeps monotonicity. Note this alone (with a single snapshot) is the per-segment scale that already failed; it is useful only once x_k is lead-matched.
  5. Separate per-lead heads (independent networks per horizon): this is what LightGBM-per-horizon does; it gains at 180 min but discards the hazard structure and can produce crossing probabilities (see next question).
- Monotone-in-lead (P(30) ≤ P(60) ≤ P(120) ≤ P(180)) is guaranteed by the cumulative-hazard construction because each segment hazard is positive; no SuMo-net-style constraint is needed for the horizon axis. Monotonicity in the physical ingredients is a separate constraint SquallNet already has and should keep on g.
- Train on the hazard (censored) log-likelihood, which Rindt et al. identify as the proper score; AP and Brier are evaluation metrics, not training losses.

### Gaps
- MetNet-2 and MetNet-3 conditioning details were read only from search snippets, not from the full papers.
- No published ablation found comparing one-hot lead input vs FiLM vs per-lead heads at small data sizes.

## Multi-horizon consistency: cumulative hazard vs separate per-horizon classifiers, and calibration consequences

### Takeaway
A cumulative hazard gives coherent, nested, monotone probabilities across horizons and shares the scarce positives across all horizons; separate per-horizon classifiers are more flexible (each horizon gets its own ranking, which is why LightGBM gains at 180 min) but can cross, waste data, and need per-horizon calibration. A hybrid keeps the hazard structure while giving each segment its own covariates and its own trigger modulation, and can be fitted with LightGBM itself in long format.

### Cited Findings
- In the piecewise-exponential reduction, any learner with a Poisson objective (including gradient-boosted trees) can fit the hazard on augmented interval data, with time-varying features — [Bender et al., arXiv 2006.15442](https://arxiv.org/abs/2006.15442v2); the XGBoost demonstration is noted in the same search context — [Piller et al. 2025, arXiv 2508.05715](https://arxiv.org/html/2508.05715)
- Kvamme & Borgan: hazard parameterizations were better calibrated (integrated Brier score) than PMF/DeepHit-style ones, which favoured discrimination — [Kvamme & Borgan 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8536596)
- Independently estimated probability or quantile curves can cross; monotone rearrangement (sorting the estimated curve) fixes crossing and does not increase estimation error — Chernozhukov, Fernández-Val & Galichon, "Quantile and probability curves without crossing", Econometrica 2010, doi 10.3982/ECTA7880 — (not re-fetched this session) [DOI](https://doi.org/10.3982/ECTA7880)
- MetNet predicts each lead time with a separate forward pass and describes no joint structure across leads, i.e. it is a lead-conditioned independent-per-lead design — [ar5iv 2003.12140](https://ar5iv.labs.arxiv.org/html/2003.12140)
- Rindt et al.: the right-censored log-likelihood is a proper scoring rule, which supports fitting the multi-horizon model jointly through the hazard likelihood — [arXiv 2103.14755](https://arxiv.org/abs/2103.14755)

### Inferences
- Data efficiency: in a hazard model, a squall at minute 20 is a positive in every horizon and also tells the model the station survived 0–20 min; per-horizon classifiers treat 180-min labels as a separate problem. With 237 positives this sharing matters, and it is a defensible reason (for the interview) to keep the hazard form.
- Calibration: the hazard model needs one calibration of a coherent family (the project already found log-cumulative-hazard calibration fixed v1's 180-min skill, per commit 5daae75); per-horizon classifiers need four separate calibrators, each fitted on the same few positives, plus crossing repair.
- LightGBM's gain at 180 min (AP 0.053 vs 0.038) is evidence that horizon-specific ranking information exists in the current features. Two ways to get it without leaving the hazard family: (a) a "discrete-time hazard GBDT" — LightGBM on long-format rows with segment index and lead-matched HRRR features as inputs, binary/Poisson objective, monotone_constraints on ingredient columns; probabilities composed as 1 − prod(1 − h_k). This is a strong challenger that is both monotone in lead and horizon-specific. (b) The neural version (lead-matched g plus segment-conditioned trigger).
- A cheap diagnostic before building anything: compute the Spearman between 60- and 180-min forecasts of the per-horizon LightGBM. If it is far below 0.984, the information is horizon-specific; if near it, the AP gain may come from calibration/shape rather than ranking.
- If per-horizon classifiers are ever used in a blend, apply monotone rearrangement across horizons per issue before scoring.

### Gaps
- No direct empirical comparison found (in weather or elsewhere) of cumulative-hazard vs per-horizon classifiers at a few hundred events.
- The LightGBM 60-vs-180 Spearman is not reported in the brief; it should be computed on development winters.

## Novelty: are deep survival or hazard models already used for weather onset nowcasting?

### Takeaway
I found no published neural hazard/survival model for weather-onset nowcasting (convective initiation, squall or visibility onset, lightning onset). The closest analogue is a 2025 deep survival model for solar flares (space weather); meteorological "time-to-event" problems such as lightning cessation have used logistic/GLM classifiers rather than survival models. A lead-matched, monotone-ingredient discrete-time hazard network for snow squall onset therefore looks novel, with the caveat that absence in a short search is not proof.

### Cited Findings
- Deep survival analysis for solar flare forecasting (A&A 703, A99, Nov 2025, doi 10.1051/0004-6361/202555839): uses deep survival analysis on photospheric vector magnetograms to estimate the likelihood and timing of the next flare, with an SVM turning continuous predictions into warnings on a flexible time boundary; motivated by fixed-window classifiers losing time-dependent information — [A&A abstract](https://www.aanda.org/articles/aa/abs/2025/11/aa55839-25/aa55839-25.html); poster with preliminary results — [ESPM-17 contribution](https://indico.ict.inaf.it/event/2553/contributions/19690/contribution.pdf). (Full text returned HTTP 403; model details such as Cox-based vs discrete-time were seen only in a search summary and are UNVERIFIED.)
- A 2025 flare-forecasting review describes deep survival analysis as recasting flare forecasting from fixed-window classification to a time-to-event problem — [arXiv 2511.20465](https://arxiv.org/pdf/2511.20465)
- Lightning cessation forecasting (dual-pol radar + lightning mapping array) used a bootstrapped GLM / binary logistic regression with six predictors, i.e. classification, not survival — [DTIC AD1056257](https://apps.dtic.mil/sti/pdfs/AD1056257.pdf); [Vaisala-hosted copy](https://www.vaisala.com/sites/default/files/documents/Forecasting%20Lightning%20Cessation%20Using%20Dual-Polarization%20Radar%20and%20Lightning%20Mapping%20Array%20_N.%20Holden%20et%20al.pdf)
- A classical proportional-hazards model has been used for ionospheric storm occurrence risk (space weather, not neural) — [arXiv 1305.5812](https://arxiv.org/pdf/1305.5812)
- Lightning nowcasting with deep learning (Leinonen et al. 2022) and its multi-hazard follow-up treat each lead time as an occurrence-classification target, not a hazard — [arXiv 2203.10114](https://arxiv.org/abs/2203.10114); [arXiv 2211.01001](https://arxiv.org/pdf/2211.01001)
- MetNet treats each lead as its own conditional categorical prediction, also not a hazard — [ar5iv 2003.12140](https://ar5iv.labs.arxiv.org/html/2003.12140)

### Inferences
- Defensible novelty claim (to be phrased by Connor): a discrete-time hazard network whose per-segment hazard uses physically monotone ingredient curves evaluated at lead-matched NWP inputs, giving nested, monotone-in-lead onset probabilities, has no direct precedent found in the weather literature. Neither deep survival models nor hazard models are new in themselves; the combination and the application are.
- Prior work to cite as neighbours: MetNet (lead conditioning), Leinonen (lightning nowcasting), PEM/DeepPAMM (interpretable hazard with time-varying features), solar-flare deep survival (closest "event onset as survival" analogue).

### Gaps
- Searches did not cover AMS conference preprints, NOAA tech memos or non-English literature; a hazard-style onset model there cannot be ruled out.
- No search was done for "time-to-event" in aviation weather (ceiling/visibility onset at airports), which is the most likely place for a precedent.

## Per-method verdicts: evidence, expected gain, CPU feasibility, risk, novelty

### Takeaway
The highest-value, lowest-risk change is not a new architecture: give each hazard segment its own HRRR ingredients (f01–f04 interpolated to the segment's lead) in long format, keep the single monotone ingredient curve, and add a segment embedding to the trigger MLP. Fit the same long-format table with LightGBM as a hazard challenger. Sequence encoders and DeepHit-family models are low expected value at 237 positives.

### Cited Findings
- Hazard form beats PMF (DeepHit) on calibration; coarse grids suit small data — [Kvamme & Borgan 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8536596)
- PEM reduction lets GBDTs and NNs fit hazards with time-varying features — [Bender et al. 2020](https://arxiv.org/abs/2006.15442v2); interpretable structured + deep hazard — [DeepPAMM](https://arxiv.org/abs/2202.07423)
- Windowed-feature GBRT beats deep forecasters — [Elsayed et al. 2021](https://arxiv.org/abs/2101.02118)
- Cox remains a hard-to-beat default on low-dimensional survival data — [Burk et al. 2024](https://arxiv.org/html/2406.04098v2)
- Lead conditioning by one-hot input or FiLM-style modulation — [MetNet](https://ar5iv.labs.arxiv.org/html/2003.12140); [MetNet-2](https://arxiv.org/pdf/2111.07470); [MetNet-3](https://arxiv.org/pdf/2306.06079)
- Dynamic-DeepHit conditions on covariate history, not future-window covariates — [Lee et al., NSF PAR](https://par.nsf.gov/servlets/purl/10099761)

### Inferences
Verdict table (expected gains are judgements from the structural argument and the cited evidence, not measured results):

| Option | What changes | Evidence | Expected AP gain at 120/180 min | CPU feasibility | Risk | Novelty | Verdict |
|---|---|---|---|---|---|---|---|
| A. Lead-matched ingredients in long-format hazard (g(x_k)) | Each segment gets HRRR ingredients valid at its own lead; same monotone curve | PEM/time-varying-covariate theory; structural proof that shared x forces identical ranking | Moderate; the only change that can break the 0.984 ranking tie by construction | Trivial (4x rows, tabular) | Low; must respect HRRR latency (no future info) | Moderate, in combination | Do first |
| B. Segment embedding in trigger MLP (MetNet-1 style) | t(z, x_k, onehot(k)) | MetNet lead conditioning | Small to moderate, on top of A | Trivial | Low–moderate (overfit; use weight decay) | Low | Do with A, as ablation |
| C. FiLM-style lead modulation (MetNet-2/3) | Segment embedding scales/shifts hidden units | MetNet-2/3 | Small beyond B | Easy | Moderate (more params, 237 positives) | Low | Only if B is insufficient |
| D. Discrete-time hazard LightGBM (long format, monotone constraints) | GBDT fits h_k with segment + lead-matched features | Bender et al.; Elsayed; Grinsztajn | Likely ≥ per-horizon LightGBM while staying coherent | Easy on CPU | Low | Low–moderate | Build as challenger |
| E. Per-horizon classifiers + rearrangement | Independent models per horizon, sorted to avoid crossing | Chernozhukov et al. 2010; current LightGBM result | Already shown at 180 min | Easy | Crossing, 4 calibrators, data split across horizons | None | Keep as baseline only |
| F. DeepHit / Dynamic-DeepHit | PMF output + ranking loss; RNN over history | Kvamme & Borgan; Lee et al. | Unlikely; no future-window covariates; poorer calibration | Feasible (small) | Moderate–high | Low | Skip |
| G. DeepSurv / Cox-Time | Neural Cox | Katzman; Kvamme et al. | None for lead awareness (static covariates) | Feasible | Proportional hazards repeats the current problem (DeepSurv) | Low | Skip |
| H. GRU/TCN/small transformer over METAR history | Learned encoder replaces trend features | Elsayed; Grinsztajn; Zeng | Small or negative with 3–4 hourly steps | Feasible on CPU (tiny nets); Colab not needed | High overfit risk | Low | Skip unless sub-hourly ASOS data |
| I. MiniRocket features over sub-hourly ASOS | Random conv features to a regularized layer | Dempster et al. 2020 | Unknown; possibly small | Fast on CPU | Moderate | Moderate | Optional extra, off critical path |
| J. Survival transformers (SurvTRACE, TraCeR) | Attention-based survival | TraCeR arXiv 2512.18129 | Unlikely at 237 positives | Colab-only realistically | High | Low | Skip |

- Practical notes for option A: segment mid-times are about 15, 45, 90 and 150 min after issue; interpolate each ingredient linearly between the two bracketing HRRR forecast hours from the newest cycle available at issue time; optionally add the within-segment maximum. Keep the trigger features (METAR trends) shared across segments at first, so any change in the 60-vs-180 ranking is attributable to the lead-matched HRRR inputs.
- Evaluation for the change (development winters only, 2023–24 calibration and 2024–25 G2 check as the protocol already defines): report AP per horizon, the 60-vs-180 Spearman (should drop below 0.984 if the change works), and reliability per horizon. Any new model choice must be pre-registered in the protocol before computing, as the project has done for earlier rounds.
- Interview framing Connor will need to defend: "One HRRR snapshot means the model's 3-hour forecast is just a scaled 1-hour forecast; giving each time window the forecast valid in that window is the physics-correct fix, and the hazard structure keeps the horizons consistent and shares the few squalls across all of them."

### Gaps
- Expected gains are not quantified by any source; they need a development-winter experiment.
- HRRR on AWS arrival latency (which cycle is available at issue time) is UNVERIFIED in these notes and decides which forecast hours can feed each segment.
- SurvTRACE (Wang & Sun 2022, arXiv 2110.00855) was not checked this session; listed from prior knowledge only.
