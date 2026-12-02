# Constrained (monotonic / physics-structured) interpretable models and spatial (upstream / neighbour-station) information for SquallNet-Live

Scope note for the report writer: SquallNet-Live's live model was frozen on 2026-11 (commit `10a7d1c`, "Freeze the live model"). Under the project's fair-test rules the live model never changes during the season, so every "implement now" verdict below means "build as a separately scored retrospective/challenger model or ablation", not "change the live model". Project facts in these notes come from the repository: the ingredient nets are `MonotoneNet` in `src/squallnet/model.py` (line 43: "1-D monotone increasing function: positive weights, tanh units", weights made positive with `softplus`), and `src/squallnet/season.py` line 275 already defines `no_monotone` and `no_upstream` ablations. Base rate for context: ~237 positive onsets in ~1M station-hours is about 0.00024, so the reported average precision (AP) of 0.006 (LightGBM) is about 25x climatology and 0.04 (physics model) about 170x. That is my arithmetic from numbers in the brief, not a sourced figure.

## Q1. Monotonic model families: which give interpretable 1-D ingredient curves with uncertainty, and which run well in PyTorch/sklearn on CPU?

### Takeaway
SquallNet's current construction (one hidden layer, tanh units, softplus-positive weights, one network per 1-D ingredient) is theoretically sound: the known weakness of sign-constrained networks applies to ReLU-type activations, not bounded ones like tanh. The cheapest strong additions are (a) an Explainable Boosting Machine (EBM) with post-fit `monotonize`, which gives per-ingredient curves with bagged error bars out of the box, and (b) bootstrap/ensemble bands on the existing PyTorch curves. Lattice networks and certified-monotonic networks add little for 1-D curves and cost engineering time.

