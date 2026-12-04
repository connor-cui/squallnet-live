# Operating-point, event-oriented and time-oriented verification for rare-event probabilistic nowcasts (SquallNet-Live)

Scope note: ROC/PR/calibration basics and bootstrap theory are covered elsewhere and left out here. Everything below can be computed on a CPU laptop from out-of-fold (OOF) predictions: a table of (station, issue time, P30, P60, P120, P180, onset time if any).

Notation used throughout (2x2 table at one threshold): h = hits, m = misses, f = false alarms, c = correct negatives, n = h+m+f+c. Base rate s = (h+m)/n. H = POD = h/(h+m). F = POFD = f/(f+c). SR = success ratio = h/(h+f). B = frequency bias = (h+f)/(h+m).

Research-process caveat: the Exeter full text of Ferro & Stephenson (2011) returned HTTP 403, and the ProbSevere v2 PDF was not machine-readable. So paper-internal details for those two come from the abstracts, the JWGFVR verification site and search snippets. Each such item is marked.

---

## 1. Contingency-table scores for rare events: how each degenerates as the base rate goes to 0, and which resist base-rate effects and hedging

### Takeaway
At s ≈ 1e-4, CSI, ETS, Heidke and FAR all depend on the base rate and drift toward trivial values, so they cannot be compared across winters with different event counts. Peirce/HK collapses to about POD, which rewards flooding the map with alarms. The odds ratio breaks when cells are zero. SEDI (Ferro & Stephenson 2011) is the score built for this regime: it does not degenerate, it does not depend on the base rate, and it is harder to hedge. Report it together with frequency bias, never alone.

