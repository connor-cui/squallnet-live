AI-assisted (Claude), 2026-12-06, see `ai_log.md`.
This is advice for Connor, not text for his paper, poster, research plan or Form 2A; he must open, read and cite every source himself before using it.

# Make every new method prove its mechanism

**The best next experiments for SquallNet-Live give the hazard model evidence it does not have yet. Re-mixing the evidence it already has is a weaker bet. And because five development winters cannot detect the gains these methods realistically offer, each experiment has to win or lose on a mechanism test, not on average precision (AP) alone.** Combining the physics hazard with gradient boosting on the same 18 inputs is expected to add only about **+0.005 to +0.01 AP**. The minimum detectable paired difference is about **0.014–0.021**. The one large exploratory win, `lgbm_aux_x` at +0.038, shrinks to roughly **0 to +0.02** once winner's-curse corrections are applied, and it was not significant once seed noise is counted. It also rests on round-3 regime features that leak future information, so it cannot be cited at all yet. Three classes of method carry the most promise:

- **Cheap, low-parameter hybrids** that keep the physics model in charge of the ingredient curves: a cache-only logit pool, a LightGBM that learns only a hazard-ratio correction on top of the physics offset, and an auxiliary "any collapse" offset.
- **New physical evidence** built from data already on disk: travel-time-matched upstream METAR drops with a 4–6-parameter Hawkes term, station-network lift (frontogenesis, convergence, the isallobaric pattern), and time-lagged HRRR members for lead-time skill.
- **A curve parameterisation that cannot collapse**: monotone I-splines initialised from the published SSP factors.

The research notes found no snow-squall application of any of these. That makes the combination novel, but it also means no effect size can be borrowed from earlier work. The order of work is set by dependency. First rebuild the leaky regime features. Next run the zero-fit diagnostics, which decide whether several ideas can work at all. Then build the spline curves that the lift and Hawkes terms sit on. Screen the cheap components in a fractional-factorial LightGBM design inside one project-wide multiplicity ledger. Label-changing ideas (ordinal or multiclass targets, hard negatives, doubtful-positive smoothing) come last and only if a diagnostic says they can matter. All of this is retrospective work on development winters or a fresh region. None of it touches the frozen live model or the sealed 2025–26 holdout, and round 1's pre-holdout items 1–7 still come first.

## Five winters cannot see the gains these methods promise

Every recommendation in this report is shaped by one number. The round-1 audit estimated that a paired AP difference must reach about **0.014–0.021 pooled over five winters**, or about 0.03–0.05 in one winter, to be detected with 80% power (`docs/research/reports/SquallNet audit and literature review.md:75`). The realistic gains from recombining existing models sit well below that. The only measured hybrid, an untuned equal blend of Platt-calibrated v1 and monotone LightGBM, gained **+0.004 at 60 min** (95% CI −0.003 to +0.012, 3 of 5 folds) and **+0.009 at 180 min** (CI +0.002 to +0.018, 4 of 5 folds) (`results/diagnostics/analysis_dev.md:122-132`; `hybrid_combinations.md:18-23`).

Even the fold-to-fold "complementarity" is mostly noise. v1 beat tuned LightGBM on three folds and lost on two. The same v1 recipe with a different seed moved the 2020 fold from 0.068 to 0.056, so fold-level swings of about 0.012 sit inside seed noise (`hybrid_combinations.md:25-35`). The notes therefore expect any hybrid built from the same inputs to add **no more than about 0.005–0.01 AP** (`hybrid_combinations.md:15`).

The models do differ in one way that matters: **stability**. v1's per-winter AP has a standard deviation of 0.011, against 0.027–0.028 for the LightGBMs (`hybrid_combinations.md:36`). That is the classic case where averaging reduces variance without adding information. Clinical prediction offers the matching warning: comparisons at low risk of bias found no average benefit of machine learning over logistic regression ([Christodoulou et al. 2019†](https://doi.org/10.1016/j.jclinepi.2019.02.004)).

The headline exploratory gain deserves the most caution. `lgbm_aux_x` scored AP 0.076 at 60 min against v1's 0.038. That is +0.038 with a CI of +0.0012 to +0.077 and two-sided p = 0.044. It failed Holm within its own family of four, ran on a single seed and lost the 2024 fold.

The screening notes applied four standard winner's-curse checks (`screening_design.md:203-240`):

