# Evaluation design limits for a small-sample rare-event forecast study, and how to keep confirmatory tests credible

Scope: SquallNet-Live. About 45 onsets per winter, 5 development winters (2020–21 to 2024–25), a 2025–26 holdout scored once, and the 2026–27 live season. Project facts used below come from the repo, read on 2026-12-02:
- `results/freeze_basis_review.md`: development AP at 60 min, 2023–25 pooled. v1 0.040, SSP 0.0055, HRRR VIS ≈ 0.0001–0.0002, no skill ≈ 0.00007.
- `results/challengers/protocol.md`: one winter's paired AP interval against the SSP was "about 0.09 wide". Seed-noise margin m = max(0.005, seed difference). Holm within each round.
- `results/diagnostics/analysis_dev.md`: v1 per-winter AP at 60 min ranges 0.039–0.068 (sd 0.011). Pooled out-of-fold AP is about 0.038. A strictly monotone calibrator raised pooled AP "because the folds combine better".
- `docs/stages.md`: the primary endpoint for the holdout and the live season is the paired AP CI at 60 min against the SSP and the three HRRR VIS baselines.

Source notes:
- Items marked **[not fetched]** are standard references cited from background knowledge. The bibliographic details are believed correct but were not opened in this session; check them before they appear in anything judges see.
- Items marked **[UNVERIFIED]** could not be confirmed at all.
- Numbers marked **(inference)** are my own back-of-envelope calculations, not results from a source.

---

## 1. Forking paths and the post-hoc endpoint switch: how to report it, and is preregistering before the holdout enough?

### Takeaway
The holdout test of AP at 60 min stays a valid confirmatory test, because the endpoint, comparators, test and alpha were fixed before anyone looked at the holdout. The switch does not inflate that test's type I error. What the switch does is make every development winter, and especially the G2 winter that suggested AP, exploratory evidence only. It also has to be reported openly, with the date, the reason and the original endpoint's result. Clinical-trial norms (CONSORT item 6b, COMPare) treat an undeclared switch as misreporting and a declared, reasoned switch as acceptable.

