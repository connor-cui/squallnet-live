AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Screening many method combinations without overfitting five development winters

Scope: how SquallNet-Live should design the experiments that screen candidate components, gain statistical power or fresh evaluation data, discount exploratory wins, and fit the work on a CPU laptop plus free Colab. This builds on `docs/research/reports/SquallNet audit and literature review.md` (upgrade items 8–11, the round-3 paragraph) and `docs/research/research_notes/SquallNet audit and literature review/research_grade_standards.md` (Q1–Q3 already cover Holm/BH, Cawley & Talbot, Bouthillier, seed counts, DM/HLN tests; they are not repeated here). Procedures and options only. Margins, decision rules, holdout rules and protocol wording are Connor's to choose and write. Numbers marked "AI arithmetic" come from summary figures in the audit, not from any data run, and should be redone by Connor with a recorded script. No sealed data, live log or real-data script was opened or run for these notes; `results/challengers/compare_round3.json` was not read.

## Q1. Screening many combinations cheaply and honestly

### Takeaway
For toggle-able components, a two-level fractional factorial beats both one-at-a-time ablation and an adaptive "try the next idea" loop. Every fit then informs every main effect, so seed noise in each effect estimate shrinks for free. It does not shrink day-sampling noise, which stays the binding limit (~0.005–0.0075 AP SE for similar recipes). Bandit methods such as successive halving and Hyperband suit hyperparameters with a meaningful low-fidelity signal. For method components they are best used only to drop clear losers ("racing"), never to crown winners. All tests from all rounds belong in one ledger: an exploratory screen controlled by FDR (BH, or an online FDR rule because rounds are adaptive), then a small confirmatory family on fresh data controlled by FWER through a fixed sequence or graphical gatekeeping.

