AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Hybrid combinations of the physics hazard and gradient boosting

Scope and rules for these notes:
- This is advice for Connor, not text for his paper.
- Every design here is retrospective or exploratory work on the five development winters (2020–21 to 2024–25), or on a fresh region. None replaces the frozen live model. None touches the 2025–26 holdout, the raw 2025–26 station files, the `live-data` branch or the live logs. None of those was opened, listed or counted for these notes.
- Only code and results files on `main` were read.
- Any design that uses the round-3 extended inputs (`features_x.py`) inherits the open leakage problem. The regime columns were averaged over rows already filtered by `~in_event & label_ok` (`src/squallnet/pipeline.py:240`, `src/squallnet/features_x.py:73-114`). `t850_c` is also an input. Those features need rebuilding on the unfiltered station × issue grid before any hybrid built on them can be trusted (audit report, upgrade item 8).
- Citations marked † are classic papers. Their DOIs come from reference knowledge and were not re-fetched in this session; the student should click them once. Items marked UNVERIFIED could not be confirmed at all.

## Q0. What the existing results say about redundancy and complementarity

### Takeaway
v1 and LightGBM are only moderately complementary. An untuned equal blend gained about +0.004 AP at 60 min (not significant) and +0.009 at 180 min (CI above zero). Most of the "complementarity" between folds is the same size as seed noise. The largest exploratory gains came from new inputs and from auxiliary events, not from combining models. Expect any hybrid built from the *same inputs* to gain no more than about 0.005–0.01 AP, which is below the 0.014–0.021 minimum detectable difference. Hybrids therefore need mechanism tests, not just AP.

### Cited Findings
- **Equal blend.** An equal-weight mean of the Platt-calibrated v1 and monotone LightGBM probabilities scored:
  - 60 min: AP 0.0423 vs v1 0.0381, Δ +0.004 (95% CI −0.003 to +0.012), 3 of 5 folds won;
  - 180 min: AP 0.0472 vs 0.0382, Δ +0.009 (CI +0.002 to +0.018), 4 of 5 folds won;
  - its worst winter (0.036) was near v1's and above both LightGBMs'.

  Source: `results/diagnostics/analysis_dev.md:122-132`, `results/diagnostics/calibration_blend.json`.
- **The existing blend is calibrate-then-linear-pool.** It averaged each model's per-fold Platt probabilities and did not recalibrate afterwards (`D:\claude\scratch\run_calibration_blend.py`, lines 94-99; a scratch script, not repo code).
- **60-min per-fold AP, v1 vs `lgbm_tuned`:**

  | Fold | v1 | `lgbm_tuned` |
  |---|---|---|
  | 2020 | 0.068 | 0.045 |
  | 2021 | 0.060 | 0.093 |
  | 2022 | 0.039 | 0.031 |
  | 2023 | 0.049 | 0.079 |
  | 2024 | 0.052 | 0.042 |

  The same v1 recipe with seed 1 scored 0.056 rather than 0.068 on the 2020 fold. Fold-level swings of about 0.012 are therefore within seed noise. Source: `results/challengers/compare_round3.json` (per_fold_ap, horizon 60).
