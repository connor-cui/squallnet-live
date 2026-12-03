# Ranking and AP-targeted objectives vs likelihood training for extreme class imbalance (SquallNet-Live)

Research note, 2026-12-02. Scope: would learning-to-rank or AP/AUC-targeted losses raise pooled average precision (AP) for SquallNet-Live (237 positives in about 1.2 M station-hour rows, so a base rate near 2e-4; 18 to 61 positive rows per winter at 60 min), and how to keep probabilities calibrated.

Project numbers used for "expected gain here" come from the repo's own documents, not the web: development AP is about 0.04 to 0.05 at 60 min (v1 pooled 0.038; tuned LightGBM 0.042; default LightGBM 0.0065), seed noise is 0.0004 AP, the registered non-inferiority margin floor is 0.005 AP, and bootstrap AP in a quiet winter is biased by about +40 % (`docs/critiques/statistics_preregistration.md`, `docs/research/reports/Rare event forecast diagnostic metrics.md`).

Citation convention: links marked "(fetched)" were opened and read this session. Links marked "(from memory, not fetched)" are well-known references whose existence I am confident of, but I did not reopen them this session; check before quoting in a paper.

## Q1. LambdaRank / LambdaMART and LightGBM's lambdarank and rank_xendcg: how to frame station-hour classification as ranking, and is there evidence for rare-event detection?

### Takeaway
GBDT ranking objectives are cheap to try on CPU, but the natural query groupings (issue hour, storm day) do not match the endpoint. Pooled AP compares rows across hours and winters. A within-query ranking loss ignores cross-query order, and all-negative queries give LambdaRank zero gradient. Only a single whole-winter query matches pooled AP. For that case XGBoost's `rank:map` (LambdaMART on MAP with sampled pairs) fits better than LightGBM's NDCG-truncated `lambdarank`. I found no rare-event or weather study using these objectives.