### Cited Findings
**Factorial and fractional factorial designs**
- Collins, Dziak & Li compare four ways to study several factors: complete factorial, fractional factorial, individual experiments and single-factor ("comparative treatment") designs. Complete and fractional factorials are balanced, so "each main effect uses all subjects". For k = 6 factors at d = 0.2, the individual-experiments approach needed N = 4,728, the single-factor design 2,758, the complete factorial 832 and a Resolution IV half fraction 800 — [Collins, Dziak & Li 2009, *Psychological Methods* 14(3):202–224, doi:10.1037/a0015826](https://doi.org/10.1037/a0015826); full text read at [PMC2796056](https://pmc.ncbi.nlm.nih.gov/articles/PMC2796056).
- Same source: in one-at-a-time and single-factor designs, each main effect is aliased with every interaction involving that factor. A fractional factorial is acceptable when "main effects and scientifically important interactions" are aliased only with effects that "can be assumed to be negligible". The authors rely on the effect-sparsity and hierarchical-ordering heuristics, applied only when theory or prior work is unavailable. Resolution III aliases main effects with two-way interactions. Resolution IV keeps main effects clear of two-way interactions. In their simulation (6 factors, N = 320), Resolution IV and VI estimates were close to truth, while Resolution III produced a spurious significant effect — [same, PMC2796056](https://pmc.ncbi.nlm.nih.gov/articles/PMC2796056).
- Same source, cost model: when condition (arm) costs are high relative to subject costs, single-factor designs become most economical once condition costs exceed roughly 20× subject costs for large effects. For small effects, fractional factorials stayed cheaper until the ratio "substantially exceeded 100" — [same](https://pmc.ncbi.nlm.nih.gov/articles/PMC2796056).
- The Multiphase Optimization Strategy (MOST) separates an **optimization phase**, in which components are screened in their own experiment, from an **evaluation phase**, in which the assembled package is tested once in a classical confirmatory trial — [Collins, Murphy & Strecher 2007, *Am J Prev Med* 32(5S):S112–S118, doi:10.1016/j.amepre.2007.01.022](https://doi.org/10.1016/j.amepre.2007.01.022) (abstract via [PubMed 17466815](https://pubmed.ncbi.nlm.nih.gov/17466815/)). Related MOST papers say a factorial is often the most efficient design for the optimization phase (secondary statement in search results; full text not read).
- In unreplicated factorials, effect significance can be judged with Lenth's pseudo standard error, a robust estimate of the error built from the many small contrasts — [Lenth 1989, *Technometrics* 31(4):469–473, doi:10.1080/00401706.1989.10488595](https://doi.org/10.1080/00401706.1989.10488595) (bibliographic record and secondary descriptions only; implemented in the R package `unrepx`).
- Functional ANOVA decomposes a performance surface into main effects and interactions of hyperparameters, which supports an additive-effects view of configuration spaces — [Hutter, Hoos & Leyton-Brown 2014, ICML, PMLR 32:754–762](https://proceedings.mlr.press/v32/hutter14.html).

**Bandit and racing methods**
- Successive halving casts hyperparameter optimization as non-stochastic best-arm identification. It uses the iterative nature of learners: it allocates budget to many configurations, then repeatedly discards the worse half — [Jamieson & Talwalkar 2016, AISTATS, PMLR 51:240–248](https://proceedings.mlr.press/v51/jamieson16.html).
- Hyperband hedges over how aggressively to halve. The resource can be "iterations, data samples, or features". It reports over an order-of-magnitude speed-up over Bayesian optimization on deep-learning and kernel problems — [Li et al. 2018, *JMLR* 18(185):1–52](https://jmlr.org/papers/v18/16-558.html).
- Racing (iterated F-race in `irace`) evaluates candidates instance by instance and eliminates statistically inferior ones. Its "elitist racing" ensures the configurations returned "are also those evaluated in the highest number of training instances" — [López-Ibáñez et al. 2016, *Operations Research Perspectives* 3:43–58, doi:10.1016/j.orp.2016.09.002](https://doi.org/10.1016/j.orp.2016.09.002).
- A broad HPO review covers grid and random search, Bayesian optimization, Hyperband and racing, with guidance on performance evaluation and nesting HPO inside resampling — [Bischl et al. 2023, *WIREs Data Mining Knowl. Discov.* 13:e1484, doi:10.1002/widm.1484](https://doi.org/10.1002/widm.1484) (scope from abstract; the noise and multi-fidelity sections were not read).

**ML-methodology evidence on budgets and sources of gains**
- "Show your work": report the **expected validation performance of the best model as a function of computation budget** (number of hyperparameter trials). Several published comparisons would have reversed with more or less compute — [Dodge et al. 2019, EMNLP-IJCNLP, ACL D19-1224](https://aclanthology.org/D19-1224/). A follow-up argues their estimator is biased and derives an unbiased one — [Tang et al. 2020, "Showing Your Work Doesn't Always Work", arXiv:2004.13705](https://arxiv.org/abs/2004.13705) (abstract-level).
- With large-scale tuning applied equally, standard LSTMs beat newer architectures. Gains credited to architectures were partly differences in tuning budget — [Melis, Dyer & Blunsom 2018, ICLR, arXiv:1707.05589](https://arxiv.org/abs/1707.05589).
- One of four "troubling trends" in ML scholarship is "failure to identify the sources of empirical gains", for example crediting architecture changes when the gain came from hyperparameter tuning — [Lipton & Steinhardt 2019, *ACM Queue* (Research for Practice)](https://queue.acm.org/detail.cfm?id=3328534); [arXiv:1807.03341](https://arxiv.org/abs/1807.03341).

**Sequential testing and multiplicity across rounds**
- Alpha spending: a function α*(t) sets how fast the type-I error is spent over interim looks, so the number and timing of looks need not be fixed in advance — [Lan & DeMets 1983, *Biometrika* 70(3):659–663, doi:10.2307/2336502](https://doi.org/10.2307/2336502).
- Alpha-investing tests hypotheses one at a time. Each rejection earns back budget for later tests, and the procedure controls mFDR — [Foster & Stine 2008, *JRSS-B* 70(2):429–444](https://ideas.repec.org/a/bla/jorssb/v70y2008i2p429-444.html) (DOI not resolved in this session).
- Online FDR rules LOND and LORD set each test's level from past discoveries. One LORD variant is valid under arbitrary dependence. LORD++ (Ramdas et al.) is the default in the `onlineFDR` Bioconductor package — [Javanmard & Montanari 2018, *Ann. Statist.* 46(2):526–554, doi:10.1214/17-AOS1559](https://doi.org/10.1214/17-AOS1559); [onlineFDR theory vignette](https://bioconductor.org/packages/release/bioc/vignettes/onlineFDR/inst/doc/theory.html).
- Graphical multiple testing: weighted Bonferroni tests drawn as a graph that passes α from rejected to remaining hypotheses. It strongly controls FWER, and gatekeeping, fixed-sequence and fallback procedures are special cases — [Bretz, Maurer, Brannath & Posch 2009, *Stat. Med.* 28:586–604, doi:10.1002/sim.3495](https://doi.org/10.1002/sim.3495).
- Knockoffs add synthetic "fake" variables as negative controls and give exact finite-sample FDR control for variable selection in linear models — [Barber & Candès 2015, *Ann. Statist.* 43(5):2055–2085, doi:10.1214/15-AOS1337](https://doi.org/10.1214/15-AOS1337).

### Inferences
**1a. Why a factorial helps here, and where it does not (AI arithmetic).** In ML the "subjects" (event days) are reused by every arm, so the paired evaluation is shared. What costs money is the number of fits (Collins' high "condition cost" regime). The factorial's advantage therefore takes a different form than in Collins: it averages away **seed noise**, not day noise. With seed SD σ_s ≈ 0.006 AP per fit:
- one single-seed candidate against single-seed v1: seed SE of the difference = √2 × 0.006 ≈ **0.0085**;
- a one-at-a-time ladder with 3 seeds per arm (base + 7 components = 24 runs): ≈ 0.006 × √(2/3) ≈ **0.0049** per effect, and no interaction information;
- a 16-run two-level fractional factorial over 7 components, one seed per run: each main effect compares 8 runs against 8, so seed SE ≈ 0.006 × √(4/16) ≈ **0.003** for all 7 effects at once, plus estimable two-way interaction chains.

Day-sampling noise in a contrast is not reduced by replication, because every run uses the same 85 event days. So the realistic floor for any single effect stays near the audit's ~0.005–0.0075 SE. The factorial removes the seed term, which today is as large as the day term. It cannot detect effects much below ~0.014–0.02 AP.

**1b. Recipe: three screening tracks.** Assign each candidate to the track where it can be toggled.

| Candidate | Track A: LightGBM toggle (cheap) | Track B: hazard-NN toggle (expensive) | Track C: post-hoc, zero new fits | Note |
|---|---|---|---|---|
| Lift ingredient (pressure tendency first) | yes | yes | | features on disk if METAR tendency is derivable |
| Upstream drops / Hawkes term | upstream features | Hawkes excitation term | | needs flow-aligned station code |
| Hard negatives (high-SSP / SQW hours up-weighted) | yes (weights) | yes (weights) | | reweighting changes training only, never the test set |
| Physics-offset boosting (`init_score` = cached v1 logit) | yes | | | uses cached OOF hazard; cross-fit it |
| Time-lagged HRRR / exceedance fractions | yes | yes | | Colab extraction first (about 1 week) |
| Radar band features | yes | yes | | masked scoring mandatory (label uses radar) |
| I-spline curves | | yes | | NN-only structural change |
| Ordinal multi-threshold hazard | (ordinal LightGBM is awkward) | yes | | changes the training target; score on strict-onset AP |
| Multiclass collapse type | | yes | | changes the target; same scoring caveat |
| Stacking | | | yes | must be cross-fitted inside training winters |
| Seed ensembles, blends | | | yes | reported as separate models |

- **Track A design:** choose 5–7 binary components whose data already exist. Use a 2^(5−1) Resolution V design (16 runs: all main effects and two-way interactions estimable) or a 2^(7−3) Resolution IV design (16 runs: main effects clear of two-way interactions; two-way interactions aliased in chains). Each run is 5 leave-one-winter-out folds with **its own seed**. Add a **placebo factor**: a column permuted across days, toggled like a real component. Its estimated "effect" is an empirical null, in the spirit of knockoff negative controls (Barber & Candès), not a formal knockoff. Cost: 16 runs × 5 folds = 80 LightGBM fits. The audit puts a LightGBM seed at minutes, so this is roughly a few CPU hours, overnight at worst.
- **Track B design:** at most 3–4 structural toggles in a 2^(4−1) Resolution IV design (8 runs × 5 folds = 40 NN fits). At the ~7 min per uncontended fit noted in `results/challengers/protocol.md` §7, that is about 5 h: one Colab session or one night.
- **Track C:** compute from cached out-of-fold predictions. Cost: minutes.
- **Analysis (all tracks):** for each of B day-bootstrap resamples (the same resamples for every run), compute the endpoint for all runs, then every factorial contrast. The percentile or BCa interval of each contrast then carries day noise. Seed noise enters through run-to-run scatter, so check it with Lenth's pseudo-SE over the high-order (presumed null) contrasts. Report the placebo factor's interval next to the real effects.
- **Budget fairness (Dodge; Melis):** give v1 and LightGBM comparable tuning budgets, or show expected-best-validation curves against the number of configurations tried. Then "LightGBM beats v1" can be read as budget-adjusted. Use Tang et al.'s unbiased estimator if the curve is computed.
- **Ablation ladder vs factorial:** the physics-claim ladder in audit item 11 (no monotonicity, matched MLP, no trigger, and so on) asks *simple-effect* questions in v1's context. A ladder answers those correctly. A factorial answers "average effect over contexts". Both are legitimate. Use the ladder for the physics claim, because the context is the frozen recipe, and the factorial for screening new components.

**1c. Recipe: interactions with ~85 event days.** In ±1 coding, an interaction contrast has the same SE as a main effect. Under effect hierarchy, though, interactions are typically smaller, so power is lower. Detecting one would need an interaction of roughly ≥ 0.02 AP (AI arithmetic from the SE floor above). Practical options:
- name in advance the 1–3 pairs with a mechanistic reason to interact (for example lift × upstream, both aimed at clustered false alarms; time-lagged HRRR × ordinal target), and keep them clear of aliasing (Resolution V among those factors);
- treat all other interactions as exploratory and report them as intervals or equivalence bounds, not as "no interaction";
- keep the existing `lgbm_add_x` vs `lgbm_mono_x` diagnostic (protocol §9) as a global additivity check.

**1d. Recipe: successive halving and racing.**
- Use halving or Hyperband only where low budget predicts high budget: epochs for the NN, or `num_boost_round`/learning-rate pairs for LightGBM, inside the training winters (nested within each outer fold).
- For components, use **racing over folds and seeds for elimination only**: after k folds, drop a candidate only if it is worse than the incumbent by more than a pre-set multiple of the seed SD (the multiple is Connor's choice). Survivors go to the full factorial or confirmation. Halving that promotes the "best" on 1–2 folds picks the luckiest seed, because the fold-to-fold noise (seed SD ≈ 0.006, one fold moved 0.068 → 0.056 by seed alone) is as large as the effects.
- Cost: negligible extra code if built on the existing cache; saves at most a factor of ~2 in fits, because eliminations will be rare at this noise level.

**1e. Recipe: one multiplicity ledger across all rounds.** Three layers, which Connor can adopt in whole or in part:
1. **Ledger** (audit item 9): every comparison ever run, in chronological order, including the ~44 tests from rounds 1–3, crashed runs and every factorial effect, with the date of registration.
2. **Exploratory screen:** BH across the whole ledger as one column, plus an online-FDR column (LORD++ in `onlineFDR`), because the rounds were adaptive and each test's existence depended on earlier results. Holm across the whole ledger as a third, most conservative column.
3. **Confirmatory family:** at most 1–3 hypotheses, fixed before fresh data are scored, with FWER controlled by a fixed sequence or a Bretz graph (for example primary component main effect → its mechanism metric → secondary horizon). The family's size and order are Connor's to register.
- Alpha spending applies only if Connor wants interim efficacy looks at a live shadow comparison; the audit says weekly live runs are monitoring only. Interim looks at live outcomes are Connor's runs (sealed to Claude).
- Cost: about half a day of code on cached p-values.

### Gaps
- No source found applies fractional factorial designs to choosing ML pipeline *components* under paired, clustered evaluation. The seed-averaging argument above is AI inference from DOE principles, not a cited result.
- Lenth 1989 and Foster & Stine 2008 full texts were not read. The Foster & Stine DOI was not resolved (RePEc page only).
- The Bischl et al. sections on noisy multi-fidelity evaluation were not read, so I cannot cite a rule for when halving fails under noise.
- No published guidance found on how many folds a race needs before elimination when fold-level noise equals the effect size.

## Q2. Mechanism metrics that are more powerful than AP

### Takeaway
AP is a ranking score. It ignores calibration, is not a proper scoring rule, and its pooled form mixes "which day" skill with "which station" skill. More powerful and better-defined secondaries are: (i) **proper scores (log score, Brier) aggregated per day over all days**, tested with paired day-level differences; (ii) for additive components, the **held-out log-likelihood gain of the component** (the prediction-model analogue of testing the coefficient, which Pepe et al. show is the efficient route); (iii) **within-event-day station-ranking AP** (mean over event days, like MAP over queries in information retrieval), which isolates "where" skill and has well-studied paired tests. Any metric that conditions on *observed* events, such as "storm days" defined by outcomes, invites the forecaster's dilemma. Storm days should be defined by an issue-time criterion. Outcome-free metrics (Spearman(p60, p180), effective units) cannot overfit labels but can be gamed, so they are mechanism checks, not skill.

### Cited Findings
- A strictly proper scoring rule is optimised in expectation only by reporting one's true belief. Logarithmic and Brier scores are proper — [Gneiting & Raftery 2007, *JASA* 102(477):359–378, doi:10.1198/016214506000001437](https://doi.org/10.1198/016214506000001437) (DOI from a database record; [preprint via DTIC](https://apps.dtic.mil/sti/pdfs/ADA454828.pdf)).
- Empirical AUC is "not generally a proper scoring rule": in some circumstances expected AUC improves by changing the quoted probabilities from their true values — [Byrne 2016, *Electron. J. Statist.* 10:380–393, doi:10.1214/16-EJS1109](https://doi.org/10.1214/16-EJS1109). (AP is likewise rank-based; no source found that proves the same for AP specifically.)
- **Forecaster's dilemma:** restricting verification to cases where extreme events occurred "may discredit even the most skillful forecasters". If evaluation is conditional on observing a catastrophe, forecasting disaster every time becomes worthwhile. Weighted proper scoring rules are the justified way to emphasise extremes — [Lerch, Thorarinsdottir, Ravazzolo & Gneiting 2017, *Statist. Sci.* 32(1):106–127, doi:10.1214/16-STS588](https://doi.org/10.1214/16-STS588).
- Testing "no improvement in prediction performance" is equivalent to testing that the new predictor is not a risk factor given the old ones. Standard tests of ΔAUC that ignore coefficient variability are "extremely conservative". Testing should focus on the risk factor, and performance analyses on estimation — [Pepe, Kerr, Longton & Wang 2013, *Stat. Med.* 32(9), PMC3625503](https://pmc.ncbi.nlm.nih.gov/articles/PMC3625503) (abstract-level).
- In IR evaluation of mean average precision over topics, the randomization, bootstrap and paired t tests differ little in practice. Wilcoxon and sign tests have poor power and can give false detections — [Smucker, Allan & Carterette 2007, CIKM, doi:10.1145/1321440.1321528](https://doi.org/10.1145/1321440.1321528).
- For AUC-PR, commonly used cross-validation and bootstrap intervals "do not provide the advertised coverage for small data sets", whereas some parametric intervals do — [Boyd, Eng & Page 2013, ECML PKDD, LNCS 8190:451–466, doi:10.1007/978-3-642-40994-3_29](https://doi.org/10.1007/978-3-642-40994-3_29) (dissertation summary of the finding; an erratum exists and was not read).
- Already in the project notes, not repeated: day-blocked resampling (Hamill 1999), HLN-corrected Diebold–Mariano on daily losses, and BSS needing a few hundred pairs for rare events (`research_grade_standards.md` Q1, Q4).

### Inferences
| Metric | Isolates | Proper / defensible? | Uses outcomes? | Sampling variability and test | Gaming / pitfalls |
|---|---|---|---|---|---|
| Pooled AP (current primary) | Overall ranking | Not proper; rank-only | Yes | Day bootstrap; SE ~0.005–0.02 per contrast | Mixes day and station skill; per-fold calibration shifts pooled AP (audit) |
| **Log score per day, summed over all days** | Ranking + calibration | Strictly proper | Yes, all days | Day-level paired differences d_t; HLN-DM or day bootstrap; ~600+ days incl. non-event days in the variance but signal from ~85 | Dominated by a few onsets with tiny p. Report leave-one-day-out influence; compare after the same recalibration |
| **Brier per day** | Same, bounded | Proper | Yes | As above; less heavy-tailed than log | Near-zero base rate makes differences tiny; report as a skill-score difference with a day-bootstrap CI |
| **Component log-likelihood gain** (fit with vs without the component, held-out winters) | Whether the component carries information | Proper (likelihood-based); Pepe's efficient route | Yes | Per-fold gains; "≥ 4 of 5 folds" sign summary plus a day bootstrap of the summed gain | Only for components that enter the likelihood (lift, Hawkes, I-splines) |
| **Within-event-day station AP** (mean over event days) | "Where" skill on a known storm day | Rank-based diagnostic; conditions on event days | Yes, event days only | Per-day AP is very noisy (~2.8 onsets per event day on average, 237/85); use paired randomization or t tests over ~85 days (Smucker) | Gives no credit for knowing which days are active. Pair it with a **day-level AP** (rank days by max forecast) for "when" skill |
| **Storm-day false-alarm share** (share of false-alarm weight on the top-5 days) | Clustered false alarms | Diagnostic only | Yes | Day bootstrap; threshold-dependent | Define storm days by an **issue-time** rule (for example top-k days by regional HRRR or SSP signal), never by observed onsets, to avoid the forecaster's dilemma |
| **Spearman(p60, p180)** | Lead-time differentiation | Not a skill score | **No** | Tiny sampling SE on ~1 M rows; real variance is across seeds and folds, so report the seed SD | Can be lowered by adding noise to p180. Pair it with 180-min AP or log score |
| **Effective units** (monotone nets) | Curve complexity / collapse | Structural diagnostic | No (fit property) | Across seeds and folds | Seed-sensitive; report bands across ≥ 5 seeds |

Recipe and cost:
- Compute every row of this table from cached out-of-fold predictions with the existing bootstrap machinery. About half a day to a day of code; minutes of CPU. Connor runs it on development winters.
- To gain power legitimately, register **one** proper-score secondary (day-level log score or Brier) and **one** mechanism metric per component *before* the run. Gatekeep them behind the primary or give them their own α (Q1, layer 3). Choosing among several secondaries after seeing them recreates the multiplicity problem.
- Per Pepe et al., a component added to a likelihood model is most efficiently tested through the component's own held-out likelihood contribution. That is the natural "falsifiable development test" for lift, Hawkes and I-spline candidates, with ΔAP reported as an estimate rather than as the test.

### Gaps
- No closed-form variance for within-day AP or for day-level log-score differences under this clustering was found. Use day-bootstrap or randomization tests and validate their coverage with the synthetic-truth simulation (Q3).
- No study found that compares the statistical power of log score, Brier and AP for rare clustered events directly. "More powerful" is inferred from properness and Pepe et al., not measured. The power simulation (audit item 4) can measure it.
- Boyd et al.'s recommended interval formulas were not read.

## Q3. Getting more evaluation signal without touching the holdout

### Takeaway
Four routes add signal, and none touches the sealed 2025–26 winter.
- **(i) Spatial holdout region** on the same 2020–25 winters, labelled with the frozen label. This is the most promising but changes the estimand to "skill when transferred". It shares synoptic days with the development region, so it adds fewer independent clusters than its station count suggests.
- **(ii) Pre-2020 winters (2018–20).** These are genuinely fresh, in-region days, but on HRRRv3.
- **(iii) Synthetic-truth recovery tests.** These add no real evidence of skill. They calibrate the screening pipeline: its false-positive rate and its power at known effect sizes.
- **(iv) Ordinal or near-miss labels as secondary outcomes.** These add positives and power for mechanism checks, but measure a different estimand.

### Cited Findings
**Spatial cross-validation and spatial holdouts**
- Ignoring dependence structure in cross-validation "can seriously underestimate predictive error". Block CV is recommended wherever dependence exists, even with no visible residual correlation. Blocking can also induce extrapolation, so blocks should match the intended use — [Roberts et al. 2017, *Ecography* 40(8):913–929, doi:10.1111/ecog.02881](https://doi.org/10.1111/ecog.02881) (abstract).
- In large-scale mapping, non-spatial validation suggested the model explained more than half the variation, while spatial validation accounting for spatial autocorrelation revealed "quasi-null predictive power" — [Ploton et al. 2020, *Nat. Commun.* 11:4540, doi:10.1038/s41467-020-18321-y](https://doi.org/10.1038/s41467-020-18321-y).
- Counterpoint: spatial CV methods "have no theoretical underpinning" for map accuracy. Probability sampling of the target area with design-based inference gives unbiased accuracy, and in their experiment standard CV was less biased than spatial CV — [Wadoux, Heuvelink, de Bruin & Brus 2021, *Ecol. Model.* 457:109692, doi:10.1016/j.ecolmodel.2021.109692](https://doi.org/10.1016/j.ecolmodel.2021.109692).
- **Area of applicability (AOA):** a dissimilarity index (importance-weighted distance in predictor space to the nearest training point) thresholded at the 0.95 quantile of the training data's DI. Inside the AOA, prediction error matched CV error; outside, CV error does not apply. Implemented in R `CAST` — [Meyer & Pebesma 2021, *Methods Ecol. Evol.* 12(9):1620–1633](https://arxiv.org/abs/2005.07939) (arXiv version; DOI not captured, journal record at [Univ. Münster CRIS](https://cris.uni-muenster.de/portal/publication/77577086)).
- NNDM leave-one-out CV matches the distribution of test-to-train nearest-neighbour distances to the prediction-to-train distances — [Milà, Mateu, Pebesma & Meyer 2022, *Methods Ecol. Evol.* 13(6):1304–1316, doi:10.1111/2041-210X.13851](https://doi.org/10.1111/2041-210X.13851). A k-fold version (kNNDM) handles more cases — [Linnenbrink et al. 2024, *GMD* 17:5897](https://gmd.copernicus.org/articles/17/5897/2024/).
- `blockCV` estimates the spatial autocorrelation range of covariates to set the distance between training and test data. Its block-size helper excludes neighbours within a distance that is "ideally the range of spatial autocorrelation" — [Valavi et al. 2019, *Methods Ecol. Evol.* 10:225–232, doi:10.1111/2041-210X.13107](https://doi.org/10.1111/2041-210X.13107); [CRAN blockCV](https://cran.r-project.org/web/packages/blockCV/index.html).
- The project plan already lists held-out regions ("train on Great Lakes + Northeast, test on Plains or Rockies"). The v1 region is NY, PA, OH, MI, NJ, VT, NH, ME, MA, CT, RI, WI, IN and IL, and "extra regions" are on the cut list (`docs/plan.md`, lines 42, 94, 155).

**Synthetic truth**
- Benchmarks built from additively separable functions give a known ground truth for attribution, so methods can be scored objectively — [Mamalakis, Ebert-Uphoff & Barnes 2022, *Environmental Data Science* 1:e8, doi:10.1017/eds.2022.7](https://doi.org/10.1017/eds.2022.7).

**Ordinal outcomes**
- In the CRASH trial (traumatic brain injury), a dichotomised outcome gave OR 1.09 (p = 0.096). Proportional-odds and sliding-dichotomy analyses gave p = 0.0007 and 0.0002, with 2.05-fold and 2.56-fold higher "information density" — [Roozenbeek et al. 2011, *Critical Care* 15:R127, doi:10.1186/cc10240](https://doi.org/10.1186/cc10240). Clinical domain; the transfer to forecasting is an inference.

**Pre-2020 data**
- The AWS HRRR archive holds data "since 2014" — [AWS Registry of Open Data, NOAA HRRR](https://registry.opendata.aws/noaa-hrrr-pds/).
- HRRRv4 became operational in December 2020 (hybrid DA with a 36-member 3-km ensemble). Part II of the HRRR papers evaluates versions 1–4 — [Dowell et al. 2022, *Wea. Forecasting* 37(8):1371–1395, doi:10.1175/WAF-D-21-0151.1](https://doi.org/10.1175/WAF-D-21-0151.1); [NWS RAPv5/HRRRv4 notice](https://www.weather.gov/news/200210-rapid-model). The exact implementation day (often given as 2 December 2020) was **not confirmed** in this session.
- IEM's ASOS 1-minute request page offers years from 2000 onward — [IEM 1-minute download page](https://mesonet.agron.iastate.edu/request/asos/1min.phtml). Station-by-station coverage before 2020 was **not verified**.

### Inferences
**3a. Spatial holdout: how to choose it and what it can claim.**
- *Estimand.* A model trained on the v1 region and scored on region R estimates out-of-region (transfer) skill, not in-region skill. A challenger that wins there has shown "better when transferred". That supports, but does not confirm, "better in the v1 region". It is also the natural test of the physics-transfer hypothesis (audit Future-work rank 3). Connor decides which claim the region serves.
- *Wadoux vs Roberts/Ploton, reconciled.* Here the new region *is* the target population. Scoring every eligible station-hour in R is design-based inference for "skill in R", so it sidesteps the spatial-CV debate. Spatial-CV concerns return only if R's results are generalised to other regions.
- *Choosing R (procedure; the choice is Connor's).*
  1. List candidate regions: for example Upper Midwest/Plains (MN, IA, MO, NE, KS, Dakotas) or Mid-Atlantic/Appalachia (WV, VA, MD, DE, KY).
  2. For each, measure **predictor-space overlap** with the training data using Meyer & Pebesma's DI/AOA (or a simple standardised nearest-neighbour distance on the 18 inputs). Report the share of R's station-hours outside the AOA.
  3. Measure **day overlap**: the share of R's candidate event days that are also v1-region event days. More non-shared days means more independent clusters.
  4. Check **label validity**: the frozen label's lake-zone and fast-fall rules were tuned in the Great Lakes, and Plains visibility drops are often blowing snow. A blind audit sample in R (audit item 1's protocol) is needed before R's scores mean anything. The label must not be retuned on R.
  5. Estimate **expected event days**: the plan extrapolates 40–70 squall days nationally per winter (`docs/plan.md`:76, not counted).
- *Buffer zone.* From development winters only, estimate the dependence range: correlate daily onset indicators (or daily residuals of v1's log score) between station pairs as a function of distance (a correlogram, as in `blockCV`'s autocorrelation range). Exclude from scoring R's stations within that range of the v1 border. Adjacent states (MN/IA next to WI/IL; WV/MD next to PA/OH) almost certainly share storms on the same days, so without a buffer R behaves like more stations on the same days.
- *Leakage checks specific to R.* Cross-region features such as regime averages, upstream drops or a Hawkes term may use stations outside R at issue time, because that information is real-time and legitimate. They must use the same station set live and offline, though, and the regime features must first be rebuilt on the unfiltered grid (audit item 8). No model may be refit, recalibrated or threshold-tuned on R. Calibrators stay those fitted in-region.
- *Inference.* Resample R's days; if pooling with development results, resample days jointly across regions. Report the event-day count and the shared-day fraction beside every interval.
- *Cost.* Station list and 1-minute download: Connor runs it, throttled, hours to days. HRRR point extraction for R over five winters: Colab, the largest cost (about a week, comparable to the audit's estimate for new HRRR features). Labelling with the frozen label: CPU, hours. Blind audit sample: 1–3 days of human time. G0 status gates all of it (`docs/isef/start_date_options.md`), and "extra regions" is on the cut list, so Connor would need to decide to un-cut it.

**3b. Pre-2020 winters (2018–19, 2019–20).**
- Pro: fresh, in-region, same label, never looked at. They could serve as the confirmatory set for one pre-named challenger against v1, both trained on 2020–25, a "backcast".
- Con: HRRRv3 rather than v4 (v4 from December 2020, so note that **November 2020 inside the training winter 2020–21 may also be v3**; worth checking). HRRR-based features shift, and the shift may favour or penalise whichever arm leans more on HRRR fields (time-lagged HRRR, radar-like fields). A paired comparison stays internally fair "under HRRRv3" but is a domain-shift test.
- Diagnostic: compare the predictor distributions of 2018–20 with 2020–25 (DI/AOA, or a classifier asked to tell the winters apart). Report results split by HRRR version.
- Size: at 10–24 event days per winter, two winters add roughly 20–48 event days, about +25–55% information over 85 days (AI arithmetic). That is enough to estimate, but too little alone to confirm a ~0.015 effect (Q4).
- Cost: IEM 1-minute coverage per station must be verified first. HRRR extraction is Colab, comparable to one region-winter set.

**3c. Synthetic-truth recovery (no real-skill evidence; calibrates the pipeline).**
- Recipe: on the real development feature matrix (station × issue rows, real day structure), define a known hazard λ = exp(β₀ + Σ_k f_k(x_k) + g(trigger) + u_day), where u_day is a day-level random effect that reproduces the observed clustering (~85 event days, 10–24 per winter). Scale β₀ so that the expected onsets ≈ 237 (and 2×, 5×, 10× for the data-limit curve). Draw Bernoulli onsets per row. Then:
  1. fit v1/v3 and LightGBM and measure curve recovery (audit Future-work rank 1);
  2. **plant components with known ΔAP**, for example a "lift" feature with a set coefficient, and run the *whole* factorial screen and ledger on synthetic labels. That measures the screen's power at known effect sizes and its false-positive rate on placebo factors;
  3. check the coverage of the day-bootstrap and BCa intervals for ΔAP, within-day AP and day-level log score (closing the Q2 gap and the Boyd et al. coverage concern).
- Cost: 1–2 days of code. LightGBM replicates take minutes each, so 50–100 synthetic replicates of a 16-run screen are a long CPU job; subsample runs or use Colab. NN replicates are Colab-only and few.

**3d. Ordinal and near-miss labels as secondaries.**
- Extra thresholds (≤ 1 mi, ≤ 3 mi drops in snow) give many more positives. Roozenbeek et al. show ordinal analysis can double the information per subject. The forecasting analogue is a mechanism secondary such as "the lift component also improves ≤ 1 mi onset log score", placed below the primary in a gatekeeping graph.
- It must not replace strict-onset AP as the primary, because it is a different estimand and the strict label is frozen. Any label variant needs a dated `notebook.md` entry by Connor and both-version reporting (`CLAUDE.md` fair-test rules).
- Cost: hours to build the threshold catalogs on development winters (Connor runs them); the scoring reuses cached predictions.

### Gaps
- No weather or forecast-verification paper was found that sets buffer distances for station-based spatial holdouts of convective or snow events. The dependence range has to be measured from development data.
- No source quantifies the spatial decorrelation scale of snow-squall occurrence days. Shared-day fractions between regions are unknown until counted on development winters (Connor's run).
- The DOI of Meyer & Pebesma 2021 was not captured. Meyer & Pebesma's 2022 *Nature Communications* paper on assessing global ML maps ([s41467-022-29838-9](https://www.nature.com/articles/s41467-022-29838-9)) appeared in search results, but its content was not read. **UNVERIFIED** as to content.
- The exact HRRRv3 and HRRRv4 implementation dates, and pre-2020 IEM 1-minute coverage, are **UNVERIFIED**.
- Label precision outside the Great Lakes/Northeast is unknown. No source was found on ASOS visibility-drop labels in the Plains, where blowing snow dominates.

## Q4. Winner's-curse shrinkage before planning a confirmatory test

### Takeaway
An estimate selected because it was the best of several and just cleared p < 0.05 is expected to overstate the truth. In this case (+0.038, CI +0.0012 to +0.077, best of a family of 4 inside a 22-recipe ledger, single seed), every correction points to a planning value well below +0.038:
- a crude best-of-K bias correction gives roughly +0.012 to +0.024;
- empirical-Bayes shrinkage with plausible between-recipe spread (τ = 0.01–0.02) gives about +0.007 to +0.020;
- an exact conditional ("significance-filter") analysis is so uninformative when z barely exceeds 1.96 that it cannot rule out zero or even negative values.

Planning a confirmatory test around +0.038 would badly overstate power. Planning around roughly +0.01 to +0.02 is defensible, and at that size detection needs several hundred to over a thousand event days. The confirmatory question is therefore realistic only for a large effect, or with a narrower contrast SE than this recipe pair shows.

### Cited Findings
- When the same data detect and estimate an effect, the estimate is biased upward ("winner's curse"), and replication studies sized on it are underpowered. Zöllner & Pritchard correct this by maximising the likelihood **conditional on the selection event** (significance), giving approximate MLEs and confidence regions — [Zöllner & Pritchard 2007, *AJHG* 80(4):605–615, doi:10.1086/512821](https://doi.org/10.1086/512821); [PMC1852705](https://pmc.ncbi.nlm.nih.gov/articles/PMC1852705).
- Conditioning on significance inflates magnitude and can make the usual CI undercover. The relative bias shrinks as power rises, and the usual interval undercovers when power is below 50%. "Failure to apply the appropriate amount of shrinkage can lead to misleading inferences" — [van Zwet & Cator 2021, *Statistica Neerlandica* 75(4):437–452, doi:10.1111/stan.12241](https://doi.org/10.1111/stan.12241); [arXiv:2009.09440](https://arxiv.org/abs/2009.09440).
- Across 23,551 Cochrane RCTs, median power was about 13%, and an estimate that is just significant at 5% overstates the true effect by a factor of about 1.7 on average. The authors propose empirical-Bayes shrinkage — [van Zwet, Schwab & Senn 2021, *Stat. Med.* 40(27):6107–6117, doi:10.1002/sim.9173](https://doi.org/10.1002/sim.9173); [arXiv:2011.15004](https://arxiv.org/abs/2011.15004). (Clinical prior; it does not transfer numerically to ML recipes.)
- When the best of several options is selected on noisy estimates, its estimate is biased upward and conventional CIs can be invalid. Andrews, Kitagawa & McCloskey give **median-unbiased estimators and CIs conditional on the selected winner**, plus "hybrid" intervals that combine conditional and projection intervals when validity is needed only on average over possible winners — [Andrews, Kitagawa & McCloskey 2024, *QJE* 139(1):305–358](https://econpapers.repec.org/RePEc:oup:qjecon:v:139:y:2024:i:1:p:305-358.); [NBER WP 25456, doi:10.3386/w25456](https://doi.org/10.3386/w25456).
- Type M (magnitude) error is the expected exaggeration of an effect that reaches significance. Design calculations should use realistic external effect sizes, not the observed estimate — [Gelman & Carlin 2014, *Perspect. Psychol. Sci.* 9(6):641–651, doi:10.1177/1745691614551642](https://doi.org/10.1177/1745691614551642).
- The audit records the inputs: `lgbm_aux_x` pooled ΔAP +0.038 (CI +0.0012 to +0.077, two-sided p 0.044), failing Holm in its family of four, single seed, untracked JSON, run by Claude, regime features possibly leaky. "No round-3 number should be cited" until item 8 is done (`docs/research/reports/SquallNet audit and literature review.md`). The numbers below are a **method illustration only**.

### Inferences
**Worked example (AI arithmetic on the summary figures; Connor should recompute with a recorded script).**
- *Standard error.* From the CI width: SE ≈ (0.077 − 0.0012) / 3.92 ≈ **0.0193** (z ≈ 1.97). From p = 0.044: z ≈ 2.01, SE ≈ 0.0189. The bootstrap SE excludes seed noise. Adding the difference of two single-seed fits (√2 × 0.006 ≈ 0.0085) gives SE_total ≈ **0.0211**, z ≈ **1.80**. With seed noise counted, the estimate was not significant at all.
- *(a) Conditional ("significance filter") estimate, after Zöllner & Pritchard.* Treat selection as Z > 1.96 and maximise φ(z − μ/SE) / (1 − Φ(1.96 − μ/SE)).
  - At z = 1.965 the conditional likelihood is almost flat. The conditional median-unbiased estimate is about **−0.003**, and the 95% conditional interval runs from about −0.27 to −0.001 in AP units: absurdly wide on the low side.
  - At z = 2.014 the median-unbiased estimate is about −0.0002, interval about −0.024 to +0.048.
  - Lesson: when the winner barely clears the threshold, pure conditional inference says "consistent with zero" and little else. This is the known weakness that Andrews et al.'s hybrid intervals address. The defensible reading is "no reliable evidence of a positive effect", not a corrected point value.
- *(b) Best-of-K location bias (Monte Carlo, equal true effects).* If all K candidates had the same true Δ, the expected maximum exceeds it by:
  - K = 4, correlation 0.5: **+0.014**; K = 4, independent: **+0.020**;
  - K = 22 (the whole ledger), correlation 0.5: **+0.026**.

  Subtracting these gives about **+0.024 / +0.018 / +0.012**. Equal true effects is the worst case for bias. If one candidate is truly better, the bias is smaller. Probability under a common true Δ of 0 that the best of 4 reaches ≥ 0.038: 0.08–0.10. Of 22: 0.22.
- *(c) Empirical-Bayes normal–normal shrinkage toward 0* (the ledger mean could be used instead). Posterior mean = est × τ² / (τ² + SE²):

| τ (true between-recipe SD of ΔAP) | Kept share (SE 0.0193) | Shrunk Δ | Posterior SD | Kept share (SE 0.0211) | Shrunk Δ |
|---|---|---|---|---|---|
| 0.005 | 0.06 | +0.002 | 0.005 | 0.05 | +0.002 |
| 0.010 | 0.21 | +0.008 | 0.009 | 0.18 | +0.007 |
| 0.015 | 0.38 | +0.014 | 0.012 | 0.34 | +0.013 |
| 0.020 | 0.52 | +0.020 | 0.014 | 0.47 | +0.018 |
| 0.030 | 0.71 | +0.027 | 0.016 | 0.67 | +0.025 |

  τ should be estimated from the ledger itself: the variance of the ~22 ΔAP estimates minus their average SE², the method of moments, floored at 0. Given seed noise of 0.006 and most recipes showing "no detectable difference", τ is plausibly 0.005–0.015, which puts the planning value near **+0.002 to +0.014**. That is a guess until the ledger is computed.
- *(d) Selection-adjusted interval (Andrews et al.).* This needs all four round-3 estimates and their bootstrap covariance, which already sit in the same resamples. The hybrid interval and median-unbiased estimate can be computed from those, from cached predictions, in minutes. Recommended as the formal version of (a) and (b).

**Planning the confirmatory test (AI arithmetic; replace with the audit item 4 power simulation).** Scaling SE ∝ 1/√(event days) from 85 days, 80% power at two-sided α = 0.05 needs Δ/SE ≥ 2.80:

| Planning Δ | Days needed if the contrast SE at 85 days is 0.0193 (this pair) | if 0.0075 | if 0.005 |
|---|---|---|---|
| 0.005 | ~10,000 | ~1,500 | ~670 |
| 0.010 | ~2,500 | ~375 | ~170 |
| 0.015 | ~1,100 | ~170 | ~75 |
| 0.020 | ~620 | ~94 | ~42 |

- The `lgbm_aux_x` − v1 contrast is noisy (SE 0.019) because the two models differ a lot. A confirmatory test of that pair at a shrunk Δ of ~0.01–0.02 would need ~600–2,500 independent event days, which no available data source offers. A challenger that differs from its comparator only by one component (for example `lgbm_tuned` + lift against `lgbm_tuned`) has a narrower contrast SE, so the spatial holdout or pre-2020 winters become plausible for Δ ≥ ~0.015.
- Practical sequence (options for Connor):
  1. rebuild round 3 per audit item 8, with ≥ 3 seeds;
  2. compute the ledger-wide τ and shrunk estimates, plus Andrews-style hybrid intervals for the round-3 family;
  3. plan any confirmatory test from the shrunk value with the simulation;
  4. if the required days exceed what the spatial holdout or 2018–20 can supply, report the result as estimation (interval plus mechanism metrics), not as a test.
- Cost: a few hours of code, minutes of CPU, all on cached development predictions.

### Gaps
- No ML-specific prior for the between-recipe spread of ΔAP was found. Van Zwet's 1.7× exaggeration factor comes from clinical trials and should not be applied numerically.
- The Andrews et al. computation was not done, because it needs the other three round-3 estimates and their covariance (in the untracked JSON, deliberately not read; and those numbers may change after item 8).
- The bootstrap CI is asymmetric, so normal approximations for SE are rough.
- Ghosh, Zou & Wright (2008) and Zhong & Prentice (2008), alternative conditional-likelihood corrections, were not verified this session and are not cited.

## Q5. Compute planning on a CPU laptop and free Colab

### Takeaway
Separate the three cost layers: features (expensive, once), fits (LightGBM minutes, NN tens of minutes to hours), and evaluation (seconds to minutes on cached predictions). Once a wide feature store and a provenance-keyed prediction cache exist, a 16-run LightGBM factorial is an overnight CPU job, and every metric, ledger and shrinkage computation runs in minutes. NN tracks go to Colab as idempotent task lists that checkpoint to Drive, because Google does not publish free-tier runtime or idle limits.

### Cited Findings
- `lightgbm.Dataset` accepts `init_score` ("Init score for Dataset"), `reference` (validation sets should use the training Dataset "as reference" so bins are shared) and `free_raw_data` (frees raw data after construction). `save_binary` saves the constructed Dataset, but "init_score is not saved in binary file", so it must be set again after loading — [LightGBM `Dataset` API](https://lightgbm.readthedocs.io/en/latest/pythonapi/lightgbm.Dataset.html).
- LightGBM parameters: `two_round` "if data file is too big to fit in memory"; `max_bin` sets the number of bins; `interaction_constraints` "controls which features can appear in the same branch"; `monotone_constraints`; `deterministic` "should ensure the stable results when using the same data and the same parameters" — [LightGBM Parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html).
- Colab: "Colab does not publish these limits", and idle timeouts, maximum VM lifetime and usage limits "vary over time" — [Colab FAQ](https://research.google.com/colaboratory/faq.html). The commonly quoted 12-hour maximum comes from third-party pages, not Google ([Lafayette help page](https://help.lafayette.edu/colab/)), so treat it as **UNVERIFIED**.
- Project facts: an uncontended NN fit took about 7 min, rising to 80–120 min when another job shared the CPU (`results/challengers/protocol.md` §7). Round 3 took about 20 h of fitting (audit item 8). The cache already keys predictions on recipe source, called code, config, fold winters, seed and a feature-frame hash (`protocol.md` §6). The machine has 5.8 GB RAM, often under 1 GB free (`CLAUDE.md`).

### Inferences
**Recipe: feature store, built once (Connor runs the extraction).**
- One Parquet file per winter holding the *union* of all candidate columns: keys, the 18 v1 inputs, the extended round-3 inputs rebuilt on the unfiltered grid, the lift and upstream columns, and later time-lagged HRRR and radar bands, as float32 with a column-manifest hash. Read only the needed columns (`pyarrow` `columns=`).
- Rough size (AI arithmetic): 1.2 M rows × 100 float32 columns ≈ 0.5 GB raw. LightGBM's binned representation is smaller. Building one fold at a time keeps peak memory under ~1–1.5 GB. Use `free_raw_data=True` and `del` plus `gc.collect()` between folds.

**Recipe: LightGBM factorial (Track A).**
- Per fold and per feature subset, build the training Dataset once, `save_binary` it to `D:\claude\scratch` (or a project cache folder), and pass `reference=train` for validation sets.
- Toggling components that are *columns* costs one Dataset per distinct column set: up to 16 in a 16-run design. That is cheaper if components are implemented as `interaction_constraints` or feature masks on one Dataset where possible.
- Toggling *weights* (hard negatives) only changes `weight`. Toggling physics-offset boosting only changes `init_score`, which must be re-set after loading a binary and must come from *cross-fitted* hazard predictions on the training winters.
- Use `deterministic=True` and a fixed `num_threads`, and log seeds.
- Cost: 80 fits at minutes each is a few hours to overnight on CPU. Re-running analysis variants costs nothing.

**Recipe: prediction cache and evaluation.**
- Keep the existing provenance-keyed cache. Store out-of-fold predictions as Parquet keyed by (recipe hash, fold, seed) with station and issue time.
- Every ledger column, factorial contrast, mechanism metric, BCa interval, Andrews-style interval and EB shrinkage reads only the cache. Use the same bootstrap resample indices for every run, saved once as an index array, so contrasts are paired. Cost: minutes per full re-analysis.
- **Stacking** must be cross-fitted: the level-2 model is trained on out-of-fold predictions from the training winters only, nested inside each outer fold, or it leaks (stacked generalisation, [Wolpert 1992, *Neural Networks* 5(2):241–259](https://doi.org/10.1016/S0893-6080(05)80023-1), **UNVERIFIED** in this session). Seed ensembles and blends are averages of cached predictions and cost nothing.

**Recipe: resumable Colab notebooks (Track B, the synthetic replicates, HRRR extraction).**
- A task manifest (JSON) lists (recipe, fold, seed) or (station-batch, winter) units, each sized to finish in under ~30–45 min.
- On start, the notebook mounts Drive, reads the manifest, and skips units whose `done/<unit>.json` marker exists. Each unit writes its output to a temporary name, then renames it atomically, then writes the marker with the git commit, package versions and seed.
- NN units checkpoint the model and optimiser state every N epochs so an interrupted unit resumes mid-fit.
- One notebook cell prints progress (units done, remaining) so Connor can restart after a disconnect without thinking.
- Budget plan: 40 NN fits (8-run factorial × 5 folds) at ~7–15 min each is ~5–10 h. Split it across two sessions rather than counting on an unpublished cap.
- Cost: about a day to build the template once. Under `CLAUDE.md`, Claude prepares notebooks and Connor uploads and runs them.

**What dominates the calendar.** New feature extraction (time-lagged HRRR, radar crops, a spatial-holdout region, 2018–20 winters) is the expensive layer: Colab days to a week each. Screening fits and analysis are cheap once features exist. Against the freeze schedule and the cut list, a sound order is: Track C and Track A on features already on disk first; one extraction project chosen deliberately (spatial region or 2018–20 for confirmation; time-lagged HRRR or radar for a new component); then Track B.

### Gaps
- Free-tier Colab limits are officially unpublished. The ~12 h maximum and ~90 min idle figures are third-party and **UNVERIFIED**.
- Per-fit LightGBM wall time on the full extended feature set was not measured here. "Minutes" comes from the audit.
- Whether `save_binary` files for 1.2 M rows fit comfortably alongside other jobs in the laptop's typically <1 GB free RAM is untested. The two-round loading option exists if needed.
