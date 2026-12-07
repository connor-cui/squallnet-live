# Peer-review, verification and statistical standards for a rare-event nowcasting study

*AI-assisted research notes (Claude), 2026-12-07. Sources fetched or searched this session are marked with a link. References cited from prior knowledge and NOT re-fetched this session are marked "(not re-fetched; UNVERIFIED)". Check those against the original before quoting them anywhere.*

Target study: station-level 0–3 h probabilistic nowcast of snow-squall visibility collapse at about 207 ASOS stations.
- Base rate is about 1e-4 per station-hour.
- About 237 strict onsets and about 85 event days over 5 winters.
- Label precision is 0.62–0.84.
- The main metric is AP.

---

## Q1. Reporting and reproducibility checklists (AMS/AIES, REFORMS, leakage taxonomy, NeurIPS-style, geoscience-ML best practice)

### Takeaway
No AMS or AIES rule says what makes a study "research grade", but four things recur:
- a mandatory **Availability Statement** for data and code;
- clean train/test separation, with the leakage types named and argued away;
- justified metrics **with uncertainty**;
- explicit **limits on generalization**.

The two checklists reviewers increasingly use are REFORMS (32 items in 8 modules) and the Kapoor–Narayanan leakage "model info sheet". Both map directly onto this project's risks: temporal leakage, non-independent station-hours, label tuning on test data, and an unrepresentative test set.

### Cited Findings

