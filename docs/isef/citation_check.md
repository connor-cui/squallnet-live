AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Citation check

A checklist for Connor, not a bibliography. Build your own bibliography only from sources you have read yourself. ISEF bans AI-created citations (Generative AI Use Table, Oct 2025, p. 2). At ISEF 2026, 93 finalists (7%) had two or more unverifiable citations and had to fix them and take CITI integrity training (2026 Scientific Integrity Report, p. 2).

**Method.** A read-only subagent searched the repo on 2026-12-06 and checked each reference against Crossref (DOI) or the publisher's page, one request at a time. Data-service URLs in `src/` (e.g. `download.py:4`), ISEF rule documents, and tools named without a citation (MetPy, LightGBM, Platt) are not counted as references.

## Totals

| Scope | Found | Confirmed | Corrected | Not found | Not checked: background |
|---|---|---|---|---|---|
| A. `docs/` outside `docs/research/`, `results/*.md`, code comments, notebook, README, CLAUDE.md, START_PROMPT.md | 22 | 19 | 2 | 1 | 0 |
| C. `docs/research/` (method-critical ones fully checked) | 1,304 | 163 | 1 | 0 | 1,140 |
| **All** | **1,326** | **182** | **3** | **1** | **1,140** |

182 + 3 + 1 + 1,140 = 1,326. `tests/`, `notebooks/hrrr_extract.ipynb`, `README.md`, `CLAUDE.md` and `START_PROMPT.md` contain no citations.

## A. References outside `docs/research/` (all checked)

