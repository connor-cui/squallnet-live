# Few-positive learning methods for SquallNet-Live (rare-event tabular nowcast)

Research notes, 2026-12-02. Scope: which learning-from-few-positives methods could substantially raise AP (currently 0.038 physics hazard, 0.042 tuned LightGBM) given ~1.2 M station-hours, 237 noisy positives (~85 event days), ~980 non-strict visibility-drop events, CPU laptop (5.8 GB RAM) or free Colab, leave-one-winter-out (LOWO) on development winters only.

Source note: items marked **[known, not re-fetched]** are well-established papers cited from prior knowledge with their standard DOI/arXiv ID; their URLs were not opened in this session. Everything else was found via search in this session; where only search snippets (not full text) were seen, that is stated.

---

## Q1. Tabular foundation models (TabPFN v2/2.5, TabICL, CARTE): can they handle 1.2 M rows, and do they help on imbalanced data?

### Takeaway
None of them can ingest 1.2 M rows directly; TabPFN v2 is validated to 10k rows (2.5: 50k), TabICL to ~500k rows but only with ~20 GB GPU memory, and CPU inference is officially limited to roughly 1k–5k context rows. They are usable only as a subsampled-context member (all ~190 dev-train positives + a few thousand negatives) on Colab GPU, and the evidence on imbalanced data is mixed, with documented majority-class bias in vanilla TabPFN v2.

