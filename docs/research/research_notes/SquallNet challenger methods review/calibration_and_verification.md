# Calibration, thresholding and verification for very rare event probability forecasts (SquallNet-Live)

*Source status legend. "Verified" = the paper's existence and the specific claim were confirmed by a search or fetch in this session (2026-12-02). "UNVERIFIED" = cited from prior knowledge. The reference is real to the best of my knowledge, but the DOI or the specific detail was not re-checked this session. Check these before quoting them in a poster or paper. Several full texts (Boyd 2013, Cintineo 2020, NWSI 10-1601) could not be read (paywall redirect or PDF text not extractable), so details from them are marked UNVERIFIED.*

## 1. Calibration with tiny positive counts (Platt, beta, isotonic, temperature, Bayesian/shrinkage; consistency across horizons; reliability diagrams)

### Takeaway
With about 45 events per winter, only calibration maps with 1-2 parameters are stable. Use Platt (logistic) recalibration on the model's logit. Fit it with a Newton/IRLS solver or a tight tolerance, optionally with a weakly informative prior that pulls the slope toward 1. Isotonic regression is a good diagnostic (CORP reliability diagrams) but a poor calibration map here. Beta calibration reduces to nearly the same thing as Platt when all scores are near 0. Temperature scaling lacks the intercept needed for base-rate shifts. Horizons should be calibrated jointly so that P(onset within 30 min) ≤ P(within 60) ≤ P(within 120) ≤ P(within 180).

