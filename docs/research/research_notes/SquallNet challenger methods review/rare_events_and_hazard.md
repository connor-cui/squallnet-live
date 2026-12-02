# Rare, noisily-labelled events and discrete-time hazard modelling for SquallNet-Live

Source-check key: **[fetched]** means I read the page or abstract in this session. **[search]** means it was confirmed only from search-result metadata. **[not fetched]** means a well-known paper cited from its standard arXiv/DOI record whose content I summarise from prior knowledge; treat those details as UNVERIFIED until someone opens the paper. Project facts (about 237 positives, label precision about 0.7, AP about 0.04 to 0.05) come from the task brief, not from my own runs.

Context that shapes every verdict: the live model was frozen in commit `10a7d1c`, and endpoints were pre-registered in `b13541b`. Everything below is therefore a **retrospective challenger**, scored separately from the frozen live model, and must not touch the 2025-26 holdout.

---

## Class imbalance: weighted BCE vs focal vs class-balanced vs negative undersampling vs event/day-level sampling

### Takeaway
The only rare-weather study I found that compared these losses head to head (Leinonen et al., lightning nowcasting, about 1% positives) found focal loss best by a small margin. Plain cross-entropy was "only slightly worse and is naturally calibrated", and equal class weighting **beat** inverse-frequency weighting. For SquallNet, where AP (a ranking metric) is the endpoint and the hazard structure needs a proper likelihood, the best-value change is **negative undersampling with an exact logit-offset correction**, which mainly saves CPU and leaves ranking unchanged. Focal and class-balanced losses are low priority.