### Cited Findings
- **Gelman & Loken (2013).** Researcher degrees of freedom create a multiple-comparisons problem even when only one analysis is run and the hypothesis came first, because the choice of analysis depends on the data. — [Gelman & Loken 2013, "The garden of forking paths"](http://www.stat.columbia.edu/~gelman/research/unpublished/p_hacking.pdf) (abstract confirmed via [bibbase](https://bibbase.org/network/publication/gelman-loken-thegardenofforkingpathswhymultiplecomparisonscanbeaproblemevenwhenthereisnofishingexpeditionorphackingandtheresearchhypothesiswaspositedaheadoftime-2013). A second URL, `.../forking.pdf`, also circulates; I didn't check which one resolves.)
- **Simmons, Nelson & Simonsohn (2011).** Undisclosed flexibility in data collection and analysis lets researchers present almost anything as significant. Combining four common flexibilities raised the false-positive rate from the nominal 5% to roughly 61% in their simulations. — Simmons et al. 2011, *Psychological Science* 22:1359–1366, [doi:10.1177/0956797611417632](https://doi.org/10.1177/0956797611417632) **[not fetched; the ~61% figure is from memory and should be checked]**
- **Nosek et al. (2018).** Preregistration means defining the questions and analysis plan before observing the outcomes. It separates confirmatory research, which tests hypotheses, from exploratory research, which generates them. The paper also covers imperfect cases, such as preexisting data. — [Nosek et al. 2018, PNAS 115:2600–2606](https://pmc.ncbi.nlm.nih.gov/articles/PMC5856500)
- **Nosek et al.'s reply to Ledgerwood.** Every preregistered prediction needs an analysis plan that says how the prediction will be evaluated. — [PNAS exchange, PMC6233068](https://pmc.ncbi.nlm.nih.gov/articles/PMC6233068)
- **CONSORT 2010 item 6b.** Authors must report "any changes to trial outcomes after the trial commenced, with reasons". The adaptive-design extension (ACE) narrows this to *unplanned* changes. — [CONSORT 2010 statement (PMC2844940)](https://pmc.ncbi.nlm.nih.gov/articles/PMC2844940); [ACE extension table (PMC7298968)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7298968/table/Tab2)
- **COMPare (Goldacre et al. 2019, *Trials* 20:118).** Every trial published in five top journals over six weeks in 2015 was checked against its protocol or registry entry. 67 trials were assessed, and the title reports 58 misreported trials. Journals mostly did not engage positively with correction letters. The background literature they cite puts the median share of trials with a primary-outcome discrepancy at 31%. — [Goldacre et al. 2019, Trials 20:118](https://link.springer.com/content/pdf/10.1186/s13063-019-3172-3.pdf); [COMPare project page](https://bennett.ox.ac.uk/trialstracker/compare)
- **COMPare qualitative follow-up (*Trials* 20:124).** Editors and trialists widely misunderstood correct outcome reporting under CONSORT. — [Trials 20:124](https://link.springer.com/article/10.1186/s13063-019-3173-2)
- **Hamill (1999).** For the scientific case for the switch, independent of what the data showed: comparing two forecasts on 2×2 contingency metrics such as CSI is confounded by differences in frequency bias. Bias effects must be removed or minimized before differences can be tested. — Hamill 1999, *Weather and Forecasting* 14:155–167 (abstract via [scilit](https://scilit.com/publications/633e10aec0d8ada3f6437c02188e8c0a); the frequency-bias point is cited in [Accadia et al./NOAA report](https://repository.library.noaa.gov/view/noaa/28479/noaa_28479_DS1.pdf); volume and pages are **[not fetched]**)
- **The repo's own diagnosis.** v1's max-CSI threshold moved 13.6-fold between winters, and chasing it lost about half the CSI. The G2 failure was therefore largely a threshold-transfer problem, not a ranking problem. — `results/diagnostics/analysis_dev.md` (project file)

### Inferences
- **What the switch costs.**
  - The G2 winter (2024–25) and the other development winters now count only as the reason for the new hypothesis.
  - "AP excluded zero on 2024–25" must not be presented as supporting evidence. It is the observation that prompted the endpoint, and the textbook forking-paths case.
  - The holdout and live season are the only data that can confirm it.
- **Is preregistering before the holdout enough?** For the type I error of the holdout test, yes, under four conditions:
  - (a) the holdout was never used for any choice: model, calibrator, threshold, endpoint, comparator set or horizon;
  - (b) the registration fixes the endpoint, horizon (60 min), comparators, resampling unit, number of resamples, alpha, sidedness and decision rule (for example "beats all four" vs "beats any");
  - (c) the registration is timestamped in a way an outsider can verify;
  - (d) the original endpoint (CSI at max-CSI threshold) is also reported on the holdout as a pre-declared secondary, so a reader can see both.
- **Where it falls short.** It does not answer the "program-level" forking-paths critique: the project tried CSI, failed twice, then moved to a metric it had seen succeed. The answer is full disclosure, a sound non-data reason (Hamill 1999 frequency bias; threshold non-transfer), and letting the holdout decide.

**Recommendations**

| # | Practice | Evidence | Why it matters here | Cost | Verdict |
|---|---|---|---|---|---|
| 1a | A one-page "deviation log" in the paper and poster: the date of each gate failure, the date the AP endpoint was registered, the commit hash, and the reason. Use CONSORT 6b wording: "changed after the study started, with reasons". | CONSORT 6b; COMPare | Judges who know COMPare will look for exactly this. Disclosing turns a weakness into evidence of rigor. | 1 h | **Do** |
| 1b | Report CSI at the max-CSI threshold, and at bias 3, on the holdout as pre-declared secondaries next to AP. | CONSORT 6b; Gelman & Loken | Shows the result doesn't depend on which endpoint was picked. If CSI also fails, the honest story is "ranks well, threshold transfer is the open problem". | Already coded | **Do** |
| 1c | Get an external timestamp for the holdout and live protocol before scoring. Options: an OSF registration (free), or a Zenodo deposit of the protocol file with its sha256. | Nosek et al. 2018 | Local git hashes can be rewritten. An external, dated record is what makes "registered before" checkable. Publishing anything needs Connor's OK. | 30 min | **Do (ask Connor first)** |
| 1d | Never describe development-winter CIs as "significant". Call them "development estimates". | Nosek et al. 2018, confirmatory vs exploratory | Prevents a judge from counting the endpoint-selection winter twice. | none | **Do** |
| 1e | Cite Hamill (1999) on frequency bias as the methodological reason AP is the better primary endpoint, while stating plainly that the switch was made after G2 failed. | Hamill 1999 | Gives a reason that doesn't depend on the data, without hiding the timing. | none | **Do** |

### Gaps
- I did not fetch the CONSORT Explanation & Elaboration text on what counts as an acceptable reason for 6b.
- I found no forecast-verification paper that addresses endpoint switching after a failed gate. The guidance here is carried over from clinical trials and psychology.
- I did not confirm the Registered Reports (Chambers / Center for Open Science) rules on Stage-2 deviations in this session.

---

## 2. Multiplicity across sequential rounds: per-round Holm vs family-wide control, alpha spending, development as exploratory

### Takeaway
Holm within each round controls the family-wise error rate (FWER) for that round only. Two Holm rounds plus an uncorrected section-8 comparison give an experiment-wide FWER of up to about 10–15%. That is acceptable only because all of it is labeled exploratory and feeds only a shadow model, which is scored retrospectively. The confirmatory family should be tiny and fixed in advance:
- the holdout primary, as an intersection-union "beats all four" claim, which needs no alpha adjustment;
- the live-season primary, linked to the holdout by fixed-sequence (hierarchical) testing or a pre-specified combined test.

Alpha spending is needed only if there will be interim significance looks during the live season.

### Cited Findings
- **Wilks (2016).** Testing many gridpoints, each at its own level without adjustment, is "statistically unprincipled" and routinely overstates results. He recommends false-discovery-rate control. — [Wilks 2016, BAMS 97:2263–2274, doi:10.1175/BAMS-D-15-00267.1](https://bibsonomy.org/bibtex/282b206c5e7233eadc201d54af6279d72/pbett); [AMS 2016 abstract](https://ams.confex.com/ams/96Annual/webprogram/Paper276937.html)
- **Ventura et al. (2004).** Testing 1,000 locations where nothing changed yields about 50 "significant" ones at the 5% level. — [Ventura et al. 2004, J. Climate](https://www.stat.berkeley.edu/~paciorek/files/jclim/vent.etal.2004.pdf)
- **A caveat on FDR for gridded data.** A 2026 GMD paper argues that Benjamini–Hochberg is often misapplied: it controls the global rate but gives no guarantee for individual points, and the result is sensitive to the domain. — [GMD 19:10917 (2026)](https://gmd.copernicus.org/articles/19/10917/2026/)
- **FDA *Multiple Endpoints in Clinical Trials* (Oct 2022).**
  - When every primary endpoint must succeed (co-primary endpoints), each is tested at level α with no multiplicity adjustment.
  - The guidance also covers graphical, sequentially rejective procedures (fixed-sequence and gatekeeping).
  - A UCSD/Stanford commentary notes the co-primary rule is conservative (FWER below α). That is the commentators' view, not FDA's.
  - Sources: [FDA guidance page](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/multiple-endpoints-clinical-trials); [commentary](https://econweb.ucsd.edu/~pniehaus/papers/mht_fda_comment.pdf)
- **Intersection-union principle.** A claim that requires *all* component nulls to be rejected is a level-α test when each component is tested at level α. — Berger 1982, *Technometrics* 24:295–300 **[not fetched]**
- **Lan–DeMets alpha spending.** Lets a trial look at accumulating data at unplanned times while keeping the overall α. — Lan & DeMets 1983, *Biometrika* 70:659–663 **[not fetched]**
- **Henzi & Ziegel.** They build e-values for comparing binary probability forecasts with proper scores. The e-values are valid in finite samples with no assumptions on the data-generating process, and they allow stopping at any time. In a precipitation post-processing case study they reached the same conclusions as forecast-dominance tests. — [Henzi & Ziegel, arXiv:2103.08402](https://arxiv.org/abs/2103.08402) (journal version, I believe *Biometrika* 2022, **[UNVERIFIED]**)

### Inferences
- **Per-round Holm.** This is the right tool for "which of these 5–6 variants beat v1 in this round". It does not control error across rounds.
  - With two rounds at FWER 5% and one unadjusted blend test at 5%, the chance of at least one false "better" verdict across the program is bounded by about 15% (Bonferroni bound), and by roughly 10–14% if the rounds are independent **(inference)**.
  - Rounds that were designed after seeing round 1 are forking paths in themselves (round 2's fixes target round 1's failures).
  - This is fine and normal in development, as long as no development verdict is reported as a confirmed finding.
- **Holdout primary against four baselines.**
  - If the claim is "SquallNet beats every baseline", it is an intersection-union test: run each paired CI at 95% with no correction.
  - If the claim is "beats at least one", it needs Holm over the four.
  - The protocol should say which claim it is. `docs/stages.md` currently lists the four comparators but does not name the claim type.
  - Since HRRR VIS AP is about 100× below the SSP's, the SSP comparison is the binding one. In practice "beats all four" ≈ "beats the SSP".
- **Holdout plus live.** These are two confirmatory looks at the same hypothesis. Three options:
  - (i) **Fixed sequence:** test the holdout at α = 0.05, and test the live season at 0.05 only if the holdout passes. FWER stays at 5%.
  - (ii) **One combined test** on holdout + live (about 90 onsets). This has more power (section 3), but no answer exists until April 2027.
  - (iii) **Each at 0.025.**

  Option (i) matches the existing plan, where the holdout is scored during the season. Option (ii) can be added as a pre-declared secondary before the holdout is scored.
- **Interim looks.** If the live season will be checked mid-winter, and that check could change anything (claims, extensions, emphasis), use either an alpha-spending boundary or Henzi–Ziegel e-values on a proper score. Otherwise, pre-declare "no significance tests before the season ends; only operational monitoring" and keep to it.

**Recommendations**

| # | Practice | Evidence | Why it matters here | Cost | Verdict |
|---|---|---|---|---|---|
| 2a | Write a fixed "confirmatory family" paragraph covering: holdout AP@60, intersection-union over SSP + 3 HRRR; then live AP@60 by fixed sequence. Everything else (180 min, CSI, Brier, LAMP, NWS warnings, per-region results) is secondary and descriptive, with no "significant" language. | FDA 2022; Berger 1982; Wilks 2016 | Keeps the error rate of the headline claim at 5% and stops a judge from counting dozens of comparisons as wins. | 1 h | **Do, before the holdout is scored** |
| 2b | Label all challenger rounds and section 8 "exploratory (development)". Report the number of variants tried in total (about 12 plus calibrators and the blend), not only the winners. | Gelman & Loken; Simmons et al. | Disclosing how many paths were tried is the main defense against the forking-paths critique. | none | **Do** |
| 2c | Alpha spending across development rounds | Lan & DeMets | Development isn't confirmatory, so this adds complexity with no credibility gain. | moderate | **Skip** |
| 2d | Henzi–Ziegel e-value monitor on per-day log-score differences during the live season (secondary) | Henzi & Ziegel | Allows anytime-valid peeking without breaking the primary. It uses a proper score, not AP. | 0.5–1 day of coding; laptop-cheap | **Optional; adopt only if Connor wants mid-season looks** |
| 2e | If the shadow model is reported, keep it strictly retrospective: compare it on the live season as one pre-declared secondary, with no Holm family shared with the primary. | CLAUDE.md frozen-model rule; FDA hierarchy | Prevents the shadow model from diluting or rescuing the primary. | none | **Do** |

### Gaps
- I couldn't fetch the FDA guidance text on fixed-sequence procedures. The claim that fixed-sequence testing preserves FWER comes from standard multiple-testing theory **[not fetched]**, not from a quoted passage.
- I found no source that quantifies cross-round FWER for leave-one-winter-out model selection specifically.

---

## 3. Power with about 45 events per winter: minimum detectable AP difference, events needed for confirmation, equivalence and non-inferiority framings

### Takeaway
With one winter's paired AP CI against the SSP about 0.09 wide, the holdout alone can reliably detect only a ΔAP of about 0.06 or more. v1's development advantage over the SSP is roughly 0.035–0.06, so the holdout primary has roughly a 30–55% chance of succeeding *even if the model really is better* **(inference)**. Pooling holdout and live (about 90 onsets) raises power to roughly 55–80%. A null holdout result is therefore weak evidence of no effect and must be reported as "inconclusive", not "no better".

### Cited Findings
- **Boyd, Eng & Page (2013).**
  - Common estimators and confidence intervals for the area under the PR curve vary in quality, and some procedures are invalid.
  - They recommend two simple intervals that hold up across assumptions.
  - The related dissertation chapter reports that the usual cross-validation and bootstrap intervals "do not provide the advertised coverage for small data sets", while easily computed parametric intervals do.
  - Sources: [Boyd et al. 2013, ECML PKDD, doi:10.1007/978-3-642-40994-3_29](https://link.springer.com/10.1007/978-3-642-40994-3_29); [project page](https://pages.cs.wisc.edu/~boyd/projects/2013ecml_aucprestimation); [dissertation chapter](https://asset.library.wisc.edu/1711.dl/OUTUDKUSNU53G9C/R/file-7ea2f.pdf); [R code](https://github.com/kboyd/raucpr)
- **Lakens (2017), TOST equivalence testing.**
  - Set upper and lower bounds at the smallest effect size of interest (SESOI). Equivalence is shown when the effect is significantly inside both bounds.
  - When theory gives no SESOI, the bound can be set at the smallest effect the study has power to detect.
  - Sources: [Lakens 2017, SPPS (PMC5502906)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5502906); [Lakens, Scheel & Isager 2018 tutorial](https://www.psychologicalscience.org/journals/ampps/2515245918770963/); [TOSTER](https://cran.r-project.org/web/packages/TOSTER/vignettes/IntroductionToTOSTER.html)
- **Project facts.**
  - One winter's paired AP CI against the SSP was about 0.09 wide. — `results/challengers/protocol.md`
  - v1's per-winter AP is 0.039–0.068, and SSP pooled development AP is 0.0055. — `analysis_dev.md`, `freeze_basis_review.md`
- **AP depends on prevalence.** Precision-recall metrics change with the class ratio, unlike ROC. — Saito & Rehmsmeier 2015, *PLoS ONE* 10:e0118432, [doi:10.1371/journal.pone.0118432](https://doi.org/10.1371/journal.pone.0118432) **[not fetched]**
- **The lowest AP achievable rises with prevalence (the "unachievable region").** — Boyd, Santos Costa, Davis & Page 2012, ICML **[not fetched]**

### Inferences (all numbers are back-of-envelope, normal approximation)
- **Standard error for one winter.** SE(ΔAP) ≈ 0.09 / (2 × 1.96) ≈ 0.023 for about 45 onsets.
- **Scaling with event count.** Assume SE ∝ 1/√(number of onsets), roughly true because the bootstrap variance of AP is dominated by which positives are drawn.
- **Minimum detectable difference.** At 80% power, two-sided α = 0.05, MDE ≈ 2.80 × SE:

  | Onsets | SE(ΔAP) | MDE (80% power) |
  |---|---|---|
  | 45 (holdout) | 0.023 | ≈ 0.064 |
  | 90 (holdout + live) | 0.016 | ≈ 0.045 |
  | 135 | 0.013 | ≈ 0.037 |
  | 180 | 0.0115 | ≈ 0.032 |

- **Onsets needed to detect a true ΔAP of d at 80% power.** n ≈ 45 × (0.064 / d)²:

  | True ΔAP (d) | Onsets needed | Winters (at about 45 each) |
  |---|---|---|
  | 0.05 | ≈ 75 | about 1.7 |
  | 0.04 | ≈ 117 | about 2.6 |
  | 0.03 | ≈ 207 | about 4.6 |

- **Power of the holdout alone,** Φ(Δ/SE − 1.96):

  | True ΔAP | Power, 45 onsets | Power, 90 onsets |
  |---|---|---|
  | 0.035 | ≈ 33% | ≈ 57% |
  | 0.045 | ≈ 50% | ≈ 79% |
  | 0.06 | ≈ 77% | — |

- **Caveats on these numbers.**
  - The bootstrap distribution of AP is right-skewed.
  - SE grows with the AP level itself.
  - The 0.09 width came from one particular winter.
  - Boyd et al. warn that bootstrap intervals under-cover at small n, so real power for a valid test may be lower.
  - Treat these as order-of-magnitude figures. A proper estimate would be a laptop simulation (recommendation 3a).
- **Quiet-winter risk.** A live winter with, say, 25 onsets gives SE ≈ 0.031 and MDE ≈ 0.087. A quiet winter almost guarantees an inconclusive live result unless holdout and live are combined.
- **The non-inferiority margin.** The challenger rounds use a margin m = max(0.005, seed noise). That margin is set by noise, not by practical relevance. It answers "is the difference smaller than training randomness?", not "is the physics model good enough?". The protocol should state that. If a judge asks "why 0.005?", the honest answer is "it's the seed-to-seed difference".
- **An equivalence framing that fits the physics-vs-LightGBM question.** "v1's AP is no more than X below tuned LightGBM", with X set in advance, for example 20% of v1's AP (≈ 0.008), justified as the largest accuracy cost worth paying for interpretability and monotone physics. This is a TOST-style one-sided test.

**Recommendations**

| # | Practice | Evidence | Why it matters here | Cost | Verdict |
|---|---|---|---|---|---|
| 3a | Run a laptop power simulation before scoring the holdout. Resample development winters by day blocks at 45, 90 and 135 onsets, apply a known shift to the model scores, and count how often the paired CI excludes 0. Record the result in the protocol. | Boyd et al. 2013 (small-n coverage) | Turns "about 50%" into a defensible number, and pre-commits how a null result will be read. Development data only, so nothing is unblinded. | half a day; minutes of CPU | **Do** |
| 3b | Pre-declare how outcomes will be read: "CI > 0 → better; CI includes 0 and upper bound > MDE → inconclusive; CI entirely below +X → not meaningfully better". | Lakens 2017 | Stops a null holdout from being spun either way. | 30 min | **Do** |
| 3c | Pre-declare a combined holdout + live analysis (about 90 onsets) as a key secondary, or as the second step of the fixed sequence. | Power table above | It is the only design with roughly 80% power for the expected effect size. | none | **Do** |
| 3d | Report AP lift (AP ÷ event rate) alongside AP, and the onset count per period. | Saito & Rehmsmeier; Boyd 2012 | A quiet winter changes AP for every method. Lift and n let judges compare across winters. | trivial | **Do** |
| 3e | Use a parametric (logit) AP interval from Boyd et al. as a sensitivity check next to the day-block bootstrap. | Boyd et al. 2013 | Bootstrap CIs may under-cover at about 45 positives. If both agree, the claim is sturdier. | 1–2 h (R code exists; port or call) | **Do as a secondary** |

### Gaps
- I found no published power analysis for paired AP differences with dependent (blocked) bootstrap resampling. The figures above are my own approximations.
- I couldn't fetch Boyd et al.'s exact interval formulas. The R package `raucpr` has them.

---

## 4. Pooled vs per-fold metrics in cross-validation: why pooled AP is lower than every winter's AP, and which estimator is right

### Takeaway
Pooling out-of-fold predictions from separately calibrated folds into one ranked list mixes probability scales that don't line up. High scores from a winter whose calibration runs "hot" crowd out true positives from a winter whose calibration runs "cold". So the pooled AP can fall below every fold's AP, which is the pattern seen here. The two estimators answer different questions:
- **The per-fold average** estimates within-winter ranking skill.
- **Pooled AP** estimates the skill of one ranking used across winters, which rewards calibration that stays stable between winters. That is closer to what a single live threshold needs.

Neither is "wrong". The estimand has to be named in advance, and both should be reported.

### Cited Findings
- **Forman & Scholz (2010).** There are subtle, rarely discussed differences in how accuracy, F-measure and AUC are computed under cross-validation, and papers and software use incompatible methods. "Anomalies in performance calculations for particular folds and situations go undiscovered when they are buried in aggregated results". — [Forman & Scholz 2010, SIGKDD Explorations 12(1):49–57, doi:10.1145/1882471.1882479](https://www.dcc.fc.up.pt/~ines/aulas/1516/DM1/Papers/v12-1-p49-forman-sigkdd.pdf). I could not extract the full text this session. Their recommendations are commonly summarized as: average AUC per fold rather than pooling scores, and compute F-measure from TP/FP/FN counts summed over folds. The F-measure part appears in a [secondary summary](https://github.com/FrankZappa42/python-machine-learning-book/blob/master/faq/computing-the-f1-score.md); the AUC recommendation is **[UNVERIFIED against the paper text]**.
- **Pooled cross-validation AUC carries a negative bias.**
  - Pooled K-fold and leave-one-out estimates of AUC "suffer from a high negative bias".
  - The bias comes from pooling predictions made by different cross-validation rounds into one ROC curve.
  - Averaging per-fold AUCs avoids the bias but has high variance on small data.
  - Source: [Montoya Perez et al., "Tournament leave-pair-out cross-validation", arXiv:1801.09386](https://arxiv.org/html/1801.09386v2), citing Airola et al. and Parker et al. 2007, [BMC Bioinformatics 8:326](https://bmcbioinformatics.biomedcentral.com/track/pdf/10.1186/1471-2105-8-326).
- **Project evidence.**
  - v1's per-winter AP at 60 min is 0.039–0.068, but pooled out-of-fold AP is about 0.038, below every winter.
  - A strictly monotone log-cumulative-hazard calibrator raised pooled AP slightly "because the folds combine better".
  - LightGBM's higher pooled AP comes from two strong winters.
  - Source: `results/diagnostics/analysis_dev.md`

### Inferences
- **Why pooling hurts here.** Within a fold, Platt calibration is monotone and so cannot change that fold's AP. Pooling, though, interleaves five rankings whose score scales differ. That interleaving is the only way pooled AP can fall below the minimum per-fold AP, and the improvement from a better-aligned calibrator confirms the mechanism. Prevalence differences between winters add a second, smaller effect, since AP depends on the base rate.
- **The protocol's choice.** Using pooled out-of-fold AP after per-fold Platt as the challenger endpoint is defensible but mixes two things: ranking quality and how well calibration transfers between winters.
  - A variant with a better ranking but less stable calibration can lose on pooled AP.
  - A variant that only stabilizes calibration can win without ranking better.
- **The confirmatory endpoint isn't affected.** The holdout and live season each use one frozen model with one frozen calibrator, so there is no cross-fold pooling. The issue applies only to development comparisons, and to a combined holdout + live analysis if the two seasons have very different base rates. There, one frozen calibrator means pooling is legitimate and measures the deployed system.

**Recommendations**

| # | Practice | Evidence | Why it matters here | Cost | Verdict |
|---|---|---|---|---|---|
| 4a | In development comparisons, report the mean of per-winter AP (macro) with its paired CI next to pooled AP. State that the registered verdicts use pooled AP, and add a sentence on what each measures. | Forman & Scholz; Montoya Perez et al. | Explains the "pooled < every winter" puzzle before a judge spots it, and separates ranking skill from calibration transfer. | Already computed per winter; 1 h | **Do (descriptive; the registered rule is unchanged)** |
| 4b | Don't change the registered challenger endpoint after the fact. Only add the macro AP as a labeled supplement. | Section 1 (outcome switching) | Switching the challenger metric now would be a second endpoint switch. | none | **Do** |
| 4c | For the combined holdout + live secondary, compute pooled AP (one model, one calibrator) and also the per-season APs. | Same | Both views; pooling is valid here. | trivial | **Do** |
| 4d | Tournament leave-pair-out or similar unbiased cross-validation AUC estimators | Montoya Perez et al. | They target AUC, not AP. Not worth the complexity at this stage. | high | **Skip** |

### Gaps
- I couldn't read the Forman & Scholz full text (the PDF wouldn't extract). Their exact recommendation for AUC and AP, and any calibration-mismatch analysis, needs checking against the paper.
- I found no paper that addresses pooled vs averaged *AP* (rather than AUC) under fold-wise calibration specifically.

---

## 5. Bootstrap validity for serially and spatially dependent forecasts; alternatives (permutation tests, Diebold–Mariano)

### Takeaway
Resampling whole days, with all stations and hours of that day together, handles spatial dependence and dependence within a day. Squall outbreaks, though, often span consecutive days, so 1-day blocks may understate variance. Two checks are cheap on a laptop:
- a block-length sensitivity check (1, 2, 3 and 5 days, or storm-episode clusters);
- a paired permutation test (swap the two forecasts' scores within whole days).

Diebold–Mariano with the Harvey–Leybourne–Newbold small-sample correction works on per-day differences of a proper score, such as Brier or log loss. It does not apply to AP, so use it for secondary calibration and sharpness claims.

### Cited Findings
- **DelSole & Tippett (2014).** Common tests for comparing forecast skill assume the competing forecasts are independent. Because they are not, those tests can be invalid and seriously biased. The authors propose alternatives over a common period, including a sign test and a Diebold–Mariano-type test. — DelSole & Tippett 2014, *Mon. Wea. Rev.* 142:4658–4678 (described in [NOAA repository report](https://repository.library.noaa.gov/view/noaa/65048/noaa_65048_DS1.pdf) and [DelSole WCRP talk](https://www.wcrp-climate.org/images/WCRP_conferences/S2S_S2D_2018/pdf/Programme/orals/presentations/B5-01_TimDelSole.pdf); the paper itself was **[not fetched]**)
- **Hamill (1999).** Formal significance testing of competing precipitation forecasts is rare because the errors are spatially correlated and non-normal. He compares the paired t-test, the Wilcoxon signed-rank test and two resampling tests, and recommends a paired resampling test. — [Hamill 1999 abstract (scilit)](https://scilit.com/publications/633e10aec0d8ada3f6437c02188e8c0a)
- **Wilks (1997).** The moving-blocks bootstrap handles temporal correlation, and resampling whole fields keeps the spatial cross-correlation without modeling it. — [Wilks 1997, J. Climate 10:65–82, doi:10.1175/1520-0442(1997)010<0065:RHTFAF>2.0.CO;2](https://scilit.com/publications/4b43683bf63cb9915756ed1a87485633)
- **Politis & White (2004).** An automatic, data-driven choice of the optimal block length for block and stationary bootstraps, based on flat-top spectral estimation. A 2009 correction (Patton, Politis & White) changes the stationary-bootstrap constant; use the corrected code. — [Politis & White 2004, Econometric Reviews 23:53–70](https://ideas.repec.org/a/taf/emetrv/v23y2004i1p53-70.html); [2009 correction](https://public.econ.duke.edu/~ap172/Patton_Politis_White_2009.pdf)
- **Diebold–Mariano with the HLN correction.**
  - The statistic is multiplied by √((T + 1 − 2h + h(h−1)/T) / T) and compared with a t-distribution on T − 1 degrees of freedom. This reduces size distortion in small samples.
  - With multi-step forecasts in small samples, the long-run variance estimate can come out negative (Harvey, Leybourne & Whitehouse 2017). Fixed-smoothing variants do better.
  - Sources: Harvey, Leybourne & Newbold 1997, *Int. J. Forecasting* 13:281–291 (formula via [Bank of Canada WP](https://oar-rao.bank-banque-canada.ca/record/936/files/wp04-2.pdf) and [R `mdmtest`](https://search.r-project.org/CRAN/refmans/fDMA/html/mdmtest.html)); [Coroneo & Iacone (York DP 15/15)](https://www.york.ac.uk/media/economics/documents/discussionpapers/2015/1515.pdf)
- **Henzi & Ziegel.** Anytime-valid e-values for score differences between binary probability forecasts (see section 2). — [arXiv:2103.08402](https://arxiv.org/abs/2103.08402)
- **Boyd et al.** Bootstrap AUCPR intervals under-cover at small n (see section 3). — [Boyd et al. 2013](https://pages.cs.wisc.edu/~boyd/projects/2013ecml_aucprestimation)

### Inferences
- **What the day block does well.** It is the right basic unit. Every station's rows for a day move together, which preserves spatial correlation (one squall line hits many ASOS sites), and the hourly lead-time overlap within a day is preserved too.
- **What it can miss.**
  - **Multi-day episodes.** Lake-effect events and repeated Arctic-front passages can last 2–4 days. If the variance across days is positively autocorrelated, 1-day blocks give CIs that are too narrow.
  - **Few effective blocks.** Only the 20–35 event days per winter carry positives. AP's bootstrap variance is driven by those days, so the effective sample size is the number of event days, not 151 days.
- **Paired permutation test.** For each day, randomly swap which method's forecasts are "A" and which are "B", recompute ΔAP, and repeat 2,000 times.
  - Under the null that the two forecasts are exchangeable, this is exact for any within-day dependence.
  - It makes no normality or coverage assumption, which is useful given Boyd et al.'s warning.
  - It needs raw scores on a comparable scale. Swapping probabilities between v1 and SSP *values* isn't meaningful, but swapping *ranks* or *percentile-transformed* scores is. Rank-transform within the evaluation set first.
- **What Diebold–Mariano is for.** It needs a per-case loss that adds up, so it fits Brier and log loss, not AP. Use it with HLN for the secondary calibration claims (Brier skill against climatology and LAMP), with daily-summed losses as the time series.

**Recommendations**

| # | Practice | Evidence | Why it matters here | Cost | Verdict |
|---|---|---|---|---|---|
| 5a | Pre-declare a block-length sensitivity check for the primary: 1-day (primary), 3-day and episode-cluster blocks (consecutive event days merged). Report all of them; the primary decision uses the 1-day block as registered. | Wilks 1997; Politis & White 2004 | Shows the CI isn't an artifact of a block length that's too short. | a few lines of code; minutes | **Do (secondary)** |
| 5b | Paired within-day permutation test on rank-transformed scores as a secondary test of the primary hypothesis. | DelSole & Tippett 2014; Hamill 1999 | Needs no coverage assumption, and an expert judge recognizes it. | half a day | **Do (secondary)** |
| 5c | HLN-corrected Diebold–Mariano on daily Brier and log-loss differences for the calibration claims. | HLN 1997; DelSole & Tippett | A valid paired test for proper scores; laptop-trivial (`statsmodels` or 20 lines). | 2 h | **Do for secondary score claims** |
| 5d | Report the number of event days next to the number of onsets for every CI. | inference | The effective sample size is event days. Judges should see it. | trivial | **Do** |
| 5e | Politis–White automatic block selection | Politis & White | Built for long univariate series. With fewer than 30 event days per winter its estimate would be noisy. | moderate | **Skip; use the fixed sensitivity grid in 5a** |

### Gaps
- I couldn't get the DelSole & Tippett (2014) full text. The names of their four tests and their exact recommendations are second-hand.
- I found no study validating day-block bootstrap coverage for AP specifically with rare events and about 45 positives.

---

## 6. Threats to confirmatory validity during the live season, and what to pre-specify now

### Takeaway
The live season can be ruined by things that aren't statistical: a change to HRRR inputs, gaps in pipeline uptime, a quiet winter, and late or revised ASOS data. Each needs a rule written *before* the season that says how it will be handled. Otherwise every handling choice made later becomes a forking path. NWS deployed RRFS v1 in early November 2026 (the date needs checking), and the HRRR was said to continue for now. A mid-season change to HRRR or its replacement is a real risk.

### Cited Findings
- **RRFS implementation.**
  - NWS Service Change Notice 26-048 (updated) sets RRFS/REFS production implementation, and retirement of NAM, SREF, HREF, HiresW and NAM MOS, for 1200 UTC on 3 November 2026. Earlier notices gave 31 August and 6 October.
  - At the 25 June 2026 webinar, NWS said HRRR is *not* retired with RRFS v1. HRRR retirement is expected with a later RRFS upgrade, at a time to be determined.
  - Sources: [SCN 26-048 updated](https://www.weather.gov/media/notification/pdf_2026/scn26-048_Updated_RRFS_and_REFS_Implementation.aaf.pdf); [SCN 26-47](https://www.weather.gov/media/notification/pdf_2026/scn26-47_Retirement_of_NAM_SREF_HREF_HiresW_NAM_MOS.pdf); [RRFS webinar 2026-06-25](https://www.weather.gov/media/wrn/calendar/RRFS_webinar_20260625.pdf)
  - **[UNVERIFIED: the dates come from search summaries; the PDF body couldn't be extracted. Check the latest SCN on weather.gov before relying on them.]**
- **Henzi & Ziegel.** Anytime-valid sequential evaluation, if the season is monitored. — [arXiv:2103.08402](https://arxiv.org/abs/2103.08402)
- **CONSORT item 6b.** Any change after the start must be reported with reasons. This applies equally to live-season handling rules. — [CONSORT 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2844940)
- **Prevalence dependence of AP** (a quiet winter changes AP for every method). — Saito & Rehmsmeier 2015 **[not fetched]**

### Inferences
Concrete pre-specification items: one short "live-season analysis plan" committed, and externally timestamped, before 2026–27 scoring.

1. **Input change.**
   - If HRRR fields the model uses change version, format or availability mid-season, the frozen model keeps running unchanged and the change date is logged.
   - The primary is computed over the whole season. A pre-declared secondary splits it at the change date.
   - If HRRR stops altogether, the season ends at that date for the primary.
   - Rationale: the CLAUDE.md frozen-model rule, plus avoiding forking paths after the fact.
2. **Uptime and missing forecasts.** Two analyses, both pre-declared:
   - **(a) Primary, complete-case paired:** rows where every compared method has a forecast. This is fair between methods.
   - **(b) Intention-to-forecast:** missing SquallNet forecasts get the lowest score, so outages count against the model.
   - Report uptime as a percentage. Set a threshold, for example: if uptime is below 80% of onset-hours, the live result is labeled "degraded".
3. **Quiet winter.**
   - State in advance that the live season ends 31 March whatever the event count. No extension to chase significance.
   - Report the onset count and AP lift.
   - If there are fewer than a minimum number of onsets (for example 20), the live primary is labeled "underpowered / inconclusive by design", and the combined holdout + live secondary carries the weight.
4. **Label lag and data revisions.**
   - Fix a data-freeze date for scoring, for example ASOS/IEM data pulled once on or after 15 April 2027.
   - Apply the frozen label code (by hash) to that pull only.
   - Log the pull date and file hashes. Do not re-pull after seeing results.
5. **Proof that forecasts came before events.**
   - Use an append-only forecast log with a hash chain (each entry includes the previous entry's hash).
   - Use a periodic external timestamp, such as a commit pushed to a remote, an OSF file update, or a public timestamping service.
   - Pushing anything needs Connor's OK.
6. **No tuning in season.** The live calibrator, thresholds and comparator set stay frozen. Any recalibration idea goes only to the retrospective shadow model.
7. **Holdout timing.** The holdout is scored during the season. The holdout result must not change the live analysis plan; commit the live plan *before* scoring the holdout.

**Recommendations**

| # | Practice | Evidence | Why it matters here | Cost | Verdict |
|---|---|---|---|---|---|
| 6a | Write and externally timestamp the 7-item live-season analysis plan above before scoring the holdout. | Nosek et al. 2018; CONSORT 6b | Removes the main forking paths that remain. | 2–3 h | **Do now** |
| 6b | Verify the RRFS/HRRR status from the official NWS SCN and log the HRRR version the model ingests at freeze. | NWS SCNs | An input change mid-season is the most likely non-statistical threat. | 30 min | **Do now** |
| 6c | Hash-chained append-only forecast log | inference; CLAUDE.md append-only rule | Makes "frozen and logged before verification" auditable. | 1–2 h | **Do** |
| 6d | Intention-to-forecast secondary for outages | CONSORT intention-to-treat analogy | Stops the result from benefiting from the model being down on hard days. | 1 h | **Do** |
| 6e | Mid-season e-value monitor | Henzi & Ziegel | Only if mid-season peeking is wanted. | 0.5–1 day | **Optional** |

### Gaps
- I couldn't confirm from the primary PDF that RRFS actually went live on 3 Nov 2026, or whether the HRRR has had or will have a version change during 2026–27.
- I found no forecast-verification guidance written for "live-season preregistration" of an ML forecast. The items above are carried over from clinical-trial and preregistration practice.
