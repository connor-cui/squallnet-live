# Audit 2: SquallNet (independent re-audit, 2026-11-23)

Idea: physics-structured 0-3 h nowcast of snow-squall visibility collapse at ASOS stations. The Snow Squall Parameter (SSP) ingredients from HRRR become small learned functions, plus a learned frontal trigger. Inputs: HRRR, GOES, 1-/5-min ASOS. Baselines: HRRR SSP (Banacos 2014), HRRR VIS, NWS Snow Squall Warnings (SQW). Test: one held-out winter.

Working files: `C:\Users\cslha\AppData\Local\Temp\claude\cf5cb4020f7dddf7\edd8c31b-df86-420b-9e69-148b4fe3ecc1\scratchpad\audit2_squall` (data_asos, data_warn, data_hrrr, data_isef, data_oa, data_pdf, data_lamp, scripts; label counting in scripts/labels.py).

## Checking the earlier screening claims

- **Tillman (2026) MS thesis, UW-Madison AOS Journal vol. 48: TRUE, with a caveat.** I downloaded the PDF and read it. The title is "Assessing GOES-Derived Satellite Products Utility in Augmenting NEXRAD Radar Coverage During Snow Squall Events in Central Pennsylvania" (51 cases, 2018-22). Section 5.2, Future Work, item 3, calls for "a sophisticated machine learning model" whose output "would be a probabilistic model which could, from only satellite data, predict snow squall intensity (a 'nowcasting' tool). Such a tool has precedent; ProbSevere..." Caveat: the call is for a **satellite-only, squall-intensity** tool, and only after the physics is better understood. It does not ask for an HRRR-ingredient model of visibility. So it is a partial match to SquallNet.
- **"ProbSevere v3 lacks winter hazards": TRUE by enumeration.** The CIMSS v3 page lists four models: hail, wind, tornado, and any-severe. It has been operational since August 2025. The thesis does not say this itself; the claim comes from the CIMSS page.
- **Thesis claim that the 2022-03-28 I-81 squall was unwarned (6 dead, 80 vehicles): consistent with the IEM data.** CTP's first SQW that day was issued at 15:00 UTC (11:00 EDT). The crash was reported around 10:30 EDT.

## A. Novelty (searches run: ~20 web, OpenAlex, GitHub API, ISEF database form)

- Published literature has no ML snow-squall nowcast and no ML squall-visibility model. OpenAlex lists 18 forward citations of Banacos 2014: climatologies, crash studies, VR, OSSE work, and none is an ML nowcast. A title/abstract search for "snow squall" since 2018 found 27 works, none of them ML.
- **Unpublished competitors exist:**
  - Tillman and Kulie, AMS 2024 (NOAA Dunmore / Penn State): a planned AI/ML training database, a gridded visibility product, and a "probabilistic hazardous threat level."
  - GitHub nwsmatthewclay/BTV-SnowSquall (NWS Burlington, pushed 2026-11-24): planned radar + MRMS + RAP SNSQ "experimental snow-squall probability model." It is at phase 1 (data acquisition) for now.
  - GitHub sean838432/SquallCast: a multi-day AI outlook from GEFS with SQW labels. Different timescale.
- **Strong existing baseline: LAMP/GLMP.** MDL already makes hourly statistical station-level visibility guidance from obs + HRRR, plus 15-min high-impact-weather guidance. The IEM archive serves LAV with vis/cvs columns; I verified this for KIPT. So "ML visibility nowcast at ASOS" is not new. The squall-specific framing and the learned-SSP structure are the gap.
- A learned-ingredient composite has precedent (Togstad 2011, logistic regression on STP components; symbolic-DL tornado indicators at AMS 2024).
- ISEF 2014-2026: no snow-squall project. Closest: the 2025 EAEV project "Next-Hour Lake-Effect QPF ... With Deep Learning" (HRRR + MRMS GAN, beat HRRR), whose page lists no award.
- **Score: 6 (range 5-7), moderate confidence.** It would drop to 4-5 if the BTV or Penn State/NOAA project publishes first, or if judges see it as LAMP plus SSP features.

## B. Significance

- 2022-03-28, I-81 Schuylkill County: 6 dead, about 24 injured, 80 vehicles (PBS/AP; Tillman citing Medina 2022).
- 2016-02, I-78: 3 dead, dozens injured.
- PA study, Colbert AMS 2020: about 12 squall events per cold season, and squall days had 60% more 6+ vehicle pileups and 17% more crashes. Fatality rate per crash was not higher.
- Single events are severe, but annual deaths are tens nationally, not hundreds. The story is very easy for judges to follow (pileup video, "unwarned").
- **Score: 7.**