### Cited Findings
- TabPFN v2 (Hollmann et al. 2025, *Nature* 637:319–326, doi:10.1038/s41586-024-08328-6) is an in-context-learning transformer pretrained on synthetic priors; recommended caps for v2 were 10,000 rows, 500 features, 10 classes — [Hollmann et al. 2025, Nature](https://doi.org/10.1038/s41586-024-08328-6) **[known, not re-fetched]**; caps confirmed in [TabPFN-2.5 report, arXiv 2511.08667](https://arxiv.org/abs/2511.08667) (via search snippet).
- TabPFN-2.5 raises documented caps to ~50,000 rows and 2,000 features; the authors call these soft limits, report strong results up to 100k training samples, and say exploratory H100 runs fit ~160k rows × 500 features but these are "outside our validated range" — [TabPFN-2.5, arXiv 2511.08667](https://arxiv.org/pdf/2511.08667) (snippet).
- Limits can be lifted with `ignore_pretraining_limits=True`; the HF model card lists an experimental checkpoint specialized for >30k samples that is "worse on average" than the default — [Prior-Labs/tabpfn_2_5 model card](https://huggingface.co/Prior-Labs/tabpfn_2_5) (snippet).
- Hardware: README recommends a GPU (~8 GB VRAM works, 16 GB for large data); TabPFN-2.5 paper says CPUs are "only suitable for small datasets"; older docs cap CPU at ≲1000 samples, newer package versions (TabPFN-3/3.5) allow up to 5000 on CPU; `TABPFN_ALLOW_CPU_LARGE_DATASET` overrides but is flagged very slow — [TabPFN GitHub](https://github.com/PriorLabs/TabPFN); [tabpfn on PyPI](https://pypi.org/project/tabpfn) (snippets). No published CPU timing benchmark for large data was found.
- Distillation route: TabPFN-2.5 offers converting the model to a compact MLP or tree ensemble ("TabPFN-as-MLP/TreeEns") for large data / CPU inference; the README describes this "Fast Inference Mode" as a proprietary distillation engine in TabPFN Extensions — [TabPFN-2.5 paper](https://arxiv.org/pdf/2511.08667); [TabPFN GitHub](https://github.com/PriorLabs/TabPFN) (snippets). Licensing/availability of the distillation engine was not checked.
- TabICL (Qu, Holzmüller, Varoquaux, Le Morvan, ICML 2025): pretrained on synthetic tables up to 60k rows; handles up to 500k samples and 500 features with ~20 GB GPU memory; on TALENT (200 classification datasets) on par with TabPFN v2 and up to 10× faster; on the 53–56 datasets with >10k samples it beats both TabPFN v2 and CatBoost; code at github.com/soda-inria/tabicl — [TabICL, arXiv 2502.05564](https://arxiv.org/abs/2502.05564); [PMLR v267](https://proceedings.mlr.press/v267/qu25d.html) (snippets; dataset count differs between versions).
- McElfresh et al. (NeurIPS 2023 D&B, TabZilla): over 19 methods × 176 datasets, CatBoost and TabPFN were the two best algorithms, but TabPFN was then effectively limited to ~3000 training rows; light GBDT tuning often matters more than the NN-vs-GBDT choice; GBDTs are much better on skewed/heavy-tailed ("irregular") features — [McElfresh et al., arXiv 2305.02997](https://arxiv.org/abs/2305.02997) (snippet).
- TabArena (NeurIPS 2025): foundation models "dominate for small data" even untuned; tuned/ensembled deep models match or beat GBDTs; cross-model ensembling is state of the art; scope is "small- to medium-sized IID tabular data" — [TabArena, arXiv 2506.16791](https://arxiv.org/abs/2506.16791) (snippet).
- Imbalance evidence is conflicting: a study of TabPFN v2 in open environments reports statistically significant majority-class bias and F1/balanced accuracy below tree models, concluding it suits balanced classes — [Realistic Evaluation of TabPFN v2, arXiv 2505.16226](https://arxiv.org/pdf/2505.16226); an ICML 2026 paper states PFNs "perform poorly on class-imbalanced data" and evaluates thresholding, down-/over-sampling and synthetic upsampling as corrections — [Correcting Class Imbalance in PFNs, ICML 2026](https://icml.cc/virtual/2026/71569) / [arXiv 2605.21742](https://arxiv.org/html/2605.21742v1); contradicted in part by MultiTab, which found TabPFN does relatively better on less balanced datasets — [MultiTab, arXiv 2505.14312](https://arxiv.org/pdf/2505.14312). All seen only as snippets; none tested a base rate anywhere near 1e-4 (the cited clinical example is a 15% event rate).
- CARTE (Kim, Grinsztajn, Varoquaux, ICML 2024) is a graph-transformer pretrained on knowledge-base tables, designed for tables with string/categorical entries and schema matching across sources — [CARTE, arXiv 2402.16785](https://arxiv.org/abs/2402.16785) **[known, not re-fetched]**.

### Inferences
- With 237 positives total, an "all positives + K sampled negatives" context (e.g., ~190 train positives + 4,800 negatives ≈ 5k rows) is within TabPFN v2/2.5 and TabICL validated range and runs on a free Colab T4. Bagging over 20–50 negative subsamples turns it into an EasyEnsemble of TabPFNs. Inference over ~240k station-hours per held-out winter is the bottleneck: feasible on Colab GPU, impractical on the 5.8 GB laptop CPU.
- Subsampling negatives shifts output probabilities (see Q2, Dal Pozzolo) — ranking/AP is unaffected in principle, but outputs must be recalibrated before blending with the hazard model.
- The prior is the weak point: TabPFN's synthetic prior has no notion of 1e-4 base rates or of near-duplicate consecutive station-hours; the inner-context negatives must be sampled with care (e.g., stratified by "hard negatives" from the existing hazard model) or the context sees almost no informative contrast.
- Expected gain: at best comparable to tuned LightGBM on the same features (the TabZilla/TabArena gains are on small IID data). A substantial jump from 0.042 is unlikely; value is mainly as a diverse ensemble member.
- CARTE's advantage (string entities, schema matching) is irrelevant here: SquallNet features are numeric. Verdict for CARTE: skip.
- Leakage risk: in-context learning has no training step, so LOWO is natural, but hyperparameters (negative ratio, sampling scheme) must be chosen inside folds.

### Gaps
- No study found evaluating TabPFN/TabICL at base rates ≤1e-3 or on spatiotemporal autocorrelated rows.
- No published CPU timings for TabPFN-2.5 or TabICL at 5k context × 100k+ test rows.
- Whether the TabPFN distillation engine is freely usable was not verified.
- Full-text results of the ICML 2026 imbalance-correction paper were not read.

---

## Q2. Gradient-boosting variants and stacking for rare events (CatBoost, focal/AP objectives, constraints, bagged GBMs over negative subsamples)

### Takeaway
The best-evidenced, cheapest levers are (a) bagging GBMs over negative subsamples (EasyEnsemble) for variance reduction, (b) monotone/interaction constraints that encode the SSP physics, and (c) cross-model ensembling; focal loss has weak empirical support and there is no measured evidence that it raises AP over tuned weighted logloss. Expected gains are modest (likely a few thousandths to ~0.01 AP), near the noise floor of 85 event days.

### Cited Findings
- EasyEnsemble and BalanceCascade (Liu, Wu, Zhou 2009, *IEEE TSMC-B* 39(2):539–550, doi:10.1109/TSMCB.2008.2007853): EasyEnsemble trains one learner per independent majority-class subsample and combines them; BalanceCascade removes correctly classified negatives after each round; both beat many imbalance methods on AUC, and BalanceCascade is more efficient for highly imbalanced data. Base learner was AdaBoost — [PubMed 19095540](https://www.pubmed.gov/19095540/); [Liu et al. summary](https://www.bohrium.com/paper-details/exploratory-undersampling-for-class-imbalance-learning/811886096903307264-13740) (snippets).
- Undersampling shifts posterior probabilities; ranking order is unchanged but calibration and threshold-based accuracy are damaged; Dal Pozzolo et al. give an analytic correction using the sampling rate β — [Dal Pozzolo et al. 2015, IEEE SSCI](https://ieeexplore.ieee.org/document/7376606); the analytic correction is reported unsuitable for random forests/balanced RFs trained on undersampled data — [Challenges in calibration of tree-based models for imbalanced classification, arXiv 2412.16209](https://arxiv.org/pdf/2412.16209) (snippets).
- Imbalance-XGBoost supplies analytic gradients/Hessians for weighted cross-entropy and focal loss as XGBoost custom objectives; authors claim focal loss is more forgiving to tune ("works as long as γ > 0") — [Wang, Deng, Wang 2019, arXiv 1908.01672](https://arxiv.org/abs/1908.01672) (snippet). No AP-specific benchmark against tuned weighted logloss was found.
- CatBoost (Prokhorenkova et al., NeurIPS 2018) uses ordered boosting to reduce target-leakage/prediction shift — [arXiv 1706.09516](https://arxiv.org/abs/1706.09516) **[known, not re-fetched]**; CatBoost was one of the two best methods across 176 datasets in TabZilla — [McElfresh et al. 2023](https://arxiv.org/abs/2305.02997).
- Light hyperparameter tuning of a GBDT is often more important than model-family choice — [McElfresh et al. 2023](https://arxiv.org/abs/2305.02997); tree models outperform deep nets on medium tabular data, partly because they are robust to uninformative features and irregular target functions — [Grinsztajn et al. 2022, arXiv 2207.08815](https://arxiv.org/abs/2207.08815) **[known, not re-fetched]**.
- Post-hoc ensembling of tuned configurations and across model families is the main driver of state-of-the-art tabular results — [TabArena, arXiv 2506.16791](https://arxiv.org/abs/2506.16791).
- Meteorological precedent: Lagerquist, McGovern & Smith (2017, *Wea. Forecasting* 32:2175–2193) used gradient-boosted tree ensembles per spatial/temporal buffer, then isotonic regression for calibration, for damaging straight-line wind (AUC 0.88–0.95, BSS 0.19–0.65 on independent data) — [NOAA repository](https://repository.library.noaa.gov/view/noaa/48311); [ShareOK thesis](https://shareok.org/handle/11244/44921) (snippets). Base rate there is far higher than 1e-4.

### Inferences
- EasyEnsemble-LightGBM: train 20–50 LightGBMs, each on all train positives + an independent 1–5% negative subsample, average log-odds, then isotonic/Platt recalibrate on held-out fold. Each model trains on ~10–50k rows, so it is lighter on RAM than the current full-data LightGBM and fits the laptop. Main gain mechanism is variance reduction in the trees that split on the 190 positives; this is the single most likely GBM-side improvement.
- A cheaper alternative with similar effect: LightGBM `bagging_fraction` with `pos_bagging_fraction=1.0, neg_bagging_fraction≈0.01–0.05` (built-in balanced bagging) plus multiple seeds. (LightGBM parameter names from documentation knowledge; verify in the installed version.)
- Monotone constraints on the SSP ingredients (instability, moisture, wind) and `interaction_constraints` that force ingredient interactions to mirror the SSP product reduce variance and help the interview story ("physics inside the GBM"); expected AP effect small but positive or neutral, low risk.
- Focal loss: low expected value; it reweights easy negatives, which bagged undersampling already does. Treat as optional.
- Directly optimising AP (e.g., LightGBM `lambdarank`/`rank_xendcg` with one query per winter/day) is possible but unsupported by evidence here and risks poor calibration; low priority.
- Stacking: a logistic-regression stacker over {hazard model, LightGBM, EasyEnsemble-LGBM, optional TabPFN-bag} is the evidence-backed "ensemble wins" route. With 85 event days the stacker must have ≤3–5 weights and be fitted inside each LOWO fold (nested), or it will overfit.
- Noise floor: with ~237 positives clustered in ~85 days, an event-day block bootstrap of AP likely has a standard error on the order of 0.01 at AP≈0.04 (inference, not computed here); gains below that are not demonstrable. The project should compute this before choosing.

### Gaps
- No found study measuring EasyEnsemble-GBM gains in AP at base rates ~1e-4.
- No found head-to-head of focal vs. weighted logloss vs. plain logloss in AP for GBMs.
- LightGBM `pos/neg_bagging_fraction` behaviour was not re-verified in documentation this session.

---

## Q3. Multi-task and auxiliary supervision (predict frequent related targets jointly with the rare one)

### Takeaway
Multi-task learning has a long theoretical and empirical record (Caruana 1997) and helps most in scarce-data regimes, but it also has well-documented negative transfer; in this project the cheapest, lowest-risk form is "auxiliary targets as features / pretraining signal" (e.g., predict any-visibility-drop or the 980 non-strict events with a GBM, feed its out-of-fold score into the squall model) rather than a shared neural network.

### Cited Findings
- Caruana (1997, *Machine Learning* 28:41–75, doi:10.1023/A:1007379606734) shows that training related tasks in parallel with a shared representation acts as an inductive bias and improves generalisation, with mechanisms including data amplification and attention focusing — [Caruana 1997](https://doi.org/10.1023/A:1007379606734) **[known, not re-fetched]**.
- Harutyunyan et al. (MIMIC-III benchmark) found a multitask LSTM over mortality, physiologic decline, length of stay and phenotype beat strong single-task baselines — [arXiv 1703.07771](https://arxiv.org/abs/1703.07771) (snippet).
- A later clinical evaluation found multitask models significantly outperform single-task in few-shot (scarce-data) scenarios, but naive multitask training can underperform single-task because of negative transfer — [Roy et al., PMC8363803](https://pmc.ncbi.nlm.nih.gov/articles/PMC8363803); [Comprehensive evaluation of MTL on EHR time series, arXiv 2007.10185](https://ar5iv.labs.arxiv.org/html/2007.10185) (snippets).
- Weather examples: a two-stream multitask CNN for severe convective storm nowcasting pairs classification and regression tasks — [Zhang et al., arXiv 2010.14100](https://arxiv.org/abs/2010.14100v1); precipitation post-processing (PostRainBench/CAMT) combines a regression head with a weighted-CE classification head to handle heavy-rain imbalance — [arXiv 2310.02676](https://arxiv.org/html/2310.02676v3); a 2026 preprint uses a multitask framework with lightning-informed loss weighting to counter under-prediction of rare high-intensity events — [arXiv 2606.25937](https://arxiv.org/abs/2606.25937). All seen as abstracts/snippets; reported gains not verified, and all are gridded deep-learning setups, not station tabular data.
- Rubachev et al. found that using target labels during pretraining (target-aware objectives) helps downstream tabular DL performance — [arXiv 2207.03208](https://arxiv.org/abs/2207.03208) (snippet).

### Inferences
- Candidate auxiliary targets available from the existing pipeline, each 10–100× more frequent than strict squall onsets: (1) visibility < 3 mi / < 1 mi onset within 0–3 h regardless of cause; (2) the ~980 non-strict catalogue events; (3) gust onset; (4) snowfall/precipitation onset in METAR. Because these share the "rapid visibility collapse" physics, they plausibly transfer to ranking among near-miss hours, which is where AP is lost.
- GBM-compatible implementations, in order of risk:
  1. **Stacked auxiliary score**: train a LightGBM on aux target A (out-of-fold within each LOWO training set), add its score as a feature to the squall model. Cheap on CPU, LOWO-safe if nested. Risk: the aux score may just re-encode features the main model already has (no gain).
  2. **Hierarchical / two-stage factorisation**: P(squall) = P(vis drop) × P(squall-type | vis drop). Stage 1 learns from thousands of positives; stage 2 learns from ~237 vs ~980 non-strict events (a far less imbalanced problem, ~20% positive). This is also physically interpretable for judges. This is the strongest candidate in this section.
  3. **Shared-trunk neural MTL** (MLP with multiple heads): possible on CPU at this size, but neural nets underperform GBMs on irregular tabular data (Q1/Q2), and negative transfer is documented; higher risk.
- Label-noise interaction: auxiliary targets derived from raw visibility are less noisy than the strict squall label (precision 0.62–0.84), which may make them a more reliable training signal.
- Novelty: a two-stage "visibility-drop then squall-type" factorisation trained on a catalogue of non-strict events does not appear in the snow-squall literature found; moderate novelty for weather nowcasting.

### Gaps
- No found study of auxiliary-task gains specifically for AP on a ~1e-4 rare target, in weather or elsewhere.
- No AMS AIES multi-task severe-weather paper on tabular station data was located in this session (the Lagerquist/Gagne/McGovern line found here is single-task GBM/CNN).
- Whether non-strict events are separable from strict squalls in feature space (i.e., whether stage 2 has signal) is unknown and must be checked on development winters.

---

## Q4. Transfer and semi-supervised learning (pretraining on related events, self-training/pseudo-labelling, SCARF/VIME/SubTab)

### Takeaway
Self-supervised tabular pretraining (VIME, SCARF, SubTab) helps deep tabular models, not GBMs, and the strongest benchmark finding is that the useful ingredient is target-aware pretraining; self-training gives modest gains that depend on calibrated confidence, and with a 1e-4 base rate pseudo-labels are dominated by false positives. With ~240 positives, the evidence does not support expecting a substantial AP gain from these methods; pretraining on the 980 non-strict events is better framed as the multi-task/two-stage approach in Q3.

### Cited Findings
- VIME (Yoon et al., NeurIPS 2020) uses mask-and-reconstruct pretext tasks plus consistency regularisation for semi-supervised tabular learning — [VIME, NeurIPS 2020 proceedings](https://proceedings.neurips.cc/paper/2020/hash/7d97667a3e056acab9aaf653807b4a03-Abstract.html) **[known, not re-fetched]**.
- SCARF (Bahri et al., ICLR 2022) does contrastive pretraining by corrupting random feature subsets with values from their marginal distributions — [arXiv 2106.15147](https://arxiv.org/abs/2106.15147) **[known, not re-fetched]**.
- SubTab (Ucar et al., NeurIPS 2021) learns representations by reconstructing from feature subsets — [arXiv 2110.04361](https://arxiv.org/abs/2110.04361) **[known, not re-fetched]**.
- Rubachev et al. 2022: self-prediction objectives are comparable to contrastive ones while simpler; target-aware pretraining helps most; properly done pretraining can make tabular DL beat GBDTs — [arXiv 2207.03208](https://arxiv.org/abs/2207.03208) (snippet; numbers not verified).
- Transfer learning with deep tabular models (Levin et al., ICLR 2023) shows upstream pretraining on related labelled tasks helps downstream tasks with limited data, using a medical-diagnosis benchmark — [arXiv 2206.15306](https://arxiv.org/abs/2206.15306) **[known, not re-fetched]**.
- Self-training for tabular data: regularised pseudo-labelling that weights pseudo-labels by data likelihood, applicable to GBDTs — [Kim et al. 2023, arXiv 2302.14013](https://arxiv.org/abs/2302.14013); CAST notes most recent semi-/self-supervised tabular methods are "not compatible with GBDTs" and proposes cluster-aware confidence, evaluated on up to 20 datasets — [CAST, arXiv 2310.06380](https://arxiv.org/abs/2310.06380) (snippets). A non-peer-reviewed student benchmark reported validation-guarded self-training improved TabICL v2 by only +0.0014 balanced accuracy — preliminary, treat as anecdotal (from search snippet, source not opened).

### Inferences
- The main model is a GBM/physics hazard model; SCARF/VIME/SubTab produce embeddings for neural nets. Using their embeddings as extra GBM features is possible but has no supporting evidence in this setting. Expected gain: near zero; cost: Colab GPU pretraining plus engineering. Verdict: skip.
- Self-training at base rate 1e-4: even a model with AP 0.04 has ~96% false positives among its top-ranked hours, so high-confidence pseudo-positives would be mostly wrong and would amplify existing label noise. Pseudo-negatives are useless (negatives are already abundant). Verdict: skip, or restrict to pseudo-labelling from a different, independent signal (e.g., PIREPs/webcams) which is out of scope.
- "Pretrain on related event types then fine-tune": for GBMs this is equivalent to init_score / warm-start boosting from a model trained on the aux target (LightGBM `init_score`), which is the same idea as Q3 option 1/2 and the cheapest way to test it.
- LOWO compatibility: any pretraining on unlabeled station-hours that include the validation winter is transductive leakage of feature distributions only (no labels); still, to stay clean for judges, pretrain within each fold's training winters.

### Gaps
- No found evaluation of SCARF/VIME/SubTab with ~200 positives at extreme imbalance.
- Full results tables of Rubachev et al. and Levin et al. not read this session.

---

## Q5. Positive-unlabeled (PU) framing given unknown label recall

### Takeaway
PU learning fits the situation conceptually (strict-label recall is unknown; some "negatives" are unlabelled squalls), but its core assumption SCAR (labelled positives are a random sample of all positives) is likely violated, because the labeller's misses depend on features (station sparsity, visibility-reporting quirks, lake-effect vs. frontal). Under SCAR, a classifier trained on labelled-vs-unlabelled already gives the correct ranking, so PU correction cannot raise AP; it mainly fixes calibration.

### Cited Findings
- Bekker & Davis (2020, *Machine Learning* 109:719–760, doi:10.1007/s10994-020-05877-5) survey PU learning; SCAR (labelled examples selected completely at random from the positive distribution) underlies most methods; under SCAR, the probability of being labelled is proportional to the probability of being positive (constant label frequency c); they propose the weaker SAR assumption (labelling depends on attributes via a propensity score) and report that wrongly assuming SCAR hurts classifier performance — [Bekker & Davis 2020, Springer](https://link.springer.com/doi/10.1007/s10994-020-05877-5); [arXiv 1811.04820](https://arxiv.org/abs/1811.04820) (snippets).
- Elkan & Noto (KDD 2008) showed that under SCAR, a "non-traditional" classifier trained to separate labelled from unlabelled examples equals c × P(positive | x), so it ranks identically to the true classifier — [doi:10.1145/1401890.1401920](https://doi.org/10.1145/1401890.1401920) **[known, not re-fetched]**.
- nnPU (Kiryo et al., NeurIPS 2017) gives a non-negative unbiased risk estimator for flexible (deep) models trained on PU data — [arXiv 1703.00593](https://arxiv.org/abs/1703.00593) **[known, not re-fetched]**.

### Inferences
- Because Elkan–Noto implies identical ranking under SCAR, a PU reframe will not change AP on the project's own (equally incomplete) labels. Its real value is (a) honest calibration: reported probabilities can be scaled by an estimate of 1/c; (b) a framing for the interview about why label recall limits measured skill.
- Under SAR, a propensity model (e.g., P(labelled | true event, station metadata)) could re-weight training, but estimating propensity requires an independent truth sample (hand-checked events, NWS warnings, Local Storm Reports). This is a label-quality project rather than a model change.
- A practical, cheap variant is to down-weight (not drop) negative hours adjacent in time/space to labelled events or to non-strict catalogue events, since those are the most likely unlabelled positives. This is a label-noise-robust weighting choice that must be fixed before model results to respect the fair-test rule on label definition.
- Novelty: PU framing of nowcast verification labels for snow squalls appears unexplored in the literature found; worthwhile as a discussion/limitations point, low value as an AP lever.

### Gaps
- No estimate of label recall c exists for the strict label; the hand-check sample would be needed.
- No weather-nowcasting PU learning paper was found in this session (not searched exhaustively).

---

## Q6. Comparative verdict per method (evidence, expected gain, CPU feasibility, risk, novelty)

### Takeaway
Ranked for this project: (1) two-stage visibility-drop → squall-type factorisation using the non-strict catalogue, (2) EasyEnsemble/balanced-bagged LightGBM with SSP monotone constraints, (3) a small nested-LOWO stack of hazard model + GBMs (+ optional TabPFN/TabICL negative-subsample bag on Colab). PU correction is for calibration/discussion only; SSL pretraining, self-training and CARTE are not worth the time. No method has evidence of a "substantial" (e.g., doubling) AP gain at a 1e-4 base rate; realistic gains are likely ≤0.01 AP, comparable to the event-day sampling noise.

### Cited Findings
- Ensembles across tuned model families are the tabular state of the art — [TabArena](https://arxiv.org/abs/2506.16791).
- GBDT tuning often matters more than model family; CatBoost and TabPFN topped TabZilla — [McElfresh et al. 2023](https://arxiv.org/abs/2305.02997).
- EasyEnsemble improves AUC over many imbalance methods — [Liu et al. 2009](https://www.pubmed.gov/19095540/).
- Undersampling preserves ranking but needs recalibration — [Dal Pozzolo et al. 2015](https://ieeexplore.ieee.org/document/7376606).
- Multitask helps in scarce data but negative transfer is real — [Roy et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC8363803).
- TabPFN v2 shows majority-class bias in open-environment tests — [arXiv 2505.16226](https://arxiv.org/pdf/2505.16226).
- PU correction under SCAR preserves ranking; wrong SCAR assumption hurts — [Bekker & Davis 2020](https://link.springer.com/doi/10.1007/s10994-020-05877-5).

### Inferences
Verdict table (all "expected gain" values are judgement, not measured):

| Method | Evidence in comparable settings | Expected AP gain | CPU / Colab feasibility | Main risk | Novelty for snow squalls | Verdict |
|---|---|---|---|---|---|---|
| Two-stage: P(vis drop) × P(squall \| drop), stage 2 trained on 237 vs ~980 non-strict events | Indirect (MTL in scarce data; hierarchical decompositions) | Small–moderate; largest upside of the list | Laptop CPU, LightGBM | Stage 2 has no signal; non-strict catalogue label noise | Moderate–high | **Try first** |
| Aux-target score as feature / `init_score` warm start | Caruana 1997; target-aware pretraining (Rubachev) | Small | Laptop CPU | Redundant with existing features | Moderate | Try (cheap) |
| EasyEnsemble / balanced bagging LightGBM + seeds | Liu et al. 2009 (AUC), general bagging theory | Small (variance reduction) | Laptop CPU, less RAM than current | Recalibration needed | Low | **Try** |
| Monotone + interaction constraints mirroring SSP | Domain logic; no AP benchmark found | Small or neutral | Laptop CPU | Over-constraining wrong directions | Moderate (interview value) | Try |
| CatBoost (ordered boosting) | TabZilla top-2 | Small | Laptop CPU (slower) | Little gain over tuned LGBM | Low | Optional ensemble member |
| Focal / AP objectives | Imbalance-XGBoost (no AP benchmark) | ~0 | Laptop CPU | Calibration damage | Low | Low priority |
| TabPFN v2.5 / TabICL, bag over negative subsamples (~5k context) | Strong on small IID data; mixed on imbalance; nothing at 1e-4 | Small; diversity for ensemble | Colab GPU only for ~240k-row inference | Majority-class bias; long inference; prior mismatch | Moderate | Optional, after the above |
| Nested-LOWO stack (≤5 weights) | TabArena ensembles | Small | Laptop CPU | Overfit with 85 event days unless nested | Low | Do once members exist |
| PU reframe (Elkan–Noto / nnPU) | Theory: ranking unchanged under SCAR | ~0 on AP | Laptop CPU | SCAR violated | Moderate (discussion) | Calibration/limitations only |
| SCARF / VIME / SubTab pretraining | Helps tabular DL, not GBMs; no small-positive evidence | ~0 | Colab GPU | Wasted time | Low | Skip |
| Self-training / pseudo-labelling | Modest gains in benchmarks; fails at 1e-4 precision | ≤0 | Laptop CPU | Amplifies label noise | Low | Skip |
| CARTE | Built for string/entity tables | ~0 | Colab | Wrong data type | Low | Skip |

Additional inferences:
- Fair-test fit: all recommended methods are trainable inside each LOWO fold; any sampling ratio, stage-2 design, aux target choice and stacker weights must be selected inside folds (nested), and the held-out 2025–26 winter must not be touched.
- Before investing, compute an event-day block-bootstrap confidence interval for the current AP difference (0.042 vs 0.038); if its half-width is ~0.01, only methods with a plausible ≥0.01 gain are worth a gate-relevant comparison, which argues for the two-stage factorisation over fine-tuning objectives.
- Biggest likely AP gains may come from labels and features rather than learners (label precision 0.62–0.84 caps attainable AP); this is outside this note's scope but should be weighed against model-side work.

### Gaps
- No source found that measures any of these methods at a ~1e-4 base rate with ~200 positives; all expected gains are extrapolations.
- AMS AIES / Lagerquist–Gagne–McGovern work on multi-task severe-weather learning with tabular station inputs was not found in this session; only single-task GBM precedent (Lagerquist et al. 2017) was confirmed.
- The AP sampling-noise estimate (~0.01) is an unverified inference; it must be computed on the project's development-winter outputs.
