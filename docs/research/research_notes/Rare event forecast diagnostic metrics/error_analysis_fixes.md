# Error analysis and stratified diagnostics for a rare-event hazard nowcast, and how findings map to fixes

Scope: diagnostics that explain why one model (the tuned, regularized LightGBM) out-ranks another (the monotone-ingredient x trigger discrete-time hazard network) on rare, noisily labeled snow-squall visibility-collapse onsets. There are about 207 ASOS stations and about 45 onsets per winter, and label precision is about 70%. Metric definitions (ROC, PR, reliability, contingency scores) are out of scope.

Every diagnostic below runs on a CPU laptop with 5.8 GB RAM, using out-of-fold (OOF) predictions plus the training frames. Fair-test boundary for all sections: none of these diagnostics may touch the 2025-26 holdout winter, and any label change they suggest needs the dated-notebook, two-version reporting the project rules require.

Citation status: sources marked "verified" were checked by search or fetch in this session. Sources marked **UNVERIFIED** are standard references cited from prior knowledge, with the DOI or URL not re-checked this session; confirm them before citing in a poster or paper.

---

## 1. Stratified verification: per winter, per station, per class or regime, per time of day, per horizon segment, and small per-stratum counts

### Takeaway
Stratify to locate where the gap between models lives, but at about 45 onsets per winter almost every stratum is too small for a stand-alone score. The literature's answer has four parts:
- compare models **paired**, on the same cases;
- resample in **blocks** (whole days or storms), not single rows;
- judge skill against a **stratum-appropriate climatology**;
- **shrink** noisy per-station estimates toward the pooled value.