### Cited Findings
**Sign-constrained (positive-weight) monotone networks, the current SquallNet approach**
- Daniels and Velikova (2010) clarify theory for monotone neural networks with positive weights. Citing papers credit them with a universal-approximation result for monotone and partially monotone functions using bounded activations (sigmoid/tanh). IEEE Trans. Neural Networks 21(6):906-917, doi:10.1109/TNN.2010.2044803 — [Tilburg record](https://research.tilburguniversity.edu/en/publications/monotone-and-partially-monotone-neural-networks/). The theorem text itself was not read (paywalled), so this is confirmed only through citing papers: UNVERIFIED in the original.
- Runje and Shankaranarayana (ICML 2023): sign-constraining weights "does not work with popular non-saturated activation functions as it can only approximate convex functions". They fix it by building two extra activation functions from a standard unsaturated one, and prove universal approximation of continuous monotone functions. Python package `monotonic-nn` — [PMLR v202 runje23a](https://proceedings.mlr.press/v202/runje23a.html); [arXiv 2205.11775](https://arxiv.org/abs/2205.11775v4); [PyPI monotonic-nn](https://pypi.org/project/monotonic-nn).
- The convex-only limitation is specific to convex activations such as ReLU combined with non-negative weights. Bounded activations like sigmoid/tanh avoid it — [ar5iv 2205.11775](https://ar5iv.labs.arxiv.org/html/2205.11775).
- SquallNet's `MonotoneNet` uses tanh units with softplus-positive weights — local file `src/squallnet/model.py` lines 42-55.

**Min-max networks**
- Sill's "Monotonic Networks" (NIPS 1997/1998) is the classic min-max construction. I did not fetch it this session. URL UNVERIFIED: https://papers.nips.cc/paper/1997/hash/83adc9225e4deb67d7ce42d58fe5157c-Abstract.html (hash not checked). Runje and Shankaranarayana discuss min-max networks as prior work and note they are hard to train — [arXiv 2205.11775](https://arxiv.org/abs/2205.11775v4) (the training-difficulty point is from my memory of the paper: UNVERIFIED).

**Lattice models (TensorFlow Lattice / PyTorch Lattice)**
- Gupta et al. (2016), "Monotonic Calibrated Interpolated Look-Up Tables", JMLR. Extends lattice regression with linear inequality constraints that enforce monotonicity — [arXiv 1505.06378](https://arxiv.org/pdf/1505.06378v3.pdf).
- You et al. (2017), "Deep Lattice Networks and Partial Monotonic Functions", NeurIPS — [arXiv 1709.06680](https://arxiv.org/pdf/1709.06680v1.pdf).
- TensorFlow Lattice has tutorials on shape constraints, e.g. "Shape Constraints for Ethics" — [tensorflow.org/lattice](https://www.tensorflow.org/lattice/tutorials/shape_constraints_for_ethics).
- PyTorch Lattice (`pip install pytorch-lattice`, MIT licence, v0.2.0) is a PyTorch port with calibrator and lattice layers, per-input monotonicity, and `assert_constraints()` checks. Some features are listed as "Coming soon" — [PyPI pytorch-lattice](https://pypi.org/project/pytorch-lattice); [API docs](https://willbakst.github.io/pytorch-lattice/api/layers). Maintenance status was not checked.

**Certified monotonic networks**
- Liu, Han, Zhang and Liu (NeurIPS 2020) certify monotonicity of general piecewise-linear networks by solving a mixed-integer linear program (MILP). They train with a monotonicity regulariser that is raised until the network certifies, and report beating Deep Lattice Networks — [NeurIPS 2020 proceedings](https://proceedings.neurips.cc/paper/2020/hash/b139aeda1c2914e3b579aafd3ceeb1bd-Abstract.html); [arXiv 2011.10219](https://arxiv.org/abs/2011.10219v2).

**Monotone constraints in gradient boosting (LightGBM)**
- LightGBM has `monotone_constraints` (default None) and `monotone_constraints_method` with three settings: `basic` ("does not slow down the training speed at all"), `intermediate` and `advanced`. `monotone_penalty` (default 0.0) "forbids any monotone splits on the first X (rounded down) level(s) of the tree" — [LightGBM Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html).

**GAMs, EBMs and SCAMs**
- Lou, Caruana, Gehrke and Hooker (KDD 2013) proposed GA2M: univariate shape functions plus a small number of pairwise interactions. They report "accuracy comparable to full-complexity models" and introduce FAST for ranking candidate interactions — [Microsoft Research](https://www.microsoft.com/en-us/research/publication/accurate-intelligible-models-pairwise-interactions/); [PDF](https://microsoft.com/en-us/research/wp-content/uploads/2017/06/kdd13.pdf); doi:10.1145/2487575.2487579.
- InterpretML's `ExplainableBoostingClassifier` defaults:
  - `interactions="3x"`, `outer_bags=14` ("used to generate error bounds and help with smoothing the graphs"), `inner_bags=0`;
  - `min_samples_leaf=4`, `smoothing_rounds=75`, `learning_rate=0.015`, `early_stopping_rounds=100`;
  - `monotone_constraints=None`, with the docs advising "it is generally recommended to apply monotonic constraints post-fit using the monotonize function";
  - `monotonize(term, increasing='auto', passthrough=0.0)`, which uses isotonic regression;
  - uncertainty exposed through `bagged_scores_`, `standard_deviations_` and `predict_with_uncertainty()`.

  Source: [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html).
- The InterpretML system paper is Nori et al. (2019), arXiv 1909.09223. I did not fetch it this session: UNVERIFIED URL https://arxiv.org/abs/1909.09223.
- EBMs in atmospheric science:
  - 2025 knowledge-guided EBM for detecting overshooting tops in satellite imagery. Imagery is turned into scalar features first because EBMs need scalar inputs — [arXiv 2507.03183](https://arxiv.org/abs/2507.03183v1).
  - EBM for runway wind-shear severity from Doppler LiDAR, compared with random forest and XGBoost — [Atmosphere, Dec 2023 (DOAJ)](https://doaj.org/article/77a84436198f4f4aab06cc10953b1fe1).
- Pya and Wood (2015), "Shape constrained additive models", Statistics and Computing 25(3):543-559, doi:10.1007/s11222-013-9448-7. Monotone/convex smooths via P-spline extensions that constrain the signs of first or second derivatives. Implemented in the R package `scam` — [CRAN scam](https://cran.r-project.org/web/packages/scam/refman/scam.html).
- Neural Additive Models (Agarwal et al., NeurIPS 2021) are a PyTorch-friendly additive alternative. Not fetched: UNVERIFIED URL https://arxiv.org/abs/2004.13912.

**Survey context**
- A 2024 survey of interpretable ML for weather and climate splits methods into post-hoc explanations and interpretable-by-design models — [arXiv 2403.18864](https://arxiv.org/html/2403.18864v1). I found no paper that applies monotonic constraints to an operational weather forecast; my searches turned up none.
- A 2025 study on domain-informed monotonicity ("DIM") reports that modest monotonicity constraints consistently improved performance across architectures, on travel-demand data rather than weather — [arXiv 2509.21666](https://arxiv.org/html/2509.21666v1).

### Inferences
Per-method verdicts. "Now" means a retrospective challenger or ablation; the live model stays frozen.

| Method | Evidence it works | What it adds to SquallNet | CPU / small-data cost | Risk | Verdict |
|---|---|---|---|---|---|
| Current positive-weight tanh MonotoneNet | Universal for monotone functions with bounded activations (Daniels and Velikova 2010, via citing papers). The ReLU convexity problem does not apply. | Already the core. | Trivial. | Curves can saturate or flatten if initialised near zero. Fit uncertainty is not shown. | Keep. Add bootstrap bands: retrain 20-50 copies on resampled event-days and plot the 5-95% envelope of each ingredient curve. **Now.** |
| EBM (InterpretML) + `monotonize` | Published GA2M accuracy claims; growing use in atmospheric science (overshooting tops, wind shear). | A second, independent "glass-box" ingredient curve per input, with bagged error bars. Shows whether the learned shapes are stable across model families. A fair interpretable baseline. | sklearn API, CPU. ~1M rows x ~15 features is feasible but slowish. Subsampling negatives (e.g. 1:200) keeps it under a few minutes. RAM is the main constraint on 5.8 GB. | Post-hoc isotonic monotonize can introduce step artefacts. With ~240 positives, raise `min_samples_leaf` and keep interactions small. | **Now** (cheap, high judge value). |
| LightGBM with `monotone_constraints` | Library-supported. | Tests whether constraining LightGBM closes the gap to the physics model, and isolates monotonicity from multiplicative structure. | Seconds on CPU. | Tree-based monotone curves are step functions, so they are less smooth to plot. | **Now** (part of the fair-baseline grid in Q3). |
| SCAM (R) / monotone pyGAM | Mature statistical theory with confidence bands. | Smooth monotone curves with frequentist confidence intervals. The closest "textbook statistics" analogue of the SSP ingredient curves. | Needs R (`scam`). A Python route via pyGAM constraints exists but was not checked this session. On 1M rows it needs negative subsampling plus case weights. | Adds an R toolchain. | **Later** (optional cross-check if time allows). |
| Lattice models (TF/PyTorch Lattice) | Strong in the ML literature (Gupta 2016, You 2017). | Mainly useful for monotone *interactions* between ingredients. SquallNet's 1-D curves already cover the main effects. | CPU-feasible, but TF is heavy. PyTorch Lattice is small but young (v0.2.0). | Engineering time; little added interpretability for 1-D curves. | **Skip** (possibly later if a monotone ingredient interaction is wanted). |
| Certified monotonic nets (Liu 2020) | NeurIPS; reported to beat DLNs. | Nothing: SquallNet's monotonicity is already guaranteed by construction. | A MILP solver is needed. | Complexity with no gain. | **Skip.** |
| Constrained Monotonic NNs (Runje 2023) | ICML; universal with ReLU-family activations. | Only relevant if switching to ReLU or deeper ingredient nets. | Small (`monotonic-nn` package). | None major. | **Skip** unless the architecture changes. Cite it to explain why tanh was chosen. |
| Neural Additive Models | NeurIPS 2021 (UNVERIFIED fetch). | Unconstrained additive NN baseline with the same plotting style. | Cheap in PyTorch. | Overfits with ~240 positives unless regularised. | **Later / skip.** The `no_monotone` ablation largely plays this role already. |

- The simplest uncertainty method that keeps the existing architecture is a bootstrap or deep-ensemble envelope around each ingredient curve, resampled by storm day rather than by row so that correlated hours are kept together. EBM gives this automatically through `outer_bags`.

### Gaps
- No source found that applies monotonic neural networks or monotone GBMs to an operational meteorological forecast. This is novelty for SquallNet, but there is no precedent to cite.
- Sill (1998), Nori et al. (2019) and Agarwal et al. (2021) were not fetched this session. Their URLs and claims are UNVERIFIED.
- Not checked: whether pyGAM's monotonic constraints and confidence intervals work well on ~1M rows with 5.8 GB RAM.
- PyTorch Lattice maintenance status and current version beyond 0.2.0 not checked.

## Q2. Multiplicative (SSP-style product) vs additive / log-additive combination, interactions, and showing the physics structure "costs little accuracy"

### Takeaway
A product of positive ingredient functions passed through a probability link is the same as a sum of log-ingredient terms, i.e. a GAM on the log scale. So SquallNet's product structure can be described exactly as a "log-additive GAM with physics-chosen terms". The convincing way to show the structure costs little accuracy is a ladder of nested ablations scored on the same splits: product vs additive-logit vs GA2M (EBM with a few interactions) vs unconstrained GBM.

### Cited Findings
- GA2M (univariate terms plus a few pairwise terms) is reported to reach accuracy comparable to full-complexity models on many problems. The FAST algorithm ranks which pairs matter — [Lou et al. KDD 2013](https://microsoft.com/en-us/research/wp-content/uploads/2017/06/kdd13.pdf).
- GA2M has been applied to real high-stakes prediction (pneumonia risk, 30-day readmission) with "state-of-the-art accuracy" while staying intelligible — [Caruana et al. KDD 2015 (Microsoft Research)](https://www.microsoft.com/en-us/research/?p=393368).
- EBM's default `interactions="3x"` adds pairwise terms automatically; the count can be set to 0 for a pure additive model — [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html).
- LightGBM's `interaction_constraints` "controls which features can appear in the same branch". This allows a tree model restricted to SSP-like groupings — [LightGBM Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html).
- The SSP is a product of normalised ingredient terms. Values above 1.0 suggest a favourable snow-squall environment (Banacos et al. 2014, "Snow Squalls: Forecasting and Hazard Mitigation") — [NWS BTV PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf). The DOI (likely 10.15191/nwajom.2014.0212) is UNVERIFIED.
- In a northern New York / Vermont study, CAPE was the best discriminator between snow-squall cases and controls — [Tillman MS thesis, UW-Madison](https://meteor.wisc.edu/aosjournal/Volume48/Tillman_MS.pdf).
- Rudin (2019, Nature Machine Intelligence, doi:10.1038/s42256-019-0048-x) argues that for high-stakes decisions, interpretable models often match black boxes. Not fetched: UNVERIFIED URL https://www.nature.com/articles/s42256-019-0048-x.

### Inferences
- **Math equivalence (my derivation, no source needed):** if P = sigma(a + log g1(x1) + log g2(x2) + ... + log h(trigger)), the ingredients multiply inside the odds. With a log link (P approximately equal to exp(...) for rare events, since P is about 0.0002), the product is nearly exact. So "multiplicative SSP" and "log-additive GAM" are the same family. The physics choice is in which terms are present, their monotone direction, and the absence of free cross-terms.
- **Ablation ladder.** Score each rung on the 2024-25 G2 winter and as a retrospective on the holdout winter, with the fair-test caveats:
  1. raw SSP (no learning);
  2. SquallNet product with monotone curves (the frozen model);
  3. the same structure with monotonicity removed (`no_monotone`, already in `season.py`);
  4. additive-logit with the same inputs: EBM with `interactions=0` and post-fit monotonize;
  5. GA2M: EBM with interactions="3x" or ~5 pairs;
  6. tuned unconstrained LightGBM (Q3).

  If rungs 2 and 5/6 differ by less than the bootstrap AP confidence interval, that shows the structure "costs little". If rung 2 beats rung 6, structure helps in small data. Either result is defensible.
- **Report the uncertainty of AP differences** with a paired bootstrap over storm days. With ~240 events, AP confidence intervals will be wide, so claims should be "not worse than", not "better than", unless the interval excludes zero.
- **The EBM's top-ranked interaction pairs** are a data-driven check on the SSP's structure. If EBM picks, say, instability x wind as the strongest pair, that supports the multiplicative coupling. If it picks something non-SSP (for example trigger x lake fetch), that is a finding worth reporting.
- **Verdict:**
  - EBM additive and GA2M rungs: **implement now** (cheap, same pipeline as Q1).
  - LightGBM with interaction constraints matched to the SSP grouping: **later** (nice-to-have).

### Gaps
- I found no meteorological paper that explicitly compares a multiplicative ingredients index against an additive GAM. The equivalence argument above is my own derivation.
- No direct citation was found for "physics structure costs little accuracy" in a meteorological rare-event setting.

## Q3. A fair, tuned unconstrained baseline: making LightGBM competitive with ~240 positives

### Takeaway
AP 0.006 vs 0.04 strongly suggests the LightGBM baseline is under-regularised or mis-tuned for extreme imbalance. Defaults such as `min_data_in_leaf=20` and `num_leaves=31` let trees memorise individual positive events. A fair baseline needs heavy leaf regularisation, few leaves, early stopping on AP over a day-grouped validation set, and no probability-distorting class weights for the scored probabilities (or recalibration afterwards). Report the tuning budget, which should be the same for both models.

### Cited Findings
**LightGBM's own documentation**
- LightGBM's over-fitting advice ([Parameters Tuning](https://lightgbm.readthedocs.io/en/latest/Parameters-Tuning.html)):
  - use small `num_leaves` (≤ 2^`max_depth`) and limit `max_depth`;
  - raise `min_data_in_leaf` and `min_sum_hessian_in_leaf`, and use `min_gain_to_split`;
  - use `lambda_l1`/`lambda_l2` regularisation, increase `path_smooth` and try `extra_trees`;
  - subsample with `feature_fraction` and `bagging_fraction` + `bagging_freq` (e.g. 0.75 / 5);
  - use a small `max_bin`.
- From the [LightGBM Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html) page:
  - `min_data_in_leaf` defaults to 20;
  - `path_smooth` "helps prevent overfitting on leaves with few samples" and requires `min_data_in_leaf` ≥ 2;
  - `is_unbalance` and `scale_pos_weight` both carry the warning that they "will also result in poor estimates of the individual class probabilities";
  - a metric `average_precision` exists for early stopping;
  - `first_metric_only` restricts early stopping to the first metric.

**Context on fairness of comparisons**
- Grinsztajn, Oyallon and Varoquaux (NeurIPS 2022 Datasets & Benchmarks), "Why do tree-based models still outperform deep learning on tabular data?", find tuned tree ensembles a strong default on medium-sized tabular data. Not fetched: UNVERIFIED URL https://arxiv.org/abs/2207.08815.
- Saito and Rehmsmeier (2015, PLoS ONE, doi:10.1371/journal.pone.0118432) argue precision-recall curves are more informative than ROC on imbalanced data. Not fetched: UNVERIFIED URL https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432.

### Inferences
**Recommended fair-baseline recipe.** This is my synthesis from the docs above; the specific values are starting points, not sourced optima.
- **Objective:** `binary`, without `is_unbalance` or `scale_pos_weight`. Imbalance is handled by negative subsampling with a recorded rate (e.g. keep 2-5% of negatives) plus an analytic prior correction or Platt/isotonic recalibration on 2023-24, the same calibration set SquallNet uses. If class weights are used instead, recalibration is mandatory because of the documented probability distortion.
- **Capacity:**
  - `num_leaves` 4-15 and `max_depth` 3-4;
  - `min_data_in_leaf` 200-2000, or `min_sum_hessian_in_leaf` ~1-10, so no leaf can isolate a handful of positives;
  - `lambda_l2` 1-10 and `path_smooth` 1-50;
  - `feature_fraction` 0.7, `bagging_fraction` 0.7 / `bagging_freq` 1, `extra_trees=true`;
  - `max_bin` 63, `learning_rate` 0.02-0.05.
- **Early stopping:** `metric="average_precision"`, `first_metric_only=true`, `early_stopping_round` 100-200, on a validation set grouped by storm day or winter. Never a random row split, because adjacent station-hours leak.
- **Search:** a small random or Optuna search of about 30-60 trials, using exactly the same train/calibrate/G2 winters and feature set as SquallNet. Record the trial budget. Give SquallNet's hyperparameter search a comparable budget.
- **Variants to report:**
  - (a) tuned unconstrained;
  - (b) tuned + `monotone_constraints` on the four ingredients, with `monotone_constraints_method="advanced"`;
  - (c) optionally (b) + `interaction_constraints` mirroring the SSP grouping.

  The a→b→c sequence separates "monotonicity helps" from "multiplicative structure helps".
- **Logistic regression on log-ingredients plus trigger features** is a must-have simple baseline. It is the linear version of rung 4 in Q2.
- **Expected outcome:** tuned LightGBM AP will likely rise substantially above 0.006. If it still trails 0.04 after a documented search, the structure claim becomes much stronger. If it catches up, the claim becomes "equal skill with interpretable, physically monotone curves". Both are good ISEF stories, but only if the search is honest.
- **Verdict:** **implement now.** Highest priority of all items in these notes, because without it a judge can dismiss the main comparison as a strawman.

### Gaps
- No published study found that gives tuned LightGBM settings for ~200-300 positives in ~1M rows. The values above are reasoned starting points, not literature values.
- Grinsztajn et al. and Saito and Rehmsmeier were not fetched this session (UNVERIFIED).

## Q4. Interpretability evidence for judges: ALE / PDP / SHAP and meteorological examples

### Takeaway
Because SquallNet's ingredient curves are explicit functions, the primary evidence is plotting each learned curve, with bootstrap bands, against meteorological expectation and against the SSP's own normalisation. ALE (better than PDP with correlated inputs) and SHAP should be applied to the black-box baselines, and to SquallNet's full output, to show the same physical dependencies emerge or fail to. The atmospheric-science standard references are McGovern et al. (2019, BAMS) and Flora et al. (2024, AIES), and the companion `scikit-explain` package runs on CPU.

### Cited Findings
- McGovern, Lagerquist, Gagne, Jergensen, Elmore, Homeyer and Smith (2019), "Making the Black Box More Transparent: Understanding the Physical Implications of Machine Learning", BAMS 100(11):2175-2199, doi:10.1175/BAMS-D-18-0195.1. Covers:
  - permutation importance;
  - forward and backward selection;
  - saliency and class-activation maps;
  - backward optimisation;
  - novelty detection.

  Applied to tornado, hail, winter precipitation type and storm mode — [NOAA repository](https://repository.library.noaa.gov/view/noaa/54051); [NSF PAR](https://par.nsf.gov/servlets/purl/10132736). Sources disagree slightly on the last page (2199 vs 2200).
- Flora, McGovern and Handler (2024), "A Machine Learning Explainability Tutorial for Atmospheric Sciences", AIES 3(1):e230018, doi:10.1175/AIES-D-23-0018.1. Covers SHAP, SAGE and ALE, on datasets including severe-weather prediction and a road-surface-freezing nowcasting dataset (a winter-weather nowcast analogue). Companion package: `scikit-explain` — [NSF PAR record](https://par.nsf.gov/biblio/10485041-machine-learning-explainability-tutorial-atmospheric-sciences); [scikit-explain docs](https://scikit-explain.readthedocs.io/en/latest/); [PyPI scikit-explain](https://pypi.org/project/scikit-explain/). One aggregator also lists Corey Potvin as an author; check the DOI page for the final author list.
- A related study found feature-relevance methods (SHAP, LIME, ALE variance, logistic regression coefficients) more faithful than permutation-importance methods, because correlated features hurt permutation importance — [NOAA repository noaa/56465](https://repository.library.noaa.gov/view/noaa/56465).
- Apley and Zhu (2020), "Visualizing the effects of predictor variables in black box supervised learning models", JRSS-B, doi:10.1111/rssb.12377, introduce ALE as a fix for PDP's extrapolation under correlated predictors. Not fetched: UNVERIFIED URL https://doi.org/10.1111/rssb.12377.
- EBM shape functions come with bagged standard deviations (`standard_deviations_`) for error bars — [InterpretML EBC API](https://interpret.ml/docs/python/api/ExplainableBoostingClassifier.html).

### Inferences
**A judge-facing interpretability package**, my recommendation. Present the checks in this order:
1. **Four ingredient curves plus the trigger** from SquallNet, each with a bootstrap band and a rug of positive-event values, overlaid with the SSP's fixed normalisation curve. Expected shapes:
   - increasing in instability, 0-2 km RH and 0-2 km wind;
   - a wet-bulb term that peaks or saturates near or below 0 C, as the SSP's wet-bulb term is designed to suppress warm cases.

   Check the wet-bulb direction against the project's definition: if the SSP treats wet-bulb as a cutoff, a strictly monotone curve is the right choice only if the input is oriented as "coldness".
2. **The same curves from EBM (Q1) and ALE curves from the tuned LightGBM.** If three model families agree on shape, the physics is in the data, not just in the constraint. If the unconstrained models show non-monotone wiggles only where data is sparse, that justifies the monotone prior.
3. **SHAP / ALE on the trigger net's station-observation inputs** (vis trend, pressure jump, wind shift, upstream features) to show which observed precursors drive the nowcast.
4. **Case studies:** 2-3 real squall events showing the time series of each ingredient's contribution to log-odds. This works naturally because the model is log-additive.

Use ALE rather than PDP for the black-box baselines, since the ingredients are strongly correlated (RH, theta-e lapse and wet-bulb co-vary). Permutation importance should be used cautiously, or replaced with SHAP/SAGE, for the same correlation reason.

**Verdict:** **implement now** for curve-with-bands plots and ALE on baselines (low cost). SHAP for the trigger net: **later**.

### Gaps
- The Flora et al. full text was not read; details come from abstract, package docs and citing work.
- I found no published example that checks learned monotone ingredient curves against the SSP or another ingredients-based index specifically.

## Q5. Spatial information: station-graph GNNs, advection-aware upstream features, HRRR neighbourhoods, and evidence that upstream observations help

### Takeaway
Station-graph GNNs help in data-rich settings: temperature post-processing over Europe, wind nowcasting in the Netherlands, Swiss multi-source nowcasting. But they are trained on continuous targets with many samples, not ~240 rare events, so they are too data-hungry for SquallNet now. The feasible, interpretable route is a few hand-built, advection-aware upstream features: low visibility, snow or temperature drop at stations lying upwind along the 850-700 hPa steering wind within a 0-3 h travel time. These go into the trigger net, possibly monotone, and are tested with the existing `no_upstream` ablation. Literature support that high-frequency surface observations help short-range convective and frontal nowcasts exists but is mixed, and I found no study specific to snow squalls.

### Cited Findings
**Station-graph GNNs**
- Feik, Lerch and Stühmer (ICML 2024 ML4ESM workshop): a station-graph GNN with attention over neighbouring locations for post-processing ensemble 2 m temperature over Europe. It outperformed a strong neural post-processing baseline — [arXiv 2407.11050](https://arxiv.org/pdf/2407.11050); [KIT record](https://publikationen.bibliothek.kit.edu/1000172395).
- Swiss observation-guided GNN nowcasting:
  - fuses radar, satellite, station, NWP and topography, with every grid cell or station as a node;
  - benchmarked against MeteoSwiss INCA;
  - reports AI gains beyond ~2 h against INCA analyses, and no systematic disadvantage at held-out stations.

  Source: [arXiv 2509.00017](https://arxiv.org/html/2509.00017v2).
- Norwegian Meteorological Institute ablation: adding stations improves results at station locations but does not reliably improve the spatial rain-rate map. Crowd-sourced Netatmo observations helped local onset diagnostics — [arXiv 2606.18436](https://arxiv.org/abs/2606.18436). Summary from search result only: UNVERIFIED detail.
- Wind nowcasting with virtual nodes for unobserved sites (graph diffusion and contrastive learning) reduced speed, gust and direction errors in the Netherlands — [arXiv 2604.10328](https://arxiv.org/html/2604.10328). Search-summary only: UNVERIFIED detail.
- GD-CAF (graph dual-stream convolutional attention fusion) for precipitation nowcasting treats locations as nodes with spatial and temporal attention — [arXiv 2401.07958](https://arxiv.org/html/2401.07958v3).

**Surface observations and short-range convective/frontal nowcasts**
- Assimilating high-frequency (5-min) mesonet surface observations improved dryline location and convection-timing forecasts (Sobash and Stensrud 2015, as summarised in a NOAA-repository paper) — [NOAA noaa/32141](https://repository.library.noaa.gov/view/noaa/32141/noaa_32141_DS1.pdf).
- Surface-only mesonet assimilation did *not* capture convection initiation in one OSSE (observing-system simulation experiment); adding clear-air radar radial velocity did — [NOAA repository (search summary)](https://repository.library.noaa.gov/view/noaa/48431/noaa_48431_DS1.pdf). Which NOAA PDF holds this exact statement is UNVERIFIED.
- An AMS paper argues detailed sub-hourly mesonet analyses are essential for nowcasting severe convection — [AMS confex PDF](https://ams.confex.com/ams/pdfpapers/81796.pdf).

**Snow-squall operations**
- Snow-squall nowcasting practice: forecasters take a squall's current location and extrapolate its motion over the next hours. NWP timing errors of an hour or two are common for squall lines — [NWS BTV, Banacos et al.](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf). This is the operational basis for upstream-station features.
- A study of 5-min ASOS data at 398 commercial-airport stations defined rapid snow visibility drops as requiring one hour without snow beforehand, and noted there is "no clear break point" in snow visibility data — [search result, NOAA repository noaa/69419](https://repository.library.noaa.gov/view/noaa/69419/noaa_69419_DS1.pdf) (attribution to this exact PDF UNVERIFIED; it came from a search snippet).
- Satellite-derived variables identified most snow-squall types but not parallel "streamer" bands — [NESDIS article](https://www.nesdis.noaa.gov/news/heres-how-satellite-data-helps-forecasters-issue-snow-squall-alerts) / [MetEd](https://www.meted.ucar.edu/satmet/sat_winter_apps_snow_squalls/print.php) (search snippet; exact source of this sentence UNVERIFIED). Relevant because lake-effect streamers are stationary bands where upstream-advection features help less.

**Advection as an ML input**
- One satellite-lightning nowcasting study is described in search snippets as finding advection more important at longer lead times and higher wind speeds, and as recommending advection features as a complement to ML. I could not confirm which paper (the GMD 16:3611 paper fetched turned out to be a radar convective-gust study that does not discuss advection). Candidate: [arXiv 2512.08974](https://arxiv.org/html/2512.08974v1). UNVERIFIED.
- Convective-gust nowcasting (CGsNet, GMD 2023) uses a physics-constrained recurrent cell (PhyDNet/PhyCell) on radar reflectivity. Skill declines with lead time — [GMD 16:3611-3628, doi:10.5194/gmd-16-3611-2023](https://gmd.copernicus.org/articles/16/3611/2023/).

### Inferences
Per-method verdicts:

| Method | Evidence | Adds | Cost / small-data risk | Verdict |
|---|---|---|---|---|
| Advection-aware upstream features: for each station, pick ASOS stations within a sector ±30-45 deg of the HRRR 850-700 hPa mean wind direction, at distances matching 0.5-3 h travel time at that wind speed; features = min visibility, snow flag, 1-h temperature drop, pressure jump, each weighted by travel-time proximity | Operational squall nowcasting is motion extrapolation (Banacos et al.); surface obs help frontal and convective timing (mesonet studies) | Directly encodes "the squall line is coming". A handful of scalar features keeps the trigger net interpretable and can be made monotone (lower upstream visibility → higher risk) | Cheap: geometry plus HRRR wind already extracted. Few parameters, so suited to ~240 events. Risk: ASOS spacing is sparse (~50-100 km), and lake-effect streamers are quasi-stationary, so upstream features may help frontal and Arctic-front squalls more than lake bands | **Now.** Upgrade the existing upstream features to steering-wind-selected ones and test with the `no_upstream` ablation, stratified by squall type (frontal vs lake-effect) |
| Simple neighbourhood features from HRRR (max/90th percentile of the SSP or ingredients within 25-50 km, or upwind along the steering flow) | Standard practice in neighbourhood verification and ML post-processing (general knowledge; no specific citation found this session) | Accounts for HRRR placement errors of a few grid cells | Cheap if HRRR fields are already on a grid. If only station-point HRRR was extracted, this needs a Colab re-extraction | **Later** (depends on whether gridded HRRR is available) |
| Station-graph GNN / attention over neighbours (Feik et al. 2024 style) | Works for continuous targets with abundant data | Learns which neighbours matter | Many parameters vs ~240 positives. Hard to keep monotone and plottable, and hard to explain to judges. CPU-trainable for ~207 nodes, but overfitting risk is high | **Skip** for this season. Already first on the project's own cut list ("graph network") |
| Learned attention over a fixed small set of upwind stations (a "mini-GNN" with 3-5 neighbours, shared weights) | Intermediate between the two above | Data-driven neighbour weighting | Moderate. Still interpretable if attention weights are plotted | **Later**, only if steering-wind features show a clear gain |

- **Feasibility check for any spatial feature:** count how many of the ~237 positive onsets have an upstream station that recorded low visibility 0.5-3 h earlier. If the fraction is small, for example mostly lake-effect events, upstream features cannot add much, and that is itself a reportable finding.
- **Leakage warning:** upstream features must use only observations available at forecast issue time, including ASOS reporting latency. Upstream stations' *future* observations are part of the target region and must not leak.

### Gaps
- I found no published study that tests upstream-station features (or GNNs) for snow-squall or winter-visibility nowcasting specifically. The evidence is indirect: summer convection, temperature post-processing, and precipitation/wind nowcasting.
- I could not verify the paper behind the "advection matters more at longer lead times" lightning finding.
- The 2026 arXiv GNN papers (2604.10328, 2606.18436) were seen only as search summaries. Their details are UNVERIFIED.
- No source found for typical snow-squall propagation speeds relative to the 850-700 hPa wind. The travel-time window choice should be checked against the project's own event catalogue (on training winters only).
