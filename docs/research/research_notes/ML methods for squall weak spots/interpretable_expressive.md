# Interpretable but more expressive model classes for SquallNet-Live's physics-structured hazard model

Scope: model classes that keep plot-able, physically constrained (monotone) shape functions for the four SSP ingredients (instability, 0–2 km RH, 0–2 km wind, 2 m wet-bulb) but add expressiveness: better curve shapes and a few selected interactions. Setting: 237 positives in about 1.2 M rows, a CPU laptop with 5.8 GB RAM, no TensorFlow GPU. Research date 2026-12-02. Items marked UNVERIFIED were not confirmed against a fetched primary source in this session.

## Explainable Boosting Machines / GA2M (InterpretML): monotone post-processing, selected pairwise interactions, init_score, speed/memory at 1.2 M rows, rare-event evidence

### Takeaway
EBM is the lowest-risk upgrade. It fits binned, piecewise-constant shape functions (no unit collapse), selects pairwise interactions automatically or takes a hand-picked list, accepts `init_score` (so it can be fitted as a correction on top of the current physics model), and can be made monotone after fitting with isotonic regression. The catches: `monotonize` only works on main effects, not on pairwise terms; no published EBM evidence at about 1 positive per 5,000 rows was found; and memory at 1.2 M rows has to be checked with `estimate_mem()`.

