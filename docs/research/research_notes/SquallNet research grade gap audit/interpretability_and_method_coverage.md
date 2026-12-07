AI-assisted (Claude), 2026-12-07, see `ai_log.md`. Research notes for a report writer, not project text. Connor builds his bibliography only from sources he has read himself (ISEF rule; see `docs/isef/citation_check.md`).

# Interpretability and method coverage: what a research-grade snow-squall nowcasting study is expected to use or discuss

Session method: 16 tool calls (web searches, one page fetch, and reads of existing repo notes). Citations already confirmed in `docs/isef/citation_check.md` (Crossref or publisher page, 2026-12-06) are marked **(repo-confirmed)**. Citations confirmed by a search result in this session are marked **(verified this session)**. Citations that appear in earlier repo notes but were never checked are marked **(repo, not re-verified)**. Anything recalled from memory or not confirmed is marked **UNVERIFIED**. Labels: **[Expected]** = expected by reviewers; **[Nice]** = nice to have.

## 1. Interpretable and physics-guided ML: how published work shows physical interpretability, and how to show that learned ingredient curves are physical rather than artefacts

### Takeaway
The meteorology XAI literature expects (a) more than one interpretation method, cross-checked; (b) methods suited to correlated inputs (ALE rather than PDP; SHAP with stated caveats); (c) a known-ground-truth benchmark, because XAI methods often disagree and can mislead; and (d) checks that learned relations match physical expectations. SquallNet's model is interpretable by construction (additive ingredient curves), which is the stronger position, but reviewers will still ask for synthetic-truth recovery, seed and winter stability of the curves, ablations, and a side-by-side with post-hoc explanations of the GBM.