### Cited findings
- JWGFVR (formerly CAWCR) definitions and properties:
  - **POD** = h/(h+m): ignores false alarms, depends on the base rate, and rises if you simply forecast "yes" more often.
  - **FAR (false alarm ratio)** = f/(h+f): ignores misses, depends on the base rate, and FAR = 1 − SR.
  - **POFD (false alarm *rate*)** = f/(c+f): its denominator is observed non-events, not "yes" forecasts, so it is a different quantity from FAR.
  - **Frequency bias** = (h+f)/(h+m): it compares event frequencies only and says nothing about whether forecasts and events line up.
  - **CSI** = h/(h+m+f): ignores correct negatives, cannot tell whether misses or false alarms dominate, and is lower for rarer events.
  - **ETS/Gilbert** = (h − h_r)/(h+m+f − h_r) with h_r = (h+m)(h+f)/n. It ranges from −1/3 to 1.
  - **HK/Peirce** = POD − POFD: independent of the base rate, but for rare events it leans toward POD.
  - **Heidke** = (h+c−E)/(n−E): skill relative to chance.
  - **Odds ratio** = hc/(mf): "Do not use if any of the cells in the contingency table are equal to 0."
  - **ORSS (Yule's Q)** = (hc−mf)/(hc+mf): independent of the marginal totals, so hard to hedge.

  Source: [JWGFVR Forecast Verification site (formerly cawcr.gov.au/projects/verification, which now 301-redirects here)](https://jwgfvr.github.io/forecastverification)
- Rare-event family, as given on the JWGFVR page. Every score runs from −1 to 1, with 0 meaning no skill.
  - EDS = (ln s − ln H)/(ln s + ln H). It tends to 2η−1 as the event frequency goes to 0. It ignores bias, so it must be shown together with frequency bias.
  - SEDS = (ln q − ln H)/(ln s + ln H), where q = (h+f)/n.
  - EDI = (ln F − ln H)/(ln F + ln H). It is independent of the base rate, but biased forecasts can optimize it.
  - SEDI = [ln F − ln H − ln(1−F) + ln(1−H)] / [ln F + ln H + ln(1−F) + ln(1−H)]. It is independent of the base rate and approaches 1 only as the forecast approaches perfection.

  Source: [JWGFVR](https://jwgfvr.github.io/forecastverification)
- Ferro & Stephenson (2011), "Extremal Dependence Indices: Improved Verification Measures for Deterministic Forecasts of Rare Binary Events," *Weather and Forecasting*, DOI 10.1175/WAF-D-10-05030.1.
  - The abstract says traditional scores approach trivial values as events become rarer.
  - It says EDS and SEDS have drawbacks: EDS can be hedged easily, and both depend on the base rate.
  - It describes EDI and SEDI as non-degenerating, base-rate independent, asymptotically equitable and harder to hedge, with regular isopleths that match symmetric and asymmetric ROC curves.

  Source: [Exeter ORE record](https://ore.exeter.ac.uk/repository/handle/10871/8521). Full text not read (HTTP 403).
- Stephenson, Casati, Ferro & Wilson (2008), "The extreme dependency score: a non-vanishing measure for forecasts of rare events," *Meteorological Applications* 15(1), 41–50, proposed the EDS. The citation is consistent with Ferro & Stephenson (2011) describing EDS as the earlier non-degenerating score. **UNVERIFIED:** the DOI 10.1002/met.53 and the page numbers were not confirmed in this session. Source: [Exeter ORE record of Ferro & Stephenson 2011](https://ore.exeter.ac.uk/repository/handle/10871/8521?show=full)
- Hogan, Ferro, Jolliffe & Stephenson (2010), "Equitability revisited: why the 'equitable threat score' is not equitable," *Weather and Forecasting* 25(2), 710–726, DOI 10.1175/2009WAF2222350.1:
  - ETS fails both of the Gandin–Murphy equitability requirements and meets the first only as the sample size becomes infinite ("asymptotically equitable").
  - A random forecast's expected ETS stays positive at finite sample sizes.
  - ORSS and SEDS are more strongly inequitable than ETS, particularly for rare events.
  - Asymptotically equitable scores can be rescaled to become truly equitable.

  Sources: [Reading CentAUR](https://centaur.reading.ac.uk/16253), [Exeter ORE](https://ore.exeter.ac.uk/repository/handle/10871/8502)

### Inferences (worked out for SquallNet numbers)
- **Peirce/HK with alarms at 3x the events (B = 3).**
  - F ≈ 2 × 45 / (207 × ~3600 station-hours per winter), which is about 1e-4, so PSS ≈ POD.
  - PSS therefore barely penalizes false alarms in this regime. Doubling the alarms (B = 6) still leaves F < 1e-3.
  - Conclusion: do not rank methods by PSS or by ROC-AUC-like quantities at a free threshold. Compare them at a fixed B.
- **Algebraic identities worth using in reports** (derived from the definitions above):
  - SR = POD/B.
  - CSI = 1/(1/POD + 1/SR − 1).
  - At bias B, CSI ≤ 1/B and SR ≤ 1/B. So at B = 3 the best possible CSI is 0.33 and the best possible SR is 0.33.
  - Stating these ceilings stops a judge from reading "CSI 0.15 at B = 3" as poor. It is 45% of the ceiling.
- **Label noise caps every score** (about 70% label precision).
  - About 30% of labelled onsets are not real squalls, so even a perfect squall forecaster's measured POD tops out near 0.7.
  - Real squalls the label missed are counted as false alarms, which pushes measured SR down.
  - Comparisons between methods on the same labels stay fair. Absolute values are not comparable with the NWS warning literature.
- **The odds ratio and ORSS** will often hit zero cells at a single station or a single winter (h = 0 or m = 0). Use them only on pooled tables.
- **Recommended contingency set to report at each operating point:**
  - B and the raw counts (h, m, f);
  - POD, SR, CSI;
  - SEDI.

  Use ETS only if a reviewer expects it, with the Hogan et al. caveat. Skip Heidke (≈ ETS-like for rare events and redundant) and the odds ratio (zero cells).

### Gaps
- I could not read Ferro & Stephenson (2011)'s own text on (a) whether SEDI should be computed after recalibrating forecasts to B = 1, and (b) its sampling variance formula. The abstract mentions neither. **UNVERIFIED** whether the paper recommends comparisons at a fixed bias. The JWGFVR page only says EDS should be "presented with frequency bias."
- I found no sourced statement of a minimum event count needed for SEDI to be stable.

---

## 2. Performance diagrams (Roebber 2009)

### Takeaway
The performance diagram plots POD (y) against SR (x), with CSI curves and bias rays drawn as background lines. It is the standard way to show several methods and thresholds on one panel. Each method becomes a curve traced as its threshold sweeps, so "which method is better at matched bias" can be read straight off the B = 3 ray.

### Cited findings
- Roebber, P. J. (2009), "Visualizing Multiple Measures of Forecast Quality," *Weather and Forecasting* 24, 601–608:
  - it shows POD, SR (= 1 − FAR), bias and CSI on one diagram by exploiting their geometric relation;
  - it is conceptually similar to a Taylor diagram;
  - a perfect forecast sits in the upper right;
  - skill is judged against a baseline such as climatology or persistence, and sampling variability is estimated by bootstrap.

  Sources: [Roebber page hosted by CAWCR](https://cawcr.gov.au/projects/verification/Roebber/PerformanceDiagram.html), [R verification::performance.diagram docs](https://search.r-project.org/CRAN/refmans/verification/html/performance.diagram.html)
- The R `verification` package implements `performance.diagram`, and the JWGFVR site lists the diagram among its standard categorical methods. Sources: [rdrr.io](https://rdrr.io/cran/verification/man/performance.diagram.html), [JWGFVR](https://jwgfvr.github.io/forecastverification)
- **UNVERIFIED** (DOI not confirmed in-session): Roebber (2009) DOI 10.1175/2008WAF2222159.1.

### Inferences
- **How to build it here:**
  - Plot each method (hazard, LightGBM variants, SSP, HRRR visibility, persistence, LAMP) as a threshold-sweep curve, one panel per horizon.
  - Mark the B = 1, 2, 3 and 5 points with symbols.
  - Overlay NWS Snow Squall Warnings as a single point on the warning-eligible subset.
  - Add the CSI isolines and bias rays.
- **How to read it:**
  - A method whose curve is up and to the right of another, along the same bias ray, wins at matched alarm budget. That is the fair comparison.
  - If two curves cross, the winner depends on the operating point. Report the crossing and do not claim an overall win.
  - Plot each winter's OOF B = 3 point for one method. If the points scatter mostly along a bias ray (POD and SR moving together), the change is in event predictability. If they scatter across bias rays, the threshold is not holding the alarm rate.
- **Cost:** with about 40 events per winter, POD moves in steps of 0.025. Draw curves as step plots or with bootstrap boxes (bootstrap method covered elsewhere).

### Gaps
- No sourced guidance was found on plotting multiple folds or winters on one performance diagram. The scatter-per-winter idea above is my suggestion.

---

## 3. Threshold stability across winters/folds, and threshold-free value curves

### Takeaway
A max-CSI threshold is the argmax of a flat, noisy curve. Its location also depends on the CSI that can be achieved that winter, so it should not be expected to transfer. Fixing the alarm budget (a bias, an alarm-rate quantile, or a pooled-fold threshold) transfers much better, because it does not use the target winter's outcomes. To avoid betting on any single threshold, report relative economic value (Richardson 2000) or decision curves (Vickers & Elkin 2006) over a range of cost/loss ratios.

### Cited findings
- **ProbSevere shows the flat CSI plateau.**
  - The CIMSS performance summary reports maximum CSI ≈ 0.42 at the 50% threshold against NWS warnings, with a broad maximum of about 0.40 from 30% to 70%.
  - Against storm reports the maximum CSI was ≈ 0.40 at 70%.

  So the max-CSI threshold moves with the choice of truth even when skill barely changes. Source: [CIMSS ProbSevere model performance page (seen as a search snippet, page not fetched)](https://cimss.ssec.wisc.edu/severe_conv/training/slides/model_performance.html)
- ProbSevere v2.0 (Cintineo et al. 2020, *Weather and Forecasting*, DOI 10.1175/WAF-D-19-0242.1) reportedly found that the optimal probability threshold varies by U.S. region. Source: [CIMSS PDF](https://cimss.ssec.wisc.edu/severe_conv/training/wafd190242.pdf). **UNVERIFIED:** the PDF text was not machine-readable here, and the regional-threshold claim comes from a search snippet.
- **Relative economic value** (Richardson 2000, "Skill and relative economic value of the ECMWF ensemble prediction system," QJRMS 126, 649–668, DOI 10.1002/qj.49712656313):
  - value is the expected-expense skill score relative to climatology, scaled by a perfect forecast;
  - it is plotted against the cost/loss ratio C/L, and its range is −∞ to 1;
  - for probability forecasts, the system's value is the upper envelope across probability thresholds.

  Sources: [ECMWF eLibrary](https://www.ecmwf.int/en/elibrary/11903-skill-and-relative-economic-value-ecmwf-ensemble-prediction-system), [JWGFVR](https://jwgfvr.github.io/forecastverification)
- Wilks (2001) is cited on the JWGFVR site with Richardson for value scores. **UNVERIFIED** full reference (believed to be Wilks, D. S. 2001, "A skill score based on economic value for probability forecasts," *Meteorological Applications* 8, 209–219), not confirmed in-session. Source: [JWGFVR](https://jwgfvr.github.io/forecastverification)
- **Decision curve analysis** (Vickers & Elkin 2006, "Decision curve analysis: a novel method for evaluating prediction models," *Medical Decision Making* 26(6), 565–574, PMID 17099194):
  - the threshold probability p_t encodes the relative harm of a false positive versus a false negative;
  - net benefit is plotted against p_t, which shows the range of thresholds where a model has value, how much benefit it gives, and which model is best.

  Later extensions cover overfit correction, confidence intervals, and censored and competing-risk data ([Vickers et al. 2008, BMC Med Inform Decis Mak](https://pmc.ncbi.nlm.nih.gov/articles/PMC2577036)). Source: [PubMed 17099194](https://pubmed.ncbi.nlm.nih.gov/17099194/). **UNVERIFIED:** DOI 10.1177/0272989X06295361.

### Inferences
- **Why the max-CSI threshold jumped between winters:**
  - With about 40 events, one extra hit moves POD by 0.025. The binomial SE of POD near 0.5 is √(0.25/40) ≈ 0.08 (simple arithmetic, not a bootstrap claim).
  - The CSI-vs-threshold curve is flat near its top (the ProbSevere plateau above), so its argmax moves a lot under small noise.
  - For calibrated probabilities, the F1-optimal threshold equals F1*/2. Because CSI = F1/(2−F1), the CSI-optimal threshold is CSI*/(1+CSI*).

    That means the best threshold depends on the CSI that can be achieved that winter. A winter with weaker predictability (lower CSI*) has a lower optimal threshold, so a threshold tuned on an easy winter is too strict on a hard one.

    **UNVERIFIED:** the F1*/2 result is from Lipton, Elkan & Narayanaswamy (2014), "Optimal thresholding of classifiers to maximize F1," which was not checked in this session. The CSI mapping is algebra.
- **Why B = 3 transferred better:**
  - A threshold set as a quantile of the forecast distribution (alarm fraction = 3 × expected base rate) uses no outcome labels from the target winter.
  - Its only error comes from the year-to-year change in event count and forecast distribution.
  - For the frozen live model this is also implementable in real time: set the threshold to the (1 − 3·ŝ) quantile of the calibration-winter OOF probabilities, where ŝ is the climatological base rate.
- **Threshold-choice options, ranked for stability** (my judgement):
  1. A fixed alarm rate (a quantile of the pooled OOF forecasts) or a fixed bias, chosen in advance.
  2. A threshold chosen on pooled folds or winters, maximizing the summed contingency table rather than averaging per-fold argmaxes.
  3. A per-winter max-CSI threshold, which is unstable and should not be used for gates.

  Also report CSI and SEDI over a band of bias (B from 1 to 5) to show the conclusion does not hinge on B = 3.
- **Value curve:**
  - Compute V(α) for α = C/L on a log grid from about 1e-5 to 1e-1, using each method's best threshold per α (the upper envelope). The standard formula from Richardson 2000 is:

    V = [min(α, s) − F·α(1−s) + H·s(1−α) − s] / [min(α, s) − s·α].

    The exact form was not re-checked against the paper text in this session, so treat it as **UNVERIFIED**.
  - Peak value occurs at α ≈ s and equals PSS (H − F) for that threshold. This is a well-known Richardson result, also **UNVERIFIED** from the paper text.

    Because s ≈ 1e-4 here, the peak sits at tiny C/L. Users with C/L ≫ s (most road or aviation users) see much lower value. Show the curve and do not quote a single number.
- **Decision curves vs value curves:** net benefit NB(p_t) = TP/n − (FP/n)·p_t/(1−p_t). It is the same expected-utility logic as cost-loss with p_t ≡ α, written in the medical-statistics convention. Value curves are the meteorological standard (JWGFVR lists them, DCA is not listed), so use value curves for the judges and mention DCA as the equivalent.

### Gaps
- No meteorological source was found that formally recommends bias-matched or fixed-alarm-rate thresholds over max-CSI thresholds for gates. The argument above rests on the algebra and the ProbSevere evidence, not on a cited guideline.
- Sampling distributions of argmax thresholds with about 40 events: no source found. They can be checked directly by resampling events across the three training winters.

---

## 4. Event-oriented verification for nowcasts: onset-level vs hour-level scoring, tolerance windows, lead-time distributions, alert objects and neighbourhood verification

### Takeaway
Hourly contingency scoring counts one long squall-warning episode as many false alarms or many hits, and it penalizes an alarm issued 20 minutes too early. Operational warning verification (NWS, ProbSevere) is event- and object-based: POD counts events that were warned, FAR counts warnings that did not verify, and lead time is measured from the first alert to event onset. Neighbourhood ("fuzzy") ideas carry over to station time series as temporal windows and as radii between stations. FSS itself is a gridded-field score.

### Cited findings
- **NWS warning verification:**
  - POD is the fraction of events that were warned, and FAR is the fraction of warnings that did not verify.
  - Lead time is the warning issuance time minus the time the verifying event first occurs in the warned area.
  - An event already underway when the warning is issued gets zero lead time.
  - The archived NWS verification supplement (2004) computes lead time per zone, gives unwarned events a lead time of zero, and reports the percent of events with zero lead time, which includes misses.

  Sources: [NWS Directive 10-1601 archive, 2004](https://www.nws.noaa.gov/directives/010/archive/pd01016001e012004a.pdf), [NWS PD 10-16 current directive](https://www.weather.gov/media/directives/010_pdfs/pd01005013curr.pdf)
- The Snow Squall Warning is a short-fuse product (about an hour or less of lead time). Longer-range statements and outlooks handle hours-to-days lead times. Source: [NWS Burlington AMS R2O extended abstract](https://www.weather.gov/media/btv/research/AMS%20R2O%20Conf._Snow%20SquallExtendedAbstract.pdf)
- **ProbSevere is verified on storm objects at probability thresholds**, with lead time measured before the first local storm report. The CIMSS summary reports:
  - median lead time > 30 min at the 30% and 50% thresholds;
  - > 20 min at 70%;
  - > 15 min at 90%.

  A NOAA project description says ProbSevere, while less skilful than NWS warnings, adds about 14 min of lead time. Sources: [CIMSS model performance page (search snippet)](https://cimss.ssec.wisc.edu/severe_conv/training/slides/model_performance.html), [GOES-R project description (search snippet)](https://www-prod.goesr.woc.noaa.gov/users/risk-reduce/FY%2017%20Starts/421_Pavolonis_project_description.pdf)
- **Neighbourhood verification:**
  - Ebert (2008) put about 12 neighbourhood/fuzzy methods into one framework. Each relaxes exact matching through a window around points.
  - Varying the window size shows the scales where a forecast has useful skill.
  - Each method implies a particular decision model of what counts as a good forecast.

  Source: [JWGFVR](https://jwgfvr.github.io/forecastverification). **UNVERIFIED** full citation: Ebert, E. E. (2008), *Meteorological Applications* 15, 51–64.
- **Fractions skill score** (Roberts & Lean 2008, *Monthly Weather Review* 136, 78–97):
  - FSS = 1 − mean(P_f − P_o)² / [mean P_f² + mean P_o²], where P_f and P_o are the forecast and observed event fractions in windows;
  - it ranges from 0 to 1, and "useful" skill is FSS > 0.5 + f_o/2;
  - it is very sensitive to rare events and scores 0 if events are forecast where none occur, or the reverse.

  Source: [JWGFVR](https://jwgfvr.github.io/forecastverification). **UNVERIFIED:** DOI 10.1175/2007MWR2123.1.
- The JWGFVR site also lists practically perfect hindcasts (Hitchens et al. 2013) as a neighbourhood-type reference for rare severe events. Source: [JWGFVR](https://jwgfvr.github.io/forecastverification)

### Inferences (concrete definitions to compute from OOF tables)
- **Onset-level POD at horizon W:** an onset at time t₀ counts as a hit if any issuance at time i with t₀ − W ≤ i < t₀ had P_W ≥ threshold. Report it next to hourly POD.

  Onset-level POD > hourly POD means the model catches events but not on every issuance. That is fine for warning use.
- **Lead-time distribution:** for each detected onset, lead = t₀ − (first issuance, in the continuous run of alarms before t₀, that exceeded the threshold).
  - Report the median, the IQR and the percent with lead ≤ 0, NWS-style (missed events count as zero lead).
  - Because issuance is hourly at HH:20, lead time is quantized to about 60 min steps plus the onset minute. Show it as a histogram by issuance slot, not as a smooth density.
- **Alert objects:**
  - Merge consecutive above-threshold issuances at a station into one alert that lasts from the first issuance to the last issuance plus W.
  - An alert is *verified* if an onset falls inside it, extended by a tolerance (for example +30 min late, to allow for label timing noise).
  - Alert-level FAR is the number of unverified alerts divided by all alerts.
  - This stops one stormy afternoon from counting as 5 false alarms, and it matches how NWS warning FAR is counted per warning.
- **Tolerance windows:** count an onset within ±τ (τ = 15 or 30 min) of the window edge as a "near-hit". Report results for τ = 0 and for τ > 0.

  If scores jump with τ, the label's onset time (based on 5-min or hourly ASOS) is noisier than the forecast's timing error. Fix the label timing before tuning the model.
- **Spatial neighbourhood for stations:** squalls are mesoscale bands that cross several stations.
  - A "neighbourhood hit" is an alarm at station A when an onset happens at any station within R km (R = 25, 50, 100) inside the window.
  - Plotting CSI against R is the station analogue of Ebert's scale analysis.

  FSS is defined on gridded fractions. With about 207 irregular stations, a station-radius fraction version is possible, but it is non-standard. Label it as an adaptation, not as FSS.
- **Temporal neighbourhood (single station):** compare fractions of alarm issuances with fractions of event minutes in sliding windows of 1, 2 and 3 h. This is a 1-D FSS on time series and is cheap to compute.
- **Matched-FAR comparison with NWS warnings** (already a project rule):
  - Use alert-object FAR for SquallNet so the unit matches warning-level FAR.
  - Restrict both to warning-eligible events.
  - Compare POD and median lead time at the threshold where SquallNet's alert FAR equals the warnings' FAR.

### Gaps
- I found no published Snow Squall Warning POD, FAR or lead-time statistics, and no current snow-squall-specific verification directive. The general NWS warning definitions above are the closest sourced practice.
- The ProbSevere object-matching details (time windows, how reports are matched to objects) could not be read from the v2 paper PDF.

---

## 5. Horizon diagnostics: why skill does not grow with the lead window, AP normalization, and survival-analysis verification

### Takeaway
Equal AP at 60 and 180 min is a decline in skill, not a flat line, because the base rate of "onset within 180 min" is roughly 3x the 60-min base rate, and AP's no-skill level equals the base rate. Normalize AP (AP/base rate, or PR-Gain) before comparing horizons. Then check whether the hazard model can produce horizon-specific rankings at all. Survival metrics (cumulative/dynamic time-dependent AUC, incident AUC per segment, time-dependent Brier, Antolini's concordance) separate "ranks who is at risk" from "ranks *when*".

### Cited findings
- **PR-Gain (Flach & Kull 2015)**, "Precision-Recall-Gain Curves: PR Analysis Done Right," NeurIPS 2015, pp. 838–846:
  - standard PR analysis uses incoherent scales;
  - PR-Gain rescales the axes so that the area under the curve relates to expected F1, in a similar way to how AUROC relates to expected accuracy;
  - all F_β-optimal thresholds can be found from one curve.

  Gains are defined relative to the prevalence π, for example precision gain = (Prec − π)/((1 − π)·Prec). Sources: [NeurIPS paper PDF](https://papers.nips.cc/paper/2015/file/33e8075e9970de0cfea955afd4644bb2-Paper.pdf), [project page](https://www.cs.bris.ac.uk/~flach/PRGcurves/), [gain formula as restated by a later paper, arXiv 2007.01905](https://arxiv.org/pdf/2007.01905v2)
- **Time-dependent AUC (Heagerty & Zheng 2005, *Biometrics*):**
  - cases are *incident* if T = t (incident/dynamic AUC) and *cumulative* if T ≤ t (cumulative/dynamic AUC);
  - the C-index can be written as a weighted average of incident time-dependent AUCs over time.

  Source: [Blanche et al.-style review, arXiv 2406.04167](https://arxiv.org/html/2406.04167v1). **UNVERIFIED:** volume 61, pp. 92–105, DOI 10.1111/j.0006-341X.2005.030814.x.
- **Antolini et al. (2005) time-dependent concordance:** a pair is concordant if the predicted *survival probabilities* (not a single risk score) are ordered correctly at the shorter outcome time. It is the most common C-index in neural and discrete-time survival work (Kvamme & Borgan 2019; Kvamme et al. 2019). Sources: [arXiv 2406.04167](https://arxiv.org/html/2406.04167v1), [Sonabend et al. "Avoiding C-hacking", arXiv 2112.04828](https://arxiv.org/pdf/2112.04828)
- **Discrete-time concordance:** for discrete-time units, the formula, convergence and convergence proof of time-dependent concordance are the same as in continuous time. Source: [arXiv 2504.05630](https://arxiv.org/pdf/2504.05630)
- **UNVERIFIED** (not checked in-session):
  - Graf, Schmoor, Sauerbrei & Schumacher (1999), *Statistics in Medicine* 18, 2529–2545: the time-dependent Brier score with inverse-probability-of-censoring weights, and the integrated Brier score.
  - Kvamme & Borgan's discrete-time formulation, in "Continuous and discrete-time survival prediction with neural networks," arXiv 1910.06724 / *Lifetime Data Analysis* 2021.

### Inferences (diagnostic recipe for the 60→180 min plateau)
1. **Normalize first.**
   - Compute s_W = the fraction of station-issuances with an onset within W for W = 30, 60, 120 and 180.
   - Report AP lift = AP_W / s_W and PRG-AUC for each horizon.
   - Example: if s_180 ≈ 3·s_60 and AP is 0.038 at both, lift falls about 3x. The hazard model then *loses* relative skill with horizon.
   - LightGBM going from 0.042 to 0.053 may also be a lift decline. Check before claiming LightGBM "gains skill".
2. **Check whether the hazard model can rank differently by horizon.**
   - If the piecewise-constant hazard is h_k(x) = exp(α_k + βᵀx) with β shared across segments (proportional hazards), then P_W = 1 − exp(−e^{βᵀx}·Σ_{k≤W} e^{α_k}) is a monotone function of the same score βᵀx for every W.
   - All horizons then have *identical rankings*, so every ranking metric (AUC, AP up to label differences, performance-diagram shape) differs only through the labels. The model cannot learn that "trigger is imminent" and "environment is primed for later" are different signals.
   - Diagnostic: the Spearman correlation between P30 and P180 across station-issuances. If it is ≈ 1.0, this is the cause.
   - Fix: segment-specific coefficients (β_k, or interactions between segment and features), or fit separate per-segment heads. This is what the per-horizon LightGBM effectively does.
   - Monotonic constraints (the project's physics structure) can still hold within each segment.
3. **Incremental vs cumulative windows.** Score "onset in (60, 180] given no onset in [0, 60]" separately (the incremental window).
   - If cumulative AP at 180 is driven by the 0–60 events, the cumulative score hides poor long-lead skill.
   - The incremental incident AUC for each segment k (cases: onset in segment k; controls: still event-free at the end of segment k) is the Heagerty–Zheng incident/dynamic AUC. It shows directly which segments carry skill.
4. **Per-segment hazard skill.**
   - For each segment, compute the AUC/AP of the segment hazard h_k among the at-risk issuances (the discrete-time risk set).
   - Flat-high-then-noise means the predictors only describe near-term triggers. Look at features with longer memory, such as upstream stations, HRRR at later valid times or advection terms.
   - Uniformly low means the label timing is too noisy for the 30-min segments. Coarsen the segments.
5. **Time-dependent Brier at each W, and the integrated Brier.**
   - Censoring here is mostly administrative (end of the 180-min window, data gaps), so IPCW weights are close to 1. The time-dependent Brier reduces to per-horizon Brier on non-missing windows.
   - It mixes calibration with resolution, which another researcher covers. The use here is only to see whether degradation with W comes from resolution or from reliability.
6. **Concordance (Antolini).** One number for "orders *when* the onset happens". It fits the hazard model because it uses the whole predicted survival curve.
   - It is dominated by the huge number of event-free pairs. With s ≈ 1e-4 it behaves like an AUC.
   - Report it as a secondary metric only. It is not standard in meteorological verification.

### Gaps
- No meteorological-verification source was found that uses time-dependent AUC or a C-index for nowcasts. Their use here is borrowed from biostatistics.
- The exact formulas of Graf et al. (1999) and Kvamme & Borgan were not verified in-session.

---

## 6. Which metrics are standard in meteorological verification, and which bad pattern points to which fix

### Takeaway
The JWGFVR site treats the following as standard: the contingency scores (POD, FAR, POFD, bias, CSI, ETS, HK, HSS, odds ratio/ORSS), the extreme-dependence family (EDS, SEDS, EDI, SEDI), performance diagrams, relative value, FSS/neighbourhood methods and practically perfect hindcasts. Event or object lead time is standard in NWS and ProbSevere warning verification. AP/PRG, decision curves, time-dependent AUC and the C-index come from ML and biostatistics and need a one-line justification when shown to meteorology judges.

### Cited findings
- **Standard on the JWGFVR site:** POD, FAR, POFD, SR, bias, CSI, ETS, HK, HSS, odds ratio, ORSS, EDS, SEDS, EDI, SEDI, performance diagram (Roebber 2009), relative value (Richardson 2000; Wilks 2001), FSS (Roberts & Lean 2008), the neighbourhood framework (Ebert 2008) and practically perfect hindcasts (Hitchens et al. 2013). Source: [JWGFVR](https://jwgfvr.github.io/forecastverification)
- **Standard NWS warning metrics:** POD, FAR, lead time (zero for events underway or missed), percent of events with zero lead time. Source: [NWS directive archive](https://www.nws.noaa.gov/directives/010/archive/pd01016001e012004a.pdf)
- **ProbSevere** reports CSI by probability threshold and median lead time by threshold. Source: [CIMSS (search snippet)](https://cimss.ssec.wisc.edu/severe_conv/training/slides/model_performance.html)
- **ETS's "equitable" label is technically wrong** for finite samples (Hogan et al. 2010). Source: [CentAUR](https://centaur.reading.ac.uk/16253)
- **Not standard in meteorology:** decision curve analysis (medical, Vickers & Elkin 2006) and PRG (machine learning, Flach & Kull 2015). Sources: [PubMed](https://pubmed.ncbi.nlm.nih.gov/17099194/), [NeurIPS](https://papers.nips.cc/paper/2015/file/33e8075e9970de0cfea955afd4644bb2-Paper.pdf)

### Inferences: pattern-to-fix table (my synthesis; each row is computable from OOF predictions)

| Observed pattern | Most likely cause | Check | Fix |
|---|---|---|---|
| Max-CSI threshold differs a lot between winters, while CSI at the shared B = 3 is similar | Flat CSI plateau plus about 40 events; optimal threshold ≈ CSI*/(1+CSI*) moves with each winter's predictability | Plot CSI against the threshold for each winter; count events near the argmax | Pre-register a fixed bias or alarm-rate quantile; report the CSI and SEDI band over B = 1–5 |
| CSI ranking of two methods flips with threshold | Their performance-diagram curves cross | Overlay the curves; read along the bias rays | Compare at a pre-registered B; report value curves for the full picture |
| High PSS/HK but low CSI | PSS ≈ POD when s ≈ 1e-4, so alarm-flooding is rewarded | Look at B and the false-alarm count | Do not use PSS for ranking; use SEDI plus B |
| Hourly POD low, onset-level POD high | Detects events but not on every issuance | Lead-time histogram | Fine for warnings; use alert-object verification as the primary event score |
| Scores jump with a ±15–30 min tolerance | Label onset-time noise is larger than the forecast's timing error | Compare the label timing with 1-min/5-min ASOS | Fix the label timing (before the label commit), or adopt the tolerance window up front |
| Many false alarms at stations next to real onsets | Spatial displacement of a correctly forecast squall band | Neighbourhood-radius CSI curve | Report radius-based scores as a secondary result; consider upstream/neighbour features |
| AP flat or falling from 60 to 180 min while the base rate rises | Relative skill falls with horizon; possibly a proportional-hazards structure forcing the same ranking | AP lift / PRG by horizon; Spearman(P30, P180) ≈ 1 | Segment-specific coefficients or per-horizon heads; features with longer-range information |
| Incident AUC high in segment 1, ≈ 0.5 later | Predictors only describe imminent triggers | Per-segment hazard AUC on the at-risk set | Add advection/upstream/HRRR-later-hour features; or limit the claim to 0–60 min |
| Good value only near C/L ≈ base rate | Skill is concentrated at very low thresholds | Value curve V(α) | State which user class benefits; do not claim general value |
| Odds ratio/ORSS undefined or unstable | Zero cells per winter or per station | Look at the cell counts | Pool before computing, or drop these scores |
| SquallNet POD > warning POD, but at higher FAR | Unmatched operating points | Alert-object FAR | Compare at matched FAR on warning-eligible events (project rule) |

- **Minimal report set I would recommend per method, horizon and winter:**
  - B, h, m, f, POD, SR, CSI and SEDI at pre-registered B values (1, 3);
  - a performance diagram;
  - a relative value curve;
  - onset-level POD, alert-object FAR and the lead-time distribution;
  - AP lift (or PRG) by horizon, plus per-segment incident AUC for the hazard model.

### Gaps
- No WMO/JWGFVR guideline was found that specifically covers threshold selection for gate tests in research nowcasts.
- No source was found on how best to combine label-noise rates with contingency scores, for example correcting POD for 70% label precision. Any such correction would need its own justification.
- Jolliffe & Stephenson (*Forecast Verification*, 2nd ed., 2012) and Wilks (*Statistical Methods in the Atmospheric Sciences*) were not consulted directly in this session. Specific chapter claims from them are not included.