### Cited Findings
- EBM fits a cyclic, gradient-boosted tree GAM, with the GA2M step adding pairwise terms. Origin papers: Lou, Caruana, Gehrke and Hooker, "Accurate intelligible models with pairwise interactions," KDD 2013 (FAST interaction ranking), DOI 10.1145/2487575.2487579 (UNVERIFIED citation details; from memory, not fetched); Nori et al. 2019, "InterpretML: A Unified Framework for Machine Learning Interpretability," arXiv:1909.09223 (UNVERIFIED; not fetched).
- `interactions` takes an integer count to select automatically, a fraction of the number of features, or an explicit list of feature-index tuples. So pairs can be hand-picked, for example only instability × RH. — [InterpretML EBR API](https://interpret.ml/docs/python/api/ExplainableBoostingRegressor.html); [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html)
- `fit(X, y, sample_weight=None, bags=None, init_score=None)`. `init_score` is "either a model that can generate scores or per-sample initialization score." — [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html)
- `monotone_constraints` can be set during fitting, but the docs say "it is generally recommended to apply monotonic constraints post-fit using the monotonize function." — [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html)
- `monotonize(term, increasing='auto', passthrough=0.0)` "adjust[s] a term to be monotone using isotonic regression." It "only adjusts a single term and will not modify pairwise terms," and monotonization "can result in a change to the mean response of the model." — [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html)
- Relevant knobs: `max_bins` (main effects), `max_interaction_bins` (pairs), `outer_bags` ("used to generate error bounds and help with smoothing the graphs"), `inner_bags`, `smoothing_rounds` and `interaction_smoothing_rounds` ("highly regularized rounds to set the basic shape"), `greedy_ratio`, `cyclic_progress` (values below 1.0 "can be useful for preventing overfitting"), `exclude`, `objective`. — [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html)
- Memory: `estimate_mem()` estimates fit-time memory and "is more accurate for larger datasets." The docs suggest fitting a toy EBM first with the planned `n_jobs` and `outer_bags`, because process memory can exceed the estimate. — [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html)
- An actuarial use of `init_score` as an exposure offset ("a per-sample initialization score," with exposure added back at prediction time) shows the offset pattern for count/rate models. The same paper notes that `monotonize` is isotonic regression. — [Explainable Boosting Machine for Predicting Claim Severity and Frequency in Car Insurance, arXiv:2503.21321](https://arxiv.org/pdf/2503.21321)
- Chang et al. (KDD 2021) compared GAM training algorithms. They found that GAMs with high feature sparsity can miss patterns and be unfair to rare subpopulations, and they recommend tree-based GAMs (EBM, XGBoost-as-GAM) for data fidelity. The point is that the inductive bias shapes the explanation. — [arXiv:2006.06466](https://arxiv.org/abs/2006.06466v2); [Microsoft Research page](https://www.microsoft.com/en-us/research/?p=766450)
- Meteorology example: Mitchell et al. (arXiv:2507.03183, July 2025; v2 retitled "Knowledge-Guided Machine Learning: Illustrating the use of Explainable Boosting Machines to Identify Overshooting Tops in Satellite Imagery," Feb 2026). They fitted an EBM on 3 scalar GOES-16 features plus all 3 pairwise interactions, then hand-edited shape functions with domain scientists: they flattened the low-brightness spike and scaled and shifted the texture curve. Interactions were left unaltered. No monotone constraints and no class-imbalance method are described, and no training time is reported. Test set (2024): 30,755 hits, 32,424 false alarms, 182,400 misses. The authors say it "does not reach the accuracy of more complex approaches." — [arXiv:2507.03183 v1 HTML](https://arxiv.org/html/2507.03183v1); [v2 PDF](https://arxiv.org/pdf/2507.03183)
- NODE-GAM's benchmarks (Chang, Caruana and Goldenberg, ICLR 2022) ran EBM on datasets over 500 K rows; EBM failed only on Epsilon (2,000 features). EBM and splines ran on a 32-CPU, 120 GB RAM machine, so those runs say nothing about a 5.8 GB laptop. Spline GAMs ran out of memory on 55 of 66 large datasets. — [NODE-GAM, ar5iv 2106.01613](https://ar5iv.labs.arxiv.org/html/2106.01613)

### Inferences
- **No collapse.** EBM shape functions are per-bin additive scores built by many tiny boosting steps. They can saturate, plateau or step without needing "units," which directly addresses the "one sigmoid that never saturates" weakness. They come out jagged, so use `outer_bags` (8–14) and smoothing rounds; with 237 positives, expect noisy tails.
- **Residual mode is the best fit for this project.** Pass the current physics model's log-odds (or log-hazard) as `init_score`. The EBM then learns only additive corrections and selected pairs on top of the SSP-structured model. Each correction is a plot-able curve or heat map, and the physics core stays the headline. The alternative, a full EBM with `monotonize` on the four ingredient terms, is a strong challenger baseline.
- **Pairs are not monotone.** `monotonize` skips pairwise terms, so an EBM instability × RH heat map could violate "more RH never lowers risk" in sparse cells. Options: (a) check monotonicity of pair surfaces after fitting and report it; (b) run isotonic regression on the 2-D grid yourself (bivariate isotonic regression is standard but not in InterpretML; UNVERIFIED whether a maintained Python package exists); (c) use a lattice or tensor I-spline for the one pair you care about (sections below).
- **Rare events.** Per-pair grids (`max_interaction_bins` squared cells) far outnumber 237 positives. Expect most cells to have zero positives, so use few interaction bins (8–16) and explicit pairs, not automatic selection. Negative downsampling, which shifts log-odds by a known constant, plus sample weights or an `init_score` offset keeps RAM manageable. The subsampling offset is standard case-control logic, not an EBM-specific source.
- **Hazard link.** EBM classification is logistic. At these base rates, logit(p) ≈ log(p) ≈ log-hazard for one horizon. A multi-horizon (0–3 h) cumulative-hazard structure would need either per-horizon models or a regression objective with an offset. Whether EBM supports a Poisson objective was not checked (see Gaps).

### Gaps
- No published EBM result at a base rate near 2e-4 was found. Mitchell et al. is imbalanced (convective pixels are rare) but reports no imbalance handling.
- No measured EBM fit time or RAM at 1.2 M rows × ~10 features on a laptop was found. Run `estimate_mem()` on the real matrix.
- Whether `ExplainableBoostingRegressor` supports `poisson_deviance` or another count objective in the current release was not confirmed (the docs list an `objective` parameter, but its allowed values were not read).
- Default values of `max_bins` and `max_interaction_bins` in the current release were not confirmed.

## Neural Additive Models, NODE-GAM and GAMI-Net (with pairwise interactions) vs EBM on small or imbalanced tabular data

### Takeaway
Neural GAMs roughly tie EBM on medium tabular data and gain mainly on very large datasets, usually with a GPU. None offers built-in monotonicity. For 237 positives on a CPU they add tuning cost and seed variance with no evidence of a gain over EBM. Their main value here is that they are differentiable, so they could slot into the existing PyTorch log-hazard model. That matters less than the shape-basis question below.

### Cited Findings
- NAM (Agarwal et al., NeurIPS 2021) learns one neural net per feature. It introduced ExU (exp-centred) hidden units because standard neural nets fail to fit the sharp, jagged functions real tabular data need. — [NAM, NeurIPS 2021 paper](https://papers.nips.cc/paper_files/paper/2021/file/251bd0442dfcc53b5a761e050f8022b8-Paper.pdf); [arXiv:2004.13912](https://arxiv.org/abs/2004.13912v1)
- NAM cannot model pairwise interactions, which NODE-GA2M was built to fix. NAM's best results rely on ensembles of tens to hundreds of models. AUCs, NODE-GAM / NAM / NAM-ensemble: COMPAS 74.2 / 73.8 / 73.7, MIMIC-II 83.2 / 82.4 / 83.0, Credit 98.1 / 97.5 / 98.0. — [NODE-GAM, ar5iv 2106.01613](https://ar5iv.labs.arxiv.org/html/2106.01613)
- NODE-GAM vs EBM: on medium datasets (about 6 K–300 K rows) the GAMs are "similar," often within one standard deviation. On large datasets NODE-GAM averages only a 0.5 % relative improvement over EBM, and is worse on Click and Yahoo. NODE-GA2M vs EBM-GA2M averages 3.6 % on large datasets (Higgs 7.3 %). NODE models were trained on a TITAN Xp GPU with batch 2048 and a 20-hour cap. — [NODE-GAM, ar5iv 2106.01613](https://ar5iv.labs.arxiv.org/html/2106.01613)
- Imbalance in NODE-GAM: positive rates go down to 0.17 % (Credit). For imbalanced tasks the authors add a constant log-odds offset to the output, which they call crucial for the ℓ2 penalty to work. A self-supervised run on Credit with 0.5 % labels had too few positives and crashed. — [NODE-GAM, ar5iv 2106.01613](https://ar5iv.labs.arxiv.org/html/2106.01613)
- NODE-GAM does not mention monotonic constraints. — [NODE-GAM, ar5iv 2106.01613](https://ar5iv.labs.arxiv.org/html/2106.01613)
- GAMI-Net (Yang, Zhang and Sudjianto, Pattern Recognition 2021) has one subnetwork per main effect or pairwise interaction, with sparsity, heredity (a pair is allowed only if a parent main effect is present) and marginal clarity constraints. Main effects are fitted first and pairs then fit the residuals. The authors report interpretability with accuracy "competitive" with EBM. — [arXiv:2003.07132](https://arxiv.org/abs/2003.07132v2); [ADS record](https://ui.adsabs.harvard.edu/abs/2021PatRe.12008192Y/abstract)
- Chang et al. 2021 recommend tree-based GAMs over neural or spline GAMs for fidelity and for detecting anomalies or rare subpopulations. — [arXiv:2006.06466](https://arxiv.org/abs/2006.06466v2)

### Inferences
- With 237 positives, the neural-GAM advantage (scale, GPU, self-supervision) does not apply. The NODE-GAM Credit crash at very few positives is a warning.
- GAMI-Net's two-stage recipe (mains first, then pairs on residuals, with heredity) is the right protocol to copy whatever the model class is. It mirrors EBM's own staging and the `init_score` residual idea above.
- NAM's ExU motivation fits the collapse diagnosis: plain neural shape functions have trouble with sharp or saturating shapes. Monotone tanh nets with positive weights add a further optimization handicap (next sections).

### Gaps
- No head-to-head of NAM, NODE-GAM, GAMI-Net and EBM at base rates below 0.1 % with fewer than about 500 positives was found.
- No monotone variant of NODE-GAM or GAMI-Net with a maintained implementation was confirmed. GAMI-Net follow-ups reportedly add monotonicity, but this was not checked.

## Monotone lattice models (TensorFlow Lattice; PyTorch ports) with calibrated piecewise-linear inputs and monotone interactions

### Takeaway
A calibrated lattice is the cleanest model class for this problem. Each ingredient gets a monotone piecewise-linear calibrator, a 1-D plot-able curve with free knots that can saturate. Selected pairs, or all four ingredients, feed a small lattice whose output is guaranteed monotone in each input across the whole surface, including the interaction. A PyTorch port (`pytorch-lattice`) exists and runs on CPU, but its maintenance status is unverified. Deep lattice networks are parameter-heavy and unnecessary here; a single small lattice or calibrated-linear model is enough.

### Cited Findings
- Gupta et al., "Monotonic Calibrated Interpolated Look-Up Tables," JMLR 2016: lattices are interpolated look-up tables with monotonicity constraints on vertex values, plus per-feature piecewise-linear calibrators. — [arXiv:1505.06378](https://arxiv.org/pdf/1505.06378.pdf) (JMLR volume and page details UNVERIFIED)
- You, Ding, Canini, Pfeifer and Gupta, "Deep Lattice Networks and Partial Monotonic Functions," NeurIPS 2017: alternating linear embeddings, lattice ensembles and calibrators, trained jointly; six-layer monotone DLNs reported state-of-the-art with monotonicity guarantees. — [NeurIPS proceedings](https://proceedings.neurips.cc/paper/2017/hash/464d828b85b0bed98e80ade0a5c43b0f-Abstract.html); [arXiv:1709.06680](https://arxiv.org/pdf/1709.06680v1.pdf)
- TensorFlow Lattice (Google, 2017) packages these layers. — [Google Open Source Blog](https://opensource.googleblog.com/2017/10/tensorflow-lattice.html)
- `pytorch-lattice` (PyPI, MIT licence, version 0.2.0 listed) provides `CalibratedLinear` and `CalibratedLattice` models plus `Lattice` and categorical calibrator layers. Constraints are enforced by calling `apply_constraints()` after each `optimizer.step()`. It also cites Bakst et al., ICLR 2021, on monotonic Kronecker-factored lattices. — [pytorch-lattice PyPI](https://pypi.org/project/pytorch-lattice); [API: models](https://willbakst.github.io/pytorch-lattice/api/models); [API: layers](https://willbakst.github.io/pytorch-lattice/api/layers)
- Runje and Shankaranarayana (ICML 2023) report that DLNs "require a very large number of parameters to obtain good performance" and are structurally rigid. In their Table 1, DLN uses about 28 K–31 K parameters vs 177–2,317 for their method, with similar or slightly lower accuracy: COMPAS 67.9 % vs 69.2 %, Blog RMSE 0.161 vs 0.154, Loan 65.1 % vs 65.3 %. — [ar5iv 2205.11775](https://ar5iv.labs.arxiv.org/html/2205.11775)

### Inferences
- **Mapping to SSP.** The SSP is a product of ingredient terms, which is a sum in log space. That is exactly a calibrated-linear model in log-hazard: monotone PL calibrators, then a positive-weight sum. Replacing each softplus/tanh ingredient net with a PL calibrator of 10–20 keypoints is a drop-in change that keeps the log-hazard additive structure and the trigger term. Calibrator outputs are bounded by construction, so saturation is natural.
- **Monotone interactions.** A 2-D lattice on (calibrated instability, calibrated RH) with 3–5 vertices per side has only 9–25 parameters. Monotone vertex constraints guarantee the joint surface never decreases in either input, which EBM pairs cannot guarantee. It can represent "need both" (AND-like, min-like) behaviour that additive log-hazard cannot. That is the physically meaningful interaction for squalls: instability without moisture, or moisture without instability, should not count fully.
- **CPU.** At 4–5 inputs and small lattices, compute is trivial. The cost is data loading for 1.2 M rows per epoch, the same as the current PyTorch model. The constraint projection is cheap.
- **Risk.** `pytorch-lattice` may be lightly maintained, and a hand-written PL calibrator (cumulative sum of softplus increments over fixed knots) is about 30 lines, which avoids the dependency.

### Gaps
- `pytorch-lattice` release date, open issues and compatibility with current PyTorch were not confirmed (the PyPI page failed to render). Check its GitHub repository before relying on it.
- No meteorological application of lattice models was found in this session's searches.

## Monotone spline bases (I-/M-splines, scam SCOP-splines) and certified or constrained monotonic networks: do they fix the collapse?

### Takeaway
Yes for spline bases. A monotone I-spline (or PL-calibrator) basis with non-negative coefficients fixes the shape in a fixed set of basis functions, so there are no hidden units to collapse. The problem becomes a concave likelihood with simple bound constraints, and saturating or plateau shapes come out naturally. Constrained monotonic networks (Runje 2023) also fix the specific failure of sign-constrained networks, with far fewer parameters, but they remain neural and non-convex. Certified monotone networks (Liu 2020) need MILP verification and are overkill.

### Cited Findings
- Runje and Shankaranarayana: with non-negative weights and convex, non-saturating activations (ReLU), a network can only represent convex functions, however many neurons it has. Saturating activations (sigmoid, tanh) avoid that problem, but such networks are "difficult to train, i.e. they do not converge to a good solution." Their fix splits each layer's neurons among a convex activation ρ̆, its concave mirror ρ̂(x) = −ρ̆(−x), and a bounded, saturating version, with monotonicity by construction through absolute-valued weights. They prove universal approximation of continuous monotone functions; the bounded activation is needed for the proof, but mostly unsaturated networks train better in practice. — [ar5iv 2205.11775](https://ar5iv.labs.arxiv.org/html/2205.11775); [PMLR v202](https://proceedings.mlr.press/v202/runje23a.html); [ICML poster](https://icml.cc/virtual/2023/poster/24020)
- Their results: COMPAS accuracy 69.2 % with 2,317 parameters vs Certified (Liu 2020) 68.8 % with 23,112. Blog RMSE 0.154 vs 0.158. Loan 65.3 % with 177 parameters vs 65.2 % with 8,502. Auto MPG MSE 8.37 vs COMET 8.81, Min-Max 10.14, DLN 13.34. Heart disease 0.89 vs 0.86. Implementation: PyPI `monotonic-nn` (MonoDense layer). — [ar5iv 2205.11775](https://ar5iv.labs.arxiv.org/html/2205.11775); [monotonic-nn PyPI](https://pypi.org/project/monotonic-nn)
- Certified Monotonic Neural Networks (Liu et al., NeurIPS 2020) verify monotonicity by solving a mixed-integer linear program, which Runje et al. call "computationally very costly," with multiple reruns. COMET (Sivaraman et al., 2020) uses SMT counterexamples and iterative retraining. — [ar5iv 2205.11775](https://ar5iv.labs.arxiv.org/html/2205.11775) (Liu et al. primary paper not fetched; arXiv ID UNVERIFIED)
- Pya and Wood, "Shape constrained additive models," Statistics and Computing 25(3):543–559 (2015), DOI 10.1007/s11222-013-9448-7. Shape-constrained components are "mildly non-linear extensions of P-splines" (SCOP-splines), with constraints on the sign of the first and/or second derivative. Models can mix constrained and unconstrained terms and include shape-constrained multi-dimensional smooths. R package `scam`. — [Bristol research portal](https://research-information.bris.ac.uk/en/publications/shape-constrained-additive-models/); [scam CRAN reference](https://cran.r-project.org/web/packages/scam/refman/scam.html); [preprint PDF](https://people.bath.ac.uk/man54/SAMBa/ITTs/ITT2/EDF/ShapeConstrainedAdditiveModelsWood2013.pdf)
- Ramsay, "Monotone Regression Splines in Action," Statistical Science 3(4):425–441 (1988), DOI 10.1214/ss/1177012761: I-splines are integrated M-splines. Each I-spline is monotone, so a non-negative combination is monotone. (UNVERIFIED: citation from memory, not fetched this session.)

### Inferences
- **Why the current nets collapse.** Positive weights with tanh units are the "saturating, hard to train" case Runje describes. Several tanh units with positive output weights easily become redundant, sharing nearly the same slope and offset because gradient descent has no force pushing them apart, so the curve acts like one sigmoid. Weight decay and sparse positives make this worse. This is a reasonable inference from Runje's statement, not a result shown for this exact architecture.
- **Fix ranking for the 1-D curves:**
  1. I-spline or PL-calibrator basis with non-negative coefficients, possibly a second-difference smoothness penalty (as in P-splines and SCOP-splines). The log-hazard is linear in the coefficients, so a Poisson or logistic likelihood stays concave: unique optimum, no collapse, no seed dependence.
  2. Runje's MonoDense ingredient nets: still neural, but they reach plateaus and concave shapes with few parameters.
  3. Certified or MILP methods: not needed, because the ingredient curves are 1-D and monotone by construction already.
- **Interactions with splines.** A tensor-product I-spline surface whose coefficient grid is non-decreasing along both axes is monotone in both inputs. This is the spline analogue of a 2-D lattice, and `scam` supports shape-constrained bivariate smooths. In PyTorch, parameterize the grid as cumulative sums of softplus increments in both directions.
- **scam itself** runs in R with dense model matrices. At 1.2 M rows it would need negative subsampling with offsets. Use it as an offline cross-check of curve shapes, not as the production model.

### Gaps
- Ramsay 1988 and Liu et al. 2020 primary pages were not fetched (citations from secondary sources or memory).
- No benchmark comparing I-spline GAMs with neural monotone nets on rare-event data was found.
- scam's memory behaviour at 1 M+ rows was not checked.

## The interaction question: physically meaningful pairs, keeping them monotone, and testing whether LightGBM's edge comes from interactions

### Takeaway
Test before building. Fit LightGBM in three versions: additive (singleton `interaction_constraints`), only the physically motivated pairs, and unconstrained, all monotone, all on the same development-winter folds. Compare scores with an event-level bootstrap. If additive monotone LightGBM already matches unconstrained, the gap is curve shape, not interactions, and better 1-D bases are the fix. Use Friedman's H-statistic only as a descriptive pointer, because it is noisy and can flag false interactions.

### Cited Findings
- LightGBM's `interaction_constraints` takes a list of lists of feature indices allowed to interact. Singleton groups ([[0],[1],[2],...]) force an additive model, since no two features share a tree path. — [LightGBM interaction constraints overview (tutorialspoint)](https://www.tutorialspoint.com/lightgbm/lightgbm-feature-interaction-constraints.htm) (secondary source; the official LightGBM parameter docs were not fetched)
- Friedman's pairwise H² is the share of the joint effect variability of features j and k that comes from their pairwise interaction. It is built on partial-dependence estimates and "as good or bad as these," and it can exceed 1 in extreme cases. R package `hstats`. — [hstats README (CRAN mirror)](https://ftp.fau.de/cran/web/packages/hstats/readme/README.html)
- No model-agnostic statistical test exists for whether an interaction is significantly greater than zero. — [Interpretable ML for survival analysis, arXiv:2403.10250](https://arxiv.org/pdf/2403.10250)
- In simulation comparisons, the H-statistic missed a true x1 × x2 interaction and ranked absent predictor pairs highest, and a GBM analysis flagged "a few strong but false interactions." — [A Simple and Effective Model-Based Variable Importance Measure, arXiv:1805.04755](https://arxiv.org/pdf/1805.04755); [Detection of Interacting Variables for GLMs via Neural Networks, arXiv:2209.08030](https://arxiv.org/pdf/2209.08030)
- EBM's FAST step ranks candidate pairs by how much a pairwise term improves the residual fit. Explicit pair lists are also accepted. — [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html); Lou et al. 2013 (UNVERIFIED citation)
- GAMI-Net's heredity rule (a pair only if both or one parent main effects are present) and its two-stage fit (mains, then pairs on residuals) are a principled way to add few interactions. — [arXiv:2003.07132](https://arxiv.org/abs/2003.07132v2)

### Inferences
- **Physically motivated candidate pairs** (rationale for Connor to evaluate, not sourced claims):
  - instability × 0–2 km RH: convection needs both lift and moisture, an "AND" effect;
  - instability × wind: momentum transfer and gust-driven blowing snow need a mixed layer;
  - wet-bulb × RH: snow vs mixed precipitation;
  - trigger × instability: forcing only matters when the column is unstable.

  The SSP's product form is already multiplicative, which is additive in log-hazard. So an interaction term here means departure from the SSP's multiplicative assumption, which is a scientifically clean, defensible question.
- **The test design** (all monotone in the four ingredients):
  - M0: LightGBM, singleton interaction constraints (additive);
  - M1: M0 plus only the 2–4 physical pairs allowed;
  - M2: unconstrained interactions.

  Score log loss, PR-AUC and the project's skill metric on calibration/development winters only (not the 2024–25 G2 winter, never the 2025–26 holdout), with an event-level bootstrap.
  - M0 ≈ M2: interactions are not the gain; fix curve shapes (I-spline, PL calibrator, EBM mains).
  - M1 ≈ M2 > M0: the physical pairs carry the gain; add a monotone 2-D lattice or tensor I-spline for those pairs.
  - M2 > M1: LightGBM uses non-physical interactions, possibly involving the trigger or station features; investigate before copying them.
- A parallel EBM check gives the same answer with plots: EBM with `interactions=0` vs `interactions=[physical pairs]` vs `interactions=k` (automatic), compared on the same folds. The pairs FAST selects are a second, independent pointer alongside the H-statistic.
- **Keeping pairs monotone.** The options, in order of guarantee strength:
  1. a 2-D monotone lattice (guaranteed, 9–25 parameters);
  2. a tensor-product I-spline with a doubly monotone coefficient grid (guaranteed);
  3. an EBM pair plus a post-fit monotonicity check or 2-D isotonic projection (not built in);
  4. a LightGBM pair with `monotone_constraints` (guaranteed by the trees, but not a plot-able low-dimensional object without a partial-dependence approximation).
- **Rare-event power.** With 237 positives, each extra pair grid spreads few positives across many cells. Limit to 1–2 pairs with coarse grids, and require the improvement to survive the event-level bootstrap.

### Gaps
- The official LightGBM parameter documentation for `interaction_constraints` (exact semantics when a feature appears in several groups) was not fetched.
- No published study applies the H-statistic or interaction-constrained boosting to snow-squall or convective-nowcasting predictors.

## Per-class verdicts (evidence, expected gain, CPU feasibility, risk, novelty for weather nowcasting)

### Takeaway
Recommended order:
1. Run the interaction test (LightGBM M0/M1/M2, a few hours of CPU).
2. Swap the tanh ingredient nets for monotone PL calibrators or I-spline bases inside the existing PyTorch log-hazard model. This is the most direct collapse fix and keeps the physics story.
3. If the test shows the physical pairs matter, add one monotone 2-D lattice (instability × RH).
4. Use EBM, monotonized and with `init_score` from the physics model, as an interpretable challenger and a diagnostic.

Neural GAMs (NAM, NODE-GAM, GAMI-Net), deep lattice networks and certified monotone nets are not worth it at 237 positives on a laptop.

### Cited Findings
- EBM's main effects are piecewise-constant, bagged boosting curves; `monotonize` does mains only; `init_score` is supported; fit memory is estimable. — [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html)
- EBM has been used in meteorology with domain-guided curve editing, but reported lower accuracy than complex methods. — [Mitchell et al., arXiv:2507.03183](https://arxiv.org/html/2507.03183v1)
- NODE-GAM gains over EBM are small except on very large data and need a GPU; NAM needs large ensembles; neither has monotonicity. — [NODE-GAM, ar5iv 2106.01613](https://ar5iv.labs.arxiv.org/html/2106.01613)
- Constrained monotonic nets match or beat certified, DLN and min-max monotone nets with 10–100× fewer parameters. — [Runje & Shankaranarayana 2023](https://ar5iv.labs.arxiv.org/html/2205.11775)
- The lattice PyTorch port exists, with calibrated linear and lattice models. — [pytorch-lattice API](https://willbakst.github.io/pytorch-lattice/api/models)
- Shape-constrained P-spline GAMs support monotone 1-D and multi-dimensional terms. — [Pya & Wood 2015](https://research-information.bris.ac.uk/en/publications/shape-constrained-additive-models/)

### Inferences
Verdict table. Gains are qualitative expectations, not measured.

| Class | Evidence | Expected gain here | CPU / 5.8 GB | Risk | Nowcasting novelty | Verdict |
|---|---|---|---|---|---|---|
| Monotone PL calibrator / I-spline ingredient curves (in current PyTorch model) | Lattice calibrators (Gupta 2016); I-splines (Ramsay 1988); SCOP-splines (Pya & Wood 2015) | Fixes collapse; curves can saturate; small to moderate skill gain, mostly at the tails and the 180-min horizon | Trivial | Low; overfitting the tails (add a smoothness penalty) | Moderate: a monotone-basis SSP hazard model is not found in the literature | **Do first** |
| Monotone 2-D lattice for 1–2 physical pairs | Gupta 2016; You 2017; pytorch-lattice | Gain only if the interaction test shows pairs matter | Trivial | Low to medium (library maintenance) | High: monotone learned SSP interaction is new as far as searched | **Do if M1 > M0** |
| EBM (monotonized mains, explicit pairs, `init_score` residual mode) | InterpretML docs; Chang 2021; Mitchell 2025 | Strong interpretable challenger; may close part of the LightGBM gap | Likely OK with negative subsampling and `n_jobs` 1–2; check `estimate_mem()` | Medium: pair terms not monotone; jagged curves at 237 positives | Low to moderate (EBM already used in satellite meteorology) | **Run as challenger and diagnostic** |
| Constrained monotonic NN (MonoDense) | Runje 2023 ICML | Fixes the sign-constrained training failure; similar to splines | OK | Medium: still non-convex; package is Keras-first (PyTorch version UNVERIFIED) | Low | Optional alternative to splines |
| NAM / NODE-GAM / GAMI-Net | Agarwal 2021; Chang 2022; Yang 2021 | About equal to EBM on medium data; no monotonicity | NODE-GAM benchmarks used a GPU; CPU is slow | High tuning and seed variance; crash at very few positives (NODE-GAM Credit) | Low | **Skip** |
| Deep lattice networks | You 2017 | Not needed with 4–6 inputs | Fine but many parameters | Overparameterized for 237 positives (Runje 2023) | Low | **Skip** |
| Certified monotone NN (Liu 2020), COMET | Via Runje 2023 | None beyond construction-based monotonicity | MILP / SMT solvers are costly | High effort | Low | **Skip** |
| scam (R) | Pya & Wood 2015 | Offline cross-check of curve shapes | Needs subsampling | Low (side analysis) | Low | Optional cross-check |

- Fair-test note for the project: model-class comparisons belong on development and calibration winters only. Any switch of the live model class must happen before the G2 check and the freeze (target 2026-12-15).

### Gaps
- No direct evidence on how much skill any of these classes adds at a base rate near 2e-4. All gains above are qualitative expectations.
- No published snow-squall or visibility-nowcasting model using EBM, lattices or shape-constrained splines was found. "Novelty" means none was found in this session's limited searches, not that none exists.