**AMS data and code policy**
- AMS has adopted a requirement that all papers include an availability statement. A study of AMS journals notes this does not by itself ensure data and code stay accessible. — [AMS Research Data and Source Code Policy](https://www.ams-web.org/data-policy); [NSF PAR record of availability study](https://par.nsf.gov/biblio/10596315-observed-availability-data-code-earth-science-artificial-intelligence)
- AMS guidance treats the software and computer models used in the work as part of the research record, alongside data. The principle is "as open as possible, as closed as necessary". — [AMS data and software guidelines background](https://www.ametsoc.org/index.cfm/ams/publications/ethical-guidelines-and-ams-policies/data-policy-and-guidelines/data-and-software-guidelines-background)
- The availability statement should say where data, software and other research objects live and how to access and reuse them. If materials cannot be released, it should explain how others could replicate the results. Embargoes are discouraged and need Editor approval. — [AMS Availability Statement Examples](https://ametsoc.org/ams/publications/author-information/formatting-and-manuscript-components/availability-statement-examples)
- An audit of AIES and MWR papers found access was blocked for about 15% of availability statements that had at least one link. Code was shared openly less often than data in three of the four journals examined. — [NSF PAR record](https://par.nsf.gov/biblio/10596315) (summary via search snippet; full text not read)

**AIES**
- AIES scope: AI/ML, statistical and hybrid methods across meteorology, climate, hydrology and ocean sciences. It is fully open access. — [AIES journal page](https://ametsoc.org/ams/publications/journals/artificial-intelligence-for-the-earth-systems)
- Article types and limits:
  - regular articles: up to 7,500 words, excluding abstract, references, captions, tables and figures; overages need the Chief Editor's approval;
  - "Lessons Learned" short papers: about 3,000 words;
  - Perspectives: up to 5,000 words.

  — [AIES journal page](https://ametsoc.org/ams/publications/journals/artificial-intelligence-for-the-earth-systems); [AMS overview of publication process](https://ametsoc.org/ams/publications/author-information/overview-of-the-manuscript-publication-process)
- I found no AIES-specific reproducibility or ML-reporting checklist. AIES follows the general AMS policies. The AMS reviewer-guidelines page returned HTTP 403 and could not be read. — [AMS reviewer guidelines (403)](https://ametsoc.org/index.cfm/ams/publications/editors-and-reviewers/reviewer-guidelines-for-ams-journals)

**REFORMS (Kapoor et al., 2024)**
- Citation: Kapoor et al. (2024), "REFORMS: Consensus-based recommendations for machine-learning-based science", *Science Advances* 10(18), eadk3452. It has 32 items in 8 modules and comes from a consensus of 19 researchers. — [REFORMS site](https://reforms.cs.princeton.edu/); [Princeton record](https://collaborate.princeton.edu/en/publications/reforms-consensus-based-recommendations-for-machine-learning-base/); DOI [10.1126/sciadv.adk3452](https://doi.org/10.1126/sciadv.adk3452)
- The 8 modules — [REFORMS site](https://reforms.cs.princeton.edu/):
  1. Study design
  2. Computational reproducibility
  3. Data quality
  4. Data preprocessing
  5. Modeling
  6. Data leakage
  7. Metrics and uncertainty quantification
  8. Generalizability
- Module 6 asks authors to "justify that the study avoids the main sources of leakage". Module 7 asks them to justify metric choice and report uncertainty. Module 8 asks them to state "the boundaries within which claims apply". — [REFORMS site](https://reforms.cs.princeton.edu/)
- REFORMS is meant for researchers, **referees** and journals. Authors and referees decide which items are relevant, so it is not strict pass/fail. — [Princeton record / abstract](https://collaborate.princeton.edu/en/publications/reforms-consensus-based-recommendations-for-machine-learning-base/)
- The full 32-item text is in the checklist .docx linked from the REFORMS site. The PMC table hit a CAPTCHA, so the individual items were **not read this session**.

**Leakage taxonomy (Kapoor & Narayanan, 2023)**
- Citation: Kapoor & Narayanan (2023), "Leakage and the reproducibility crisis in machine-learning-based science", *Patterns* 4, 100804, DOI [10.1016/j.patter.2023.100804](https://doi.org/10.1016/j.patter.2023.100804). — [project page](https://reproducible.cs.princeton.edu/)
- The taxonomy — [arXiv/ar5iv full text](https://ar5iv.labs.arxiv.org/html/2207.07048):
  - **L1. No clean train-test separation:**
    - L1.1 no test set;
    - L1.2 preprocessing (imputation, resampling) on train and test together;
    - L1.3 feature selection using the test set;
    - L1.4 duplicates across splits.
  - **L2. Illegitimate features:** inputs not available at prediction time, or proxies for the outcome.
  - **L3. Test set not drawn from the distribution of scientific interest:**
    - L3.1 temporal leakage (the model sees "future" data);
    - L3.2 non-independence between train and test (shared units);
    - L3.3 sampling bias in the test set.
- The **model info sheet** makes authors argue three things — [ar5iv](https://ar5iv.labs.arxiv.org/html/2207.07048):
  1. the test set never touches training, preprocessing or model selection;
  2. every feature is legitimate at prediction time;
  3. the test set represents the population the claim is about.
- How widespread leakage is:
  - The published *Patterns* version reports leakage affecting at least 294 papers across 17 fields ([search snippet / Princeton record](https://collaborate.princeton.edu/en/publications/leakage-and-the-reproducibility-crisis-in-machine-learning-based-/)).
  - The arXiv HTML version read this session says 329 papers ([ar5iv](https://ar5iv.labs.arxiv.org/html/2207.07048)).
  - The counts differ between versions. Cite the published *Patterns* number.
- In their civil-war case study, once leakage was fixed, the complex ML models no longer beat decades-old logistic regression. — [Princeton record](https://collaborate.princeton.edu/en/publications/leakage-and-the-reproducibility-crisis-in-machine-learning-based-/)

**Geoscience-ML tutorials and benchmark papers**
- Chase et al. wrote a two-part ML tutorial for meteorologists in *Weather and Forecasting* — [arXiv Part I](https://arxiv.org/abs/2204.07492); [arXiv Part II](https://arxiv.org/abs/2211.00147):
  - Part I: WAF 37, 1509–1529, 2022;
  - Part II: 2023, DOI 10.1175/WAF-D-22-0187.1;
  - both include "best practices for applying machine learning" and runnable notebooks.
- Dueben et al. (2022), "Challenges and Benchmark Datasets for Machine Learning in the Atmospheric Sciences: Definition, Status, and Outlook", *AIES* 1(3), DOI 10.1175/AIES-D-21-0002.1. It argues for well-defined benchmark datasets, baselines and metrics so ML papers can be compared. (not re-fetched; UNVERIFIED)
- McGovern et al. (2022), "Why we need to focus on developing ethical, responsible, and trustworthy AI approaches for environmental science", *Environmental Data Science* 1, e6. McGovern et al. (2019), "Making the black box more transparent", *BAMS* 100, 2175–2199. Both are used by reviewers as norms for interpretability and trustworthiness. (not re-fetched; UNVERIFIED)
- NeurIPS Paper Checklist: authors answer yes, no or N/A on items such as error bars or statistical significance "suitably and correctly defined", full experimental details (splits, hyperparameters and how they were chosen), compute resources, and code/data release. (not re-fetched this session; UNVERIFIED for the 2026 version's wording)
- AMS journals require a short plain-language "Significance Statement" with each research article. (not re-fetched; UNVERIFIED as to current wording and limits)

### Inferences
- For this project, the REFORMS leakage module and the model info sheet are the most useful audit tools, because the obvious risks fit the taxonomy:
  - **L3.1:** any HRRR or LAMP field with a valid or issue time after the forecast issue time;
  - **L3.2:** nearby stations in the same squall band, split across train and test;
  - **L1.3:** label rules or thresholds tuned while looking at G2 or holdout seasons;
  - **L2:** features derived from the station's own visibility after issue time, for example a "current visibility" field that is late-arriving METAR data backfilled.
- Splitting by whole winters already addresses L3.1 and most of L3.2. The paper should state that explicitly and also argue feature legitimacy (latency of the HRRR run used at each issue time).
- A minimal "research grade" reproducibility package for AMS/AIES:
  - an availability statement naming public sources (IEM ASOS, AWS HRRR, LAMP, NWS warnings archive);
  - a tagged code release with a DOI (for example Zenodo);
  - the frozen label definition and its hash;
  - exact commands for every reported number.

### Gaps
- The 32 individual REFORMS items were not retrieved (PMC CAPTCHA). Download the checklist .docx from reforms.cs.princeton.edu to audit line by line.
- The AMS reviewer-guidelines page returned 403, so I could not confirm the exact reviewer criteria AMS lists.
- I found no AIES editorial that sets out a formal ML-reporting checklist. If one exists, it was not found this session.

---

## Q2. Verification standards for rare binary events and probabilistic forecasts

### Takeaway
At a base rate of about 1e-4, reviewers expect several kinds of evidence, not one headline score:
- a **proper score** (Brier score / BSS against climatology, ideally with its reliability and resolution parts);
- a **reliability diagram** with bin counts and consistency bars;
- a **discrimination** view that is honest about imbalance (PR curve / AP, with the no-skill AP equal to the base rate). ROC alone is misleading here;
- **categorical** scores at chosen thresholds on a **performance diagram** (POD, success ratio, CSI, bias);
- a base-rate-independent rare-event score (**SEDI**);
- ideally a **relative economic value** curve;
- **error bars** on everything.

Onset forecasts also need a stated **timing tolerance** (and possibly a spatial one).

### Cited Findings

**Rare-event guidance from the WWRP/WGNE JWGFVR verification site** — [JWGFVR forecast verification site](https://jwgfvr.github.io/forecastverification), formerly cawcr.gov.au/projects/verification, which now redirects there
- Traditional scores degenerate on rare events. The site recommends the EDS/EDI/SEDI family for rare events.
- SEDI is independent of base rate and "approaches 1 only as the forecast approaches perfection".
- Because "EDS is independent of bias", it should be reported alongside frequency bias.
- POD is "good for rare events" but must be paired with FAR (or success ratio), since over-forecasting inflates it.
- The odds ratio should not be used if any contingency-table cell is zero.
- **Brier skill score:** measures improvement over a reference (usually climatology). It is unstable in small samples, and "the rarer the event, the larger the number of samples needed".
- **Reliability diagrams:** should show the sample size in each bin.
- **ROC:** measures discrimination, not calibration. A biased forecast can still have a good ROC.
- **Relative (economic) value:** plotted against the cost/loss ratio, it shows value to decision-makers.
- "It is always a good idea to put some error bounds on the verification results themselves", especially for rare events and for claims that one system is significantly better. Use analytic or bootstrap intervals.
- Skill scores are usually measured against climatology or persistence, not random chance.
- **Neighbourhood verification:**
  - Ebert (2008) groups 12 fuzzy/neighbourhood methods that reward near misses.
  - The Fractions Skill Score has a "useful skill" threshold of FSS ≥ 0.5 + f_obs/2.
  - The site gives **no specific timing-tolerance guidance** for onset forecasts, only that neighbourhood windows can represent closeness in time.

**Extremal dependence indices**
- Ferro & Stephenson (2011), "Extremal dependence indices: Improved verification measures for deterministic forecasts of rare binary events", *WAF* 26(5), 699–713. It introduces EDI and SEDI to fix the shortcomings of the earlier EDS (Stephenson et al., 2008). Traditional measures "degenerate to trivial values as events become rarer". — [Exeter repository record](https://ore.exeter.ac.uk/repository/handle/10871/8521?show=full); [arXiv paper citing it](https://arxiv.org/pdf/2112.13738)

**Performance diagram**
- Roebber (2009), "Visualizing multiple measures of forecast quality", *WAF* 24, 601–608. One diagram shows POD, success ratio (1 − FAR), frequency bias and CSI. A perfect forecast sits at the top right. — [JWGFVR Roebber page](https://cawcr.gov.au/projects/verification/Roebber/PerformanceDiagram.html); [METviewer docs](https://metviewer.readthedocs.io/en/latest/Users_Guide/perfdiag.html)
- Note that POD is recall and success ratio is precision. A performance diagram is therefore a PR curve with CSI and bias contours added, and it is the meteorology-native way to show the same information as AP.
- Critique: a 2023 arXiv preprint argues that using categorical performance diagrams and CSI to evaluate **probabilistic** forecasts can mislead, and proposes Murphy diagrams instead. — [arXiv 2311.18258](https://ar5iv.labs.arxiv.org/html/2311.18258)

**PR / AP versus ROC**
- Saito & Rehmsmeier (2015), *PLoS ONE* 10(3), e0118432: on imbalanced data the PR plot is more informative than the ROC plot, because ROC's visual interpretability "can be deceptive". — [PMC4349800](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4349800/); DOI [10.1371/journal.pone.0118432](https://doi.org/10.1371/journal.pone.0118432)

**Textbooks and further references** (all not re-fetched; UNVERIFIED)
- Jolliffe & Stephenson (eds.), *Forecast Verification: A Practitioner's Guide in Atmospheric Science*, 2nd ed., Wiley, 2012.
- Wilks, *Statistical Methods in the Atmospheric Sciences*, 4th ed., Elsevier, 2019. It covers the Brier score decomposition, reliability diagrams, ROC and resampling tests.
- Murphy (1993), "What is a good forecast?", *WAF* 8, 281–293: consistency, quality, value.
- Richardson (2000), *QJRMS* 126, 649–667: relative economic value with cost/loss.
- Gneiting & Raftery (2007), *JASA* 102, 359–378: strictly proper scoring rules.
- Bröcker & Smith (2007), *WAF* 22, 651–661: consistency bars for reliability diagrams.
- Dimitriadis, Gneiting & Jordan (2021), *PNAS* 118, e2016191118: CORP reliability diagrams using isotonic regression, stable for small samples.
- Hitchens, Brooks & Kay (2013), *WAF* 28, 525–534: "practically perfect" hindcasts and objective limits on forecasting skill for rare severe events.

### Inferences
**About AP**
- The no-skill AP equals the base rate, about 1e-4. So AP should always be reported next to the base rate, and ideally as an AP skill score against climatology.
- AP is not a proper score and is insensitive to calibration. Reviewers in meteorology will expect a proper score (BS/BSS) and a reliability diagram alongside it.
- At about 1e-4 the Brier score is dominated by the zeros, so BSS against climatology will be small and noisy, as JWGFVR warns. Report it with a bootstrap CI and the reliability/resolution decomposition, not alone.

**Label noise**
- With label precision of 0.62–0.84, some "false alarms" are really label errors, and some misses may be too. Reviewers will ask how this biases AP and CSI.
- Two ways to answer:
  - score against a hand-verified subset;
  - show how results change under the two label versions (the project already requires reporting both when the label changes).

**Onset timing**
- An onset nowcast scored strictly hour by hour punishes a forecast that is right but 1 h early. Practice (neighbourhood methods; Hitchens et al.'s "practically perfect" idea) supports pre-declaring a tolerance window, for example ±1 h and the same station, and reporting both strict and tolerant scores.
- The tolerance must be fixed **before** scoring the holdout, or it becomes a researcher degree of freedom.

**Comparing with deterministic baselines**
- HRRR visibility and the SSP are deterministic. They give a single point (or a threshold sweep) on the performance diagram, not a full PR curve.
- The fair comparison puts SquallNet's probabilistic curve and those points on the same POD–success-ratio axes. Use SEDI/CSI at matched bias, or a matched success ratio.

### Gaps
- I could not find an official WMO/JWGFVR recommendation specifically for **onset-timing tolerance** in station nowcasts. The site defers to neighbourhood methods.
- No single "required metric set" from AMS or AIES exists. The metric set above is the consensus of verification references, not a journal rule.

---

## Q3. Statistical rigor: significance with autocorrelated data, multiple comparisons, seeds, power, pre-registration

### Takeaway
The effective sample size is about **85 event days**, not millions of station-hours. Squall events are clustered across stations and hours on the same day. So every CI and significance test must resample **whole days (or whole events)**.

The atmospheric-science standard is a paired resampling test of the score difference (Hamill 1999). Diebold–Mariano with the Harvey–Leybourne–Newbold small-sample fix is an accepted alternative for time-series loss differences. With six or more baselines, many lead times and several metrics, use a multiple-comparison correction, or pre-declare one primary comparison.

### Cited Findings

**Hamill (1999)**
- Hamill (1999), "Hypothesis tests for evaluating numerical precipitation forecasts", *WAF* 14, 155–167:
  - formal hypothesis tests are rarely done when comparing precipitation forecasts, because errors are spatially correlated and non-normal;
  - the paper compares the paired t test, the Wilcoxon signed-rank test and two resampling tests.

  — [abstract via scilit](https://scilit.com/publications/633e10aec0d8ada3f6437c02188e8c0a) (volume and pages from prior knowledge, not re-fetched)
- Later NOAA/NWS verification work applies "the resampling method of Hamill (1999)" at the 0.05 level to judge skill differences. It is an established community standard. — [NOAA repository report](https://repository.library.noaa.gov/view/noaa/28479/noaa_28479_DS1.pdf); [NWS MDL Charba 2003](https://www.weather.gov/media/mdl/Charba2003Comparative.pdf)

**Diebold–Mariano and HLN**
- The original Diebold–Mariano test can have large size distortions in small samples. These can be "spuriously interpreted as superior predictive ability". The main cause is estimating the long-run variance of the loss differential. — [Nottingham / Granger Centre paper](https://nottingham-repository.worktribe.com/OutputFile/892033); [York discussion paper](https://www.york.ac.uk/media/economics/documents/discussionpapers/2015/1515.pdf)
- Harvey, Leybourne & Newbold (1997) proposed two fixes, which ease but do not fully remove the size problem:
  - a bias-correction factor;
  - Student-t critical values.

  — [Granger Centre](https://nottingham.ac.uk/research/groups/grangercentre/publication/1703.aspx); [R fDMA mdmtest docs](https://search.r-project.org/CRAN/refmans/fDMA/html/mdmtest.html)
- For multi-step forecasts the long-run variance estimate can even come out negative in small samples (Harvey, Leybourne & Whitehouse, 2017). Fixed-smoothing asymptotics (Coroneo & Iacone, 2020) give better size with few out-of-sample observations. — [Nottingham ePrints](https://eprints.nottingham.ac.uk/43017); [White Rose ePrints](https://eprints.whiterose.ac.uk/155897/15/jae.2756.pdf)
- A modified DM test exists for **clustered dependence**, which is relevant when there are many stations per day. — [RePEc: Economics Letters 2021](https://ideas.repec.org/a/eee/ecolet/v207y2021ics0165176521003062.html)

**Other statistics references** (all not re-fetched; UNVERIFIED)
- Diebold & Mariano (1995), *J. Bus. Econ. Stat.* 13, 253–263. Harvey, Leybourne & Newbold (1997), *Int. J. Forecasting* 13, 281–291.
- Wilks (1997), "Resampling hypothesis tests for autocorrelated fields", *J. Climate* 10, 65–82: moving-block bootstrap.
- Wilks (2016), "'The stippling shows statistically significant grid points'", *BAMS* 97, 2263–2273: false discovery rate control for multiple tests in atmospheric science.
- Benjamini & Hochberg (1995), *JRSS-B* 57, 289–300.
- Gilleland (2013), *MWR* 141, 340–355: the spatial prediction comparison test.
- Bouthillier et al. (2021), "Accounting for variance in machine learning benchmarks", *MLSys*: seed and data-split variance can rival reported gains between methods.

### Inferences

**1. Unit of resampling**
- Bootstrap by **event day**, or by calendar day with all stations together. Use paired resampling: the same resampled days for SquallNet and each baseline. Report a 95% CI on the AP difference (and BSS difference), not only on each AP separately.
- A station-hour bootstrap would badly understate uncertainty. That is a classic reason to reject a paper (a statistical form of non-independence).

**2. Power and minimum detectable difference**
- With about 85 event days over 5 winters, the held-out winter will have only about 15–20 event days (rough guess: 85 ÷ 5 ≈ 17, before any sampling noise).
- CIs on AP from one season will be wide. Only large gains over baselines will be significant on the holdout alone.
- Estimate the minimum detectable AP difference **before** unsealing:
  - run a day-block bootstrap on the G2 season, which is permitted data;
  - write the threshold into the pre-registered analysis plan.

**3. Multiple comparisons**
- The study has at least 6 baselines × 3 lead hours × several metrics. Either:
  - name **one primary hypothesis** in advance (for example, "AP at 0–3 h aggregated, SquallNet vs. the best non-ML operational baseline"), with everything else secondary and descriptive; or
  - apply Holm or Benjamini–Hochberg correction across the family of tests.

**4. Seed variance**
- Train several seeds (for example 5) and report the spread on the validation season. If seed spread is close to the gap over gradient boosting, the "win" is not robust.
- The *frozen* live model is still a single seed. Say so.

**5. Pre-registration**
- The project's existing freeze/hash rules (a label hash before any model output, a frozen model, a one-shot holdout) already work as de facto pre-registration.
- Making it explicit raises credibility further: put a dated, hashed analysis plan in the repo, or on OSF, before the holdout is scored. It should give the primary metric, primary comparison, tolerance window, test, alpha and the bootstrap unit.

### Gaps
- I found no meteorology-journal policy that **requires** pre-registration. It is good practice borrowed from other fields, not an AMS requirement. I found no source documenting how common it is in forecasting studies.
- I found no published worked example of a day-block bootstrap for **AP differences** specifically. The method carries over from Hamill-style resampling of score differences, but that is an inference.
- The DM/HLN literature found here is econometric. Applying it to clustered station-hour data is less standard than Hamill-style resampling.

---

## Q4. Out-of-sample proof: held-out seasons, prospective real-time evaluation, how published ML nowcasting papers showed generalization

### Takeaway
High-profile ML nowcasting papers made their case with:
- **held-out years** (whole periods, not random samples);
- **multiple metrics including neighbourhood or pooled skill**;
- **blind expert assessment** by operational forecasters.

Common criticisms are:
- short lead times;
- evaluating mainly at light intensities while the high-impact tail is what matters;
- single-region or single-period tests;
- no comparison with operational NWP.

A **prospective real-time season** with a pre-frozen model is stronger than any retrospective holdout. Reviewers rarely see one, and it directly answers the leakage and overfitting worries.

### Cited Findings

**DGMR (Ravuri et al., 2021)**
- Ravuri et al. (2021), *Nature*, ran a cognitive assessment with over 50 Met Office meteorologists. DGMR was first choice in 89% of cases against competing methods, including pySTEPS. — [DeepMind blog](https://deepmind.google/discover/blog/nowcasting-the-next-hour-of-rain); [PMC8481123](https://pmc.ncbi.nlm.nih.gov/articles/PMC8481123)
- An excerpt from the paper text reports "93% first choice, n = 56". This seems to be a different sub-analysis from the 89% headline. Treat the numbers as **conflicting or unclear** until checked in the paper. — [PMC8481123 (search snippet)](https://pmc.ncbi.nlm.nih.gov/articles/PMC8481123)
- DGMR's abstract says its nowcasts are skilful "without resorting to blurring" under quantitative verification. — [PMC8481123](https://pmc.ncbi.nlm.nih.gov/articles/PMC8481123)

**NowcastNet**
- NowcastNet (*Nature*, 2023) used a similar expert-panel protocol: meteorologists preferred it (n = 62, P < 1e-4). — [Nature s41586-023-06184-4](https://www.nature.com/articles/s41586-023-06184-4.pdf)

**FogNet (Kamangir et al., 2021)**
- FogNet (*Machine Learning with Applications* 5, 100038) — [Kamangir et al. 2021 PDF (NWS)](https://www.weather.gov/media/crp/Kamangir-et-al-2021.pdf); [DOAJ record](https://doaj.org/article/297647041c374e4c93d67870e7b452a1):
  - predicts visibility below 1600, 3200 and 6400 m at one coastal airport from NAM 2009–2020 plus MUR SST;
  - compares against the operational **HREF** ensemble at 6, 12 and 24 h and reports beating it on 8 standard metrics;
  - code is on GitHub and the data are on a TAMUCC portal.

**Related work** (not re-fetched; UNVERIFIED)
- MetNet: Sønderby et al. (2020), arXiv:2003.12140, compared with HRRR and optical flow up to 8 h.
- MetNet-2: Espeholt et al. (2022), *Nature Communications* 13, 5145, extended this to 12 h and compared with HRRR.
- Both use held-out time periods over CONUS.

### Inferences
- What already exceeds most published ML nowcasting work:
  - the project's split (train 2020–23, calibrate 2023–24, gate on 2024–25, one-shot holdout 2025–26);
  - the frozen-model **live 2026–27 season**.
- The two out-of-sample tests answer different reviewer questions:
  - **Holdout winter:** does the skill survive on unseen weather?
  - **Live season:** does it survive real data latency, missing METARs and real HRRR availability? A late or missing HRRR cycle in real time is a source of retrospective-vs-live gaps that reviewers ask about.
- Likely reviewer criticisms for this study:
  1. **Only one holdout season.** Interannual variability (lake-effect-heavy vs. synoptic-squall winters) could dominate. Show results by season and region, and argue representativeness (L3.3).
  2. **Station-level only.** Can't claim skill away from ASOS sites. State the boundary (REFORMS module 8).
  3. **Label circularity.** If the label uses visibility plus weather codes and the features include recent station observations, explain why persistence-like features are legitimate at issue time.
  4. **Retrospective HRRR vs. live HRRR.** Archived analyses or later cycles may not be what was available in real time. Use only cycles that existed at issue time, given latency.
- An optional extra: a small blind forecaster assessment (DGMR/NowcastNet style). It is low priority for a high-school timeline.

### Gaps
- I could not retrieve specific reviewer criticisms of DGMR or MetNet from published comments, replies or reviews this session. The criticisms listed in the Takeaway are my inference from the general literature, not cited reviews.
- I did not find a peer-reviewed HRRR-based ML **visibility** or **snow-squall** nowcasting paper that used a prospective live season. That may mean live evaluations are rare (an inference), or that the search was not exhaustive.
- The DGMR train/test years (believed to be train 2016–2018 and test 2019 on UK radar) are not verified this session.

---

## Q5. Baselines and fair comparison (deterministic NWP, SSP, LAMP, persistence, human warnings)

### Takeaway
Reviewers expect at least these baselines:
- **climatology** (the base rate, the reference for skill scores);
- **persistence / recent observations** (the hardest baseline at 0–1 h);
- the **operational statistical guidance** (LAMP for visibility);
- **raw NWP** (HRRR visibility);
- the **existing diagnostic index** (SSP);
- a **strong generic ML model** (gradient boosting on the same features).

Kapoor & Narayanan show that leakage-corrected ML often no longer beats simple models. A well-tuned simple baseline is therefore the most important honesty check.

Comparing with human warnings is only fair on matched terms:
- warnings are polygons, valid for 30–60 minutes, and issued for impact, not station visibility;
- so compare only on warning-eligible events;
- convert SquallNet to a binary forecast at the **same false-alarm rate (or success ratio)** as the warnings.

### Cited Findings
- **Simple baselines matter:** in Kapoor & Narayanan's case study, once leakage was corrected, complex ML models "no longer perform substantively better" than decades-old logistic regression. — [Princeton record](https://collaborate.princeton.edu/en/publications/leakage-and-the-reproducibility-crisis-in-machine-learning-based-/)
- **Skill references:** JWGFVR recommends climatology or persistence as the reference for skill scores, not random chance. — [JWGFVR site](https://jwgfvr.github.io/forecastverification)
- **Visibility precedent:** the FogNet visibility study used the operational HREF ensemble as its main baseline, which sets a precedent for an operational NWP baseline. — [Kamangir et al. 2021](https://www.weather.gov/media/crp/Kamangir-et-al-2021.pdf)
- **Deterministic forecasts on the performance diagram:** they appear as points. Bias lines show whether one forecast "wins" only by over-forecasting. — [JWGFVR Roebber page](https://cawcr.gov.au/projects/verification/Roebber/PerformanceDiagram.html)
- **Matched-bias comparison:** EDS-type scores are bias-independent and should be reported with frequency bias. This supports comparing systems at matched bias or matched false-alarm rate. — [JWGFVR site](https://jwgfvr.github.io/forecastverification)
- **Not re-fetched; UNVERIFIED:**
  - Brooks & Correia (2018), "Long-term performance metrics for National Weather Service tornado warnings", *WAF* 33, 1501–1511, is an example of the event-and-warning matching conventions used when scoring NWS warnings.
  - NWS Snow Squall Warnings became operational nationally in late 2018.
  - The Snow Squall Parameter is documented in Banacos et al. (2014), NWS / *J. Operational Meteorology*.

### Inferences
**Fair comparison with HRRR and the SSP**
- Give each baseline the same advantages SquallNet gets:
  - the same HRRR cycle given latency;
  - the same station matching;
  - the same timing tolerance.
- Also give each baseline a fair **threshold** (tuned on training/calibration seasons only, never the holdout).
- A useful extra: calibrate the deterministic baselines into probabilities (for example, logistic regression on SSP), so they can also be scored with AP and Brier. Otherwise a reviewer can say "you compared a probabilistic model to an uncalibrated index".

**Persistence at 0–1 h**
- Persistence is likely to be very strong at 0–1 h for "already in progress" cases. Onset-only scoring (strict onsets) removes that easy credit. State clearly which is primary.

**NWS warnings**
The project's rule (warning-eligible events only, at a matched false-alarm rate) matches what verification theory supports. Also state:
- the spatial matching rule (station inside the polygon);
- the temporal rule (onset inside the warning's valid time, plus any lead-time tolerance);
- that forecasters warn for impact, not for station visibility, so the comparison is a sanity check on usefulness, not a contest.

**Gradient boosting**
- Must use the **same features, splits and tuning budget** as SquallNet. An under-tuned GBM baseline is a classic weak point reviewers spot.

### Gaps
- I found no published standard method for comparing an ML station nowcast with **NWS Snow Squall Warnings** specifically. The matched-false-alarm-rate approach is project design supported by general verification principles, not a cited convention.
- LAMP visibility guidance documentation (MDL) was not fetched this session. Confirm the LAMP issuance cadence and latency before using it as a real-time baseline (the project plan already marks such details UNVERIFIED).

---

## Q6. Priority audit checklist and failure modes reviewers reject for (synthesis for a high-school project)

### Takeaway
Ranked by how likely each is to sink the work with a reviewer or ISEF judge:
1. leakage or lookahead (including label tuning on test seasons);
2. uncertainty computed on non-independent station-hours;
3. weak or unfair baselines;
4. one headline metric with no calibration evidence;
5. overclaiming beyond the stations, seasons and lead times tested.

Everything below is grounded in the sources in Q1–Q5.

### Cited Findings
- **Leakage (L1–L3) is widespread and inflates results.** It was found in every field Kapoor & Narayanan surveyed. — [ar5iv](https://ar5iv.labs.arxiv.org/html/2207.07048)
- **Metrics need uncertainty, and claims need boundaries.** REFORMS modules 7 and 8 require justified metrics with uncertainty estimates and stated boundaries of the claims. — [REFORMS](https://reforms.cs.princeton.edu/)
- **Rare events need large samples and error bounds.** Rare events need far more samples for stable skill scores, and error bounds matter most for rare events and for comparing systems. — [JWGFVR](https://jwgfvr.github.io/forecastverification)
- **ROC can deceive on imbalanced data.** Use PR / AP. — [Saito & Rehmsmeier 2015](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4349800/)
- **Formal tests and resampling.** Formal significance testing of forecast differences is expected, and resampling handles correlated, non-normal errors. — [Hamill 1999 abstract](https://scilit.com/publications/633e10aec0d8ada3f6437c02188e8c0a)
- **Data and code availability.** An availability statement is mandatory at AMS. Broken links and unavailable code are common failings. — [AMS policy](https://www.ams-web.org/data-policy); [availability study](https://par.nsf.gov/biblio/10596315)

### Inferences

**Audit checklist for SquallNet** (H = high priority, M = medium, L = low)

| # | Check | Priority | Source basis |
|---|---|---|---|
| 1 | Write a model info sheet arguing L1 (no test contact in preprocessing, feature selection, label tuning or thresholds), L2 (every feature available at issue time given HRRR/METAR latency) and L3 (whole-winter splits, regional representativeness) | H | Kapoor & Narayanan 2023 |
| 2 | Freeze the label hash, model hash, primary metric, primary comparison, tolerance window, bootstrap unit and alpha **before** scoring the holdout. Record it dated in the repo | H | REFORMS study design; good practice |
| 3 | Day-block (or event-day) **paired** bootstrap CIs on AP and BSS differences against each baseline. Never resample station-hours independently | H | Hamill 1999; Wilks 1997 (UNVERIFIED); JWGFVR |
| 4 | Report AP **with the base rate** (no-skill AP), plus a PR / performance diagram with the deterministic baselines as points and bias lines | H | Saito & Rehmsmeier 2015; Roebber 2009 |
| 5 | Report a proper score (BS/BSS against climatology, with decomposition) and a reliability diagram with bin counts and consistency bars | H | JWGFVR; Bröcker & Smith 2007 (UNVERIFIED) |
| 6 | Use strong, fairly tuned baselines: climatology, persistence, LAMP, HRRR visibility, SSP (ideally calibrated), and a GBM with the same features and tuning budget | H | Kapoor & Narayanan 2023; FogNet precedent |
| 7 | Compare with NWS warnings only on warning-eligible events at a matched false-alarm rate, with spatial and temporal matching rules stated | M | JWGFVR (bias-matched comparison) |
| 8 | Report SEDI (and CSI) at the chosen operating threshold, with frequency bias | M | Ferro & Stephenson 2011 |
| 9 | Report both strict onset and ±tolerance scores, with the tolerance pre-declared | M | JWGFVR neighbourhood guidance |
| 10 | Label-noise sensitivity: results on a hand-verified subset, or under both label versions | M | Project rule; inference |
| 11 | Multiple comparisons: one pre-declared primary test, or Holm/BH correction | M | Wilks 2016 (UNVERIFIED) |
| 12 | Seed spread (for example 5 seeds) on the validation season, compared with the size of the claimed gain | M | Bouthillier et al. 2021 (UNVERIFIED) |
| 13 | Minimum detectable AP difference, estimated on the G2 season before the holdout is unsealed | M | Inference from sample size |
| 14 | Availability statement, code release with a DOI, exact commands for every number | M | AMS policy |
| 15 | Relative economic value curve | L | Richardson 2000 (UNVERIFIED); JWGFVR |
| 16 | Results broken down by season, region (lake-effect vs. synoptic) and lead hour; state the claim boundaries | M | REFORMS module 8 |
| 17 | Blind forecaster assessment | L | DGMR / NowcastNet precedent |

**Failure modes reviewers reject papers for** (most to least damaging)
1. Test or holdout data used for label tuning, threshold choice, feature selection or early stopping. This is leakage L1.3.
2. Features unavailable at issue time, such as an HRRR cycle not yet published or a backfilled METAR. This is leakage L2 / L3.1.
3. CIs or p-values that treat about 1e-4-rate station-hours as independent, which overstates significance.
4. Only ROC/AUC reported on extremely imbalanced data, or AP reported without the base rate.
5. A win only against weak or untuned baselines, or against an uncalibrated index on a probabilistic metric.
6. Comparing with human warnings on raw hit rate without matching false alarms.
7. A headline claim resting on one season with no uncertainty and no seed spread.
8. No data or code availability, or results that cannot be reproduced from the stated commands.

### Gaps
- None of the sources gives a numeric "minimum number of events" for a publishable rare-event study. Adequacy has to be argued through CIs and power.
- The REFORMS item-level wording and the AMS reviewer criteria were not read (CAPTCHA / 403). The checklist above maps to REFORMS module descriptions, not item numbers.