| # | Where | As written | Status | What's wrong or missing | Verified at |
|---|---|---|---|---|---|
| A1 | `docs/plan.md:172` | Banacos et al. 2014, SSP, "(Weather and Forecasting)" | **Corrected** | Wrong journal. It is Banacos, Loconto & DeVoir, "Snow squalls: Forecasting and hazard mitigation", *J. Operational Meteorology* 2(12), 130–151 (2014). `plan.md:190` already says "not Weather and Forecasting" | doi:10.15191/nwajom.2014.0212 |
| A2 | `docs/plan.md:190`; `src/squallnet/thermo.py:4`; `docs/stages.md:132`; `results/stage2_audit_20261127.md:31`; `src/squallnet/sspcheck.py:3` | Banacos, Loconto & DeVoir 2014, JOM 2(12), 130–151 | Confirmed | Title not given in the repo | same DOI |
| A3 | `docs/plan.md:173` | Tillman 2026 MS thesis, UW-Madison AOS Journal vol. 48 | Confirmed | D'andre Tillman, MS thesis (2026), on GOES products and NEXRAD coverage in snow squalls. The AOS Journal is an "unofficial journal of working papers": cite it as a thesis. The claim that its future work calls for an ML nowcast was not checked | meteor.wisc.edu/aosjournal/volume48.html |
| A4 | `docs/plan.md:174` | Colbert, AMS 2020 | Confirmed (exists) | AMS 2020 Annual Meeting poster, Paper 365657; title and co-authors not given in the repo or checked | ams.confex.com/ams/2020Annual/webprogram/Handout/Paper365657/ColbertAMS2020poster.pdf |
| A5 | `docs/plan.md:175` | Hunter 2022, NWC REU paper | Confirmed | Incomplete: E. K. Hunter, A. A. Rosenow, H. D. Reeves, D. D. Tripp, "Building a Climatology of Snow Squall Conditions", NWC REU 2022 final paper | reu.caps.ou.edu/reu22/finalpapers/Hunter_FinalPaper.pdf |
| A6 | `docs/plan.md:176` | "MDL LAMP / GLMP documentation" | **Not found** | Names no specific document. A citable LAMP paper exists: Ghirardelli & Glahn 2010, *Wea. Forecasting* 25(4), 1027–1051 | doi:10.1175/2010WAF2222312.1 |
| A7 | `docs/plan.md:177` | Ratner et al., Snorkel / data programming | Confirmed | No year or venue in the repo. Snorkel: Ratner et al., *PVLDB* 11(3), 269–282 (2017). The 2016 data-programming paper was not checked | doi:10.14778/3157794.3157797 |
| A8 | `docs/plan.md:178` | Agarwal et al. 2021, Neural Additive Models | Confirmed | NeurIPS 34 (2021) | papers.nips.cc (2021, hash 251bd044…) |
| A9 | `docs/plan.md:179` | `nwsmatthewclay/BTV-SnowSquall` | Confirmed | GitHub repo exists | GitHub API |
| A10 | `docs/plan.md:185`; `src/squallnet/visibility.py:5` | NCEI DSI-6405 documentation | Confirmed | Two versions exist (2006 and 2022, "6405_02"); say which | NCEI record gov.noaa.ncdc:C00386 |
| A11 | `src/squallnet/asos1min.py:22` | station pressure in inHg "(NCEI DSI-6405)" | **Corrected** | Station pressure is in Page 2, **DSI-6406**, not 6405. The unit was not checked | NCEI record gov.noaa.ncdc:C00387 |
| A12 | `docs/plan.md:186`; `src/squallnet/asos1min.py:24` | DSI-6406 (precipitation type) | Confirmed | Individual codes not checked line by line | same record |
| A13 | `docs/plan.md:185`; `src/squallnet/visibility.py:7` | ASOS User's Guide, section 4.2 | Confirmed | March 1998; §4.2 "Automating Surface Visibility", p. 27. The day/night wording was not checked | weather.gov/media/asos/aum-toc.pdf |
| A14 | `docs/plan.md:191`; `src/squallnet/hrrr.py:35` | SCN 20-46 (HRRR v4 from 12 UTC 2 Dec 2020) | Confirmed | — | weather.gov SCN 20-46 (updated) |
| A15 | `results/challengers/protocol.md:96` | Kull et al. 2017, beta calibration | Confirmed | AISTATS 2017, PMLR 54, 623–631 | proceedings.mlr.press/v54/kull17a.html |
| A16 | `src/squallnet/challenger.py:102` | Leinonen et al. 2022 | Confirmed | *AIES* 1(4), e220043; the claim matches the paper | doi:10.1175/AIES-D-22-0043.1 |
| A17 | `src/squallnet/diagnostics.py:91` | CORP, Dimitriadis, Gneiting & Jordan 2021 | Confirmed | *PNAS* 118(8), e2016191118 | doi:10.1073/pnas.2016191118 |
| A18 | `src/squallnet/model_v2.py:11` | Lin et al. 2017 (focal loss) | Confirmed | ICCV 2017, 2999–3007 | doi:10.1109/ICCV.2017.324 |
| A19 | `src/squallnet/model_v2.py:12` | Byrd & Lipton 2019 | Confirmed | ICML, PMLR 97, 872–881 | proceedings.mlr.press/v97/byrd19a.html |
| A20 | `src/squallnet/thermo.py:10,22,32` | Bolton 1980, MWR 108, 1046–1053 | Confirmed | — | doi:10.1175/1520-0493(1980)108<1046:TCOEPT>2.0.CO;2 |
| A21 | `docs/isef_alignment_prompt.md:93` | 2026 Scientific Integrity Report figures | Confirmed | — | 2026 Scientific Integrity Report PDF (sspcdn) |
| A22 | `docs/isef_alignment_prompt.md:93` | Science News Explores, May 2026 | Confirmed | "Don't trust AI for help with citations, science-fair judges warn", 4 May 2026 | snexplores.org |

## C. Method-critical references in `docs/research/` (fully checked)

"Entries" counts how many separate citation entries for that work appear across files.