## C. ISEF fit

Placed EAEV weather/ML comparators:
- TorSight (2026, 3rd)
- TC intensity CNN (2022, 3rd)
- Hurricane RI CNN (2023, 4th)
- TC track (2024, 4th)
- Polar vortex (2022, 4th + AMS)
- Hurricane ML (2026, 4th)

Strengths: three operational baselines, interpretable structure, and a deadly hazard.

Risks:
- "ML beats HRRR" is now common; the 2025 lake-effect analog appears to have won no grand award.
- Unfair SQW comparison.
- Fuzzy label definition.
- Missing LAMP baseline.

**Score: 6.**

## D. Execution (downloads verified)

**Data sizes:**
- IEM 1-min ASOS KIPT 2022-03-28 (5 vars): 72 KB, 1440 rows. It holds the extinction coefficient `vis1_coeff`, not miles, so it needs conversion.
- 5-min HFMETAR: 288 rows/day.
- METAR + specials for 28 PA/NY/OH stations, Nov-Mar: about 6.5 MB per winter.
- IEM SQW CSV: 200-470 KB per winter. SBW GeoJSON (all phenomena): 9-12 MB.
- HRRR 2022-03-28 t14z f01: the idx was fetched. VIS byte range = 1.46 MB, a valid GRIB2 message (1799x1059 grid, packing template 5.3, so it needs eccodes/cfgrib/Herbie, which is not installed locally).
- Full HRRR files: sfc 153 MB, prs 409 MB. There is no native SNSQ field, so SSP must be computed from about 40 prs fields, roughly 60 MB/hour by byte range.

**Labels (28 stations)**, defined as a visibility drop from 3 mi or more to 0.5 mi or less within 60 min while snowing (SN), declustered at 3 h:

| | 2024-25 | 2025-26 |
|---|---|---|
| Collapse events | 284 on 67 days | 335 on 55 days |
| Transient (recovers within 2 h) | 215 | 245 |
| Events at 1/4 mi or less | 59 | 77 |

- Positives are about 0.9-1.0% of station-hours, and about 6% of snow-hours.
- Lake-shore stations dominate: ERI, BUF, JHW, ROC.

**SQW comparison:**
- CONUS SQWs per winter: 252/262/334/270/458 (2021-26), issued on 28-51 days.
- Only 5% (2024-25) and 10% (2025-26) of collapse events fell inside an active SQW polygon; median lead was 24-35 min.
- Within SQW polygons, the station visibility reached 0.5 mi or less only 45-48% of the time (1 mi or less: 63-64%).
- Beating SQW on POD is therefore trivial and misleading. The comparison has to be restricted to SQW-eligible events (non-lake, transient, sub-freezing) and made at matched FAR.

**Odds of beating each baseline:**
- HRRR VIS: about 85-90%.
- SSP: about 80%.
- LAMP (should be added): about 40-50%.
- Fair SQW comparison: about 50%.
- Physics-structured model beating an unconstrained GBM: about 25%. Frame this as the price paid for interpretability.

**Compute and timeline:**
- HRRR extraction is the bottleneck: 3-4 winters x about 70 snow days x 24 h x 60 MB, about 300-400 GB streamed. Extract station points and discard the rest. This takes 1-2 days of Colab time.
- The tabular point data fits in 5.8 GB of RAM.
- GOES should be dropped or kept only as an ablation.
- Timeline: 1-2 months is tight but doable with moderate coding if scoped to point/tabular work.

**Failure modes:** label ambiguity (squall vs. synoptic onset vs. lake-effect); too few true squall days (about 50/winter regionally); HRRR pipeline time; the SQW comparison being unfair; station sparsity (the crash sites have no ASOS).

**Fallback:** a learned-SSP vs. SSP vs. LAMP comparison on 2 winters with no GOES.

**Score: 6.**

## Verdict

The project is viable and the idea is good, but the novelty is moderate, not strong.

Go, if:
1. Labels are pre-registered (transient + non-lake + temperature drop/gust).
2. LAMP is added as a baseline.
3. SQW is compared only on eligible events at matched FAR.
4. The scope is cut to points/tabular data with GOES optional.
5. 2025-26 is the held-out winter.
