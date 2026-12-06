AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Research-grade standards for a small-sample, rare-event weather ML study

*Scope and status.* These are research notes (advice and sources), not protocol text. They give procedures, the published source behind each, and a concrete recipe showing how it would apply to SquallNet-Live. They do **not** propose registered wording, decision rules for the 2025–26 holdout, or text for Connor's protocol sections. Where a choice is needed (margins, k, block definitions, audit sizes), the notes say what has to be decided and what the literature says, and leave the decision to Connor.

*Builds on, does not repeat:* `docs/research/reports/Rare event forecast diagnostic metrics.md` (the 13-item diagnostic panel: AP lift, top-k precision, partial AUC, CORP decomposition, SEDI, performance diagram, calibration slope, horizon and error-anatomy diagnostics) and `docs/research/critiques/statistics_preregistration.md` (episode-block bootstrap, project-wide ledger with Holm, the 3-of-5 single-winter power check, the non-inferiority margin problem, scorer hash gaps). Points already made there are referenced, not re-argued.

*Citation check.* Every DOI below was resolved against the Crossref registry on 2026-12-06, and title, first author and year matched. Items without a DOI were checked against an official page (arXiv, JMLR, PMLR, NeurIPS, project site). Anything not confirmed is marked **UNVERIFIED**. Statements about what a paper *recommends* were checked against its abstract or full text when it could be fetched; where only the abstract was read, that is said. No data in `data/holdout_2025_26/` or on the `live-data` branch was opened for these notes, and no project numbers were recomputed. Project numbers quoted come from the two documents above.

*Arithmetic flagged.* Several power and noise calculations in the Inferences sections are my own back-of-envelope arithmetic from numbers in the two source documents. They are marked "(my arithmetic)" and should be redone by Connor with a recorded script before anything relies on them.

---

## Q1. Resampling and significance with clustered rare events (block bootstrap, paired bootstrap, permutation tests, Diebold–Mariano, power)

### Takeaway
The unit of independent evidence is the storm (event day or multi-day episode), not the onset or station-hour, so every interval and test should resample or permute whole clusters, compare models **paired** on the same clusters, and include training-seed noise. With about 85 event days in total and 10–24 per winter, the data can detect differences of the size between SquallNet and the SSP (about 0.035–0.05 AP) when the winters are pooled, but they cannot detect the 0.005–0.015 differences between closely related challengers. A power statement should say so before any confirmatory run.

### Cited Findings