| # | Work | Entries | Status | Notes | Verified at |
|---|---|---|---|---|---|
| C1 | Banacos, Loconto & DeVoir 2014 (SSP) | 18 | Confirmed | | doi:10.15191/nwajom.2014.0212 |
| C2 | Saito & Rehmsmeier 2015 (precision–recall), PLoS ONE | 10 | Confirmed | | doi:10.1371/journal.pone.0118432 |
| C3 | Davis & Goadrich 2006, ICML | 3 | Confirmed | pp. 233–240 | doi:10.1145/1143844.1143874 |
| C4 | Boyd, Eng & Page 2013, ECML PKDD | 6 | Confirmed | | doi:10.1007/978-3-642-40994-3_29 |
| C5 | Boyd, Santos Costa, Davis & Page, ICML 2012 | 2 | Confirmed | | arxiv.org/abs/1206.4667 |
| C6 | Platt 1999 (Platt scaling) | 1 | Confirmed (exists) | Book chapter, *Advances in Large Margin Classifiers*, MIT Press; dated 1999 or 2000 by different sources; pages not checked; no DOI | cited by doi:10.1007/s10994-007-5018-6 |
| C7 | Niculescu-Mizil & Caruana 2005, ICML | 5 | Confirmed | | doi:10.1145/1102351.1102430 |
| C8 | Kull, Silva Filho & Flach 2017 | 7 | Confirmed | | see A15 |
| C9 | Dimitriadis, Gneiting & Jordan 2021 (CORP) | 9 | Confirmed | | see A17 |
| C10 | Ferro & Stephenson 2011 (SEDI) | 7 | Confirmed | Repo gives only a link; it is *Wea. Forecasting* 26(5), 699–713 | doi:10.1175/WAF-D-10-05030.1 |
| C11 | Hamill 1999, WAF 14, 155–167 | 7 | Confirmed | | doi:10.1175/1520-0434(1999)014<0155:HTFENP>2.0.CO;2 |
| C12 | Künsch 1989 (block bootstrap) | 2 | Confirmed | | doi:10.1214/aos/1176347265 |
| C13 | Politis & Romano 1994 | 2 | Confirmed | | doi:10.1080/01621459.1994.10476870 |
| C14 | Politis & White 2004 | 2 | Confirmed | A 2009 correction exists (doi:10.1080/07474930802459016) | doi:10.1081/ETC-120028836 |
| C15 | Singer & Willett 1993 (discrete-time hazard) | 3 | Confirmed | | doi:10.3102/10769986018002155 |
| C16 | Tutz & Schmid 2016 (book) | 3 | Confirmed | | doi:10.1007/978-3-319-28158-2 |
| C17 | Kvamme & Borgan 2021 | 12 | Confirmed | | doi:10.1007/s10985-021-09532-6 |
| C18 | Runje & Shankaranarayana, ICML 2023 (monotone networks) | 8 | Confirmed | | proceedings.mlr.press/v202/runje23a.html |
| C19 | Sill 1998, Monotonic Networks | 1 | Confirmed | NIPS 10 | papers.nips.cc/paper/1358 |
| C20 | Roebber 2009 (performance diagram) | 4 | Confirmed | | doi:10.1175/2008WAF2222159.1 |
| C21 | Murphy 1973 (Brier decomposition) | 2 | Confirmed | | doi:10.1175/1520-0450(1973)012<0595:ANVPOT>2.0.CO;2 |
| C22a | Gneiting & Raftery 2007 | 3 | Confirmed | | doi:10.1198/016214506000001437 |
| C22b | Gneiting & Raftery 2007, at `docs/research/research_notes/Rare event forecast diagnostic metrics/discrimination_calibration.md:63` | 1 | **Corrected** | Wrong DOI (`…000437` returns 404); correct is `…001437` | Crossref |
| C23 | Leinonen, Hamann & Germann 2022 | 6 | Confirmed | | see A16 |
| C24 | Byrd & Lipton 2019 | 2 | Confirmed | | see A19 |
| C25 | Lin et al. 2017 | 8 | Confirmed | | see A18 |
| C26 | Ghirardelli & Glahn 2010 (LAMP) | 2 | Confirmed | | doi:10.1175/2010WAF2222312.1 |
| C27 | "LAMP visibility paper, AMS 2005" | 2 | Confirmed (by search) | Author not given in the repo: D. E. Rudack, 21st Conf. Weather Analysis and Forecasting, P1.52 | vlab.noaa.gov LAMP_vis_paper_AMS2005_final.pdf |
| C28 | Lukinbeal 2024, JOM 12(2) | 5 | Confirmed | | doi:10.15191/nwajom.2024.1202 |
| C29 | SCN 26-48 (RRFS) | 2 | Confirmed | Updated 15 Oct 2026, effective 3 Nov 2026 | weather.gov SCN 26-48 |
| C30 | Hunter 2022 / Tillman 2026 / Colbert 2020 | 9 | Confirmed | see A3–A5 | |
| C31 | Ratner et al. 2017 / Agarwal et al. 2021 | 10 | Confirmed | see A7–A8 | |