- **Adding seed noise.** The bootstrap interval leaves out seed noise. Adding the seed term for two single-seed fits (√2 × 0.006 ≈ 0.0085) raises the standard error from about 0.019 to about 0.021. The z-score falls to **about 1.80**, so the result was not significant even before any selection correction.
- **Best-of-K correction.** If all candidates shared the same true effect, the best of 4 would overshoot it by about +0.014 to +0.020, and the best of the whole 22-recipe ledger by about +0.026. Subtracting that leaves **about +0.012 to +0.024**.
- **Empirical-Bayes shrinkage.** With a plausible spread between recipes (τ = 0.01–0.02), the estimate shrinks to **about +0.007 to +0.020**. If τ is 0.005–0.015, which is more consistent with seed noise of 0.006 and most recipes showing "no detectable difference", the planning value is **+0.002 to +0.014**.
- **Exact conditional analysis.** Conditioning on "just cleared p < 0.05" ([Zöllner & Pritchard 2007](https://doi.org/10.1086/512821); [Andrews, Kitagawa & McCloskey](https://doi.org/10.3386/w25456)) cannot rule out zero.

The general pattern is well documented. Estimates that just reach significance at low power overstate the truth, and the usual interval undercovers below 50% power ([van Zwet & Cator 2021](https://doi.org/10.1111/stan.12241)). Design calculations should use realistic effect sizes, not the observed winner ([Gelman & Carlin 2014](https://doi.org/10.1177/1745691614551642)). These figures are AI arithmetic on summary numbers and are a method illustration only. Connor should redo them with a recorded script once the round-3 rerun exists.

The days needed show why most claims will be estimates, not tests (AI arithmetic, `screening_design.md:243-252`):

| Planning ΔAP | Event days needed if the contrast SE at 85 days is 0.019 (`lgbm_aux_x` vs v1) | if 0.0075 | if 0.005 |
|---|---|---|---|
| 0.010 | ~2,500 | ~375 | ~170 |
| 0.015 | ~1,100 | ~170 | ~75 |
| 0.020 | ~620 | ~94 | ~42 |

A wide-gap comparison such as `lgbm_aux_x` against v1 would need hundreds to thousands of independent event days, which no available source supplies. A challenger that differs from its comparator by **one component** has a much narrower contrast SE. For an effect of at least about 0.015, a spatial holdout or the pre-2020 winters then become plausible confirmation sets.

The design consequence runs through the rest of this report. **Every experiment pairs AP with a mechanism metric that can fail on its own.** Examples are a fitted excitation weight whose interval must exclude zero, a Spearman(p60, p180) that must fall, a storm-day false-alarm share that must drop, a fidelity R² that must stay high, or a curve band that must narrow. AP is then reported as an estimate with its interval and a non-inferiority reading. For components that enter the likelihood, the efficient test is the component's own held-out log-likelihood contribution, not ΔAP. Pepe and colleagues showed that testing "no improvement in prediction" is equivalent to testing the new predictor as a risk factor, and that ΔAUC-style tests are "extremely conservative" ([Pepe et al. 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC3625503)).

### The regime-feature rebuild comes before every extended-input experiment

One prerequisite outranks every method below. The round-3 regime columns (`regime_features`, `src/squallnet/features_x.py:73-114`) were averaged over rows already filtered by `~in_event & label_ok` (`src/squallnet/pipeline.py:240`). `label_ok` needs 1-minute coverage reaching about 3 h 40 min past the issue time, and `in_event` depends on catalog membership. Those columns feed `x_features()` for every `_x` GBM, the auxiliary stage of `AuxGBMX` and the `v3@3` trigger through `context_columns()` (`src/squallnet/model_v3.py:44-48, 92-94, 162-164`).

`t850_c` is also an input to every round-3 model. It lets a model learn the label's lake-effect exclusion, which uses lake − T850 ≥ 13 °C (`src/squallnet/lakefinal.py:18`). The round-3 lead features also use HRRR f04, whose posting latency has never been measured (`src/squallnet/hrrr.py:11`).

**Any experiment below that uses the extended inputs inherits all three problems.** That covers the aux offset, a physics-offset GBM whose correction sees regime columns, any teacher built on `lgbm_aux_x`, and lead-time work that reuses `features_x.py`'s f04 features. The fix is round-1 upgrade item 8:

- recompute the regime indicators on the full station × issue grid before the filter;
- add a leakage test that perturbs the catalog and future coverage and asserts every input is unchanged;
- measure the f04 latency;
- decide whether `t850_c` stays, and register a masked score that removes lake-sector stations or lake-hybrid onsets;
- rerun the round-3 decision run with at least 3 seeds.

The frozen v1 is unaffected, because its 18 inputs contain no regime features (`docs/research/reports/SquallNet audit and literature review.md:103`). The leakage taxonomy that applies here counts any feature that differs between training and deployment as leakage ([Kapoor & Narayanan 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10499856)).

## Corrections to the round-1 report

Reading the code on `main` in this round showed that several round-1 statements were wrong or incomplete. The first four were already appended to the round-1 report as a dated correction (`docs/research/reports/SquallNet audit and literature review.md:144-151`). The rest are new here. Line references are to the notes in `docs/research/research_notes/SquallNet method combinations and new methods/`.

| Round-1 statement | What the new notes found | Source |
|---|---|---|
| Radar-crop band features are feasible on CPU in 3–5 days, provided the crops are timestamped at or before issue (rank 12) | The crops on disk exist only at −30, 0 and +30 min around candidate onsets (`src/squallnet/radar.py:31,125-132`), so any feature built from them is selected on the outcome. A valid version needs about 13,700 new national N0Q frames (about 55 GB) and a station-strict masked score | `new_method_dossiers.md:330-334, 359` |
| Lift ingredient: "METAR pressure tendency first" (rank 7) | `dpres_60` and `dpres_180` are already v1 trigger inputs (`src/squallnet/features.py:26-27,118-122`). The new information would be the spatial pattern (isallobaric gradient and Laplacian) and frontogenesis or convergence | `new_method_dossiers.md:22` |
| HRRR visibility "is usually over-reduced on windy days", citing Corrie et al. 2024; "HRRR overpredicts blowing-snow visibility loss" (rank 6) | The over-reduction belongs to the blowing-snow diagnostic the authors added. Operational HRRR visibility leaves blowing snow out entirely | `new_method_dossiers.md:222-227` |
| HRRR frontogenesis via a Colab pass, with no mention of what is stored | No gridded HRRR temperature or wind is stored. Neighbourhood fields exist only for VIS (min), REFC (max) and CSNOW (max) at 10 and 25 km (`src/squallnet/hrrr.py:224-225`). On-disk gradients must come from the station network; true 3-km frontogenesis needs a new extraction of 6 GRIB messages per file | `new_method_dossiers.md:32, 52-57` |
| Time-lagged HRRR needs "Colab extraction, about 1 week" (rank 16) | Every cycle's f01–f04 at station points is already on disk for each sampled day (`src/squallnet/pipeline.py:178-188`). This gives 3, 2 and 1 lagged members for the three hourly segments, and NMEP can be computed from the stored neighbourhood maxima. Only fractional-coverage exceedance needs re-extraction. (`screening_design.md:55` repeats the older one-week figure; the dossier cites the code, so it is preferred.) | `new_method_dossiers.md:271, 288-293, 311` |
| Hard negatives from high-SSP or SQW hours cost "CPU, 1 day" (rank 15) | HRRR exists only on sampled days, so extra hard-negative days need new HRRR extraction on Colab. Selecting days by SQW would also bias the warning comparison | `new_method_dossiers.md:424, 438, 443` |
| Near-miss diagnostic at "< 3 mi or < 1 mi" (rank 5) | A "< 3 mi onset" is undefined, because the clear-before rule is ≥ 3 mi (`hi_vis_mi`). Usable thresholds are 1.0, 0.5 and 0.25 mi | `new_method_dossiers.md:188` |
| Per-segment trigger weights are "a few lines in `model_v3.py`" (rank 11) | v1's trigger MLP already outputs one value per segment (`src/squallnet/model.py:11-15`). The new part is structure: a shared trigger scaled by a weight per segment, optionally decreasing across segments | `new_method_dossiers.md:284, 303-306` |
| Winner's-curse shrinkage leaves the round-3 gain "probably below 0.038" | Quantified: with seed noise z ≈ 1.80 (not significant); the corrected planning value is about 0 to +0.02 | `screening_design.md:203-208, 220, 240` |
| Pre-2020 winters bring HRRRv3 domain shift | November 2020, inside training winter 2020–21, may itself be HRRRv3. The HRRRv4 implementation date is unconfirmed | `screening_design.md:156, 176` |

Two related points refine the earlier "ML methods" report rather than round 1. First, the Hawkes excitation sources must be METAR and SPECI drops, never catalogue onsets. Onsets arrive about 4.5 days late in live operation and are confirmed with up to 90 min of future data (`docs/plan.md:32`; `src/squallnet/label.py:67,75-78`; `new_method_dossiers.md:90, 145`). Second, the existing blend averaged Platt-calibrated probabilities without recalibrating afterwards. That is the under-sharp "calibrate, then linear pool" configuration (`hybrid_combinations.md:24, 327`).

## Combining physics and boosting buys stability, not new information

The hybrid notes rank combination designs by information added per unit of overfitting risk. Two rules apply to all of them:

- **Compare against the right baseline.** A hybrid must beat the seed-bagged better member, trained on the union of the hybrid's inputs. Otherwise variance reduction or an input effect gets credited to "complementarity" (`hybrid_combinations.md:46, 444`).
- **Measure the overlap first.** From cached out-of-fold predictions, with no refits, compute the false-alarm overlap between v1 and LightGBM (Jaccard of the top-500 false alarms, Spearman of logits among the top negatives, Yule's Q). If the two models flag the same storm days (Jaccard above roughly 0.6), no combination can remove the cluster. The notes call this overlap the single most useful unknown (`hybrid_combinations.md:51-56, 449`).

### Pool in log-hazard space, then calibrate once

Pooling cached predictions is the cheapest experiment in the project. The notes recommend logit (geometric) pooling followed by a single calibration, or a 2–3-parameter logistic stack that is itself the calibrator. Both are fitted on each fold's validation winter from predictions that `oof_predictions` already caches (`src/squallnet/challenger.py:333-377`).

The theory is clear. Any non-trivial weighted average of distinct calibrated forecasts is itself uncalibrated and lacks sharpness ([Ranjan & Gneiting 2010](https://econpapers.repec.org/RePEc:bla:jorssb:v:72:y:2010:i:1:p:71-91)). A calibrated ensemble cannot beat the average calibrated member, so it is the combination that should be calibrated ([Wu & Gales 2021](https://arxiv.org/abs/2101.05397)). Temperature scaling after averaging roughly halved calibration error against standard deep ensembles in the low-data regime ([Rahaman & Thiery 2021](https://arxiv.org/abs/2007.08792)). Logit aggregation with one extremizing parameter is simple and resists overfitting ([Satopää et al. 2014](https://ideas.repec.org/a/eee/intfor/v30y2014i2p344-356.html)).

The geometric pool also has a mechanism story. A linear pool acts like a soft OR, where one confident model dominates. A logit pool acts like a soft AND, which needs both models to agree. It can therefore cut storm-day false alarms only where the two models disagree, and the overlap diagnostic tests exactly that (`hybrid_combinations.md:146`).

Each validation winter holds only **35–61 weighted onsets**. Using the rare-outcome effective sample size, n_eff = min(n, 5 × n_rare) ([Phillips et al. 2023](https://doi.org/10.1093/ije/dyad023)), gives n_eff ≈ 225. That supports a 1–3-parameter meta-learner but not a Super Learner over five or more correlated candidates (`hybrid_combinations.md:142-145`).

Rank averaging is not recommended. Over 1.2 M rows, ranks are dominated by the mass of negatives, while AP rewards the top of the ranking (`hybrid_combinations.md:147-152`). Isotonic and beta calibration should also be avoided on the stack. Beta calibration already lowered v1's AP from 0.038 to 0.034 by bending the ranking (`results/diagnostics/analysis_dev.md:103-121`). The expected gain over the better member is **+0.003 to +0.010 at 60 min** and +0.005 to +0.012 at 180 min, a judgement anchored on the measured blend (`hybrid_combinations.md:153`).

### Let LightGBM learn only a hazard-ratio correction

The most defensible hybrid starts the boosting from the physics model's own log-odds. The model becomes logit p_h = o_h(x) + F_h(z), where o_h = logit(1 − exp(−H_h)) comes from the physics cumulative hazard (`src/squallnet/model.py:127-145`). At these base rates, exp(F) reads directly as "the ML says this hour is k times riskier than the physics says", and F = 0 recovers the physics model exactly (`hybrid_combinations.md:67-79`).

The correction F should see only trigger, context and rebuilt regime columns, not the four SSP ingredients, so that the physics owns the ingredient curves. A softer alternative lets F see the ingredients under LightGBM monotone and singleton interaction constraints (`src/squallnet/challenger.py:229-232`).

Gradient boosting can start from any fixed function ([Friedman 2001†](https://doi.org/10.1214/aos/1013203451)). Offset-based boosting with mandatory clinical covariates kept unpenalized "can substantially improve prediction" in lymphoma data ([Binder & Schumacher 2008](https://doi.org/10.1186/1471-2105-9-14)). The added value of a flexible model on top of an established one can be tested with a permutation test ([Boulesteix & Hothorn 2010](https://doi.org/10.1186/1471-2105-11-78)).

The codebase already contains the mechanism. `AuxGBMX` cross-fits an offset by winter, passes it as `init_score` and `eval_init_score`, and adds it back at prediction time (`src/squallnet/model_v3.py:111-145`). A supplied `init_score` switches off LightGBM's boost-from-average, and prediction does not add the training offset, so it must be added by hand ([LightGBM `gbdt.cpp`](https://raw.githubusercontent.com/microsoft/LightGBM/master/src/boosting/gbdt.cpp)).

The main trap is an offset that is not cross-fitted. Cross-fitting costs 3 inner fits plus 1 outer fit per fold, about 20 v1 fits (≈ 2.3 h uncontended) per seed. A cheap variant replaces the neural offset with a 5-parameter logistic or cloglog fit on the four ingredients, which barely needs cross-fitting (`hybrid_combinations.md:78, 99-101`). Expected gain on the base inputs is **0 to +0.008**. The notes found no meteorological use of a physics hazard as a LightGBM offset. The closest precedents are clinical (`hybrid_combinations.md:90, 113`).

A related design, a **piecewise-exponential (Poisson) LightGBM with the physics log-hazard as offset**, lets F differ by segment. It is monotone in horizon by construction, so the running maximum in `src/squallnet/gbm.py` is not needed, and it should mainly help at 120–180 min ([Tutz & Schmid 2016](https://doi.org/10.1007/978-3-319-28158-2); `hybrid_combinations.md:371-394`).

### Auxiliary events, distillation and online frailty add what pooling cannot

Three further hybrids are attractive because each brings something the members lack.

**The aux offset** (log h = log h_phys + κ_s · ℓ_any, with ℓ_any the cross-fitted any-collapse log-odds from `AuxGBMX._aux_model`, `src/squallnet/model_v3.py:96-105`) adds information from about 5× more catalogued collapses. It is the hybrid most likely to reach the detection limit, at **+0.005 to +0.02** if the "more positives" mechanism is real (`hybrid_combinations.md:306`). The closest analogue is pneumonia risk prediction. There, lab results measured only after admission were used as extra training outputs and improved accuracy by 10–50% ([Caruana, Baluja & Mitchell 1995](https://papers.nips.cc/paper/1995/hash/36a16a2505369e0c922b6ea7a23a56d2-Abstract.html)).

Two explanations for the `lgbm_aux_x` gain must be separated: more positives, or leakage through the regime columns. Three variants do that (`hybrid_combinations.md:299-304`):

- aux on the 18 base inputs;
- aux with rebuilt regime features;
- aux with the auxiliary events subsampled down to the strict count.

**The physics student** retrains the v1 or v3 architecture with a logit-matching ("mimic") term toward a cross-fitted teacher, so the interpretable structure is unchanged by construction (`hybrid_combinations.md:227-231`). Compact students trained on ensemble-labelled data can match large ensembles with little loss ([Bucilă, Caruana & Niculescu-Mizil 2006](https://doi.org/10.1145/1150402.1150464)). Comparing a distilled model with one trained on true outcomes shows what the black box uses ([Tan et al. 2018](https://arxiv.org/abs/1710.06169)). Additive students are generally the most faithful additive explanations, though tree students are more faithful still ([Tan et al. 2023](https://link.springer.com/article/10.1007/s10994-023-06335-8)). The interview value is the result either way:

- If the student matches the teacher, the GBM's edge was optimisation, which the physics form can learn.
- If it cannot match even with a large mimic weight, the gap is structural.

**Online day frailty** is the only combination layer that targets the storm-day false-alarm cluster directly. At issue time t on day d, compare N_d(t), the station-hours that day with METAR snow and visibility ≤ 1 mi reported before t, with E_d(t), the model's own expected count for those station-hours. Add κ · log[(N_d + a)/(E_d + a)] to the log-hazard. This is a one-parameter empirical-Bayes shrinkage with a forecaster analogue: "the storm is under-performing guidance" (`hybrid_combinations.md:183-189`). It can only damp alarms later in a storm day. Catalogue onsets must never enter it.

Grouped random effects (GPBoost, [Sigrist 2022](https://www.jmlr.org/papers/v23/20-322.html)) and regime-conditioned mixtures ([Allen, Ferro & Kwasniok 2019](https://doi.org/10.1002/qj.3638)) are the textbook relatives. A day random effect cannot forecast a new day, so it serves as a diagnostic. A regime gate on more than 2 features would fit noise across about 85 event days (`hybrid_combinations.md:198`).

## New evidence, not new learners, is where the upside lives

The new-method dossiers sort the candidates into four families (`new_method_dossiers.md:513-517`):

- evidence that a line is coming: lift, upstream drops with a Hawkes term, radar;
- timing: lagged HRRR;
- curve form: I-splines;
- target and sample design: ordinal, multiclass, hard negatives.

Pairs from different families are complementary, while pairs within a family are partly redundant. The best first bundle needs **no new download and no label change**.

### Upstream drops and a Hawkes term model the line arriving

A discrete-time self-exciting model with covariates is already a standard tool. In the endemic–epidemic `hhh4` model, the mean is an endemic covariate part plus an autoregressive part plus a neighbour-driven part with power-law spatial weights ([`hhh4` vignette](https://mirror.linux.duke.edu/cran/web/packages/surveillance/vignettes/hhh4.pdf)). Porter and White fitted a discrete-time self-exciting Bernoulli hurdle model ([Porter & White 2012](https://projecteuclid.org/journals/annals-of-applied-statistics/volume-6/issue-1/Self-exciting-hurdle-models-for-terrorist/10.1214/11-AOAS513.pdf)). Self-exciting point processes are reviewed by [Reinhart (2018)](https://projecteuclid.org/journals/statistical-science/volume-33/issue-3/A-Review-of-Self-Exciting-Spatio-Temporal-Point-Processes-and/10.1214/17-STS629.pdf) and have been fitted to US hail and thunderstorm-wind reports ([Lo Galbo & Chiodi 2024](https://iris.unipa.it/bitstream/10447/623714/3/s10651-023-00593-4.pdf)).

SquallNet's version keeps v1's out-of-fold log-hazard fixed as the "endemic" offset. It multiplies it by (1 + α K_j), where K_j is the expected kernel mass of upstream drops arriving inside segment j. The kernel combines:

- a normal-CDF timing window around the predicted arrival t̂_k = t_k + d_k/(c|V|);
- a cross-flow Gaussian;
- a source-memory decay;
- a severity weight.

That is 4–6 parameters, fitted by the existing `survival_nll` (`src/squallnet/model.py:147`) in seconds to minutes (`new_method_dossiers.md:116-136`). The multiplicative form lets excitation fire only where the environment supports squalls. The additive Hawkes form is the ablation.

Sources must be METAR or SPECI drops to ≤ 1 mi in falling snow, from reports stamped no later than t − 10 min, at stations not excluded by their own `in_event` or `label_ok` status. SPECIs are issued at the 3, 2, 1 and ½ mi crossings ([FAA JO 7900.5E Change 1](https://www.faa.gov/documentLibrary/media/Order/JO_7900.5E_CHANGE_1.pdf)), so the observation stream records drops promptly. The dossier flags as unchecked whether automated ASOS sites in the region actually issue them every time (`new_method_dossiers.md:168`).

The term cannot help the first station of a storm. That is the job of lift. Its built-in physical check is that the fitted line speed c|V| should lie within 0.5–1.5× the 0–2 km wind. A wildly different speed means the kernel is fitting clustering, not propagation (`new_method_dossiers.md:162`).

### Station-network lift completes the SSP's missing ingredient

Banacos and colleagues left lift out of the SSP on purpose ("Lift is assessed independently"). They found frontogenetic forcing and strong isallobaric rise/fall couplets in their 36-event composite, and noted that pressure rises *follow* the squall ([Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)). The plain station tendency is already a v1 input. The new signal is spatial, and the dossier describes three tiers (`new_method_dossiers.md:46-57`):

- **Tier A (on disk).** Least-squares plane fits over METAR neighbours within about 150 km (the neighbour table exists, `src/squallnet/features.py:132`) give the isallobaric gradient, its along-flow component and its Laplacian, plus surface frontogenesis F and convergence from METAR θ and wind.
- **Tier B (on disk).** The same network fits applied to HRRR station-point θ and u/v at 925 and 850 hPa, plus the forecast surface-pressure trend from f02 to f04.
- **Tier C (Colab).** Byte-range extraction of 6 GRIB messages to compute F on the native 3-km grid, following [MetPy's `frontogenesis`](https://unidata.github.io/MetPy/latest/api/generated/metpy.calc.frontogenesis.html). Grid-relative winds must be used for the finite differences.

F enters as a **5th monotone ingredient** (direction +) on a spline curve, and the isallobaric pattern enters the trigger or excitation side.

Three traps need care (`new_method_dossiers.md:63-68`):

- **The label contains a pressure-jump signal** (`src/squallnet/label.py:64-67`). Tendency features near onset can partly measure the onset in progress, so score the 30-min horizon separately.
- **No T850 input.** Gradients of θ850 are only weak proxies for the lake rule, but still report a lake-masked score.
- **Network features must be computed on the unfiltered grid.**

The evidence for "SSP plus lift" is a single 36-event composite, so the expected gain is a judgement call.

### Lagged HRRR members are the only family that can reorder p180

v1 reads one HRRR hour for every segment (`src/squallnet/features.py:179-205`). Its 60- and 180-min forecasts therefore rank stations almost identically (Spearman 0.984). A per-segment scale on a shared score cannot change that order (`docs/research/reports/ML methods for squall weak spots.md:11`). The dossier found that for an HH:20 issue (cycle c = HH − 1), the on-disk data already hold **3 members for 0–60 min** (c f02, c−1 f03, c−2 f04), **2 for 60–120 min** and **1 for 120–180 min**.

That supports several feature types (`new_method_dossiers.md:288-301`):

- lagged means and maxima of the ingredients;
- NMEP of REFC ≥ 30 dBZ, CSNOW and VIS ≤ 1 mi from the stored 25-km neighbourhood extremes;
- member spread;
- dprog/dt trends;
- f02→f04 front-arrival trends in pressure, temperature and wind direction.

Time-lagged ensembles are underdispersive and need spatial filtering ([HRRR-TLE](https://rapidrefresh.noaa.gov/hrrr/hrrrtle/Welcome.cgi)). Fractional-coverage and NMEP neighbourhoods can lead to different conclusions ([Schwartz & Sobash 2017](https://impacts.ucar.edu/en/publications/generating-probabilistic-forecasts-from-convection-allowing-ensem/)). Blending older runs usually beat discarding them in favour of newer HRRR runs ([Wade & Jirak 2022](https://repository.library.noaa.gov/view/noaa/47684)). Observations dominate up to about +2 h, and NWP gains importance from about +3 h ([Dietz et al. 2019](https://ascmo.copernicus.org/articles/5/101/2019/)). That pattern motivates a structured per-segment trigger weight w_s, optionally decreasing across segments.

Using c−1's f04, which is always posted at least an hour before c's, sidesteps the unmeasured f04 latency. Lagged cycles are missing for the first 1–2 issues of a day, so those values should be flagged as missing, not filled with zero (`new_method_dossiers.md:308-311`). v3 already reads lead-matched segments, so its round-3 Spearman(p60, p180) should be read first (after the rebuild). The dossier did not read it (`new_method_dossiers.md:324`).

### I-spline curves fix the collapse by construction

v1's tanh monotone nets collapse to 1–3 effective units. Constrained monotone networks with bounded activations are known to be "hard to train" and not to "converge to a good solution" ([Runje & Shankaranarayana 2023](https://proceedings.mlr.press/v202/runje23a.html)).

A fixed cubic B-spline basis with non-decreasing coefficients avoids that failure. The coefficients are γ_m = γ₁ + Σ softplus(δ_l), with about 8 knots at training-winter quantiles and a P-spline smoothness penalty. This is the SCAM-style reparameterisation ([Pya & Wood 2015](https://link.springer.com/article/10.1007/s11222-013-9448-7); I-splines from [Ramsay 1988](https://projecteuclid.org/journals/statistical-science/volume-3/issue-4/Monotone-Regression-Splines-in-Action/10.1214/ss/1177012761.full)). It has no hidden units to collapse and about 10 parameters per curve (`new_method_dossiers.md:390-396`). Gupta-style piecewise-linear calibrators are the degree-1 version ([Gupta et al. 2016](https://www.jmlr.org/papers/v17/15-243.html)). Alternating-saturation activations are a smaller code change if splines misbehave ([Sartor et al. 2025](https://arxiv.org/abs/2505.02537)).

The **physics-guided initialisation** fits δ by non-negative least squares to the log SSP factors from `src/squallnet/thermo.py:107-119`. Because it uses only the published formula, not labels, it cannot leak. The expected AP effect is small. The real value is stable curves with bootstrap bands, a fifth curve (lift) that stays identifiable, and a clean offset for the Hawkes term.

### Target redesign helps only if a diagnostic finds the false alarms it would fix

Three designs change or reweight the label. Each would need a dated `notebook.md` entry written by Connor and results under both label versions.

- **The ordinal hazard** shares one linear predictor across visibility thresholds of 1.0, 0.5 and 0.25 mi, with ordered offsets, and keeps strict ≤ 0.5 mi AP as the primary score. Ordered models have precedent for airport low-visibility states ([Kneringer et al. 2019](https://link.springer.com/article/10.1007/s00024-018-1863-4)). Ordinal analysis roughly doubled the information per subject in one clinical trial ([Roozenbeek et al. 2011](https://doi.org/10.1186/cc10240)).
- **The multiclass competing-risks hazard** covers squall, blowing snow, fog and stratiform collapses. Its blowing-snow head needs a wind-excess ingredient: about 7.7 m s⁻¹ threshold for dry snow ([HESS 2021](https://hess.copernicus.org/articles/25/3783/2021/hess-25-3783-2021.pdf); the primary Li & Pomeroy paper is unverified). Radar inputs are excluded, because the classes are defined by radar coverage.
- **Hard-negative days** come from a METAR-only high-activity stratum, with N/n day weights and a test set that is never subsampled. **Doubtful positives** are handled through a noisy-positive likelihood rather than by editing the targets. This follows TorNet's hard nulls and 10–20% smoothing ([Veillette et al.](https://arxiv.org/html/2401.16437v1)).

Each design is gated by a cheap diagnostic. Only **3% of false-alarm weight falls on non-strict drops** (`docs/research/reports/ML methods for squall weak spots.md:9`), which already argues against a large near-miss share. So the near-miss share and the windy-no-snow share of v1's top-k false alarms should be measured first. The dossier suggests stopping a track if its share is below about 10% (`new_method_dossiers.md:208, 260`).

Two of these ideas sit on the plan's cut list. Doubtful-positive smoothing is a form of **weak-supervision labelling**. The spatial holdout discussed below is an **extra region**.

### Newer methods add a threshold tool, not skill

Of the 2023–2026 methods, only Learn-then-Test or conformal risk control earns a small role ([Angelopoulos et al.](https://arxiv.org/abs/2110.01052); [conformal risk control](https://arxiv.org/abs/2208.02814)). It would choose a live alarm threshold with a stated precision or recall guarantee, using event days as the exchangeable unit. The bound will be loose, and "conformal intervals" is on the plan's cut list.

TabPFN v2 is validated to about 10,000 rows ([Hollmann et al. 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC11711098/)), so it is at most a case-control benchmark. Evidential heads and contrastive pretraining are not justified at 237 positives. Trees remain state of the art on medium tabular data ([Grinsztajn et al. 2022](https://arxiv.org/abs/2207.08815)).

### The bundles that fit together

The pairwise compatibility matrix is a mechanism-based prior, not a measured interaction (`new_method_dossiers.md:532-544`). It supports three bundles:

- **Bundle A** (splines, then upstream and Hawkes, then station-network lift): all on disk, no label change, no radar. It covers the first station of a line (lift) and the later stations (Hawkes), and keeps the new curve identifiable (splines).
- **Bundle B** (lagged HRRR, splines and Tier-B lift as a per-segment ingredient): targets lead-time skill.
- **Bundle C** (near-miss or blowing-snow diagnostic, then either ordinal or multiclass, never both, plus hard negatives): label-changing and needs Colab HRRR extraction.

Radar (Bundle D) is deferred. It goes ahead only if Bundle A shows α > 0 and the station network demonstrably misses lines between stations. A and B should run as separate registered arms before they are merged, so that each mechanism metric reads cleanly (`new_method_dossiers.md:569`).

## A ten-step plan ordered by dependency

The plan assumes round-1 items 1–7 (blind label audit, gust-rule erratum, SSP sign, power simulation, confirmatory registration, scorer gaps, deviation log) land first, because they must be done before `holdout-score` runs. Weak-spot codes follow the dossier (`new_method_dossiers.md:7-13`):

- W1: low top precision.
- W2: storm-day false-alarm cluster.
- W3: no 60→180-min ranking change.
- W4: few positives.
- W5: collapsed curves.
- W6: seed noise.

"Expected ΔAP" is a judgement from the notes, not a measurement, and is mostly below the detection limit. **XI** marks items that use the round-3 extended inputs and therefore wait for Step 0.

**Step 0 (prerequisite, not an experiment).** Rebuild the regime features on the unfiltered station × issue grid in `src/squallnet/pipeline.py` / `src/squallnet/features_x.py`. Add the catalog-and-coverage perturbation leakage test. Measure f04 latency from S3 `LastModified`. Decide on `t850_c` and the masked score. Rerun round 3 with at least 3 seeds. Claude writes the code and tests on made-up inputs; Connor runs the rebuild (hours per winter on CPU), the latency measurement and the refits (round 3 took about 20 h of fitting; LightGBM is cheap, `v3@3` needs an overnight run or Colab). The same step builds the shared evaluation infrastructure described in the next section: the ledger, a fixed bootstrap index array and the synthetic-truth harness.

| # | Experiment | Build in | Data | Cost | Weak spot | Expected ΔAP | Novelty for squalls | Key falsifier (thresholds are Connor's) |
|---|---|---|---|---|---|---|---|---|
| 1 | Zero-fit diagnostics + cache-only logit pool / logistic stack | `stack_from_cache` in `src/squallnet/challenger.py` | Cached OOF predictions | Minutes | W2, W6 | +0.003 to +0.010 (60 min) | Low | Log loss below the existing linear pool; pool weight w stable across folds |
| 2 | I-spline curves with SSP initialisation | New module (to keep `model.py`/`model_v3.py` cache hashes) | On disk | 1–2 days code; v1-like fits | W5, W6 | Small | High (no weather use found) | Curve band across 5 seeds ≤ half of v1's; effective df > 3; log-likelihood ≥ v1 in most folds |
| 3 | Physics-offset LightGBM (plus Poisson person-period variant) | New `src/squallnet/hybrid.py`, `@candidate("hyb_offset")` | On disk (XI if F sees regime columns) | ~2.3 h of v1 fits per seed; minutes for LightGBM | W1, W2, W3 | 0 to +0.008 | Moderate (clinical precedent only) | F's gain disappears under within-day permutation of its inputs |
| 4 | Aux offset into the hazard, three-way decomposition | Hazard variant + `AuxGBMX._aux_model` | On disk; **XI** | LightGBM minutes; v1/v3 fits | W4, W1 | +0.005 to +0.02 if real | Moderate–high | Gain shrinks by about half when aux events are subsampled to the strict count |
| 5 | Upstream travel-time features + Hawkes term on the spline offset | New source-detection and kernel module; `survival_nll` | On disk (METAR, HRRR steering wind) | 2–4 days code; seconds–minutes per fit | W2, W1, W3 | No number borrowable; concentrated in second-and-later stations | High (no Hawkes for precipitation onset found) | α > 0 with event-day CI; fitted line speed 0.5–1.5× the 0–2 km wind |
| 6 | Station-network lift as a 5th spline ingredient (Tiers A/B) | Feature function beside `features.obs_features_at`; neighbour table | On disk; Tier C needs Colab | About 1 day per tier; v1-like fits | W2, first-station W1 | Judgement only | High | F curve non-flat in most folds; top-5-day false-alarm share falls |
| 7 | Lagged-HRRR members, NMEP, f02→f04 trends, structured per-segment weights | Long-format hazard on the v3 pattern | On disk (except NEP) | About 1 week code, CPU | W3, W2 | Mainly at 180 min | Moderate | Spearman(p60, p180) falls; trigger weights decrease across segments |
| 8 | Online day frailty | METAR count function + meta-feature in `stack_from_cache` | On disk + cache | Minutes | W2 | Small overall, larger on storm days | High | κ > 0; late-day false-alarm share falls |
| 9 | Physics-student distillation | Copy of `fit_v3` with a mimic term | Cache of the cross-fitted teacher (XI if teacher is `lgbm_aux_x`) | v1/v3-like fits | W5, W1 | Up to the teacher's level | Moderate | Fidelity R² high on test-winter logits and curve bands narrower |
| 10 | Near-miss / blowing-snow diagnostic, then ordinal **or** multiclass, plus hard negatives | `LabelParams` catalogues; competing-risks hazard; day sampler | Partly new (Colab HRRR for extra days) | 1–2 weeks + Colab | W4, W1, W2 | Conditional | Moderate–high | Diagnostic share below ~10% stops the track; strict AP non-inferior |

### Steps 1–3: cheap checks, then the curve and the offset

**Step 1** runs before anything is fitted. From cached out-of-fold predictions, compute:

- the v1–LightGBM false-alarm overlap;
- the near-miss and windy-no-snow shares of the top-k false alarms;
- Spearman(p60, p180) for tuned LightGBM and (after Step 0) v3;
- the top-5-day false-alarm share at equal day weights, which checks whether the 55% figure partly reflects non-event days weighted about 3× (`docs/research/reports/ML methods for squall weak spots.md:91`).

Then compare three pools: the existing linear pool of calibrated probabilities, a logit pool followed by Platt, and a 2–3-parameter logistic stack. The notes expect the last two to have lower log loss at similar AP. If the linear pool wins, the members are less complementary than assumed (`hybrid_combinations.md:349-354`). If seed-bagged single members give the same gain as the cross-model pool, the gain was variance. Claude can write `stack_from_cache` so that it returns the `oof_predictions` columns, which lets `compare` and `FastAPBootstrap` run unchanged. Connor runs it.

**Step 2** replaces `MonotoneNet` (`src/squallnet/model.py:42-57`) with the spline curve, using `SplineTransformer` and `scipy.optimize.nnls` for the SSP initialisation. It is tested as one rung of an ablation ladder against v1 at matched settings, with 5 seeds. The notes propose these candidate falsifiers (`new_method_dossiers.md:410-415`):

- effective df above 3 for at least 3 of 4 curves;
- a 5-seed curve band at most half of v1's;
- held-out survival log-likelihood at or above v1's in at least 4 of 5 folds;
- pooled AP non-inferior.

Pair it with the synthetic-truth recovery test, which checks whether splines recover planted SSP-shaped curves at 237 positives where tanh nets do not.

**Step 3** builds the cheap parametric-offset variant first (minutes), then the cross-fitted v1-offset variant, with the a·o + b alignment fitted on inner out-of-fold offsets (`hybrid_combinations.md:79, 100`). Its candidate test has four parts (`hybrid_combinations.md:104-110`):

- the gain over physics alone;
- non-inferiority to the GBM alone on the same inputs;
- disappearance of the gain when F's inputs are permuted within day blocks;
- a fall in the top-5-day false-alarm share.

If the gain over physics alone fails, "the GBM adds nothing beyond physics" is itself reportable. The Poisson person-period variant needs a long-format expansion that reuses `SEG_EDGES_MIN` (`src/squallnet/model.py:39`). With the extended columns it needs Colab memory, about 2.3 GB (`hybrid_combinations.md:392`). Claude should first unit-test the interaction between `eval_init_score` and the `average_precision` early-stopping metric on made-up data, because `AuxGBMX` relies on it and it was not checked in the documentation (`hybrid_combinations.md:114`).

### Steps 4–7: auxiliary events and the new physical evidence

**Step 4** waits for Step 0. It fits the three aux variants (base inputs, rebuilt regime, subsampled aux events), then moves the winner into the hazard as κ_s · ℓ_any, with one softplus-positive κ per segment. The multi-task-heads version carries negative-transfer risk, so if it is tried, its λ_k should be fixed in advance rather than tuned (`hybrid_combinations.md:311`). The candidate falsifiers are (`hybrid_combinations.md:313-316`):

- κ's interval excludes 0;
- the held-out main-task log-likelihood improves in at least 4 of 5 folds;
- the gain shrinks by at least half when aux events are subsampled;
- the non-strict false-alarm share (now 3%) does not rise beyond a set amount.

Lake-effect aux targets overlap the label's exclusion rule, so a masked score applies.

**Step 5** precomputes, for each row, a sparse list of upstream sources (within 300 km upstream and 0–4 h old) from the METAR stream. It fits α, c, σ_t, σ_y, τ and the severity weight by L-BFGS within leave-one-winter-out folds, with event-day bootstrap and profile-likelihood intervals for α. The travel-time features alone (count of sources arriving per segment, nearest-ETA severity, an "ETA already passed" flag) form the GBM ablation (`new_method_dossiers.md:131-142`). The target station's own earlier drops are excluded from the kernel or modelled separately. α and σ_t may trade off, so σ_y should be fixed or given a weak prior. Candidate falsifiers (`new_method_dossiers.md:157-163`):

- α > 0 with an event-day CI;
- held-out log-likelihood above the offset alone in at least 4 of 5 folds;
- higher AP for second-and-later onsets of a day;
- top-5-day share below a set level;
- a plausible line speed.

**Step 6** implements Tier A from METAR and Tier B from HRRR station points, then tests lift as a 5th spline ingredient against the Step-2 model. Candidate falsifiers (`new_method_dossiers.md:72-78`):

- the top-5-day false-alarm share falls;
- within-day station AP rises;
- the F curve's exp(g) range across the 5th–95th percentiles exceeds 1.5 in most folds;
- pooled AP is not worse beyond the margin.

Tier C (MetPy frontogenesis plus `MAXUVV`, `MSLMA` and `CAPE:surface`) is a Colab notebook that Claude prepares and Connor uploads. It is roughly a quarter of the original extraction's download, an unmeasured estimate (`new_method_dossiers.md:56-57`).

**Step 7** builds the lagged-member and trend features per segment in long format on the v3 pattern (`src/squallnet/model_v3.py:43,182-199`), with w_s = softplus(·) trigger weights. Candidate falsifiers (`new_method_dossiers.md:318-321`):

- Spearman(p60, p180) drops to about 0.95 or below;
- 180-min AP rises against v1 with 60-min AP non-inferior;
- the trigger weights decrease from segment 1 to 4 in most folds.

If Spearman falls but 180-min AP does not rise, the HRRR timing signal is not skilful at 2–3 h for squalls, which is itself a finding.

### Steps 8–10: post-model layers and the label-changing track

**Step 8** is cheap once Step 1's cache helper exists. It adds a METAR station-hour counter next to `features.obs_features_at` and fits κ and a on the validation winter. It also needs a leakage test that perturbs catalogue and future-coverage data and asserts the feature is unchanged. The mechanism metric is the share of false-alarm weight falling 3 or more hours after a day's first alarm (`hybrid_combinations.md:199, 207-210`).

**Step 9** waits for the best teacher from Steps 3–4. It adds `distill_lambda` and teacher-logit columns to a copy of `fit_v3`, putting the mimic term beside the `survival_nll` line (`src/squallnet/model_v3.py:285-293`). The teacher's training-row predictions must be cross-fitted, and λ is chosen on the validation winter only. An EBM student is an optional cross-check. `interpret` is not in the venv yet, and installing it into the project venv is allowed. Memory on the laptop is unverified, so Colab is preferred (`hybrid_combinations.md:256-259`).

**Step 10** runs its diagnostics in hours. Only a large share justifies building the 1.0- and 0.25-mi catalogues from `LabelParams` (`src/squallnet/label.py:28-30`), the class rules (`src/squallnet/lakefinal.py:52-59`, `src/squallnet/radar.py:249-252`), or the extra hard-negative days, which need Colab HRRR extraction (`src/squallnet/cli.py:804`, `src/squallnet/pipeline.py:169-188`). Connor writes the class rules and doubt-score definitions in advance. They must come from label covariates, not from Claude's earlier hand-check verdicts, which were not independent (`new_method_dossiers.md:456`). The ¼-mi head also supplies the sub-label the SQW comparison needs.

### Who does what in every step

The division is the same throughout. **Claude** writes code and unit tests on small made-up inputs, marks AI-written sections, logs each change set in `ai_log.md`, prepares resumable Colab notebooks, and may commit its own code locally after saying so. **Connor** writes every registration in `results/challengers/protocol.md`, chooses every margin and threshold, runs every feature rebuild, download, catalogue build, fit and comparison that produces a number, and writes any `notebook.md` entry. Every result is labelled exploratory. None is eligible for the 2025–26 holdout, which stays reserved for the frozen v1, and nothing alters the live model, its calibrator or the Actions schedule.

## Design the experiments around 85 event days

### Screen components factorially; reserve the ladder for the physics claim

For components that can be switched on and off, a two-level fractional factorial uses every fit to inform every main effect. In Collins and colleagues' comparison with six factors, a Resolution IV half fraction needed N = 800, against 4,728 for one-experiment-per-factor designs. Resolution III designs produced a spurious effect in their simulation ([Collins, Dziak & Li 2009](https://pmc.ncbi.nlm.nih.gov/articles/PMC2796056)). The Multiphase Optimization Strategy formalises the split between screening components and a single confirmatory evaluation of the assembled package ([Collins, Murphy & Strecher 2007](https://doi.org/10.1016/j.amepre.2007.01.022)).

In SquallNet the event days are shared by every arm, so the factorial averages away **seed noise, not day noise**. With seed SD 0.006 (AI arithmetic, `screening_design.md:40-45`):

| Design | Seed SE per effect | Interactions? |
|---|---|---|
| One single-seed candidate against single-seed v1 | about 0.0085 | No |
| One-at-a-time ladder, 3 seeds per arm (24 runs) | about 0.0049 | No |
| 16-run fractional factorial over 7 components, one seed per run | about 0.003, for all 7 effects at once | Two-way chains estimable |

The day-sampling floor of about 0.005–0.0075 remains, so effects much below about 0.014–0.02 stay undetectable.

The notes propose three tracks (`screening_design.md:47-66`):

- **Track A (LightGBM toggles).** A 2^(7−3) Resolution IV or 2^(5−1) Resolution V design. That is 16 runs × 5 folds = 80 fits, a few CPU hours, each run with its own seed. It includes a **placebo factor**: a day-permuted column toggled like a real component, serving as an empirical null in the spirit of knockoff negative controls ([Barber & Candès 2015](https://doi.org/10.1214/15-AOS1337)).
- **Track B (hazard-network toggles).** At most 3–4 structural toggles in a 2^(4−1) design: 40 fits, about 5 h, one Colab session.
- **Track C (post-hoc).** Pooling, stacking and seed ensembles on the cache, in minutes.

Each contrast is analysed on the same day-bootstrap resamples. Seed scatter is checked with Lenth's pseudo-standard error over the high-order contrasts ([Lenth 1989](https://doi.org/10.1080/00401706.1989.10488595)).

The factorial answers "average effect over contexts". The physics claim instead needs simple effects in the frozen recipe's context: no monotonicity, a matched unconstrained MLP, no trigger and so on. Round-1 item 11's **ablation ladder** stays the right tool for that claim (`screening_design.md:68`). Interactions need roughly ≥ 0.02 AP to be seen. So name in advance only 1–3 pairs with a mechanistic reason to interact (for example lift × upstream), keep them clear of aliasing, and report every other interaction as an interval, never as "no interaction" (`screening_design.md:70-73`).

Successive halving and Hyperband suit hyperparameters with an informative low-budget signal ([Jamieson & Talwalkar 2016](https://proceedings.mlr.press/v51/jamieson16.html); [Li et al. 2018](https://jmlr.org/papers/v18/16-558.html)). For method components, racing should be used only to **eliminate** clear losers ([López-Ibáñez et al. 2016](https://doi.org/10.1016/j.orp.2016.09.002)). Promoting the "best" after one or two folds picks the luckiest seed (`screening_design.md:77`). Tuning budgets should be comparable across v1 and LightGBM, or reported as expected-best-validation curves ([Dodge et al. 2019](https://aclanthology.org/D19-1224/); unbiased estimator in [Tang et al. 2020](https://arxiv.org/abs/2004.13705)). Unequal tuning has manufactured architecture "wins" before ([Melis, Dyer & Blunsom 2018](https://arxiv.org/abs/1707.05589); [Lipton & Steinhardt 2019](https://queue.acm.org/detail.cfm?id=3328534)).

### One ledger for every test ever run

About 44 tests from rounds 1–3 already exist. Every new factorial effect, hybrid and crashed run belongs in the same chronological ledger with its registration date. The notes suggest three layers, which Connor can adopt in whole or in part (`screening_design.md:80-85`):

1. **Exploratory columns:** Benjamini–Hochberg; an online-FDR column such as LORD++, because each round's tests existed only because of earlier results ([Javanmard & Montanari 2018](https://doi.org/10.1214/17-AOS1559); [onlineFDR](https://bioconductor.org/packages/release/bioc/vignettes/onlineFDR/inst/doc/theory.html)); and project-wide Holm as the most conservative column.
2. **A confirmatory family of 1–3 hypotheses,** fixed before fresh data are scored.
3. **FWER control for that family** by a fixed sequence or a graphical gatekeeping procedure ([Bretz et al. 2009](https://doi.org/10.1002/sim.3495)).

The ledger also feeds the empirical-Bayes τ estimate behind the winner's-curse shrinkage. The between-recipe variance of the ΔAP estimates, minus their average squared SE, gives τ, and Andrews-style selection-adjusted intervals for the round-3 family can be computed from the shared resamples in minutes (`screening_design.md:240-241`).

### Seeds, secondary metrics and the forecaster's dilemma

The seed rules are:

- at least **3 seeds** per screening arm and **5** for v1 and any finalist;
- compare against the seed-bagged better member;
- report seed ensembles as separate models.

Seed variance can rival the differences between methods ([Bouthillier et al. 2021](https://arxiv.org/abs/2103.03098)). Use `deterministic=True` and a fixed thread count in LightGBM, and log every seed ([LightGBM parameters](https://lightgbm.readthedocs.io/en/latest/Parameters.html)).

AP is rank-only and not a proper score. Empirical AUC is "not generally a proper scoring rule" ([Byrne 2016](https://doi.org/10.1214/16-EJS1109)), and the notes found no equivalent proof for AP specifically. Log and Brier scores are proper ([Gneiting & Raftery 2007](https://doi.org/10.1198/016214506000001437)). More sensitive secondaries, each registered *one at a time* before the run, are (`screening_design.md:107-122`):

- **Per-day log score or Brier, summed over all days,** tested by paired day-level differences.
- **The component's held-out log-likelihood gain,** the efficient test for lift, Hawkes and splines.
- **Within-event-day station AP** (mean over event days), paired with a day-level AP for "when" skill. Randomization, bootstrap and paired t tests behave similarly on such per-query averages, while Wilcoxon and sign tests have poor power ([Smucker, Allan & Carterette 2007](https://doi.org/10.1145/1321440.1321528)).
- **Storm-day false-alarm share.** "Storm days" must be defined by an issue-time rule, for example the top-k regional HRRR or SSP days, never by observed onsets. Verifying only where extremes occurred "may discredit even the most skillful forecasters" ([Lerch et al. 2017](https://doi.org/10.1214/16-STS588)).
- **Spearman(p60, p180) and effective units.** These are outcome-free mechanism checks that cannot overfit labels but can be gamed, so each is paired with a skill score.

Choosing among several secondaries after seeing them recreates the multiplicity problem. Small-sample AUC-PR intervals can also undercover ([Boyd, Eng & Page 2013](https://doi.org/10.1007/978-3-642-40994-3_29)), which the synthetic-truth runs can check.

### Fresh evaluation signal without the holdout

Two routes add real evidence, and one calibrates the pipeline.

**A spatial holdout region** on the same 2020–25 winters, labelled with the frozen label, estimates transfer skill. It is the most promising route, and it doubles as round 1's physics-transfer test. Scoring every eligible station-hour in the new region is design-based inference for that region, which sidesteps the debate over spatial cross-validation ([Wadoux et al. 2021](https://doi.org/10.1016/j.ecolmodel.2021.109692); compare [Roberts et al. 2017](https://doi.org/10.1111/ecog.02881) and [Ploton et al. 2020](https://doi.org/10.1038/s41467-020-18321-y)). Choosing the region is Connor's call, and the notes give a procedure for it (`screening_design.md:163-171`):

- measure predictor-space overlap with the area of applicability ([Meyer & Pebesma 2021](https://arxiv.org/abs/2005.07939));
- measure the shared-day fraction with v1-region event days;
- run a blind label-validity sample before trusting any score, since Plains drops are often blowing snow;
- exclude a buffer of stations within the measured dependence range of the v1 border ([Valavi et al. 2019](https://doi.org/10.1111/2041-210X.13107));
- never refit, recalibrate or tune thresholds on the region.

"Extra regions" is on the plan's cut list, and G0 gates the downloads, so this needs Connor's explicit decision to un-cut it.

**The pre-2020 winters** (2018–20) are fresh and in-region. They add roughly 20–48 event days, which is enough to estimate but not alone enough to confirm a ~0.015 effect. They are on HRRRv3 ([Dowell et al. 2022](https://doi.org/10.1175/WAF-D-21-0151.1)), and pre-2020 1-minute station coverage is unverified (`screening_design.md:174-179`).

**Synthetic-truth recovery** adds no skill evidence. It measures the screen's power and false-positive rate at known effect sizes. The idea is to plant λ = exp(β₀ + Σ f_k + g + u_day) on the real feature matrix, with a day random effect that reproduces the observed clustering, at 1×, 2×, 5× and 10× the onset count. Then run the whole factorial and ledger on the synthetic labels and check the coverage of the day-bootstrap intervals ([Mamalakis, Ebert-Uphoff & Barnes 2022](https://doi.org/10.1017/eds.2022.7); `screening_design.md:181-186`).

### Cache everything so screening costs fits, not features

Features are the expensive layer and are built once. Fits cost minutes for LightGBM and longer for the networks. Evaluation costs seconds. The notes recommend three pieces of infrastructure (`screening_design.md:278-299`):

- **A feature store:** one float32 Parquet file per winter holding the union of candidate columns, read column by column.
- **LightGBM Datasets:** built once per fold and column set with `free_raw_data=True` and validation sets referencing the training set. `init_score` is not saved in binary files, so it must be re-set after loading ([LightGBM `Dataset`](https://lightgbm.readthedocs.io/en/latest/pythonapi/lightgbm.Dataset.html)).
- **A shared prediction cache:** keyed by recipe hash, fold and seed, with every contrast computed on one saved bootstrap index array.

Network tracks go to Colab as manifest-driven, checkpointing notebooks with units of 30–45 min, because Google does not publish free-tier limits ([Colab FAQ](https://research.google.com/colaboratory/faq.html)). The calendar is dominated by extraction projects: Tier-C lift, hard-negative days, a spatial region or radar. Choosing *one* of them deliberately matters more than any modelling choice.

## Conclusion

The round-2 notes change the project's question from "which model wins" to "which piece of evidence, added to a physics model that stays in charge, passes a test it could have failed". That framing turns the power problem into a strength for the interview. A fitted line speed close to the steering wind, a non-flat lift curve, a falling Spearman(p60, p180) and an excitation weight with an interval above zero are each a physical claim that holds or fails on 85 event days, even when AP cannot separate the arms. The cheapest and most defensible path also turns out to be mostly on disk: splines, upstream drops, station-network lift, lagged HRRR members and cache-only pooling need no new download and no label change.

The second lesson is about trust in numbers that already exist. The round-3 headline, the hybrid expectations and the bundle ordering all sit behind one engineering fix, recomputing the regime features before the row filter, and behind an honest ledger that counts every test. Once those exist, a single-component challenger tested on a fresh region is the only realistic route to a confirmatory result before the fair. Anything else should be reported as an interval, a mechanism outcome and its place in the ledger. That is still a stronger scientific result than an AP margin that would not survive a second seed.
