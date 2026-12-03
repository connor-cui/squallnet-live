# Model-structure alternatives for SquallNet-Live (interpretable, physics-structured rare-event hazard nowcast)

Scope: development winters only (train 2020-21 to 2022-23, calibrate 2023-24, G2 2024-25). The frozen live model is not touched. Current model: log h_k = b + seg_k + a_k * sum_i g_i(ingredient_i) + trigger_k(x), 4 segments (0-30, 30-60, 60-120, 120-180 min), P(onset by T) = 1 - exp(-cumulative hazard), monotone g_i (softplus-positive weights), MLP trigger, discrete-time survival likelihood, Adam with early stopping. 237 onsets over about 1.2 M station-hours.

Research note compiled 2026-12-02. Items marked UNVERIFIED were not confirmed against a primary source in this pass.

## 1. GAM / EBM / GA2M with monotone constraints and selected pairs vs NAMs and GBMs

### Takeaway
A tree-based GA2M (EBM) is the most credible interpretable challenger: it supports per-feature monotone constraints, an explicit list of allowed pairwise interactions, and a per-sample `init_score` offset, so it can be fit as a residual on top of the physics model. NAMs claim parity with tree-based GAMs, not superiority; the current model is already a monotone NAM-style model, so switching to a generic NAM is unlikely to gain anything. Meteorological EBM examples exist but are few (one overshooting-top satellite study).