### Cited Findings
- LightGBM `lambdarank` needs integer labels smaller than the length of `label_gain` (default gains 0,1,3,7,…). `lambdarank_truncation_level` (default 30) sets how many top positions training focuses on, and the docs suggest a value slightly above the k of the target NDCG@k. `lambdarank_norm` (default true) normalizes lambdas per query and "can help with unbalanced data". — [LightGBM Parameters (fetched)](https://lightgbm.readthedocs.io/en/latest/Parameters.html)
- LightGBM's docs say `rank_xendcg` (XE_NDCG_MART) "is faster than and achieves the similar performance as" lambdarank. Ranking needs query groups passed as `group=[sizes…]` with data sorted by query, and no minimum or maximum group size is documented. — [LightGBM Parameters (fetched)](https://lightgbm.readthedocs.io/en/latest/Parameters.html)
- In LightGBM's source, the LambdaRank pair loop runs over i in the top `truncation_level` positions (after sorting by current score) against every later j, and skips pairs with equal labels. So a query whose labels are all 0 contributes no gradients and no hessians. Its inverse max-DCG also stays 0. — [LightGBM `rank_objective.hpp` (fetched)](https://raw.githubusercontent.com/microsoft/LightGBM/master/src/objective/rank_objective.hpp)
- With `lambdarank_norm`, each pair's ΔNDCG is divided by (0.01 + |score difference|), and each query's lambdas are rescaled by log2(1+Σλ)/Σλ. — [LightGBM `rank_objective.hpp` (fetched)](https://raw.githubusercontent.com/microsoft/LightGBM/master/src/objective/rank_objective.hpp)
- LightGBM's `rank_xendcg` takes a softmax over each query's scores and builds a random target distribution from Φ = 2^label − U(0,1). Its cost is O(n) per query with no sort and no pair loop. All-zero-label queries are not skipped: they get gradients toward a random target. — [LightGBM `rank_objective.hpp` (fetched)](https://raw.githubusercontent.com/microsoft/LightGBM/master/src/objective/rank_objective.hpp)
- XGBoost supports `rank:map` (LambdaMART with a MAP-derived gradient) for 0/1 relevance. Its docs say that with enough effective pairs, matching objective to metric can in theory give higher MAP than `rank:ndcg`. `lambdarank_pair_method="mean"` samples `lambdarank_num_pair_per_sample` pairs per document ("can help the model generalize"), while `"topk"` builds about k×|query| pairs. Training needs a non-decreasing `qid` array. — [XGBoost learning-to-rank tutorial (fetched)](https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html)
- The LambdaRank/LambdaMART framework (λ-gradients = RankNet pairwise gradient × |Δmetric| of swapping the pair) is from Burges' overview. — [Burges 2010, MSR-TR-2010-82 (from memory, not fetched)](https://www.microsoft.com/en-us/research/publication/from-ranknet-to-lambdarank-to-lambdamart-an-overview/)
- XE-NDCG (the basis of `rank_xendcg`) is a cross-entropy listwise loss that bounds NDCG. — [Bruch, Wang, Bendersky, Najork 2019, "An Alternative Cross Entropy Loss for Learning-to-Rank", arXiv:1911.09798 (from memory, not fetched)](https://arxiv.org/abs/1911.09798)
- A RankLib bug report describes LambdaMART running out of memory on a single query of 68,491 documents. It is evidence that huge single queries strain some implementations, not a LightGBM limit. — [Lemur/RankLib bug 294 (search snippet only)](https://sourceforge.net/p/lemur/bugs/294)
- Searches for rare-event or meteorological use of LambdaMART or rank objectives found nothing. The closest weather loss-design work uses CSI- or FSS-based losses and weighted losses (see Q2/Q3).

### Inferences
- **Query = issue hour (all stations at one time).** At most about 237 of the roughly 3,600 winter hours per season hold any positive, so LambdaRank gets no gradient from the other hours. The surviving gradient teaches only which station is likeliest this hour. Pairwise (σ(s_i − s_j)) and softmax losses are unchanged by adding a constant to every score in a query. So the loss never penalizes ranking a quiet hour above a squall hour, which is exactly what pooled AP punishes. This mismatch is structural, and I expect the hour grouping to lower pooled AP relative to log-loss. Trees still share structure across hours, so the "when" signal would come only indirectly.
- **Query = storm day or event-day cluster.** This has the same cross-query blindness, plus selection bias if only days with events are kept.
- **Query = one whole winter (or the whole training set).** This matches pooled AP. LightGBM `lambdarank` would then cost about truncation_level × n pair evaluations plus an O(n log n) sort per iteration. At the default truncation of 30 that is about 36 M pair operations per iteration, which is feasible on CPU. But NDCG@30 rewards only the top 30 or so slots, while AP over 237 positives needs depth in the hundreds to thousands, and a truncation of 1,000+ makes the cost roughly 1 B pair operations per iteration. XGBoost `rank:map` with `pair_method="mean"` (O(n × pairs_per_sample)) is the better-matched and cheaper option. Expect few effective pairs, though: only pairs with one of 237 positives carry information.
- In GBDT log-loss, the hessian p(1−p) is about 1e-4 on rare-event rows, so LightGBM's `min_sum_hessian_in_leaf` and `min_data_in_leaf` constraints interact with imbalance. Part of any gain a ranking objective shows may really be a change in effective leaf regularization, which tuning can also deliver. This is an inference from the objective's form. I did not test it.
- Expected gain here: small and uncertain, probably within the ±0.005 AP margin and well inside fold-to-fold noise. Risk of a loss for the hour/day framings. CPU: easy. Novelty for weather: high, since no precedent was found, but novelty without evidence is not a reason to adopt it before the freeze.

### Gaps
- No published comparison of LambdaMART/`rank:map` vs log-loss GBDT on tabular data with base rates near 1e-4.
- Whether LightGBM has an undocumented practical limit for a single 1.2 M-row query was not verified. The docs state no limit.
- How `lambdarank_norm`'s division by |score difference| behaves when one query holds 1.2 M nearly tied negatives was not found anywhere.

## Q2. Differentiable AP surrogates (AP-Loss, Smooth-AP, SOAP/LibAUC) and AUC maximization: do they beat cross-entropy when positives are extremely rare, and what do they need?

### Takeaway
SOAP (Qi et al. 2021) is the only AP method with convergence guarantees designed for small minibatches. It reports large AUPRC gains over cross-entropy (CE), focal loss and AUC maximization on rare-positive image and graph data, including a 0.2 %-positive set. Those gains come from deep nets that were CE-pretrained and then fine-tuned, against CE baselines that sat near the base rate. The results are unstable across architectures. None comes from tabular data or from a strong GBDT/likelihood baseline. SOAP also needs per-positive state, sample indices and a sampler that puts positives in each batch. For a 237-positive problem it is a plausible fine-tuning experiment for the neural hazard model, not an expected win.

### Cited Findings
- SOAP maximizes AP, "an unbiased point estimator of AUPRC", cast as a two-level stochastic compositional problem. The authors call it the first AUPRC optimizer with provable convergence. — [Qi, Luo, Xu, Ji, Yang, NeurIPS 2021 (fetched abstract)](https://proceedings.neurips.cc/paper/2021/hash/0dd1bc593a91620daecf7723d2235624-Abstract.html); [arXiv:2104.08736 (fetched PDF)](https://arxiv.org/abs/2104.08736)
- SOAP keeps a moving-average estimator u for every positive example and draws a batch B+ of positives each iteration. In experiments "we use a data sampler which samples a few positive examples (e.g., 2) and some negative examples per iteration". The same sampler was used for all baselines. The surrogate is a margin loss (squared hinge by default in LibAUC), and scores pass through a sigmoid. — [Qi et al. 2021, §3–4 (fetched PDF)](https://arxiv.org/abs/2104.08736)
- The paper says earlier AP-surrogate methods (MinMax, Smooth-AP, FastAP) "are sensitive to the mini-batch size … and usually require a large mini-batch size", while SOAP is "not sensitive to batch size" and gains more as imbalance grows. — [Qi et al. 2021 (fetched PDF)](https://arxiv.org/abs/2104.08736)
- Two-stage training: for every method except CE, the network was initialized from a CE-pretrained model with the last layer re-initialized. The authors "consistently observe that this strategy … improve[s] the final performance of our method and baselines". — [Qi et al. 2021, §4.1 (fetched PDF)](https://arxiv.org/abs/2104.08736)
- Results (test AUPRC, mean ± sd):
  - HIV (3.51 % positives, GINE): CE 0.277, focal 0.318, AUC-M 0.300, SmoothAP 0.269, SOAP 0.339.
  - MUV (0.20 % positives): CE 0.0017–0.0025 across three GNNs, against SOAP 0.0254 ± 0.0261 (GINE), 0.3352 ± 0.0008 (MPNN) and 0.0236 ± 0.0038 (ML-MPNN). Focal loss reached 0.004–0.028 on MUV.
  - Kaggle Melanoma (1.72 % positives, ResNet18/34): CE 0.070/0.058, AUC-M 0.101/0.097, Smooth-AP 0.198/0.279, SOAP 0.262/0.315.

  — [Qi et al. 2021, Tables 2–3 (fetched PDF)](https://arxiv.org/abs/2104.08736). (Table 1, CIFAR, was misaligned in text extraction and is not quoted.)
- The same paper notes "the AUROC maximization (AUC-M) does not necessarily optimize AUPRC". — [Qi et al. 2021 (fetched PDF)](https://arxiv.org/abs/2104.08736)
- LibAUC (Yuan et al., KDD 2023, DOI 10.1145/3580305.3599861) implements these "X-risk" losses with "dynamic mini-batch losses and controlled data samplers". It argues that standard ERM-style minibatch training of such losses "may fail to converge or need very large mini-batches". — [LibAUC paper, arXiv:2306.03065 (search result)](https://arxiv.org/abs/2306.03065); [PyPI `libauc` (search result)](https://pypi.org/project/libauc)
- In LibAUC's API, `AveragePrecisionLoss` requires `data_len` and the index of every sample ("we need to track index for each sample in the training dataset"), with defaults gamma=0.9, margin=1.0 and a squared-hinge surrogate. `meanAveragePrecisionLoss` has a `top_k` option (mAP@k). `AUCMLoss` v2 "requires the use of `DualSampler`". pAUC losses (one-way and two-way partial AUC) also exist. — [LibAUC losses API (fetched)](https://docs.libauc.org/api/libauc.losses.html)
- AP-Loss (Chen et al., CVPR 2019) recasts one-stage detector classification as ranking. It optimizes AP through a perceptron-style "error-driven update" because AP is non-differentiable. Its setting is object detection, with many anchors per image. — [Chen et al. 2019, CVPR (search result)](https://openaccess.thecvf.com/content_CVPR_2019/html/Chen_Towards_Accurate_One-Stage_Object_Detection_With_AP-Loss_CVPR_2019_paper.html); [arXiv:1904.06373](https://arxiv.org/abs/1904.06373)
- Smooth-AP (Brown, Xie, Kalogeiton, Zisserman, ECCV 2020) replaces AP's rank indicator with a sigmoid. It was built for large-scale image retrieval benchmarks (SOP, VehicleID, iNaturalist, VGGFace2, IJB-C). — [arXiv:2007.12163 (fetched abstract)](https://arxiv.org/abs/2007.12163)
- AUC maximization at scale (deep AUC margin loss, "AUC-M") comes from Yuan et al. — [Yuan, Yan, Sonka, Yang, ICCV 2021, "Large-scale Robust Deep AUC Maximization", arXiv:2012.03173 (from memory, not fetched)](https://arxiv.org/abs/2012.03173)
- A convective-initiation nowcasting paper notes AUC is "considered overly optimistic and less informative for rare event predictions" because it weighs positives and negatives equally. That favours AP over AUC as an objective as well as a metric. — [arXiv:2310.16015 (search snippet only)](https://arxiv.org/pdf/2310.16015)

### Inferences
- The CE baselines on MUV scored about the 0.2 % base rate, meaning CE models that ranked no better than chance. SquallNet's likelihood models already reach roughly 100–250× the base rate (AP about 0.04 against about 2e-4). The literature gains measure recovery from a collapsed CE baseline. They are not evidence of gains over a working likelihood model.
- SOAP's spread on MUV (0.025 vs 0.335 across architectures; sd as large as the mean for GINE) shows how volatile AP optimization is with few positives. SquallNet has about 18–61 positive rows per winter, so expect similar variance. Gains must clear the 0.005 AP margin and fold noise, and they must be checked across all leave-one-winter-out folds, not one split.
- An AP surrogate focuses gradient on the hardest negatives ranked above each positive. With 237 positives, the model can memorize which few negatives outrank each positive. Overfitting risk exceeds that of log-loss, which spreads signal over every row.
- Feasibility here: the hazard model is a small PyTorch net. Each positive holds a two-element u state (237 × 2 floats), and sample indices are easy to carry. A positive-oversampling sampler at about 2 positives per batch is standard PyTorch. RAM and CPU are fine. The SquallNet version of the paper's recipe is: pretrain with the survival likelihood (the current v1), then fine-tune the head with SOAP on the hazard-derived event probability for one horizon. AP surrogates are defined on one score per row, so a 0–3 h hazard curve needs either one horizon's cumulative probability or a sum of per-horizon APs (inference).
- Expected gain: uncertain, plausibly 0 to +0.01 AP, with a real chance of loss. Novelty for weather: high (no precedent found). Risk: moderate, from tuning burden, variance and calibration loss (Q4).

### Gaps
- No tabular benchmark found comparing SOAP/LibAUC losses against tuned log-loss GBDTs or MLPs at base rates of 1e-3 or below.
- The number of test positives in MUV's third task (which drives the variance) was not checked.
- I did not verify what the LibAUC KDD 2023 paper reports about batch-size sensitivity in numbers. The claim above is from its abstract.

## Q3. Focal loss and class-balanced loss vs plain likelihood for ranking: empirical results on tabular rare events, and why likelihood training often already ranks well

### Takeaway
For strong, consistent learners (GBDTs, well-specified regression), the evidence is that reweighting or rebalancing does not improve discrimination and damages calibration. Focal and class-balanced losses help mainly deep nets whose CE training collapses or overfits. A strictly proper loss such as log-loss already targets the true conditional probability, and any monotone transform of that probability is optimal for AP. So the case for focal or balanced losses here is about finite-sample capacity allocation, not principle.

### Cited Findings
- Across 73 datasets, balancing (SMOTE and similar) helped weak classifiers, but "best prediction quality is generally achieved by using a strong consistent classifier, and balancing is neither required nor beneficial". The authors note that XGBoost, CatBoost and LightGBM optimize log-loss by default. — [Elor & Averbuch-Elor 2022, "To SMOTE, or not to SMOTE?", arXiv:2201.08528 (search result)](https://arxiv.org/abs/2201.08528)
- That study was criticized for encoding categorical variables ordinally (which hurts SMOTE) and for leaving out undersampling and deep oversampling. — [arXiv:2402.03819 (search result)](https://arxiv.org/pdf/2402.03819)
- In logistic and ridge models (ovarian cancer case study plus simulation), random under- and oversampling and SMOTE "did not result in higher areas under the ROC curve" and produced poor calibration, with strong overestimation of minority-class risk. — [van den Goorbergh et al. 2022, JAMIA 29(9):1525–1534, doi:10.1093/jamia/ocac093 (search result)](https://pmc.ncbi.nlm.nih.gov/articles/PMC9382395)
- A follow-up with ML models found that models built without imbalance correction "consistently had equal or better calibration" across scenarios. — [Carriero et al., arXiv:2404.19494; Statistics in Medicine 2025 (search result)](https://arxiv.org/html/2404.19494v1)
- Focal loss (Lin et al. 2017) down-weights easy examples by (1−p)^γ. It was introduced for dense object detection, where easy background anchors swamp the gradient. — [Lin, Goyal, Girshick, He, Dollár 2017, arXiv:1708.02002 (from memory, not fetched)](https://arxiv.org/abs/1708.02002)
- Class-balanced loss reweights by the inverse "effective number of samples". — [Cui et al. 2019, CVPR, arXiv:1901.05555 (from memory, not fetched)](https://arxiv.org/abs/1901.05555)
- In SOAP's benchmarks, focal and class-balanced CE beat CE on HIV and MUV but trailed SOAP. On Melanoma, focal (0.055/0.066) was no better than CE (0.070/0.058). — [Qi et al. 2021, Tables 2–3 (fetched PDF)](https://arxiv.org/abs/2104.08736)
- For deep classifiers that are overconfident under CE, focal loss gives better calibration than CE, Brier loss or MMCE, and combines well with temperature scaling. — [Mukhoti et al., NeurIPS 2020 (search result)](https://neurips.cc/virtual/2020/poster/18824); [paper PDF](https://papers.neurips.cc/paper_files/paper/2020/file/aeb7b30ef1d024a76f21a1d40e30c302-Paper.pdf)
- In weather ML, a Mediterranean heavy-rainfall study found "only balanced loss functions provide results insensitive to rare event frequency". It was judged on the Peirce Skill Score, a threshold metric, not AP. — [Pujol et al. 2025, arXiv:2503.24216 (fetched abstract)](https://arxiv.org/abs/2503.24216)
- Reweighting a class by w is equivalent, under a correctly specified model, to moving the decision threshold, so the original probabilities can be recovered by a prior-shift (intercept/logit offset) correction. — [Elkan 2001, "The Foundations of Cost-Sensitive Learning", IJCAI (from memory, not fetched)](https://cseweb.ucsd.edu/~elkan/rescale.pdf)

### Inferences
- Why likelihood already ranks well: AP is maximized by any score that is a strictly increasing function of P(y=1|x). Log-loss is strictly proper, so with enough capacity and data its minimizer is P(y=1|x) itself, and AP-targeted losses have nothing to add in that limit. Gains come only from misspecification or finite capacity, where log-loss spends effort fitting tiny probabilities among the easy negatives that AP ignores. Focal loss and AP surrogates both redirect that effort to the confusable top of the ranking.
- Focal loss's γ down-weights confident predictions on both classes. With 237 positives, it also down-weights well-predicted positives, shrinking an already small signal. The project's existing `pos_weight` experiment (fold results in `docs/research/reports/Rare event forecast diagnostic metrics.md`) is the cheap local test of the "balanced" family. Focal loss is a one-line variant of it.
- For LightGBM, `scale_pos_weight` / `is_unbalance` and a focal objective (custom gradient/hessian) cost almost nothing on CPU. Expected AP gain is near zero by the Elor and van den Goorbergh evidence. Calibration damage is fixable afterwards with Platt or a logit offset.
- Expected gain here: none to small. Risk: low if recalibrated afterwards. Novelty: low (weighted and focal losses are already common in weather ML).

### Gaps
- No tabular study with base rates near 1e-4 measuring AP (not AUC or threshold metrics) under focal vs plain log-loss for GBDTs.
- Whether focal loss specifically (as opposed to resampling) changes GBDT AP on tabular rare events was not found.

## Q4. Combining a ranking objective with calibration: two-stage, multi-objective, and calibration damage from ranking losses

### Takeaway
Ranking losses are not scale-calibrated by design: pairwise and listwise losses are blind to shifts within a query, and AP surrogates are unaffected by any monotone rescaling. Their scores need a calibrator afterwards. A one-parameter-pair Platt fit preserves AP exactly. Isotonic regression can create ties that change AP and overfits with about 60 calibration positives. The literature's preferred fix is a combined regression-plus-ranking loss (Sculley 2010; regression-compatible ranking, Bai et al.). That keeps calibration close to the likelihood model while giving the ranking a nudge.

### Cited Findings
- Combined Regression and Ranking (CRR) optimizes both objectives at once and "often achieves performance equivalent to the best of both ranking-only and regression-only approaches". — [Sculley, KDD 2010, pp. 979–988, doi:10.1145/1835804.1835928 (search result; full text not read)](https://bibtex.github.io/KDD-2010-Sculley.html)
- Learning-to-rank scores are "not scale-calibrated by design". Simply adding a regression loss to a ranking loss is a compromise, because the two "are not necessarily compatible". Regression-compatible ranking (RCR) is proved to align the two, focuses on binary relevance, gets the best or competitive regression and ranking metrics on public LTR benchmarks, and was deployed in YouTube Search pCTR. This is an arXiv preprint (v2, August 2023), and the page lists no peer-reviewed venue. — [Bai et al., arXiv:2211.01494 (fetched abstract)](https://arxiv.org/abs/2211.01494)
- In survival analysis, DeepHit's added ranking term buys concordance at a calibration cost (details in Q5). — [Kvamme, Borgan, Scheel 2019, JMLR 20(129) (fetched PDF)](https://jmlr.org/papers/v20/18-424.html)
- In SOAP experiments, the AP-maximizing methods put a sigmoid on the score, but the paper reports only AUPRC, with no calibration metric. — [Qi et al. 2021 (fetched PDF)](https://arxiv.org/abs/2104.08736)
- Imbalance corrections lead to overestimated minority-class probabilities. — [van den Goorbergh et al. 2022 (search result)](https://pmc.ncbi.nlm.nih.gov/articles/PMC9382395)

### Inferences
- **Two-stage (rank model, then Platt on the 2023–24 calibration winter).** Platt is a strictly increasing map, so it leaves AP untouched and fixes the scale only if the ranking score is roughly linear in log-odds. Ranking losses give no reason to expect that. A ranking score trained to separate only the top may be flat or wildly nonlinear in log-odds lower down, and then Platt's Brier skill can turn negative. The default LightGBM already shows negative Platt-calibrated Brier skill (`docs/research/reports/Rare event forecast diagnostic metrics.md`). Use a monotone spline or beta calibration if Platt misfits. Avoid isotonic regression with about 60 positives (ties, overfitting).
- **Multi-objective (log-likelihood + λ × AP surrogate, λ small).** This is the safest way to test AP-targeting in the hazard model. The likelihood term anchors scale and the survival structure, and the AP term reshapes the top. λ is chosen on development winters only, and the holdout rule is untouched. This mirrors DeepHit's α and Sculley's CRR.
- **Early stopping on validation AP (already done for LightGBM)** is itself a light form of metric targeting with no calibration cost. Part of what a ranking loss would add may already be captured.
- Calibration damage is the main risk for a project that reports reliability and Brier skill as well as AP. Any ranking-loss model should be reported with and without recalibration, and only after the protocol is pre-registered.

### Gaps
- I did not read Sculley 2010's full text, so its calibration results are known only through Bai et al.'s summary.
- No study found on calibrating LambdaMART or SOAP outputs for rare-event probabilities specifically.

## Q5. Interaction with a survival/hazard structure: hazard-model analogues (concordance optimization, DeepHit ranking loss)

### Takeaway
The hazard-model analogue exists: DeepHit adds a pairwise ranking loss to the discrete-time likelihood, and concordance-index optimization is older (Raykar et al. 2007). The best evidence (Kvamme et al. 2019) is that the ranking term raises concordance but gives the worst calibration (integrated Brier score and log-likelihood). A 2026 benchmark finds that the C-index cannot separate models even when tuning on a loss built to improve it. Concordance is also the wrong target here: it is AUC-like over pairs, while the endpoint is AP at fixed horizons.

### Cited Findings
- DeepHit (Lee, Zame, Yoon, van der Schaar, AAAI 2018, doi:10.1609/aaai.v32i1.11842) trains with a loss that combines the log-likelihood and a ranking term "that exploits both survival times and relative risks", motivated by the time-dependent C-index. — [AAAI proceedings (search result)](https://ojs.aaai.org/index.php/AAAI/article/view/11842); [code](https://github.com/chl8856/DeepHit)
- Kvamme et al. use DeepHit's ranking loss Σ D_i 1{T_i<T_j} exp((Ŝ(T_i|x_i) − Ŝ(T_i|x_j))/σ), combined convexly with the NLL by α. "As we do hyperparameter tuning based on the concordance, we see that α tends towards smaller values, which results in excellent discriminative performance at the cost of poorly calibrated survival estimates." DeepHit had the best concordance but the worst integrated Brier score and binomial log-likelihood in three of four datasets. — [Kvamme, Borgan, Scheel 2019, JMLR 20(129):1–30, arXiv:1907.00825 (fetched PDF)](https://arxiv.org/abs/1907.00825)
- Kvamme et al.'s likelihood-based Cox-Time method had the best integrated Brier score and log-likelihood "while still providing a decent concordance". — [Kvamme et al. 2019 (fetched PDF)](https://arxiv.org/abs/1907.00825)
- A 2026 study across 20 tabular and 3 pathology datasets found the C-index (not a proper scoring rule) "does not separate models", even when tuning on the loss designed to improve it. The best Brier score came from a cumulative-incidence loss with censoring weighting. — [Alberge, Varoquaux, Abécassis, arXiv:2610.23322, Oct 2026 (fetched abstract)](https://arxiv.org/abs/2610.23322)
- Concordance-index optimization by maximizing smooth lower bounds of the C-index. — [Raykar, Steck, Krishnapuram, Dehing-Oberije, Lambin 2007, "On Ranking in Survival Analysis: Bounds on the Concordance Index", NeurIPS 20 (from memory, not fetched)](https://papers.nips.cc/paper/2007/hash/33e8075e9970de0cfea955afd4644bb2-Abstract.html)
- A search snippet (from a later paper, not the 2026 abstract) states DeepHit's ranking penalty makes its loss improper. I could not confirm this in a source I read, so it stays unverified.

### Inferences
- The SquallNet hazard model already gives per-horizon cumulative event probabilities, which a horizon-specific AP surrogate (SOAP) or DeepHit-style pairwise term could act on. A DeepHit-style term compares event-time orderings, but the endpoint is "event within the horizon h" at fixed issue times. A horizon-specific AP term on F(h|x) matches better than a C-index term.
- Pairing onsets against all non-onset rows at a fixed horizon makes the DeepHit term an AUC loss. Qi et al. show AUC maximization does not necessarily raise AUPRC (Q2), so a C-index-style term is the weakest option for an AP endpoint.
- Expected gain: low. Calibration risk: documented (Kvamme). Novelty: moderate (a ranking-augmented hazard nowcast is new in weather, but the method is old in survival analysis).

### Gaps
- No study found combining a discrete-time hazard likelihood with an AP (rather than concordance) term.
- The full text of arXiv:2610.23322 was not read, so its loss-by-loss discrimination numbers are unknown.

## Q6. Per-method summary: evidence, expected gain here, CPU feasibility, risk, novelty, verdict

### Takeaway
Nothing in the literature shows that ranking or AP-targeted objectives beat a working likelihood model at a base rate near 1e-4 on tabular data. The positive results come from deep image and graph models with collapsed CE baselines. The best-value experiments are cheap, low-risk ones on development winters: XGBoost `rank:map` on a whole-winter query, and likelihood + λ·SOAP fine-tuning of the hazard head, each with Platt recalibration and pre-registered comparison against the tuned LightGBM. None belongs on the critical path before the freeze.

### Cited Findings
- Evidence base per method: [Qi et al. 2021](https://arxiv.org/abs/2104.08736) (SOAP vs CE, focal, CB-CE, AUC-M, Smooth-AP, FastAP, MinMax); [Kvamme et al. 2019](https://arxiv.org/abs/1907.00825) (ranking term vs calibration); [Elor & Averbuch-Elor 2022](https://arxiv.org/abs/2201.08528) and [van den Goorbergh et al. 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9382395) (rebalancing does not raise discrimination); [XGBoost LTR docs](https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html) and [LightGBM params](https://lightgbm.readthedocs.io/en/latest/Parameters.html) and [source](https://raw.githubusercontent.com/microsoft/LightGBM/master/src/objective/rank_objective.hpp) (mechanics); [Bai et al.](https://arxiv.org/abs/2211.01494) and [Sculley 2010](https://bibtex.github.io/KDD-2010-Sculley.html) (calibrated ranking).
- Weather precedent: loss-design work in atmospheric science centres on spatially enhanced and verification-score losses (CSI, FSS, Brier with spatial filters) and weighted losses. No AP or LTR objectives were found. — [Lagerquist & Ebert-Uphoff 2022, AIES, doi:10.1175/AIES-D-22-0021.1 (search result)](https://arxiv.org/abs/2203.11141); [Ebert-Uphoff et al. 2021, CIRA guide to custom loss functions, arXiv:2106.09757 (search result)](https://arxiv.org/abs/2106.09757); [Pujol et al. 2025](https://arxiv.org/abs/2503.24216)

### Inferences
Summary table (gains in pooled AP at 60 min, against a development AP of about 0.04; the margin floor is 0.005):

| Method | Evidence for AP gain at ~1e-4 tabular | Expected gain here | CPU / 5.8 GB feasible | Main risk | Novelty (weather) | Verdict |
|---|---|---|---|---|---|---|
| LightGBM `lambdarank`, query = issue hour or storm day | None. Structural mismatch with pooled AP; all-negative queries get no gradient | Negative to 0 | Yes | Loses the across-hour signal; scores not comparable across hours | High | Reject |
| LightGBM `lambdarank` / `rank_xendcg`, query = whole winter | None | 0 to small | Yes at truncation 30; slow at truncation of 1,000+ | NDCG@k targets only the top; random XE targets for negatives | High | Low priority |
| XGBoost `rank:map`, one query per winter, `pair_method=mean` | None direct. The docs say matching metric and objective can help | 0 to +0.005 (guess) | Yes, O(n × pairs) | Few effective pairs (237 positives); needs recalibration | High | Optional dev-winter experiment |
| SOAP / LibAUC AP loss, fine-tuning the hazard head after likelihood pretraining | Deep image and graph only; large gains over collapsed CE; high variance at 0.2 % | Uncertain, about 0 to +0.01 | Yes (small net, 237×2 state, positive sampler) | Variance, overfitting few positives, calibration loss | High | Best of the ranking options; only as likelihood + λ·AP, after the freeze or as a retrospective challenger |
| Smooth-AP / FastAP / MinMax / AP-Loss | Weaker than SOAP in Qi et al.; batch-size sensitive | ≤ SOAP | Large batches strain RAM | Unstable at small batch | Medium | Skip (dominated by SOAP) |
| AUC-M / pAUC (LibAUC) | AUC-M does not necessarily raise AUPRC (Qi et al.) | About 0 | Yes | Optimizes the wrong metric | Medium | Skip, except maybe a top-weighted one-way pAUC |
| Focal / class-balanced / `pos_weight` | Rebalancing does not raise discrimination for strong learners; damages calibration | About 0 | Trivial | Calibration (fixable) | Low | Already covered by the `pos_weight` test; recalibrate if used |
| DeepHit-style C-index ranking term in hazard loss | Raises concordance, worst Brier and log-likelihood (Kvamme) | About 0 for AP | Yes | Calibration loss; C-index ≠ AP | Medium | Reject |
| Combined likelihood + ranking (CRR / RCR-style) | Matches the best of both in LTR benchmarks; not tested on rare events | Small | Yes | Extra hyperparameter λ | Medium-high | Preferred form for any ranking experiment |

- Fair-test implications: any of these is a model-selection choice, so it must be chosen on development winters with folds and pre-registered before scoring. The holdout and live season stay untouched, and the frozen live model cannot change. These experiments fit only as retrospective or challenger results.
- The most informative cheap diagnostic is probably not a new loss. Check whether v1's and the tuned LightGBM's errors sit at the top of the ranking (high-scoring false alarms) or in missed positives deep in the list. Only the first is what AP-targeted losses fix. This is an inference; I did not run it.

### Gaps
- No meteorology paper found that trains with AP, AUC, LambdaMART or SOAP-type objectives. That absence makes the idea novel but leaves no field-specific evidence.
- Gains of the size of "+0.005 AP" in the table are reasoned guesses from the cited evidence and project noise levels, not measured values.