Entries in the table: 163 confirmed + 1 corrected = 164 checked.

**Methods the project uses but never cites** (nothing to check, but a bibliography would need them): Holm 1979 (multiple testing); Ke et al. 2017 (LightGBM; only the docs website is cited); an HRRR description paper (e.g. Dowell et al. 2022).

## Background references (listed, not checked)

Counting rule: one entry per distinct link per file, plus unlinked author–year citations; counts were made by pattern-matching, so the split between checked and background may be off by a few.

| File (under `docs/research/`) | Total | Checked | Background (lines) |
|---|---|---|---|
| `audit2_squallnet.md` | 12 | 3 | 9 (17–41) |
| `audit_squallnet_live.md` | 13 | 3 | 10 (44–68) |
| `critiques/statistics_preregistration.md` | 2 | 0 | 2 (132, 165) |
| other `critiques/*.md` | 0 | 0 | 0 |
| `grand_award_patterns.md` | 94 | 0 | 94 (3–141) |
| `reports/ML methods for squall weak spots.md` | 61 | 4 | 57 (15–84) |
| `reports/Rare event forecast diagnostic metrics.md` | 38 | 9 | 29 (9–131) |
| `reports/SquallNet ISEF alignment prompt gaps.md` (local only) | 25 | 0 | 25 (22–128) |
| `reports/SquallNet challenger methods review.md` | 47 | 11 | 36 (9–84) |
| `reports/SquallNet method critique.md` | 75 | 16 | 59 (19–139) |
| `research_notes/ML methods…/few_positive_learning.md` | 48 | 0 | 48 |
| `…/interpretable_expressive.md` | 47 | 4 | 43 |
| `…/ranking_objectives.md` | 38 | 1 | 37 |
| `…/sequence_survival.md` | 54 | 6 | 48 |
| `…/spatial_relational.md` | 54 | 2 | 52 |
| `research_notes/Rare event…/discrimination_calibration.md` | 48 | 9 | 39 |
| `…/error_analysis_fixes.md` | 45 | 8 | 37 |
| `…/operating_point_event_time.md` | 39 | 5 | 34 |
| `research_notes/SquallNet ISEF alignment prompt gaps/` (local only, 4 files) | 65 | 0 | 65 |
| `research_notes/SquallNet challenger methods review/calibration_and_verification.md` | 80 | 26 | 54 |
| `…/constrained_and_spatial.md` | 67 | 10 | 57 |
| `…/prior_work.md` | 60 | 4 | 56 |
| `…/rare_events_and_hazard.md` | 53 | 4 | 49 |
| `research_notes/SquallNet method critique/calibration_operating.md` | 55 | 9 | 46 |
| `…/data_features.md` | 52 | 7 | 45 |
| `…/evaluation_design.md` | 52 | 8 | 44 |
| `…/labeling.md` | 39 | 9 | 30 |
| `…/model_structure.md` | 41 | 6 | 35 |
| **Total** | **1,304** | **164** | **1,140** |

## What to fix (these files are read-only in this session; listed for Connor)

1. `docs/plan.md:172`: Banacos et al. is in *J. Operational Meteorology*, not *Weather and Forecasting*.
2. `src/squallnet/asos1min.py:22`: station pressure is documented in DSI-6406, not DSI-6405.
3. `docs/research/research_notes/Rare event forecast diagnostic metrics/discrimination_calibration.md:63`: the Gneiting & Raftery DOI should end `…001437`.
4. `docs/plan.md:176`: "MDL LAMP/GLMP documentation" names no document.
5. `docs/plan.md:173-177`: Tillman, Colbert, Hunter and Ratner are cited too briefly for a bibliography.
