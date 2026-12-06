AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Future-work harvest: open problems from snow squall, visibility, rare-event, physics-guided, weak-supervision and post-processing papers, turned into candidate SquallNet-Live experiments

These notes are AI-assisted advice: a list of candidate experiments for Connor to evaluate. They are not wording for the paper's future-work, limitations or conclusions sections, which Connor writes himself. Connor must open, check and cite every source before using it. A paper is marked **UNVERIFIED** when I could not confirm it exists from a DOI or official page. A claim is marked **(abstract/snippet only)** when I could not read the paper's full text and relied on an abstract, a repository record or a search-result summary.

**How the sources were read.** I ran web searches and read primary pages. Seven PDFs were converted to text in a scratch folder on D: and read directly: Banacos et al. 2014, the Banacos et al. R2O extended abstract, Kashinath et al. 2021, Vannitsem et al. (arXiv), Kneringer et al. (working paper), Willard et al. (arXiv), McGovern et al. 2024, Rasp & Lerch (arXiv) and Flora et al. 2021. NWS SCN 26-48 was read the same way. Most AMS journal pages returned HTTP 403, so for those papers I used repository records and abstracts and flagged each case. Every DOI cited below resolved in Crossref this session, unless it is marked otherwise.

**Weak-spot codes used in the mapping.**
- **W1:** low top-of-ranking precision (AP at 60 min: 0.038 for v1, 0.042 for tuned LightGBM, 0.076 for the exploratory auxiliary-target LightGBM).
- **W2:** 55% of false-alarm weight falls on 5 storm days.
- **W3:** no change in skill from 60 to 180 min, because the model sees one HRRR snapshot.
- **W4:** only 237 onsets.
- **W5:** seed noise of about 0.006 AP.
- **W6:** the monotone ingredient nets collapse to 1–3 effective units.
- **L:** label noise.
- **E:** evaluation and ISEF defensibility.

**What is already done or planned, so it is not repeated below as new.**
- **From the 2026-12-02 report** (`docs/research/reports/ML methods for squall weak spots.md`): lead-matched hazard, travel-time upstream features plus a Hawkes term, regime context, two-stage collapse→squall factorization, monotone splines, bagging/stacking. Ranking losses, TabPFN and GNNs were rejected there.
- **Round 3** (`results/challengers/protocol.md` section 9) registered and ran `lgbm_x`, `lgbm_mono_x`, `lgbm_aux_x` and `v3@3`.
  - `results/challengers/compare_round3.json` (run 2026-12-04) reports two outcomes. At 60 min, no candidate was confirmed: `lgbm_aux_x` has "CI above 0, not confirmed", and `v3@3` is "non-inferior". At 180 min, all four are "better than reference".
  - That run was made by Claude, not Connor, so under the provenance rule it needs Connor's own re-run before anyone reports it.
- **Not yet done:** travel-time upstream features, the Hawkes term and the splines.

## Q1. Snow squall and SSP papers: what do they say is unfinished about the parameter, warning verification and lake-effect squalls?

### Takeaway
Banacos and colleagues say outright that the SSP leaves out lift and that its false alarms are high. They report that many false alarms are "near misses" just above the visibility threshold, that the parameter grows with model resolution, and that a cost–loss analysis was beyond their scope. NWS authors call SQW verification an unsolved problem. They propose a multi-source "total observation" approach and expect warnings to become probabilistic (FACETs). Each of these maps onto a cheap SquallNet experiment. The most valuable are a lift/forcing ingredient, a near-miss diagnostic with an ordinal target, a squall-type stratification, and an economic-value comparison against the SSP and SQWs.

### Cited Findings

