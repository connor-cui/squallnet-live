# Calibration and operating (alarm) rules for very rare, season-drifting probability forecasts (SquallNet-Live)

Setting assumed throughout: about 207 stations, base rate about 1e-4 per station-hour, about 45 onsets per winter (18 to 72 across winters), leave-one-winter-out folds, and a frozen live calibrator fitted on two pooled winters. Source status: "verified" means I read the abstract or record at the cited URL during this research. "Metadata only" means the citation details were confirmed but not the body text. Items marked UNVERIFIED come from background knowledge and were not checked against a source in this session.

## 1. Calibration families for rare events, and events needed per parameter

### Takeaway
With about 90 events across two pooled winters, the defensible calibrators have one or two parameters and are monotone. Platt on the log cumulative hazard (cloglog link) is the best-founded choice for a hazard model, because it is the exact grouped-time proportional-hazards link. Beta calibration (three parameters) and isotonic regression are too data-hungry at this event count. Hierarchical shrinkage across winters is most useful for reporting the expected drift for a new winter, not for fitting the live map. Published sample-size work suggests that even a two-parameter recalibration gets a calibration-slope standard error near 0.15 only at roughly 40 to 280 events. Two winters sit at the low end of that range.

### Cited Findings
- **Logistic (Platt) vs beta calibration.** Kull, Silva Filho and Flach (AISTATS 2017, PMLR 54:623-631) argue that logistic calibration "can easily yield probability estimates that are worse than the original scores" when class score distributions are skewed. They propose a beta-distribution family, "as easy as fitting a logistic curve", which beat logistic calibration for Naive Bayes and AdaBoost — [PMLR](https://proceedings.mlr.press/v54/kull17a.html)
- **Beta calibration, journal version.** "Beyond sigmoids" (Electronic Journal of Statistics 11:5052-5080, 2017) extends the beta-calibration result to random forest, logistic regression, SVM and MLP. The R package `betacal` offers "abm", "ab" and "am" parameterizations, so a two-parameter restricted form exists — [Project Euclid](https://projecteuclid.org/euclid.ejs/1513306867); [CRAN betacal](https://cran.r-project.org/web/packages/betacal/refman/betacal.html)
- **Isotonic vs Platt with little data.** Niculescu-Mizil and Caruana (ICML 2005, DOI 10.1145/1102351.1102430) report that isotonic regression "is more prone to overfitting, and thus performs worse than Platt Scaling, when data is scarce" — [mlanthology](https://mlanthology.org/icml/2005/niculescumizil2005icml-predicting). The exact crossover sample size was not retrieved.
- **Temperature scaling.** Guo et al. 2017, "On Calibration of Modern Neural Networks", is the source of the one-parameter method that divides logits by T — [arXiv 1706.04599](https://arxiv.org/abs/1706.04599) (metadata only). UNVERIFIED but standard: temperature scaling has no intercept, so it cannot correct calibration-in-the-large. It is Platt scaling with the intercept fixed at 0.
- **Why the cloglog link fits a hazard model.** Prentice and Gloeckler (1978) showed that a continuous-time proportional-hazards model, observed in intervals, is exactly a binary model with complementary log-log link: P(event in interval j) = 1 − exp(−exp(α_j + β'x)). The β coefficients are the same as the continuous-time PH coefficients — [SAS LOGISTIC documentation](https://support.sas.com/documentation/cdl/en/statug/63962/HTML/default/statug_logistic_sect072.htm); [Rodríguez GLM notes](https://grodri.github.io/glms/notes/c7s6). The 1978 primary text was not retrieved.
- **cloglog and interval length.** Estimates from the cloglog link in a PH framework are "typically less sensitive to the length of the interval" than other links — [arXiv 2610.32376](https://arxiv.org/pdf/2610.32376) (secondary source)
- **Events needed (Riley 2021, binary outcome).** The worked example (event proportion 0.018) needed 9835 participants and 177 events to estimate calibration and discrimination precisely, and the calibration-slope criterion drove that number. The common "100 events and 100 non-events" rule "may not ensure precise performance estimates, particularly for calibration measures" — [Riley et al. 2021, Stat Med (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC8352630)
- **Events for a given precision.** Related work reports that a calibration slope SE < 0.15 needs 40 to 280 events, and a calibration-in-the-large SE < 0.15 needs 50 to 100 events. The range is wide because it depends on the spread of the linear predictor — [Riley et al., Keele repository](https://keele-repository.worktribe.com/OutputFile/516069) (as summarized in search excerpts; full text not read)
- **Random-intercept models across centres.** Random-intercept logistic regression calibrated better than standard logistic regression, including in a new centre, "even when center-specific intercepts were not normally distributed". Marginal predictions for a new centre are obtained by integrating over the random-effect distribution — [PMC4525751](https://pmc.ncbi.nlm.nih.gov/articles/PMC4525751); [PMC7383814](https://pmc.ncbi.nlm.nih.gov/articles/PMC7383814)
- **Calibration plots with prediction intervals for a new cluster.** Clustered and mixed-model calibration methods (CG-C, 2MA-C, MIX-C) give calibration curves with prediction intervals for a hypothetical new cluster — [Research Synthesis Methods 2025](https://www.cambridge.org/core/journals/research-synthesis-methods/article/clustered-flexible-calibration-plots-for-binary-outcomes-using-random-effects-modeling/FE857DCCAD4A37B60EF819F26B2F9411)

### Inferences
- **What the cloglog fix does.** For a hazard model, p = 1 − exp(−H). Platt on log H fits log H' = a + b·log H, so H' = e^a·H^b: a power-law rescaling of the cumulative hazard. With b > 0 it is strictly monotone, which is why AP was unchanged.
  - For p ≪ 1, log H ≈ log p ≈ logit p, so logit-Platt and cloglog-Platt nearly coincide over almost all station-hours. They differ only for the top forecasts (p of roughly 0.05 and up), which is exactly where the 3x overconfidence was.
  - So the BSS gain (−0.011 → +0.017) probably rests on a small number of top-ranked forecast hours. It should be checked with a bootstrap resampled by event-day before it is treated as a firm result.
- **Why beta calibration lowered AP.** AP depends only on rank. A strictly increasing map cannot change AP, apart from ties. A drop in AP under beta calibration therefore means the fitted map was non-monotone over part of the score range, or flattened it and created ties.
  - Kull et al. constrain the parameters to keep the map monotone. UNVERIFIED: my recollection is that the betacal fit refits with a coefficient set to 0 when it goes negative, so check the code path actually used.
  - Either way, an AP drop is a good diagnostic for an over-flexible map on about 90 events.
- **Pooled AP below every single winter's AP.** This is consistent with between-winter offsets in score level (calibration-in-the-large drift), but it is not proof, because AP also scales with prevalence and the winters' base rates differ.
  - A clean check on the development winters only: fit a per-winter intercept shift on the cloglog scale and recompute pooled AP. If pooled AP rises into the range of the per-winter values, the cause is score-level drift.
  - Never do this on the 2025-26 holdout.
- **Effective sample size is smaller than the onset count.** The 45 onsets per winter are probably concentrated in far fewer synoptic events, because one squall line produces onsets at many stations within hours. Events-per-parameter budgets should use effective events (event-days or squall episodes), which may be 10 to 25 per winter. That number is not computed here; it is a gap to measure.

Per-method assessment:

| Method | Evidence | Expected gain | Cost | Risk | Verdict |
|---|---|---|---|---|---|
| Platt on cloglog (2 params) | Prentice-Gloeckler equivalence; the project's own fold result | Already realized | Trivial | Slope estimated from about 90 events, SE roughly 0.1-0.2 (inference from Riley) | **Keep as the live calibrator** |
| Platt on logit (2 params) | Niculescu-Mizil & Caruana | None over cloglog here | Trivial | Wrong tail shape for a hazard model | Baseline only |
| Beta calibration (3 params) | Kull 2017 | Little in log loss | Low | Non-monotone or bent map; lowered AP | **Reject for live**; restricted "am"/"ab" forms could be a robustness row |
| Temperature scaling (1 param) | Guo 2017 | None | Trivial | No intercept, so cannot fix base-rate drift | Reject |
| Isotonic / PAV | Niculescu-Mizil & Caruana | Negative at this n | Low | Step function with about as many steps as events; overfits; creates ties that lower AP | **Use only for diagnostics** (CORP reliability), never as the calibrator |
| Hierarchical (random-effects) calibration across winters or regions | Random-intercept literature above | Honest predictive interval for a new winter's O/E; mild shrinkage | Moderate (PyMC or statsmodels mixed GLM on CPU is fine) | Between-winter variance τ is barely identifiable from 4-5 winters; result depends on the prior | **Use for reporting expected drift**; fit the live map by complete pooling |
| Multi-winter pooling (complete pooling) | Standard | Stabilizes the slope | None | Hides between-winter variance unless that variance is reported separately | Keep, and report the per-winter spread alongside |

### Gaps
- I did not find a rare-event weather-forecasting paper that compares logit vs cloglog recalibration directly. The cloglog argument rests on survival-analysis theory plus the project's own result.
- The exact sample-size crossover for isotonic vs Platt (Niculescu-Mizil & Caruana) was not retrieved.
- Riley's formulas assume independent observations. No source found adjusts events-per-parameter for spatially and temporally clustered events like squall lines.
- No source found on hierarchical shrinkage of calibration parameters across seasons specifically (as opposed to clinical centres).
- UNVERIFIED: Gelman (2006, Bayesian Analysis, DOI 10.1214/06-BA117A) on priors for group-level variance with few groups. This is relevant if a hierarchical model with about 5 winters is attempted; the paper was not checked.

## 2. Handling seasonal drift in the base rate: online intercept updating, prior-shift EM, and what can be pre-registered

### Takeaway
Intercept-only recalibration is the update the literature recommends when the outcome rate changes, and it is the least data-hungry. It is the only online method worth putting in a pre-registered shadow model. It must stay out of the frozen live model, whose calibrator cannot change. Saerens-style prior-shift EM assumes pure label shift and a well-calibrated classifier. For squalls, drift is more likely covariate shift (more or fewer favorable environments), which the model inputs already see. EM would therefore risk double-counting, and with about 1e-4 prevalence its prior estimate is dominated by the uncalibrated bulk of tiny probabilities. It is not recommended beyond a diagnostic.

### Cited Findings
- **Davis et al. (Lasko co-author).** A testing procedure chooses among intercept correction, linear logistic recalibration, flexible recalibration and refitting. In simulations it recommended "no update" when there was no shift, "no update or modest recalibration" under case-mix shift, intercept correction under changing outcome rates, and refitting under changed predictor-outcome relationships. Principle: pick the simplest update that maximizes performance — [PMC6460710](https://pmc.ncbi.nlm.nih.gov/articles/PMC6460710) (abstract and excerpts only)
- **Dynamic vs one-time updating.** Dynamic updating beat one-time discrete updating in simulation. Intercept recalibration was effective with "smaller sample size and changing baseline hazard". Recalibration strategies were "least sensitive to the update interval and sliding window length" — [Comparison of dynamic updating strategies, PMC8647501](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8647501/); [Diagn Progn Res 2020](https://link.springer.com/article/10.1186/s41512-020-00090-3)
- **Calibration drift.** Calibration drift is the agreement between observed and predicted event rates getting worse over time — [Diagn Progn Res commentary](https://dx.doi.org/10.1186/s41512-020-00090-3)
- **Saerens, Latinne & Decaestecker 2002** (Neural Computation 14(1):21-41, DOI 10.1162/089976602753284446). An EM procedure re-weights posteriors to new class priors without refitting, estimates the new priors when unknown, and maximizes the likelihood of the new data — [Crossref](https://api.crossref.org/works/10.1162%2F089976602753284446); [author PDF](https://dipot.ulb.ac.be/dspace/bitstream/2013/68391/1/Decaestecker_NeuralComp02.pdf)
- **Esuli, Molinari & Sebastiani** (ACM TOIS 39(2), DOI 10.1145/3433164). SLD improves posterior and prior estimates "only when the number of classes is very small and the classifier is calibrated". With uncalibrated classifiers it often fails to converge, and "its impact on the quality of the estimates becomes negative" — [CNR postprint](https://iris.cnr.it/retrieve/7ff467d4-8025-49c0-8ca8-2821579fdf71/Esuli_Molinari_Sebastiani_ACM%20TOIS-2022-postprint.pdf); [Zenodo](https://zenodo.org/record/4468009)

### Inferences
- **Precision of a live intercept estimate.** Treat observed onsets as roughly Poisson given the forecasts. The standard error of log(O/E) after k observed events is about 1/√k: about 0.45 at 5 events, 0.32 at 10, 0.2 at 25, 0.15 at 45.
  - The between-winter spread in counts (18 to 72) is about ±0.7 in log terms around the geometric mean. An online intercept could separate a gross drift (a factor of 2 or more) from noise only after about 15 to 25 events, roughly mid-season.
  - Clustering of onsets into episodes inflates the true SE above these numbers.
  - Conclusion: online intercept updating can help in the second half of an extreme winter. In a typical winter its expected gain is small.
- **A pre-registrable shadow rule.** Shadow model = frozen live model + frozen online intercept rule:
  - a_t = a_0 + log((O_t + κ·E_0)/(E_t + κ·E_0)), where O_t and E_t are exponentially weighted (fixed half-life, for example 30 days) observed and expected onset counts, and κ is a fixed pseudo-count prior pulling toward the frozen intercept (for example κ·E_0 = 10 expected events);
  - slope b fixed at the frozen value;
  - update only from observations already verified at forecast time (prequential: no look-ahead).
  - Every constant is hashed before the season. Because the rule is fixed in advance and uses only past outcomes, scoring it is a fair test of a frozen algorithm, separate from the frozen live model.
  - Risks: verification lag (onset labels need ASOS data, possibly hours to a day late), label noise in early-season events, and an apparent "drift" that is really a station-outage artifact. Freeze rules for those too.
- **Prior-shift EM (SLD).** The label-shift assumption (p(x | onset) unchanged, only P(onset) changes) is physically doubtful. A snowier or less snowy winter changes the input environments themselves, and the model already conditions on those inputs.
  - Applying SLD on top would partly double-correct.
  - At prevalence 1e-4 over about 1e6 station-hours, the EM prior estimate is the mean of posteriors, so it is controlled by miscalibration in the bulk of tiny probabilities, which is exactly the region with least calibration evidence.
  - Esuli et al.'s finding (gains only with calibrated classifiers) makes this worse.
  - Verdict: do not deploy. At most, report the SLD-estimated prior vs the observed rate on development winters as a curiosity.
- **What is pre-registrable.**
  - Yes: a fixed online intercept rule with fixed constants; a fixed CUSUM or alarm rule for calibration drift (monitoring only); a fixed SLD procedure (not recommended).
  - No: any rule with a tuning choice made after seeing live-season data, or switching between rules mid-season.

| Method | Evidence | Expected gain | Cost | Risk | Verdict |
|---|---|---|---|---|---|
| Frozen live calibrator (two pooled winters) | Fair-test requirement | Baseline | None | Exposed to a drifting winter | **Required as is** |
| EW online intercept update (shadow) | Davis; Tanner/Schnellinger simulations | Small typically; real in extreme winters after ~20 events | Low | Lag, clustering, noise chasing; must be fully pre-specified | **Pre-register as a shadow model** |
| Online slope + intercept update | Same literature: more parameters need more data | Negative at 45 events | Low | Overfits | Reject |
| SLD prior-shift EM | Saerens 2002; Esuli 2020 | Doubtful | Low | Wrong shift assumption; bulk-calibration dependence; non-convergence | Reject (diagnostic only) |

### Gaps
- I found no weather or nowcasting paper that applies online intercept updating to a rare-event probability product under a pre-registered frozen-algorithm design. The supporting evidence is from clinical prediction-model updating, mostly simulations.
- UNVERIFIED: weather-side analogues include updateable MOS and Kalman-filter bias correction (NWS MDL), and Dawid's prequential principle (JRSS A 1984, DOI 10.2307/2981683) for scoring forecasts that use only past data. None was checked in this session.
- The verification lag of SquallNet's onset labels (how soon an onset is known in the live pipeline) determines the update cadence. That is a project-specific gap.

## 3. Operating (alarm) rules: fixed alarm rate or frequency bias, cost-loss and REV, decision curves, the CSI-optimal threshold, and operational practice

### Takeaway
For calibrated probabilities, the CSI-maximizing threshold equals CSI*/(1 + CSI*), where CSI* is the best attainable CSI. That number depends on how skillful the winter turns out to be, which explains why the max-CSI threshold moved 13.6x between winters. A frequency-bias rule transfers better because it targets alarm volume, not attainable skill.

Recommended reporting:
- Pre-register one fixed probability threshold, chosen on the calibration winters to give a frequency bias of about 3, and report its realized bias, POD, FAR, CSI and SEDI in the live season.
- Also report the full relative-economic-value or decision curve over a cost/loss range, so no single operating point carries the result.

ProbSevere's developers likewise found that the optimal threshold varies by region.

### Cited Findings
- **F1-optimal threshold.** Lipton, Elkan & Narayanaswamy (ECML PKDD 2014): "if the classifier outputs are well-calibrated conditional probabilities, then the optimal threshold is half the optimal F1 score". For an uninformative classifier, the F1-optimal strategy labels everything positive — [arXiv 1402.1892](https://arxiv.org/abs/1402.1892); [Springer](https://link.springer.com/chapter/10.1007/978-3-662-44851-9_15)
- **Cost-loss and relative economic value.** Richardson (2000), "Skill and relative economic value of the ECMWF ensemble prediction system", QJRMS 126:649-668, DOI 10.1002/qj.49712656313. It assesses EPS value relative to a perfect forecast across users and finds probability forecasts give more benefit than a deterministic forecast from the same model — [ECMWF elibrary](https://www.ecmwf.int/en/elibrary/76153-skill-and-relative-economic-value-ecmwf-ensemble-prediction-system)
- **Decision curve analysis.** Vickers & Elkin (2006), Medical Decision Making 26(6):565-574, DOI 10.1177/0272989X06295361. It plots net benefit against threshold probability and identifies "the range of threshold probabilities in which a model was of value, the magnitude of benefit, and which of several models was optimal". It needs only the test dataset — [PubMed](https://pubmed.ncbi.nlm.nih.gov/17099194/); [PMC2577036](https://pmc.ncbi.nlm.nih.gov/articles/PMC2577036)
- **ProbSevere v2.0.** Cintineo et al. 2020, Weather and Forecasting, DOI 10.1175/WAF-D-19-0242.1: v2 is more skillful than v1 for each hazard, with higher CSI, and "the optimal probability threshold varies by region of the United States" — [NOAA repository](https://repository.library.noaa.gov/view/noaa/43217). The calibration method and the threshold values were not extracted: the PDF text could not be parsed in this session. ProbSevere v2 is no longer supported (replaced by v3) — [CIMSS](https://cimss.ssec.wisc.edu/severe_conv/probsev.html)
- **SEDI.** Ferro & Stephenson (2011), Weather and Forecasting: traditional binary measures "degenerate to trivial values as events become rarer". The extremal dependence index (EDI) and symmetric EDI (SEDI) are non-degenerating measures for deterministic forecasts of rare binary events — [Exeter ORE](https://ore.exeter.ac.uk/repository/handle/10871/8521?show=full)
- **NWS warning verification.** NWS verification defines POD as the fraction of events warned and FAR as the fraction of warnings that did not verify. The national winter-storm POD goal is ≥ 0.90, with no national FAR goal — [NOAA tech memo](https://repository.library.noaa.gov/view/noaa/7175/noaa_7175_DS1.pdf); [NWS MPX grade summary](https://www.weather.gov/mpx/18Nov2016grade)
- **Snow Squall Warning verification.** IEM Cow added Snow Squall Warning verification in November 2023. Warnings before October 2023 cannot verify, because local storm reports became usable for this only from 1 October 2023. It is an unofficial tool — [IEM Cow](https://mesonet2.agron.iastate.edu/cow)

### Inferences
- **CSI-optimal threshold derivation.** CSI = F1/(2 − F1) is monotone in F1, so the two share the optimum. With F1* = 2·CSI*/(1 + CSI*), Lipton's result gives t*_CSI = F1*/2 = CSI*/(1 + CSI*).
  - Example: if the best CSI is 0.05 in a weak winter and 0.20 in a strong one, the calibrated optimal threshold moves from 0.048 to 0.167, a factor of 3.5 from skill alone.
  - Calibration-in-the-large drift and sampling noise in max-CSI with 18 to 72 events add more.
  - So a 13.6x spread is expected, not a bug, and it argues against max-CSI as a frozen operating rule.
  - The result holds only for calibrated probabilities. On raw scores the threshold is not interpretable.
- **Frequency-bias rule, ex ante vs ex post.** Bias = alarms/events can only be measured after the fact. The pre-registrable version is a fixed probability threshold t_FB3, set so the calibration winters had bias ≈ 3, then frozen. Its realized live bias will drift with the live winter's base rate (more events → lower bias).
  - Alternative: a fixed alarm quota as a score quantile, for example the top 3 × E[events] station-hours. That is invariant to monotone recalibration but over-alarms in a quiet winter.
  - Recommend reporting the fixed-threshold version as primary and the quantile version as a sensitivity row, both pre-registered.
- **Cost-loss link.** For a calibrated forecast, a user with cost/loss ratio C/L should act when p > C/L (UNVERIFIED as stated here, but it is the standard cost-loss result in Richardson 2000 and Wilks).
  - A fixed threshold t therefore serves users with C/L ≈ t.
  - Net benefit at threshold t (Vickers) = TP/N − (FP/N)·t/(1 − t). This is a rescaled economic-value calculation for a user with C/L = t (inference: same algebra, different normalization).
  - Plotting REV or net benefit over a C/L range (for example 0.01 to 0.5) shows value without committing to one threshold, which suits seasons where any single point's CSI is noisy.
- **Where REV peaks.** UNVERIFIED: Richardson (2000) shows that the maximum REV of a forecast system occurs for users whose C/L equals the climatological event frequency. Here that is about 1e-4 per hour, or perhaps about 1e-3 per 3 h window per station. Users needing alarms are at much higher C/L, where value is lower, so report the curve over the relevant range.
- **Choosing and reporting an operating point with few events.**
  1. Fix the rule (threshold t_FB3) before the season.
  2. Report POD, FAR, CSI, frequency bias and SEDI with block-bootstrap intervals resampled by event-day or episode.
  3. Report the REV or decision curve as the threshold-free result.
  4. For the NWS Snow Squall Warning comparison, the project's matched-false-alarm-rate rule is the right design. Note that warning verification data are only usable from October 2023 (IEM), so only the 2023-24 and later winters can be compared.
- **SEDI across winters.** SEDI is less sensitive to base rate than CSI, so it is the better summary for comparing thresholds across winters with 18 vs 72 events. CSI should still be reported, because operational users know it.

| Rule | Evidence | Expected gain | Cost | Risk | Verdict |
|---|---|---|---|---|---|
| Max-CSI threshold from calibration winters | Lipton 2014 relation | Optimal only in-sample | None | 13.6x instability; depends on attainable skill | Report as in-sample reference only |
| Fixed probability threshold from FB≈3 | Project transfer result | Stable alarm volume | None | Realized bias drifts with base rate | **Primary pre-registered rule** |
| Fixed alarm quota (score quantile) | Invariant to monotone calibration | Robust to calibration drift | None | Ignores base-rate drift; over-alarms in quiet winters | Sensitivity row |
| Cost-loss / REV curve | Richardson 2000 | Threshold-free value statement | Low | Users' C/L unknown | **Report alongside** |
| Decision curve (net benefit) | Vickers & Elkin 2006 | Same as REV, familiar in medicine | Low | Redundant with REV | Optional; pick one of REV or DCA |

### Gaps
- ProbSevere's calibration method and its regional threshold values were not extracted (the PDF could not be parsed). UNVERIFIED: my recollection is that ProbSevere v1 and v2 use naive Bayes classifiers with CSI-based threshold evaluation.
- No published study of NWS Snow Squall Warning POD or FAR was found. IEM Cow is unofficial.
- How SPC or WPC choose probabilistic contour thresholds was not researched in this session.
- No source found that derives the variance of a max-CSI threshold estimate as a function of the event count.

## 4. Proper scoring for evaluation and monitoring calibration drift during the live season

### Takeaway
Report both the log score and the Brier score as skill against a climatological reference, with bootstrap intervals resampled by event-day. The Brier score is the second-order approximation of the log score, but at a 1e-4 base rate the two weigh errors very differently: the log score punishes confident misses and depends on the low-probability floor, while the Brier score is almost blind to the bulk. Use the CORP (isotonic or PAV) decomposition into miscalibration, discrimination and uncertainty, plus a running observed/expected ratio with Poisson intervals, to monitor calibration drift in the live season without touching the frozen model.

### Cited Findings
- **Benedetti (2010)**, "Scoring Rules for Forecast Verification", Monthly Weather Review 138(1):203-211, DOI 10.1175/2009MWR2945.1. Starting from additivity, locality and strict propriety, it identifies the log score as the measure that meets them all, and shows the Brier score is equivalent to the log score's second-order approximation for single events — [record](https://bvbvf1.bib-bvb.de/vufind/PrimoRecord/cdi_proquest_miscellaneous_36416698) (abstract only)
- **Dimitriadis, Gneiting & Jordan (2021)**, "Stable reliability diagrams for probabilistic classifiers", PNAS 118(8):e2016191118, DOI 10.1073/pnas.2016191118. CORP uses the pool-adjacent-violators algorithm to give optimally binned, reproducible reliability diagrams and a score decomposition. It is implemented in the R package `reliabilitydiag` — [PMC7923594](https://pmc.ncbi.nlm.nih.gov/articles/PMC7923594); [CRAN](https://cran.r-project.org/web/packages/reliabilitydiag/index.html)
- **Bradley, Schwartz & Hashino (2008)**, Weather and Forecasting 23(5):992-1006. The Brier skill score with a climatological reference "is a biased estimator", and the quality of the estimate depends on "both the sample size and the occurrence frequency of the forecast event". The Brier score itself is unbiased and has an exact sampling variance — [Univ. Iowa record](https://iro.uiowa.edu/esploro/outputs/journalArticle/Sampling-Uncertainty-and-Confidence-Intervals-for/9983991990102771)
- **Small samples.** A companion paper notes that sampling variability of verification measures is "inherently large" for rare events and for samples of a few hundred pairs or fewer — [Univ. Iowa record](https://iro.uiowa.edu/esploro/outputs/journalArticle/Distributions-oriented-verification-of-probability-forecasts-for/9983992072002771)
- **Serial dependence.** "Sampling distributions of the Brier score and Brier skill score under serial dependence" (QJRMS, DOI 10.1002/qj.709) addresses autocorrelated verification samples — [record](https://next.sciencegate.app/document/10.1002/qj.709) (title only)
- **Low-probability environments.** Proper scoring rules for binary events in a low-probability environment (earthquake forecasting) — [arXiv 2105.12065](https://arxiv.org/pdf/2105.12065) (title only; not read)
- **Gneiting & Raftery (2007)**, "Strictly proper scoring rules, prediction, and estimation", JASA 102(477):359-378, DOI 10.1198/016214506000001437 — UNVERIFIED in this session (citation from background knowledge)

### Inferences
- **Brier at a 1e-4 base rate.** Climatological Brier ≈ s(1 − s) ≈ 1e-4. Almost all of the score comes from roughly 45 event hours and the few hundred highest-probability non-event hours, so the BSS values of −0.011 and +0.017 are differences of a few event-hours.
  - Bradley et al. show that BSS is biased and its sampling error grows as events get rarer. A BSS of +0.017 needs a bootstrap interval resampled by event-day or episode, not by station-hour, before it is called a fix.
- **Log score at a 1e-4 base rate.**
  - A single event forecast at p = 1e-6 costs about 13.8 nats, versus about 9.2 nats at climatology. The log score therefore depends heavily on the probability floor and on how badly the model handles its rare "surprise" onsets.
  - That is the right incentive for a hazard forecast, but it makes the score fragile to a few events.
  - Pre-register a minimum probability floor (for example 1e-6) and report the score with and without the worst 1 to 2 events as a sensitivity check.
- **Live-season monitoring that does not touch the model.**
  1. Running O/E (sum of onsets / sum of forecast probabilities) with Poisson 90% intervals, updated weekly. This tracks calibration-in-the-large directly.
  2. A pre-registered CUSUM or alarm on log(O/E). It flags drift for the write-up; it never changes the model.
  3. A CORP reliability diagram and the MCB/DSC/UNC split at season end. MCB isolates calibration loss from discrimination loss, which separates "the winter drifted" from "the model ranked badly".
  4. The same diagnostics for the shadow model (online intercept), so the two can be compared.

| Tool | Evidence | Gain | Cost | Risk | Verdict |
|---|---|---|---|---|---|
| Log score skill | Benedetti 2010 | Most sensitive proper score; rewards correct tails | Trivial | Fragile to a few events; needs a floor | **Primary, with floor and sensitivity** |
| Brier skill | Bradley 2008 | Familiar; bounded | Trivial | Biased; insensitive to the bulk | **Co-primary** |
| CORP reliability + decomposition | Dimitriadis 2021 | Stable reliability diagram; MCB vs DSC | Low (`reliabilitydiag` in R, or PAV in sklearn) | PAV with few events is still noisy at the top bins | **Use at season end and on folds** |
| Running O/E + CUSUM | Standard (inference) | Early drift signal | Trivial | Must not feed back into the frozen model | **Use for monitoring** |
| AP / PR-AUC | Rank-based | Discrimination only | Trivial | Prevalence-dependent; pooled AP mixes winters | Report per winter, not only pooled |

### Gaps
- I did not verify whether CORP's decomposition is implemented for the log score in `reliabilitydiag`, or only for the Brier score. The paper presents a general proper-score framework, but this was not confirmed.
- No source found giving block-bootstrap guidance specific to spatially clustered station-hour verification.

## 5. Limits of each method with about 45 events per season

### Takeaway
At about 45 onsets per winter, and fewer effective independent episodes, only one or two calibration parameters can be estimated with useful precision. Calibration-in-the-large for a single winter is known only to about ±15 to 20% on a log scale even at season end. Any single-threshold contingency score (CSI, POD, FAR) has wide sampling intervals. The defensible design is a small, monotone, fully pre-registered pipeline: a frozen two-parameter cloglog Platt map, a frozen FB≈3 threshold, threshold-free value curves, proper scores with block-bootstrap intervals, and a separately scored, pre-registered online intercept shadow model.

### Cited Findings
- **Calibration precision vs event count.** Calibration-slope SE < 0.15 needs about 40 to 280 events; calibration-in-the-large SE < 0.15 needs about 50 to 100 events — [Riley et al., Keele repository](https://keele-repository.worktribe.com/OutputFile/516069)
- **Rules of thumb.** "100 events and 100 non-events" may not give precise calibration estimates — [Riley et al. 2021 (PMC8352630)](https://pmc.ncbi.nlm.nih.gov/articles/PMC8352630)
- **Isotonic with scarce data.** Isotonic regression overfits and underperforms Platt when data are scarce — [Niculescu-Mizil & Caruana 2005](https://mlanthology.org/icml/2005/niculescumizil2005icml-predicting)
- **Rare-event sampling variability.** BSS estimation quality depends on sample size and event frequency, and sampling variability is inherently large for rare events — [Bradley et al. 2008](https://iro.uiowa.edu/esploro/outputs/journalArticle/Sampling-Uncertainty-and-Confidence-Intervals-for/9983991990102771)
- **Binary measures degenerate.** Traditional binary measures degenerate as events become rarer — [Ferro & Stephenson 2011](https://ore.exeter.ac.uk/repository/handle/10871/8521?show=full)
- **SLD needs calibration.** SLD prior adjustment helps only for calibrated classifiers with few classes — [Esuli et al.](https://iris.cnr.it/retrieve/7ff467d4-8025-49c0-8ca8-2821579fdf71/Esuli_Molinari_Sebastiani_ACM%20TOIS-2022-postprint.pdf)
- **Intercept-only updating.** Intercept recalibration is the method that works with small samples and a changing baseline hazard — [PMC8647501](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8647501/)

### Inferences
- **Two-winter live calibrator.** About 90 onsets (somewhere in roughly 40 to 140 depending on which winters) puts the cloglog slope at the low end of Riley's precision range.
  - Report the slope and intercept with bootstrap intervals, and the leave-one-winter-out spread of the fitted (a, b), so judges can see the calibration uncertainty the live season inherits.
- **Per-winter calibration-in-the-large.** With 18 to 72 events, the 1/√k rule gives SE(log O/E) of about 0.12 to 0.24. Part of the "drift" between winters is sampling noise.
  - Inference: compare the observed between-winter variance of log(O/E) with the Poisson-expected variance. Only the excess is real drift, and this is the quantity a hierarchical model's τ estimates.
- **Thresholds.** With about 45 events, the CSI at one threshold has a binomial-type SE of roughly 0.03 to 0.05 for CSI near 0.1 to 0.2 (inference, not sourced).
  - Differences between operating rules smaller than about 0.05 CSI within one season are therefore not distinguishable. That is another reason to pre-register one rule and add threshold-free curves.
- **What not to claim.**
  - Don't claim a calibration method "wins" on log loss differences that fall inside the event-day bootstrap interval.
  - Don't present a single season's max-CSI threshold as a property of the model.
  - Don't present pooled-winter AP as a single-winter skill number.
- **Ranked priorities for the frozen live season (inference).**
  1. Keep the cloglog Platt calibrator (two parameters, pooled two winters) and the FB≈3 fixed threshold, both hashed.
  2. Pre-register the shadow online-intercept model with fixed constants.
  3. Pre-register the monitoring set: O/E, CUSUM, CORP at season end, and log and Brier skill with event-day bootstrap.
  4. Report REV curves.
  5. Optionally, on development winters only, fit a random-intercept calibration across winters to quantify expected drift (τ) for the write-up.

### Gaps
- The number of effective independent episodes per winter (as opposed to onsets) is the key unknown for every sample-size statement here. It must be measured from the project's catalog (development winters only).
- No source was found on the sampling distribution of CSI or SEDI for about 45 events with spatial clustering. The SE figures above are rough inferences.
- How the project's 2023-24 and 2024-25 winters compare with the long-run squall climatology (are they typical or extreme?) was not researched. It affects how representative the two-winter pooled calibrator is.