- **Winter-to-winter volatility.** v1's per-winter AP has sd 0.011; tuned LightGBM's 0.027 and monotone LightGBM's 0.028 (`results/diagnostics/analysis_dev.md:98`). The models differ more in *stability* than in average skill, which is the classic case where averaging helps.
- **Additive structure is enough on these inputs.** Additive monotone LightGBM (`lgbm_add_x`, every feature in its own interaction group) scored 0.0565 at 60 min, against 0.0482 for unconstrained `lgbm_x` and 0.0447 for `lgbm_mono_x`. The physics hazard on the same extended inputs (`v3@3`, a 3-seed mean) scored 0.0575 (`results/challengers/compare_round3.json`). These are exploratory and possibly optimistic numbers (see scope).
- **Monotone constraints did not cost ranking on the base inputs:** monotone LightGBM 0.041 vs unconstrained 0.042 (`results/diagnostics/analysis_dev.md`, section 3).
- **False alarms are clustered:** 55% of false-alarm weight falls on 5 of 34 days, and only 3% falls on non-strict visibility drops (`results/diagnostics/analysis_dev.md:88-92`).
- **Ensemble theory.** Ensembles gain only through member diversity. Diversity measures (Q-statistic, correlation of errors) relate to ensemble accuracy only loosely — [Kuncheva & Whitaker 2003†](https://doi.org/10.1023/A:1022859003006).
- **Clinical precedent.** In clinical prediction, a systematic review found no average performance benefit of ML over logistic regression when comparisons were at low risk of bias, a warning that flexible-model gains on small event counts are often illusory — [Christodoulou et al. 2019†](https://doi.org/10.1016/j.jclinepi.2019.02.004).

### Inferences
- **Same 18 inputs (v1 + `lgbm_tuned`/`lgbm_mono`).** The two models see identical inputs and both respect the ingredient directions, so their differences come only from functional form: a trigger MLP against trees. Expect high redundancy, which matches the measured +0.004 at 60 min.
- **v3 + `lgbm_x`.** Also identical inputs. The physics model already matches the GBM there, so combining them is mostly variance reduction.
- **v1 + `lgbm_x`.** Different inputs. Any gain is an *input* effect wrongly credited to the combination. Always compare a hybrid against the better single member trained on the union of its inputs.
- **Complementary signals that do exist:**
  - **Stability.** v1 is steadier between winters.
  - **Horizon structure.** LightGBM separates 60 from 180 min better, because v1 reuses one HRRR snapshot (Spearman p60–p180: v1 0.984, tuned LightGBM 0.806, monotone LightGBM 0.815; `results/diagnostics/analysis_dev.md:64-70`).
  - **Auxiliary events.** `lgbm_aux_x` brings in information from about 5× more catalogued collapses.
- **Diagnostics to compute first,** from cached out-of-fold predictions (no refits; Connor runs):
  - Spearman correlation of the two models' logits among positives and among the top 0.1% of negatives;
  - Jaccard overlap of the top-500 false alarms;
  - Yule's Q-statistic at the transferred threshold.

  If the false-alarm overlap is high (say Jaccard > 0.6), no combination can remove the storm-day cluster.

### Gaps
- No published study was found that reports error correlation between a physics-structured hazard and a GBM for a rare weather event. The size of the complementarity has to be measured here.
- `compare_round3.json` holds single-seed GBMs against a 3-seed `v3@3`, so seed counts are unequal.

---

## Q1. Physics hazard as an offset or prior for boosting (residual boosting)

### Takeaway
This is the most defensible hybrid. The GBM learns only a multiplicative correction to the physics hazard, and the codebase already contains the whole mechanism (`AuxGBMX` uses `init_score`, cross-fitting by winter and `eval_init_score`). Restrict the correction's inputs to trigger, context and regime features so that the physics model alone owns the SSP ingredient curves. Cross-fit the offset.

### How it works
1. **Physics offset.** For horizon h, take the physics cumulative hazard H_h(x) = Σ_{s ≤ h} exp(η_s(x)) Δ_s and P_h = 1 − exp(−H_h) (`src/squallnet/model.py:127-145`). Set the offset o_h(x) = logit(P_h). At these rates (P ≈ 1e-4), logit P ≈ log P ≈ log H. The boosting model is

   logit p_h(x) = o_h(x) + F_h(z),

   where F_h is a shrunken tree ensemble. Then p_h ≈ H_h · exp(F_h), so exp(F_h) reads as a hazard-ratio correction: "the ML says this hour is 2× riskier than the physics says". With F = 0 the model is exactly the physics model.
2. **Who owns which inputs.** z = trigger, context and regime columns (rebuilt without leakage) but *not* the four ingredients. Alternatively, allow the ingredients with LightGBM `monotone_constraints` in the physics direction plus `interaction_constraints=[[i] for i in ...]`, which gives an additive correction like `lgbm_add_x` (`src/squallnet/challenger.py:229-232`).
3. **Cross-fitting.** For each outer fold (`fold_plan`, `src/squallnet/challenger.py:53-63`), fit the physics model by inner leave-one-winter-out across its three training winters to get offsets for the training rows. Then fit it on all three training winters for the validation and test rows. This is exactly what `AuxGBMX.fit` does for its any-collapse model (`src/squallnet/model_v3.py:111-135`).
4. **Prediction.** score = o_h + `model.predict(X, raw_score=True)`, then the running maximum over horizons, as in `AuxGBMX.predict` (`src/squallnet/model_v3.py:137-145`).
5. **Cheap variant (no neural net in the loop).** Use a 5-parameter parametric physics offset: a logistic or cloglog regression on the four ingredients (or log SSP) fitted per fold. Few parameters means in-sample ≈ out-of-sample, so cross-fitting matters little.
6. **mboost-style variant.** "Boosting with a fixed physics baseline" where the baseline's slope is also learned: first fit logit p = a · o_h + b on inner out-of-fold offsets, then boost from a · o_h + b.

### Cited Findings
- **Gradient boosting starts from an initial function F_0.** Any fixed function can play that role, with the trees fitting the gradient of the loss around it — [Friedman 2001†](https://doi.org/10.1214/aos/1013203451); offsets in component-wise and model-based boosting — [Bühlmann & Hothorn 2007†](https://doi.org/10.1214/07-STS242); mboost tutorial (offset argument, monotone and spline base learners) — [Hofner et al. 2014†](https://doi.org/10.1007/s00180-012-0382-5).
- **Clinical analogue: mandatory covariates through an offset.** Binder & Schumacher (2008) adapted offset-based boosting to Cox models so that mandatory clinical covariates stay unpenalized while high-dimensional features are boosted. They report that including the mandatory covariates "can substantially improve prediction" in lymphoma data — [Binder & Schumacher 2008, BMC Bioinformatics 9:14](https://doi.org/10.1186/1471-2105-9-14).
- **"Does the flexible model add value beyond the established one?"** Boulesteix & Hothorn (2010) combine logistic regression on clinical predictors with boosting on molecular data and test the added predictive value with a permutation test. They note that pre-validation can mis-state that value in either direction when the two predictor sets are correlated — [Boulesteix & Hothorn 2010, BMC Bioinformatics 11:78](https://doi.org/10.1186/1471-2105-11-78). Whether their boosting step is implemented as an offset could not be confirmed (full text blocked): UNVERIFIED detail.
- **LightGBM mechanics** (verified in source). `BoostFromAverage` runs only `if (models_.empty() && !train_score_updater_->has_init_score() && ...)`. A supplied `init_score` therefore switches off boost-from-average — [LightGBM `src/boosting/gbdt.cpp`](https://raw.githubusercontent.com/microsoft/LightGBM/master/src/boosting/gbdt.cpp). The prediction path does not add the training init score, so the offset must be added by hand, as `AuxGBMX.predict` already does (`src/squallnet/model_v3.py:137-145`). `init_score` is documented as the score boosting starts from — [LightGBM LGBMModel docs](https://lightgbm.readthedocs.io/en/stable/pythonapi/lightgbm.LGBMModel.html).
- **Exploratory evidence that init-score transfer works in this codebase.** `lgbm_aux_x` (any-collapse log-odds as init score) gave the largest round-3 AP: 0.076 at 60 min, Δ +0.038 vs v1 (`results/challengers/compare_round3.json`). The audit flags this as possibly optimistic (regime-feature leakage, single seed, failed Holm) ([audit report, round-3 section](../../reports/SquallNet%20audit%20and%20literature%20review.md)).
- **Cost.** One v1 fit takes about 7 min on this CPU when uncontended, and 80–120 min when another job shares the CPU (`results/challengers/protocol.md:67`).

### Inferences
- **Expected AP.** The residual cannot be worse than the GBM alone by much: if the offset is useless, early stopping still learns F, but from a worse start. It should beat the equal blend only if real residual signal sits in features the physics model ignores (context, regime, lead-matched HRRR). On the 18 base inputs, expect about +0.000 to +0.008 over the better member at 60 min. That is a judgement and below the detectable difference. With rebuilt extended inputs it is the natural successor to `lgbm_aux_x`.
- **Storm-day false alarms.** These fall only if F learns a negative correction on high-SSP, low-trigger regime hours. That needs leak-free regime or forcing features in z. Mechanism metric: the top-5-day share of false-alarm weight at the transferred threshold falls from 55% (fixed target, registered in advance).
- **Interpretability.** This is the best of all the designs. The four SSP curves and the trigger stay exactly as fitted. Report:
  1. the distribution of exp(F) on the top 1% of rows;
  2. the share of top-k alarms whose rank would change by more than a factor of 2 without F;
  3. SHAP or partial dependence of F on its few inputs.

  "The physics explains the environment, and ML corrects the timing and storm context" is an easy story to defend in the interview.
- **Overfitting risk: medium.**
  - An offset that is not cross-fitted is the main trap. In-sample physics fits training positives too well, so F learns too little and test performance drops.
  - There is also a subtle scale mismatch. Inner offsets come from models trained on 2 winters, the test offset from 3. Fit the a · o + b alignment step on the inner out-of-fold offsets to absorb it.
- **CPU.** Cross-fitted v1 offsets cost 3 inner + 1 outer fits per fold: 20 fits ≈ 2.3 h per seed uncontended. `v3` is slower (overnight or Colab). The LightGBM part takes minutes per horizon. The parametric-offset variant takes minutes overall.
- **Memory.** About 1.19 M rows × ~120 float32 columns ≈ 0.6 GB. Cast to float32 and build `lgb.Dataset` with `free_raw_data=True`.
- **Plug-in.** A new class beside `AuxGBMX` in a new module (for example `src/squallnet/hybrid.py`, so `model_v3.py`'s cache hash stays unchanged). Constructor takes a physics `fit_fn` (`model.fit` or `model_v3.fit_v3`); `fit()` cross-fits the offsets and trains `TunedGBM`-style LightGBMs with `init_score` and `eval_init_score`. Register it with `@candidate("hyb_offset")` in `challenger.py` and run it through `compare`.
- **Falsifiable development test** (register in `results/challengers/protocol.md` before fitting):
  - (a) AP(offset) − AP(physics alone) has a lower CI bound above 0, and held-out survival log-likelihood improves in at least 4 of 5 folds;
  - (b) AP(offset) ≥ AP(GBM alone, same inputs) − m;
  - (c) permuting F's inputs within day blocks (Boulesteix–Hothorn style) removes the gain;
  - (d) the top-5-day false-alarm share falls.

  If (a) fails, the GBM adds nothing beyond physics, which is itself a reportable finding. If (b) fails, the physics prior hurts.

### Gaps
- No meteorological paper was found that uses a physics-structured hazard as a LightGBM offset for a rare-event classifier. The closest precedents are clinical (above).
- The interaction between the `average_precision` early-stopping metric and `eval_init_score` was not checked in the documentation. `AuxGBMX` already relies on it, so it is worth a unit test on made-up data.

---

## Q2. Stacking and blending: logistic stacking, rank averaging, convex blends, seed bagging, Super Learner

### Takeaway
With 35–61 weighted onsets per validation winter, the meta-learner must have 1–3 parameters. The cheapest honest version needs no new fits: fit it on each fold's validation winter (where Platt is already fitted) from cached predictions. Pool in logit or log-hazard space, then calibrate once. Prefer logit pooling to rank averaging.

### How it works
- **Level-one data.** `oof_predictions` already caches each member's raw probabilities for the fold's validation rows and test rows (`part == "valid"` / `"test"`, `src/squallnet/challenger.py:333-377`).
- **Meta-learners, in order of increasing capacity.** Let z_j = logit(raw p_j) for member j.
  - M1, equal logit pool: z = (z_1 + z_2)/2, then Platt on the validation winter. This is a geometric pool; for rare events it multiplies hazards.
  - M2, convex logit pool: z = w z_1 + (1 − w) z_2 with w ∈ [0,1] chosen on the validation winter by log loss (one parameter), then Platt.
  - M3, logistic stack: logit p = b_0 + b_1 z_1 + b_2 z_2 with b_1, b_2 ≥ 0, fitted once on the validation winter. It *is* the calibrator; do not add Platt on top.
  - M4, Super Learner: the convex or NNLS meta-learner over K > 2 candidates, using nested cross-validation.
- **Fully nested option.** For each outer test winter, rebuild level-one data by inner leave-one-winter-out over the other four winters: 5 × 4 = 20 base fits per learner per seed. Costly for the neural nets, so use M1–M3 on the validation winter first.
- **Rank averaging.** Average the within-fold ranks, then Platt the averaged rank. Not recommended (see inferences).
- **Seed bagging.** Average 5+ seeds of each member *before* combining. Variance reduction only.

### Cited Findings
- **Foundations.** Stacked generalization trains the combiner on cross-validated level-one predictions — [Wolpert 1992†](https://doi.org/10.1016/S0893-6080(05)80023-1). Non-negativity constraints on stacking weights are what made stacked regressions work — [Breiman 1996†](https://doi.org/10.1007/BF00117832). The Super Learner's oracle property says the cross-validated combination performs asymptotically as well as the best combination — [van der Laan, Polley & Hubbard 2007†](https://doi.org/10.2202/1544-6115.1309).
- **Rare outcomes.** Phillips et al. define the effective sample size for a binary outcome as n_eff = min(n, 5 × n_rare), because information is limited by the minority class. They tie the number of cross-validation folds and the learner complexity to n_eff — [Phillips, van der Laan, Lee & Gruber 2023, Int J Epidemiol 52(4):1276-1285](https://doi.org/10.1093/ije/dyad023), [arXiv 2204.06139](https://arxiv.org/abs/2204.06139). Their exact fold table (from memory: about V = 10 for n_eff of 500–5000) is UNVERIFIED; the full text could not be read.
- **AUC-maximizing meta-learners** often beat non-negative least squares on cross-validated AUC, with the largest benefit on more imbalanced outcomes — [LeDell, van der Laan & Petersen 2016, Int J Biostat 12(1):203-218](https://doi.org/10.1515/ijb-2015-0035).
- **Logit pooling.** Aggregating probabilities in logit space with a single "extremizing" parameter is simple and robust against overfitting — [Satopää et al. 2014, Int J Forecasting 30(2):344-356](https://ideas.repec.org/a/eee/intfor/v30y2014i2p344-356.html). Linear against logarithmic (geometric) opinion pools — [Genest & Zidek 1986†](https://doi.org/10.1214/ss/1177013825).
- **Sample size for logistic models.** The required size depends on events per parameter and the expected shrinkage — [Riley et al. 2020, BMJ†](https://doi.org/10.1136/bmj.m441); flexible methods are "data hungry" relative to logistic regression — [van der Ploeg, Austin & Steyerberg 2014†](https://doi.org/10.1186/1471-2288-14-137).
- **Seed ensembles.** Deep ensembles over random initialisations improve accuracy and uncertainty — [Lakshminarayanan, Pritzel & Blundell 2017](https://arxiv.org/abs/1612.01474). Seed variance can rival the differences between methods — [Bouthillier et al. 2021†](https://arxiv.org/abs/2103.03098). Here, seed SD ≈ 0.006 AP (task brief; audit report upgrade item 10).
- **Weather precedent.** A peer-reviewed stacking study for a rare weather event with AP reported was not found. A non-AMS extreme-rainfall study notes that stacking does not guarantee gains when positives are very scarce — [Ternate early-warning study (journal of unknown standing; UNVERIFIED quality)](https://ejournal.unkhair.ac.id/index.php/jiko/article/download/11857/7824/35481). Regime- and method-combination work in ensemble post-processing is mostly on continuous variables, e.g. [Schulz & Lerch 2022, MWR 150:235-257](https://doi.org/10.1175/MWR-D-21-0150.1).
- **Data budget.** Weighted onsets per winter at 60 min are 18, 61, 35, 41 and 45 (2020–2024). 2020 is never a validation winter under `fold_plan`, so each meta-fit sees 35–61 onsets (`results/challengers/compare_round3.json`, `src/squallnet/challenger.py:53-63`).

### Inferences
- **Effective sample size.** n_eff ≈ 5 × 45 ≈ 225 per validation winter. That supports a 1–3 parameter meta-learner (about 15–45 events per parameter) but not a Super Learner over 5+ correlated candidates. With few events, the Super Learner tends to pick the discrete winner, so its gain over the best single member is small and noisy.
- **Logit pool over linear pool.** A linear pool of probabilities behaves like a soft OR: one confident model dominates. A logit (geometric) pool behaves like a soft AND and needs both models to agree. If the storm-day false alarms are flagged by only one model, the geometric pool cuts them. If both flag them, nothing helps. This is directly testable from the false-alarm overlap in Q0.
- **Why not rank averaging.**
  - Over 1.2 M rows, ranks are dominated by the mass of negatives: a 10× change in hazard near the top moves a row's rank as much as a tiny change in the middle.
  - AP rewards the top of the ranking, which logit pooling respects.
  - Pooled AP across folds also needs a common probability scale, so rank averages would need Platt anyway.

  Rank averaging is only useful when the members' scores have incomparable scales and cannot be calibrated, which is not the case here.
- **Expected AP gain over the better member.** About +0.003 to +0.010 at 60 min and +0.005 to +0.012 at 180 min. This is a judgement anchored on the measured +0.004 and +0.009, and below the detection limit at 60 min.
- **Interpretability.** Good for M1–M3. The final score is "w × physics + (1 − w) × GBM" in log-hazard units, and w itself is a reportable number (how much does the physics carry?). Check w's stability across the 5 folds; if it swings from 0.2 to 0.8, the combination is not stable.
- **Overfitting.** Low for M1–M2, low to medium for M3. Fitting the meta-learner and then Platt on the same validation winter is a double fit; M3 avoids it.
- **Plug-in.** A helper in `challenger.py`, say `stack_from_cache(member_names, frames, seeds, meta="logit_pool")`. It reads each member's cached valid/test raw predictions via `_cache_path`, fits the meta-learner on the valid part and returns the same columns as `oof_predictions`, so `compare` and `FastAPBootstrap` work unchanged.
- **CPU.** Seconds to minutes on cached predictions, with no refits.
- **Falsifiable test.**
  - (a) M1/M2 AP ≥ the existing linear-pool blend, and the false-alarm weight on the top 5 days falls;
  - (b) w's fold-to-fold SD < 0.15;
  - (c) the stack beats the better member at 180 min with a lower CI bound above 0.

  If seed-bagged members give the same gain as the cross-model blend, the gain was variance, not complementarity.

### Gaps
- No AMS paper was found that stacks a physics-structured model with a GBM for a rare binary weather event and reports AP. Evidence on rank averaging is practitioner lore, not peer-reviewed.

---

## Q3. Gated mixture of experts by regime, and day-level random effects as a combination layer

### Takeaway
A small gate (2–4 parameters) that shifts weight between physics and GBM according to issue-time regime features is plausible, but with about 85 event days it will overfit beyond that size. Day random effects cannot change a forecast for a new day unless the day effect is updated from information observed before issue time. The useful version is an "online day frailty" built from METAR observations earlier that day. It is the only combination layer here that targets the storm-day false-alarm cluster directly.

### How it works
- **Gated pool.** g(r) = σ(γ_0 + γ_1 r_1 + γ_2 r_2), where r are *issue-time* regime features (for example rebuilt `reg_frac_csnow` and `reg_ssp_max`, or a synoptic class). Then

  logit p = g(r) · z_phys + (1 − g(r)) · z_gbm + b.

  Fit γ and b on the validation winter. This is a 3–4 parameter extension of M2.
- **Mixture-of-experts training.** Jointly train experts and the gate; see [Jacobs et al. 1991†](https://doi.org/10.1162/neco.1991.3.1.79). Too many parameters for 237 onsets, so use the fixed experts above instead.
- **Random-effects combination.** logit p_{s,d,t} = f(x) + u_d with u_d ~ N(0, σ²). This can be fitted with GPBoost (trees plus grouped random effects, binary likelihood). For a new day, E[u_d] = 0, so the forecast equals f(x). The benefit comes only in training, where u_d absorbs storm-day clustering so f is not bent by 5 dominant days.
- **Online day frailty** (the predictive version). At issue time t on day d:
  - N_d(t) = count of station-hours that day with METAR snow and visibility ≤ 1 mi, observed before t;
  - E_d(t) = the model's expected count over the same station-hours (sum of its 60-min probabilities);
  - û_d(t) = log[(N_d + a) / (E_d + a)], an empirical-Bayes, Poisson–gamma shrinkage estimate with a single parameter a;
  - add κ · û_d(t) to the log hazard, with κ ≥ 0 fitted on the validation winter.

  Use only METAR observations stamped before t. Never use catalog onsets: a catalog onset is confirmed only after coverage to onset + 90 min and the persistence windows (`src/squallnet/label.py:42-98`).

### Cited Findings
- **Regime-conditioned post-processing.** Conditioning post-processing on the large-scale regime improves forecasts when the predictand's distribution varies by regime. The regime-conditioned forecast is written as a mixture over regimes, weighted by regime probability — [Allen, Ferro & Kwasniok 2019, QJRMS, doi 10.1002/qj.3638](https://doi.org/10.1002/qj.3638). A follow-up on wind speed applies regime-dependent EMOS — [Allen et al. 2020, QJRMS (open copy)](https://ore.exeter.ac.uk/repository/bitstream/10871/120669/3/qj.3806.pdf). An EGU 2021 presentation reported benefit at about 66% of locations at 5-day lead (conference material, not peer reviewed) — [EGU21-9661](https://presentations.copernicus.org/EGU21/EGU21-9661_presentation.pdf).
- **Adaptive mixtures of local experts:** a gating network assigns inputs to experts — [Jacobs, Jordan, Nowlan & Hinton 1991†](https://doi.org/10.1162/neco.1991.3.1.79).
- **GPBoost** combines tree boosting with grouped random effects and Gaussian processes, learning covariance parameters jointly with the trees. It relaxes boosting's independence assumption and treats high-cardinality groups as random effects — [Sigrist 2022, JMLR 23(232):1-46](https://www.jmlr.org/papers/v23/20-322.html); extension to non-Gaussian (for example binary) likelihoods — [Latent Gaussian Model Boosting, arXiv 2105.08966](https://arxiv.org/abs/2105.08966).
- **The project's clustering:** 55% of false-alarm weight on 5 of 34 days (`results/diagnostics/analysis_dev.md:92`). The earlier report already proposed a storm-day random effect as a *diagnostic* for regime features ([ML methods report, experiment 3](../../reports/ML%20methods%20for%20squall%20weak%20spots.md)). The online-frailty predictor above is new.

### Inferences
- **Gate size.** With about 85 event days and 34 false-alarm days, a gate on more than 2 regime features will fit noise. Define regimes from *inputs only*, never from "was this a storm day with false alarms", which is an outcome.
- **Gating against the online frailty.** A gate only redistributes weight between two models that share most of their errors. The online frailty is new evidence: "today the storm is producing fewer collapses than the models expect". That evidence is exactly what a 5-day false-alarm cluster would generate. The frailty can only damp alarms *later* in a storm day, though. Mechanism metric: the share of false-alarm weight that occurs 3 or more hours after the first alarm of the day.
- **Interpretability.** High. γ or κ is one or two numbers, and the frailty has a forecaster analogue: "the event is under-performing guidance".
- **Overfitting.** Low for κ (1–2 parameters). Medium for a gate. High for a jointly trained mixture of experts.
- **CPU.** Minutes on cached predictions plus a METAR-derived feature. GPBoost on 1.2 M rows with about 600 day groups is probably feasible on CPU, but memory on this laptop is UNVERIFIED; try Colab first.
- **Plug-in.**
  - The frailty feature needs a new function next to `features.obs_features_at` that counts stations with snow and visibility ≤ 1 mi since 00 UTC.
  - Its E_d term needs the model's own earlier forecasts, so it is a *post-model* layer. Implement it as a meta-feature in `stack_from_cache` (Q2).
  - A leakage test should perturb catalog and future-coverage data and assert the feature is unchanged (audit upgrade item 8).
- **Falsifiable test.**
  - (a) κ > 0 with a bootstrap CI excluding 0 in development;
  - (b) the false-alarm weight after the first 3 alarm hours of a day falls by at least a pre-set fraction;
  - (c) AP is not worse than the base model by more than m.

  For the random-effects layer: if σ²_day stays the same after adding regime features, they do not explain the clustering.

### Gaps
- No study was found that applies regime gating or online frailty to snow squalls or visibility onsets.
- The Poisson–gamma online update is a standard empirical-Bayes construction, but no meteorological paper was found that uses it for false-alarm suppression.

---

## Q4. Distillation: an interpretable additive or monotone student that mimics the GBM ensemble

### Takeaway
Distillation is cheap and fits the project's aims. The most aligned version uses the physics hazard itself as the student: the same architecture, trained on labels plus the teacher's soft targets on all 1.2 M rows. Literature and in-project evidence (additive LightGBM ≥ unconstrained) suggest an additive student keeps most of the teacher's AP here. It must be distilled from *cross-fitted* teacher predictions.

### How it works
1. **Teacher.** A blend or ensemble (Q2), or `lgbm_aux_x` after the leakage fix. Its training-row predictions q_h(x) must be out-of-fold (inner leave-one-winter-out); validation and test use the full teacher.
2. **Student A, "physics student".** v1 or v3 architecture with loss

   L = survival NLL(labels) + λ Σ_h Σ_i w_i (logit p_h^student(x_i) − logit q_h(x_i))².

   The second term is logit matching, the "mimic" loss. Choose λ on the validation winter. The interpretable structure is unchanged by construction.
3. **Student B, EBM/GA2M.** `ExplainableBoostingRegressor` on logit q (interactions 0 or a few pairs), with monotonicity applied post-fit (`monotonize`). Or an EBM classifier on labels with the teacher logit as `init_score` (UNVERIFIED parameter semantics).
4. **Fidelity report.** R² between student and teacher logits on the test winter, top-k overlap, and AP of both.

### Cited Findings
- **Model compression:** a compact model trained on ensemble-labelled pseudo-data matches large ensembles "with little loss in performance", 1000× smaller and faster — [Bucilă, Caruana & Niculescu-Mizil 2006, KDD, doi 10.1145/1150402.1150464](https://doi.org/10.1145/1150402.1150464) ([PDF](https://cs.cornell.edu/~caruana/compression.kdd06.pdf)).
- **Soft-target distillation** — [Hinton, Vinyals & Dean 2015](https://arxiv.org/abs/1503.02531). Matching logits (regression on teacher log-odds) — [Ba & Caruana 2014, arXiv 1312.6184†](https://arxiv.org/abs/1312.6184).
- **Distill-and-compare:** a transparent iGAM student mimics a black-box risk score, and a second iGAM is trained on true outcomes. Differences between the two reveal what the black box uses — [Tan, Caruana, Hooker & Lou 2018, AIES](https://arxiv.org/abs/1710.06169).
- **Fidelity of additive students.** Distilled additive explanations were generally the most accurate additive explanations of black-box models, but non-additive (tree) explanations were more accurate still — [Tan et al., "Considerations when learning additive explanations for black-box models", Machine Learning 2023](https://link.springer.com/article/10.1007/s10994-023-06335-8) ([arXiv 1801.08640](https://arxiv.org/abs/1801.08640)).
- **Choice of GAM fitting method.** Different GAM fitting algorithms give different shape functions at equal accuracy. Sparse GAMs can miss patterns for rare subpopulations, and tree-based GAMs (EBM) are recommended for the dataset sizes studied — [Chang, Tan, Lengerich, Goldenberg & Caruana 2021, KDD](https://arxiv.org/abs/2006.06466).
- **GA2M accuracy.** GA2M matched the best black-box methods on pneumonia risk — [Caruana et al. 2015, KDD†](https://doi.org/10.1145/2783258.2788613); pairwise interaction detection — [Lou et al. 2013†](https://doi.org/10.1145/2487575.2487579); InterpretML/EBM — [Nori et al. 2019](https://arxiv.org/abs/1909.09223).
- **EBM monotonicity.** InterpretML recommends applying monotone constraints post-fit with `monotonize`, because during fitting boosting can compensate through correlated features — [InterpretML EBM regressor docs](https://interpret.ml/docs/python/api/ExplainableBoostingRegressor.html). A 2025 arXiv paper feeds logistic-regression scores into `ExplainableBoostingClassifier` through `init_score` — [arXiv 2512.00528](https://arxiv.org/pdf/2512.00528); official parameter docs UNVERIFIED.
- **In-project evidence.** Additive monotone LightGBM 0.0565 ≥ `lgbm_x` 0.0482 at 60 min (`results/challengers/compare_round3.json`; possibly optimistic). v1's monotone nets collapse to 1–3 effective units (task brief; [audit report](../../reports/SquallNet%20audit%20and%20literature%20review.md)).

### Inferences
- **Why the physics student is the most aligned design.**
  - Soft targets give 1.2 M dense targets instead of 237 positives, so they should help with the collapsed curves: the student sees graded risk among negatives.
  - The student's AP should land between v1 and the teacher.
  - If it matches the teacher within m, the GBM's advantage was in optimisation, which the physics form can learn, not in structure. That is a strong interview point.
  - If it cannot match the teacher even with λ large, the gap is structural (interactions or inputs).
- **Expected effect.** AP within about 0.005 of the teacher for an additive student, if interactions truly add little here (as `lgbm_add_x` suggests). Storm-day false alarms are inherited from the teacher, not fixed.
- **Interpretability.** High. The deliverable *is* the interpretable model. Report fidelity alongside AP.
- **Overfitting.** Medium. A teacher scored in-sample on its own training rows hands its overfit to the student, so cross-fit as in Q1. Pick λ on the validation winter only.
- **CPU.**
  - Student A: like a v1 or v3 fit (about 7 min for v1).
  - Student B: an EBM on 1.2 M rows × about 20 features with `outer_bags` 4–8 and `n_jobs=1` is plausibly 10–60 min. Memory on this laptop is UNVERIFIED (the default 14 outer bags in parallel may not fit); prefer Colab.
- **Plug-in.**
  - Student A: a `distill_lambda` and teacher-logit columns in a copy of `model_v3.fit_v3` (new module, so `model_v3.py`'s hash stays fixed). The mimic term is added to the `survival_nll` loss line inside the training loop (`src/squallnet/model_v3.py:285-293` pattern).
  - Student B: a candidate wrapping `interpret.glassbox`. `interpret` is not in the venv yet; installing it into the project venv is allowed.
- **Falsifiable test.** Pre-set fidelity R² ≥ 0.9 on test-winter logits, and AP(student) ≥ AP(teacher) − m. In addition, for the physics student:
  - (a) ingredient-curve band width across 5 seeds at most half of v1's;
  - (b) effective units > 3.

  If fidelity is high but AP falls, the teacher's top-tail ranking is carried by interactions.

### Gaps
- No study was found that measures how much *average precision on a rare outcome (~1e-4)* survives distillation into an additive model. Published fidelity results are mostly on balanced or moderately imbalanced data.

---

## Q5. Auxiliary-target and multi-task transfer from the GBM into the hazard

### Takeaway
Auxiliary targets observed only after issue time (any visibility collapse, visibility drop below thresholds, gust onset, precipitation onset) are legitimate training-only signals. They gave the largest exploratory gain. Move them into the hazard in two ways:
- a one-parameter "general collapse propensity" offset;
- a multi-task hazard whose ingredient curves are shared across tasks with task-specific scales.

First separate the "more positives" effect from the leaky regime features.

### How it works
1. **Aux offset into the hazard.** log h_s(x) = log h_s^phys(x) + κ_s · ℓ_any(x), where ℓ_any is the cross-fitted any-collapse log-odds from `AuxGBMX._aux_model` (`src/squallnet/model_v3.py:96-105`) and κ_s ≥ 0 is one scale per segment (softplus). Interpretation: "how much the general collapse propensity raises the squall hazard".
2. **Multi-task hazard.** One trunk with several heads:
   - shared monotone ingredient curves g_k (SSP structure) and a shared trigger trunk;
   - heads: strict onset (main), any catalogued collapse, visibility ≤ 1 mi, gust onset, snow onset;
   - head-specific positive scales on each g_k, like v3's scale per ingredient and segment (`src/squallnet/model_v3.py:182-202`), shrunk toward the main task;
   - loss L = NLL_main + Σ_k λ_k NLL_k.

   Only the main head is scored.
3. **Targets.** `any_event_targets` already builds y_any_h (`src/squallnet/model_v3.py:76-83`). The hazard needs τ_any (time to first any-collapse onset), built like `dataset.targets` (`src/squallnet/dataset.py:112`).

### Cited Findings
- **Multitask learning** improves generalisation by using related tasks' training signals as an inductive bias — [Caruana 1997, Machine Learning 28:41-75](https://doi.org/10.1023/A:1007379606734).
- **Closest analogue.** In pneumonia risk, lab tests available only in the *training* data (measured after admission, i.e. "the future") were used as extra outputs. With rankprop, this improved accuracy by 10–50% over standard backprop — [Caruana, Baluja & Mitchell, NIPS 8 (1995)](https://papers.nips.cc/paper/1995/hash/36a16a2505369e0c922b6ea7a23a56d2-Abstract.html). That is the same situation as post-issue visibility and gust observations here.
- **Overview of auxiliary-task and multi-task learning in deep nets**, including negative transfer when tasks are unrelated — [Ruder 2017, arXiv 1706.05098†](https://arxiv.org/abs/1706.05098).
- **Exploratory in-project result.** `lgbm_aux_x` reached AP 0.076 at 60 min and 0.071 at 180 min. It lost the 2024 fold (0.045 vs v1 0.052) and is single seed (`results/challengers/compare_round3.json`). Its stage-one model and its squall model both use `x_features()`, including the regime columns and `t850_c` (`src/squallnet/model_v3.py:46-48, 92-94`).
- **Staged test from the earlier report.** A strict-versus-non-strict classifier must reach AUC ≥ 0.65 before stage 2 is worth it ([ML methods report, experiment 4](../../reports/ML%20methods%20for%20squall%20weak%20spots.md)). Not repeated here.

### Inferences
- **Two causes for the `lgbm_aux_x` gain must be separated:** (i) about 5× more positives teaching shared environment structure, and (ii) regime-feature leakage, since the aux stage also sees the leaky columns. Run three variants:
  - aux on the 18 base inputs only;
  - aux with rebuilt regime features;
  - aux with the auxiliary events subsampled to the strict-event count.

  If the gain survives the base-inputs variant and shrinks with subsampling, the mechanism is "more positives".
- **Expected AP.**
  - Aux offset into v1/v3: likely +0.005 to +0.02 if mechanism (i) is real (a judgement). It is also the combination most likely to reach the detection limit, because it adds *information* rather than re-weighting the same information.
  - Multi-task heads: a smaller, more uncertain gain, with negative-transfer risk.
- **Storm-day false alarms** could *rise*. Any-collapse events include lake-effect and synoptic drops, which the strict label excludes. Mechanism check: the share of top-k false-alarm weight on non-strict drops (now 3%) must not grow by more than a pre-set amount.
- **Label rules.** The main label is unchanged, so no label-revision notebook entry is required. Aux targets must still be built from development-winter catalog rows only. Lake-effect aux targets overlap the label's exclusion rule, so a masked score is needed (audit, item 5).
- **Interpretability.** Aux offset: high (one κ per segment). Multi-task: medium to high, since curves stay monotone and shared and head scales are readable ("gust onset uses wind 2× more than squall onset").
- **Overfitting.** Low for the offset (1–4 parameters, with ℓ_any cross-fitted). Medium for multi-task (λ_k choices are hyperparameters; fix them in advance, for example λ = 0.5, rather than tuning them).
- **CPU.** The aux stage is LightGBM, minutes per fold (cross-fitted: 4 fits per horizon per fold). The hazard fit is like v1 or v3.
- **Falsifiable test.**
  - (a) κ's CI excludes 0 and held-out main-task log-likelihood improves in at least 4 of 5 folds;
  - (b) with aux events subsampled to the strict count, the gain shrinks by at least half (confirms "more positives");
  - (c) the non-strict false-alarm share does not rise by more than 5 percentage points.

### Gaps
- No snow-squall or visibility study was found that uses auxiliary post-issue targets.
- Evidence that multi-task survival heads help with this few events (237) is indirect.

---

## Q6. Combining with calibration: blend then calibrate, or calibrate then blend?

### Takeaway
Pool first, then calibrate once. Better still, let the stacking logistic regression *be* the calibrator, so the validation winter is used for one 2–3 parameter fit rather than two. The project's current blend (an average of Platt-calibrated probabilities) is the configuration the literature says is under-sharp. Do the pooling in log-hazard units, which matches the log-cumulative-hazard Platt that already worked best for v1.

### Cited Findings
- **Linear pools.** Any non-trivial weighted average of two or more distinct calibrated probability forecasts is uncalibrated and lacks sharpness. The fix is a recalibrated combination, the beta-transformed linear pool, fitted by maximum likelihood — [Ranjan & Gneiting 2010, JRSS-B 72(1):71-91](https://econpapers.repec.org/RePEc:bla:jorssb:v:72:y:2010:i:1:p:71-91); extension to predictive distributions — [Gneiting & Ranjan 2013, EJS](https://doi.org/10.1214/13-EJS823).
- **Calibrated members do not give a calibrated ensemble.** If the ensemble is calibrated, it cannot beat the average calibrated member, so calibrate the combined prediction — [Wu & Gales 2021, arXiv 2101.05397](https://arxiv.org/abs/2101.05397).
- **Pool-then-calibrate.** Temperature scaling applied after averaging, not per member, about halved ECE against standard deep ensembles in the low-data regime — [Rahaman & Thiery 2021, NeurIPS](https://arxiv.org/abs/2007.08792).
- **Extremizing.** Logit aggregation with a single extremizing parameter — [Satopää et al. 2014](https://ideas.repec.org/a/eee/intfor/v30y2014i2p344-356.html).
- **In-project evidence:**
  - Per-fold Platt (`src/squallnet/evaluate.py:44-101`) is already applied after seed averaging in `oof_predictions` (`src/squallnet/challenger.py:367-371`). That is pool-then-calibrate within a model.
  - For v1, Platt on the log cumulative hazard turned the 180-min Brier skill from −0.011 to +0.017 and kept the ranking.
  - Beta calibration lowered AP (0.038 → 0.034) because its map can bend non-monotonically.

  Source: `results/diagnostics/analysis_dev.md:103-121`.
- **Boosted trees** have characteristic distortions, so Platt or isotonic recalibration is needed — [Niculescu-Mizil & Caruana 2005, ICML†](https://doi.org/10.1145/1102351.1102430). Here, tuned LightGBM's Brier skill hardly changed across calibrators (`results/diagnostics/analysis_dev.md:121`).

### Inferences
- **Recommended order:** (raw member scores) → (logit or log-H pooling, or logistic stack) → (one strictly increasing map on the validation winter). The map must be strictly increasing so the stack's ranking, and hence AP, is untouched.
- **Avoid with these event counts:**
  - isotonic on the stack (ties; the 2026-11-27 audit);
  - beta calibration (can reorder ranks);
  - calibrating each member *and* the pool (two fits on 35–61 onsets).
- **The scale itself matters for AP.** Pooled AP across five folds depends on each fold's calibrated scale (audit: pooled AP below every per-fold AP). Report the per-fold mean AP beside pooled AP for every hybrid, so a calibration artefact cannot pass as a combination gain.
- **Falsifiable test** (cached predictions only):
  - (i) the existing linear pool of calibrated probabilities;
  - (ii) logit pool then Platt;
  - (iii) logistic stack.

  Expect (ii) and (iii) to have lower log loss than (i), with AP within m. If (i) wins on log loss, the members are less complementary than assumed.

### Gaps
- No study was found that compares calibration order specifically at a base rate near 1e-4 with fewer than 100 calibration events. The cited results come from moderate-rate settings.

---

## Q7. Other combinations worth considering

### Takeaway
Two further designs fit the project's structure:
- a **piecewise-exponential (Poisson) GBM with the physics log-hazard as offset**, which gives one coherent hazard across segments instead of four independent binary models;
- a **two-stage cascade**, where the physics hazard screens for a favourable environment and a GBM discriminates among the hard storm-day negatives.

A third, "product-of-experts veto" rules, is just the geometric pool of Q2 and needs no separate machinery.

### How it works
- **Poisson person-period GBM.**
  - Expand each row into at-risk segments s (rows with τ > lo_s). Label d_s = 1 if the onset falls in segment s.
  - Exposure e_s = min(τ, hi_s) − lo_s in hours.
  - LightGBM `objective="poisson"` with init_score = log e_s + η_s^phys(x); include the segment index as a feature, or fit one model per segment.
  - The hazard is h_s = exp(η^phys + F) and P_h = 1 − exp(−Σ h_s e_s). This is monotone in horizon by construction, so no running maximum is needed (compare `src/squallnet/gbm.py`, `np.maximum.accumulate`).
  - It matches the survival likelihood v1 uses (`src/squallnet/model.py:147-155`), up to grouped versus exact event timing.
- **Cascade.**
  - Stage 1: the physics hazard. Keep rows with p_phys above a cut that keeps ≥ 95% of validation-winter onsets.
  - Stage 2: a `TunedGBM` trained only on the kept rows (logit offset = stage-1 score).
  - Final score: stage-1 + stage-2 inside the kept set; stage-1 alone outside it.

### Cited Findings
- **Discrete-time hazards** fit as binary or Poisson regressions on person-period data; R package `discSurv` — [Tutz & Schmid 2016, Springer, doi 10.1007/978-3-319-28158-2](https://doi.org/10.1007/978-3-319-28158-2).
- **Offset-based boosting for survival models** — [Binder & Schumacher 2008](https://doi.org/10.1186/1471-2105-9-14).
- **In-project:** v1 ranks 60 and 180 min almost identically (Spearman 0.984), while LightGBM separates horizons better (`results/diagnostics/analysis_dev.md:64-72`). Most false alarms are real misfires in high-scoring storm regimes (`results/diagnostics/analysis_dev.md:88-92`).
- **Hard-negative mining** (oversampling difficult negatives) has been used for rare-event weather detection. The earlier report covers it with TorNet ([audit report, future-work row 15](../../reports/SquallNet%20audit%20and%20literature%20review.md)). The cascade is a structured form of the same idea.

### Inferences
- **Poisson GBM.**
  - Its main value is horizon structure: F can differ by segment, so the 180-min forecast is no longer a rescaled 60-min one. Expected AP gain is concentrated at 120–180 min.
  - Interpretability: high (exp(F) is a segment-specific hazard ratio).
  - Memory: about 4 × 1.19 M rows. Fine with the 18 base inputs in float32 (about 0.35 GB); with about 120 extended columns (about 2.3 GB) it needs Colab.
  - Test: Spearman(p60, p180) falls below 0.95, and 180-min AP improves over the physics model with a lower CI bound above 0.
- **Cascade.**
  - It targets the storm-day cluster directly, because stage 2 is trained *only* on favourable-environment hours, where trigger and regime evidence decide.
  - Risk: the recall ceiling set by the stage-1 cut (measure it on validation winters only), and fewer negatives for stage 2 (still tens of thousands).
  - Test: the top-5-day false-alarm share falls, and precision in the top 0.1% rises, at AP ≥ the physics model − m.
- **Plug-in.** Both are candidates in a new `hybrid.py`, registered through `@candidate`. The Poisson GBM needs a person-period expansion helper reusing `SEG_EDGES_MIN` (`src/squallnet/model.py:39`).

### Gaps
- No meteorological application of a Poisson GBM with a physics offset for onset hazards was found.
- No published cascade evaluation for visibility onsets was found.

---

## Q8. Which hybrids to try, in what order, under the development rules

### Takeaway
Order the work by information added per unit of overfitting risk:
1. calibration-order and logit-pool checks on cached predictions (zero fits);
2. the physics-offset GBM with the physics model owning the ingredients;
3. the aux offset into the hazard after the regime-feature rebuild;
4. the physics student distilled from the best teacher;
5. online day frailty.

Gating and full Super Learners come last or not at all.

### Cited Findings
- **Minimum detectable paired AP difference** over 5 pooled winters: about 0.014–0.021. Seed SD about 0.006 (task brief; audit report upgrade item 10).
- **Multiplicity.** About 22 recipes (44 tests) have already been compared across adaptive rounds ([audit report](../../reports/SquallNet%20audit%20and%20literature%20review.md)). Every new hybrid adds to the project-wide ledger.
- **Machinery that already exists:** cross-fitting by winter, init-score boosting and cache-based evaluation (`src/squallnet/model_v3.py:86-145`, `src/squallnet/challenger.py:314-377`, `src/squallnet/challenger.py:391-452`).

### Inferences

| Order | Design | New fits | Expected ΔAP vs better member (judgement) | Storm-day false alarms | Interpretability | Overfit risk | Key falsifier |
|---|---|---|---|---|---|---|---|
| 1 | Logit pool / logistic stack, pool-then-calibrate (Q2, Q6) | 0 (cache) | +0.003 to +0.010 | Falls only if false alarms are not shared | High (w) | Low | Log loss < linear pool; w stable across folds |
| 2 | Physics offset + LightGBM on trigger/context (Q1) | 20 v1 fits + LightGBM per seed | 0 to +0.008 (base inputs) | Falls if regime/forcing inputs are in F | Highest | Medium (needs cross-fit) | F's gain disappears under within-day permutation |
| 3 | Aux offset κ·ℓ_any in hazard (Q5) | LightGBM aux + v1/v3 | +0.005 to +0.02 if "more positives" is real | May rise (lake/synoptic) | High | Low–medium | Gain halves when aux events are subsampled |
| 4 | Physics student from teacher (Q4) | v1/v3 fits | Up to the teacher's level | Inherited | High | Medium | Fidelity R² ≥ 0.9 and curve bands narrower |
| 5 | Online day frailty κ·û_d (Q3) | 0 base fits + feature | Small overall, larger on storm days | Directly targeted | High | Low | Late-day false alarms fall; κ CI > 0 |
| 6 | Poisson person-period GBM (Q7) | LightGBM (Colab for extended inputs) | Mainly at 180 min | Neutral | High | Medium | Spearman(p60, p180) < 0.95 |
| 7 | Cascade (Q7) | LightGBM | Small; top-k precision up | Directly targeted | Medium | Medium | Top-5-day share falls at AP ≥ physics − m |
| 8 | Regime gate (Q3) | 0 (cache) | ≈ 0 | Weak | Medium | Medium | γ stable in sign across folds |
| 9 | Full nested Super Learner (Q2) | 20 fits per learner | ≈ the discrete winner | Neutral | Low | Medium | Not recommended at n_eff ≈ 225 |

- **Mechanism metric.** Because every expected gain except possibly #3 is below the detection limit, each registration should name a mechanism metric that can fail on its own:
  - top-5-day false-alarm share;
  - late-day false-alarm share;
  - Spearman(p60, p180);
  - fidelity R²;
  - κ or w intervals;
  - stability of w across folds.
- **Seeds.** Use at least 3 seeds per member, and compare each hybrid with the seed-bagged better member. Otherwise variance reduction will be mistaken for complementarity.
- **Who does what.** Connor writes the registration in `results/challengers/protocol.md` (a protocol section, so his words, not Claude's). Claude may write the code and unit tests on made-up data. Connor runs every real-data fit and comparison. Report every hybrid as exploratory; none is eligible for the holdout, which is reserved for the frozen v1.

### Gaps
- All expected ΔAP values are judgements from the cited evidence and the in-project blend result, not measurements.
- How large the false-alarm overlap between v1 and the GBMs actually is (the Q0 diagnostics) is the single most useful unknown. It decides whether designs 1, 5 and 7 can work at all.