A pooled score can also show skill that is really just the base rate varying between strata (Simpson's paradox).

### Cited Findings
- Pooling forecasts over locations or dates with different base rates can credit "skill" that comes only from the varying climatology. In a synthetic example, positive Brier skill score and ROC skill score appeared for forecasts that were random draws from two locations' climatologies. The authors call this Simpson's paradox and recommend treating the varying climatology as a predictor, adjusting skill computations accordingly. — [Hamill & Juras 2006, QJRMS 132:2905-2923, doi:10.1256/qj.06.25](https://doi.org/10.1256/qj.06.25) (verified via [NOAA archive copy](https://webarchive.library.unt.edu/web/20090115024627/http:/www.cdc.noaa.gov/people/tom.hamill/skill_overforecast_QJ_v2.pdf) and the search abstract)
- Formal significance testing of competing forecasts is complicated by spatially correlated, non-normal errors. Hamill (1999) compared the paired t test, the Wilcoxon signed-rank test and resampling tests, and found the resampling test most appropriate. Later studies apply it with one verification day as the resampling block. — [Hamill 1999, Weather and Forecasting 14:155-167](https://doi.org/10.1175/1520-0434(1999)014%3C0155:HTFENP%3E2.0.CO;2) (journal page not reached; content confirmed via secondary sources in search, e.g. [Springer TAC 2017 paper citing it](https://link.springer.com/article/10.1007/s00704-017-2077-x); DOI **UNVERIFIED**)
- Generalized block-bootstrap methods for meteorological verification with serially and spatially dependent data are discussed in [arXiv:1606.00263, "Generalised block bootstrap and its use in meteorology"](https://arxiv.org/pdf/1606.00263) (verified to exist in search; details not read).
- Stein / James-Stein shrinkage of many noisy per-unit rates toward a pooled mean lowers total estimation error. The classic demonstration uses batting averages. — Efron & Morris 1975, JASA 70:311-319, doi:10.1080/01621459.1975.10479864 (**UNVERIFIED**)
- "Fuzzy" or neighborhood verification gives credit to forecasts that are close in space or time. It addresses the "double penalty", where a slightly mistimed forecast is charged as both a miss and a false alarm. — Ebert 2008, Meteorological Applications 15:51-64, doi:10.1002/met.25 (**UNVERIFIED**)

### Inferences
**Per winter / per fold.**
- Compute the *paired* per-winter difference in a proper score between the GBM and the neural network: summed log loss or Brier score over rows, or AP difference.
- Report all three to four training/calibration/G2 winters. A model whose advantage flips sign across winters has not shown it is better. That is a sign-test style heuristic; with three to four winters, a formal test has almost no power.
- Use the existing seed-noise run (`results/challengers/compare_s0_seednoise.json`) as the noise floor. A GBM-minus-NN gap smaller than the seed-to-seed spread of the NN is not a finding.

**Resampling unit.**
- Bootstrap **days**, or better **storm episodes** (one day x one region), following Hamill (1999).
- Rows within a day are strongly correlated: the same synoptic system hits many stations, and 3-hour windows overlap. Row-level bootstrap intervals will be far too narrow.

**Per station.**
- Do not compute per-station AP: most stations have 0 to 3 onsets per winter.
- Instead, compute a per-station *paired* score difference, for example the mean log-loss difference between the models over that station's rows. Then shrink it with empirical Bayes:
  - estimate the between-station variance tau^2 from the spread of station differences minus their sampling variances;
  - shrink each station's difference by tau^2 / (tau^2 + s_i^2).
- Stations whose shrunken difference stays far from zero are the real outliers worth inspecting. This is standard James-Stein / empirical-Bayes practice applied here; it is a heuristic in this exact use.
- Per Hamill & Juras, any per-station *skill score* should use the station's own climatological onset rate as its reference, not the network-wide rate.

**Per event class (squall, lake-effect, synoptic) and fast-fall subset.**
- Compare models on each class's positives against the *same* full negative set, so class-specific recall is evaluated at matched false-alarm budgets.
- If the GBM's lead comes almost entirely from lake-effect onsets, the likely cause is that the NN lacks a fetch or lake-temperature interaction (see section 5).

**Per time of day.**
- Bin by local solar hour into about 4 bins. Diurnal boundary-layer instability changes which ingredient dominates.
- A model that is calibrated overall but over-forecasts in the afternoon bins is using instability without the diurnal context.

**Per horizon segment** (0-30, 30-60, 60-120, 120-180 min): see section 6. Stratify GBM-vs-NN differences by segment. The user observes the GBM edge is largest at 180 min.

**Reporting.** For every stratum, report the number of positives and the number of distinct event days next to the score. Strata with fewer than about 10 event days should be shown as descriptive only. That threshold is a heuristic.

### Gaps
- I found no AMS paper giving a specific minimum-event-count rule for per-stratum PR/AP reporting in rare-event weather ML. The "about 10 event days" threshold is a heuristic.
- I did not retrieve a Lagerquist, Gagne or Flora paper on *stratified* verification of storm-scale ML (for example by region or by storm mode) to cite as a direct precedent.

---

## 2. False-alarm analysis: clustering by day or storm, near-miss false alarms, false alarms adjacent in time to real onsets

### Takeaway
Break false alarms (FAs) into three non-exclusive types before trying fixes:
- **clustered** (a few synoptic days produce most FA rows);
- **near-miss** (visibility fell, but not to the threshold);
- **timing or neighbor** (a real onset occurred shortly before or after, or at a nearby station).

Each type points to a different cause: a regime feature, label-threshold noise, or timing tolerance. All three can be computed directly from the OOF frame plus the raw METAR visibility series.

### Cited Findings
- Neighborhood and fuzzy verification explicitly gives partial credit for near-in-time or near-in-space forecasts, to avoid the double penalty. — Ebert 2008, doi:10.1002/met.25 (**UNVERIFIED**)
- Day-level resampling blocks are the established way to account for correlated errors on the same day. — [Hamill 1999 as applied in later studies](https://link.springer.com/article/10.1007/s00704-017-2077-x) (verified via secondary citation)

### Inferences
These are proposed computations, heuristics built from established ideas.

**Alarm set.**
- Fix a common operating point for both models. Use the same alarm *rate*, not the same probability threshold, because the models are calibrated differently (pos_weight 20 shifts the NN's intercept; see section 4).
- FA rows = alarmed rows whose label is 0.

**Clustering.**
1. Assign each FA to a local date and region (for example a Great Lakes / Plains / Northeast region, or a 300 km cluster).
2. Compute:
   - the share of FAs contributed by the top 5% of days;
   - a Lorenz/Gini curve of FAs over days;
   - the number of distinct FA-days per model.
3. If, at matched alarm rate, the NN's extra FAs come from a handful of days with many stations alarming, the NN is reacting to a *synoptic-scale* environment shared across stations rather than a station-specific trigger.
4. Check those days: they are probably high-SSP-ingredient days without banded convection.

**Near-miss.**
1. For each FA, record the minimum visibility in the 0-3 h window (from the METAR series already used for labeling), and the largest 30-min visibility drop.
2. Bin as follows (thresholds in project label units):
   - no drop (vis stays above 5 mi);
   - a moderate drop;
   - a near-threshold drop (just above the collapse threshold, or a fall that missed the rate criterion);
   - "label-near".
3. A model whose FAs are mostly near-misses is detecting the right physics. Its penalty partly comes from the hard threshold.
4. Report the near-miss fraction per model as an interpretive diagnostic. Do **not** relabel near-misses as positives after model results exist; under the frozen-label rule this would be label tuning.

**Timing adjacency.**
1. For each FA, find the time to the nearest true onset at the same station, in either direction.
2. Mark FAs within +/- 1-3 h as "early" or "late".
3. Separately, find onsets at neighboring stations (for example within 50-100 km) inside the window. These are displacement FAs: the squall band passed nearby.
4. Report AP or log loss under a time-tolerant labeling as a *secondary* view, for example by counting an alarm as a hit if an onset occurs within 3 h + 30 min. This follows the fuzzy-verification logic; the primary score stays the frozen label.

**Hazard-specific note.** In a discrete-time hazard setup, rows *after* an onset are normally out of the risk set. Check that FAs are not rows immediately following an onset that should have been censored. If they are, the diagnostic has found a data-pipeline bug, not a model weakness.

### Gaps
- I found no published squall- or visibility-specific taxonomy of false alarms. The three-way breakdown is a heuristic.
- I did not verify a source giving a recommended temporal tolerance window for onset nowcasts.

---

## 3. Model introspection: PDP, ALE and SHAP of the GBM compared with the learned monotone ingredient curves

### Takeaway
Use **ALE** rather than PDP for the GBM, because the ingredients are correlated: RH with wet-bulb, and instability with wind. Plot each ALE curve in log-odds next to the NN's learned ingredient curve in log-hazard. Shape disagreements show where the NN's monotone curve is too flat, saturates too early, or sits in the wrong range. Use **SHAP interaction values** (TreeSHAP) on the GBM to find feature pairs the GBM uses but the NN's additive-in-log-hazard structure cannot represent.

### Cited Findings
- ALE plots avoid the extrapolation problem PDPs have with correlated features, because they average local differences within conditional intervals. — Apley & Zhu 2020, JRSS-B 82(4):1059-1086, doi:10.1111/rssb.12377 (**UNVERIFIED**)
- Atmospheric-science XAI tutorial covering SHAP, SAGE and ALE, with open code and data; focused on Shapley-based methods. — [Flora, Potvin, McGovern & Handler 2024, AIES 3(1), doi:10.1175/AIES-D-23-0018.1](https://doi.org/10.1175/AIES-D-23-0018.1) (verified in search; [NOAA repository](https://repository.library.noaa.gov/view/noaa/56465))
- McGovern et al. demonstrate interpretation methods (permutation importance, partial dependence, saliency, backward optimization and others) on severe-weather ML models to check whether learned relations are physically plausible. — [McGovern et al. 2019, BAMS 100(11):2175-2199, doi:10.1175/BAMS-D-18-0195.1](https://doi.org/10.1175/BAMS-D-18-0195.1) (verified)
- SHAP: additive feature attributions with Shapley-value consistency properties. — Lundberg & Lee 2017, NeurIPS, [arXiv:1705.07874](https://arxiv.org/abs/1705.07874) (**UNVERIFIED** in this session)
- TreeSHAP computes exact Shapley values for trees in polynomial time. **SHAP interaction values** put main effects on the diagonal and pairwise interactions off the diagonal of a per-sample matrix. — [Lundberg et al. 2020, Nature Machine Intelligence 2:56-67, doi:10.1038/s42256-019-0138-9](https://doi.org/10.1038/s42256-019-0138-9) (verified)
- Later work notes that exact higher-order interaction SHAP is computationally hard. — [arXiv:2208.06151](https://arxiv.org/pdf/2208.06151) (verified in search)
- Permutation-based importance and PDP "force extrapolation" with dependent features and can mislead. — Hooker, Mentch & Zhou 2021, Statistics and Computing, doi:10.1007/s11222-021-10057-z (**UNVERIFIED**)
- Book-length reference on PDP, ALE, the H-statistic, SHAP and their pitfalls. — [Molnar, Interpretable Machine Learning](https://christophm.github.io/interpretable-ml-book/) (**UNVERIFIED** edition and URL in this session)

### Inferences
**Comparing like with like.**
- The NN ingredient curve f_k(x_k) is an additive term in the per-segment log-hazard.
- The GBM predicts the cumulative 0-3 h probability. So compare *shapes*: center each curve and scale it to its own range. Do not compare levels.
- Optionally, refit the GBM on the NN's hazard target (one row per segment) so both sit on the same scale.

**What to look for:**
- The ALE curve keeps rising where the NN curve has plateaued. The monotone parameterization may saturate too early (for example a capped sigmoid), or the input normalization may clip the tail.
- A sharp ALE threshold (for example near a wet-bulb of 0 C) that the NN curve smooths away. This points to under-capacity in the ingredient curve.
- ALE is flat where the NN curve is steep. The NN may be using that ingredient as a proxy for a missing interaction or a trigger variable.
- Compare the monotone-constrained GBM's ALE as well. It is "nearly as good", so the constraints themselves are not the main cost. That points the remaining gap at interactions or horizon handling (sections 5 and 6), not at monotonicity.

**Compute budget.**
- ALE on 50k-200k sampled rows is cheap.
- TreeSHAP interaction values cost about O(T * L * D^2) per row. Compute them on a stratified subsample (all positives plus about 20k negatives) to stay within RAM.

### Gaps
- I found no published case comparing learned monotone neural shape functions with GBM ALE curves for a weather hazard. The procedure is a reasoned application, not an established protocol.

---

## 4. Underfitting vs overfitting in the network, and optimization under heavy class weighting (why weighting helps the NN but not the GBM)

### Takeaway
The pattern "no weighting is best for a regularized GBM, but pos_weight 1 badly hurts the NN" fits the literature:
- For a **strong, consistent learner** such as a well-regularized GBM, rebalancing does not improve discrimination and it distorts probabilities.
- For a **neural network trained with early stopping**, the class weight mostly changes *early-training dynamics*. So a large pos_weight effect suggests the unweighted NN is **under-trained or badly initialized** for the rare class, an optimization problem, rather than evidence that weighting is statistically needed.

Learning curves, the early-stopping epoch, a prior-bias initialization and the calibration slope (train vs OOF) separate these explanations.

### Cited Findings
- In logistic-regression simulations, undersampling, oversampling and SMOTE gave poorly calibrated models that strongly overestimated minority-class probability. They did **not** raise the AUC over no correction. Threshold shifting achieved the same sensitivity/specificity trade-off. — [van den Goorbergh, van Smeden, Timmerman & Van Calster 2022, JAMIA 29(9):1525-1534, doi:10.1093/jamia/ocac093](https://doi.org/10.1093/jamia/ocac093) (verified; [PMC9382395](https://pmc.ncbi.nlm.nih.gov/articles/PMC9382395))
- A later preprint extends this to ML models and finds similar overestimation of risk that recalibration did not always fix. — [Carriero et al., arXiv 2404.19494](https://arxiv.org/html/2404.19494v1) (verified in search; preprint)
- On 73 datasets, the best predictions came from a strong, consistent classifier *without* balancing. Balancing helped weak classifiers. Plain random oversampling matched SMOTE variants when balancing was used. — [Elor & Averbuch-Elor 2022, "To SMOTE, or not to SMOTE?", arXiv:2201.08528](https://arxiv.org/abs/2201.08528) (verified)
- Importance weighting affects deep networks early in training. Once the network can separate the training data, the effect *diminishes over successive epochs*. L2 regularization and batch normalization partly restore it; dropout does not. — [Byrd & Lipton 2019, ICML, PMLR 97:872-881](https://proceedings.mlr.press/v97/byrd19a.html) (verified); theory in [Xu & Ye, arXiv:2103.15209](https://arxiv.org/pdf/2103.15209) (verified in search)
- LightGBM's own documentation warns that `is_unbalance` / `scale_pos_weight` "will also result in poor estimates of the individual class probabilities". `min_data_in_leaf` (alias `min_child_samples`, default 20) "can be used to deal with over-fitting". — [LightGBM Parameters docs](https://lightgbm.readthedocs.io/en/latest/Parameters.html) (verified by fetch)
- Calibration hierarchy (mean, weak, moderate, strong). *Weak* calibration means a correct intercept and slope. The authors recommend moderate calibration as the target. — [Van Calster et al. 2016, J Clin Epidemiol 74:167-176, doi:10.1016/j.jclinepi.2015.12.005](https://doi.org/10.1016/j.jclinepi.2015.12.005) (verified in search)
- Calibration slope < 1 on validation data means predictions are too extreme, typical of overfitting; slope > 1 means they are too moderate. — Van Calster et al. 2019, "Calibration: the Achilles heel of predictive analytics", BMC Medicine 17:230, doi:10.1186/s12916-019-1466-7 (**UNVERIFIED** in this session; the slope interpretation is standard in the clinical prediction literature)
- Modern deep networks are often overconfident; temperature scaling is a simple post-hoc fix. — Guo et al. 2017, ICML, [arXiv:1706.04599](https://arxiv.org/abs/1706.04599) (**UNVERIFIED**)
- Initializing the final-layer bias to the class prior, b = -log((1 - pi) / pi), stabilizes early training under extreme imbalance. — Lin et al. 2017 (focal loss), [arXiv:1708.02002](https://arxiv.org/abs/1708.02002) (**UNVERIFIED** in this session)
- With weighted or case-control sampling, the logistic intercept shifts by about log(weight) while slopes are approximately preserved ("prior correction"). — King & Zeng 2001, Political Analysis 9:137-163 (**UNVERIFIED**)
- Deep ensembles improve both accuracy and calibration over single networks. — Lakshminarayanan et al. 2017, [arXiv:1612.01474](https://arxiv.org/abs/1612.01474) (**UNVERIFIED**). Ensembles are one of the six uncertainty-quantification approaches evaluated in [Haynes et al. 2023, AIES, doi:10.1175/AIES-D-22-0061.1](https://doi.org/10.1175/AIES-D-22-0061.1) (verified).

### Inferences
**Why the GBM behaves differently.**
- LightGBM leaf values are Newton steps: sum of gradients over sum of Hessians in each leaf. With `min_child_samples = 1000`, every leaf averages many rows, so rare positives move leaf values without needing up-weighting.
- The *default* GBM (`min_child_samples = 20`, 31 leaves) can build leaves around single noisy positives. With about 70% label precision, that means memorizing label noise. This fits "default LightGBM very poor".
- This mechanism explanation is an inference from the docs and standard gradient-boosting theory.

**Why pos_weight 1 hurts the NN.** Candidate causes, testable in order:
1. *Optimization starvation.* With an onset rate of about 1e-3 or lower per row, an unweighted mini-batch has almost no positive gradient. Early stopping (on validation loss dominated by negatives) may stop before the trigger MLP learns anything positive-specific.
   - **Test:** train pos_weight 1 with prior-bias initialization and 3-5x more epochs, or patience on validation AP instead of loss.
   - If ranking recovers, the weight was a crutch for optimization, consistent with Byrd & Lipton.
2. *Capacity or regularization interaction.* Byrd & Lipton show that L2 changes how weighting persists. If the NN uses weight decay, pos_weight effectively changes the regularization strength relative to the positive-class signal. Re-tune weight decay at pos_weight 1 before concluding.
3. *Genuine benefit.* If, after 1 and 2, pos_weight 20 still ranks better, keep it. Then recalibrate: fit an intercept and slope on 2023-24, or use temperature scaling. Report the calibration slope.

**Under/overfitting checklist** (all from training logs and OOF frames):
- (a) Training vs validation loss curves: report the best epoch, and whether validation loss is still falling at stop.
- (b) Calibration slope and intercept on train vs OOF, fitted by logistic regression of y on logit(p).
  - Train slope about 1 with OOF slope < 1: overfit and overconfident. Regularize, average seeds, or ensemble.
  - Both slopes > 1: underfit or too conservative. Add capacity or train longer.
  - With pos_weight w, expect the intercept to be off by about log w. Judge the *slope*, not the intercept.
- (c) Spread of OOF AP across random seeds; the seed-noise file already exists.
- (d) Gradient-norm share from positives vs negatives per epoch. Cheap to log. A heuristic for spotting starvation.

### Gaps
- I found no paper that tests pos_weight specifically on discrete-time hazard networks for rare events.
- The Byrd & Lipton result concerns overparameterized networks that can separate the training data. Whether it transfers to a small monotone-constrained NN with early stopping is unverified; that is why the tests above are framed as experiments.

---

## 5. Showing that an additive-in-log-hazard structure is too restrictive (missing interactions)

### Takeaway
Three complementary CPU-cheap tests:
1. **Boost on the NN's residuals:** a shallow GBM with the NN's OOF logit as a fixed offset.
2. **Interaction-constrained GBM ablation:** forbid cross-ingredient interactions and see whether the GBM's lead disappears.
3. **Pairwise interaction strength:** Friedman's H-statistic on a subsample, or TreeSHAP interaction values, or FAST pair ranking.

If (1) improves held-out log loss and (2) erases the GBM's lead, the restriction is the problem. The fix is then a small set of explicit pairwise terms, as in GA2M, rather than a bigger black box.

### Cited Findings
- The H-statistic measures the share of a function's variance due to an interaction, from partial dependence functions. Friedman & Popescu also give a null-distribution approach. — Friedman & Popescu 2008, Annals of Applied Statistics 2(3):916-954, doi:10.1214/07-AOAS148 (**UNVERIFIED** DOI in this session)
- GA2M adds a small number of pairwise interaction terms to a GAM while keeping it intelligible. The FAST procedure ranks all pairwise interactions efficiently, close to a ground-truth ranking. — [Lou, Caruana, Gehrke & Hooker 2013, KDD, pp. 623-631, doi:10.1145/2487575.2487579](https://doi.org/10.1145/2487575.2487579) (verified)
- LightGBM `interaction_constraints` "controls which features can appear in the same branch". The `monotone_constraints_method` `basic` "over-constrains the predictions", while `intermediate` and `advanced` are less restrictive. — [LightGBM Parameters docs](https://lightgbm.readthedocs.io/en/latest/Parameters.html) (verified by fetch)
- SHAP interaction values separate main and pairwise effects per sample for tree models. — [Lundberg et al. 2020](https://doi.org/10.1038/s42256-019-0138-9) (verified)

### Inferences
**(1) Residual boosting.**
- Pass the NN's OOF logit as LightGBM `init_score`, which fits on top of a fixed offset. Use depth 2-3, strong regularization and the same CV folds. Train on train folds and score on the validation folds.
- A significant OOF log-loss drop (day-block bootstrap, section 1) means the NN leaves predictable structure behind.
- Read the residual model's gain or SHAP to name the missing structure. Examples:
  - wind x instability (band organization);
  - lake-temperature x wind direction (lake-effect);
  - lead time x HRRR field (horizon).
- Standard stacking/offset practice; using it as a structural diagnostic is a heuristic.

**(2) Interaction-constrained ablation.**
- Refit the tuned GBM with `interaction_constraints` that put each ingredient in its own group, plus the trigger features as one group. This mimics an additive-in-log-odds ingredient structure.
- The GBM's lead vanishes: the lead came from cross-ingredient or ingredient x trigger interactions.
- The lead stays: it came from shape flexibility or horizon handling.
- The monotone-constrained GBM already shows monotonicity costs little. This ablation isolates additivity.

**(3) H-statistic.**
- Pairwise H costs O(n^2) per pair. Use 1-2k sampled rows (oversample positives) and only the top about 10 features by importance.
- Alternatively, average |SHAP interaction| over a stratified sample. That is cheaper for trees and avoids PDP extrapolation.

**Fix if interactions matter.**
- Add 1-3 explicit learned pairwise terms to the log-hazard, as in GA2M, keeping physics interpretability.
- Or let the trigger MLP take the ingredient values as inputs.
- Re-check that monotonicity still holds along ingredient axes.

### Gaps
- I found no meteorological paper applying H-statistics or residual boosting to test an SSP-style multiplicative structure. The approach rests on general ML practice.

---

## 6. Label-noise diagnostics: high-confidence subset, confident learning, and how noise caps achievable AP

### Takeaway
At about 70% label precision, noise caps measured AP and inflates between-winter variance. It can also *reorder* models: a flexible model that fits noise looks good in-sample and worse out of sample, while a model that ignores noise is penalized on "positives" that are not real.

Three diagnostics:
- the ranking of the models on the **fast-fall / high-confidence subset** vs all positives;
- **confident learning** (CL) on OOF probabilities, to list likely mislabeled rows for *diagnostic* radar review;
- a simple **noise ceiling** calculation.

### Cited Findings
- Confident learning estimates the joint distribution of noisy and true labels from out-of-sample predicted probabilities, using per-class thresholds (the average self-confidence per class). It finds label errors by counting and ranking, with conditions for exact error finding, and is released as `cleanlab`. — [Northcutt, Jiang & Chuang 2021, JAIR 70:1373-1411, doi:10.1613/jair.1.12125](https://doi.org/10.1613/jair.1.12125) (verified; [JAIR page](https://jair.org/index.php/jair/article/view/12125))
- Under mutually contaminated / class-conditional label noise, optimizing balanced error and **AUC on corrupted data is equivalent to optimizing them on clean data**, given a rich enough function class. So the *ranking objective* is robust to that kind of noise. — [Menon, van Rooyen, Ong & Williamson 2015, ICML, PMLR 37:125-134](https://proceedings.mlr.press/v37/menon15.html) (verified)

### Inferences
**High-confidence subset test.**
- Score both models on (a) all labeled positives vs all negatives, and (b) fast-fall positives only vs the same negatives.
- If the GBM's lead holds on (a) but shrinks or flips on (b), the GBM is partly matching the *labeling process*, for example fog or METAR artefacts, rather than squalls.
- If the lead holds on (b) too, it is real meteorological skill.
- Fewer positives means wider day-block bootstrap intervals; report them.

**Noise ceiling (back-of-envelope, an inference).**
- Suppose 30% of labeled positives are non-squall events that the features cannot tell apart from negatives. Even a perfect squall detector then ranks those 30% among the negatives.
- Recall against the noisy labels stalls near 0.7 until deep in the ranking, so AP measured on noisy labels has a ceiling of roughly 0.7 or lower.
- Missed real squalls (label false negatives) add apparent false alarms and lower the ceiling further.
- Menon et al. justify comparing models by AUC on noisy labels only when noise is class-conditional. Squall-label noise is probably *instance-dependent* (fog, freezing drizzle, station quirks), so the model ordering is not guaranteed to be preserved. This is a reason to always report the high-confidence-subset comparison next to the full-label one.

**Confident learning in this setting.**
1. Use OOF probabilities only, never in-sample ones.
2. Compute t1 = mean OOF p over labeled positives and t0 = mean (1 - p) over labeled negatives.
3. Flag labeled negatives with p >= t1, and labeled positives with p well below the bulk.
4. Rank by margin. Because of temporal autocorrelation, collapse flags to one per station-episode.
5. Use the list **only** for (a) radar hand checks to estimate label precision per class, and (b) understanding false alarms.
6. Under the project's frozen-label rule, any label change after model outputs needs a dated notebook entry and results under both label versions. Never apply CL to the 2025-26 holdout.
7. Expect CL to over-flag lake-effect and synoptic rows where *both* models are uncertain. Agreement between GBM-based and NN-based CL flags is a stronger signal (heuristic).

### Gaps
- I found no source giving a closed-form AP ceiling under instance-dependent noise at this base rate. The ceiling above is a reasoned approximation.
- I did not find published applications of confident learning to weather-event labels.

---

## 7. Hazard- and survival-specific diagnostics: per-segment hazard calibration and whether later segments are starved

### Takeaway
For a discrete-time hazard model, check calibration **per segment, on the at-risk set**: observed onsets vs the sum of predicted hazards in each of the 0-30, 30-60, 60-120 and 120-180 min segments. Check separately whether the later, wider segments get enough learning signal and capacity. The cumulative 3-hour probability compounds all four segment hazards, so a small bias in segments 3-4 shows up as the 180-min deficit the user sees.

### Cited Findings
- In neural discrete-time survival, the **hazard parameterization performed slightly better** than the PMF parameterization. A **quantile-based discretization grid** (from the event-time distribution) was preferable to an equidistant grid for smaller datasets. — [Kvamme & Borgan 2021, Lifetime Data Analysis 27(4):710-736, doi:10.1007/s10985-021-09532-6](https://doi.org/10.1007/s10985-021-09532-6) (verified; abstract read at [arXiv:1910.06724](https://arxiv.org/abs/1910.06724))
- Distribution calibration ("D-calibration") checks survival-model calibration across the predicted-distribution quantiles. — Haider, Hoehn, Davis & Greiner 2020, JMLR 21(85) (**UNVERIFIED** in this session)

### Inferences
**Per-segment observed/expected (O/E).**
- For each segment k, take the rows still at risk at the segment start (no onset yet in the window). Compute E_k = sum of predicted segment hazards and O_k = onsets observed in segment k.
- Report O_k / E_k with day-block bootstrap intervals. Also report the calibration slope per segment.
- O/E drifting from about 1 in segment 1 to well above 1 in segment 4 means the model under-predicts late-segment hazard, which matches a 180-min ranking deficit.

**Starvation checks** (heuristics):
- (a) Count training onsets per segment. Wider segments hold more onsets per segment but fewer per minute.
- (b) Spread of the trigger output per segment. If the segment-4 output is nearly constant across rows, that head has learned little.
- (c) Share of the total gradient norm from each segment's loss term.
- (d) Per-segment AP and the GBM-minus-NN gap per segment. If the gap is concentrated in segments 3-4, the cause is the horizon parameterization, not the ingredients.

**Likely causes and fixes for late-segment weakness:**
- The trigger MLP sees METAR *trends*. These decorrelate after about 1 h, while later segments depend on HRRR fields valid at the lead time. Fix: feed lead-time-matched HRRR fields to the later segments.
- One shared trigger body with tiny per-segment heads. Fix: per-segment capacity or a lead-time embedding.
- Segment widths chosen for convenience. Kvamme & Borgan's result suggests boundaries set by event-time quantiles, so each segment has similar event counts.
- Any re-segmentation changes the model, so under the project's rules it belongs in the retrospective (non-live) track.

### Gaps
- No weather-specific source on per-segment hazard calibration was found. The O/E construction follows standard survival practice, but I did not retrieve a specific citation for it this session.

---

## 8. Decision table: observed pattern -> likely cause -> fix

### Takeaway
Each row pairs a diagnostic pattern with its most likely explanation and a targeted fix. "Lit" rows rest on cited literature or vendor documentation. "Heuristic" rows are reasoned ML practice not tested in a cited source. Apply fixes to the *retrospective* model track; the frozen live model is not changed mid-season.

### Cited Findings
Sources for each row are cited in sections 1-7. The table only cross-references them.

| # | Observed pattern (diagnostic) | Likely cause | Fix | Basis |
|---|---|---|---|---|
| 1 | GBM beats NN mostly at 120-180 min; NN O/E per segment rises with lead (s.7) | Horizon parameterization: late-segment heads starved, or METAR-trend features decorrelate with lead | Lead-time-matched HRRR inputs for late segments; per-segment capacity or lead embedding; event-quantile segment boundaries | Kvamme & Borgan 2021 (grid, hazard parameterization); rest heuristic |
| 2 | NN calibration slope about 1 on train but < 1 on OOF; seed spread large (s.4) | Overfitting / variance | Stronger weight decay or dropout, early stop on validation AP, average 5-10 seeds (deep ensemble), then temperature or slope recalibration on 2023-24 | Van Calster 2016/2019; Guo 2017; Lakshminarayanan 2017; Haynes 2023 |
| 3 | NN OOF slope > 1 and validation loss still falling at stop | Underfitting / stopped too early | Train longer, raise LR or capacity, prior-bias initialization | Heuristic plus Lin 2017 initialization |
| 4 | pos_weight 1 much worse than 20, but recovers with prior-bias initialization and longer training | Optimization starvation of the rare class, not a statistical need for weighting | Prior-bias init, longer training, patience on validation AP; if weighting is kept, recalibrate (intercept about -log w) | Byrd & Lipton 2019; King & Zeng 2001; van den Goorbergh 2022 |
| 5 | pos_weight 20 still better after row 4 controls | Weighting genuinely reshapes the NN's decision function (early-training effect persists with L2) | Keep the weight; tune weight decay jointly; always post-hoc recalibrate and report the slope | Byrd & Lipton 2019 (L2 interaction) |
| 6 | Default GBM very poor, regularized GBM best | Small leaves memorize noisy rare positives | Large `min_child_samples`, shallow trees, no class weights; tune on day-block CV | LightGBM docs; Elor & Averbuch-Elor 2022 |
| 7 | Residual GBM on the NN offset lowers OOF log loss; interaction-constrained GBM loses its lead (s.5) | Additive-in-log-hazard structure misses interactions | Add 1-3 explicit pairwise terms (GA2M style) chosen by FAST or SHAP-interaction ranking; or feed ingredients into the trigger MLP | Lou et al. 2013; Friedman & Popescu 2008; Lundberg 2020 |
| 8 | Interaction-constrained GBM keeps its lead; ALE curves differ from NN curves (s.3) | Ingredient shape under-capacity: early saturation, clipped normalization, smoothed thresholds | More flexible monotone curves (more knots or units), widen the input range, `intermediate` monotone method for GBM checks | Apley & Zhu 2020; LightGBM docs; heuristic |
| 9 | Most of the NN's extra FAs come from a few days with many stations alarming (s.2) | Model reacts to synoptic-scale environment, lacks a band/trigger discriminator | Regime or day-level features (e.g. regional fraction of stations with high ingredients, organized-band proxies), or a day-level normalization term; verify with day-block bootstrap | Heuristic; Hamill 1999 for the blocking |
| 10 | Large near-miss FA fraction (vis fell but not to threshold) | Hard-threshold label noise; model detects the physics | Do not relabel; report a secondary graded or near-threshold view; consider weak-supervision labels in the retrospective track | Ebert 2008 (fuzzy-verification logic); heuristic |
| 11 | Many FAs within +/- 1-3 h of a real onset, or at neighboring stations | Timing or displacement error (double penalty) | Report a time-tolerant secondary score; add motion or upstream-station features | Ebert 2008; heuristic |
| 12 | Skill (or GBM lead) only on full labels, not on the fast-fall subset | GBM fits label-process artefacts / label noise | Prefer the model that wins on the high-confidence subset; use CL flags for radar hand checks; report both label versions | Northcutt 2021; Menon 2015 (limits) |
| 13 | Skill only on the fast-fall subset, poor on others | Label noise in the non-fast-fall positives, or a genuinely different mechanism (lake-effect / synoptic) | Per-class analysis; class-specific ingredients (e.g. lake-effect terms) | Heuristic |
| 14 | GBM lead flips sign across winters; within seed-noise band | No real difference | Do not claim superiority; report paired per-winter differences with day-block intervals | Hamill 1999; heuristic |
| 15 | A few stations dominate the gap after empirical-Bayes shrinkage | Station-specific siting, sensor or climatology issues | Station climatology as a feature (Hamill & Juras), or a per-station intercept with shrinkage; inspect METAR quality | Hamill & Juras 2006; Efron & Morris 1975 |
| 16 | Pooled skill looks good but per-station skill vs station climatology is near zero | Skill from the varying base rate (Simpson's paradox) | Score against station-specific climatology; include the base rate as a predictor | Hamill & Juras 2006 |
| 17 | Gap concentrated in one time-of-day bin | Missing diurnal context for instability | Add local solar time or a surface heating proxy as a trigger input | Heuristic |

### Inferences
- Run rows 1 and 7-8 first. They separate the three structural explanations for the GBM's 180-min advantage (horizon handling, interactions, shape capacity) using only OOF frames and cheap GBM refits.
- Rows 4-6 explain the class-weighting asymmetry and need only retraining the NN on the training winters.
- Rows 12-13 decide whether the advantage is meteorological or a labeling artefact. Judges are likely to ask this, given the stated 70% label precision.

### Gaps
- None of the decision rows has been validated as a mapping in a published rare-event weather-ML paper. Each rests on the general-ML or verification sources cited.
- I did not locate specific Lagerquist or Gagne papers presenting stratified error analyses of this kind to cite as direct precedent.
- Several standard references are marked **UNVERIFIED** above (Apley & Zhu, Friedman & Popescu, Lundberg & Lee 2017, Efron & Morris, Ebert 2008, Guo 2017, Lin 2017, King & Zeng, Lakshminarayanan, Haider 2020, Van Calster 2019, Hooker 2021, Molnar). Their DOIs should be confirmed before use in the paper or poster.
