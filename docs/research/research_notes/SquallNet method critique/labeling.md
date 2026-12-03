# Event label and event definition: how to improve them, and the limits of each approach

Research note, 2026-12-02. AI-assisted (Claude). Scope: label quality and noise-robust training for the SquallNet-Live strict-squall label (`final-df7aa4e7ceb3`, 237 strict onsets 2020–21 to 2024–25, 153 fast-fall). Project facts quoted here come from `docs/label_freeze.md`, `docs/plan.md` section 5 and `src/squallnet/dataset.py`. Items marked **UNVERIFIED** were not confirmed from a primary source in this session: they come from memory or from a search-engine summary of a PDF that could not be opened. PDF text extraction failed on this machine (no pypdf or poppler), so the Banacos et al. (2014) and Hunter (2022 REU) PDFs were not read directly.

**Correction to the brief.** The brief says "~70% precision". The freeze record gives "full-label precision estimates 0.74–0.84 (plausible range 0.62–0.88); 0.818 in-sample on judged events" (`docs/label_freeze.md`). This note uses 0.70 as a conservative lower case and 0.80 as the central case.

## How published snow-squall and visibility-event climatologies define events

### Takeaway
There is no agreed operational definition of a snow squall. Published climatologies use station thresholds (visibility plus gust, sometimes wind direction) or radar case lists. Event counts are very sensitive to the visibility threshold. SquallNet's label is stricter and more automated than most published definitions: a 1-minute fall rate, 2-of-3 surface signals and a radar check. That is a strength to defend, but it also means no published benchmark label exists to validate against.