**Banacos, Loconto & DeVoir 2014, "Snow squalls: Forecasting and hazard mitigation", J. Operational Meteor. 2(12), 130–151** — [doi:10.15191/nwajom.2014.0212](https://doi.org/10.15191/nwajom.2014.0212); full text read from [NWS Burlington PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf)
- **The study:** 36 squalls at three northern NY/VT sites over 10 cool seasons. Six of them were "hybrid" events, where a pre-existing lake-effect band interacted with a cold front. The authors note that no formal AMS or WMO definition of a snow squall exists.
- **Lift is left out of the SSP:** the SSP multiplies three factors: 0–2 km RH, the 0–2 km θe difference and 0–2 km mean wind. It is zeroed where the 2 m wet-bulb temperature exceeds 1 °C. Lift "is assessed independently", through surface isallobaric couplets and low-level frontogenesis.
- **High FAR, much of it near misses:** FAR is 0.4–0.5 for SSP < 1 at the 0.8 km (0.5 mi) visibility threshold. It drops to 0.1–0.25 when a 4.8 km (3 mi) threshold is used, which the authors read as many false alarms being near misses. They add that high FARs are a general problem with multivariable composite parameters.
- **Resolution dependence:** a footnote says SSP values are generally greater when higher-resolution input data are used, because convective-scale processes are better resolved.
- **Intended use:** the authors recommend the SSP as "a first step" before an in-depth diagnosis of forcing. A case without linear isallobaric convergence produced cellular, slower squalls, and they treat strong isallobaric convergence as an indicator of linear organisation and fast forward motion.
- **Open item (economics):** a formal cost–loss ratio analysis is "beyond the scope of this work", and they invite interdisciplinary work on it.
- **Open item (dissemination):** a "more visible, efficient, and automated method of disseminating" squall information is needed.

**Banacos, DeVoir, Watson, Loconto & Nicosia, "R2O: Development of NWS Snow Squall Warnings", AMS 9th Conference on Transition of Research to Operations** — [extended abstract PDF](https://www.weather.gov/media/btv/research/AMS%20R2O%20Conf._Snow%20SquallExtendedAbstract.pdf) (full text read; the year is not printed in the extracted text, likely 2019, so the year is UNVERIFIED)
- **Issuance criteria:** "visibility 1/4SM or less", sub-freezing road temperatures or a flash freeze, and gusty winds with blowing snow, on radar, satellite or report indication.
- **Verification flagged as open:** verification of SQWs "presents several challenges owing to gaps in observations and non-meteorological factors influencing impact; further attention to verification will be needed".
- **Future vision:** FACETs, a probabilistic warning framework using rapidly refreshing models, "may fundamentally change" short-fused warnings including the SQW.
- **Event-count conflict:** the paper cites a 47-event Ohio/western PA sounding study (Kurz and Haines 2016). The 2016 poster by those authors lists 43 events ([NWS ILN poster](https://www.weather.gov/media/iln/research/2016_NWA_MKBH.pdf), snippet only), so the counts conflict.

**Banacos 2020, "How Should Snow Squall Warnings Be Verified?", AMS 100th Annual Meeting paper 4B.3** — [abstract](https://ams.confex.com/ams/2020Annual/webprogram/Paper362674.html)
- Verification based only on direct observations of visibility and gust may miss the most intense part of a squall.
- The author proposes a "total observation concept" that combines surface observations with radar reflectivity, webcams, spotter reports and remotely sensed winds. No finished method is reported.

**Capella, Geerts, Lebo, Collins & Cox 2020, HRRR-based snow squall climatology for the High Plains/Mountain West, AMS 2020 poster** — [abstract](https://ams.confex.com/ams/2020Annual/webprogram/Paper370689.html)
- The authors write that the ability of operational high-resolution models to capture snow squalls "needs to be assessed". The work uses three HRRR cool seasons and tests SSP skill. The abstract gives no results.
- A related CSTAR poster reports that the SSP works for convective-instability-driven squalls but is weaker for non-convective, banded squalls aligned with the jet ([CSTAR SNSQ poster](https://www.ametsoc.org/2021/assets/File/Capella_CSTAR_SNSQ%20.pdf), snippet only; the PDF was too large to fetch).

**SPC/WPC 2024 winter-program seminar (Lyons)** — [slides](https://www.wpc.ncep.noaa.gov/hmt/hmt_webpages/seminars/wwe/2024/20240125_Lyons_SPC_Winter_Program.pdf) (HTTP 403; snippet only)
- Some research indicates the SSP may not perform as well in other parts of the country or with different squall modes.
- No CONUS-wide squall climatology exists, and a joint SPC/WPC/WFO synthetic climatology using the parameter is under way.

**Climatologies (definition and sampling problems)**
- **Lukinbeal 2024 (western Montana, 2000–2020):** 74 events at three ASOS sites, defined by gust ≥ 26 kt and visibility ≤ 0.8 km. Three squall types were found: orographic bands, Pacific cold fronts and Canadian arctic fronts ([doi:10.15191/nwajom.2024.1202](https://doi.org/10.15191/nwajom.2024.1202); [NOAA IR record](https://repository.library.noaa.gov/view/noaa/69419)). The record lists no future work.
- **Colby et al. 2022 (southern New England, 1994–2018):** a non-lake-effect squall climatology in MWR 150(7) ([doi:10.1175/MWR-D-21-0082.1](https://doi.org/10.1175/MWR-D-21-0082.1); the AMS page returned 403). The 100-event count and four categories come from a secondary source and are snippet only. A search summary attributes the remark that ASOS-based climatologies are likely biased toward banded squalls with limited cellular cases to a Journal of Operational Meteorology study. The exact source sentence is UNVERIFIED.
- **Hunter 2022 (NWC REU report, not peer reviewed):** used 5-min ASOS data at 398 airports. Raising the visibility threshold from 1/4 mi to 1 mi increased event counts three- to fourfold, and the author says written squall rules cannot be quantitatively implemented ([REU paper](https://caps.ou.edu/reu/reu22/finalpapers/Hunter-finalpaper.html), snippet only).

**HRRR behaviour relevant to squalls**
- **Radford, Lackmann & Baxter 2019, WAF 34(5) 1477–1494:** HRRR snowband frequency shows a "significant positive frequency bias". Case-by-case skill is limited, but allowing small timing errors greatly improves scores. 69% of cases had at least one skilful lead. The authors suggest using the deterministic HRRR to flag regions of risk and recommend a probabilistic, ensemble approach ([doi:10.1175/WAF-D-19-0089.1](https://doi.org/10.1175/WAF-D-19-0089.1); [NOAA IR abstract](https://repository.library.noaa.gov/view/noaa/60360)).
- **Corrie et al. 2024, WAF 39(9) 1319–1334:** a blowing-snow diagnostic applied to HRRR/RRFS for 12 Wyoming events. Visibility reductions are "usually overpredicted" because the model assumes the snowpack is fully driftable. Snow-density-based driftability helps, and the authors say empirical work is needed on how driftability depends on recent snowfall history ([doi:10.1175/WAF-D-23-0195.1](https://doi.org/10.1175/WAF-D-23-0195.1); [NOAA IR abstract](https://repository.library.noaa.gov/view/noaa/65901)). The NOAA HRRR diagnostics memo lists the blowing-snow effect on surface visibility as an HRRR/RRFS diagnostic output ([rapidrefresh.noaa.gov memo](https://rapidrefresh.noaa.gov/Diag-vars-NOAA-TechMemo.pdf), snippet only).

**Communication and forecaster needs**
- **Tripp et al. 2023, WAF 38(1) 3–15 (NWS forecaster survey):** most forecasters favoured new hazard-specific regional ensemble guidance. They found *communicating* probabilistic winter information harder than *interpreting* it. The paper mentions the SSP only as an example of a composite tool ([doi:10.1175/WAF-D-22-0116.1](https://doi.org/10.1175/WAF-D-22-0116.1); [NOAA IR](https://repository.library.noaa.gov/view/noaa/48149); abstract only).
- **Bernhardt et al. 2026, WCAS 18(4):** SQWs, WEAs and squall risk messaging are "in their relative infancy", and little work has assessed their efficacy ([doi:10.1175/WCAS-D-26-0081.1](https://doi.org/10.1175/WCAS-D-26-0081.1); snippet only).
- **NWS 2025 winter partners webinar:** Wireless Emergency Alerts are limited to SQWs tagged "Significant", and NWS acknowledges a public perception of over-alerting ([slides](https://www.weather.gov/media/wrn/calendar/2025WinterPartnersWebinarSlides.pdf), snippet only).

**Lake-effect squalls**
- **ML on HRRR lake-effect precipitation (AMS 2020 abstract):** models ranging from PCA to CNNs and GANs were trained on HRRR output and verified with object-based methods. No results are given in the snippet ([abstract page](https://ams.confex.com/ams/2020Annual/webprogram/Paper367811.html), snippet only).
- **HRRR–FVCOM lake coupling (NOAA GLERL):** coupling HRRR to FVCOM lake temperature and ice improved the HRRR snow forecast in a retrospective test of the November 2014 Buffalo event ([GLERL blog](https://www.glerl.noaa.gov/blog/2018/12/06/improving-lake-effect-snow-forecasts-by-making-models-talk-to-each-other), snippet only).

**Forward citations of Banacos et al. 2014** (Semantic Scholar listing, [API response](https://api.semanticscholar.org/graph/v1/paper/DOI:10.15191/nwajom.2014.0212/citations?fields=title,year,venue,externalIds&limit=100))
- Only 8 citing works are indexed: Lukinbeal 2024, Tripp et al. 2023, a 2026 virtual-reality squall driving simulator, crash-modelling papers, and a Northeast China snow-burst case study.
- No citing paper builds a statistical or ML squall forecast on the SSP ingredients. Indexing of the Journal of Operational Meteorology is incomplete, so this is weak evidence.

### Inferences
Each candidate gives the source claim, follow-up status, mapping, feasibility and novelty.

- **C1. Add a lift/forcing ingredient.**
  - **Source claim:** Banacos 2014 keeps lift outside the SSP and diagnoses it from isallobaric couplets and frontogenesis.
  - **Follow-ups:** none found that add it to an SSP-type index.
  - **Mapping (W2, W1):** on a stormy day the three SSP ingredients are high everywhere. Forcing localises the line, so it is the physically motivated discriminator for the clustered false alarms.
  - **Implementation:**
    - (a) Cheap version: observed 1–3 h pressure tendency at the station and its upstream neighbours from METAR (already on disk), plus HRRR MSLP tendency between f01 and f04 if MSLP is in the extracted fields.
    - (b) Full version: 925 hPa Petterssen frontogenesis from HRRR T and wind gradients. This needs gridded gradients, not point or neighbourhood statistics, so it means a Colab re-extraction.
    - Enter it as a fourth monotone ingredient in the hazard, or as a monotone LightGBM feature.
  - **Mechanism metric:** the top-5-day share of false-alarm weight falls, and within-day station AP rises.
  - **Feasibility:** (a) about 1 day on CPU; (b) about 1 week including a Colab notebook.
  - **Novelty:** high. It completes the "moisture, instability, wind, lift" ingredient set that Banacos left to the forecaster.

- **C2. Near-miss diagnostic, then an ordinal target.**
  - **Source claim:** Banacos 2014: FAR roughly halves when the visibility threshold is relaxed from 0.5 to 3 mi.
  - **Diagnostic (hours):** for SquallNet's top-k false alarms, compute the share in which visibility fell below 3 mi or 1 mi inside the window. The repo's 3% "non-strict drop" figure (from the earlier report) uses the catalogue's non-strict definition, which may be stricter than "IFR occurred", so this is a separate check.
  - **Experiment if the share is large:** an ordinal or multi-threshold hazard (P(vis < 3 mi), P(< 1 mi), P(squall)) sharing ingredient curves, as in ordered logistic regression for visibility states (Q2).
  - **Mapping:** W1, W4 (more positives at looser thresholds) and E. It lets Connor say how many "false alarms" were near misses.
  - **Feasibility:** CPU, 1–3 days. It overlaps with round 3's `lgbm_aux_x`, but the ordinal hazard keeps one coherent model.
  - **Novelty:** moderate.

- **C3. Squall-type stratified evaluation.**
  - **Source claim:** Lukinbeal's three types, the CSTAR finding that the SSP is weaker for non-convective banded squalls, and the SPC slide on mode dependence.
  - **Design:** tag each development onset as frontal/linear, cellular or lake-hybrid, using radar crops and 0–2 km instability. Report skill by type for v1, the SSP and LightGBM.
  - **Mapping:** E and W2. If the false alarms concentrate in one regime, that regime needs its own ingredient (C1 or C9).
  - **Feasibility:** 1–2 days of hand plus scripted tagging on development winters only. Tagging the holdout winter is not allowed.
  - **Novelty:** high for a station-scale objective forecast.

- **C4. Economic value and cost–loss curves against the SSP, LAMP and SQWs.**
  - **Source claim:** Banacos 2014 left cost–loss analysis undone, the R2O paper expects probabilistic, FACETs-style warnings, and Tripp 2023 finds that communication is the bottleneck.
  - **Design:** relative economic value curves (value as a function of the cost/loss ratio) computed from existing development forecasts. Then mark where an SQW-like binary decision sits.
  - **Mapping:** E. It complements the matched-FAR SQW comparison already required by the fair-test rules, and turns AP of about 0.04 into a usable-decision story.
  - **Feasibility:** hours, CPU.
  - **Novelty:** high for snow squalls; no squall value analysis was found.

- **C5. A multi-source "total observation" label check.**
  - **Source claim:** Banacos 2020.
  - **Design:** for the catalogue, add a radar-crop confirmation flag (reflectivity band passage at the station within ±15 min) beside the ASOS criteria. Use agreement or disagreement as a label-confidence weight, or as a labeling function (Q5).
  - **Mapping:** L, W1 (cleaner positives) and E.
  - **Feasibility:** CPU, depends on the radar-crop archive coverage; about 2–4 days.
  - **Fair-test constraint:** this changes the label. Per the fair-test rules, Stage 1/2 revisions need a dated notebook entry, and results for both label versions must be reported.

- **C6. Time-tolerant and time-lagged HRRR features.**
  - **Source claim:** Radford 2019 (timing tolerance rescues skill; use ensembles) and HRRR-TLE (Q6).
  - **Design:** the max or min of each ingredient over f01–f04 and over ±1 h, plus agreement across the previous 2 HRRR cycles valid at the same time.
  - **Mapping:** W3 and W2. Spread across cycles is a cheap uncertainty signal on storm days.
  - **Feasibility:** time-window statistics are CPU and immediate. Extra cycles need a Colab extraction of about 2× the HRRR volume.
  - **Novelty:** moderate.

- **C7. Separate blowing snow from squalls.**
  - **Source claim:** Corrie 2024: HRRR blowing-snow visibility is overpredicted on windy days.
  - **Hypothesis:** windy, low-HRRR-VIS days without convective snow may be a source of storm-day false alarms.
  - **Design:**
    - (a) Diagnostic (hours): the share of top false alarms with high wind, CSNOW = 0 or low PRATE, and low HRRR VIS.
    - (b) Experiment: if (a) shows a meaningful share, add a snow-age proxy (hours since last HRRR or METAR snowfall) or an explicit "blowing-snow-only" class in a multiclass target. Flora et al. 2021 suggest multiclass targets (Q3).
  - **Mapping:** W2, W1 and L.
  - **Feasibility:** CPU, 1–2 days.
  - **Novelty:** high.

- **C8. Resolution and model invariance of the ingredients.**
  - **Source claim:** Banacos 2014 footnote: the SSP grows with input resolution.
  - **Design:** learned ingredient curves are tied to HRRR's 3 km statistics. If inputs ever change (RRFS, Q6), refit the curves on the new model's climatology, or use quantile-normalised ingredients (Q4, Beucler).
  - **Mapping:** E (robustness).
  - **Feasibility:** analysis only until an RRFS archive exists.

- **C9. Lake-effect ingredient for the Stage 2 lake rule.**
  - **Source claim:** Banacos' 6 of 36 hybrid events and the GLERL lake-coupling result.
  - **Design:** a lake–850 hPa temperature difference and a fetch-alignment term for lake-adjacent stations.
  - **Mapping:** W2 for lake stations.
  - **Feasibility:** needs a lake surface temperature source (for example GLERL GLSEA). That source is UNVERIFIED for format and access, so check the official documentation first. About 1 week.
  - **Note:** this interacts with the label's lake-effect rule, so it falls under the label-revision rules.

### Gaps
- I could not read Colby et al. 2022 or Lukinbeal 2024 in full (AMS 403; NOAA IR record only), so their own future-work statements are not captured.
- No peer-reviewed SQW verification statistics (POD/FAR of SQWs) were found. The Snow Squall VLab training page ([vlab](https://vlab.noaa.gov/web/snow-squalls-and-snow-squall-warnings/training-references)) was not opened.
- The CSTAR SNSQ poster and the 2024 SPC slides were not readable (size limit, 403). Their claims are snippet-level.
- No paper was found that applies ML or a statistical hazard model specifically to snow squall onset. That supports novelty, but the search was not exhaustive (Google Scholar was not queried directly).

## Q2. Visibility and fog ML nowcasting: which next steps do these papers name (fusion, sequence models, probabilistic output, transfer)?

### Takeaway
The visibility literature agrees on three points. Observations dominate the first 1–2 h and NWP dominates later. NWP visibility should be used member by member, not averaged. Standard cross-validation schemes can inflate scores against a time-ordered split. Transfer across sites is the newest open question. For SquallNet the actionable items are a time-ordered evaluation, a leave-region-out transfer test, horizon-dependent weighting of observations against HRRR, and member-wise or cycle-wise HRRR visibility exceedance features.

### Cited Findings
- **Kneringer, Dietz, Mayr & Zeileis 2018/2019, Pure Appl. Geophys. (ordered logistic regression nowcasts of low-visibility states, Vienna, cold season)** ([doi:10.1007/s00024-018-1863-4](https://doi.org/10.1007/s00024-018-1863-4); full text read from the [Innsbruck working paper](https://www2.uibk.ac.at/downloads/c4041030/wpaper/2017-21.pdf))
  - The model beats persistence and climatology and is competitive with human forecasts. Persistence is hard to beat at the shortest leads.
  - The current state is the strongest predictor. Wind speed and near-surface stratification added nothing at Vienna.
  - Forecasts converge to climatology as lead time grows.
  - Two cold seasons of training were enough, with no gain beyond that.
  - **Stated future work:** the system is transferable to other airports but needs site-specific predictors. Additional model inputs and a higher forecast temporal resolution would help.
  - A related EMS abstract notes that the sharp beginnings and endings of events are hard to capture ([EMS2018 abstract](https://meetingorganizer.copernicus.org/EMS2018/EMS2018-733-1.pdf), snippet only).
- **Dietz, Kneringer, Mayr & Zeileis 2019, ASCMO 5, 101–114** ([doi:10.5194/ascmo-5-101-2019](https://doi.org/10.5194/ascmo-5-101-2019); open-access page read)
  - Up to +2 h, observations dominate. From +3 to +18 h, NWP gains importance, and NWP dew point depression becomes the strongest predictor from +8 h.
  - **Stated limitation:** NWP visibility and ceiling were excluded because their archive was too short.
  - **Stated future work:** include NWP visibility and ceiling, and use each ensemble member rather than the ensemble mean. The authors note that mean visibility or ceiling always yields lvp-free conditions.
- **Vorndran, Schütz, Bendix & Thies 2022, "Current Training and Validation Weaknesses in Classification-Based Radiation Fog Nowcast Using Machine Learning Algorithms", AIES 1(2)** ([doi:10.1175/AIES-D-21-0006.1](https://doi.org/10.1175/AIES-D-21-0006.1); abstract/snippet only, AMS 403)
  - Blockwise and leave-many-out cross-validation may inflate validation scores against a temporally ordered expanding-window split.
  - Information leakage between training and test sets is common.
  - Scores can mislead when persistence dominates, so formation and dissipation should be evaluated separately.
  - **Follow-up:** the same group's expanding-window XGBoost study appeared in QJRMS 2024 (vol. 150, issue 759, pp. 577–596 per a search summary; DOI UNVERIFIED) and an [EGU24 abstract](https://meetingorganizer.copernicus.org/EGU24/EGU24-8449.html).
- **Cerda Castillo 2025, "Geographic Transferability of Machine Learning Models for Short-Term Airport Fog Forecasting", arXiv:2510.21819** ([arXiv](https://arxiv.org/abs/2510.21819))
  - XGBoost with coordinate-free, physics-informed features, trained at one airport (Santiago), reached AUC 0.923–0.947 zero-shot at three distant airports.
  - Single author, preprint, no stated limitations on the abstract page.
  - The same author's METAR-only visibility nowcasting preprint claims 2.5–4× the recall of TAFs at 3 h ([arXiv:2512.16967](https://arxiv.org/abs/2512.16967)). Both are unreviewed.
- **Multi-site graph models for visibility**
  - GCN-GRU for Jiangsu Province beat a standalone GRU on 6-h visibility ([PMC11144213](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11144213/), snippet only).
  - TCN_GCN with a weighted loss for skewed visibility ([Meteorol. Appl. 2024, DOAJ record](https://doaj.org/article/fabaf810570b4e8bb06231bc5ed7484a), snippet only).
  - VN-Net fuses stations and satellite in a GCN ([arXiv:2404.16037](https://arxiv.org/abs/2404.16037)).
  - Lakatos' "dualGNN", trained with energy plus variogram score, post-processes ECMWF visibility at Central European stations. It beat copula-based multivariate methods, and the variogram term improved univariate skill ([arXiv:2509.02784](https://arxiv.org/abs/2509.02784); QJRMS Early View 2026 per arXiv).
  - All of these use dense, continuous visibility targets, not rare onsets.
- **FogNet (Kamangir et al. 2021)** is a 3D CNN on HRRR predictors at a target and 14 coastal locations, compared with HREF ([NWS CRP PDF](https://www.weather.gov/media/crp/Kamangir-et-al-2021.pdf), snippet only). A 2020 presentation listed explainable AI as next work, and FogNet-V2 (a vision transformer) followed ([AMS 2024 abstract](https://ams.confex.com/ams/104ANNUAL/webprogram/Paper431416.html)).
- **LAMP/HRRR meld:** an MDL presentation says earlier LAMP visibility work was largely unsuccessful, especially for the lowest values, which motivated melding with HRRR ([MDL PDF](https://www.weather.gov/media/mdl/pub/lamp_hrrr_ams_new_orleans_1_6_16_final.pdf), snippet only).
- **Herman & Schumacher 2016, "Using Reforecasts to Improve Forecasting of Fog and Visibility for Aviation", WAF** ([doi:10.1175/WAF-D-15-0108.1](https://doi.org/10.1175/WAF-D-15-0108.1)). Existence confirmed; content not read.
- **Gultepe et al. 2019, "A Review of High Impact Weather for Aviation Meteorology", PAGEOPH 176** ([doi:10.1007/s00024-019-02168-6](https://doi.org/10.1007/s00024-019-02168-6); abstract only): NWP needs continuous improvement at scales below about 1 km, and aviation forecasts should combine deterministic and statistical information.

### Inferences
- **C10. Time-ordered (forward-chaining) evaluation beside leave-one-winter-out.**
  - **Source claim:** Vorndran 2022.
  - **Design:** train 2020–21 → test 2021–22; train 2020–22 → test 2022–23; and so on, within development winters. Report it next to LOWO. If LOWO and forward-chaining rankings of v1 against LightGBM agree, the fold design is defensible. If they differ, that matters for the interview.
  - **Mapping:** E and W5.
  - **Feasibility:** hours to 1 day, CPU.
  - **Novelty:** low; it is standard good practice that judges recognise.

- **C11. Leave-region-out transfer test.**
  - **Source claims:** Cerda Castillo 2025 (coordinate-free physics features transfer); Kneringer (transfer needs site-specific predictors); Flora 2021 (did not test other regions; Q3); Kashinath "extrapolation" guideline (Q4).
  - **Design:** hold out a station group (for example New England or the western Great Lakes) and train on the rest of the development winters. Test whether the physics-structured hazard loses less skill than LightGBM.
  - **Mapping:** E (the CLAUDE.md goal "proof outside the training data") and W4.
  - **Feasibility:** 1–2 days, CPU.
  - **Novelty:** high. A transfer advantage would be the most direct evidence that "physics inside the model" buys something AP alone cannot show.
  - **Mechanism metric:** the drop in AP or log-likelihood from in-region to out-of-region, physics hazard against GBM.

- **C12. Horizon-dependent weighting of observations against NWP.**
  - **Source claim:** Dietz 2019 and Kneringer: observations dominate up to 2 h, NWP after.
  - **Design:** give the METAR trigger term its own per-segment weight. Today the trigger is shared, while ingredients get per-segment scales in `v3@3`. Expect the trigger weight to decay and the ingredient weights to grow with segment.
  - **Mapping:** W3.
  - **Feasibility:** a few lines in `model_v3.py`; a CPU fit.
  - **Mechanism metric:** the fitted trigger weights decrease monotonically across segments. If they do not, METAR trends carry no horizon-specific information.

- **C13. Exceedance-fraction HRRR visibility features.**
  - **Source claim:** Dietz 2019 (use members, not means).
  - **Design:** for VIS, REFC and CSNOW, compute the fraction of neighbourhood points and of f01–f04 lead hours (and of lagged cycles, if C6 is done) that exceed squall thresholds (VIS < 0.5 mi, REFC > 30 dBZ). Use these instead of, or beside, neighbourhood means.
  - **Mapping:** W1 and W3.
  - **Feasibility:** CPU if the neighbourhood arrays are on disk; otherwise a Colab extraction.

- **Not recommended:** GCN, TCN or ViT visibility models need dense continuous targets. They match the earlier rejection of multi-layer GNNs at 237 onsets. The variogram-score idea (Lakatos) is better used as a *diagnostic* of spatial coherence than as a training loss (see C25).

### Gaps
- Vorndran 2022 and the 2024 QJRMS follow-up were not read in full (AMS 403; follow-up DOI not confirmed).
- No visibility-ML paper on *snow* visibility onset at sub-hourly resolution with HRRR inputs was found.
- I did not search the aviation ceiling/visibility "time-to-event" literature, which the earlier report also flagged as unsearched.

## Q3. Rare-event weather ML (hail, tornado, lightning, convection initiation, severe wind): future-work items on label noise, few positives, spatial dependence, calibration and interpretability

### Takeaway
The strongest rare-event future-work statements concern labels and operational comparison. Flora et al. 2021 call report-based labels error-prone and propose better matching of observed to forecast objects, multiclass targets, ensembles of ML models and regional generalisation tests. TorNet uses label smoothing and warning-based hard negatives. Burke et al. show isotonic calibration on reports improves reliability. Mecikalski et al. show that adding NWP fields to satellite inputs cut false alarms. That suggests the converse for SquallNet: observational inputs such as radar crops may cut its NWP-driven false alarms. McGovern et al. 2024 and Mamalakis et al. 2022 supply an audit vocabulary (bias categories) and a test design (synthetic ground truth for explanations).

### Cited Findings
- **Flora, Potvin, Skinner, Handler & McGovern 2021, "Using Machine Learning to Generate Storm-Scale Probabilistic Guidance of Severe Weather Hazards in the Warn-on-Forecast System", MWR 149** ([doi:10.1175/MWR-D-20-0194.1](https://doi.org/10.1175/MWR-D-20-0194.1); full text read from [NSF PAR](https://par.nsf.gov/servlets/purl/10422706))
  - **Labels:** storm-track labels come from local storm reports. Near misses, where reports fall just outside the track, and missing reports mean skill is likely underestimated. A buffer distance *reduced* skill.
  - **Stated future work (labels):** match reports to observed storms, then observed storms to forecast storms.
  - **Stated future work (regions):** evaluate other regions, diurnal times and initialization times, because the data were mostly from the Great Plains.
  - **Stated future work (operations):** compare against operational methods such as ProbSevere.
  - **Stated future work (community):** address deficiencies in storm reporting. Azimuthal shear as a proxy label "has its own limitations".
  - **Stated future work (models):** use weighted ensembles of ML models, multiclass targets, CNNs, and a hybrid gridpoint/event framework.
  - **Results:** logistic regression gave higher success ratios than tree models at probabilities ≥ 20%. Reliability held up to 40–60% and degraded in the second hour.
  - **Follow-up:** Flora, Potvin and colleagues extended the approach to 2–6 h WoFS lead times with traditional ML and DL ([arXiv:2603.20250](https://arxiv.org/abs/2603.20250); abstract only).
- **Burke, Snook, Gagne, McCorkle & McGovern 2020, WAF 35(1) 149–168:** ML post-processing of HREFv2 for hail, with isotonic-regression calibration against storm reports and "practically perfect" fields. Calibration improved reliability and skill ([doi:10.1175/WAF-D-19-0105.1](https://doi.org/10.1175/WAF-D-19-0105.1); [NOAA IR](https://repository.library.noaa.gov/view/noaa/27459); abstract only).
- **Mecikalski et al. 2015, JAMC 54, 1039–1059:** logistic regression and random forests merged GOES CI predictors with RAP NWP fields for 0–1 h convective-initiation probabilities. Adding NWP gave "substantially fewer false alarms" than GOES alone ([doi:10.1175/JAMC-D-14-0129.1](https://doi.org/10.1175/JAMC-D-14-0129.1); abstract via [UCAR record](https://impacts.ucar.edu/en/publications/probabilistic-0-1-h-convective-initiation-nowcasts-that-combine-g/)). A 2016 VLab talk reports the operational algorithm uses logistic regression with 24 predictors, 9 satellite and 15 RAP ([VLab slides](https://vlab.noaa.gov/documents/10157/137122/VLab_Forum_05182016_Mecikalski.pdf/a86bffa6-e128-47a4-8bea-4897be9ebdf7), snippet only).
- **Leinonen, Hamann & Germann 2022, AIES** ([doi:10.1175/AIES-D-22-0043.1](https://doi.org/10.1175/AIES-D-22-0043.1); [arXiv abstract](https://arxiv.org/abs/2203.10114))
  - A lightning nowcast fusing radar, satellite, lightning, NWP and a DEM, at 5–60 min.
  - Focal loss gave only a small gain over cross-entropy, which is reasonable when recalibration is impractical.
  - The authors say future studies should calibrate the probabilistic output properly.
- **Veillette et al. 2025, "A Benchmark Dataset for Tornado Detection and Prediction Using Full-Resolution Polarimetric Weather Radar Data" (TorNet), AIES** ([doi:10.1175/AIES-D-24-0006.1](https://doi.org/10.1175/AIES-D-24-0006.1); full arXiv text read at [arXiv:2401.16437](https://arxiv.org/html/2401.16437v1))
  - **Negatives:** tornado-warned but non-tornadic storms serve as hard negatives.
  - **Label smoothing:** 10–20% smoothing reduces sensitivity to confirmed tornadoes with no visible signature and to strongly rotating nulls.
  - **Imbalance:** about 6.8% positives, kept realistic so false-positive rates can be assessed. Class weighting changed AUC by less than 0.5% for LR/RF.
  - **Stated future work:** add satellite, GLM lightning and NWP inputs, and move from detection to prediction.
- **McGovern et al. 2024, "Identifying and Categorizing Bias in AI/ML for Earth Sciences", BAMS 105(3)** ([doi:10.1175/BAMS-D-23-0196.1](https://doi.org/10.1175/BAMS-D-23-0196.1); full text read from [NSF PAR](https://par.nsf.gov/servlets/purl/10512789))
  - The paper is a taxonomy: systemic, historical (sensor changes), interpretation, processing, sampling, physics and validation bias.
  - It warns that resampling rare events toward 50/50 can make a model "significantly overpredict the rare class". Subsampling the *test* set reports unrepresentative results.
  - It warns against choosing metrics, such as accuracy, that flatter rare-event models.
  - Mitigation is deferred: "Future work on this topic will include focusing on the measurement and mitigation of risk."
- **Mamalakis, Barnes & Ebert-Uphoff 2022, AIES:** popular XAI methods are compared on a synthetic benchmark where the true attribution is known. Fidelity is otherwise judged subjectively ([doi:10.1175/AIES-D-22-0012.1](https://doi.org/10.1175/AIES-D-22-0012.1); [arXiv:2202.03407](https://arxiv.org/abs/2202.03407); abstract only).
- **Haynes et al. 2023, AIES:** a guide to simple neural-network uncertainty methods (parametric regression, quantile regression, CRPS training) and to evaluating them ([doi:10.1175/AIES-D-22-0061.1](https://doi.org/10.1175/AIES-D-22-0061.1); abstract only).
- **Trapp et al. 2006, "Buyer Beware: Some Words of Caution on the Use of Severe Wind Reports in Postevent Assessment and Research", WAF** ([doi:10.1175/WAF925.1](https://doi.org/10.1175/WAF925.1)). Existence confirmed; the title states the caution, and the content was not read.
- **Existence confirmed, not read this session:** Gagne et al. 2017 hail ([doi:10.1175/WAF-D-17-0010.1](https://doi.org/10.1175/WAF-D-17-0010.1)); Lagerquist et al. 2017 damaging wind ([doi:10.1175/WAF-D-17-0038.1](https://doi.org/10.1175/WAF-D-17-0038.1)); McGovern et al. 2017 and 2019 BAMS ([doi:10.1175/BAMS-D-16-0123.1](https://doi.org/10.1175/BAMS-D-16-0123.1), [doi:10.1175/BAMS-D-18-0195.1](https://doi.org/10.1175/BAMS-D-18-0195.1)); Chase et al. 2022 ML tutorial ([doi:10.1175/WAF-D-22-0070.1](https://doi.org/10.1175/WAF-D-22-0070.1)).

### Inferences
- **C14. Radar-crop features and an input-group ablation.**
  - **Source claims:** Mecikalski (fusing a second source cut false alarms); TorNet and Leinonen (fusion as future work); Flora (hybrid framework for when NWP misses storms).
  - **Design:** SquallNet already has radar crops. Derive a few physically named scalars:
    - maximum reflectivity in the upstream cone;
    - an elongated-band indicator (major/minor axis ratio of the ≥ 30 dBZ object);
    - the band's distance and ETA along the steering wind.
  - Run a pre-registered ablation by input group: HRRR only, + METAR, + 1-minute ASOS, + upstream stations, + radar.
  - **Mapping:** W2 and W1. Observed band presence separates squall days from merely stormy days, and is the observational twin of C1.
  - **Feasibility:** CPU. The main cost is archive coverage and the issue-time latency of radar crops; avoid any crop timestamped after issue time. About 3–5 days.
  - **Novelty:** high for squalls.

- **C15. Hard negatives from warnings, plus label smoothing.**
  - **Source claim:** TorNet's negatives and smoothing; McGovern's warning about test subsampling.
  - **Design:** in training only, up-weight station-hours inside SQW polygons or high-SSP hours without an onset (hard negatives). Apply 10–20% smoothing to catalogue events that fail the hand-check criteria or are non-strict.
  - **Constraint:** keep the test sets at the natural base rate.
  - **Mapping:** W2, W1 and L.
  - **Feasibility:** CPU, 1 day.
  - **Risk:** SQW polygons are partly forecaster judgement (the R2O criteria mention societal factors), so they are noisy negatives.

- **C16. A multiclass "visibility collapse type" target.**
  - **Source claim:** Flora 2021 (multiclass); Corrie 2024 (blowing snow; Q1).
  - **Design:** squall, blowing snow only, stratiform heavy snow, fog/other. It reuses the ~980 non-strict catalogue events and generalises round 3's two-stage design.
  - **Mapping:** W4, W2 and L.
  - **Feasibility:** CPU, 2–3 days.

- **C17. Synthetic-truth recovery test of the physics hazard.**
  - **Source claims:** Mamalakis 2022 (benchmark with known attribution); Kashinath guideline to evaluate fidelity on rare events (Q4).
  - **Design:** generate labels on the *real* development feature matrix from a known hazard: the Banacos SSP factors plus a known trigger, scaled to about 237 onsets. Fit v1/v3 and LightGBM, and check whether they recover the true ingredient curves. Repeat at 2×, 5× and 10× the positives.
  - **What it answers for W6:** whether the 1–3-effective-unit collapse comes from data scarcity (recovery fails at 237 but succeeds at 2,000) or from the parameterisation (it fails at every size).
  - **Mapping:** W6, W5 and E. It is ideal interview material: "my model can find a physics law I planted".
  - **Feasibility:** CPU, 1–2 days. Uses made-up labels, so it is allowed under "tests on made-up inputs".
  - **Novelty:** high for squalls.

- **C18. A bias audit table using the McGovern 2024 taxonomy.**
  - **Design:** one row per category for SquallNet:
    - historical: ASOS sensor or METAR format changes, HRRR version changes 2020–2026;
    - sampling: negative subsampling, 3× random-day weights;
    - processing: the visibility-drop rules;
    - validation: AP against CSI, the choice of folds.
  - **Mapping:** E.
  - **Feasibility:** hours.
  - **Authorship:** this is analysis Connor should write himself. Claude can supply the category list with its source, not project-specific wording.

- **C19. A calibration check on the per-horizon calibrators.**
  - **Source claim:** Burke 2020 (isotonic calibration) and Leinonen (calibrate).
  - **Note:** `protocol.md` section 8 already registers calibration variants, so the remaining item is only an isotonic-versus-Platt comparison per horizon on the 2023–24 calibration winter, with reliability diagrams at few-positive bin counts.
  - **Mapping:** E.
  - **Feasibility:** hours.

### Gaps
- Gagne 2017, Lagerquist 2017, Chase 2022/2023, Haynes 2023 and McGovern 2019 were confirmed to exist but not read, so their own future-work lists are not harvested.
- No icing or aircraft-icing ML paper was examined; that theme is uncovered.
- Spatial dependence in rare-event cross-validation (block designs) was not researched in depth. Roberts et al. 2017, "Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure", Ecography ([doi:10.1111/ecog.02881](https://doi.org/10.1111/ecog.02881), found via Crossref search, not read) is the standard reference to check.

## Q4. Physics-guided ML and hybrid-modelling reviews: which open problems apply to a small-data, monotone, ingredient-based hazard?

### Takeaway
The reviews converge on a few open problems. Physics-guided models should be tested on extrapolation and on tails, irreducible error should be separated from model error, and physics knowledge matters most in the small-data, non-stationary regime. Physics-guided initialization or pretraining, monotonicity-preserving architectures and physically rescaled ("invariant") inputs are named as under-explored. For SquallNet these become three experiments: physics-guided initialization of the ingredient curves, physically rescaled inputs tested out of region, and a label-noise ceiling that sets a realistic AP target.

### Cited Findings
- **Kashinath et al. 2021, "Physics-informed machine learning: case studies for weather and climate modelling", Phil. Trans. R. Soc. A 379: 20200093** ([doi:10.1098/rsta.2020.0093](https://doi.org/10.1098/rsta.2020.0093); full text read)
  - **"Lessons learned" guidelines:**
    - characterise all uncertainty sources;
    - set realistic objectives by "identifying errors that cannot be reduced", including limits of model structure and training data;
    - train on data with the noise and sparsity of the real application;
    - quantify how performance degrades with the degree of extrapolation;
    - evaluate fidelity on rare events, extremes and tails;
    - build interpretable models and perform ablation studies;
    - encourage reproducibility.
  - **Four grand challenges:** scientific, diagnostic (standardised benchmarks are "largely lacking"), computational and resource.
  - The authors also note that uncertainties from the chosen physics-based model structure cannot be improved by ML.
- **Willard, Jia, Xu, Steinbach & Kumar 2022, "Integrating Scientific Knowledge with Machine Learning for Engineering and Environmental Systems", ACM Computing Surveys 55(4), Article 66** ([doi:10.1145/3514228](https://doi.org/10.1145/3514228); full arXiv text read at [arXiv:2003.04919](https://arxiv.org/abs/2003.04919))
  - Several cells of their method-by-objective table are sparse or empty and represent opportunities. They single out physics-guided initialization (for example, pre-training) as having "a lot of opportunities".
  - They cite a monotonicity-preserving architecture for lake temperature as a transferable idea, and physics-informed propagation in graph networks with dynamic, physics-based graph structure as future research.
  - They also name ML combined with data-assimilation-style continuous state updating.
- **Beucler et al. 2021, "Enforcing Analytic Constraints in Neural Networks Emulating Physical Systems", Phys. Rev. Lett. 126, 098302:** constraints built into the architecture hold to machine precision without hurting performance, and errors fall in the outputs most affected by the constraints ([doi:10.1103/PhysRevLett.126.098302](https://doi.org/10.1103/PhysRevLett.126.098302); [arXiv abstract](https://arxiv.org/abs/1909.00912)).
- **Beucler et al. 2024, "Climate-invariant machine learning", Science Advances:** ML parameterisations "tend to extrapolate poorly" to unseen climates. Rescaling inputs and outputs with physical knowledge keeps accuracy across climates and configurations in three atmospheric models ([doi:10.1126/sciadv.adj7250](https://doi.org/10.1126/sciadv.adj7250); [arXiv abstract](https://arxiv.org/abs/2112.08440)).
- **Related evidence:** a 2022 preprint on physics-constrained deep-learning post-processing of temperature and humidity builds analytic equations into the network, which improves physical consistency without hurting skill ([arXiv:2212.04487](https://arxiv.org/abs/2212.04487v2), snippet only).
- **Reichstein et al. 2019, "Deep learning and process understanding for data-driven Earth system science", Nature** ([doi:10.1038/s41586-019-0912-1](https://doi.org/10.1038/s41586-019-0912-1)). Existence confirmed; content not read this session.

### Inferences
- **C20. Physics-guided initialization of the ingredient curves.**
  - **Source claim:** Willard 2022 names physics-guided initialization and pretraining as under-explored.
  - **Design:** initialise each monotone ingredient curve to the Banacos factor shape, or pretrain the curves on SSP-generated pseudo-labels from all development hours. Then fine-tune on real onsets with shrinkage toward the initial shape.
  - **Mapping:** W6 and W5. It gives the optimizer a non-collapsed starting point and an interpretable prior: "the data moved Banacos' curve here".
  - **Mechanism metric:** effective units per curve and the seed-to-seed curve-band width.
  - **Feasibility:** CPU, 1–2 days.
  - **Novelty:** high.
  - **Relation to earlier work:** it complements the earlier report's I-spline proposal. Splines fix the shape family, and initialization fixes the starting point.

- **C21. A label-noise ceiling as the "irreducible error" target.**
  - **Source claim:** Kashinath's "set realistic objectives".
  - **Design:** the only pre-registered hand-check round put strict-label precision at 0.62 (from the earlier report). Simulate the AP a *perfect* ranker would score against labels that are 38% wrong and have unknown recall. Use flip-noise simulation on development labels, or confident-learning estimates (Q5).
  - **Mapping:** E and W1. It frames AP ≈ 0.04 against an achievable ceiling rather than against 1.0.
  - **Feasibility:** hours, CPU.

- **C22. Physically rescaled inputs, tested out of region.**
  - **Source claim:** Beucler 2024.
  - **Design:** express wind as a station-climatology percentile and instability or moisture as standardised anomalies, or use already-invariant forms (RH, θe difference). Compare raw against rescaled inputs inside the leave-region-out test (C11).
  - **Mapping:** E and W4.
  - **Feasibility:** CPU, 1 day on top of C11.
  - **Novelty:** high for squalls.

- **Already satisfied:** the hard-constraint point (Beucler 2021) is met by SquallNet's monotone architecture and monotone LightGBM. It is an interview talking point, not a new experiment.

### Gaps
- Karpatne et al. 2017 ("theory-guided data science") and the 2024 knowledge-guided ML review ([arXiv:2403.15989](https://arxiv.org/pdf/2403.15989)) were not read.
- No paper applying monotone or shape-constrained neural nets to a weather hazard was found. The AIES search returned nothing on monotonicity specifically.
- The Beucler 2024 rescaling details were read at abstract level only.

## Q5. Weak supervision, noisy labels and event-catalog building in geoscience: open problems and transferable methods

### Takeaway
Geoscience event catalogues are still built mostly by heuristics or hand labels. The explicit open problems are labeller confidence, active learning to choose what to label, spatiotemporal consistency and transfer from heuristic to expert labels. ClimateNet found that pretraining on heuristic labels gave a *worse* model than training on fewer expert labels. Programmatic weak supervision (Snorkel) and confident learning are mature in ML but no squall or meteorological event-catalog application was found. Using them on the squall catalogue is a novel and cheap contribution, provided it respects the label-freeze rules.

### Cited Findings
- **Prabhat, Kashinath et al. 2021, "ClimateNet: an expert-labeled open dataset and deep learning architecture for enabling high-precision analyses of extreme weather", GMD 14, 107–124** ([doi:10.5194/gmd-14-107-2021](https://doi.org/10.5194/gmd-14-107-2021); open-access page read)
  - About 80 experts labelled atmospheric rivers and tropical cyclones with a confidence rating, and experts disagreed mainly on extents and edge cases.
  - Confidence ratings were collected but not used.
  - Transfer learning from heuristic labels was *less* skilful than training on the expert labels alone.
  - **Stated future work:** more labels; transfer and curriculum learning; active learning and human-in-the-loop correction; spatiotemporal constraints; generalisation tests on other models and observations; probabilistic segmentation weighted by expert confidence.
- **Ratner et al. 2017, "Snorkel", Proc. VLDB Endowment** ([doi:10.14778/3157794.3157797](https://doi.org/10.14778/3157794.3157797); existence confirmed, not read).
  - A 2022 label-augmentation paper shows Snorkel labeling functions written over weather features such as humidity and pressure, but on a toy rain-prediction table ([arXiv:2204.06436](https://arxiv.org/pdf/2204.06436), snippet only).
  - Weak supervision is used for disaster tweets: TweetDIS argues label volume compensates for label inaccuracy ([arXiv:2010.01683](https://arxiv.org/abs/2010.01683v1), snippet only). Yao et al. report weak supervision beating classifiers trained on more than 10,000 annotated tweets ([AAAI 2020](https://ojs.aaai.org/index.php/AAAI/article/view/5391), snippet only).
  - No gridded or station-based meteorological weak-supervision application was found.
- **Northcutt, Jiang & Chuang 2021, "Confident Learning: Estimating Uncertainty in Dataset Labels", JAIR** ([doi:10.1613/jair.1.12125](https://doi.org/10.1613/jair.1.12125); existence and title confirmed, not read).
- **Flora et al. 2021** (Q3): two-step matching of reports to observed storms and then to forecast storms. **TorNet** (Q3): label smoothing for signature-less positives. **McGovern et al. 2024** (Q3): interpretation and processing bias in turning raw data into labels, with the example that aggregating 5-min data to hourly can bias training data.

### Inferences
- **C23. Labeling functions and a label model for squall onset.**
  - **Source claims:** Snorkel; ClimateNet's future work on confidence-weighted labels.
  - **Labeling functions:**
    - ASOS 1-min visibility fall rate;
    - gust or wind increase;
    - pressure jump;
    - temperature fall;
    - SPECI with +SN or SN;
    - radar band passage (C5);
    - SQW polygon;
    - "visibility fell, but precipitation type is not snow" as a negative LF.
  - **Method:** a label model estimates each function's accuracy without ground truth and returns a probabilistic label. Use that label (a) as a training weight and (b) to rank catalogue events for the next hand-check round (active learning, per ClimateNet).
  - **Mapping:** L, W4 and W1.
  - **Feasibility:** CPU, 3–5 days with the `snorkel` package. The package's maintenance status and Windows/Python 3.12 compatibility are UNVERIFIED; check before installing it into the venv.
  - **Constraints:**
    - weak-supervision labels are on the plan's cut list, so they are a candidate only if time allows;
    - any change to the frozen label needs a dated notebook entry and reporting under both label versions;
    - hand checks use development winters only, never the holdout.
  - **Novelty:** high.

- **C24. A confident-learning audit of the catalogue.**
  - **Source claim:** Northcutt 2021.
  - **Design:** from out-of-fold v1 and LightGBM probabilities, estimate the noisy-versus-true label joint distribution and list the events most likely mislabelled in both directions: strict onsets that look like non-events, and high-probability non-events that look like missed squalls. Feed the list to Connor's hand-check queue, then compare the estimated noise rate with the 0.62 hand-check precision.
  - **Mapping:** L and E. It also supplies C21's noise estimate.
  - **Feasibility:** CPU, 1 day.
  - **Caution:** ClimateNet's heuristic-label result warns that training on noisier labels can hurt. Use this for *auditing*, not automatic relabelling.

- **C25. A squall-line object catalogue.**
  - **Source claims:** Flora's two-step matching; ClimateNet's spatiotemporal constraints.
  - **Design:** link station onsets on the same day into line objects, using steering-flow travel time with a tolerance. Store the line's speed, orientation, length and the stations it hit.
  - **What it enables:**
    - object-based verification (did the model flag the line, even if it missed a station?);
    - per-line skill;
    - the Hawkes term from the earlier report;
    - a reusable catalogue, one of the CLAUDE.md Grand Award criteria.
  - **Spatial-coherence diagnostic:** forecast against observed count of stations hit per day. This gives a variogram-score-style check of whether the model's storm-day false alarms are "line in the wrong place" or "no line at all".
  - **Mapping:** W2, E and the catalogue goal.
  - **Feasibility:** CPU, about 1 week.
  - **Novelty:** high.

### Gaps
- Snorkel, confident learning and the remote-sensing label-noise surveys were not read in full, so their limitations (for example, labeling-function correlation assumptions) are not documented here.
- No paper evaluating weak supervision for *station-based* meteorological events was found. That supports novelty, but the search was short.

## Q6. Station-network and graph models, and HRRR/RRFS post-processing: future work on model changes, ensembles and time-lagged inputs

### Takeaway
The post-processing reviews name NWP model changes as a central unsolved problem. Other open problems they list are rare events with short archives, the space–time dependence of corrected forecasts, blending nowcasts with NWP across lead times, and the lack of common benchmarks. That is directly relevant now, because NWS SCN 26-48 set RRFS/REFS to replace NAM, HREF, SREF and HiresW on 3 November 2026, with HRRR continuing for now. Station-graph papers report modest gains with dense data and list flow- or similarity-based graphs and spatio-temporal GNNs as future work. Time-lagged HRRR ensembles are underdispersive, and HREF was hard to beat. For SquallNet the actionable items are monitoring the HRRR version during the live season, a time-lagged exceedance feature (C6/C13), a station base-rate offset, and a public benchmark release of the catalogue.

### Cited Findings
- **Vannitsem et al. 2021, "Statistical Postprocessing for Weather Forecasts: Review, Challenges, and Avenues in a Big Data World", BAMS 102(3) E681–E699** ([doi:10.1175/BAMS-D-19-0308.1](https://doi.org/10.1175/BAMS-D-19-0308.1); full arXiv text read at [arXiv:2004.06582](https://arxiv.org/abs/2004.06582))
  - **Model changes:** they cause temporary degradation of post-processing. Rare or small-scale events may need a longer training period that spans model changes, rather than a short homogeneous one. ML models can take binary model-version indicators as predictors. New trials are needed whenever the NWP model changes.
  - **ML challenges:** exploit the structure in NWP errors more fully, and improve interpretability. Deep networks "can produce unexpected results at times".
  - **Blending:** no single universally applicable blending technique exists, and lead-time-dependent weighting of nowcasts against NWP is common practice.
  - **Future prospects:** no statistical method can go beyond the information in its inputs, so a common benchmarking platform is desirable. Other challenges are compute and staff, method choice, crowdsourced data, and forecasts at any location rather than only at stations.
  - **Operations:** performance should be demonstrated in trials long enough to measure rarer events, and monitored after implementation.
- **NWS SCN 26-48 (updated 15 Oct 2026)** ([NWS notice PDF](https://www.weather.gov/media/notification/pdf_2026/scn26-048_Updated_RRFS_and_REFS_Implementation.aaf.pdf); read in full)
  - **Implementation:** RRFS and REFS were scheduled for 3 November 2026, replacing NAM, HREF, SREF and HiresW.
  - **RRFS:** hourly, 3 km, to 18 h for most cycles and 84 h for 00/06/12/18 UTC.
  - **REFS:** combines current and 6-h-old RRFS deterministic and ensemble members. For CONUS, HRRR provides two additional members (current and 6 h old).
  - **Data availability:** a parallel feed has been on NOMADS since 12 August 2026.
  - **Precipitation type:** the October update replaced the microphysics-based instantaneous precipitation type (CSNOW etc.) with a diagnosed thermodynamic calculation, after freezing rain was over-forecast and sleet under-forecast.
  - **Not confirmed:** I did not confirm that the 3 November switch actually happened.
  - **HRRR continuity:** an NWS Q&A says HRRR is not retired with RRFSv1 ([RRFS webinar Q&A](https://www.weather.gov/media/wrn/calendar/RRFS_REF-Webinar%26RegistrationFormQANotes.pdf), snippet only), and a 2026 webinar says RRFS/REFS performance was comparable to operational CAMs in a 2025 evaluation ([webinar slides](https://www.weather.gov/media/wrn/calendar/RRFS_webinar_20260625.pdf), snippet only).
- **Rasp & Lerch 2018, "Neural Networks for Postprocessing Ensemble Weather Forecasts", MWR** ([doi:10.1175/MWR-D-18-0187.1](https://doi.org/10.1175/MWR-D-18-0187.1); full arXiv text read at [arXiv:1805.09091](https://arxiv.org/abs/1805.09091)): "encoding local information is very important". Station embeddings let one global model carry station information, and auxiliary predictors improve results considerably.
- **Feik, Lerch & Stühmer 2024, "Graph Neural Networks and Spatial Information Learning for Post-Processing Ensemble Weather Forecasts", arXiv:2407.11050** ([arXiv](https://arxiv.org/html/2407.11050v1); read)
  - Edges are fixed by a 100 km distance threshold that was not tuned.
  - The study covers only 2 m temperature at 122 stations.
  - **Stated future work:** spatio-temporal GNNs, meteorologically motivated similarity-based graphs, and station-specific benefits by weather pattern.
- **Schulz & Lerch 2022, MWR:** eight methods for wind-gust post-processing at 175 German stations were compared. Extra meteorological predictors gave a significant gain, and locally adaptive networks learned diurnal boundary-layer behaviour ([doi:10.1175/MWR-D-21-0150.1](https://doi.org/10.1175/MWR-D-21-0150.1); abstract only).
- **Haupt et al. 2021, "Towards implementing artificial intelligence post-processing in weather and climate: proposed actions from the Oxford 2019 workshop", Phil. Trans. R. Soc. A** ([doi:10.1098/rsta.2020.0091](https://doi.org/10.1098/rsta.2020.0091); [PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7898128/))
  - Proposed actions include a benchmark data repository, FAIR data, interpretability studies, metadata for labelled training data, and a database of recorded AI failures. These come from a search summary of NOAA records; the full text was not read (403).
- **Time-lagged HRRR ensembles**
  - The GSL HRRR-TLE uses the three most recent HRRR runs. Time-lagged ensembles are underdispersive and need spatial filtering and bias correction ([GSL article](https://publications.gsl.noaa.gov/articles/1606), snippet only).
  - In the 2021 Spring Forecasting Experiment, the 1200 UTC HREF proved "difficult to outperform", even with HRRR initializations as late as 1800 UTC (Wade et al. 2022, "Exploring Hourly Updating Probabilistic Guidance in the 2021 Spring Forecasting Experiment…", WAF, [doi:10.1175/WAF-D-21-0193.1](https://doi.org/10.1175/WAF-D-21-0193.1); finding from a search summary, not read).
  - The WPC snowband-probability prototype lists the HREF membership, including the 6-h time-lagged HRRR ([WPC page](https://www.wpc.ncep.noaa.gov/snowbands/about.php), snippet only).
- **Schwartz & Sobash 2017, "Generating Probabilistic Forecasts from Convection-Allowing Ensembles Using Neighborhood Approaches: A Review and Recommendations", MWR** ([doi:10.1175/MWR-D-16-0400.1](https://doi.org/10.1175/MWR-D-16-0400.1)). Existence confirmed; not read.

### Inferences
- **C26. HRRR version and continuity monitoring, plus an RRFS shadow comparison.**
  - **Source claims:** Vannitsem (model changes; trials after a change); SCN 26-48.
  - **What this changes and what it does not:** the frozen live model must not change, and HRRR is reportedly continuing. The task is to watch for HRRR changes during the live season: log the HRRR version string or GRIB metadata per cycle, and flag any operational HRRR update.
  - **Retrospective item:** a later RRFS-input variant is a retrospective result only, because RRFS has no multi-winter archive. The parallel feed starts 12 Aug 2026. The CSNOW definition change means a model trained on HRRR's CSNOW cannot simply take RRFS CSNOW.
  - **Mapping:** E, and a risk to the live season.
  - **Feasibility:** hours for logging. Any RRFS work is post-season.
  - **Process rule:** changing the live job's logging must not change the forecast. Enabling or changing the live job is Connor's action per CLAUDE.md.

- **C27. A station base-rate offset (a cheap "embedding").**
  - **Source claim:** Rasp & Lerch (encode local information).
  - **Design:** a fixed per-station log base-rate offset estimated from the catalogue's non-strict visibility-collapse climatology on training winters, entered as an offset rather than a free parameter. 237 positives cannot support 207 free station parameters.
  - **Mapping:** W1 and W2.
  - **Feasibility:** CPU, hours.
  - **Diagnostic:** it overlaps with the GPBoost/random-effect diagnostic in the earlier report.

- **C28. A public benchmark release of the catalogue and features.**
  - **Source claims:** Vannitsem (common benchmark platform); Haupt (benchmark repository, label metadata); Kashinath (standardised diagnostics); TorNet as a model.
  - **Design:** release development-winter catalogue, features and baselines (SSP, persistence, LightGBM, v1) with the split definitions.
  - **Exclusion:** the holdout and live outcomes stay out until Connor's own scoring is done.
  - **Mapping:** the "reusable catalog" Grand Award criterion.
  - **Feasibility:** days.
  - **Approval:** publishing to GitHub needs Connor's explicit approval per CLAUDE.md.

- **Not recommended now:** spatio-temporal GNNs and similarity graphs (Feik). They agree with the earlier rejection at 237 onsets. A flow-dependent one-layer aggregator stays an ablation behind the hand-built upstream features. A time-lagged HRRR ensemble is worth it mainly as exceedance or agreement features (C6/C13), since the literature shows TLEs are underdispersive and HREF hard to beat.

### Gaps
- I did not confirm that the RRFS switch actually happened on 3 November 2026. Check the latest SCN on the NWS notification page.
- The HRRR "not retired" statement is from a snippet of an NWS Q&A and was not read in full.
- No HRRR-based station post-processing paper for winter hazards with explicit future work was found. An HRRR forecast-error LSTM preprint using mesonet truth ([arXiv:2512.14898](https://arxiv.org/abs/2512.14898v1)) was surfaced but not read.
- The Haupt 2021 and Wade 2022 claims are from summaries, not full texts.

## Q7. Which harvested directions fit SquallNet best, ranked for the remaining schedule?

### Takeaway
After removing what round 3 and the 2026-12-02 report already cover, the best new candidates fall into three groups. **Diagnostic and validation experiments** are cheap and strong for judges: C17, C21/C24, C11/C22, C10, C4. **Evidence that separates squall days from merely stormy days** is the root of W2: C1, C14, C7. **Catalogue and label work** serves the Grand Award catalogue criterion: C25, C23, C28. All are retrospective development-winter work. None touches the frozen live model, its calibrator or the 2025–26 holdout.

### Cited Findings
- **Context from the repository:**
  - round 3 has already tested lead-matched HRRR, regime context and the auxiliary two-stage target (`results/challengers/protocol.md` §9);
  - `compare_round3.json` reports no confirmed 60-min gain and "better than reference" at 180 min for all four candidates; that run was made by Claude, so Connor needs to re-run it;
  - travel-time upstream features, the Hawkes term and I-spline curves remain unrun (`protocol.md` §9, "Not run in round 3").
- The source claims behind each candidate are cited in Q1–Q6 above.

### Inferences
Ranking by (expected information for the weak spots or the ISEF case) ÷ (cost), with CPU or Colab cost and novelty. The schedule context is 9 days to the 15 Dec freeze target. The live model is already frozen, so these are retrospective results.

| Rank | Candidate | Weak spot | Source of the open problem | Cost | Novelty for squalls | Falsifiable check |
|---|---|---|---|---|---|---|
| 1 | C17 synthetic-truth recovery test | W6, W5, E | Mamalakis 2022; Kashinath 2021 | CPU, 1–2 d | High | Curves recovered at ×N positives but not at 237 → data-limited; never recovered → parameterisation |
| 2 | C21 + C24 label-noise ceiling and confident-learning audit | L, E, W1 | Kashinath 2021; Northcutt 2021; ClimateNet | CPU, 1 d | High | Estimated noise rate consistent with 0.62 hand-check precision; ceiling AP reported |
| 3 | C11 + C22 leave-region-out with rescaled inputs | E, W4 | Cerda Castillo 2025; Beucler 2024; Flora 2021; Kneringer | CPU, 1–2 d | High | Physics hazard loses less AP or log-likelihood out of region than LightGBM |
| 4 | C1 lift/forcing ingredient (pressure-tendency version first) | W2, W1 | Banacos 2014 | CPU, 1 d (frontogenesis: Colab, ~1 wk) | High | Top-5-day share of false-alarm weight falls; within-day AP rises |
| 5 | C14 radar-crop band features + input-group ablation | W2, W1 | Mecikalski 2015; TorNet; Leinonen; Flora | CPU, 3–5 d | High | Ablation shows radar group lowers storm-day false alarms beyond HRRR + METAR |
| 6 | C7 blowing-snow false-alarm diagnostic (then C16 multiclass) | W2, L | Corrie 2024; Flora 2021 | CPU, hours (then 2–3 d) | High | Share of top false alarms that are windy, non-convective, low HRRR VIS |
| 7 | C2 near-miss diagnostic (then ordinal hazard) | W1, W4, E | Banacos 2014; Kneringer 2018 | CPU, hours (then 2–3 d) | Moderate | Share of top false alarms with vis < 3 mi or < 1 mi in window |
| 8 | C4 economic-value curves vs SSP, LAMP, SQW | E | Banacos 2014; R2O/FACETs; Tripp 2023 | CPU, hours | High | Value-curve dominance over the SSP across the cost/loss range |
| 9 | C10 forward-chaining evaluation | E, W5 | Vorndran 2022 | CPU, hours | Low | v1-versus-LightGBM ranking unchanged under time-ordered splits |
| 10 | C12 per-segment trigger weights | W3 | Dietz 2019; Kneringer 2018 | CPU, hours | Moderate | Trigger weight decays across segments |
| 11 | C20 physics-guided initialization of curves | W6, W5 | Willard 2022 | CPU, 1–2 d | High | Effective units > 3; curve bands narrower across seeds |
| 12 | C15 hard negatives + label smoothing | W2, L | TorNet; McGovern 2024 | CPU, 1 d | Moderate | Top-k precision rises at natural test base rate |
| 13 | C25 squall-line object catalogue + object verification | W2, E, catalogue | Flora 2021; ClimateNet | CPU, ~1 wk | High | Share of false alarms that are "line misplaced" against "no line" |
| 14 | C6/C13 time-lagged and exceedance HRRR features | W3, W1 | Radford 2019; Dietz 2019; HRRR-TLE | Colab extraction, ~1 wk | Moderate | Spearman(p60, p180) falls; storm-day false alarms fall |
| 15 | C27 station base-rate offset | W1, W2 | Rasp & Lerch 2018 | CPU, hours | Low | Day-intercept or station variance shrinks |
| 16 | C3 squall-type stratified skill | E, W2 | Lukinbeal 2024; CSTAR; SPC 2024 | 1–2 d tagging | High | False alarms or misses concentrate in one regime |
| 17 | C23 labeling functions + label model | L, W4 | Snorkel; ClimateNet | CPU, 3–5 d | High | Label-model accuracy estimates agree with hand checks; on the cut list |
| 18 | C5 radar "total observation" label flag | L, E | Banacos 2020 | CPU, 2–4 d | High | Agreement rate ASOS-vs-radar; label-version reporting |
| 19 | C26 HRRR version logging; RRFS post-season | E, live risk | Vannitsem 2021; SCN 26-48 | Hours | Moderate | Any HRRR change during the season is detected and dated |
| 20 | C28 benchmark release | Catalogue | Vannitsem; Haupt; TorNet | Days, needs Connor's OK | High | — |
| 21 | C9 lake-effect ingredient | W2 (lake stations) | Banacos 2014; GLERL | ~1 wk, new data source | Moderate | Lake-station false alarms fall; tied to the label's lake rule |
| 22 | C19 isotonic-vs-Platt per horizon | E | Burke 2020; Leinonen 2022 | Hours | Low | Reliability at sparse bins |

- **Rules that apply to every candidate:**
  - **Register first:** register each in `results/challengers/protocol.md` before any fit, with its mechanism metric, the 0.005 margin and the event-day bootstrap.
  - **Commands:** Connor runs every real-data fit or scoring command himself. Claude supplies the command and reads back the output.
  - **Label changes (C5, C9, C15 smoothing, C23):** these change or weight the label, so they need a dated notebook entry and results under both label versions.
  - **Holdout:** never use the 2025–26 holdout for hand checks, tagging (C3) or confident-learning audits (C24).
  - **Code from Claude:** mark it as AI-assisted and log it in `ai_log.md`.
- **Scope check:** none of these candidates needs a bigger learner. They add evidence (C1, C14, C7), test the physics claim (C17, C11, C22) or clean the labels (C21, C24, C23). The earlier report's conclusion that the model lacks evidence, not capacity, still holds.

### Gaps
- Expected AP gains are judgements, not measurements. Development differences below about 0.02 AP at 60 min are undetectable (earlier report), so each candidate is framed by a mechanism metric.
- Feasibility estimates assume the radar-crop archive, HRRR neighbourhood arrays and METAR pressure data are on disk in usable form. I did not check file coverage in this session.
- The schedule ordering (diagnostics before new inputs) is a recommendation for Connor to decide. It is not a recorded decision.