### Cited Findings
- GA2M = univariate shape functions plus a small number of pairwise interaction terms. Lou, Caruana, Gehrke and Hooker argue that for many problems GA2M models are both intelligible and accurate, and their FAST procedure ranks all candidate pairs efficiently. KDD 2013, pp. 623-631, DOI 10.1145/2487575.2487579 — [MSR publication page](https://www.microsoft.com/en-us/research/publication/accurate-intelligible-models-pairwise-interactions/); [PDF](https://microsoft.com/en-us/research/wp-content/uploads/2017/06/kdd13.pdf); [DOI](https://doi.org/10.1145/2487575.2487579)
- Among methods for learning GA2M models, a secondary source reports that bagged shallow regression trees learned by gradient boosting gave the highest accuracy (this is what EBM implements) — [search snippet citing Caruana et al.; secondary](https://people.dbmi.columbia.edu/noemie/papers/15kdd.pdf)
- EBMs were introduced in the InterpretML framework by Nori et al. 2019 — [arXiv 1909.09223](https://arxiv.org/abs/1909.09223); also confirmed as the EBM origin in [Mitchell et al. 2025](https://arxiv.org/abs/2507.03183)
- InterpretML `ExplainableBoostingClassifier` defaults: `interactions="3x"` (count, percentage, or an explicit list of feature-index tuples), `outer_bags=14`, `inner_bags=0`, `max_leaves=2`, `min_samples_leaf=4`, `learning_rate=0.015`, `smoothing_rounds=75`, `interaction_smoothing_rounds=75`, `greedy_ratio=10.0`, `early_stopping_rounds=100`, `validation_size=0.15`, `objective="log_loss"` — [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html)
- EBM `monotone_constraints` can be set at fit time, but the docs "generally recommend" applying monotonicity after fitting with `monotonize()` (isotonic regression on one term). The reason given in the regressor docs is that boosting can compensate for a constrained feature through a correlated feature, hiding violations — [EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html); [EBR API](https://interpret.ml/docs/python/api/ExplainableBoostingRegressor.html)
- EBM `fit()` accepts `init_score`: "either a model that can generate scores or per-sample initialization score" — i.e. the EBM can be boosted on top of an existing model's log-odds — [EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html)
- To boost interactions alone on top of fixed mains, set `exclude='mains'`; `max_bins` currently must equal `max_interaction_bins` in that mode — [search summary of interpret docs](https://docsearch.algolia.com/mcp/docs/repo/interpretml/interpret) (UNVERIFIED wording; check the interpret.ml docs)
- A third-party paper notes interaction terms are not monotone in its examples even when mains are — [arXiv 2309.02426](https://arxiv.org/pdf/2309.02426) (different workflow; treat as a caution)
- NAMs (Agarwal, Melnick, Frosst, Zhang, Lengerich, Caruana, Hinton; NeurIPS 2021) learn a linear combination of per-feature neural nets; the authors claim NAMs beat logistic regression and shallow trees and "perform similarly" to state-of-the-art (boosted-tree) GAMs, i.e. parity, not superiority — [arXiv 2004.13912](https://arxiv.org/abs/2004.13912)
- Chang, Tan, Lengerich, Goldenberg and Caruana (KDD 2021): "tree-based GAMs represent the best balance of sparsity, fidelity and accuracy"; different GAM algorithms can learn different or even contradictory shapes while being equally accurate (inductive bias drives shapes); very sparse GAMs can miss patterns — [arXiv 2006.06466](https://arxiv.org/abs/2006.06466)
- Meteorology example: Mitchell et al. used an EBM with knowledge-guided scalar features to detect overshooting tops; the EBM did not match more complex models' accuracy but "performs well", and is framed as interpretable, physics-based ML for forecasters — [arXiv 2507.03183](https://arxiv.org/abs/2507.03183)
- Survey: Yang et al. group interpretable weather/climate ML into post-hoc explanation and inherently interpretable models (linear, tree, explainable NNs) — [arXiv 2403.18864](https://arxiv.org/abs/2403.18864)
- AMS AIES explainability tutorial (Flora et al., AIES vol. 3 issue 1) demonstrates SHAP, SAGE and ALE on severe-weather and road-surface nowcast datasets and shows correlated features can distort explanations — [NSF PAR record](https://par.nsf.gov/biblio/10485041-machine-learning-explainability-tutorial-atmospheric-sciences); [arXiv 2406.11882](https://export.arxiv.org/abs/2406.11882)

### Inferences
- The current model is structurally a monotone NAM with a shared scale and an unconstrained MLP trigger. A plain NAM adds nothing; the realistic interpretable alternatives are (a) an EBM with the SSP ingredients monotone plus a short, pre-listed set of pairs, and (b) an EBM boosted on the physics model's log-hazard via `init_score` (an interpretable residual).
- Evidence that monotonicity is not the cost (monotone LightGBM nearly matches unconstrained) implies EBM's edge, if any, would come from (i) tree-shaped (step-like) shapes capturing thresholds, and (ii) pairs, especially ingredient x segment and ingredient x HRRR-lead features. Both are interpretable as 1-D and 2-D plots.
- Survival setup: EBM has no survival objective. Use the person-period (station-hour x segment) expansion with binary log-loss and include segment as a categorical feature; allow pairs (segment, ingredient_i) only. With hazards around 1e-4 per period, logit and complementary log-log links are nearly identical, so the binary EBM approximates the discrete hazard well (standard discrete-time survival result; see Tutz & Schmid in section 4).
- Correlated SSP ingredients plus EBM's round-robin boosting means credit can shift between ingredients across seeds (Chang et al.'s "contradictory shapes" finding). Report shape stability across outer bags; EBM's outer bags give this for free.
- Verdict table:

| Option | Evidence | Expected gain (ranking) | CPU cost (5.8 GB, laptop) | Risk | Verdict |
|---|---|---|---|---|---|
| EBM, monotone mains + 3-6 pre-listed pairs, segment as feature | GA2M/EBM papers; Chang 2021 | Small, plausibly close to monotone LightGBM | Moderate: 1.2 M rows x ~20 features binned; set `outer_bags` 4-8 and `n_jobs=1-2` to fit RAM; a few to tens of minutes per fit (UNVERIFIED timing) | Correlated-ingredient credit shifting; fit-time monotone can be hidden by correlated features | Try as a challenger |
| EBM with `init_score` = out-of-fold physics log-odds (residual GA2M) | `init_score` documented | Most of the 180-min gap, if the gap is additive/pairwise | Same as above | Leakage if init_score is in-sample; correction may swamp physics | Best interpretable hybrid; try |
| Generic NAM | Agarwal 2021 claims parity | None over current | Higher (PyTorch, many epochs) | Seed variance | Skip |

### Gaps
- No published EBM or GA2M study on precipitation-type or visibility nowcasting, or on snow squalls, was found; only the overshooting-top study.
- No published head-to-head of EBM vs NAM vs LightGBM on data with ~240 positives was found; Agarwal 2021 and Chang 2021 results come from larger benchmark sets.
- EBM memory and run time on 1.2 M rows with these settings were not measured or documented in what was read.

## 2. Hybrid physics + ML: residual boosting, stacking, physics-guided ML, and interpretability

### Takeaway
Residual boosting (LightGBM or EBM `init_score` = physics model output) is the most defensible hybrid: the physics model stays the "base forecast", and the ML part is a separately reportable, constrained correction. Stacking or 50/50 blending gains accuracy but turns the explanation into "two models averaged". Physics-guided loss terms (Karpatne/Daw PGNN) are less relevant because monotonicity is already built into the architecture.

### Cited Findings
- LightGBM supports continued training from initial scores ("Continued Training with Input Score"; CLI file `train.txt.init`); in Python this is the `init_score` argument of `Dataset`/`fit` (UNVERIFIED: the Python API page was not fetched in this pass) — [LightGBM Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html)
- `boost_from_average` "adjusts initial score to the mean of labels"; it applies to binary and cross-entropy objectives — [LightGBM Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html)
- `monotone_constraints` (1, -1, 0 per feature, all features in order); `monotone_constraints_method`: `basic` "over-constrains the predictions", `intermediate` is "much less constraining", `advanced` may be slower; `monotone_penalty` X forbids monotone splits on the first X tree levels — [LightGBM Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html)
- `interaction_constraints` "controls which features can appear in the same branch"; two features may share a branch only if some constraint contains both — [LightGBM Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html)
- `path_smooth` "helps prevent overfitting on leaves with few samples"; `min_data_in_leaf` controls overfitting; `linear_tree` fits linear models in leaves but "significantly increases the memory use" — [LightGBM Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html)
- `scale_pos_weight` / `is_unbalance` may raise a metric but "will also result in poor estimates of the individual class probabilities" — [LightGBM Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html)
- Physics-guided NNs (PGNN; Karpatne, Watkins, Read, Kumar, arXiv 2017; later versions list Daw first): physics-based loss terms keep predictions consistent with known physics on unlabeled data, applied to lake temperature (density-depth relation) — [arXiv 1710.11431](https://arxiv.org/abs/1710.11431)
- "Theory-guided data science" is the umbrella term for combining scientific theory with data science — cited in [Daw et al. PGNN](https://arxiv.org/pdf/1710.11431); the original Karpatne et al. 2017 IEEE TKDE paper (DOI 10.1109/TKDE.2017.2720168) was not retrieved (UNVERIFIED)
- Kashinath et al. 2021 survey ways of incorporating physics into ML for weather and climate, sort them into broad categories, and show 10 case studies (emulation, downscaling, forecasting); they note plain ML may violate physical laws and fail out of distribution. Phil. Trans. R. Soc. A 379(2194), DOI 10.1098/rsta.2020.0093 — [Caltech record](https://resolver.caltech.edu/CaltechAUTHORS:20210223-154127043); [PDF](https://cfd.me.berkeley.edu/wp-content/uploads/2022/02/rsta.2020.0093.pdf)

### Inferences
- Residual boosting recipe consistent with the docs: build the person-period table; compute the physics model's per-row log-hazard (logit is nearly the same at these rates) from out-of-fold fits on the training winters (leave-one-winter-out, 3 folds) so the booster sees honest residuals; pass it as `init_score`; set `boost_from_average=False` (otherwise the intercept is re-estimated on top of init_score; UNVERIFIED interaction, check docs); use monotone constraints on the ingredients with `monotone_constraints_method="intermediate"`, `interaction_constraints` limiting pairs to (segment, X), shallow trees, large `min_data_in_leaf`, `path_smooth`, and few rounds. At prediction time add the same physics output back (LightGBM does not store init_score in the model).
- Interpretability is preserved if (a) the correction is reported separately, (b) its size is bounded and shown (for example the share of ranking variance or the mean absolute log-hazard correction by segment), and (c) the correction is monotone in ingredients. The physics model alone remains the headline; "physics + correction" is a reported variant.
- The 50/50 blend already beating the physics model at 180 min is direct evidence that LightGBM carries complementary signal at long lead. Residual boosting is the principled form of that blend: the booster only learns what the physics model misses, instead of re-learning everything.
- Stacking with a learned weight per segment (fit on the calibration winter 2023-24) is cheap but costs one winter's information and adds selection on a small sample; with ~50-80 calibration positives the weights will be noisy. A fixed pre-registered weight (as in the 50/50 blend) avoids tuning but is arbitrary.
- PGNN-style physics losses are mostly redundant here: monotonicity is enforced by construction, which is stronger than a soft penalty.
- Verdict table:

| Option | Evidence | Expected gain | CPU cost | Risk | Verdict |
|---|---|---|---|---|---|
| LightGBM residual on physics log-hazard (`init_score`), monotone + interaction constraints | Docs; the existing blend result | Likely recovers most of the blend's 180-min gain while keeping physics as base | Low (LightGBM on 1.2 M rows is minutes on CPU) | Leakage if in-sample init_score; correction dominating; double counting of the intercept | Top candidate |
| Per-segment learned stacking weights | Generic | Small over fixed 50/50 | Negligible | Overfit to calibration winter | Only if pre-registered |
| Physics-loss penalties (PGNN) | Karpatne/Daw | None beyond hard monotone | Low | None, but no benefit | Skip |

### Gaps
- No meteorology paper using LightGBM `init_score` residual boosting on a physics index was found in this pass.
- The exact interplay of `init_score` with `boost_from_average` in the LightGBM Python API was not verified.

## 3. Ensembles: seed and bagging ensembles, heterogeneous blends, value with ~240 positives

### Takeaway
A seed ensemble of the physics model, averaged in log-hazard space, keeps the exact additive-monotone structure (an average of monotone additive models is monotone and additive), so it is "free" interpretability-wise and reduces seed variance in the g_i shapes. Heterogeneous blends with LightGBM give the bigger accuracy gain (already observed) but dilute the physics story.

### Cited Findings
- Deep ensembles (Lakshminarayanan, Pritzel, Blundell, NIPS 2017) are simple, parallelizable, need little tuning, and give calibrated uncertainty as good as or better than approximate Bayesian NNs; individual NNs tend to be overconfident — [arXiv 1612.01474](https://arxiv.org/abs/1612.01474v3)
- Secondary: members with identical architecture gain enough diversity from random initialization alone (attributed to Lakshminarayanan et al.) — [search summary of 2303.16210](https://arxiv.org/pdf/2303.16210) (secondary)
- EBM bags by default (`outer_bags=14`) to "generate error bounds and help with smoothing the graphs" — [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html)
- LightGBM offers `extra_trees` (one random threshold per feature), a cheap diversity source — [LightGBM Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html)

### Inferences
- With 237 onsets, each trained network sees few positives, so seed-to-seed variance in early-stopping epoch and in the g_i shapes is likely large; a 5-10 member seed ensemble averaged in log-hazard space reduces that variance and yields per-ingredient uncertainty bands (the spread of g_i across members) to show judges. Averaging probabilities instead of log-hazards would break the additive form, so average log-hazard terms.
- Seed ensembles reduce variance, not bias. The shared-ingredient ranking problem (Spearman p60-p180 = 0.984) is structural, so a seed ensemble will not fix the 180-min gap; expect only a small, consistent improvement in AP and calibration.
- Diversity-accuracy trade-off: the physics model and LightGBM differ in inductive bias (smooth monotone vs step functions with interactions), which is why the 50/50 blend helps. Members that are all physics nets are highly correlated, so gains saturate after a handful.
- CPU: k members cost k times training; with an early-stopped small network this is affordable overnight on the laptop or in one Colab session.
- Verdict table:

| Option | Evidence | Expected gain | CPU cost | Risk | Verdict |
|---|---|---|---|---|---|
| Seed ensemble (5-10) of physics model, averaged log-hazard | Deep ensembles | Small ranking gain; better stability and shape uncertainty bands | k x training | Low | Do; cheap and defensible |
| Bagged (bootstrap by storm day) physics model | Generic bagging | Similar to seeds, plus resampling diversity | k x training | Bootstrap must resample by event day/station cluster | Optional |
| Heterogeneous blend (physics + monotone LightGBM) | Project result | Largest at 180 min | Low | Interpretability is "two models" | Report as challenger, not the contribution |

### Gaps
- No published estimate of ensemble gain as a function of positive count (for example around 240 events) was found.

## 4. Hazard parameterization: non-proportional effects, multi-task heads, time-varying coefficients, interval grid

### Takeaway
The near-identical ranking across horizons is the expected consequence of a proportional-hazards-like structure: a single per-segment scalar a_k multiplies one shared ingredient sum, so within each segment the ranking is set by that sum unless the trigger is large. The discrete-time literature handles this with time-varying (segment-varying) coefficients and smooth time-varying effects, regularized toward a shared effect. A per-ingredient, per-segment non-negative scale (a_ik) or a segment-specific deviation shape (g_i + delta_ik) is the minimal monotone-preserving fix. Keep the grid coarse.

### Cited Findings
- Tutz and Schmid, *Modeling Discrete Time-to-Event Data* (Springer Series in Statistics, 2016), is the comprehensive reference for discrete hazard models — [Springer](https://www.springer.com/978-3-319-28158-2); DOI 10.1007/978-3-319-28158-2
- Tutz and Binder (Stat. Med. 23(15):2445-2461, 2004) introduce more flexible discrete hazard models with time-varying coefficients and additive, unspecified covariate effects — [search summary; Moest thesis citing it](https://edoc.ub.uni-muenchen.de/17538/1/Moest_Stephanie.pdf); [Regensburg record](https://epub.uni-regensburg.de/71381/)
- Groll and Tutz (Lifetime Data Anal. 23:305-338, 2017) use penalties for smooth time-varying coefficients plus variable selection in discrete survival — [search summary](https://ar5iv.labs.arxiv.org/html/1704.04087) (UNVERIFIED details)
- Puth, Tutz, Heim, Münster, Schmid and Berger (Lifetime Data Anal. 26(3):545-572, 2020) model piecewise-constant time-varying coefficients with trees inside a varying-coefficient framework — [IDEAS](https://ideas.repec.org/a/spr/lifeda/v26y2020i3d10.1007_s10985-019-09489-7.html); [Springer](https://link.springer.com/10.1007/s10985-019-09489-7)
- Berger and Schmid (Statistical Modelling 18:322-345, 2018) is a tutorial on discrete or grouped event times covering smooth nonlinear functions and tree-based methods — [search summary](https://arxiv.org/pdf/1704.04087) (UNVERIFIED)
- Kvamme and Borgan (Lifetime Data Anal. 27:710-736, 2021) compare NN parameterizations of the discrete PMF vs the discrete hazard; propose grids with equidistant times or equidistant marginal survival probabilities (quantile grid); interpolation lets a coarse grid keep approximation error low; finer grids add parameters and risk overfitting; a piecewise-constant hazard model (PC-Hazard) is "highly competitive" — [PMC8536596](https://pmc.ncbi.nlm.nih.gov/articles/PMC8536596); DOI [10.1007/s10985-021-09532-6](https://link.springer.com/article/10.1007/s10985-021-09532-6); code in pycox

### Inferences
- Why sharing hurts here: P(onset by 180) accumulates the hazards of segments 1-4, and every segment's hazard is b + seg_k + a_k S + trigger_k. If trigger_k is small relative to a_k S, all horizons rank by S, which matches Spearman 0.984. A per-segment scalar a_k changes only spread, not order, which explains why it "helps only slightly". Ranking can differ across horizons only if the relative weights of ingredients (or of trigger features) differ by segment.
- Sharing hurts when the physics of lead time differs: at 0-30 min the current ingredient state and METAR trends matter; at 120-180 min the forecast evolution (HRRR fields valid at t+2-3 h, advection of the band) matters more. LightGBM's 180-min edge is consistent with it weighting different features at long lead.
- Monotone-preserving options, in order of added degrees of freedom:
  1. a_ik >= 0 (per ingredient, per segment): 16 instead of 4 scale parameters; keeps every g_i shape shared and monotone; directly answers "which ingredient matters at which lead". Penalize (a_ik - a_i) toward a shared value (the ridge analogue of smooth time-varying coefficients, Tutz/Groll style).
  2. g_ik = g_i + delta_ik with delta_ik a small monotone net and an L2 penalty on delta: segment-specific shapes; more DoF.
  3. Lead-time-specific inputs: feed ingredients from HRRR valid at the segment's lead (forecast-valid ingredients) into that segment's g_i. This is physically motivated and may matter more than any parameterization change. (Inference; not tested.)
  4. Multi-task separate heads per segment: most flexible, least sharing; with ~240 events split over 4 segments it is the most overfit-prone.
- Interval grid: with 237 onsets, a finer grid dilutes events per segment-specific parameter. Kvamme and Borgan's quantile grid suggests choosing breakpoints so each segment holds similar event counts; check the onset count per current segment before changing it. Changing the grid is a protocol change and should be registered before fitting.
- Verdict table:

| Option | Evidence | Expected gain | CPU cost | Risk | Verdict |
|---|---|---|---|---|---|
| a_ik >= 0 with shrinkage to shared a_i | Time-varying coefficients (Tutz & Binder; Groll & Tutz) | Moderate at 120-180 min if ingredient weights differ by lead | Same as now | Low (12 extra params) | Try first |
| Shared g_i + penalized monotone delta_ik | Smooth time-varying effects | Moderate | Slightly higher | Overfit; harder to explain | Second |
| Forecast-valid ingredients per segment | Physical reasoning | Possibly largest at 180 min | HRRR extraction (Colab) | Data pipeline work; leakage if analysis fields used | Worth scoping |
| Separate heads per segment | Multi-task | Unclear | Higher | Overfit with ~60 events/segment | Avoid |
| Finer grid | Kvamme & Borgan warn | None | Higher | Overfit | Avoid; consider quantile breakpoints only |

### Gaps
- No source quantified when shared covariate effects hurt discrete-time forecast ranking for very rare events; the reasoning above is the author's inference.
- Onset counts per current segment were not available to this note.

## 5. Optimization for rare-event nets: Adam vs AdamW, class weighting vs prior-bias init, early stopping on AP vs loss

### Takeaway
Switch to AdamW (decoupled weight decay), initialize each segment intercept to the empirical log base hazard, train with pos_weight = 1 (unweighted likelihood keeps probabilities calibrated), and early-stop on validation log-likelihood with AP as a reported secondary. This removes the observed pos_weight-1 failure at its root rather than compensating with class weights.

### Cited Findings
- Loshchilov and Hutter (ICLR 2019): L2 regularization and weight decay are equivalent for SGD (with learning-rate scaling) but not for adaptive methods such as Adam; they decouple weight decay from the gradient step (AdamW), making the best decay factor independent of the learning rate and substantially improving Adam's generalization — [arXiv 1711.05101](https://arxiv.org/abs/1711.05101)
- TensorFlow imbalanced-data tutorial: set the output bias to log(pos/neg) so the initial sigmoid equals the base rate; this cut initial loss from 0.354 to 0.020 in their example (the tutorial's "50x" claim does not match its printed numbers, ~18x) and lowered validation loss in early epochs — [TensorFlow tutorial](https://www.tensorflow.org/tutorials/structured_data/imbalanced_data)
- Same tutorial: class weighting "does not increase in any way the amount of information"; it is "more or less equivalent to changing the output bias or to changing the threshold"; weighting changes the loss scale, so gradient-magnitude-dependent optimizers like SGD may fail while Adam "is unaffected by the scaling change"; the weighted model was judged "clearly inferior" to an unweighted model with a lowered threshold on cross-entropy, Brier score and ROC; early stopping monitored validation AUPRC (`val_prc`) with patience 10 and best-weight restore — [TensorFlow tutorial](https://www.tensorflow.org/tutorials/structured_data/imbalanced_data)
- Lin et al. (Focal Loss / RetinaNet) initialize the final-layer bias to b = -log((1-pi)/pi) with a small prior pi so the rare class starts at low probability; an even start lets the frequent class dominate the loss and can "cause instability in early training" — [arXiv 1708.02002](https://ar5iv.labs.arxiv.org/html/1708.02002)
- van den Goorbergh, van Smeden, Timmerman and Van Calster (JAMIA 2022, DOI 10.1093/jamia/ocac093): imbalance corrections (random under/oversampling, SMOTE) did not improve AUROC (uncorrected never lower in simulations) and badly miscalibrated risk (calibration intercept -4.5 or lower at a 1% event fraction vs about 0 uncorrected); recalibration fixed the intercept. Class weighting itself was not evaluated — [JAMIA](https://academic.oup.com/jamia/article/29/9/1525/6605096)
- LightGBM docs: `scale_pos_weight`/`is_unbalance` give "poor estimates of the individual class probabilities" — [LightGBM Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html)

### Inferences
- Mechanism of the pos_weight-1 failure (consistent with the project finding and Loshchilov and Hutter): with `torch.optim.Adam(weight_decay=...)` the L2 term is added to the gradient before Adam's per-parameter normalization. Adam normalizes the combined gradient, so the balance between data gradient and decay is what matters. With pos_weight = 1 the data-loss gradient on the few positives is much smaller than with large pos_weight, so the L2 term dominates and shrinks the g_i and trigger weights toward zero (a near-constant model). AdamW applies decay outside the normalized step, so the decay strength no longer depends on the loss scale. (Mechanism is inference from the AdamW paper plus the project's own diagnosis.)
- Prior-bias init for a discrete hazard: set seg_k (or b + seg_k) to log(-log(1 - p_k)), with p_k the training-winter event rate per period in segment k (cloglog form); for logit heads use log(p_k / (1 - p_k)). This removes the need for class weighting to "get started".
- Unweighted likelihood keeps the hazard on the probability scale, which matters because the project reports Brier/reliability and needs P = 1 - exp(-H) to be honest. Any weighting would need recalibration (JAMIA finding by analogy).
- Early stopping: validation log-likelihood is a proper scoring rule and uses every station-hour; AP on ~50-80 validation positives is noisy and jumpy epoch to epoch, so stopping on AP selects partly on noise. Use log-likelihood (or Brier) for stopping and report AP; if AP is used, smooth it over epochs or use larger patience.
- Verdict table:

| Option | Evidence | Expected gain | CPU cost | Risk | Verdict |
|---|---|---|---|---|---|
| AdamW + decoupled decay | Loshchilov & Hutter | Removes pos_weight sensitivity; small ranking gain | None | Must re-tune decay once | Adopt in development models |
| Prior-bias init per segment, pos_weight = 1 | Lin et al.; TF tutorial | Stable training, calibrated output | None | None | Adopt |
| Class weighting | TF tutorial; JAMIA (resampling) | No information gain; miscalibration | None | Needs recalibration | Avoid |
| Early stop on val log-likelihood, report AP | Proper-score reasoning; TF used AUPRC | More stable model choice | None | Slightly lower AP possible | Adopt |

### Gaps
- No peer-reviewed study directly comparing early stopping on AP vs log-loss for very rare events was found; the TF tutorial uses AUPRC without justification.
- The van den Goorbergh study did not test class weighting; its finding is applied by analogy.

## 6. Limits: few events, degrees of freedom vs power, defensibility for judges

### Takeaway
With 237 onsets, each added structure buys flexibility at the cost of power to show it helps; differences of a few AP points between models are likely inside sampling noise unless tested with a paired, event-clustered bootstrap. The defensible design is: the monotone physics model as the contribution, a small number of pre-registered structural variants, and black-box or blended models reported as challengers.

### Cited Findings
- Different GAM learners can produce different or contradictory shapes with equal accuracy, so shape interpretation needs stability checks — [Chang et al. KDD 2021](https://arxiv.org/abs/2006.06466)
- Finer survival grids add parameters and risk overfitting — [Kvamme & Borgan 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8536596)
- Correlated features can distort explanations of atmospheric ML models — [Flora et al., AIES](https://par.nsf.gov/biblio/10485041-machine-learning-explainability-tutorial-atmospheric-sciences)
- Plain ML may violate physical laws and fail out of distribution, motivating physics structure — [Kashinath et al. 2021](https://resolver.caltech.edu/CaltechAUTHORS:20210223-154127043)
- EBM outer bags give error bounds on shape functions — [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html)

### Inferences
- Power: onsets cluster by storm day and region, so the effective sample is closer to the number of squall days than to 237. Compare models with a paired bootstrap that resamples whole event days (or station-day blocks) and report the AP/BSS difference with a CI; a gain that is not clearly positive across resamples should be reported as "no detectable difference".
- Degrees-of-freedom budget: the a_ik option adds 12 parameters; a residual LightGBM adds hundreds of leaves but is shrunk heavily by constraints; separate heads multiply the network. Prefer additions that are few, monotone, and physically named.
- Selection on development winters: every variant tried on the G2 winter (2024-25) spends its independence. Pre-register a short list (as the project already does in protocol section 8) and report all variants tried, not only the winner.
- What keeps it defensible: (1) monotone ingredient curves with uncertainty bands from a seed ensemble; (2) a plot of a_ik by segment showing which ingredient matters at which lead; (3) the residual correction reported separately with its size; (4) monotone LightGBM and the blend shown as challengers that frame the cost of interpretability (currently small); (5) the frozen live model untouched, with any better model scored retrospectively per the fair-test rules.
- Overall ranking of what to try next on development winters: (a) AdamW + prior-bias init + pos_weight 1 (hygiene, near-zero cost); (b) a_ik per-ingredient per-segment scales with shrinkage; (c) seed ensemble averaged in log-hazard; (d) residual monotone LightGBM or EBM on the physics log-hazard; (e) forecast-valid ingredients for long segments if (b)-(d) leave the 180-min gap.

### Gaps
- No source was found giving an events-per-parameter guideline specific to discrete-time neural hazard models; general EPV rules for logistic regression (for example Riley et al.) were not retrieved in this pass (UNVERIFIED).
- Standard errors of AP with ~240 clustered positives were not computed here; a bootstrap on development data is needed.