### Cited Findings
- **[Expected] McGovern et al. 2019, "Making the Black Box More Transparent", BAMS 100(11), 2175–2199, doi:10.1175/BAMS-D-18-0195.1.** Demonstrates permutation importance, partial dependence, saliency, backward optimisation and other methods on severe-weather ML models to check whether learned relations are physically plausible. — [doi.org/10.1175/BAMS-D-18-0195.1](https://doi.org/10.1175/BAMS-D-18-0195.1) (marked verified in `research_notes/Rare event forecast diagnostic metrics/error_analysis_fixes.md:127`)
- **[Expected] Mamalakis, Barnes & Ebert-Uphoff 2022, "Investigating the fidelity of explainable artificial intelligence methods for applications of convolutional neural networks in geoscience", AIES 1(4), e220012, doi:10.1175/AIES-D-22-0012.1.** XAI methods are first tested on an idealised attribution benchmark where the true explanation is known, then on a climate CNN. They report problems including gradient shattering and the inability of some methods to tell the sign of an attribution. — [arXiv 2202.03407](https://arxiv.org/abs/2202.03407v2); [NSF PAR record](https://par.nsf.gov/biblio/10352708) (verified this session)
- The idea that matters for SquallNet is that **fidelity is tested on a benchmark with known ground truth**. SquallNet's planned synthetic-truth recovery test (plant a known SSP-plus-trigger hazard on the real feature matrix and refit) is the tabular-model analogue. The repo's 2026-12-06 audit already ranked it the top future item. — [Mamalakis et al. 2022](https://arxiv.org/abs/2202.03407v2); `docs/research/reports/SquallNet audit and literature review.md:111`
- **[Expected] Flora, Potvin, McGovern & Handler 2024, AIES 3(1), doi:10.1175/AIES-D-23-0018.1.** An atmospheric-science XAI tutorial covering SHAP, SAGE and ALE, with open code. — [doi.org/10.1175/AIES-D-23-0018.1](https://doi.org/10.1175/AIES-D-23-0018.1) (marked verified in repo notes, `error_analysis_fixes.md:126`)
- **[Expected for the GBM challenger] ALE plots** (Apley & Zhu 2020, JRSS-B 82(4), 1059–1086, doi:10.1111/rssb.12377) avoid the extrapolation problem that PDPs have with correlated inputs. SSP ingredients are correlated: RH, wind and instability co-vary in cold-air outbreaks. — **UNVERIFIED** (listed as unverified in `error_analysis_fixes.md:125`)
- **[Expected] SHAP with caveats.** TreeSHAP gives exact Shapley values for trees, and SHAP interaction values separate main effects from pairwise effects. — [Lundberg et al. 2020, Nature Machine Intelligence 2, 56–67, doi:10.1038/s42256-019-0138-9](https://doi.org/10.1038/s42256-019-0138-9) (marked verified in repo notes). The original SHAP paper (Lundberg & Lee 2017, NeurIPS, [arXiv 1705.07874](https://arxiv.org/abs/1705.07874)) is **UNVERIFIED**.
- A 2025 PLoS ONE paper on blowing-snow detection used XGBoost with SHAP and found maximum wind speed, average wind speed, air temperature and humidity most influential. This is the closest winter-visibility example of SHAP used as physical evidence. — [PLoS ONE, doi:10.1371/journal.pone.0318835](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0318835) (verified this session, from search summary only)
- **[Expected] Physics-guided ML reviews.** Willard, Jia, Xu, Steinbach & Kumar, "Integrating Scientific Knowledge with Machine Learning for Engineering and Environmental Systems", *ACM Computing Surveys* 55(4), Article 66 (2022), doi:10.1145/3514228. A taxonomy of physics-ML hybrids: physics-guided loss, architecture, initialisation, residual modelling and hybrid models. — [arXiv 2003.04919](https://arxiv.org/abs/2003.04919v6); [UMN Experts record](https://experts.umn.edu/en/publications/integrating-scientific-knowledge-with-machine-learning-for-engine/) (verified this session). SquallNet fits two of its categories: **physics-guided architecture** (an SSP-shaped log-additive hazard with monotone curves) and **residual modelling** (the physics-offset LightGBM).
- **[Expected] Kashinath et al. 2021, "Physics-informed machine learning: case studies for weather and climate modelling", Phil. Trans. R. Soc. A, doi:10.1098/rsta.2020.0093.** — [doi.org/10.1098/rsta.2020.0093](https://doi.org/10.1098/rsta.2020.0093) (repo, not re-verified; the title is from memory and **UNVERIFIED**). Earlier repo notes cite it for "evaluate on rare events" and "set realistic objectives".
- **[Nice] Physically rescaled ("climate-invariant") inputs transfer better across climates** (Beucler et al., [arXiv 2112.08440](https://arxiv.org/abs/2112.08440)). This is the right citation for SquallNet's leave-region-out transfer test. — (repo, not re-verified)
- **[Expected] Monotone constraints need a written physical justification per ingredient**, and the monotone-network literature is already confirmed in the repo: Sill 1998 (NIPS 10) and Runje & Shankaranarayana 2023 (ICML, PMLR 202). — `docs/isef/citation_check.md` C18–C19 (repo-confirmed). Calibrated monotone lattice bases (Gupta et al. 2016, [arXiv 1505.06378](https://arxiv.org/pdf/1505.06378.pdf)) are a precedent for I-spline-style bases. (repo, not re-verified)
- **Permutation importance under correlated inputs is misleading.** Repo notes cite Hooker et al. for this ("Unrestricted permutation forces extrapolation", Statistics and Computing 2021). — **UNVERIFIED** (`error_analysis_fixes.md:361` lists Hooker 2021 as unverified). Use grouped, drop-group refits instead, already planned in `reports/SquallNet method critique.md:67`.

### Inferences
- **What reviewers expect for curve credibility (a five-part evidence ladder):**
  1. **Synthetic-truth recovery.** Plant known curves at realistic and inflated positive counts. This is the direct analogue of Mamalakis's benchmark idea. [Expected]
  2. **Stability.** Overlay curves across ≥5 seeds and across leave-one-winter-out folds, with bootstrap bands. If the bands are wider than the curve's range, the curve is not interpretable. [Expected]
  3. **Physical-expectation table.** For each ingredient, write the expected sign, saturation and threshold (for example SSP > 1; wet-bulb near or below 0 °C for snow) from Banacos et al. 2014 and NWS training, then compare. [Expected]
  4. **Ablations at matched capacity:** no monotonicity; unconstrained MLP; no trigger; trigger only; fixed SSP plus learned trigger. These were promised in `docs/stages.md` and never produced, per the 2026-12-06 audit. [Expected]
  5. **Cross-method agreement.** Compare NN ingredient curves with ALE or SHAP-dependence curves from the GBM challenger on the same data. Agreement across model families is evidence the shape comes from the data. Disagreement should be explained, not hidden. [Expected]
- SHAP and PDP should appear only as checks on the GBM. The SquallNet hazard's own curves are its explanation (glass-box). Saying so explicitly answers the "post-hoc XAI may be unfaithful" critique. Rudin's 2019 argument for using interpretable models instead of explaining black boxes is the usual citation (Nature Machine Intelligence; **UNVERIFIED**, recalled from memory, not searched).
- Correlated ingredients make additive attributions non-unique. A reviewer may ask whether "RH explains X%" is identifiable. Report the ingredient correlation matrix, and phrase effects as conditional on the others.

### Gaps
- I did not find a meteorology paper that applies synthetic-truth recovery specifically to monotone or additive ingredient curves. Mamalakis et al. is the closest precedent, and it concerns CNN attribution maps.
- Toms, Barnes & Ebert-Uphoff 2020 ("Physically interpretable neural networks for the geosciences", JAMES) and Ebert-Uphoff & Hilburn 2020 (BAMS) are standard citations in this area, but I did not search them. **UNVERIFIED.**
- The Apley & Zhu, Lundberg & Lee and Hooker DOIs still need confirming before use.

## 2. Established snow-squall and lake-effect forecasting methods to cite or compare with, and whether SquallNet's approach is novel

### Takeaway
The core operational canon is small: Banacos, Loconto & DeVoir 2014 (SSP), Lundstedt 1993 (WINDEX, non-lake-effect squalls), the NWS VLab conceptual models and training, Lukinbeal 2024 (Montana climatology), Schneider et al. 2024 (Pennsylvania convective-snow modes), Niziol et al. 1995 (lake effect), and Milrad's case studies. Visibility-ML precedents come from fog and aviation (Dietz 2019, Herman & Schumacher 2016, FogNet, Kim et al. 2022), not snow squalls. As of December 2026, no peer-reviewed ML snow-squall nowcast was found in three targeted searches this session or in two earlier repo searches. SquallNet's approach looks novel. Connor should say "to my knowledge", because an AI-assisted search that finds nothing does not prove nothing exists.

### Cited Findings
**Snow-squall canon**
- **[Expected] Banacos, Loconto & DeVoir 2014, "Snow Squalls: Forecasting and Hazard Mitigation", J. Operational Meteor. 2(12), 130–151, doi:10.15191/nwajom.2014.0212.** A 10-year climatology for northern New York and Vermont found 36 events. The SSP combines 0–2 km RH, 0–2 km potential instability and 0–2 km mean wind, was developed from a NARR composite, and values above 1 indicate a favourable environment. — [weather.gov PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf); [VLab SSP page](https://vlab.noaa.gov/web/snow-squalls-and-snow-squall-warnings/snow-squall-parameter) (repo-confirmed)
- **[Expected] Lundstedt 1993**, NOAA Eastern Region Technical Attachment, "A method to forecast wintertime instability and non-lake effect snow squalls across northern New England" (the WINDEX technique). Banacos et al. note that, apart from WINDEX, earlier work on non-lake-effect squalls was limited. — [NOAA IR 6832](https://repository.library.noaa.gov/view/noaa/6832) (verified this session; year from search summary)
- **[Nice] DeVoir 2004; DeVoir & Ondrejik 2008** on high-impact sub-advisory snow events and pileups, as cited inside Banacos et al. 2014. — [Banacos PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf) (exact titles and venues **UNVERIFIED**)
- **[Expected] NWS training and conceptual models:** the VLab "Snow Squalls and Snow Squall Warnings" pages, including the QLCS snow-squall conceptual model for the most intense, long-lived squalls near arctic fronts, plus a training-references list. — [QLCS conceptual model](https://vlab.noaa.gov/web/snow-squalls-and-snow-squall-warnings/qlcs-snow-squall-conceptual-model); [Training & case studies](https://vlab.noaa.gov/web/snow-squalls-and-snow-squall-warnings/training-references); COMET [Satellite applications: snow squalls](https://www.meted.ucar.edu/satmet/sat_winter_apps_snow_squalls/print.php) (verified this session)
- **[Expected] Lukinbeal 2024, J. Operational Meteor. 12(2), doi:10.15191/nwajom.2024.1202.** A 20-year western Montana climatology using gusts ≥ 26 kt and visibility ≤ 0.8 km (0.5 mi). Its thresholds are close to SquallNet's label. — (repo-confirmed; criteria from a search summary this session)
- **[Expected] Schneider, Lombardo, Kumjian & Bowley 2024, Wea. Forecasting 39(7), 965–994, doi:10.1175/WAF-D-23-0187.1.** A radar-based 10-year central-Pennsylvania climatology with 159 cases sorted into modes (linear squalls, single cells, multicells, streamers). — [PSU Pure](https://pure.psu.edu/en/publications/a-radar-based-10-year-climatology-of-convective-snow-events-in-ce/) (repo, not re-verified; mode list verified this session from a search summary)
- **[Nice] Milrad case studies:** Milrad, Gyakum, Atallah & Smith 2011, Wea. Forecasting 26, 301–318 (eastern Ontario/western Quebec, 28 Jan 2010); Milrad, Gyakum, Lombardo & Atallah 2014, Wea. Forecasting 29, 725–749 (two southern Alberta snow bursts). Milrad's Embry-Riddle project proposes a three-region snow-burst climatology, a "dynamically based snow burst index" and a decision tree, but I found no published results. — [ERAU project page](https://erau.edu/research-and-innovation/projects/on-the-climatology-multiscale-dynamics-and-predictability-of-convective-snow-bursts-in-the-northern-united-states); [2011 record](https://openpolar.no/Record/ftembryriddleaun:oai:works.bepress.com:shawn_m_milrad-1043) (citations from search snippets; DOIs **UNVERIFIED**)
- **[Expected if lake stations are in the domain] Niziol et al. 1995, "Winter Weather Forecasting Throughout the Eastern United States. Part IV: Lake Effect Snow", Wea. Forecasting 10(1), 61–77.** Operational lake-effect techniques. It is widely cited for band breakdown when directional shear in the boundary layer exceeds about 30°. — [index record](https://acnpsearch.tweb-dev.unibo.it/singlejournalindex/26451335); [NWS ER TA 2000-05 citing it](https://www.weather.gov/media/erh/ta/ta2000-05.pdf) (biblio verified this session; **DOI not found**; full author list **UNVERIFIED**)
- **[Nice] HRRR-based SSP climatology and verification:** Capella (CSTAR, AMS 2021; Mountain Met 2020). — [AMS 2021 PDF](https://www.ametsoc.org/2021/assets/File/Capella_CSTAR_SNSQ%20.pdf); [Mountain Met handout](https://ams.confex.com/ams/19Mountain/webprogram/Handout/Paper376325/20200706_Capella_MtnMet.pdf) (exists; numbers **UNVERIFIED** per prior notes). Hunter et al. 2022, NWC REU: a climatology of snow-squall conditions (repo-confirmed).

**Visibility ML and operational guidance**
- **[Expected] LAMP:** Ghirardelli & Glahn 2010, Wea. Forecasting 25(4), 1027–1051, doi:10.1175/2010WAF2222312.1 (repo-confirmed). The LAMP visibility paper is Rudack, AMS 2005 (repo-confirmed by search). Glahn's "LAMP-HRRR Meld" (Wea. Forecasting 2016) appeared only as a citation in another paper. — **UNVERIFIED**
- **[Expected] Dietz et al. 2019, ASCMO 5, 101:** boosting trees for low-visibility states at Vienna airport beat persistence, climatology, direct NWP and ordered logistic regression. — [ASCMO](https://ascmo.copernicus.org/articles/5/101/2019/) (verified this session)
- **[Nice] Kim, Belorid & Cha 2022, Wea. Forecasting:** tree-based models (XGBoost best) on Korean LDAPS NWP output for Seoul visibility. — [catalog record](https://katalog.lib.cas.cz/KNAV/EdsRecord/edsair,edsair.doi...........fe47ffdb6a63e2e5737302652f06f41a) (from search summary; DOI **UNVERIFIED**)
- **[Expected] Herman & Schumacher 2016, Wea. Forecasting, doi:10.1175/WAF-D-15-0108.1** (reforecast-based fog and visibility); **FogNet** (Kamangir et al. 2021); **Vorndran et al. 2022** (random or block CV inflates fog-nowcast scores; use time-ordered splits). — `research_notes/SquallNet audit and literature review/existing_works.md` (repo, not re-verified)
- **[Nice] Ordered-response models for visibility states:** Kneringer et al., Pure Appl. Geophys., doi:10.1007/s00024-018-1863-4. — (repo, not re-verified)
- **[Nice] Blowing-snow confounders:** HRRR overpredicts blowing-snow visibility loss (Corrie et al. 2024, [NOAA IR 65901](https://repository.library.noaa.gov/view/noaa/65901/noaa_65901_DS1.pdf)). An AMS 107th Annual Meeting abstract (January 2027 meeting) describes an ML visibility system fusing model output, surface observations and remote sensing, for blowing snow, not squalls. — [AMS abstract 493920](https://studio.m-anage.com/ams/107ANNUAL/meetingapp.cgi/Paper/493920) (seen in search results; content from a search summary only)
- I found no NBM-visibility ML paper in this session's search.

**Ensemble and neighbourhood probabilities**
- **[Expected to discuss] HREF:** a time-lagged ensemble of 5 current plus 5 lagged members with neighbourhood exceedance probabilities for snowfall. The SPC HREF viewer has combined high-wind / low-visibility / snow probabilities for blizzard potential. — [COMET HREF winter module](https://www.meted.ucar.edu/winter/prob_fcst_winter_wx/print.php); [SPC HREF changelog](https://spc.noaa.gov/exper/href/documentation/changelog.php) (verified this session)
- **[Nice] WPC snowband probability prototype** (MODE-TD band tracking on HREF members). A NOAA study reports a threshold-probability band model with CSI about 27% higher than the average HREF member. — [WPC snowband page](https://www.wpc.ncep.noaa.gov/snowbands/about.php); [NOAA IR 60383](https://repository.library.noaa.gov/view/noaa/60383) (authors and venue of 60383 **UNVERIFIED**). Timing tolerance rescues snowband skill (Radford 2019, [NOAA IR 60360](https://repository.library.noaa.gov/view/noaa/60360); repo, not re-verified).
- No search found a published snow-squall-specific HREF, REFS or Warn-on-Forecast probability product.

**Novelty check (2023–2026)**
- Three targeted searches this session ("snow squall machine learning prediction 2025"; snow squall plus HRRR plus nowcast/ML at AMS 2025–2026; snow squall plus neural network, random forest or deep learning) found no peer-reviewed or AMS-abstract ML snow-squall nowcast. The results were on adjacent topics: blowing snow, avalanches, snow-to-liquid ratio (Wea. Forecasting 41(2), 2026, [link](https://journals.ametsoc.org/view/journals/wefo/41/2/WAF-D-25-0124.1.xml)), precipitation type ([arXiv 2512.13899](https://arxiv.org/pdf/2512.13899)), and HRRRCast ([arXiv 2610.36186](https://arxiv.org/pdf/2610.36186)).
- The only snow-squall-plus-AI hit was a news article (Weather Network, republished 29 Nov 2026) quoting a 2023 interview. It names no team, model or paper. — [Yahoo/Weather Network](https://ca.news.yahoo.com/ai-change-game-snow-squall-195012345.html)
- **The public GitHub repo `connor-cui/squallnet-live` is indexed by search engines.** It appeared in two of this session's searches. — [GitHub](https://github.com/connor-cui/squallnet-live)
- The earlier repo audit reached the same conclusion: no direct precedent for "learned monotone ingredient curves inside a log-additive hazard" in rare-hazard meteorology after two search passes, and no published Snow Squall Warning verification. — `existing_works.md:99,271`

### Inferences
- **Novelty claim (defensible):** "To my knowledge, the first station-level ML nowcast of snow-squall visibility collapse, and the first to embed SSP ingredients as learned monotone curves in a hazard model, compared with SQW, LAMP and HRRR." The SSP, LAMP and gradient boosting for visibility are all established. The novelty is the combination and the target.
- **The public repo is a risk.** It is indexed and visible to judges. It also shows that model code and AI-assisted work are public before the fair, so its README and AI disclosure need to match the ISEF Form 2A disclosure. Whether it should be public is Connor's decision.
- Reviewers will expect at least one sentence on why HREF or REFS neighbourhood probabilities are or are not a baseline. RRFS/REFS became operational in November 2026 (SCN 26-48, repo-confirmed), so "REFS visibility probability" may be the natural operational ensemble comparator in a future season.
- Lake-effect events are handled by a label rule, and the lake ingredient is deferred. If lake stations remain in the domain, Niziol et al. 1995 must be cited in the limitations, and lake-effect squalls should be scored separately or excluded.

### Gaps
- Full text of the AMS 2025 and 2026 Annual Meeting programs was not searched directly (the confex search pages were not fetched). A snow-squall ML poster could exist there. **The novelty claim depends on this check**, which Connor can do himself on the AMS program sites.
- The NOAA IR 69419 PDF (a snow-squall paper, title unknown) was downloaded but could not be converted to text, because pypdf is not installed in the venv. Its identity is unknown.
- DOIs for Niziol 1995, Milrad 2011 and 2014, Kim et al. 2022 and the DeVoir papers are not confirmed.
- No NBM visibility verification or ML paper was found.

## 3. Survival and hazard modelling: discrete-time hazards, competing risks and evaluation over horizons

### Takeaway
Discrete-time hazard modelling is well established in statistics (Singer & Willett 1993; Tutz & Schmid 2016), with known evaluation tools: time-dependent (incident/dynamic) AUC, Brier score over time, and calibration by horizon. I found no published meteorological nowcast framed as a discrete-time hazard, so SquallNet must import its evaluation conventions from biostatistics and explain them. Reviewers will expect per-horizon calibration and discrimination, plus a statement on competing risks or censoring (station outages, precipitation-type changes, event already in progress).

### Cited Findings
- **[Expected] Singer & Willett 1993, J. Educational Statistics, doi:10.3102/10769986018002155**; **Tutz & Schmid 2016, *Modeling Discrete Time-to-Event Data*, Springer, doi:10.1007/978-3-319-28158-2**; **Kvamme & Borgan 2021, Lifetime Data Analysis, doi:10.1007/s10985-021-09532-6** (discrete-time survival evaluation and neural methods). — `docs/isef/citation_check.md` C15–C17 (repo-confirmed)
- **[Expected] Time-dependent AUC:** Heagerty & Zheng 2005 (Biometrics) incident/dynamic AUC scores only cases still at risk. SquallNet's per-segment "increment" score corresponds to it. — `research_notes/Rare event forecast diagnostic metrics/operating_point_event_time.md:252,277`; review in [arXiv 2406.04167](https://arxiv.org/html/2406.04167v1) (repo, not re-verified)
- **[Expected] Time-dependent Brier score and integrated Brier score** with inverse-probability-of-censoring weights: Graf, Schmoor, Sauerbrei & Schumacher 1999, Statistics in Medicine 18, 2529–2545. — `operating_point_event_time.md:260` (repo, not re-verified)
- **[Expected] Meteorological verification conventions per horizon:** reliability with consistency bars (Bröcker & Smith 2007, doi:10.1175/WAF993.1), Brier decomposition (Murphy 1973, repo-confirmed), the performance diagram (Roebber 2009, repo-confirmed) and SEDI (Ferro & Stephenson 2011, repo-confirmed).
- **[Nice] Competing risks:** the standard reference is Fine & Gray 1999 (JASA) on subdistribution hazards. **UNVERIFIED**, recalled from memory, not searched this session.

### Inferences
- A reviewer will want the hazard's own outputs shown, not only the cumulative 0–3 h probability:
  - incident AUC and reliability per 30- or 60-minute segment;
  - cumulative-probability reliability at 60, 120 and 180 min;
  - a check that cumulative probabilities never decrease with horizon (guaranteed by construction; state it).
- **Competing risks and censoring need one paragraph.** Possible "competing" endpoints that end the at-risk period without a squall onset:
  - precipitation turning to rain;
  - visibility loss from fog or blowing snow, excluded by the label;
  - station data gaps.

  Treating these as censoring (rather than as non-events) is the standard choice. It should be stated and its effect checked in a sensitivity run.
- The Hawkes self-excitation term makes the hazard depend on past onsets. Reviewers familiar with point processes will expect a goodness-of-fit check, for example time-rescaling residuals. This is a standard point-process diagnostic, but I did not find a citation for it this session.

### Gaps
- I found no published weather nowcast using a discrete-time hazard formulation. "Hazard-based weather nowcast evaluation" therefore has no domain precedent to cite, only biostatistics. Repo notes in `research_notes/ML methods for squall weak spots/sequence_survival.md` may hold more, and I did not re-read them.
- The Fine & Gray citation and a point-process residual reference need verification.

## 4. Uncertainty and calibration: few positives, conformal prediction for rare binary events, seed and ensemble uncertainty

### Takeaway
With about 45 onsets per winter, the literature favours low-parameter calibration (Platt or beta) over isotonic regression. It also asks for reliability diagrams with consistency bars, intervals on every BSS, and seed variance carried into every comparison. Standard split-conformal prediction gives little for a binary event with a base rate near 10⁻³ (the prediction set is almost always {no}). The useful conformal variants are conformal risk control or Learn-then-Test for choosing an alarm threshold, or Venn–Abers-style probability intervals.

### Cited Findings
- **[Expected]** Niculescu-Mizil & Caruana 2005 (isotonic overfits with few positives; Platt is safer on small data), doi:10.1145/1102351.1102430; Kull, Silva Filho & Flach 2017 (beta calibration), AISTATS PMLR 54; CORP reliability diagrams (Dimitriadis, Gneiting & Jordan 2021, PNAS, doi:10.1073/pnas.2016191118). — `docs/isef/citation_check.md` C7–C9 (repo-confirmed)
- **[Expected]** Rare-event BSS needs "a few hundred" pairs for a stable estimate (Bradley et al. 2008, doi:10.1175/2007WAF2007049.1). — `reports/SquallNet audit and literature review.md:71` (repo, not re-verified)
- **[Expected]** Variance from data sampling and initialisation "is not negligible compared to typical published improvements" ([Bouthillier et al. 2021, arXiv 2103.03098](https://arxiv.org/abs/2103.03098)). The repo measured seed SD (~0.006 AP) as comparable to the gaps between recipes. — `reports/SquallNet audit and literature review.md:75,94` (repo, not re-verified)
- **[Nice]** Learn-then-Test and conformal risk control give a live alarm threshold with a stated precision or recall guarantee, using event days as the exchangeable unit. The bound will be loose. — [Angelopoulos et al., arXiv 2110.01052](https://arxiv.org/abs/2110.01052); [conformal risk control, arXiv 2208.02814](https://arxiv.org/abs/2208.02814) (repo, not re-verified)
- **[Nice]** Isotonic calibration of ML severe-weather probabilities on reports (Burke et al. 2020, [NOAA IR 27459](https://repository.library.noaa.gov/view/noaa/27459)), and isotonic calibration after GBM for straight-line wind (Lagerquist et al. 2017, Wea. Forecasting 32, 2175–2193). — (repo, not re-verified)

### Inferences
- **Expected by reviewers:**
  - Platt or beta calibration fitted only on the calibration winter;
  - reliability plots on log-probability axes with consistency bars;
  - bootstrap intervals (event-day blocks) on BSS and AP;
  - at least 5 seeds for the final recipe, reporting the frozen fit and the seed spread as separate claims.
- **Conformal:** conformal intervals are on the cut list, and the literature supports cutting them. A reviewer is more likely to ask why split-conformal sets were not used than to expect them. A one-line answer suffices: binary sets are uninformative at this base rate. If anything conformal is kept, the threshold guarantee (Learn-then-Test) is the defensible variant.
- Venn–Abers predictors (Vovk and colleagues) give calibrated probability intervals for binary classifiers, which fits SquallNet better than prediction sets. **UNVERIFIED**, from memory; nice to have only.

### Gaps
- I did not find a meteorology paper applying conformal prediction to a rare binary weather event.
- A Venn–Abers reference was not searched.

## 5. Future directions common in this literature, and which are realistic for a student project

### Takeaway
The literature points to RRFS/REFS and Warn-on-Forecast inputs, radar and GOES fusion, object-based and multi-threshold targets, graph networks, and ML weather emulators (GraphCast, GenCast, HRRRCast). For a one-person CPU and Colab project, the realistic items are: RRFS/REFS logging and comparison after the season; radar or GOES crop features with masked scoring; an ordinal multi-threshold hazard; and HRRRCast or foundation-model outputs as a "future work" sentence only. Graph networks have weak evidence at this data size.

### Cited Findings
- **RRFS/REFS:** operational from November 2026 (SCN 26-48, updated 15 Oct 2026, effective 3 Nov 2026). — `docs/isef/citation_check.md` C29 (repo-confirmed). Model changes degrade statistical post-processing ([Vannitsem et al. 2021, arXiv 2004.06582](https://arxiv.org/abs/2004.06582); repo, not re-verified).
- **HRRRCast:** an ML emulator of the HRRR for short-range convection-allowing forecasts, shown at AMS 2026, with a 2026 arXiv preprint on extreme-event skill and near-real-time verification. — [GSL at AMS 2026](https://gsl.noaa.gov/news/gsl-at-the-2026-ams-annual-meeting/); [arXiv 2610.36186](https://arxiv.org/pdf/2610.36186) (verified this session from search results; content not read)
- **Data-driven against NWP for extremes:** a 2026 review preprint. — [arXiv 2611.23863](https://arxiv.org/pdf/2611.23863) (title only; content not read)
- **Radar and satellite fusion:** fusing a second source cut false alarms in 0–1 h convective-initiation nowcasts (Mecikalski et al. 2015, [UCAR record](https://impacts.ucar.edu/en/publications/probabilistic-0-1-h-convective-initiation-nowcasts-that-combine-g/)). GOES and NEXRAD coverage in snow squalls was studied by Tillman (2026 MS thesis, repo-confirmed). Recent arXiv nowcasting work uses explainable deep learning on radar ([arXiv 2609.35675](https://arxiv.org/pdf/2609.35675); [arXiv 2609.04427](https://arxiv.org/pdf/2609.04427); titles only).
- **Graph networks:** the best station-graph gain found earlier was about 1–2% CRPS on continuous temperature ([Feik et al. 2024, arXiv 2407.11050](https://arxiv.org/html/2407.11050v1)). Earlier repo notes rejected multi-layer GNNs and GraphCast-style meshes for this data size. — `reports/ML methods for squall weak spots.md:71`; `research_notes/ML methods for squall weak spots/spatial_relational.md:152` (repo, not re-verified)
- **GraphCast** (Lam et al. 2023, Science) and **GenCast** (Price et al., Nature, 2024/2025) are the standard foundation-model citations. **UNVERIFIED**: DOIs not searched this session.
- **Snow-squall literature's own future work:** Banacos et al. 2014 leave cost–loss analysis and lift or forcing outside the SSP. The NWS R2O abstract anticipates probabilistic warnings. — [Banacos PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf); [R2O abstract](https://www.weather.gov/media/btv/research/AMS%20R2O%20Conf._Snow%20SquallExtendedAbstract.pdf) (as summarised in repo notes)

### Inferences
| Direction | Realistic for this project? | Why |
|---|---|---|
| Log the HRRR version; compare with RRFS/REFS after the season | Yes (hours) | It protects the frozen live season. REFS is the natural next operational ensemble |
| Relative economic value (cost–loss) curves | Yes (hours, CPU) | Banacos named it as missing; it turns AP into a decision story |
| Ordinal multi-threshold hazard (3 / 1 / 0.5 / 0.25 mi) | Yes (days) | Precedent in ordered visibility models; adds positives |
| Radar or GOES crop features | Maybe (3–5 days) | Breaks input–label independence, because the label uses radar; masked scoring becomes mandatory |
| Warn-on-Forecast inputs | Future work only | WoFS runs on demand in limited domains; its winter archive is unverified |
| GraphCast/GenCast/HRRRCast as inputs | Future work only | 0.25° global models cannot resolve squalls. HRRRCast is the only plausible convection-allowing emulator, and its archive and access are unverified |
| Multi-layer GNN | No | Evidence of gains is weak at this event count |

### Gaps
- I did not verify whether HRRRCast output is publicly archived.
- I did not verify whether WoFS runs in winter or covers squall events.

## 6. What an expert reviewer would say is missing (assessment against the methods above)

### Takeaway
SquallNet's method coverage is broad, and most standard methods are implemented or planned. The likely reviewer gaps are evidential rather than methodological:
- the learned curves have not yet been shown to be stable, recoverable and physically consistent;
- the ablation ladder is missing;
- operational ensemble probabilities are not discussed;
- hazard-specific evaluation (per-horizon incident AUC and reliability) needs to be presented;
- the novelty claim needs a final check of the AMS meeting programs.

### Cited Findings
- The promised ablations (`docs/stages.md:30`, `docs/plan.md:115`) had not been produced as of the 2026-12-06 audit. — `reports/SquallNet audit and literature review.md:95`
- The synthetic-truth recovery test was ranked #1, and leave-region-out transfer #3, in the 2026-12-06 future-work list. — `reports/SquallNet audit and literature review.md:111,113`
- Fidelity of explanations requires known-truth benchmarks. — [Mamalakis et al. 2022](https://arxiv.org/abs/2202.03407v2)
- Interpretation methods should be used to check physical plausibility. — [McGovern et al. 2019](https://doi.org/10.1175/BAMS-D-18-0195.1)

### Inferences
| # | Likely reviewer comment | Status in SquallNet | Label |
|---|---|---|---|
| 1 | "Show the ingredient curves are recoverable and stable": synthetic truth, seeds, winters, bands | Planned, not run | Expected |
| 2 | "Does physics structure help?": matched-capacity ablations and data-efficiency curves | Promised, not produced | Expected |
| 3 | "Compare against the GBM's ALE/SHAP curves" (cross-family agreement) | TreeSHAP planned for false-alarm days only | Expected |
| 4 | "Write down the physical expectation per ingredient before looking": sign, threshold, saturation | Monotone directions exist; no written expectation table found in this session's reading | Expected |
| 5 | "Why not ensemble or neighbourhood probabilities?" (HREF/REFS, time-lagged HRRR) | Lagged HRRR members are used; HREF/REFS not discussed | Expected (discussion) |
| 6 | "Hazard evaluation by horizon": incident AUC, segment reliability, censoring and competing-risk statement | Increment score exists; no competing-risk statement found | Expected |
| 7 | "Cite the operational canon": Banacos, Lundstedt (WINDEX), VLab conceptual models, Lukinbeal, Schneider, Niziol (lake), LAMP | Most cited; Lundstedt and Niziol not seen in repo citations in this session's reading | Expected |
| 8 | "Is it novel?" | No precedent found; AMS 2025–26 programs not checked | Expected (state with "to my knowledge") |
| 9 | "Calibration with few positives": Platt/beta, consistency bars, BSS intervals, seed spread | Platt; CORP planned; intervals partly | Expected |
| 10 | Mode-stratified skill (frontal / QLCS vs lake vs cellular) | Proposed (Schneider modes) | Nice |
| 11 | Cost–loss value curves | Proposed | Nice |
| 12 | Conformal intervals | On the cut list; the literature supports cutting | Nice (cut is defensible) |
| 13 | Graph network | On the cut list; the evidence supports cutting | Nice (cut is defensible) |
| 14 | Foundation-model, RRFS or WoFS inputs | Future work | Nice (future-work sentence) |

- **Nothing in the "Expected" list requires a new model class.** Every item is a diagnostic, a written justification or a discussion paragraph, which suits the schedule (model freeze target 15 Dec 2026). The real-data runs among them (ablations, seeds, recovery fits on the development feature matrix) are Connor's to run under the project rules.

### Gaps
- I did not re-read `docs/plan.md` or the bibliography drafts. Whether Lundstedt, Niziol or the VLab conceptual models are already cited somewhere outside `docs/research/` is unconfirmed. The comments in row 7 are based on the grep of DOIs and the citation check only.
- Whether an ingredient-expectation table exists in `docs/` was not checked exhaustively.