### Cited Findings
- Leinonen, Hamann and Germann (seamless lightning nowcasting, arXiv:2203.10114) compared cross-entropy, weighted cross-entropy, focal loss at several γ, and an IoU/CSI loss. Final model: focal loss with γ=2. "Cross entropy performed only slightly worse and is naturally calibrated." "The equally weighted losses outperform the IFW [inverse-frequency-weighted] losses." Lightning occurrence was about 1.1% of samples (frequency 0.0106). Non-CE losses "require recalibration of the output in order to be interpreted as a probability", and the test results used a recalibrated focal model. — [Leinonen et al. 2022, ar5iv](https://ar5iv.labs.arxiv.org/html/2203.10114) [fetched]
- The same paper drew only one training sample per starting time per epoch, which reduced overlap between correlated samples. — [Leinonen et al. 2022](https://ar5iv.labs.arxiv.org/html/2203.10114) [fetched]
- An object-detection study found weighted cross-entropy variants improved results, while focal loss "performed least satisfactorily" in its experiments. This is outside meteorology, but it shows focal loss is not a reliable win. — [Phan & Yamamoto 2020, arXiv:2006.01413](https://arxiv.org/pdf/2006.01413) [search]
- Focal loss (Lin et al. 2017) multiplies CE by (1−p_t)^γ, which down-weights easy, confidently classified examples. It was designed for dense object detection with about 1:1000 foreground:background. — [Lin et al., arXiv:1708.02002](https://arxiv.org/abs/1708.02002) [not fetched]
- Class-balanced loss (Cui et al. 2019) reweights each class by the inverse "effective number of samples" (1−β^n)/(1−β), with β in [0,1). For a binary problem this collapses to a single positive-class weight between 1 (β=0) and inverse frequency (β→1). — [Cui et al., arXiv:1901.05555](https://arxiv.org/abs/1901.05555) [not fetched; the binary-reduction point is my derivation]
- Undersampling negatives biases posterior probabilities "although ... [it] does not affect the ranking order". The paper derives the correction and the matching decision threshold via Bayes minimum risk. — [Dal Pozzolo, Caelen, Johnson & Bontempi 2015, IEEE SSCI, DOI 10.1109/SSCI.2015.33](https://ieeexplore.ieee.org/document/7376606) [search; abstract only]. The correction is p = β·p_s / (β·p_s − p_s + 1), where β is the fraction of negatives kept. It is equivalent to adding log(β) to the logit. [formula from prior knowledge of the paper; UNVERIFIED against the full text]
- Later work reports that resampling to correct imbalance degrades probability calibration in tree ensembles, and that prevalence estimates from imbalance-trained trees can be biased upward. This is relevant to the gradient-boosting baseline. — [arXiv:2606.29720](https://arxiv.org/pdf/2606.29720); [arXiv:2412.16209](https://arxiv.org/pdf/2412.16209) [search]
- In tornado prediction, Lagerquist et al. attributed a CSI gap (0.31 vs 0.17) between two datasets "primarily to event frequency" (3.52% vs 0.24%). A related conference abstract describes removing "trivial null cases" before training, a form of negative pre-filtering. — [Lagerquist et al. 2020, MWR, DOI 10.1175/MWR-D-19-0372.1, NOAA repository](https://repository.library.noaa.gov/view/noaa/60124); [AMS 2020 abstract](https://ams.confex.com/ams/2020Annual/webprogram/Paper366773.html) [search]
- The CIRA loss-function guide for environmental science covers focal, robust and adaptive losses, with code. It is a practitioner reference, not a benchmark. — [Ebert-Uphoff et al. 2021, arXiv:2106.09757](https://arxiv.org/abs/2106.09757) [search]
- The precision-recall baseline equals prevalence P/(P+N), so AP must be read against base rate. At a prevalence of about 1e-4, AP of about 0.04 is roughly 400 times random. — [Saito & Rehmsmeier 2015, PLoS ONE, DOI 10.1371/journal.pone.0118432](https://doi.org/10.1371/journal.pone.0118432) [not fetched]

### Inferences
- **Weighted BCE (current, pos_weight 20).** In a proper likelihood, a constant positive weight mostly shifts the intercept and rescales gradient magnitude. It does little for ranking, and it inflates probabilities, so thresholds learned on one winter will not transfer when base rates shift. That fits the observed "ranking transfers, thresholds don't." Leinonen's finding that equal weighting beat inverse-frequency weighting suggests trying **pos_weight = 1** with the hazard likelihood and a post-hoc Platt step. **Verdict: keep as baseline; test pos_weight ∈ {1, 20} as one cheap ablation (now).**
- **Focal loss.** It is not a likelihood, so it breaks the 1−exp(−cumulative hazard) interpretation and needs recalibration. Its benefit in Leinonen was small at about 1% prevalence, with millions of pixels. With about 240 positives, the extra γ hyperparameter is one more thing to overfit across 4 folds. **Verdict: later or skip. If tried, test only γ=2 (Leinonen's choice) with Platt recalibration, as one pre-declared variant.**
- **Class-balanced loss.** In the binary case it is just another pos_weight. **Verdict: skip; the pos_weight ablation already covers it.**
- **Negative undersampling (keep fraction β of negative rows, all positive rows, then add log β back to the hazard logits).** Ranking is preserved and the correction is exact for a hazard model, because each interval's logit gets the same offset. The CPU saving is large: β=0.1 cuts about 1M rows to about 100k, which frees budget for more seeds or bags. Risk: higher variance from discarding negatives, and hard negatives (non-squall visibility drops in fog or blowing snow) get thinned. Mitigation: undersample stratified by day, or keep all rows with low visibility or high SSP ingredients. **Verdict: implement now, mainly as an efficiency enabler, after checking that AP is not worse than the full-data model.**
- **Event/day-level sampling.** Rows within a day are strongly autocorrelated. Sampling whole negative days and keeping every positive day matches the day-block bootstrap used for evaluation and reduces leakage of near-duplicate rows. Leinonen's one-sample-per-start-time-per-epoch is the same idea. **Verdict: implement now, combined with undersampling (sample negative station-days, not rows).**
- **LOWO test.** Train on 3 of the 4 non-holdout winters (2020-21 to 2023-24), score AP on the left-out winter, and repeat 4 times. For each challenger vs baseline, compute ΔAP on identical day-block bootstrap resamples (paired). Report the median ΔAP and 95% CI per fold and pooled, and the number of folds won. Pre-declare the variants (for example pos_weight 1 vs 20, undersampling β=0.1, focal γ=2) so the comparison count is fixed. With about 8 challengers, apply Holm or similar, or treat everything as exploratory.

### Gaps
- I found no study that compares focal, class-balanced and weighted BCE for **snow squalls, hail, tornado, fog or convection initiation** at prevalence near 1e-4. Leinonen (about 1e-2) is the closest; the others are only adjacent.
- I could not confirm from full text whether Lagerquist et al. 2020 used oversampling. The search snippet mentions only removing trivial nulls.
- Dal Pozzolo's full text was not read; the formula is from prior knowledge.

---

## Noisy labels and PU learning with about 240 positives (label precision about 0.7) and about 170 hand-checked events

### Takeaway
Most robust-loss and co-teaching methods were built for large multi-class datasets with many noisy examples per class. With about 240 positives they mostly discard scarce signal. Two facts matter more. First, under **class-conditional** noise the noisy posterior is a monotone function of the clean one, so ranking (and hence the AP ordering) is already fairly robust. Second, the 170 hand-checked verdicts are best used as a **trusted set**: for clean evaluation, for estimating the corruption rate, and possibly for a Gold-Loss-Correction-style reweighting. PU learning adds little for ranking.

### Cited Findings
- Gold Loss Correction (GLC) uses a small trusted subset to estimate the label-corruption matrix, then corrects the loss. Hendrycks et al. report that it beats corrections that ignore trusted data, "especially at moderate to severe noise levels", and is "more data-efficient" than an earlier trusted-data method. They conclude systems tolerate corruption given "a small number of gold-standard labels". Code: github.com/mmazeika/glc. — [Hendrycks, Mazeika, Wilson & Gimpel, NeurIPS 2018, arXiv:1802.05300](https://arxiv.org/abs/1802.05300) [search]
- Forward loss correction with a noise-transition matrix (Patrini et al. 2017). — [arXiv:1609.03683](https://arxiv.org/abs/1609.03683) [not fetched]
- Under class-conditional label noise, the corrupted class-probability is a strictly monotone transform of the clean one, so ranking/AUC-optimal scorers are unchanged (Menon, van Rooyen, Ong & Williamson, ICML 2015). — [PMLR v37](http://proceedings.mlr.press/v37/menon15.html) [not fetched; UNVERIFIED that the paper states it in exactly this form]
- Generalized cross-entropy (Zhang & Sabuncu 2018) interpolates between CE and MAE to down-weight high-loss samples — [arXiv:1805.07836](https://arxiv.org/abs/1805.07836). Symmetric CE (Wang et al. 2019) — [arXiv:1908.06112](https://arxiv.org/abs/1908.06112). Bootstrapping loss (Reed et al. 2014) — [arXiv:1412.6596](https://arxiv.org/abs/1412.6596). Co-teaching (Han et al. 2018), in which two networks exchange small-loss samples — [arXiv:1804.06872](https://arxiv.org/abs/1804.06872). [all not fetched]
- Confident learning (Northcutt, Jiang & Chuang, JAIR 2021) estimates the joint distribution of noisy and true labels from out-of-sample predicted probabilities and per-class thresholds, then ranks likely label errors (cleanlab). — [arXiv:1911.00068](https://arxiv.org/abs/1911.00068) [not fetched]
- PU learning: under "selected completely at random", p(labelled|x) = c·p(y=1|x) (Elkan & Noto 2008), so a classifier trained on labelled vs unlabelled ranks exactly as the true classifier does. — [Elkan & Noto, KDD 2008, DOI 10.1145/1401890.1401920](https://doi.org/10.1145/1401890.1401920) [not fetched]. nnPU (Kiryo et al. 2017) needs the class prior and fixes overfitting of flexible models in unbiased PU risk. — [arXiv:1703.00593](https://arxiv.org/abs/1703.00593) [not fetched]. PU survey — [Bekker & Davis 2020, Machine Learning, DOI 10.1007/s10994-020-05877-5](https://doi.org/10.1007/s10994-020-05877-5) [not fetched]
- Weather precedent for label noise:
  - Hanslope & Aitchison (ICML 2024 workshop) treat storm-track vs reanalysis mismatches as label noise. A network trained on noisy IBTrACS labels "had a denoising effect" and was preferred by humans over the labels themselves. They note no prior work had studied whether networks can handle the noisy labels "inevitably observed in weather datasets". — [arXiv:2406.15027](https://arxiv.org/html/2406.15027v1) [search]
  - Warn-on-Forecast ML work calls local storm reports "error prone" and says noisy verification likely underestimates ML skill. — [arXiv:2012.00679](https://arxiv.org/pdf/2012.00679) [search]
  - An Iowa State NOAA-funded project uses ML to estimate the probability that each severe-wind report is real, which amounts to probabilistic relabelling. — [Iowa State news 2019](https://news.iastate.edu/news/2019/09/10/thunderstorms) [search]
  - A 2025 *Weather and Forecasting* study found it unresolved whether storm-report or MESH targets better train severe-hail models. — [NOAA repository 71968](https://repository.library.noaa.gov/view/noaa/71968) [search]

### Inferences
- **Noise structure (my derivation from the brief).**
  - About 30% of roughly 237 positives are false, so about 70 negatives are mislabelled as positive out of about 1M negatives. The flip rate for true negatives is therefore about 7e-5, tiny but comparable to the base rate.
  - The flip rate for true positives (missed squalls) is unknown.
  - If noise were purely class-conditional, the noisy-trained scorer would rank like a clean one, and the main harm would be biased **evaluation**: false positives in the test winter cap the achievable AP.
  - However, the false positives are almost certainly **instance-dependent**, for example fog, blowing snow or sensor artefacts that look squall-like on ASOS. The model will learn those features, and that is the real damage.
- **Generalized CE, symmetric CE, bootstrapping, co-teaching.** These work by trusting low-loss examples. With about 240 positives and AP of about 0.04, most true positives are high-loss, so the methods would down-weight the hardest real squalls just as much as the mislabelled ones. Co-teaching relies on memorization dynamics of large networks over many epochs, which does not fit a small physics-structured model. **Verdict: skip.**
- **Label smoothing.** It puts a floor and ceiling on targets, conflicts with the hazard likelihood and calibration, and does not target asymmetric noise. **Verdict: skip.**
- **Confident learning (cleanlab).** Using out-of-fold LOWO predictions, it can rank the about 237 labelled positives by how unlikely the model thinks they are. That makes it a good **triage list for further radar hand checks**, not an automatic pruner. Auto-pruning with so few positives is high-variance, and if the list feeds label changes it collides with the frozen-label rule. **Verdict: later, as a hand-check prioritisation tool only; never prune automatically. Any label change needs a dated notebook entry and dual reporting.**
- **Using the 170 hand-check verdicts. Recommended uses, in order:**
  1. **Clean-subset evaluation (now).** Report AP restricted to verified-true positives, with verified-false positives removed or treated as negatives. Report it alongside the standard AP. This tells judges whether the skill comes from real squalls. It is an evaluation addition, so mark it exploratory unless it was pre-registered.
  2. **Estimate per-winter label precision and, if possible, its dependence on features** (for example visibility minimum, temperature, SSP). This is the GLC idea reduced to a 2×2 transition estimate.
  3. **Sample-weight variant (later).** Train with verified-false positives given weight 0, or relabelled negative, and unverified positives given weight about 0.7. Compare by LOWO AP, where test-fold AP uses the same frozen labels for both arms.
- **Leakage caveats for the verdicts.** The verdicts cover training winters. Using a verdict on the test fold's events to train is leakage, so in LOWO use only training-fold verdicts for weighting. 2025-26 events must never be hand-checked.
- **PU / nnPU.** Under SCAR, PU changes calibration but not ranking, and AP is the endpoint. SquallNet's labelled positives are also themselves noisy (precision 0.7), which violates the PU assumption that labelled positives are clean. The class prior needed by nnPU is unknown, because the miss rate is unknown. **Verdict: skip for the model.** The missed-positive problem matters mainly for interpreting false alarms. A "false alarm" during a real but unlabelled squall can be shown by spot-checking the top-ranked false alarms on radar; that is a hand check, not a method.
- **Noise-transition (forward) correction.** It needs an accurate transition estimate. With 170 verdicts the false-positive side (about 0.3) is estimable, but the miss side is not. For a monotone ranking endpoint, a constant correction changes nothing. **Verdict: skip unless instance-dependent precision is clearly found in step 2.**

### Gaps
- I found no meteorology paper that benchmarks GCE, SCE, co-teaching, confident learning or GLC on storm or squall labels. The weather work found does cleaning or relabelling instead.
- How well GLC works with fewer than 200 trusted examples in a binary, highly imbalanced setting is not established in the sources I saw.
- The Menon et al. ranking-invariance result was cited from memory; confirm it before using it in the interview.

---

## Discrete-time survival / hazard models for onset nowcasting

### Takeaway
SquallNet's current model already **has** a piecewise-constant hazard structure, but it is trained with independent per-horizon BCE on nested "onset within T" targets, which is not the survival likelihood. Switching to the **logistic-hazard (Nnet-survival) or PC-Hazard negative log-likelihood with explicit censoring and at-risk filtering** costs nothing extra on CPU. It counts each event once, handles data gaps and end-of-winter correctly, and is the textbook-defensible choice. Expect a modest or zero AP gain, but real gains in coherence and calibration. DeepHit and competing risks are not worth it at this sample size. Hazard models are almost absent from meteorological nowcasting, so this is also a novelty point.

### Cited Findings
- Nnet-survival is a discrete-time survival model for neural networks that splits follow-up into intervals with one hazard output per interval. It is fit by maximum likelihood with minibatch SGD and handles non-proportional hazards. An earlier version reported validation C-index 0.71 vs 0.69 for a linear baseline (metastatic cancer). — [Gensheimer & Narasimhan 2019, PeerJ 7:e6257, DOI 10.7717/peerj.6257](https://peerj.com/articles/6257) [search]
- Kvamme & Borgan:
  - Parametrizing the **discrete hazard** performs "slightly better" than parametrizing the PMF.
  - Discretizing at **quantiles of the event-time distribution** beats equidistant grids "for smaller datasets".
  - Interpolation improves on discrete estimates.
  - PC-Hazard (piecewise-constant continuous hazard) is "highly competitive".
  — [Kvamme & Borgan 2019, arXiv:1910.06724](https://arxiv.org/abs/1910.06724) [fetched abstract; arXiv preprint, venue not listed there]
- pycox lists LogisticHazard (Nnet-survival; Brown 1975; Kvamme & Borgan 2019), PMF, DeepHit/DeepHitSingle (Lee et al. AAAI 2018), N-MTLR (Yu et al. NIPS 2011; Fotso 2018), BCESurv, and PCHazard. pycox files PCHazard under continuous-time models. BCESurv, which trains a separate binary classifier at each time, cites Kvamme & Borgan "The Brier Score under Administrative Censoring" (arXiv:1912.08581). — [pycox README](https://github.com/havakv/pycox) [fetched]
- DeepHit combines the PMF likelihood with a ranking loss and supports competing risks. — [Lee et al. 2018, AAAI](http://medianetlab.ee.ucla.edu/papers/AAAI_2018_DeepHit) [search]
- Discrete-time approaches treat survival data as a sequence of binary outcomes and are fit by negative log-likelihood, computed by expanding each record into binary hazard outcomes. PLANN (Biganzoli et al. 1998) was the early neural logit-hazard model. — [Wiegrebe et al., Deep Learning for Survival Analysis: A Review, arXiv:2305.14961](https://arxiv.org/html/2305.14961v4) [search]
- Textbook reference: Tutz & Schmid, *Modeling Discrete Time-to-Event Data*, Springer 2016, DOI 10.1007/978-3-319-28158-2. [not fetched]
- Meteorological uses of survival methods are rare and mostly seasonal:
  - Cox-type regression for ENSO-based wet-season onset (Cairns) in a 2009 Royal Meteorological Society paper, noting survival analysis "is rarely applied to climate risks" — [core.ac.uk PDF](https://core.ac.uk/download/45547867.pdf) [search]
  - Time to hard freeze, treating ensemble members as survival subjects — [arXiv:2201.01121](https://arxiv.org/pdf/2201.01121) [search]
  - A rainfall hazard function from past events (self-organised criticality framing) — [arXiv:1411.2256](https://arxiv.org/pdf/1411.2256) [search]
  - No hazard or survival model for convection initiation, lightning or fog onset turned up. Lightning nowcasting work uses per-lead-time binary targets — [Leinonen et al. 2022](https://ar5iv.labs.arxiv.org/html/2203.10114); [arXiv:2211.01001](https://arxiv.org/pdf/2211.01001) [search]

### Inferences
- **Correct likelihood for SquallNet (logistic-hazard form).** For row i at issue time t, intervals k = 1..4 (0-30, 30-60, 60-120, 120-180 min) with hazards h_k:
  - If first onset falls in interval j: log L = Σ_{k<j} log(1−h_k) + log h_j.
  - If no onset and observed through interval m (m=4 normally; less if the station has a data gap or the winter ends): log L = Σ_{k≤m} log(1−h_k).
  - The PC-Hazard version is the same with h_k = 1−exp(−λ_k·Δ_k) and an exact within-interval exposure. That matches the current 1−exp(−cumulative) output, so it is the minimal-change option.
- **Why per-horizon BCE differs.**
  - Each per-horizon BCE is a proper scoring rule for its own marginal F(T), so it is not wrong. But an onset at minute 20 contributes a positive to all four cumulative targets, while an onset at minute 150 contributes to only one. Events are therefore weighted by timing, and pos_weight 20 compounds that.
  - The likelihood uses each event exactly once.
  - Per-horizon BCE also has no natural notion of censoring: rows near data gaps get labelled negative when they should be censored.
- **At-risk set.** Rows issued while a squall is already in progress, or within the label's refractory window after one, are not "at risk" of onset and should be excluded, not treated as negatives. Check what the current pipeline does; this may matter more than the loss.
- **Intervals.** Kvamme & Borgan's quantile-discretization result argues for checking where the about 237 onsets fall across the four segments. If 120-180 has very few events, its hazard is barely identified and should be shared or smoothed (for example, a monotone or low-order parametrisation across k), which fits the project's monotone-physics theme.
- **Expected benefit.** Hazard NLL vs per-horizon BCE uses the same information, so expect AP changes within noise. The value is defensibility, coherent probabilities, correct censoring, and possibly better calibration transfer. **Verdict: implement now as a retrospective challenger (LogisticHazard or PC-Hazard NLL, censoring, at-risk filtering, pos_weight 1, Platt after). CPU cost is the same as the current model.**
- **DeepHit.** Its ranking term and PMF output add hyperparameters (α, σ). It targets concordance over full survival curves, which matters little for a 3-hour horizon with 4 bins. **Verdict: skip.**
- **Competing risks.** Example: a non-squall visibility collapse (fog or blowing snow) as a competing event. Conceptually neat, and it would address the instance-dependent false positives directly if those were labelled as a separate cause. But it needs a second label definition, and with 70 or so suspected false positives the cause-specific hazard is barely estimable. **Verdict: later or skip; mention as future work.**
- **BCESurv** is essentially what SquallNet does now (a binary classifier per time), so pycox names the current approach as a recognised baseline. Useful for the interview.
- **LOWO test.** Same folds and features. Arms: (a) current per-horizon BCE, (b) logistic-hazard NLL, (c) PC-Hazard NLL. Primary score: the pre-registered AP endpoint(s). Secondary: per-horizon reliability and Brier score on the left-out winter. Paired day-block bootstrap ΔAP.

### Gaps
- I found no published survival or hazard-model application to convective initiation, lightning, fog or snow-squall onset. This is a genuine literature gap, or at least not findable with my searches.
- Kvamme & Borgan's full results on very coarse grids (4 intervals) and on tiny event counts were not read; only the abstract.
- Gensheimer & Narasimhan's PeerJ numbers were confirmed only for the earlier arXiv version.

---

## Temporal label tolerance (timing slack, multiple-instance learning, temporal target smoothing)

### Takeaway
The "onset within T" window target already builds in temporal tolerance, which is a form of multiple-instance learning over the window. The cheap, defensible addition is a **soft boundary** (for example, ±5 to 10 min) at segment edges in training, while keeping evaluation strict and identical for all baselines. The main pitfall is that tolerance in **evaluation** inflates scores and departs from the pre-registered endpoints. Direct meteorological evidence is thin.

### Cited Findings
- Leinonen et al. define the lightning target with a spatio-temporal tolerance ("within 8 km in the previous 10 min"). Building slack into the target definition is standard in nowcasting. — [Leinonen et al. 2022](https://ar5iv.labs.arxiv.org/html/2203.10114) [fetched]
- The Warn-on-Forecast ML study notes that small spatial or timing offsets between forecasts and storm reports make verification underestimate skill. This is the motivation for tolerance, and also the reason it can be abused. — [arXiv:2012.00679](https://arxiv.org/pdf/2012.00679) [search]
- Attention-based deep MIL (Ilse, Tomczak & Welling 2018) learns from bag-level labels, where a bag is positive if any instance is. — [arXiv:1802.04712](https://arxiv.org/abs/1802.04712) [not fetched]

### Inferences
- **Where slack helps.** ASOS onset timestamps have reporting granularity, and the labelling rule picks one minute. Onsets within a few minutes of 30, 60 or 120 min fall on an arbitrary side of a segment edge. Option: split the event's likelihood mass across adjacent intervals (interval-censored likelihood: P(onset in [a,b]) = S(a) − S(b) with a, b = t_onset ± δ). This is the survival-native form of tolerance and fits the hazard NLL directly. **Verdict: later, as an add-on to the hazard challenger; δ fixed in advance (for example 10 min), no tuning.**
- **Gaussian target smoothing in time.** It turns a hard 0/1 into fractional targets for rows just before or after onset. It increases effective positives but blurs the onset signal and conflicts with the frozen label definition (it changes what counts as positive for training). **Verdict: skip; the interval-censored version is cleaner.**
- **MIL over the window.** The cumulative target "any onset in 0-T" is already a bag label. Attention-MIL adds a network component that needs many bags to learn. **Verdict: skip.**
- **Evaluation pitfall.** Scoring with tolerance (counting an alarm as a hit if onset is within ±X of the window) is not allowed for the confirmatory endpoints, because they were pre-registered in `b13541b`. If shown at all, label it exploratory and apply it to all baselines (HRRR, SSP, LAMP, persistence, GBM, NWS) identically.
- **LOWO test.** Train with δ ∈ {0, 10 min} interval-censoring and evaluate with strict pre-registered AP.

### Gaps
- No meteorology study found that quantifies the benefit of training-time temporal tolerance for onset forecasting.
- I found no source on ASOS onset-time uncertainty specifically; the project should measure it from 1-minute vs 5-minute ASOS if available.

---

## Ensembling and variance reduction with tiny positive counts

### Takeaway
Seed ensembles reliably give a small gain. Leinonen's 3-model average beat each member, and the project has already tried them. Bagging over **station-days**, which is cheap after undersampling, adds data-resampling diversity. SWA and snapshot ensembles are cheap single-run alternatives. None of these fixes the cross-winter threshold problem. That problem is base-rate or calibration shift, and the fix is to pick thresholds by **alarm rate or ranking quantile** rather than by probability value. The dominant uncertainty in AP comes from which roughly 45 events occur in a winter, not from seeds.

### Cited Findings
- An average of three focal-loss models with different random initializations was used for the final evaluation: "the ensemble outperforms the individual models". Test CSI was 0.453 at threshold 0.426. — [Leinonen et al. 2022](https://ar5iv.labs.arxiv.org/html/2203.10114) [fetched]
- Deep ensembles (independently initialized networks) improve accuracy and uncertainty estimates. — [Lakshminarayanan, Pritzel & Blundell 2017, arXiv:1612.01474](https://arxiv.org/abs/1612.01474) [not fetched]
- Snapshot ensembles collect models along one cyclic-learning-rate run, "for free". — [Huang et al. 2017, arXiv:1704.00109](https://arxiv.org/abs/1704.00109) [not fetched]
- Stochastic weight averaging averages weights along the SGD trajectory and finds wider optima that generalize better. — [Izmailov et al. 2018, arXiv:1803.05407](https://arxiv.org/abs/1803.05407) [not fetched]
- Bagging (bootstrap aggregation) reduces variance of unstable learners. — [Breiman 1996, Machine Learning 24:123–140, DOI 10.1007/BF00058655](https://doi.org/10.1007/BF00058655) [not fetched]
- Undersampling preserves ranking but shifts probabilities, so thresholds must be corrected. This is relevant because ensembles of undersampled bags (as in EasyEnsemble-style methods) are a standard imbalance tool. — [Dal Pozzolo et al. 2015](https://ieeexplore.ieee.org/document/7376606) [search]

### Inferences
- **Seed ensembles (already tried).** Keep 3 to 5 members. CPU cost is linear in members.
- **Bagging over station-days with negative undersampling.** Each bag gets all positives plus a different β=0.1 sample of negative days, with logits corrected by log β before averaging. This gives both seed and data diversity at roughly the cost of a single full-data model when β=0.1 and there are about 5 to 10 bags. **Verdict: implement now, combined with the undersampling work; it is the main use of the CPU saving.**
- **SWA.** About one line in PyTorch (`torch.optim.swa_utils`) at essentially zero cost. It can be combined with seeds. **Verdict: try now as a cheap variant.**
- **Snapshot ensembles.** These need a cyclic learning-rate schedule and add little over SWA plus seeds for a small model. **Verdict: skip.**
- **Ranking stability.** Measure, per LOWO fold, Spearman correlation and top-k overlap of row rankings between members (or between bootstrap retrains). If the ensemble raises between-member rank agreement on the top 1% of rows without lowering AP, report that as "stability", which judges value.
- **Thresholds not transferring.** This is expected when base rates differ by winter and pos_weight inflates probabilities. Options:
  - define the operating point as a fixed **alarm rate** (for example, top x% of station-hours) or a fixed false-alarm rate (which also matches the NWS matched-FAR comparison rule);
  - recalibrate on the calibration winter with Platt or isotonic and report reliability.

  Ensembling alone will not solve it.
- **Statistical power.** With about 45 events per winter, day-block bootstrap CIs on AP will be wide. Estimate the minimum detectable ΔAP from the bootstrap spread of the current model before running challengers. If it exceeds plausible gains, most challengers will be "not distinguishable", which is itself a reportable result.

### Gaps
- No meteorology source found on SWA or snapshot ensembles for rare-event nowcasting.
- No source found quantifying how seed variance compares with event-sampling variance for AP at about 50 events. The project can measure this directly: compare the seed spread of AP with the day-block bootstrap spread.