### Cited Findings
- **Banacos, Loconto and DeVoir (2014), NWA *Journal of Operational Meteorology* 2(12), 130–151, DOI [10.15191/nwajom.2014.0212](http://dx.doi.org/10.15191/nwajom.2014.0212).** The SSP (SNSQ) was built from a 36-event composite on the North American Regional Reanalysis. It combines 0–2 km AGL mean RH, 0–2 km potential instability (θe lapse) and 0–2 km mean wind, as an operational situational-awareness tool. Source: search summary of the [NWS BTV-hosted PDF](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf); the DOI was visible in the PDF. **UNVERIFIED:** the paper's exact event-selection criteria (visibility threshold, duration, lake-effect exclusion), because the PDF text could not be read.
- A later CSTAR poster treats SNSQ = 0.6 as the lower bound of the interquartile range of the 2014 cases. Source: search summary of the [Capella CSTAR poster](https://www.ametsoc.org/2021/assets/File/Capella_CSTAR_SNSQ%20.pdf); UNVERIFIED in the primary source.
- An NWS Wilmington (ILN) 2016 study found 0–2 km winds ≥ 20 kt in 88% of its squall events, significantly stronger than in the Banacos et al. composite. Source: search summary of [ILN 2016 NWA abstract](https://www.weather.gov/media/iln/research/2016_NWA_MKBH.pdf).
- A 2020 AMS paper concluded that SNSQ performs as a predictor of convective-instability-driven squalls. Squalls not driven by convective instability are less frequent and may need dynamic-instability variables. This is the origin of the "trigger term" idea. Source: search summary of [Bender et al., AMS 2020 extended abstract](https://ams.confex.com/ams/2020Annual/webprogram/Manuscript/Paper366057/Bender%20Extended%20abstract.pdf).
- Several sources state there is no exact, agreed definition of a snow squall, and earlier studies use different criteria and thresholds. The NWS public definition is a brief, intense burst of heavy snow that rapidly lowers visibility, often with gusty winds. Sources: [Hunter 2022 REU paper](https://reu.caps.ou.edu/reu22/finalpapers/Hunter_FinalPaper.pdf); [NWS ILN snow-squall brochure](https://www.weather.gov/media/iln/winter/SnowSquallBrochure.pdf).
- **Western Montana climatology:** gust ≥ 26 kt and visibility ≤ 0.8 km (0.5 mi), giving 74 events at 3 ASOS sites, 2000–2020. A Northeast study used hourly ASOS wind speed, wind direction and visibility. Source: search summary of [NOAA IR 69419](https://repository.library.noaa.gov/view/noaa/69419); the attribution of the Northeast study is UNVERIFIED.
- **Sudden snow-induced visibility drops (Hunter 2022, OU/NWC REU):** 5-minute ASOS data at CONUS airports, no snow in the prior hour, and the visibility threshold met within the first hour of snow. Raising the threshold from 0.4 km to 1.6 km raised event counts about 4–6×. Source: search summary of [Hunter 2022](https://reu.caps.ou.edu/reu22/finalpapers/Hunter_FinalPaper.pdf) ([HTML](https://caps.ou.edu/reu/reu22/finalpapers/Hunter-finalpaper.html)). Its "no snow in the prior 60 min" rule matches SquallNet's sudden-onset rule.
- **Other case lists:** about 100 southern New England squall events (1994–2018), and a radar-based climatology of 51 central-Pennsylvania squall cases (2018–2022). Some studies drop records from before ASOS was installed, to avoid observer inconsistency. Sources: search summaries of [AMS 2020 paper 371979](https://ams.confex.com/ams/2020Annual/webprogram/Paper371979.html) and the [Tillman M.S. thesis (UW–Madison)](https://meteor.wisc.edu/aosjournal/Volume48/Tillman_MS.pdf); exact attribution UNVERIFIED.
- **Radar limits for squalls:** squalls are shallow (about 2–3 km) and spatially discrete. Radar detection suffers from beam overshoot far from the nearest radar and from coverage gaps. Source: search summary of the [Tillman thesis](https://meteor.wisc.edu/aosjournal/Volume48/Tillman_MS.pdf). A Colorado squall was largely missed by the operational network until a gap-filling radar was mosaicked into MRMS. Source: search summary of Rosenow (MWR 2018), [NOAA IR 25690](https://repository.library.noaa.gov/view/noaa/25690).
- **NWS Snow Squall Warning:** issued on radar/satellite indication or reliable reports of squalls with visibility ≤ 1/4 SM, together with hazards such as sub-freezing roads or a falling temperature, gusts and blowing snow. Observed conditions are verified by ASOS, spotter, webcam, law-enforcement or emergency-management reports. Sources: [NWS directive PD 01-005-13](https://www.weather.gov/directives/sym/pd01005013curr.pdf) (section 7.2.2 text not read; criteria quoted via the [NWS BTV R2O extended abstract](https://www.weather.gov/media/btv/research/AMS%20R2O%20Conf._Snow%20SquallExtendedAbstract.pdf)); [NWS Snow Squall IBW guide](https://www.weather.gov/media/safety/Snow-Squall-IBW.pdf). Environment Canada uses visibility < 400 m for lake-effect squall warnings (same search; secondary).
- **Automated radar feature detection:** Tomkins et al. (2024) detect linear, locally enhanced winter echoes ("snow bands") with two adaptive differential thresholds on a snow-rate field (not raw reflectivity). It was demonstrated on Northeast-US NEXRAD composites and is applicable to any gridded radar. Source: [Tomkins et al., AMT 17, 3377–2024](https://amt.copernicus.org/articles/17/3377/2024/) (abstract-level). No published automated squall detector running on MRMS was found.

### Inferences
- SquallNet's onset rule (≥ 3 mi → ≤ 0.5 mi within 30 min) sits at the strict end of published visibility thresholds: 0.5 mi ≈ 0.8 km, the same as the Montana study and stricter than many hourly-METAR studies. The SQW criterion is stricter still (≤ 1/4 mi). Hunter's 4–6× sensitivity means any change to the visibility threshold changes the event population a lot. A threshold sensitivity table (count at 0.25 / 0.5 / 1 mi) is cheap context for judges and does not change the label.
- The 2-of-3 surface-signal rule (temperature drop, gust, pressure jump) adds frontal/convective signatures that the published station climatologies mostly lack. It resembles the "dynamic" (non-convective, frontal) squall type that Bender et al. say SNSQ handles poorly. This is a reasonable defence of why the model needs a trigger term beyond SSP ingredients.
- No published squall climatology reports label precision against an independent check. The project's hand-checked precision (0.74–0.84) is therefore unusual and worth stating as a contribution.

### Gaps
- Banacos et al. (2014) event-selection rules, the Burlington (BTV) and State College (CTP) operational squall databases, and any Lundstedt or Apsley squall/visibility studies named in the brief were not found or not readable. **I found no source for "Lundstedt" or "Apsley" snow-squall work in this session; they may be misremembered names.**
- No source was found on ASOS forward-scatter visibility sensor behaviour in heavy snow or blowing snow (for example, false low visibility from blowing snow without falling snow). This matters for false positives and should be checked in the ASOS User's Guide (UNVERIFIED that it covers this).

## Radar relabeling, weak supervision and multi-source consensus labels

### Takeaway
Combining several noisy sources can raise label coverage and consistency. Snorkel reports results close to hand-labeled training sets. But the meteorology evidence (Flora et al. 2025, hail) shows that each source has its own errors that do not cancel. A model scores best against whichever target it was trained on. A label built from the same fields the model or a baseline uses becomes partly circular. For SquallNet, a weak-supervision label is a "later, reported alongside" item. Radar-only relabeling is limited by beam overshoot of shallow squalls.

### Cited Findings
- **Snorkel (Ratner et al. 2017, *PVLDB* 11(3):269–282, [arXiv:1711.10160](https://arxiv.org/abs/1711.10160)):** labeling functions with "unknown accuracies and correlations" are denoised without ground truth (data programming). Results: subject-matter experts built models 2.8× faster than with seven hours of hand labeling, with 45.5% average predictive improvement over hand labeling; within 3.60% on average of large hand-curated training sets; 132% average improvement over prior heuristic approaches. All domains are text or image extraction with thousands to millions of unlabeled items.
- **Flora et al. (2025), "Assessing the Impact of Biased Target Variables on Machine Learning Models of Severe Hail," *Weather and Forecasting* 40(7), 1015–1028, DOI [10.1175/WAF-D-24-0051.1](https://doi.org/10.1175/WAF-D-24-0051.1) ([NOAA IR](https://repository.library.noaa.gov/view/noaa/71968)):**
  - all models scored better when evaluated on radar-derived MESH, whatever they were trained on;
  - the best model for a given evaluation target was the one trained on that target;
  - MESH captured nighttime events and was "more spatially and temporally consistent with WoFS";
  - combining MESH and storm reports did not significantly improve performance, which the authors attribute to unique error sources in each;
  - which target better predicts true hail occurrence remains undetermined.
- **Report-based labels carry population and perception bias:** hail and tornado reports are skewed toward roads and cities, and human-estimated wind speeds cluster on multiples of five. Source: [McGovern et al., "The Need for Ethical, Responsible, and Trustworthy AI for Environmental Sciences," arXiv:2112.08453](https://arxiv.org/pdf/2112.08453). Hand-labeling only storms with severe reports biases samples toward supercells (same search; secondary).
- **Radar echo-feature methods:** adaptive-threshold linear-feature detection is feasible on gridded composites (Tomkins et al. 2024, above). Shallow squalls are under-sampled far from radars (Tillman thesis, above).
- **Noisy positions in operational datasets:** a 2024 ICML-workshop paper treated misaligned tropical-cyclone positions as label noise. A network trained on those noisy labels was preferred by humans over the IBTrACS labels themselves. Source: search summary of [arXiv:2406.15027](https://arxiv.org/abs/2406.15027v1); this indicates that models can average out position noise.

### Inferences
- **Circularity is concrete here, not hypothetical.** Three of the label's own components use data that the model or a baseline also sees:
  1. **Lake-effect rule (rule 7):** uses HRRR 850 hPa temperature and HRRR lake-surface temperature. The model's ingredients come from HRRR. Because `targets()` builds `y_h` only from **strict** onsets, issue times before a lake-effect onset are scored as negatives (y = 0), not masked. A model with HRRR inputs can learn "large lake–850 ΔT near a lake → no event", a rule baked into the label. That earns discrimination credit that SSP, HRRR visibility and LAMP cannot earn. *Effect:* possible inflation of the model-vs-baseline gap on lake-adjacent stations.
  2. **Radar rule (rule 6):** "≤ 40% of the 100 km disk" removes widespread snow. If any model input is radar-derived (I did not confirm whether SquallNet uses radar inputs), the same applies.
  3. **The plan's weak-supervision option lists "SQW overlap" as a labeling function** (`docs/plan.md` section 5). Using NWS warnings to build the label would bias the comparison *against or toward* NWS warnings, which are a named baseline. It must not be an LF if SQW stays a baseline.
- **Snorkel's gains transfer poorly at n ≈ 240 positives.** The label model estimates LF accuracies from their agreement on unlabeled data. SquallNet's LFs (visibility, temperature, gust, pressure) all come from the same ASOS station and minute, so their errors are correlated (for example, a sensor outage or a frontal passage fires several at once). The 2-of-3 rule is already a hand-set vote; a label model replaces it with fitted weights. The plausible gain is better ranking of borderline events, not more true positives.
- **Radar relabeling** (for example, a Tomkins-style linear-feature check replacing the 10/15%/40% disk rule) mainly helps false positives from widespread, non-banded snow. It cannot fix missed shallow squalls far from radar, and it raises lake-effect band confusion, since lake bands are linear too.

#### Approach table (relabeling family)
| Approach | Evidence | Expected gain here | Cost (CPU laptop) | Fair-test risk | Verdict |
|---|---|---|---|---|---|
| Score with non-strict onsets (lake-effect, synoptic, radar-failed, 1-of-3) **masked** instead of negative, as a sensitivity analysis | Standard "ignore" practice; `subset_targets()` already masks slow-fall strict onsets the same way | Removes the HRRR-lake shortcut from scoring; shows whether the model's win survives | Low: reuse the `mhc_` mask logic; no new data | None if pre-registered as a secondary scoring variant before holdout scoring; the label is unchanged | **Now** (register before any holdout scoring) |
| Weak-supervision label model (Snorkel-style) over ASOS LFs, no SQW and no HRRR LFs | Snorkel (text/image) ≈ hand-label quality; Flora 2025: sources don't cancel | Small; mainly reorders borderline events | Medium: `snorkel` or a 30-line EM on about 5 LFs; CPU trivial | A new label must be reported alongside v1 and never tuned on holdout | **Later** (already on the cut list) |
| Radar linear-feature relabel (Tomkins-style) | AMT 2024 method; beam-overshoot limits | Fewer widespread-snow false positives; does not fix overshoot misses | Medium: radar crops already exist; re-implement thresholds | Circular if the model sees radar | **Later** |
| MRMS echo-top / MESH-style radar fields | No squall-specific evidence found | Unknown | High: new downloads | Low if not model inputs | **Skip** for now |
| Consensus with LSRs, SQW polygons, METAR SQ/+SN codes | McGovern: report bias; SQW is a baseline | Some external validation | Low–medium | **High** if used in the label (SQW baseline); fine as descriptive cross-tabs | **Now, descriptive only** (for example, "x% of strict onsets fall inside an SQW polygon"); **skip** as a label input |

### Gaps
- No study was found that applies weak supervision or Snorkel to meteorological event labels, or that measures label-model gains with fewer than a few hundred positives.
- No documentation was found on MRMS products specific to snow squalls (for example, a squall or echo-top product suited to shallow winter convection).

## Noise-robust training for rare positives (about 240 events)

### Takeaway
Most noise-robust methods in the literature (co-teaching, small-loss selection, confident learning, loss correction) were developed and tested on large, balanced image datasets. They rely on estimating noise rates or on per-class statistics that are unstable with a few hundred positives. For a rare positive class, small-loss selection tends to discard hard true positives. The defensible options at this size are simple: per-event soft weights from hand-check strata, fixed in advance; mild label smoothing at most; and treating the frozen label as the target, then interpreting outputs through a noise model.

### Cited Findings
- **Song et al. (2022), "Learning from Noisy Labels with Deep Neural Networks: A Survey," *IEEE TNNLS*, [arXiv:2007.08199](https://arxiv.org/abs/2007.08199):** reviews 62 robust-training methods in five categories and discusses noise-rate estimation and evaluation practice. The abstract page does not name the categories or discuss small or imbalanced data. From memory (UNVERIFIED), the categories are robust architecture, robust regularization, robust loss, loss adjustment and sample selection.
- **Confident learning (Northcutt, Jiang and Chuang, *JAIR* 2021, [arXiv:1911.00068](https://arxiv.org/abs/1911.00068)):** rests on a class-conditional noise assumption. Estimating the joint distribution of noisy and true labels "requires disambiguation of epistemic uncertainty". Per-class thresholds act as calibration against imbalance. Source: search summaries of the arXiv versions.
- **Rare classes with unreliable labels:** a 2026 paper on imbalanced learning with noisy labels states that within-class normalization cannot recover a rare class when all of that class's available labels are unreliable. Source: search summary of [arXiv:2609.16380](https://arxiv.org/pdf/2609.16380) (UNVERIFIED beyond the snippet).
- **Flagged ≠ wrong:** in Northcutt et al.'s test-set audit, only 51% of candidates flagged by confident learning were confirmed by humans as mislabeled. Source: [Northcutt, Athalye and Mueller, NeurIPS 2021 Datasets & Benchmarks, arXiv:2103.14749](https://arxiv.org/abs/2103.14749).
- **UNVERIFIED (from memory; not fetched this session; check before citing):**
  - forward/backward loss correction with a known noise matrix gives unbiased risk ([Patrini et al., CVPR 2017, arXiv:1609.03683](https://arxiv.org/abs/1609.03683); [Natarajan et al., NeurIPS 2013](https://papers.nips.cc/paper/2013/hash/3871bd64012152bfb53fdf04b401193f-Abstract.html));
  - co-teaching trains two networks that exchange small-loss samples, relying on deep nets fitting clean patterns before noise ([Han et al., NeurIPS 2018, arXiv:1804.06872](https://arxiv.org/abs/1804.06872));
  - label smoothing can mitigate label noise and is related to loss correction ([Lukasik et al., ICML 2020, arXiv:2003.02819](https://arxiv.org/abs/2003.02819));
  - for a classifier trained on "selected completely at random" positive labels, the noisy-label posterior is a constant multiple of the true posterior, so ranking is preserved ([Elkan and Noto, KDD 2008](https://doi.org/10.1145/1401890.1401920)).

### Inferences
- **The frozen label is the forecast target.** A model trained with proper scoring on noisy labels estimates P(strict label | x). If false labels are independent of the inputs, this is ≈ β·P(true squall | x) + (small), so the ranking is unchanged and only the probability scale shifts (Elkan–Noto logic). So for the fair test, noise mainly (a) lowers measurable skill for every method equally and (b) blurs calibration of "true squall" probability. It does not need training-time correction. Corrections belong in interpretation and reporting.
- **When noise depends on the inputs, it matters.** False positives here are not random: they are blowing snow, banded synoptic snow, fog, or missed lake bands. Those share HRRR ingredients with real squalls. A model will partly learn to predict the false positives, which is harmless for scoring against the frozen label but inflates "true squall" probabilities. Loss correction with a constant noise rate cannot fix feature-dependent noise.
- **Co-teaching and small-loss selection:** with about 240 positives among many negatives (the day sample has 84 event days vs 200 sampled days), the per-sample loss of true positives is high early in training. Small-loss selection would preferentially drop real squalls. SquallNet's model is a small monotonic structured model, not a large deep net that memorizes, so the memorization premise does not hold. **Skip.**
- **Confident learning:** out-of-fold model probabilities on the 237 positives can rank "suspect" labels for **human** review. That is a triage list, not automatic relabeling: with about 51% confirmation in Northcutt's audit, auto-removal would discard real squalls. **Later, triage only, development winters only.**
- **Soft labels or per-event weights from hand-check strata:** for example, weight w = estimated precision of the event's stratum (fast-fall vs slow-fall; lake-adjacent vs not; radar distance), fixed from development-winter hand checks before the run. This is the cheapest principled option. The strata must be defined from label-time attributes only (fall time, station type), not from model outputs or HRRR fields, to avoid circularity. Expected gain: small, mostly calibration. A 5-fold train/calibrate comparison would show it.
- **Label smoothing (for example, positives = 0.9):** for rare events, uniform smoothing also raises the negative targets above 0. With millions of negatives, that biases every forecast upward and harms reliability. One-sided smoothing (positives only) is effectively the soft-weight approach above. If used, keep it one-sided and fix it in advance.

#### Approach table (training family)
| Approach | Evidence | Expected gain here | Cost | Fair-test risk | Verdict |
|---|---|---|---|---|---|
| Train on the frozen label as is; interpret through a noise model | Elkan–Noto logic (UNVERIFIED citation) | Baseline; keeps the fair test clean | None | None | **Now** (current plan) |
| Per-event soft weights from pre-set hand-check strata (fast-fall etc.) | Standard importance weighting; no squall-specific study | Small (calibration, robustness) | Low | Low if strata fixed before any v2 run; report as retrospective v2 | **Later** (v2) |
| One-sided label smoothing | Lukasik 2020 (UNVERIFIED) | Small | Trivial | Low; v2 only | **Later**, if at all |
| Forward loss correction with constant flip rates | Patrini 2017, Natarajan 2013 (UNVERIFIED) | About 0 for ranking; noise is feature-dependent | Low | Low | **Skip** |
| Co-teaching / small-loss selection | Han 2018 (UNVERIFIED); premise needs large deep nets | Negative (drops rare true positives) | Medium | Low | **Skip** |
| Confident learning → human-review triage list | Northcutt 2021: 51% of flags confirmed | Better hand-check yield | Low (cleanlab or out-of-fold probabilities) | **High** if used to relabel training or holdout events; OK as a review queue for a v2 label | **Later**, triage only |

### Gaps
- No published study was found on noise-robust training with only a few hundred positive events in a meteorological nowcast. Every claim about behaviour at n ≈ 240 is an inference.
- The Patrini, Han, Lukasik and Elkan–Noto details are from memory; they were not fetched in this session.

## How much does about 70–80% label precision cap measurable skill, and how should results be reported?

### Takeaway
If false labels look like ordinary negatives, a perfect squall detector scored against labels with precision β reaches observed AP ≈ β × (share of true squalls that the label catches) and observed AUC ≈ β + (1−β)/2. At β = 0.7 that is AP ≈ 0.71 and AUC ≈ 0.85; at β = 0.8, AP ≈ 0.8 and AUC ≈ 0.9. Missed squalls in the "negative" class lower the AP ceiling further. Jain et al. (2017) give closed-form corrections for AUC, and threshold-wise corrections for precision, recall and AUC-PR. They need the precision estimate and assume the noise is independent of the inputs, so corrected numbers should be reported as a bracket alongside the raw score and the fast-fall subset.

### Cited Findings
- **Jain, White and Radivojac (2017), "Recovering True Classifier Performance in Positive-Unlabeled Learning," AAAI-17, DOI [10.1609/aaai.v31i1.10937](https://ojs.aaai.org/index.php/AAAI/article/view/10937), [arXiv:1702.00518](https://ar5iv.labs.arxiv.org/html/1702.00518).** Notation: α = fraction of true positives in the "unlabeled/negative" set; β = fraction of true positives in the labeled-positive set (that is, label precision); γ = TPR; η = FPR.
  - Observed rates: η_obs = αγ + (1−α)η and γ_obs = βγ + (1−β)η.
  - Recovered: γ = [(1−α)γ_obs − (1−β)η_obs]/(β−α); η = [βη_obs − αγ_obs]/(β−α).
  - **AUC_true = [AUC_obs − (1−(β−α))/2]/(β−α).**
  - There is no closed form for AUC-PR. It is recovered by correcting precision and recall at each threshold and integrating.
  - On 12 UCI datasets, uncorrected AUC errors reached about 0.37, and uncorrected AUC-PR errors were often 0.6–0.75. Corrected errors were mostly 0.00–0.05 with the true α and β, and larger when α and β were estimated.
- **Label errors flip model rankings:** on corrected ImageNet labels, ResNet-18 beats ResNet-50 if the mislabeled share of the test set rises by just 6%. On CIFAR-10, VGG-11 beats VGG-19 at +5%. The average test-set error rate is ≥ 3.3% across 10 benchmarks. Source: [Northcutt et al. 2021, arXiv:2103.14749](https://arxiv.org/abs/2103.14749).
- **The evaluation target shapes the ranking:** each hail model scored best on the target it was trained on ([Flora et al. 2025](https://doi.org/10.1175/WAF-D-24-0051.1)).
- **Project numbers** (`docs/label_freeze.md`): precision 0.74–0.84 (plausible 0.62–0.88). There are 153/237 fast-fall events, and the fast-fall subset is pre-registered as the high-confidence subset. `subset_targets()` already masks slow-fall strict onsets when scoring the subset.

### Inferences
- **Simulation (made-up data, `D:\claude\scratch\lblres_apsim.py`; illustration only, not a project result):** an oracle that ranks every true squall above every non-squall was scored against noisy labels (about 0.8% base rate, 300k samples).

  | Label precision β | Missed true squalls (as share of caught) | False labels look like | Observed AP | Observed AUC |
  |---|---|---|---|---|
  | 0.70 | 0 | random negatives | 0.71 | 0.84 |
  | 0.70 | 0 | top-5% negatives (lookalikes) | 0.78 | 0.99 |
  | 0.70 | 30% | random | 0.55 | 0.85 |
  | 0.85 | 0 | random | 0.85 | 0.92 |
  | 1.00 | 30% | random | 0.77 | 1.00 |

  The AUC row at β = 0.7 matches Jain's formula (0.7·1 + 0.15 = 0.85). **The AP ceiling ≈ β × label recall of true squalls**, and missed squalls hurt AP as much as false labels do.
- **What this means for SquallNet's numbers:** an observed AP of, say, 0.15 is about 20% of a ceiling near 0.7 (or 0.55 if the label misses about 30% of real squalls). All methods, including the baselines, share the same ceiling. **Relative comparisons (skill scores vs HRRR, SSP, LAMP) are more trustworthy than absolute AP**, provided the noise does not favour one method.
- **Noise that is not neutral between methods:** because the lake rule uses HRRR, and because radar-confirmed events may favour methods that track radar-like structure, label noise can systematically favour some methods. That is the scenario where Northcutt-style ranking flips happen. Hence the masked-scoring sensitivity analysis (section above) and the fast-fall subset matter more than a precision correction.
- **Uncertainty in β is large.** With about 50 hand checks, the 95% interval on 0.80 is roughly ±0.11 (normal approximation, √(0.8·0.2/50) ≈ 0.057). That is the "plausible 0.62–0.88" spread. Corrected AUC moves a lot across that range: an observed 0.80 maps to a true AUC of about 0.88 at β = 0.80, 0.93 at β = 0.70 and 1.0 at β = 0.60 (α ≈ 0). So corrected metrics must be shown as a range over the β interval, not a point. Expanding hand checks to 100+ on development winters (already planned) is the cheapest way to tighten it.
- **Recommended reporting set** (all pre-registered before holdout scoring; none changes the label):
  1. raw scores on the frozen label (primary);
  2. the same on the fast-fall subset, with slow-fall masked (already coded);
  3. scores with non-strict onsets masked (lake-effect, synoptic, radar-failed, 1-of-3);
  4. Jain-corrected AUC (and threshold-corrected AUC-PR) shown as a bracket over the β interval, labelled "assumes noise independent of inputs";
  5. AP divided by the simulated or analytic ceiling, as context only;
  6. a stratified precision table (fast-fall vs slow; lake-adjacent vs not) from development-winter hand checks.
- **Fair-test boundary:** hand checks and any v2 relabeling stay on 2020–21 to 2024–25 only. The holdout winter is labeled with `final-df7aa4e7ceb3` and scored once. The G2 winter (2024–25) already contributed to the lake-zone choice (disclosed in `label_freeze.md`), so any v2 label work should note that.

### Gaps
- Jain's corrections assume "selected completely at random" noise. No published correction was found for feature-dependent noise with rare positives; treat corrected values as rough.
- The label's recall of true squalls (α, missed events) is unmeasured. Estimating it would need hand checks of non-events (for example, radar review of random loose-only collapses), which no source here quantifies for squalls.

## Limits: circularity, and the rule that the label is frozen before model output

### Takeaway
The main limit is circularity. A relabeling or confidence signal built from HRRR or radar fields that the model or a baseline uses rewards methods that see those fields. Model-driven relabeling (confident learning, self-training) breaks the "label fixed before model results" rule. Any improvement must be a dated, versioned v2 label built only on development winters and reported alongside v1. The holdout and live season stay on the frozen label.

### Cited Findings
- Each hail model scored best on the target it was trained on, and combining targets did not remove source-specific errors ([Flora et al. 2025](https://doi.org/10.1175/WAF-D-24-0051.1)). Choosing a label source effectively chooses a winner.
- Small test-label changes (5–6% more mislabeled examples) can reverse model rankings ([Northcutt et al. 2021](https://arxiv.org/abs/2103.14749)).
- Confident-learning flags are confirmed only about half the time ([Northcutt et al. 2021](https://arxiv.org/abs/2103.14749)), so model-based flags need independent human checks.
- Project rules: the label is frozen at `final-df7aa4e7ceb3`; changes need a dated notebook entry and dual reporting; the holdout is never used for hand checks or tuning (`docs/label_freeze.md`; project `CLAUDE.md`).

### Inferences
- **Where circularity already exists in v1, ranked by likely size:**
  1. **HRRR lake rule → negatives.** Lake-effect onsets are scored as y = 0 while the model sees HRRR. Fix as a sensitivity analysis: mask them. Also report results for non-lake-zone stations separately.
  2. **Radar confirmation:** circular only if radar is a model input. Check the feature list. If radar is not an input, this is a strength, because the radar check is independent of the model's inputs.
  3. **Planned weak-supervision LF "SQW overlap":** circular with the NWS baseline. Remove it from any v2 LF set.
- **Model-in-the-loop relabeling is never allowed for the reported label.** Confident learning, pseudo-labeling and co-teaching all use model outputs. They are acceptable only to choose which development-winter events a human reviews. Any resulting v2 label must be frozen (hash plus notebook) before any v2 model is trained on it, and both versions reported.
- **An independent check is the gold standard.** The most valuable label-quality work that keeps the fair test clean is more human radar/webcam hand checks on development winters, stratified by fall time and lake zone. It tightens β, gives stratum weights for a v2, and does not touch the model.
- **What cannot be fixed:** squalls that radar overshoots and that lack ASOS signals are invisible to every label source here. The label measures "squall-like visibility collapses at ASOS sites with radar support", and the write-up should state that scope plainly.

### Gaps
- Whether SquallNet's model inputs include any radar-derived field was not checked in this session; this decides whether rule 6 is circular.
- No literature was found on pre-registration practice for meteorological ML labels specifically. The project's freeze-and-hash procedure appears stricter than published practice, but this is not sourced.