**Cluster resampling in weather verification**
- Hamill compared methods for testing differences between precipitation forecasts. He found a resampling test most appropriate when errors are spatially correlated, with one verification day as the block — [Hamill 1999, *Weather and Forecasting*](https://doi.org/10.1175/1520-0434(1999)014%3C0155:HTFENP%3E2.0.CO;2) (content as summarised in the project's diagnostic report; DOI resolved).
- Some common significance tests "cannot answer this question correctly if the skills are computed on a common period or using a common set of observations, because these tests do not account for correlations between sample skill estimates". Those results are "biased toward indicating no difference in skill". Four tests are appropriate over a common period: the **sign test, the Wilcoxon signed-rank test, the Morgan–Granger–Newbold test and a permutation test** — [DelSole & Tippett 2014, *Monthly Weather Review*](https://doi.org/10.1175/MWR-D-14-00045.1) (abstract read).
- Serial dependence widens the sampling distributions of the Brier score and Brier skill score, so intervals that ignore it come out too narrow — [Wilks 2010, *QJRMS*](https://doi.org/10.1002/qj.709) (title verified; content as in the project report).
- Resampling tests for autocorrelated fields need to keep the dependence (block resampling) or they reject too often — [Wilks 1997, *Journal of Climate*](https://doi.org/10.1175/1520-0442(1997)010%3C0065:RHTFAF%3E2.0.CO;2) (title verified; abstract not read).
- Standard block-bootstrap references for dependent series: the moving-block bootstrap — [Künsch 1989, *Annals of Statistics*](https://doi.org/10.1214/aos/1176347265); the stationary bootstrap with random block lengths — [Politis & Romano 1994, *JASA*](https://doi.org/10.1080/01621459.1994.10476870).
- Bootstrapping clustered data: the choice of what to resample (clusters, units within clusters, or both) changes which variance is captured. Resampling whole clusters is the standard choice when clusters are the independent units — [Field & Welsh 2007, *JRSS-B*](https://doi.org/10.1111/j.1467-9868.2007.00593.x) (title verified; this summary is general knowledge of the paper, abstract not read).
- With **few clusters**, standard cluster-robust inference over-rejects, and bootstrap refinements (notably the wild cluster bootstrap-t) do better. This is shown for regression with small numbers of clusters — [Cameron, Gelbach & Miller 2008, *Review of Economics and Statistics*](https://doi.org/10.1162/rest.90.3.414) (title verified; claim is from my knowledge of the paper, not re-read here).

**Better bootstrap intervals for skewed statistics**
- Percentile intervals can be poor for biased or skewed statistics. **BCa** (bias-corrected and accelerated) intervals correct both — [Efron 1987, *JASA*](https://doi.org/10.1080/01621459.1987.10478410); review in [DiCiccio & Efron 1996, *Statistical Science*](https://doi.org/10.1214/ss/1032280214).
- For AUC-PR specifically, a computational study of estimators and intervals found that cross-validation and bootstrap intervals "do not provide the advertised coverage for small data sets", while simple parametric (binomial and logit) intervals did — [Boyd, Eng & Page 2013, ECML PKDD, LNCS 8190](https://doi.org/10.1007/978-3-642-40994-3_29). The coverage finding comes via a secondary summary in the search results; the full text was not read. **Partly UNVERIFIED.** A tool implementing their logit interval exists — [MedCalc manual](https://www.medcalc.org/manual/sample-size-CI-precisionrecall.php).

**Forecast-comparison tests (Diebold–Mariano family)**
- The Diebold–Mariano test compares the mean of a loss-differential series d_t = L(A_t) − L(B_t) with an autocorrelation-robust variance — [Diebold & Mariano 1995, *JBES*](https://doi.org/10.1080/07350015.1995.10524599).
- Harvey, Leybourne and Newbold's small-sample modification uses a corrected variance and Student-t critical values. It is the usual choice when the series is short — [Harvey, Leybourne & Newbold 1997, *IJF*](https://doi.org/10.1016/S0169-2070(96)00719-4).
- Tests of *conditional* predictive ability ask whether one forecast is better under particular conditions, for example by regime — [Giacomini & White 2006, *Econometrica*](https://doi.org/10.1111/j.1468-0262.2006.00718.x).
- A spatial extension of DM accounts for spatially correlated loss differentials — [Hering & Genton 2011, *Technometrics*](https://doi.org/10.1198/TECH.2011.10136). It has been applied to precipitation forecasts as the spatial prediction comparison test, which "compares loss functions between two competing forecasts, where any such function can be used" — [Gilleland 2013, *MWR*](https://doi.org/10.1175/MWR-D-12-00155.1) (abstract read).

**Permutation/randomization tests in ML**
- Approximate randomization (paired permutation) tests and bootstrap tests are standard for comparing two systems on the same test set. Guidance on choosing among them is in [Dror et al. 2018, ACL](https://doi.org/10.18653/v1/P18-1128).
- The resampled t-test across repeated train/test splits has inflated Type I error. Use the 5×2 cv test or McNemar instead — [Dietterich 1998, *Neural Computation*](https://doi.org/10.1162/089976698300017197).
- The **corrected resampled t-test** inflates the variance to account for overlap between training sets — [Nadeau & Bengio 2003, *Machine Learning*](https://doi.org/10.1023/A:1024068626366).

**How much data is needed**
- Cross-validated accuracy on small samples carries large error bars, "eg ±10% for 100 samples", and the standard error across folds "strongly underestimates them" — [Varoquaux 2018, *NeuroImage*](https://doi.org/10.1016/j.neuroimage.2017.06.061) (abstract via [ar5iv](https://ar5iv.labs.arxiv.org/html/1706.07581)).
- In clinical prediction, externally validating a model "requires a minimum of 100 events and ideally 200 (or more) events" — [Collins, Ogundimu & Altman 2016, *Statistics in Medicine*](https://doi.org/10.1002/sim.6787) (abstract read).
- Sample size for external validation can be computed from target interval widths for observed/expected, calibration slope and the C-statistic. In their example (event proportion 0.018), "at least 9835 participants (177 events)" were needed, driven by the calibration-slope criterion — [Riley et al. 2021, *Statistics in Medicine*](https://doi.org/10.1002/sim.9025) (abstract read).
- With infrequent events, "verification sample sizes of a few hundred forecast–observation pairs are needed to establish that a forecast is skillful" on the Brier skill score. Analytic sampling variances are given — [Bradley, Schwartz & Hashino 2008, *Weather and Forecasting*](https://doi.org/10.1175/2007WAF2007049.1) (abstract read).
- For ROC AUC there are closed-form standard errors and a test for correlated AUCs, which support power calculations — [Hanley & McNeil 1982, *Radiology*](https://doi.org/10.1148/radiology.143.1.7063747); [DeLong et al. 1988, *Biometrics*](https://doi.org/10.2307/2531595). I found **no published closed-form power formula for a paired difference in AP** under clustering.

### Inferences
- **DM applies to additive scores, not to AP.** DM-type tests need a loss that is a sum over cases (log loss, Brier). AP is a ranking statistic over the whole pooled set, so it cannot be split into per-day loss differentials. The recipe is therefore split by metric.
  - *Brier and log loss:* form d_day = Σ over station-hours in the day of [L(A) − L(B)], then apply the HLN-corrected DM test, or a day-level sign-flip permutation, to the d_day series. Non-event days have d_day near zero but are not exactly zero, and they carry the false-alarm side of the score. With ~17 event days per winter, read the HLN t-test with caution and prefer the permutation version. DelSole & Tippett's sign and Wilcoxon tests on d_day are robust companions.
  - *AP:* use a paired cluster bootstrap (already in `challenger.py`), plus a paired **cluster permutation test**. Within each day (or episode), swap model A's and model B's scores for all rows with probability ½, recompute ΔAP, repeat B ≥ 2,000 times, and report the two-sided p as (k + 1)/(B + 1). This is Hamill's day-swap test applied to AP. It needs both models' scores on a comparable scale: use calibrated probabilities, or, if the calibrators differ, convert each model's scores to pooled percentile ranks first, and record which was used.
- **Cluster definition is a sensitivity, not a single answer.** The critique already shows that day blocks and episode blocks (chaining consecutive event days) can flip a borderline case. A stationary bootstrap over the ordered sequence of days, with a mean block length set near typical episode length (Politis & Romano), is a third, less arbitrary variant. Fix the blocking scheme before reading the numbers and report the others as sensitivities.
- **Stratify the resampling by winter.** Resample clusters within each winter, then pool. This keeps each winter's event mix and prevents a resample made entirely of one active winter.
- **Use BCa or a studentized interval for small winters.** The critique found a +40% bootstrap bias in AP for the 10-event-day winter. That is exactly the case where percentile intervals fail and BCa corrects for bias. Report the percentile and BCa intervals side by side and flag any disagreement in sign. Given Boyd et al., also show the logit interval for single-model AP as a cross-check.
- **Add seed variance to every comparison.** Fold it in by a two-stage resample: draw a seed per arm, then draw day clusters. Alternatively, add 2σ²_seed/k to the bootstrap variance of ΔAP, in the spirit of Nadeau–Bengio. The size matters (my arithmetic): with a per-fold seed SD of about 0.006 (critique, weakness 6) and one seed per arm, the seed term alone has SD ≈ √2 × 0.006 ≈ 0.0085. That is larger than the day-bootstrap SD of ΔAP between similar recipes (≈ 0.005–0.008, from CI half-widths of ±0.010–0.015). Single-seed comparisons are dominated by seed luck. With k = 5 seeds per arm the term drops to ≈ 0.0038. Caveat: the pooled seed shift observed once was only 0.0004, so the per-fold SD may overstate pooled seed noise. Measure it with ≥ 3–5 seeds rather than assuming it.
- **Power recipe (no closed form for AP exists, so simulate):**
  1. On development winters, estimate SD(ΔAP) for the comparison of interest by the paired cluster bootstrap, including the seed term.
  2. The minimum detectable difference at 80% power and two-sided α = 0.05 is ≈ 2.8 × SD, as already proposed in the diagnostic report.
  3. Scale to another sample size with SD ∝ 1/√(number of clusters). This is approximate, because the clusters are very unequal; the top two days carry 34–50% of a winter's onsets.
  4. Better, run a **resampling simulation**. Build many synthetic "winters" by drawing the expected number of event days, and non-event days, from the development pool. Score both models on each and count how often the planned test rejects. That is the empirical power at the development effect size. The critique's "3 of 5 winters pass" is a crude version of this.
- **What the data can and cannot detect (my arithmetic, to be redone with a recorded script):**
  - Pooled over 5 winters, with SD(ΔAP) ≈ 0.005–0.008 for similar recipes, the minimum detectable difference is ≈ 0.014–0.021. That is above every challenger gap seen except the large ones.
  - For one winter (~17 event days, about 1/5 of the clusters), SD grows by about √5 ≈ 2.2. The minimum detectable difference becomes ≈ 0.03–0.05, comparable to the whole v1 − SSP gap. This agrees with the critique's 40–60% chance of a single-winter pass.
  - Detecting a 0.01 AP improvement at 80% power needs SD ≈ 0.0036. That means about 85 × (SD_dev/0.0036)² ≈ 175–400 event days, roughly 10–24 winters.
  - Practical consequence: challenger-versus-v1 differences of 0.005–0.015 are **not testable** with this dataset. The honest outputs are interval estimates and "no detectable difference", not rankings.
- **Context from clinical prediction.** One winter holds ~45 onsets on ~17 event days. That is below the 100-event minimum that Collins et al. recommend for validating a prediction model, and the effective sample, event days, is smaller still. Citing this gives judges an external yardstick for why single-winter verdicts are fragile.
- **Influence analysis.** A leave-one-cluster-out (jackknife) ΔAP, reporting the minimum over deletions and which day it was, complements the bootstrap. It is also the input to the BCa acceleration constant, so it costs nothing extra.

### Gaps
- No published power formula or simulation study for **paired AP differences under clustered resampling** was found. The power recipe above is a standard simulation approach, not a cited method.
- Whether the wild cluster bootstrap's advantages carry over from regression coefficients to ranking metrics such as AP was not established. I found no source.
- Hamill 1999's full text, including any guidance on comparing threat scores at different biases, was not re-read in this session. The day-block recommendation is taken from the earlier project report.

---

## Q2. Multiple comparisons and selection bias across many challengers (Holm/BH, winner's curse, nested CV, exploratory vs confirmatory, preregistration)

### Takeaway
Once roughly 16 challenger variants have been compared on the same five development winters, each round designed after seeing the last, the best-looking variant's development advantage is biased upward (the winner's curse), and per-round corrections do not control the error. The research-grade fixes are a complete ledger with a project-wide correction (as the critique proposes), treating every development result as exploratory, and re-estimating any selected model's performance on data that took no part in the selection. Preregistration and registered reports are the recognised way to make the confirmatory step credible. They are established in psychology and piloted in ML; I found no precedent in atmospheric science.

### Cited Findings

**Corrections**
- The Holm step-down procedure controls the family-wise error rate with no independence assumption (Holm 1979, *Scandinavian Journal of Statistics* 6(2):65–70; no DOI; [JSTOR 4615733](https://www.jstor.org/stable/4615733), URL not fetched, **UNVERIFIED link**).
- Benjamini–Hochberg controls the false discovery rate (the expected share of false claims among rejections) and is more powerful than FWER control — [Benjamini & Hochberg 1995, *JRSS-B*](https://doi.org/10.1111/j.2517-6161.1995.tb02031.x).
- In atmospheric science, multiple testing "continues to be widely ignored, leading routinely to overstatement and overinterpretation", and FDR control is "a statistically principled and computationally easy approach" — [Wilks 2016, *BAMS*](https://doi.org/10.1175/BAMS-D-15-00267.1) (abstract read). The paper also suggests running FDR at α_FDR = 2α_global under strong spatial correlation (recalled from the body, **not verified in this session**).

**Selection bias and the winner's curse**
- Model selection over-fits when the selection criterion has non-negligible variance: "a non-negligible variance introduces the potential for over-fitting in model selection as well as in training the model". Performance estimates of the selected model then suffer "a form of selection bias" — [Cawley & Talbot 2010, *JMLR* 11:2079–2107](https://www.jmlr.org/papers/v11/cawley10a.html) (abstract read).
- Using the same cross-validation both to tune and to report error gives optimistically biased estimates. Nested cross-validation (an inner loop selects, an outer loop estimates) removes the bias — [Varma & Simon 2006, *BMC Bioinformatics*](https://doi.org/10.1186/1471-2105-7-91) (title verified; finding from my knowledge of the paper).
- Effects that first cross a significance threshold are systematically inflated ("why most discovered true associations are inflated") — [Ioannidis 2008, *Epidemiology*](https://doi.org/10.1097/EDE.0b013e31818131e7).
- In ML, a position paper argues that the pace of empirical "wins" has outrun empirical rigor — [Sculley, Snoek, Wiltschko & Rahimi 2018, "Winner's Curse? On Pace, Progress, and Empirical Rigor", ICLR 2018 Workshop Track](https://researchr.org/publication/SculleySWR18). Author order differs between listings; the OpenReview page was not fetched.
- Analytic flexibility ("researcher degrees of freedom") can make false positives likely even without deliberate fishing — [Simmons, Nelson & Simonsohn 2011, *Psychological Science*](https://doi.org/10.1177/0956797611417632). The same happens through the "garden of forking paths", where analysis choices depend on the data — [Gelman & Loken 2014, *American Scientist*](https://doi.org/10.1511/2014.111.460).
- Researchers who explore and test on the same data risk false discoveries "even when testing and exploration are carried out on distinct subsets of data" if the test subset is reused adaptively. The reusable holdout limits what each query reveals — [Dwork et al. 2015, *Science*](https://doi.org/10.1126/science.aaa9375) (abstract read).
- Counterpoint: in ImageNet and CIFAR-10 replications, accuracy dropped by 3–15% on new test sets, but "the accuracy drops are not caused by adaptivity". The cause was a distribution shift to harder images — [Recht et al. 2019, arXiv:1902.10811](https://arxiv.org/abs/1902.10811) (abstract read; published at ICML 2019, venue not re-checked). Those benchmarks have tens of thousands of test cases, not about 85 clusters.

**Exploratory vs confirmatory; preregistration**
- Confirmatory research means the hypotheses and analysis plan are fixed before the data are seen. Exploratory results should be labelled as such — [Wagenmakers et al. 2012, *Perspectives on Psychological Science*](https://doi.org/10.1177/1745691612463078); [Nosek et al. 2018, "The preregistration revolution", *PNAS*](https://doi.org/10.1073/pnas.1708274114).
- ML piloted preregistration at NeurIPS 2020. Papers were reviewed "without any experimental results", and the protocol was run after acceptance. Proceedings appeared in PMLR vol. 148, and a 2021 edition followed — [NeurIPS 2020 workshop page](https://neurips.cc/virtual/2020/workshop/16158); [PMLR v148](https://proceedings.mlr.press/v148/); [NeurIPS 2021 workshop](https://neurips.cc/virtual/2021/workshop/21885).
- Small samples make cross-validation error bars large. Varoquaux points to "approaches using larger samples sizes or preregistered analyses" as the way out — [Varoquaux 2018](https://ar5iv.labs.arxiv.org/html/1706.07581).
- Non-inferiority and equivalence margins should be specified in advance and justified. The CONSORT extension requires reporting the margin and its rationale — [Piaggio et al. 2012, *JAMA*](https://doi.org/10.1001/jama.2012.87802) (title verified). Equivalence testing (TOST) is a practical way to claim "no meaningful difference" — [Lakens 2017, *Social Psychological and Personality Science*](https://doi.org/10.1177/1948550617697177).

### Inferences
- **The ledger plus project-wide correction is the minimum.** The critique's ledger (every variant ever compared, including crashed ones) is what makes Holm or BH meaningful. Holm suits "is this specific challenger better?" claims. BH suits a screening statement such as "which of these mechanisms look promising?" For an ISEF audience, report both columns and say which one each claim rests on.
- **Winner's curse correction in practice.** The best of ~16 development variants should be presumed to overstate its gain. Three remedies are available, from strongest to weakest.
  1. **Fresh-data re-estimation.** Score the selected variant only on data not used in any selection, for example as a pre-declared live-season shadow model. This is the only clean remedy.
  2. **Nested leave-one-winter-out.** For each outer test winter, run the whole selection procedure (which recipe, which calibrator) using only the other four winters. Then score the *procedure's* pick on the held-out winter. The outer-fold average estimates "how good is the selection procedure", not "how good is the winner". With 5 winters this is affordable for LightGBM and borderline for the NN on a laptop. A cheaper variant applies nested selection only to the calibrator and recipe choice, reusing cached fold predictions.
  3. **Shrinkage.** Report each challenger's ΔAP shrunk toward the ledger mean, for example by a simple empirical-Bayes normal–normal model across the ledger rows. Mark it as descriptive.
- **The 2024–25 winter is now "used".** It informed the endpoint, the model choice, the calibrator and the thresholds (critique, weakness 1). Dwork et al.'s point applies: repeated adaptive queries on one holdout erode its validity. Recht et al. suggest the erosion can be mild in large benchmarks. But with ~18 event days, each look at 2024–25 reveals proportionally much more. The defensible framing is that 2024–25 is development data.
- **The confirmatory/exploratory split as a document structure.** Research-grade write-ups typically separate (a) the pre-specified confirmatory analyses, with their registration date and commit, (b) pre-specified secondary analyses, and (c) exploratory analyses, labelled as hypothesis-generating. The project already has the machinery (timestamped protocols, hash-pinned scorer). What remains is presentation: every number in the paper or poster carries one of these three labels.
- **Registered-report style review.** ISEF has no registered-report track. The nearest equivalent is to send the dated protocol commit to a qualified outside reader (adult sponsor or mentor) before the holdout is scored, and keep their acknowledgement. That is a procedural suggestion only. The email itself is Connor's to write.
- **Margins need a substantive rationale (Piaggio).** The critique shows the 0.005 floor binds every time and v1's own two-seed ensemble fails it. Literature-backed options are effect preservation (a stated fraction of the established advantage over the reference) or a noise-based margin (a multiple of the measured seed SD). The choice is Connor's.

### Gaps
- **No atmospheric-science preregistration precedent found.** A search for preregistration or registered reports in AMS, AGU or EGU venues for ML weather studies returned nothing relevant. I cannot cite a field norm. The closest analogues are psychology (Nosek; Wagenmakers) and the ML pilot (NeurIPS 2020/21).
- Holm 1979 has no DOI. The JSTOR stable URL is given from memory and was not fetched.
- Cawley & Talbot's specific remedies (e.g., regularised model selection, nested CV) were not confirmed from the full text.

---

## Q3. Seed variance and model-selection noise (how many seeds, reporting, seed ensembles)

### Takeaway
Variance from data sampling, initialisation and hyperparameter search is comparable to typical published gains. Research-grade comparisons therefore randomise as many sources as possible, use several training runs per arm, and report distributions or intervals, not one run. Bouthillier et al.'s full recommendation (29 trainings per arm for their P(A>B) test) is out of reach on this laptop. A defensible reduced version is about 5 seeds per arm for the frozen recipe and any finalist, with seed variance carried into the intervals and the seed-ensemble reported separately.

### Cited Findings
- "Variance due to data sampling, parameter initialization and hyperparameter choice impact markedly the results", and "this variance is not negligible compared to typical published improvements" — [Bouthillier et al. 2021, "Accounting for Variance in Machine Learning Benchmarks", MLSys 2021](https://proceedings.mlsys.org/paper_files/paper/2021/hash/0184b0cd3cfb185989f858a1d9f5c1eb-Abstract.html); text read via [arXiv 2103.03098 (ar5iv)](https://ar5iv.labs.arxiv.org/html/2103.03098). Their recommendations, from the full text:
  - "As many sources of variation as possible should be randomized whenever possible": weight initialisation, data sampling, data augmentation and the whole hyperparameter search.
  - Decide with **P(A>B)**, the probability that A beats B in a single paired run. Compute a percentile-bootstrap CI. A result is "significant" if the CI's lower bound is above 0.5, and "meaningful" if its upper bound is above γ = 0.75.
  - For γ = 0.75, α = 0.05, β = 0.05, the minimum sample is **29 trainings**.
  - "Out-of-bootstrap should be favored instead of fixed held-out test sets."
  - Seed (initialisation) variance is smaller than data-sampling variance, but still substantial.
  - Report all methods within the significance bounds, not just the top one.
  - Adding more sources of variation to an imperfect estimator brings it closer to the ideal estimator; the abstract reports a 51× compute saving.
- In deep RL, reliable evaluation with few runs "cannot ignore the uncertainty in results". The authors advocate "interval estimates of aggregate performance", performance profiles, and robust aggregates such as the interquartile mean — [Agarwal et al. 2021, "Deep RL at the Edge of the Statistical Precipice", NeurIPS 2021 Outstanding Paper](https://arxiv.org/abs/2108.13264) (abstract read; their use of stratified bootstrap CIs is from the body, **not verified this session**).
- For comparing deep models across seeds, "almost stochastic dominance" compares whole score distributions rather than means — [Dror, Shlomov & Reichart 2019, ACL](https://doi.org/10.18653/v1/P19-1266) (title verified; method description from my knowledge).
- NeurIPS requires that "the factors of variability that the error bars are capturing should be clearly stated", that the method be explained and the assumptions given, and that it be clear whether bars are a standard deviation or a standard error ("It is OK to report 1-sigma error bars, but one should state it") — [NeurIPS Paper Checklist, item 7](https://neurips.cc/public/guides/PaperChecklist).
- Physical-science ML guidance emphasises reporting uncertainty in performance metrics: REFORMS has a "Metrics and uncertainty quantification" section — [Kapoor et al. 2024, *Science Advances*](https://doi.org/10.1126/sciadv.adk3452); [REFORMS site](https://reforms.cs.princeton.edu/).
- The critique measured five cached v1 seeds on the 2020 fold: AP 0.0683, 0.0563, 0.0612, 0.0636, 0.0535 (SD 0.0059). The reference seed 0 was the luckiest (`docs/research/critiques/statistics_preregistration.md`, weakness 6).

### Inferences
- **A reduced Bouthillier recipe for this laptop.**
  - *Seeds:* ≥ 5 seeds for v1 and for every finalist that might be named in a claim; ≥ 3 for screening variants. Randomise initialisation, minibatch order and any negative-row subsampling per seed. Hyperparameter search cannot be re-run per seed affordably, so say that its variance is not captured.
  - *Reporting:* mean ± SD across seeds (stating that it is an SD), the range, and the per-seed values in a table. The seed-ensemble AP is reported as a *separate* model, because averaging seeds changes the model and usually improves it. It does not estimate a single run's performance.
  - *Comparisons:* compare seed-averaged predictions, or seed-mean metrics, between arms, with the bootstrap interval carrying the seed term (Q1).
  - *P(A>B):* for a descriptive version, pair seed i of A with seed i of B on the same bootstrap resample of days and report the fraction of pairs where A wins, with its CI. With 5 × 5 pairs it is indicative only; Bouthillier's 29 is the reference.
- **Fix the reference model's lucky seed.** Comparing every challenger with seed 0 of v1, the luckiest of five on at least one fold, biases ΔAP against challengers. The research-grade reference is v1's seed mean (or seed ensemble), declared in advance.
- **Frozen live model versus "the recipe".** The live model is one frozen fit, which is correct for the live test. Claims about *the method* ("the physics recipe ranks onsets at about 500× the event rate") should cite the seed distribution, not the single frozen fit. Keeping the two claim types separate is a reporting standard, not a protocol change.
- **Compute budget note.** On the 5.8 GB laptop, 5 seeds × 5 folds × the NN may be most of a Colab session. Seeds for LightGBM are cheap (`seed`, `bagging_seed`, `feature_fraction_seed`).

### Gaps
- No source gives a minimum seed count for rare-event weather ML specifically. Five is a pragmatic compromise, not a cited number.
- Agarwal et al.'s exact bootstrap scheme and Dror et al.'s significance thresholds were not re-read.

---

## Q4. Metric choice for rare events (AP vs interpolated PR-AUC, matched-alarm-rate CSI/ETS, Brier and reliability with few positives, precision at a fixed alarm rate, area under the performance diagram, event-based and time-tolerant verification)

### Takeaway
The diagnostic report already covers AP lift, top-k precision, partial AUC, CORP, SEDI and the performance diagram. The research-grade additions are mostly about estimator details and the unit of verification: compute AP with the step estimator and never by linear interpolation in PR space; treat "area under the performance diagram" as AP under another name, with its known caveats; compare categorical scores only at matched bias or alarm rate, against a stated ceiling; and attach sampling uncertainty to Brier skill and reliability diagrams, which need hundreds of cases per bin. Report event-level (onset and alert-object) verification next to station-hour scores, with any time tolerance fixed in advance and kept secondary.

### Cited Findings

**AP and PR-curve estimation**
- PR curves and ROC curves are linked one-to-one: a curve dominates in ROC space if and only if it dominates in PR space. But **linear interpolation between PR points is incorrect** and overstates the area. The achievable PR curve between two points is non-linear — [Davis & Goadrich 2006, ICML](https://doi.org/10.1145/1143844.1143874) (title verified; content from my knowledge of the paper).
- AUC-PR estimators differ (lower trapezoid, average precision, interpolated median and others), and small-sample intervals often miss their nominal coverage — [Boyd et al. 2013](https://doi.org/10.1007/978-3-642-40994-3_29) (see Q1 caveat).
- PR plots are more informative than ROC plots on imbalanced data — [Saito & Rehmsmeier 2015, *PLOS ONE*](https://doi.org/10.1371/journal.pone.0118432).
- scikit-learn's `average_precision_score` uses the step-function estimator; trapezoidal PR-AUC "can be too optimistic" (quoted in the project's diagnostic report from the [scikit-learn docs](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html)).

**Area under the performance diagram (AUPD)**
- The performance diagram plots success ratio (1 − FAR, i.e. precision) against POD (recall), with bias and CSI as isolines — [Roebber 2009, *Weather and Forecasting*](https://doi.org/10.1175/2008WAF2222159.1).
- The area under the performance-diagram curve is the same quantity as the area under the PR curve, i.e. AP. A Warn-on-Forecast ML study gives its weighted-average formula and notes that its minimum equals the base rate — [arXiv 2012.00679](https://arxiv.org/pdf/2012.00679); also discussed in the ML tutorial [Chase et al. 2022, *Weather and Forecasting*](https://doi.org/10.1175/WAF-D-22-0070.1) ([arXiv 2204.07492](https://arxiv.org/abs/2204.07492)). Both points come from a search-result summary of those papers, not a line-by-line read: **partly UNVERIFIED**.
- Caveat: performance diagrams and CSI "may produce misleading results" when used to evaluate *overall predictive performance* rather than discrimination — ["A User-Focused Approach to Evaluating Probabilistic and Categorical Forecasts", arXiv 2311.18258](https://arxiv.org/abs/2311.18258) (abstract read; authors and journal venue not confirmed in this session, **UNVERIFIED**; I believe it is Loveday, Taggart & Khanarmuei, Bureau of Meteorology).

**Ceilings and baselines for rare-event categorical scores**
- "Practically perfect" hindcasts (a smoothed version of the observed events) define the maximum CSI a forecaster could reasonably reach under the forecast's constraints, and a minimum CSI that counts as skilful — [Hitchens, Brooks & Kay 2013, *Weather and Forecasting*](https://doi.org/10.1175/WAF-D-12-00113.1) (abstract read).
- The extreme dependency score family was built to stay non-trivial as base rates fall — [Stephenson et al. 2008, *Meteorological Applications*](https://doi.org/10.1002/met.53). SEDI and the base-rate dependence of CSI and ETS are covered in the diagnostic report.

**Probabilistic scores with few positives**
- Brier and Brier skill sampling variances have analytic estimators. The BSS against climatology is a *biased* estimator, and with infrequent events "a few hundred forecast–observation pairs" are needed to establish skill — [Bradley et al. 2008](https://doi.org/10.1175/2007WAF2007049.1).
- Reliability diagrams are hard to read because of binning and uneven forecast distributions. **Consistency bars** from resampling show "how likely the observed relative frequencies are under the assumption that the predicted probabilities are reliable" — [Bröcker & Smith 2007, *Weather and Forecasting*](https://doi.org/10.1175/WAF993.1) (abstract read).
- Strictly proper scoring rules (log, Brier) reward honest probabilities. AP and CSI are not proper scores for probabilities — [Gneiting & Raftery 2007, *JASA*](https://doi.org/10.1198/016214506000001437).
- For evaluating uncertainty estimates from neural networks in environmental science, Haynes et al. recommend "four evaluation graphics and eight evaluation scores", demonstrated on a convection classification task — [Haynes et al. 2023, *AIES*](https://doi.org/10.1175/AIES-D-22-0061.1) (abstract read; the specific graphics and scores were not listed in the abstract).

**Event-based and time-tolerant verification**
- Warning verification counts events and warnings, not grid boxes or hours. Barnes et al. separate false alarms from "close calls", near-misses in space or time — [Barnes et al. 2007, *Weather and Forecasting*](https://doi.org/10.1175/WAF1031.1). Long-term tornado-warning metrics are computed per warning and per event — [Brooks & Correia 2018, *Weather and Forecasting*](https://doi.org/10.1175/WAF-D-18-0120.1) (titles verified; content from my knowledge of the papers).
- Neighbourhood ("fuzzy") verification gives credit for near-misses within a spatial or temporal window and reduces the double penalty — [Ebert 2008, *Meteorological Applications*](https://doi.org/10.1002/met.25). An intercomparison of spatial verification methods sorts them into neighbourhood, scale-separation, features-based and field-deformation families — [Gilleland et al. 2009, *Weather and Forecasting*](https://doi.org/10.1175/2009WAF2222269.1).

### Inferences
- **Name AP consistently and state the estimator.** Because AUPD equals AP, a judge from a meteorology background may know it as "area under the performance diagram". Say so once, state "step-function (non-interpolated) estimator, scikit-learn `average_precision_score`", and never compute it from a linearly interpolated curve (Davis & Goadrich).
- **Precision at a fixed alarm rate.** This is the operational counterpart of top-k precision: fix alarms per 10,000 station-hours, or equivalently frequency bias B. It is the matched-alarm-budget comparison and the natural bridge to the matched-FAR comparison with NWS Snow Squall Warnings. Report it with Wilson intervals for precision (Q5), with the CSI ceiling 1/B, and, if feasible, with a Hitchens-style practically-perfect ceiling: smooth the observed onsets in time at each station and score that as a "forecast". The ceiling turns "CSI 0.033" into a fraction of what is achievable.
- **Brier skill and reliability need uncertainty bars.** With 18–61 positive rows per winter at 60 min, Bradley et al.'s "few hundred pairs" warning applies to the positive rows. Every BSS should carry an interval: their analytic one, cross-checked with the cluster bootstrap, since their formula assumes independent pairs. Every reliability diagram should carry Bröcker–Smith consistency bars, or the CORP bands described in the diagnostic report.
- **Event-level verification as a co-primary view, not a replacement.**
  - *Onset POD:* an onset counts as detected if any issuance in a pre-declared window before it exceeds the operating threshold.
  - *Alert-object FAR:* merge consecutive alarms at a station into one alert; an alert verifies if an onset follows within its window.
  - *Lead time:* from first alarm to onset, with misses scored as zero.

  These match how warnings are verified (Barnes; Brooks & Correia) and how a judge thinks.
- **Time tolerance needs a firewall.** A tolerance window (for example ±30 min) is a neighbourhood method (Ebert). It changes what counts as a hit, so it must be (a) fixed before scoring, (b) reported beside the strict score, and (c) never used to relabel. This restates the frozen-label rule. Report a small grid of tolerances (0, 15, 30 min) so no single window looks chosen.
- **Station-hour versus event weighting.** Station-hour AP gives long-lasting or multi-station events more weight. Onset-level metrics weight each onset once, and event-day-level metrics weight each storm once. Showing all three exposes whether a few big days drive the result; the critique found that the top two days carry 34–50% of a winter's onsets.

### Gaps
- I could not confirm the authors or venue of arXiv 2311.18258, or read Chase et al.'s exact AUPD text.
- I found no published guidance on time-tolerant matching specifically for snow-squall or visibility-onset nowcasts. The window lengths above are illustrative.

---

## Q5. Label noise and its effect on evaluation; correcting metrics; human audit protocols (Cohen's kappa, Wilson intervals)

### Takeaway
With label precision of roughly 0.62–0.84, a forecaster that detected every real squall perfectly would still score well below AP = 1 against the labels. The ceiling is roughly label precision × label recall. Noise that does not depend on the model's score dilutes both models' measured skill and shrinks the differences between them, which costs power but does not by itself flip a paired comparison. Noise that correlates with the inputs (fog, blowing snow, sensor artefacts) can flip comparisons, because one model can learn the labelling process. Research-grade practice measures label precision *and* recall with a blinded, two-rater audit, reports agreement as kappa with raw agreement, gives proportions with Wilson intervals, and reports metrics both as measured and corrected for noise, with a high-confidence-label sensitivity analysis.

### Cited Findings
- Survey of how label noise affects classifiers and their evaluation, with a taxonomy of noise mechanisms: completely random, class-dependent, and feature- or instance-dependent — [Frénay & Verleysen 2014, *IEEE TNNLS*](https://doi.org/10.1109/TNNLS.2013.2292894) (title verified).
- ROC and PR curves measured against noisy or partly unlabelled positives are biased. They "can be corrected with the knowledge of class priors"; when some labelled positives are actually negative, the correction also needs "the proportion of noisy examples in the labeled positives" — [Jain, White & Radivojac 2017, arXiv:1702.00518](https://arxiv.org/abs/1702.00518) (abstract read; an AAAI-17 version is listed on the authors' site, [PDF](https://www.ccs.neu.edu/home/radivojac/papers/jain_aaai_2017.pdf), venue **not confirmed**).
- Classifier error rates and confusion matrices can be estimated from noisy test labels if the labeller's precision and recall are known — [Lam & Stork 2003, "Evaluating Classifiers by Means of Test Data with Noisy Labels", IJCAI](https://ijcai.org/proceedings/2003/76) (title and venue from the search result; authors recalled, **UNVERIFIED**).
- The classical correction for an imperfect test (true prevalence from apparent prevalence, given sensitivity and specificity) is the Rogan–Gladen estimator — [Rogan & Gladen 1978, *American Journal of Epidemiology*](https://doi.org/10.1093/oxfordjournals.aje.a112510).
- Label errors in test sets can reorder model rankings — [Northcutt, Athalye & Mueller 2021, "Pervasive Label Errors in Test Sets Destabilize Machine Learning Benchmarks", arXiv:2103.14749](https://arxiv.org/abs/2103.14749) (arXiv ID and venue from memory, page not fetched, **UNVERIFIED**). The diagnostic report already cites Northcutt et al.'s confident learning (JAIR 2021) for triage.
- Ranking objectives are robust to class-conditional noise but not to instance-dependent noise (Menon et al. 2015, cited in the diagnostic report).

**Agreement and proportions**
- Cohen's kappa corrects raw agreement for chance — [Cohen 1960](https://doi.org/10.1177/001316446002000104). Fleiss' kappa extends it to more than two raters — [Fleiss 1971](https://doi.org/10.1037/h0031619). The common verbal benchmarks ("moderate", "substantial") are from [Landis & Koch 1977, *Biometrics*](https://doi.org/10.2307/2529310) and are arbitrary conventions.
- **Kappa paradoxes:** with very unbalanced categories, high raw agreement can coexist with low kappa — [Feinstein & Cicchetti 1990, *J Clin Epidemiol*](https://doi.org/10.1016/0895-4356(90)90158-L). Gwet's AC1 is an alternative that is more stable under high agreement — [Gwet 2008, *BJMSP*](https://doi.org/10.1348/000711006X126600).
- Sample-size requirements and interpretation for kappa reliability studies — [Sim & Wright 2005, *Physical Therapy*](https://doi.org/10.1093/ptj/85.3.257) (title verified; their tables not reproduced here).
- For a binomial proportion such as label precision from an audit, the Wald interval performs poorly. Wilson (or Agresti–Coull, or Jeffreys) intervals are recommended — [Brown, Cai & DasGupta 2001, *Statistical Science*](https://doi.org/10.1214/ss/1009213286); original method in [Wilson 1927, *JASA*](https://doi.org/10.1080/01621459.1927.10502953).

### Inferences
- **The ceiling (my derivation, under the simplifying assumption that label errors are independent of the forecast score).** Let q be label precision (the share of labelled onsets that are real squalls) and r be label recall (the share of real squalls that got labelled).
  - A perfect real-squall forecaster ranks all real squalls first. Only a fraction r of those carry a label, so its measured precision at the top is ≈ r.
  - It never ranks the false labels (a fraction 1 − q of all labels) above non-events, so its measured recall tops out near q.
  - Its measured AP is therefore ≈ q × r, plus a tiny base-rate term.
  - Example: q = 0.7 and r = 0.8 give a ceiling near 0.56. SquallNet's AP of about 0.04 is far below that, so noise does not explain the low absolute AP. The ceiling is worth stating so judges see the scale.
- **Effect on comparisons.** Under score-independent noise, both models' measured precision curves are scaled by about r and diluted by the false labels in about the same way. ΔAP shrinks toward zero (less power) but keeps its sign. Under instance-dependent noise, a model that keys on fog or blowing-snow signatures gains on false labels. The diagnostic report's fast-fall (high-confidence) re-scoring is the right sensitivity. A research-grade write-up reports the primary comparison on (a) all labels and (b) high-confidence labels, and says whether the sign agrees.
- **Correction recipe (secondary, descriptive).** With audited estimates of q and r, compute corrected precision ≈ (measured precision − f)/(r − f), where f is the false-label rate among truly negative rows (≈ 0 at this base rate, so corrected ≈ measured/r). Corrected recall ≈ measured recall / q, capped at 1. This is the Rogan–Gladen logic, generalised to PR curves by Jain et al. Report corrected metrics only with intervals that propagate the audit uncertainty in q and r: bootstrap the audit sample together with the days. Never use corrected metrics for a decision unless that was declared in advance.
- **Audit protocol elements that make it research grade.** These are generic procedure elements, not the project's registered protocol, which Connor writes.
  1. **Sampling frame:** random samples from strata defined *before* looking: labelled onsets (for q); near-miss visibility drops that were not labelled and high-scoring "false alarms" (for r, since recall can only be estimated by inspecting unlabelled cases); and a small random set of ordinary hours (to confirm f ≈ 0). Weight the strata back to the population when estimating q and r.
  2. **Blinding:** raters see radar, METAR and camera evidence but not the label, model scores, or which stratum a case came from.
  3. **Two independent raters,** at least for a subset. Report raw agreement, Cohen's kappa, and Gwet's AC1 (because one category dominates, kappa can mislead, per Feinstein & Cicchetti). Resolve disagreements by discussion afterwards and keep the pre-discussion ratings.
  4. **Written decision criteria** fixed before rating, with an "uncertain" category recorded rather than forced.
  5. **Intervals:** Wilson intervals for q and r. Rough precision targets (my arithmetic, Wald approximation near p = 0.7): n = 50 gives about ±0.13, n = 100 about ±0.09, n = 200 about ±0.06. Kappa needs its own sample-size check (Sim & Wright tables).
  6. **Holdout rule:** none of this touches 2025–26 (CLAUDE.md fair-test rule). Audits use development winters only.
- **Who rates.** A human audit by Connor plus a second rater (a meteorologist mentor, or a trained peer) is the standard. An AI system as a "rater" would not count as independent human agreement, and should not be presented as one.

### Gaps
- No published correction formula for **average precision** specifically under instance-dependent noise was found. Jain et al. cover ROC and PR under class-conditional assumptions.
- Authors of the IJCAI 2003 paper and the Northcutt 2021 arXiv ID were not confirmed in this session.
- No snow-squall or visibility-label audit studies with published kappa values were found to benchmark against.

---

## Q6. Reproducibility and reporting (ML checklists, REFORMS, leakage, model cards, datasheets, publishing the event catalog, AMS data norms)

### Takeaway
The current consensus for ML-based science is a structured checklist (REFORMS: 32 items in 8 sections), an explicit leakage audit (Kapoor & Narayanan's 8 leakage types), and standard documentation artefacts: a model card for the frozen model, a datasheet for the event catalog, and a versioned, DOI-bearing archive of code and catalog with a licence and a data-availability statement. TRIPOD+AI (clinical prediction) is the closest reporting guideline for a validated risk model and maps well onto a nowcast. AMS journals require an availability statement but not open data.

### Cited Findings

**Checklists and leakage**
- **REFORMS:** 32 items across 8 sections: study design; computational reproducibility; data quality; data preprocessing; modeling; data leakage; metrics and uncertainty quantification; generalizability — [Kapoor et al. 2024, *Science Advances*](https://doi.org/10.1126/sciadv.adk3452); [REFORMS site](https://reforms.cs.princeton.edu/) (site read; the item-level checklist file was not opened).
- **Leakage:** data leakage affected at least 294 papers across 17 fields. The authors give a taxonomy of **eight leakage types** and propose "model info sheets" to catch them before publication — [Kapoor & Narayanan 2023, *Patterns*](https://doi.org/10.1016/j.patter.2023.100804). The 2022 preprint gave 329 papers ([arXiv 2207.07048](https://arxiv.org/abs/2207.07048)), and the project site later reports larger counts ([reproducible.cs.princeton.edu](https://reproducible.cs.princeton.edu/)). Cite 294/17 for the published paper.
- **NeurIPS checklist:** limitations (item 2); "some reasonable avenue for reproducibility" (item 4); code and data with "the exact commands and environment" (item 5); error-bar requirements (item 7, see Q3); compute, including whether "the full project needed more compute than the reported experiments", i.e. failed or preliminary runs (item 8) — [NeurIPS Paper Checklist](https://neurips.cc/public/guides/PaperChecklist).
- The NeurIPS 2019 reproducibility programme report — Pineau et al. 2021, *JMLR* 22(164):1–20 (**UNVERIFIED**: not fetched this session; expected URL jmlr.org/papers/v22/20-303.html).
- **TRIPOD+AI:** updated reporting guidance for prediction models using regression or machine learning — [Collins et al. 2024, *BMJ*](https://doi.org/10.1136/bmj-2023-078378) (title verified).
- Common evaluation pitfalls in a small-data ML field (medical imaging) and remedies — [Varoquaux & Cheplygina 2022, *npj Digital Medicine*](https://doi.org/10.1038/s41746-022-00592-y) (abstract read).

**Documentation artefacts**
- **Model cards:** short documents reporting a model's intended use, evaluation conditions, performance across relevant groups and limitations — [Mitchell et al. 2019, FAT*](https://doi.org/10.1145/3287560.3287596).
- **Datasheets for datasets:** a question set covering motivation, composition, collection process, preprocessing and labelling, uses, distribution and maintenance — [Gebru et al. 2021, *CACM*](https://doi.org/10.1145/3458723).
- **FAIR principles** (findable, accessible, interoperable, reusable): persistent identifiers, rich metadata, a clear licence — [Wilkinson et al. 2016, *Scientific Data*](https://doi.org/10.1038/sdata.2016.18).
- **Software citation:** software should be citable, with persistent identifiers and version-specific citations — [Smith et al. 2016, *PeerJ CS*](https://doi.org/10.7717/peerj-cs.86) (title verified).
- **Zenodo versioning:** each new version is a separate record with "separate metadata, files and persistent identifier", linked to all other versions. Citing a specific version guarantees its files do not change — [Zenodo help: manage versions](https://help.zenodo.org/docs/deposit/manage-versions/). The "concept DOI" for all versions is not described on that page.

**Atmospheric-science norms**
- AMS journals require an **availability statement** describing where data and software are and how they can be reused. Data need not be open, but unavailability must be explained in good faith. Embargoes are discouraged and need Editor approval — [AMS availability statement examples](https://ametsoc.org/ams/publications/author-information/formatting-and-manuscript-components/availability-statement-examples); [AMS data and software guidelines background](https://www.ametsoc.org/index.cfm/ams/publications/ethical-guidelines-and-ams-policies/data-policy-and-guidelines/data-and-software-guidelines-background). The AMS site returned HTTP 403 to direct fetch, so these points come from search-result summaries: **partly UNVERIFIED**.
- Benchmark datasets for atmospheric ML should come with defined tasks, metrics, baselines and documentation so methods can be compared quantitatively — [Dueben et al. 2022, *AIES*](https://doi.org/10.1175/AIES-D-21-0002.1); a worked example is [WeatherBench, Rasp et al. 2020, *JAMES*](https://doi.org/10.1029/2020MS002203) (titles verified; content from my knowledge).
- AIES-community guidance on ML evaluation and interpretation: [McGovern et al. 2019, *BAMS*](https://doi.org/10.1175/BAMS-D-18-0195.1); [Ebert-Uphoff & Hilburn 2020, *BAMS*](https://doi.org/10.1175/BAMS-D-20-0097.1); trustworthy-AI concerns in [McGovern et al. 2022, *Environmental Data Science*](https://doi.org/10.1017/eds.2022.5); and the operational ML tutorial [Chase et al. 2022](https://doi.org/10.1175/WAF-D-22-0070.1).

### Inferences
- **Leakage audit tailored to this project.** Go through Kapoor & Narayanan's eight types and record a yes/no with evidence for each. The SquallNet-specific risks to check:
  - *temporal leakage:* any feature computed with data after issuance time, e.g., IEM 1-minute back-fills or HRRR analyses used where forecasts should be;
  - *non-independence between train and test:* the same storm spanning the boundary between two winters is unlikely, but neighbouring stations on the same day within a split is expected and handled by day blocks;
  - *preprocessing on the full dataset:* scalers, Platt maps or feature selection fitted across winters;
  - *label-definition tuning on evaluation data:* the 2024–25 uses already disclosed;
  - *baseline leakage:* SSP or HRRR VIS computed from fields valid after issuance.

  REFORMS has a leakage section expecting exactly this justification.
- **Model card for the frozen model:** intended use (0–3 h guidance, not warnings); training/calibration/gate winters; region; inputs and their latency; the metrics with intervals and seed spread; known failure modes from the error anatomy; label-noise caveat; and the hash. The card is a factual document; interpretations and limitations wording in the paper stay Connor's.
- **Datasheet for the event catalog**, the "reusable catalog" ISEF criterion, answering Gebru's sections:
  - how onsets are defined (label version and hash);
  - station list and period;
  - known biases (label precision and its audit interval, fog and blowing-snow confusions, station outages);
  - the fields per event;
  - what it should not be used for;
  - the maintenance plan.
- **Publishing the catalog:**
  - archive it on Zenodo as a versioned record, with the code release tagged at the same commit;
  - give it a licence (CC BY 4.0 is the common choice for data; MIT or BSD for code);
  - add a `CITATION.cff` file and a README with a data dictionary;
  - cite the version DOI in the paper.

  The **2025–26 holdout portion and any live-season outcomes should not be published until after they have been scored once**, to avoid any appearance of post-hoc access. Publishing is a public, hard-to-undo action and needs Connor's explicit OK each time (global CLAUDE.md).
- **Reproduction package.** NeurIPS item 5 and REFORMS "computational reproducibility" both ask for exact commands and environment. The project already has `docs/isef/` reproduction runs; the missing pieces flagged in the critique are dev scripts living outside the repo and untracked result files. Pin `requirements.txt` with hashes, record the Python version, and give one command per reported number.
- **Compute disclosure.** NeurIPS item 8 asks for compute including failed and preliminary runs. Listing the stopped `v1@5` and the round-1/round-2 variants in the ledger doubles as this disclosure.
- **Upstream data terms.** ASOS observations via IEM, HRRR and LAMP are publicly available. Before attaching a licence to derived products, check each source's stated terms. I did not verify them (see Gaps).

### Gaps
- REFORMS item-level wording was not read; only the section structure was confirmed.
- The exact AMS data policy text could not be fetched (HTTP 403).
- Licence and redistribution terms for IEM ASOS 1-minute data, HRRR (AWS Open Data) and LAMP were not checked in this session.
- Pineau et al. 2021 was not fetched.

---

## Q7. Ablations and attribution needed to claim "physics inside the model helps"

### Takeaway
"Physics helps" is a causal claim about a model component, so it needs controlled ablations. Remove or replace one physics element at a time at matched capacity, training and tuning budget, with several seeds per arm and the same paired cluster-bootstrap test. It should also be checked where physics is supposed to pay off: data efficiency, out-of-distribution transfer and physical consistency, not just in-distribution AP. Feature-attribution plots are supporting evidence, not proof.

### Cited Findings
- Missing or inadequate ablations, which leave the source of an empirical gain unexplained, are a recognised "troubling trend" in ML papers — [Lipton & Steinhardt 2019, *Queue*](https://doi.org/10.1145/3317287.3328534) (title verified; content from my knowledge).
- Theory-guided data science proposes that scientific consistency is an evaluation criterion alongside accuracy, and that theory-guided models should generalise better with less data — [Karpatne et al. 2017, *IEEE TKDE*](https://doi.org/10.1109/TKDE.2017.2720168). Survey of ways to integrate scientific knowledge into ML for environmental systems — [Willard et al. 2022, *ACM Computing Surveys*](https://doi.org/10.1145/3514228). Weather and climate case studies — [Kashinath et al. 2021, *Phil. Trans. R. Soc. A*](https://doi.org/10.1098/rsta.2020.0093). (Titles verified; content from my knowledge.)
- Enforcing analytic physical constraints in neural networks, compared directly against unconstrained and penalised variants — [Beucler et al. 2021, *Physical Review Letters*](https://doi.org/10.1103/PhysRevLett.126.098302).
- Physically motivated input transformations improve generalisation to climates outside the training distribution. The test is training in one climate and testing in another — [Beucler et al. 2024, "Climate-invariant machine learning", *Science Advances*](https://doi.org/10.1126/sciadv.adj7250) (title verified; content from my knowledge).
- Interpretation methods (permutation importance, partial dependence, ALE, SHAP) help show whether learned relationships are physically plausible — [McGovern et al. 2019, *BAMS*](https://doi.org/10.1175/BAMS-D-18-0195.1); evaluation and interpretation practice for meteorological neural networks — [Ebert-Uphoff & Hilburn 2020, *BAMS*](https://doi.org/10.1175/BAMS-D-20-0097.1).
- From the project's own development runs (diagnostic report): tuned LightGBM with monotone constraints scored AP 0.051 at 180 min, against 0.053 for unconstrained tuned LightGBM. That is a de facto one-factor ablation showing monotonicity costs little. Separately, tuned LightGBM led v1 by +0.015 at 180 min (CI −0.0004 to +0.031).

### Inferences
- **A one-factor ablation ladder.** Each arm changes one thing from v1 and keeps inputs, training winters, calibrator and tuning budget fixed; ≥ 3–5 seeds per arm; compared to v1's seed mean with the paired cluster bootstrap (Q1) and logged in the ledger (Q2):
  1. remove monotonicity constraints on the ingredient curves (same architecture);
  2. replace the SSP-structured ingredient terms with an unconstrained MLP of matched parameter count on the same inputs;
  3. remove the learned trigger term (ingredients only);
  4. trigger only (no ingredient terms);
  5. replace learned ingredient curves with the fixed NWS SSP formula, plus a learned trigger.

  The physics-free comparators that already exist (tuned LightGBM, unconstrained) give the upper reference.
- **Matched capacity and budget are the crux.** If the unconstrained arm gets less tuning, more seeds or fewer epochs than the physics arm, the ablation is confounded. Record parameter counts and tuning trials per arm, as the NeurIPS compute item and REFORMS "modeling" ask.
- **Where physics should help, test there.**
  - *Data efficiency:* train each arm on 1, 2 and 3 training winters and plot AP lift against training size. Theory-guided models are expected to degrade more slowly (Karpatne).
  - *Out-of-distribution transfer:* region-held-out or warm-versus-cold-winter splits within development data (the Beucler 2024 logic). Never use the 2025–26 holdout for this.
  - *Physical consistency:* count monotonicity violations, or implausible responses such as higher squall risk with less low-level instability, under input sweeps for the unconstrained arms. This is a metric that physics-constrained arms pass by construction, so present it as a property, not a test win.
  - *Calibration transfer across winters:* the diagnostic report found that cross-winter calibration, not ranking, is v1's main weakness. If physics structure is claimed to help generalisation, this is the place to show it.
- **Expected statistical outcome (from Q1's power arithmetic).** Ablation differences on the order of 0.005–0.015 AP will usually be "no detectable difference". A research-grade claim may then be framed as equivalence or non-inferiority (TOST with a pre-justified margin, per Lakens and Piaggio). For example: "physics constraints cost no detectable accuracy while guaranteeing physical consistency and interpretability". That is weaker than "physics helps accuracy", but defensible. Whether to frame it that way is Connor's decision.
- **Attribution as corroboration.** ALE curves of the unconstrained arms compared with v1's learned ingredient curves (as proposed in the diagnostic report), and permutation importance under the day-block scheme, show *what* each arm uses. They cannot by themselves establish that physics structure caused a performance difference.

### Gaps
- No published ablation protocol specific to SSP-style ingredient models or snow-squall nowcasting was found.
- Lipton & Steinhardt, Karpatne, Willard, Kashinath and Beucler (2024) were verified by DOI and title only. Their content here is from my prior knowledge and was not re-read this session.