### Cited Findings
- **Beta calibration (verified).** Kull, Silva Filho & Flach (2017) argue that the logistic family "does not include the identity function, so logistic calibration can easily uncalibrate a perfectly calibrated classifier". Beta calibration uses the 3-parameter map logit(p') = a·ln s − b·ln(1−s) + c. The authors say it is as easy to fit as a logistic curve and learns a near-identity map when the classifier is already calibrated. The journal version ("Beyond sigmoids", Electronic Journal of Statistics 2017) reports gains across Naive Bayes, AdaBoost, random forest, logistic regression, SVM and MLP. — [Kull et al. 2017, PMLR 54](https://proceedings.mlr.press/v54/kull17a.html); [Beyond sigmoids, EJS](https://projecteuclid.org/euclid.ejs/1513306867)
- **Survey (verified to exist).** A 2021 survey by Silva Filho et al. covers logistic (Platt), binning/isotonic, beta and Bayesian calibration methods. — [arXiv 2112.10327](https://www.arxiv.org/pdf/2112.10327)
- **CORP reliability diagrams (verified).** Dimitriadis, Gneiting & Jordan (2021, PNAS 118(8) e2016191118) show that classical binned reliability diagrams are unstable and depend on ad hoc bin choices. CORP uses isotonic regression (pool-adjacent-violators). It gives consistent, "optimally binned" and reproducible diagrams with no tuning parameters. It supports resampling or asymptotic uncertainty bands, a numerical miscalibration measure (MCB) and a CORP Brier score decomposition (MCB − DSC + UNC). The R package `reliabilitydiag` implements it. — [PNAS / PMC7923594](https://pmc.ncbi.nlm.nih.gov/articles/PMC7923594); [CRAN reliabilitydiag](https://cran.r-project.org/web/packages/reliabilitydiag/index.html)
- **Platt scaling, original (UNVERIFIED).** Platt (1999) fits a sigmoid to held-out scores. To reduce overfitting, it replaces 0/1 targets with t+ = (N+ + 1)/(N+ + 2) and t− = 1/(N− + 2). With N+ ≈ 45 this sets t+ ≈ 0.979, a mild shrinkage. — Platt, J. (1999), "Probabilistic outputs for support vector machines…", in *Advances in Large Margin Classifiers*, MIT Press, pp. 61–74. (No URL checked this session. Locate it via Google Scholar before citing.)
- **Isotonic overfitting with small data (UNVERIFIED).** Niculescu-Mizil & Caruana (2005, ICML) found that isotonic regression overfits when calibration data are scarce and Platt scaling is preferable there. They give roughly a thousand calibration cases as the crossover point. — [doi:10.1145/1102351.1102430](https://doi.org/10.1145/1102351.1102430)
- **Temperature scaling (UNVERIFIED).** Guo et al. (2017, ICML) proposed one-parameter scaling of logits (logit/T) with no intercept. It is effective for multiclass neural networks. — [PMLR 70:1321–1330](https://proceedings.mlr.press/v70/guo17a.html)
- **Rare-event logistic regression (UNVERIFIED).** King & Zeng (2001) show that maximum-likelihood logistic regression underestimates the probability of rare events in finite samples. They give a bias correction and a prior-correction formula for case-control sampling. This matters if the calibrator is trained on downsampled negatives. — [Political Analysis 9(2):137–163, doi:10.1093/oxfordjournals.pan.a004868](https://doi.org/10.1093/oxfordjournals.pan.a004868)
- **Firth-penalised logistic regression (UNVERIFIED).** It reduces small-sample bias of the maximum-likelihood estimate and stays finite under near-separation. — Firth (1993), [Biometrika 80(1):27–38, doi:10.1093/biomet/80.1.27](https://doi.org/10.1093/biomet/80.1.27)
- **Weakly informative priors for logistic regression (UNVERIFIED).** Gelman et al. (2008) recommend a Cauchy(0, 2.5) prior on standardized coefficients as a default that stabilizes fits with separation or few events. — [Ann. Appl. Stat. 2(4):1360–1383, doi:10.1214/08-AOAS191](https://doi.org/10.1214/08-AOAS191)
- **Calibration slope and intercept (Cox recalibration) (UNVERIFIED).** Regress the outcome on logit(p) to get a calibration intercept (ideal 0) and slope (ideal 1). This is the standard 2-number calibration summary. — Cox (1958), [Biometrika 45:562–565, doi:10.1093/biomet/45.3-4.562](https://doi.org/10.1093/biomet/45.3-4.562)
- **Consistency bars for reliability diagrams (UNVERIFIED).** Bröcker & Smith (2007) add "consistency bars": the range of observed frequency expected from a perfectly reliable forecast given the bin sample size. This is essential when bins hold a handful of events. — [Wea. Forecasting 22:651–661, doi:10.1175/WAF993.1](https://doi.org/10.1175/WAF993.1)
- **Discrete-time hazard modelling (UNVERIFIED).** Model the per-interval conditional event probability (hazard) and build the cumulative probability as 1 − ∏(1 − h_k). This guarantees that cumulative probabilities never decrease across intervals. — Singer & Willett (1993), [J. Educ. Stat. 18(2):155–195, doi:10.3102/10769986018002155](https://doi.org/10.3102/10769986018002155)

### Inferences
- **Why Platt failed to converge (inference).** With a positive rate near 1e-4, the averaged log-loss is about −log(1−p) ≈ p for ~99.99% of rows. The gradient with respect to the slope is therefore tiny relative to default tolerances (for example sklearn lbfgs `tol=1e-4` on the mean loss), so the optimizer stops early. Robust fixes:
  - (a) Use Newton/IRLS (statsmodels `Logit`, or sklearn `newton-cholesky`), which converges in a handful of steps.
  - (b) Use the summed (not averaged) loss or a tight tolerance, as the project already did.
  - (c) Feed logit(score) as the single feature, so the identity map is a=1, c=0 and initialization is easy.
  - Add a unit test: refit on synthetic data with known slope and intercept and a positive rate near 1e-4, and check that both are recovered.
- **Beta calibration adds almost nothing at these scores (inference, from the beta map).** For s ≲ 0.01, ln(1−s) ≈ −s ≈ 0, so the beta map becomes logit(p') ≈ a·ln s + c. Platt applied to logit(s) gives about the same, because logit(s) ≈ ln s for small s. The "identity not in the family" criticism applies to Platt on the *raw score* s, not on the model's logit. Verdict: **skip**, or run it once as a sensitivity check.
- **Isotonic as a calibration map: skip for production.** With about 47 positives, pool-adjacent-violators gives at most ~47 distinct output levels and usually far fewer. Many station-hours are tied, which:
  - lowers AP, because ties among positives and negatives get averaged;
  - makes thresholds coarse, since frequency-bias targets cannot be hit exactly;
  - makes the map change from winter to winter.

  This matches the project's observation. Keep isotonic only inside CORP diagnostics, where step functions are the point.
- **Temperature scaling: skip.** It has no intercept, so it cannot correct a base-rate shift between training (resampled or class-weighted) and deployment. For a binary rare-event problem, intercept-only recalibration (prior shift) is the better 1-parameter option.
- **Recommended calibrator: implement now (or confirm it is already implemented).**
  - Fit a 2-parameter Platt map on logit(score), on the calibration winter(s), with Newton/IRLS.
  - Optionally add a weak Normal(1, 0.5²) prior on the slope and a flat intercept (MAP fit). This is a simple "Bayesian/shrinkage" calibrator that resists a noisy slope when there are about 45 events.
  - Report the fitted slope and intercept with block-bootstrap CIs. If the slope's CI includes 1, an intercept-only refit is the more parsimonious choice to pre-register.
- **Horizon consistency: implement now (cheap).** Independent Platt fits per horizon can produce crossing cumulative curves, for example P(≤30 min) > P(≤60 min) for some inputs. Two options:
  - (a) Fit one logistic calibrator on stacked data with a shared slope and ordered horizon intercepts. Check order after fitting and enforce it with cumulative-max if needed.
  - (b) Calibrate interval hazards (0–30, 30–60, 60–120, 120–180 min) and accumulate them.

  Option (a) shares statistical strength across horizons, which matters with 45 onsets. Also add a test that checks monotonicity on a grid of scores.
- **Reliability reporting with few events: implement now.** Use these together:
  - (i) A CORP reliability diagram on log-scaled probability axes, with block-bootstrap bands. Most forecasts lie below 1e-3, and linear axes hide everything.
  - (ii) Calibration-in-the-large: expected events Σp versus observed count per winter and horizon, with a Poisson/bootstrap interval. This is the single most informative calibration number at this sample size.
  - (iii) Cox slope and intercept.
  - (iv) CORP MCB/DSC/UNC.

### Gaps
- I found no paper that directly benchmarks Platt vs beta vs isotonic vs Bayesian calibration with only ~10²-scale positives at a ~1e-4 base rate. The recommendations above are inferences from the method properties and the project's own observations.
- I could not verify the exact Platt (1999) URL, and the isotonic crossover size in Niculescu-Mizil & Caruana was recalled, not re-read.
- Venn-Abers predictors (Vovk & Petej 2014) and Bayesian Binning into Quantiles (Naeini et al. 2015, AAAI) were not checked this session. Both are built on binning or isotonic regression, so they likely have the same tie problem. Verdict: skip.

## 2. Thresholds and operating points that transfer (frequency bias, fixed FAR, cost-loss/REV, performance diagrams, operational practice)

### Takeaway
A threshold that maximizes CSI on one winter is a high-variance estimate of a flat, noisy optimum, and is known not to transfer. Operational systems issue *calibrated probabilities* and let users (or fixed categorical levels) set the threshold. For a fair test, pre-register operating points defined by stable quantities: a frequency-bias target (the project's FB = 3), a matched false-alarm rate against NWS warnings, and a few fixed calibrated-probability levels. Report full curves (performance diagram, relative economic value) so no single threshold carries the result.

### Cited Findings
- **ProbSevere v2 (verified, abstract level).** It uses naive Bayesian classifiers for hail, wind and tornado plus a combined model, and gives 0–60 min probabilistic guidance. It was operational at NCEP on 14 Oct 2020. The authors report that "the optimal probability threshold varies by region of the United States" and evaluate with CSI. — [Cintineo et al. 2020, Wea. Forecasting 35(4):1523–1543, doi:10.1175/WAF-D-19-0242.1](https://repository.library.noaa.gov/view/noaa/43217); [CIMSS PDF](https://cimss.ssec.wisc.edu/severe_conv/training/wafd190242.pdf)
- **CSU-MLP (verified).**
  - Random-forest day 4–8 severe-weather probabilities are verified with Brier skill score, AUROC and reliability diagrams at SPC probability categories (15%, 30%) and compared against SPC outlooks.
  - The forecasts "tend to be well-calibrated at lower probability thresholds" and slightly underforecast overall.
  - The authors note that the RF and human outlooks cannot be guaranteed independent.

  — [Hill et al., arXiv 2208.02383](https://arxiv.org/pdf/2208.02383)
- **WoFS (NSSL) ML calibration of storm-scale guidance exists (verified, title only).** — [Flora et al., arXiv 2012.00679](https://arxiv.org/pdf/2012.00679). That this work uses isotonic calibration and CSI-based thresholds is UNVERIFIED.
- **Ferro & Stephenson (2011) recalibration (verified).** They compare forecasts after recalibration: thresholds are set at upper quantiles of the forecast and observed variables, which fixes the frequency bias (q/p). Rare-event scores are defined under this recalibration, which separates discrimination from bias. — [Ferro & Stephenson 2011, Exeter repository](https://ore.exeter.ac.uk/repository/handle/10871/8521); DOI 10.1175/WAF-D-10-05030.1
- **Relative economic value (UNVERIFIED).** Richardson (2000) defines value V(C/L) for the static cost-loss model. For a user with cost/loss ratio α, the optimal action with *reliable* probabilities is to act when p > α. The value curve over α compares forecast systems without choosing one threshold, and value cannot exceed the Peirce skill score at the matching threshold. — [Q. J. R. Meteorol. Soc. 126:649–667, doi:10.1002/qj.49712656313](https://doi.org/10.1002/qj.49712656313)
- **Performance diagram (UNVERIFIED).** Roebber (2009) plots POD against success ratio (1 − FAR), with isolines of CSI and frequency bias. It uses only hits, misses and false alarms (no correct negatives), so it suits rare events. — [Wea. Forecasting 24:601–608, doi:10.1175/2008WAF2222159.1](https://doi.org/10.1175/2008WAF2222159.1)
- **Tornado warnings in signal-detection terms (UNVERIFIED).** Brooks (2004) analyses NWS tornado-warning POD/FAR trade-offs, showing that operating points move along a curve and should be compared at matched rates. — [BAMS 85:837–843, doi:10.1175/BAMS-85-6-837](https://doi.org/10.1175/BAMS-85-6-837)

### Inferences
- **Why max-CSI failed (1/45) and FB = 3 held (inference).**
  - With 45 events, the CSI curve near its maximum is flat and jagged; one or two storm days decide the argmax. The argmax usually sits deep in the score tail, where a small between-winter shift in score distribution or base rate moves the hit count a lot.
  - A frequency-bias target is a *quantile* rule: it adapts the threshold to the volume of forecasts and keeps the number of alerts near B × expected events. Ferro & Stephenson's recalibration framework is the formal version.
  - Verdict on max-CSI-on-one-winter: **skip**. Report max-CSI only as an oracle (in-sample) upper bound, clearly labelled.
- **Pre-registrable operating points: implement now.**
  - (1) FB = 3, with the threshold fixed as the training/calibration-winter quantile (not re-tuned on the scored winter).
  - (2) FB = 1, for SEDI and comparison with Ferro & Stephenson.
  - (3) The FAR matched to NWS SQW on warning-eligible events (section 6).
  - (4) Two or three fixed calibrated-probability levels, chosen *before* scoring, in the spirit of SPC categories.

  Record in the pre-registration that the quantile is taken from 2020–24 winters pooled.
- **Performance diagram as the main figure: implement now.** It shows all competitors (model, SSP, HRRR-vis, LAMP, GBM, persistence, NWS warnings as a point) on one plot. Add the FB = 1 and FB = 3 lines and bootstrap ellipses or crosses. The area under this curve is the PR-AUC/AP (section 3).
- **Relative economic value: later (cheap, but secondary).** With reliable probabilities, REV curves turn "which threshold?" into "which user?" and transfer better than any one threshold. At a 1e-4 base rate, the interesting α range is roughly 1e-4 to 1e-1 (log axis). It is good interview material.
- **Fixed-FAR points.** At the station-hour level, POFD is so small (~1e-4) that a fixed-POFD point is numerically fragile. Fix FAR (1 − success ratio) on the performance diagram instead, or count false alarms per alert *episode* (section 5).

### Gaps
- I could not read the ProbSevere v2 full text, so how its region-specific thresholds are chosen (max-CSI or otherwise) is UNVERIFIED.
- I found no published threshold-transfer study for snow squalls specifically.
- WoFS-ML calibration details are UNVERIFIED.

## 3. Ranking and score metrics for rare events (AP/PR-AUC, ROC AUC, Brier/BSS, Peirce/Heidke/ETS, AUPD, SEDI)

### Takeaway
With about 45 events per winter, the most informative and robust primary metric is average precision (the step-function PR-AUC, equivalently the area under the performance-diagram curve). Report it relative to the base rate and with block-bootstrap CIs. Add three secondary metrics:
- event-level POD/lead time at pre-registered operating points;
- SEDI at fixed frequency bias;
- CORP-decomposed Brier score.

ROC AUC, Heidke/ETS and Peirce are dominated by the ~10⁶ correct negatives and either saturate or degenerate. They should be secondary or omitted.

### Cited Findings
- **AUCPR estimators (verified, abstract only).** Boyd, Eng & Page (2013) computationally compare common AUCPR point estimators and confidence intervals. They find "both satisfactory estimates and invalid procedures" and recommend "two simple intervals that are robust to a variety of assumptions". A dissertation chapter reports that cross-validation and bootstrap intervals can miss nominal coverage on small datasets, while parametric intervals keep coverage. — [Boyd et al. 2013, ECML PKDD, LNAI 8190:451–466, doi:10.1007/978-3-642-40994-3_29](https://pages.cs.wisc.edu/~boyd/projects/2013ecml_aucprestimation); [raucpr code](https://github.com/kboyd/raucpr)
  - The specific estimators (lower trapezoid, average precision, interpolated median) and the recommended intervals (binomial and logit) are recalled, not re-read: UNVERIFIED.
- **Linear interpolation in PR space is wrong and optimistic (UNVERIFIED).** Davis & Goadrich (2006) show that PR curves need nonlinear interpolation and that dominance in ROC space is equivalent to dominance in PR space. — [ICML 2006, doi:10.1145/1143844.1143874](https://doi.org/10.1145/1143844.1143874)
- **PR is more informative than ROC on imbalanced data (UNVERIFIED).** Saito & Rehmsmeier (2015) find that ROC plots can be visually misleading for imbalanced binary classifiers, and that the no-skill PR baseline equals the prevalence. — [PLoS ONE 10(3):e0118432, doi:10.1371/journal.pone.0118432](https://doi.org/10.1371/journal.pone.0118432)
- **Precision-Recall-Gain (UNVERIFIED).** Flach & Kull (2015) propose PR-Gain curves that rescale precision and recall against the always-positive baseline. This makes areas comparable across base rates. — [NeurIPS 2015](https://papers.nips.cc/paper/2015/hash/33e8075e9970de0cfea955afd4644bb2-Abstract.html)
- **ROC area as Mann-Whitney U, with significance tests (UNVERIFIED).** — Mason & Graham (2002), [QJRMS 128:2145–2166, doi:10.1256/003590002320603584](https://doi.org/10.1256/003590002320603584)
- **Murphy (1973) Brier decomposition (UNVERIFIED).** BS = REL − RES + UNC. — [J. Appl. Meteor. 12:595–600, doi:10.1175/1520-0450(1973)012<0595:ANVPOT>2.0.CO;2](https://doi.org/10.1175/1520-0450(1973)012%3C0595:ANVPOT%3E2.0.CO;2)
- **Small-sample bias in the Brier decomposition (verified).**
  - The standard decomposition gives biased estimates of its components. An unbiased one is impossible, so Ferro & Fricker (2012) propose one with smaller bias. Their corrected REL and RES can go negative, and they suggest a modification.
  - Siegert gives variance estimators and further fixes.

  — [Ferro & Fricker 2012, QJRMS, doi:10.1002/qj.1924](https://ore.exeter.ac.uk/repository/handle/10871/8503); [Siegert, arXiv 1303.6182](https://arxiv.org/pdf/1303.6182)
- **CORP Brier decomposition (verified).** It gives MCB/DSC/UNC with no binning choices (see section 1). — [Dimitriadis et al. 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7923594)
- **SEDI/EDI (verified).** Ferro & Stephenson (2011) note that most verification scores for deterministic forecasts degenerate to trivial values as the base rate goes to 0. They propose EDI and SEDI, which do not degenerate, are base-rate independent, and fix the shortcomings of the extreme dependency score. — [Ferro & Stephenson 2011](https://ore.exeter.ac.uk/repository/handle/10871/8521) (DOI 10.1175/WAF-D-10-05030.1)
- **Extreme dependency score (UNVERIFIED).** Stephenson et al. (2008) proposed EDS and documented that the ETS, Heidke and similar scores tend to 0 for rare events. — [Meteorol. Appl. 15:41–50, doi:10.1002/met.53](https://doi.org/10.1002/met.53)
- **"Equitable" threat score is not equitable (UNVERIFIED).** — Hogan et al. (2010), [Wea. Forecasting 25:710–726, doi:10.1175/2009WAF2222350.1](https://doi.org/10.1175/2009WAF2222350.1)
- **Proper scoring rules (UNVERIFIED).** Brier and log scores are strictly proper; threshold-based categorical scores are not. — Gneiting & Raftery (2007), [JASA 102:359–378, doi:10.1198/016214506000001437](https://doi.org/10.1198/016214506000001437)

### Inferences
- **AP (step estimator, as in sklearn `average_precision_score`).** Verdict: **primary ranking metric, keep**.
  - It is the area under the performance-diagram curve, so AUPD and AP are the same quantity up to the estimator.
  - Use AP, not trapezoid PR-AUC, which is optimistic.
  - Its no-skill value is the prevalence, which changes between winters. Report *AP/prevalence* ("lift") or the paired difference against a baseline within the same winter, never raw AP across winters. AP ≈ 0.04–0.05 at prevalence ~1e-4 is ~400× lift. SSP at 0.006 is ~60×.
  - Caveat: with 45 positives, AP is driven by the ranks of the top few events. Show the PR curve so readers can see whether the area comes from a handful of easy events.
- **ROC AUC.** Verdict: **report as secondary only**. At ~1e-4 prevalence, POFD is computed over ~10⁶ negatives, so most models score above 0.9 and differences are invisible in the region that matters. A partial AUC over POFD ≤ 1e-3 is the ROC-side alternative but adds little beyond PR.
- **Brier score and BSS.** Verdict: **report, with CORP decomposition**.
  - BS ≈ prevalence in magnitude, and BSS against climatology is small and noisy.
  - Its value is as a proper score for calibration plus discrimination; MCB shows whether recalibration worked.
  - Use the CORP or Ferro-Fricker version, not binned Murphy, because binned REL is biased with few events.
- **Log loss.** Verdict: **later/optional**. It is proper and very sensitive to an event forecast at p ≈ 1e-6, so one event can dominate the winter. It is useful only as a robustness check.
- **Peirce (PSS/HK), Heidke, ETS.** Verdict: **skip as headline metrics**.
  - At tiny POFD, PSS ≈ POD, which rewards overforecasting.
  - Heidke and ETS degenerate toward 0 as the base rate goes to 0, and ETS is not equitable.
  - CSI may be shown via performance-diagram isolines.
- **SEDI.** Verdict: **implement now as a secondary, pre-registered metric at FB = 1 and FB = 3**.
  - SEDI = [ln F − ln H − ln(1−F) + ln(1−H)] / [ln F + ln H + ln(1−F) + ln(1−H)]. This is the formula as I recall it from Ferro & Stephenson (2011), UNVERIFIED, so check the paper.
  - Caveat for the interview: at station-hour F ~ 1e-4, SEDI looks generous. By my arithmetic, F = 1e-4 with H = 1/45 gives SEDI ≈ 0.40, and H = 0.3 gives ≈ 0.78. Present it only *comparatively*, never as an absolute "good" score.
  - SEDI is undefined at H = 0; pre-register a rule, for example adding ½ to the hit count.
- **Most robust with ~45 events.** Use a combination: AP (with paired bootstrap difference), event-level POD at FB = 3 (a count out of 45 with a binomial/bootstrap CI), and the calibration-in-the-large O/E ratio. Single-threshold scores (CSI, SEDI) are noisier because they use only one point of the curve.

### Gaps
- I did not obtain the Boyd 2013 full text, so which AP estimator is least biased with ~45 positives, and the exact recommended CI formulas, are UNVERIFIED.
- I found no published sampling-variance comparison of AP vs SEDI vs BSS at ~45 events. This is best settled with the project's own block bootstrap.

## 4. Uncertainty and significance (block bootstrap, paired comparisons, Diebold-Mariano, permutation tests, power)

### Takeaway
Use paired resampling by storm day: resample the same days for both models and get the CI of the *difference*. This is the main inference tool. Add a paired permutation test and an event-level sign test as distribution-free checks. Diebold-Mariano is possible but its normal approximation is poor when loss differences are concentrated in ~45 event hours. Power is low: a single winter can confirm a big gap (model vs SSP, ~7× in AP) but almost certainly not small differences between ML variants.

### Cited Findings
- **Paired resampling tests (UNVERIFIED).** Hamill (1999) developed resampling and permutation tests for paired forecast comparisons and discusses accounting for spatial and temporal correlation. — [Wea. Forecasting 14:155–167, doi:10.1175/1520-0434(1999)014<0155:HTFENP>2.0.CO;2](https://doi.org/10.1175/1520-0434(1999)014%3C0155:HTFENP%3E2.0.CO;2)
- **Block bootstrap for dependent data (UNVERIFIED).** — Künsch (1989), [Ann. Stat. 17:1217–1241, doi:10.1214/aos/1176347265](https://doi.org/10.1214/aos/1176347265); stationary bootstrap, Politis & Romano (1994), [JASA 89:1303–1313, doi:10.1080/01621459.1994.10476870](https://doi.org/10.1080/01621459.1994.10476870)
- **Diebold-Mariano test (UNVERIFIED).** It tests equal predictive accuracy on loss differentials with an autocorrelation-consistent variance. Harvey, Leybourne & Newbold (1997) give a small-sample correction. — [Diebold & Mariano 1995, JBES 13:253–263, doi:10.1080/07350015.1995.10524599](https://doi.org/10.1080/07350015.1995.10524599); [HLN 1997, IJF 13:281–291, doi:10.1016/S0169-2070(96)00719-4](https://doi.org/10.1016/S0169-2070(96)00719-4)
- **Comparing forecast skill (UNVERIFIED).** DelSole & Tippett (2014) review tests and warn that comparing two skill scores through separate CIs is invalid because the scores are correlated, so paired tests are needed. Their 2016 paper proposes a sign-test "random walk" of which forecast is closer, event by event. — [MWR 142:4658–4678, doi:10.1175/MWR-D-14-00045.1](https://doi.org/10.1175/MWR-D-14-00045.1); [MWR 144:615–626, doi:10.1175/MWR-D-15-0218.1](https://doi.org/10.1175/MWR-D-15-0218.1)
- **Bootstrap/CV intervals for AUCPR can undercover on small datasets (verified).** A dissertation chapter based on Boyd et al. 2013 reports this, while parametric intervals keep coverage. — [Boyd et al. project page](https://pages.cs.wisc.edu/~boyd/projects/2013ecml_aucprestimation)
- **Selection bias from tuning on the evaluation data (UNVERIFIED).** Cawley & Talbot (2010) show that model-selection overfitting biases performance estimates, so the selection procedure must be nested or held out. — [JMLR 11:2079–2107](https://www.jmlr.org/papers/v11/cawley10a.html)

### Inferences
- **Day/storm-block bootstrap: keep (implement now if not already paired).**
  - Each bootstrap replicate resamples storm-days, including the quiet days, so negatives are resampled too. It recomputes *both* models' AP on the same replicate and stores ΔAP.
  - Report the 95% percentile CI of ΔAP and of the ratio AP_model/AP_baseline.
  - With ~45 onsets across perhaps 15–25 storm days, the effective sample size is the number of storm days, not 45. Say so in the write-up.
  - Pre-register the block definition (calendar day in local time, or a storm-episode ID), the number of replicates (≥2000) and the seed.
- **Paired permutation test: implement later (cheap).** For each block, randomly swap the two models' forecasts and recompute ΔAP to get an exact-under-exchangeability p-value. Use it as a second opinion to the bootstrap CI.
- **Event-level sign test: implement now (very interpretable).**
  - For each onset event, record which model gave the higher pre-onset probability, or ranked the event higher.
  - Under H0, the split is Binomial(n, ½). By my arithmetic, with n = 45, two-sided p < 0.05 needs ≥30/45 wins (67%), and ≥29 gives p ≈ 0.07.
  - Events on the same day are correlated, so a conservative version uses a per-storm-day majority, with n = number of storm days.
- **Diebold-Mariano: skip as primary.** Brier loss differences are ~0 on almost every station-hour and large on a few, so the series is very heavy-tailed. The normal/HAC approximation is unreliable at 45 events, and the block bootstrap covers the same ground.
- **Power analysis: implement now as a simulation (pre-registration aid).**
  - From the 2020–24 LOWO folds, estimate SD(ΔAP) by day-block bootstrap.
  - The minimum detectable difference at α = 0.05 (two-sided) with 80% power is about 2.8 × SD(ΔAP).
  - Expected outcome (inference): ΔAP ≈ 0.035–0.045 vs SSP is likely detectable in one winter. ΔAP of 0.005 between ML variants is not.

  This justifies pre-registering only a few confirmatory comparisons (model vs each named baseline) and labelling variant comparisons exploratory.
- **Multiple comparisons.** With six baselines, use Holm correction on the confirmatory set, or pre-specify one primary comparison (model vs SSP, the operational physics index) and treat the rest as secondary.

### Gaps
- I found no published power analysis for AP differences at ~45 positives; the simulation above is the practical route.
- I could not confirm whether NWS or the literature has a standard "storm-day" block definition for snow squalls.

## 5. Spatial and temporal tolerance (neighbourhood/fuzzy verification, FSS, onset-time windows, pre-registration)

### Takeaway
Neighbourhood ideas (Ebert 2008, FSS) are legitimate for station forecasts only if all of the following hold:
- the tolerance is pre-registered before scoring;
- it is applied identically to every competitor, including NWS warnings and persistence;
- it changes the false-alarm definition consistently, not just the hit definition;
- it never credits a forecast issued after onset (no negative lead time);
- strict (no-tolerance) results are always reported alongside.

The project's "onset within the next H minutes" label already builds in a forward time tolerance. Adding a symmetric ± window would let a forecast issued after onset score a hit, which leaks persistence.

### Cited Findings
- **Fuzzy verification framework (UNVERIFIED).** Ebert (2008) reviews neighbourhood methods, which accept a forecast as useful if it is close in space and time, and organises them by decision model, for example "minimum coverage" and "fractions skill". — [Meteorol. Appl. 15:51–64, doi:10.1002/met.25](https://doi.org/10.1002/met.25)
- **Fractions skill score (UNVERIFIED).** Roberts & Lean (2008) compare forecast and observed event fractions within neighbourhoods of increasing size to find the scale at which forecasts become skilful. The method is designed for gridded fields. — [MWR 136:78–97, doi:10.1175/2007MWR2123.1](https://doi.org/10.1175/2007MWR2123.1)
- **Range-based precision and recall for time series (UNVERIFIED).** Tatbul et al. (2018) give a framework for event (range) detection with tunable credit for overlap and position. — [NeurIPS 2018](https://papers.nips.cc/paper/2018/hash/8f468c873a32bb0619eaeb2050ba45d1-Abstract.html)
- **NWS warning verification is event- and area-based (verified via search snippets of NWS material).** POD is the fraction of events that were warned. Lead time is the gap between warning issue and the first occurrence of the event in the warned area. An event already in progress at issue gets zero lead time. — [NWSI 10-1601 (current PDF)](https://www.weather.gov/media/directives/010_pdfs/pd01016001curr.pdf); [archived 10-1601 version](https://www.nws.noaa.gov/directives/010/archive/pd01016001e012004a.pdf)

### Inferences
- **FSS/gridded fuzzy verification: skip.** SquallNet scores ~207 irregular stations, not a grid; FSS's fractions are not meaningful on a sparse network.
- **Event-based (episode) verification: implement now, alongside station-hour scores.** It mirrors NWS warning verification.
  - An *event* is one onset at one station.
  - It is "detected at lead L" if the model's probability crossed the threshold at an issue time t with onset − H ≤ t ≤ onset − L.
  - A *false alarm* is a contiguous above-threshold alert episode at a station with no onset within H after any of its issue times.

  This makes the model's POD/FAR comparable with warnings and stops long alerts being counted as dozens of false-alarm hours.
- **Spatial tolerance ("any station within R km"): later, exploratory only.** Squall bands pass between stations, so a near miss at a neighbouring station is meteorologically real. But it inflates hits for every method and interacts with station density. If used:
  - pre-register R (for example 25 or 50 km) and apply it identically to NWS warnings, whose polygons already have spatial extent;
  - count false alarms with the same neighbourhood;
  - report it as a sensitivity analysis.
- **Pre-registration wording.** Record the following in the notebook before the holdout and live scoring:
  - the exact tolerance definitions;
  - "no credit for issue times ≥ onset";
  - that the strict station-hour scores are primary.

### Gaps
- I found no published snow-squall or visibility-collapse verification study that uses a pre-registered station tolerance. Precedent comes from general fuzzy verification and NWS warning practice.

## 6. Lead-time metrics and fair comparison with NWS Snow Squall Warnings at matched false-alarm rate

### Takeaway
Map SQW polygons onto the same station-time units as the model. A station is "warned" while it is inside an active SQW polygon. Then compute POD, FAR (per alert episode) and lead time identically for warnings and model. Pick the model threshold whose FAR equals the warnings' FAR on warning-eligible events (frozen from pre-holdout winters, plus a sensitivity analysis using the scored winter's warning FAR). Compare POD and the lead-time distribution, with day-block bootstrap CIs.

### Cited Findings
- **Standard NWS definitions (verified via search snippets).** POD = warned events / events. Lead time is measured from warning issue to the first occurrence of the event in the warned area, with zero lead time for events in progress. For winter storm warnings the national POD goal is ≥0.90, with no national FAR goal. — [NWSI 10-1601](https://www.weather.gov/media/directives/010_pdfs/pd01016001curr.pdf); [NOAA repository verification document](https://repository.library.noaa.gov/view/noaa/30543/noaa_30543_DS1.pdf)
- **SQW policy reference (verified).** The NWS VLab snow-squall page names NWSI 10-513 (WFO Winter Weather Products Specification) as the policy reference and posts SQW counts by WFO through 31 May 2024. — [NWS VLab: Snow squalls training & references](https://vlab.noaa.gov/web/snow-squalls-and-snow-squall-warnings/training-references)
- **Polygon warnings for lake-effect snow (verified).** An NWS Eastern Region technical attachment found a statistically significant skill increase for lake-effect snow polygon warnings over zone-based warnings. This is a precedent for polygon-based winter-hazard verification. — [NWS ER Technical Attachment 2021-01](https://weather.gov/media/erh/ta/ta2021-01.pdf)
- **Comparing warnings on a POD/FAR curve (UNVERIFIED).** Brooks (2004) and Brooks & Correia (2018) treat warnings as operating points on a POD/FAR curve. They show that changes in warning policy trade POD against FAR, so performance should be compared at matched rates, and they track lead time over decades. — [Brooks 2004, BAMS, doi:10.1175/BAMS-85-6-837](https://doi.org/10.1175/BAMS-85-6-837); [Brooks & Correia 2018, Wea. Forecasting 33:1501–1511, doi:10.1175/WAF-D-18-0120.1](https://doi.org/10.1175/WAF-D-18-0120.1)

### Inferences
- **Same units: implement now.** NWS FAR is per warning (polygon) and model FAR per station-hour, so the raw numbers are not comparable. Convert warnings to station-time alerts (station inside polygon × valid time) and run both through one verification function. This is the core of the "fair to forecasters" rule in CLAUDE.md.
- **Warning-eligible events.** Restrict this comparison to events in WFO areas and periods where SQW was in use, inside the SQW criteria. Pre-register that definition.
- **Matched-FAR threshold.** Fix it from the warnings' FAR in the 2020–24 winters, so the threshold is frozen. In the scored winter, also report the result at that winter's warning FAR, as a sensitivity analysis. Report POD difference and lead time at that point, with paired day-block bootstrap.
- **Lead-time reporting: implement now.** Do not report only a mean.
  - Report the share of events detected with lead ≥ 0, 15, 30, 60 min, as a "POD-vs-required-lead" curve for model and warnings on one plot.
  - Report the median lead time of detected events.
  - Report mean lead time with misses counted as 0. Whether NWS counts misses as zero in its official averages is UNVERIFIED.
  - Because the model is issued hourly or sub-hourly and warnings are issued anytime, the model's lead-time resolution is limited by its issue cadence. State this explicitly.
- **Lead-time leakage.** Forecasts issued at or after onset must not count as detections, which also rules out persistence-only credit. Warnings issued after onset count as zero-lead hits, following NWS convention; the model should get the same rule.

### Gaps
- I could not extract text from NWSI 10-1601. Whether SQWs are formally verified under 10-1601 (and with what event definition, for example visibility below ¼ mile with snow or a sudden temperature drop), and whether unwarned events enter mean lead time as zeros, are **UNVERIFIED**. Read the current 10-1601 and 10-513 before pre-registering.
- I found no published national SQW POD/FAR/lead-time statistics. NWS "Stats on Demand" or WFO reports may have them (not checked).

## 7. Concrete recommendations: how SquallNet-Live should select models and report results

### Takeaway
Select on pooled leave-one-winter-out AP lift from the 2020–24 winters, preferring the simplest model within one bootstrap SE. Calibrate with a 2-parameter (or intercept-only) Platt map on the logit, fit jointly across horizons. Freeze operating points defined by frequency bias and matched FAR, never max-CSI. Score the holdout and the live season once, with a pre-registered script reporting AP-based ranking, calibration-in-the-large, CORP reliability, event-level POD and lead time, and SEDI, all with paired storm-day bootstrap CIs.

### Cited Findings
- Paired comparisons, not separate CIs, are required when comparing skill. — [DelSole & Tippett 2014, doi:10.1175/MWR-D-14-00045.1](https://doi.org/10.1175/MWR-D-14-00045.1) (UNVERIFIED)
- Rare-event scores should be compared after recalibrating to a fixed frequency bias. — [Ferro & Stephenson 2011](https://ore.exeter.ac.uk/repository/handle/10871/8521) (verified)
- Binned reliability diagrams are unstable; CORP fixes this. — [Dimitriadis et al. 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC7923594) (verified)
- Operational ML guidance (ProbSevere, CSU-MLP) is delivered as probabilities and verified with reliability and skill scores. Thresholds vary by region and use, so a single tuned threshold is not the operational norm. — [Cintineo et al. 2020](https://repository.library.noaa.gov/view/noaa/43217); [Hill et al. arXiv 2208.02383](https://arxiv.org/pdf/2208.02383) (verified)
- Model-selection overfitting biases performance estimates unless selection is kept separate from evaluation. — [Cawley & Talbot 2010](https://www.jmlr.org/papers/v11/cawley10a.html) (UNVERIFIED)

### Inferences

Verdict table (expected benefit / cost-risk / verdict):

| Method | Expected benefit for SquallNet | Cost / risk | Verdict |
|---|---|---|---|
| Platt on logit, Newton/IRLS, tight tolerance, synthetic recovery test | Stable 2-param calibration; fixes the convergence bug at its root | Very low | **Implement now** |
| Weak prior on Platt slope (MAP), or intercept-only refit | Less slope noise with ~45 events | Low; must pre-register the prior | **Implement now (optional)** |
| Joint horizon calibration (shared slope, ordered intercepts, or hazard accumulation) | Consistent 30/60/120/180 probabilities; shares strength | Low-moderate | **Implement now** |
| Beta calibration | ~None at s ≪ 1 (reduces to Platt on log s) | Low | **Skip** (or one sensitivity run) |
| Isotonic as calibration map | Flexible shape | Ties, lower AP, unstable steps with ~47 events | **Skip** (diagnostics only) |
| Temperature scaling | Simple | No intercept, cannot fix base-rate shift | **Skip** |
| BBQ / Venn-Abers | Uncertainty-aware | Binning/isotonic-based ties; complexity | **Skip** |
| CORP reliability (log axes) + bootstrap bands + O/E event count | Honest calibration picture at 45 events | Low (port PAV in Python or use `reliabilitydiag` in R) | **Implement now** |
| FB = 3 (and FB = 1) quantile thresholds from 2020–24 | Shown to transfer; pre-registrable | Low | **Implement now** |
| Matched-FAR vs NWS SQW in common station-time units | Required fair comparison | Moderate (polygon to station mapping) | **Implement now** (critical path for results, not for freeze) |
| Max-CSI threshold tuned on one winter | None out of sample (1/45 observed) | High variance | **Skip** (report only as labelled oracle) |
| Performance diagram (main figure) | Shows all competitors and operating points at once | Low | **Implement now** |
| Relative economic value curves | Threshold-free, user-oriented | Low | **Later** |
| AP (step) + AP lift + paired ΔAP bootstrap | Most robust ranking measure | Low | **Primary endpoint (keep)** |
| ROC AUC | Familiar to judges | Saturates; misleading at 1e-4 | **Secondary only** |
| BSS with CORP / Ferro-Fricker decomposition | Proper score; shows MCB vs DSC | Low | **Implement now (secondary)** |
| SEDI at FB = 1, 3 | Base-rate-independent categorical skill | Looks generous at tiny F; undefined at H = 0 | **Implement now (secondary, comparative only)** |
| Peirce / Heidke / ETS | Familiar | Degenerate or hedgeable for rare events | **Skip** as headline |
| Storm-day paired bootstrap | Handles clustering | Low | **Keep / ensure paired** |
| Paired block permutation test | Exact second opinion | Low | **Later** |
| Event-level sign test (per storm-day variant) | Interpretable "wins out of 45" | Low | **Implement now** |
| Diebold-Mariano with HAC | Standard in econometrics | Poor approximation with spiky losses | **Skip** |
| Power simulation for ΔAP | Sets realistic claims; justifies few confirmatory tests | Low | **Implement now (before holdout)** |
| Event/episode-based POD/FAR/lead time | Matches NWS practice; avoids hour double-counting | Moderate | **Implement now** |
| Spatial neighbourhood (R km) tolerance | Credits near misses | Inflates all methods; must be symmetric | **Later, sensitivity only** |
| FSS / gridded fuzzy methods | Gridded fields only | Not applicable to stations | **Skip** |

Selection protocol (pre-register before G2 or holdout scoring; most of this may already be in commit b13541b, so check it against this list):
1. **Candidate set.** Keep it small and declared in advance, a handful of variants, to limit selection bias.
2. **Selection metric.** Use the mean over LOWO folds (2020–24 winters) of AP/prevalence at each horizon, averaged over horizons with pre-set weights, or the 60-min horizon as the single primary.
3. **Tie-break.** Use the one-standard-error rule: among models within 1 bootstrap SE (storm-day blocks) of the best, pick the simplest or most physics-constrained. Note: Hastie, Tibshirani & Friedman, *Elements of Statistical Learning*, sec. 7.10 (UNVERIFIED section number).
4. **Calibration.** Use Platt on logit, fit on the calibration winter(s), joint over horizons. Accept it if the calibration-in-the-large O/E CI includes 1 on the LOWO folds.
5. **Operating points.** FB = 3 primary, FB = 1 secondary, matched-NWS-FAR for the warning comparison. All thresholds are computed from 2020–24 data and written into the frozen config, with their hash.

Reporting protocol (holdout scored once; live season scored once at season end):
- **Primary.** AP lift and paired ΔAP (model − SSP) with 95% storm-day bootstrap CI, per horizon.
- **Secondary.**
  - ΔAP against HRRR-vis, LAMP, GBM and persistence, with Holm correction.
  - Event-level POD at FB = 3, as k/45 with CI.
  - SEDI at FB = 1 and 3.
  - BSS with CORP MCB/DSC/UNC.
  - O/E event count.
  - CORP reliability diagram on log axes.
  - Performance diagram with all methods.
  - NWS comparison at matched FAR: POD difference and POD-vs-lead curve.
- **Always show** the strict station-hour results. Any tolerance-based results are labelled sensitivity analyses.
- **Always show** the oracle (in-sample max-CSI) only as a labelled upper bound, never as a result.
- **State the effective sample size** (number of storm days) and the minimum detectable ΔAP from the power simulation, so a null result between close variants is not misread.
- **Record** the exact command, script hash, bootstrap seed and replicate count for every reported number, as CLAUDE.md's fair-test rules require.

### Gaps
- I did not inspect the project's existing pre-registration (commit b13541b) or scoring code in this research task, so some recommendations may already be implemented. Diff this list against `docs/plan.md` and the pre-registration file.
- Whether SQWs are formally verified under NWSI 10-1601, and how NWS treats misses in mean lead time, are UNVERIFIED (see section 6).
