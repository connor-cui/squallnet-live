# ISEF Grand Award standards for a computational / earth-science forecasting project (Regeneron ISEF 2027)

Researched 2026-12-07 by Claude (AI research notes, advice only; nothing here is text for Connor to submit). Primary source: *International Rules for Pre-College Science Research: Guidelines for Science and Engineering Fairs 2026–2027* (the official rulebook PDF, text pulled with pypdf; cited below as "2026–27 Rules Book"): https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf. This is a fair's mirror of the Society's PDF. Its cover and every page footer read "2026–2027" and "societyforscience.org/ISEF". The Society's own HTML rules page gives the same rules: https://www.societyforscience.org/isef/international-rules/rules-for-all-projects/

## 1. Judging criteria, point weights and category fit

### Takeaway
Science projects are scored out of 100. Research Question is 10, Design & Methodology 15, Execution 20, Creativity & Potential Impact 20, and Presentation 35. Presentation splits into a 10-point poster and a 25-point interview, and the interview includes "degree of independence". The best category fit for SquallNet is Earth and Environmental Sciences, subcategory Atmospheric Science. There is no "Systems Software" category in 2026–27; the software category is now "Software Design". ML subject matter also appears as a subcategory of Robotics and Intelligent Machines.

### Cited Findings
- **Science criteria from the official page:**
  - Research Question (10 pts): clear, focused purpose; "identifies contribution to field of study"; testable by scientific methods.
  - Design and Methodology (15 pts): "well designed plan and data collection methods"; "variables and controls defined, appropriate and complete".
  - Execution: Data Collection, Analysis and Interpretation (20 pts): "systematic data collection and analysis", "reproducibility of results", "appropriate application of mathematical and statistical methods", "sufficient data collected to support interpretation and conclusions".
  - Creativity & Potential Impact (20 pts): significant creativity in one or more criteria; impact or potential impact in its field and/or technology, economy, environment or society.
  - Presentation (35 pts):
    - Poster (10): logical organization, "clarity of graphics and legends", "supporting documentation displayed".
    - Interview (25): "understanding of basic science relevant to project", "understanding interpretation and limitations of results and conclusions", "degree of independence in conducting project", "recognition of potential impact", "quality of ideas for further research".

  Source: [Society for Science – Grand Award Judging Criteria](https://www.societyforscience.org/isef/grand-award/criteria/)
- **Engineering projects** use parallel criteria:
  - Research Problem (10): need, criteria, constraints.
  - Design (15): alternatives explored, solution chosen, prototype.
  - Execution: Construction and Testing (20): prototype tested "in multiple conditions/trials".
  - Creativity (20) and Presentation (35) are the same as for science.

  Source: [Grand Award Judging Criteria](https://www.societyforscience.org/isef/grand-award/criteria/)
- The criteria page puts particular emphasis on creativity and on the interview. Judges should review the student's notebook and special forms. For home or school projects, judges determine whether the finalist received mentoring or professional guidance. — [Grand Award Judging Criteria](https://www.societyforscience.org/isef/grand-award/criteria/)
- For multi-year projects, the interview "should focus ONLY on the current year's work", using the abstract and Form 7. — [Grand Award Judging Criteria](https://www.societyforscience.org/isef/grand-award/criteria/)
- The criteria page does not state a competition year. I found no 2027-specific criteria document, so this is the current published version and is likely unchanged for 2027 (UNVERIFIED for 2027). Some state fairs, such as Georgia (GSEF), publish different weights, so regional fair weights may differ. — [search result listing GSEF criteria PDFs](https://georgiacenter.uga.edu/sites/default/files/gsef-2025-judging-criteria.pdf) (not opened)
- **The 2026–27 category list** has 22 categories, including:
  - **Earth and Environmental Sciences (EAEV):** Atmospheric Science, Climate Science, Environmental Effects on Ecosystems, Geosciences, Water Science, Other.
  - **Robotics and Intelligent Machines (ROBO):** Biomechanics, Cognitive Systems, Control Theory, **Machine Learning**, Robot Kinematics, Other.
  - **Software Design (SFTD):** Algorithms, Cybersecurity, Databases, Human/Machine Interface, Languages and Operating Systems, Mobile Apps, Online Learning, Other.
  - **Computational Biology and Bioinformatics (CBIO):** biology-only subcategories.

  No category is named "Systems Software". — [2026–27 Rules Book, pp. 27–29](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- The rules say categories exist "with the goal of better aligning judges and student projects". Affiliated fairs may use different category lists. Full definitions are at societyforscience.org/isef/categories-and-subcategories (page not fetched). — [2026–27 Rules Book, p. 27](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)

### Inferences
- EAEV / Atmospheric Science is the natural home for SquallNet. The research question (when and why squalls collapse visibility) and the comparisons (HRRR, SSP, LAMP, NWS warnings) are atmospheric-science questions. ROBO/Machine Learning would put the project in front of judges who reward ML novelty but may undervalue the meteorology and the live operational test. SFTD fits poorly because the product is a scientific forecast, not software. Expect EAEV judges, including any meteorologists, to probe:
  - boundary-layer physics and the SSP ingredients;
  - ASOS visibility-sensor behaviour;
  - why the label is physically meaningful.
- The rubric maps onto the project's rigor work:
  - Execution (20) rewards reproducibility, correct statistics and sufficient data. This is where the split discipline, baselines and the single holdout score matter.
  - The interview (25) explicitly scores limitations and independence. Connor's command of the method, and an honest account of which parts Claude did, therefore bear directly on the score, not only on eligibility.
- Creativity is judged "with emphasis on research outcomes" in older versions of the guidance (per search snippets). A physics-structured model only earns creativity points if it can be shown to matter in outcomes, for example by beating baselines or by giving interpretable ingredient curves.

### Gaps
- No 2027-dated criteria document was found; it is unknown whether the Society changes weights before May 2027.
- The category-definitions page was not fetched, and I found no official guidance on where ML-for-science projects should be entered. Society for Science generally asks students to enter the category of the science being advanced (UNVERIFIED; not found in a primary source this session).
- The regional (affiliated) fair's category list and rubric are unknown. Check `notebook.md` or the fair's site.

## 2. ISEF rules that matter for this project (2026–27 cycle)

### Takeaway
1. The 2026–27 rules let AI be used as a cited resource. They forbid generative AI for the research plan, abstract, poster and citations.
2. A new Form 2A, required for every project, asks for an AI disclosure plus a prompt log with prompts and responses.
3. A purely computational project on public data does not need SRC prior approval. It does need Forms 1, 1A, 1B and the research plan completed and signed before experimentation, and SRC review after experimentation and before competition.
4. "Experimentation" starts when data collection starts.
5. The rules contain no retroactive-approval mechanism.

### Cited Findings
**AI use**
- Eligibility #8 (new for 2026–27): AI "may be used as a project resource but must be cited and given proper acknowledgment. A student is expected to do independent work and all materials presented must be in the researcher's own words. A student may not use generative AI to write the research plan, abstract, poster or to create citations (it is known to hallucinate and falsify references)." — [2026–27 Rules Book, p. 3](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf); also listed as a key change in [Final Rule Modifications for 2026–27](https://sspcdn.blob.core.windows.net/files/Documents/SEP/ISEF/2027/Rules/FINAL-Rule-Modifications-for-2026-27.pdf)
- The integrity rules list inappropriate use of AI among grounds for a project to fail to qualify. — [Rules for All Projects (Society HTML page, 2026–27)](https://www.societyforscience.org/isef/international-rules/rules-for-all-projects/)
- **Form 2A (Student Support Disclosure)** is "a new form that is required for all projects. It can be filled out before or after experimentation by the finalist." — [Final Rule Modifications 2026–27](https://sspcdn.blob.core.windows.net/files/Documents/SEP/ISEF/2027/Rules/FINAL-Rule-Modifications-for-2026-27.pdf)
- Form 2A asks:
  - for each supporting adult (Adult Sponsor, Direct Supervisor, Qualified Scientist, others): relationship, expertise, contribution and duration of support;
  - a paid-support disclosure;
  - **AI Usage Disclosure:** "Did your project involve the use of Generative AI?" If yes, attach which generative AI was used and in what elements, and "provide the AI Prompt Log containing the prompts and responses from the Generative AI or AI Wrapper used". Remove personal identifying prompts. If you have no access to the log, "provide a summary of the prompts and responses".
  - The student attests they have "presented the full truth regarding all of the support received … and have not omitted pertinent information nor presented false information."

  Source: [2026–27 Rules Book, p. 34](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- The research plan's Acknowledgements section must "List all individuals that supported your project and the contributions that they made. If AI was used, document this support with a prompt log or an explanation of the elements of the project that involved AI support." — [2026–27 Rules Book, p. 32](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- **Generative AI Use Table** (Society for Science and the ISEF SRC, dated Oct 2025, "preliminary model"; affiliated fairs may be stricter):
  - AI summarising key points before you read an article: **Yes**, no citation needed.
  - AI summary reproduced without reading the source: **No**.
  - Chatbot to generate and develop ideas: **Yes**; may need citation; "Maintain a logbook of your prompts."
  - AI to "initially write the research plan, abstract, paper or poster": **No**. Guidance or refinement after the student finishes the document is allowed with explicit citation and a log.
  - AI to sharpen grammar and syntax only: **Yes**, no citation needed.
  - "Use AI to write initial code for your project": **Yes**, "only with explicit citation stating which portions of the code were AI generated and with a log of the prompts."
  - AI flowcharts and images: **Yes**, marked as AI-generated and cited.
  - AI adding points to the paper: **No**.
  - "Use AI to produce your conclusions, future steps, etc.": **No**.
  - AI to identify statistical tests or software tools: **Yes**, with a prompt log; "Interpretation of data must be done by the student researcher".
  - "**Use AI to collect data and write research plan.** Use AI to provide citations that back up your claims": **No, "Never acceptable"**.
  - AI starter bibliography: **No**.
  - AI fixing bibliography format: **Yes**, but "You must review and verify all citations as valid."

  Source: [Generative AI Use Table (PDF)](https://sspcdn.blob.core.windows.net/files/Documents/SEP/ISEF/2026/Rules/Generative-AI-Use-Table.pdf). The file sits in the "2026" rules folder and is linked from the current International Rules pages. I found no newer 2027 version.
- **Display rules:** AI-created graphics must be cited as AI-created, with the creation date and the AI used. AI-modified graphics must also cite the original. — [2026–27 Rules Book, Display & Safety section](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- **The abstract** is written by the student in the online Finalist Questionnaire, "must be written in your own words and will be run through a plagiarism checker". It must not describe work or procedures done by the mentor. Certification question 2 asks the student to confirm the abstract "describes only procedures performed by me/us, reflects my/our own independent research, and represents one year's work only." — [2026–27 Rules Book, p. 28](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)

**Pre-approval and timing**
- Prior IRB/SRC approval is required only for projects involving human participants, vertebrate animals, potentially hazardous biological agents and/or tissue: "Projects involving human participants, vertebrate animals, potentially hazardous biological agents and/or tissue must be reviewed and approved … prior to the start of experimentation." — [2026–27 Rules Book, Documentation and Approval #4](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- "ALL projects, including those at an RRI, must be reviewed and approved by the SRC after experimentation and before competition in an Affiliated Fair." — [2026–27 Rules Book, Affiliated Fair SRC section](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- The student and Adult Sponsor are responsible "to determine which forms are required and whether approval by a committee must be obtained prior to experimentation". Affiliated fairs "may have additional restrictions or requirements." — [2026–27 Rules Book, Requirements #3, #5](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- **Forms timing for every project, even with no prior approval:**
  - Checklist for Adult Sponsor (1): "must be completed by the adult sponsor BEFORE experimentation".
  - Student Checklist (1A): "must be completed by the student(s) BEFORE experimentation". It records "Does this project need SRC/IRB/IACUC or other pre-approval?", tentative start date, **"Actual Start Date"** and end date, and "Source of Data" (with a "publicly available" option).
  - Research Plan: "must be written BEFORE experimentation". Changes go in an addendum.
  - Approval Form (1B): signed by student and parent "BEFORE experimentation", with signature dates marked "(Must be prior to experimentation.)". The SRC signs section 2 only for projects needing prior approval. Section 3, "SRC Approval After Experimentation and Before Competition", is required for all projects.

  Source: [2026–27 Rules Book, pp. 30–33](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- Every project must have Forms 1, 1A, Research Plan/Project Addendum, 1B and 2A. — [2026–27 Rules Book, Documentation and Approval #5](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- A regional SRC annotation guide for the 2027 forms says Form 1C is not needed when "the project is to be a data analysis only AND the data is publicly available, then nothing else is needed". This is a secondary source: a Denver fair's annotations, not ISEF. — [Denver Science Fair – ISEF 2027 forms with guiding arrows](https://clas.ucdenver.edu/denversciencefair/sites/default/files/attached-files/isef_2027_forms_with_guiding_arrows_and_info.pdf)
- The FAQ defines the start date as when "you begin to collect data for your experiment". Literature review and study design come before that. — [ISEF Rules FAQ](https://www.societyforscience.org/isef/international-rules/faq/)
- **Research window:** a project may include no more than 12 months of continuous research and no research before January 2026. Judging covers work over "12 continuous months beginning no earlier than January 2026 and ending May 2027." — [2026–27 Rules Book, Eligibility #4 / Continuation #3](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- **Freeze after the affiliated fair:** "After competing in an Affiliated Fair, projects may not be changed or amended. The approved research plan must include any and all phases of the project to be conducted. Additional data may be collected using the same methodology that was previously approved for the affiliated fair." — [2026–27 Rules Book, Documentation and Approval #8](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- **No retroactive approval:** neither the rulebook nor the FAQ describes a retroactive-approval procedure. The FAQ and HTML rules page are silent on what happens when work began before forms or approval. — [Rules for All Projects](https://www.societyforscience.org/isef/international-rules/rules-for-all-projects/); [ISEF Rules FAQ](https://www.societyforscience.org/isef/international-rules/faq/)
- Rules questions go to the ISEF SRC at SRC@societyforscience.org. Pre-review is arranged through the affiliated fair (findafair.societyforscience.org). — [2026–27 Rules Book, p. 2](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)

**Research plan**
- **Required components:** Rationale; Research Question/Hypothesis(es)/Engineering Goal(s)/Expected Outcomes; List of Materials; Procedures (including "the source of data used" and which steps the student does versus supervising adults); Risk and Safety; Data Analysis; Bibliography. The research-plan instructions add Acknowledgements (with the AI prompt log). — [2026–27 Rules Book, Documentation and Approval #1 and p. 32](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- If a mentor is involved, the plan must "delineate what parts of the project are to be done by the student vs. those to be done by the mentor." — [2026–27 Rules Book, Documentation and Approval #3](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)

**Continuation projects**
- A continuation must be a "substantive expansion from prior work". Repeating the same methodology and question "even with an increased sample size" is unacceptable. It requires Form 7, displayed at the booth, plus the prior year's abstract and research plan. The board and abstract must reflect the current year only. — [2026–27 Rules Book, Continuation/Research Progression](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)

**Citations and fraud**
- Bibliography instruction: "Ensure that all references are properly listed and verified (The use of AI for citations is discouraged; it is known to hallucinate and produce false citations which becomes an ethical issue if you cite sources that are false or that you did not actually reference.)" — [2026–27 Rules Book, p. 32](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- Ethics statement: plagiarism, forgery, presenting others' work as one's own and fabrication of data may result in "disqualification … and forfeiture of any awards". — [2026–27 Rules Book, Ethics Statement](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- Jenna DeLuca, Society for Science's scientific integrity officer, disqualified projects at the 2025 and 2026 ISEF finals for citing nonexistent sources or wrong authors, which she attributes to chatbots. She would not give a number beyond "a decent amount". She advises checking each DOI and confirming title, authors, journal, volume and pages. In her own test, a chatbot asked only to *format* real references introduced errors. Article published May 4, 2026. — [Science News Explores, "Don't trust AI for help with citations, science-fair judges warn"](https://www.snexplores.org/article/dont-trust-ai-for-help-with-citations-science-fair-judges-warn)

### Inferences
- **The G0 rule in the project's CLAUDE.md is stricter than ISEF.** Under the International Rules, this project needs no SRC prior approval: no humans, animals, PHBA or tissue, and public data. The real ISEF requirements before experimentation are:
  - the Adult Sponsor checklist (1);
  - the Student Checklist (1A);
  - the Research Plan;
  - Form 1B signed by student and parent.

  The deviation (real-data work from 2026-11-25 and the live job from 2026-12-02 with no forms) is therefore most precisely a *forms-and-research-plan-before-experimentation* deviation, not a missing-SRC-approval one. Unless the regional fair has extra pre-approval rules, which needs checking, this is likely a less severe problem than "SRC approval skipped". It is still real: 1A asks for an honest Actual Start Date, and the plan must predate experimentation.
- **Forms must not be backdated.** The 1B student acknowledgment lists "forgery" among fraud practices, so the actual start date and signature dates must be truthful. Options a student realistically has (to be confirmed by the fair or ISEF SRC, not by me):
  1. Write and sign the plan and forms now. Set the Actual Start Date to a date *after* signing, and treat all pre-forms real-data runs as pilot / exploratory work that is excluded from reported results and re-run by Connor.
  2. Declare the true earlier start date and disclose the sequence. Ask the affiliated fair SRC, and if needed SRC@societyforscience.org, in writing whether that is acceptable.

  Option 1 aligns with the existing provenance plan, since Connor re-runs every reported number himself. It also keeps the "12 continuous months, no earlier than Jan 2026" window trivially satisfied.
- **"Use AI to collect data … Never acceptable" is the highest-risk rule for this project.** From 2026-11-25 to 2026-12-06, Claude ran most of the real-data work (per the project's provenance file). A judge or SRC reading the Form 2A prompt log could see AI-run downloads and labelling as "AI collected data". The cleanest mitigation within the rules: Connor personally re-runs every data-collection, labelling, training and scoring command from a clean state, with commands recorded. The AI-run outputs are then never used as project data. Disclose the earlier AI runs truthfully in 2A as superseded.
- **Form 2A wants prompts *and responses*.** Claude Code session transcripts (on C:) are the natural prompt log. They should be preserved now, before any cleanup, and reviewed for personal information before submission. A summary is allowed only if the log is unavailable.
- **AI-written code is explicitly allowed** if Connor states which portions are AI-generated and keeps the log. The existing `# AI-assisted (Claude)` comments plus `ai_log.md` already match the AI Use Table's condition.
- **Conclusions, interpretation, future work, abstract, plan, poster and citations must be Connor's.** The AI Use Table rows for "conclusions, future steps" and "provide citations" are "Never acceptable", which matches the project's authorship rules.
- **Abstract certification Q2** ("describes only procedures performed by me … my own independent research") combined with the interview's "degree of independence" means Connor must be able to perform and explain every step himself. Independence is scored as well as policed.
- **Freeze at the regional fair:** Documentation #8 means the model and method must be final by the regional fair. Live-season data after the fair is allowed only under the same approved methodology. The research plan should therefore already describe the live season and the single holdout scoring as planned phases. This is consistent with the project's freeze plan.
- **Not a continuation:** SquallNet started in 2026 with no prior-year competition entry, so Form 7 appears unnecessary. Earlier audit samples downloaded by Claude are not prior student research (inference; confirm with the fair).

### Gaps
- No official statement was found on what ISEF or affiliated SRCs do when forms or a research plan were completed *after* data collection began for a project needing no prior review. Treatment probably varies by fair. Ask the affiliated fair SRC in writing; Connor writes that email himself.
- It is UNVERIFIED whether "Use AI to collect data" in the AI Use Table was meant to cover an AI agent running data-download scripts, or only AI-generated or AI-fabricated data. The row is ambiguous. Ask the SRC.
- The regional fair's own AI policy (fairs "may adopt their own, more strict, policies") and pre-approval rules were not checked.
- The International Rules HTML page reportedly lists "inappropriate use of AI" as a fail-to-qualify ground (per a WebFetch summary). I did not see that exact phrase in the PDF text I grepped; the PDF uses Eligibility #8 plus the ethics statement.

## 3. What Grand Award and special-award judges look for in data-driven / ML projects

### Takeaway
The official rubric rewards:
- reproducibility, appropriate statistics and sufficient data (Execution);
- understanding of the basic science, of limitations and of independence (Interview).

I found no published ISEF judge guidance specific to ML baselines or validation. NOAA's special award targets understanding of "Earth's dynamic processes", and NOAA did not offer an award in 2026. I could not retrieve AMS ISEF award criteria.

### Cited Findings
- The interview lets judges evaluate "understanding of the project's basic science, interpretation and limitations of the results and conclusions". It also covers degree of independence and "quality of ideas for further research". — [Grand Award Judging Criteria](https://www.societyforscience.org/isef/grand-award/criteria/)
- NOAA special awards:
  - **Taking the Pulse of the Planet** ($1,500): research showing principles and technical innovations with strong potential to improve understanding of "Earth's dynamic processes".
  - **Science Communication** ($1,000).
  - **Judge's Awards:** "Self Starters", for self-driven projects with limited outside support, and "Community".
  - NOAA "did not offer a Special Award at the 2026 Regeneron ISEF". The page says nothing about 2027.

  Source: [NOAA – Special Award winners at Regeneron ISEF](https://www.noaa.gov/office-education/outreach-communication/international-science-and-engineering-fair/special-award-winners)
- AMS has historically given ISEF special awards to encourage "advances in the science of predicting and understanding weather". Its winners have tended to come from core earth and atmospheric sciences (older Society blog post). — [Society for Science – Predicting Weather and Tomorrow's Meteorologists](https://www.societyforscience.org/blog/predicting-weather-and-tomorrows-meteorologists/) (seen in search results; not fetched)
- Judge-advice pages from search results stress that:
  - the verbal interview outweighs the board;
  - roughly 12-minute interviews require preparation;
  - finalists should recognise their data's limitations.

  These are search-snippet level only. — [Science Buddies – From a Judge's Perspective](https://www.sciencebuddies.org/science-fair-projects/competitions/judge-tips-for-successful-scientific-interviews) (returned HTTP 403 when fetched; content UNVERIFIED)

### Inferences
- **Mapping rubric lines to ML rigor:**
  - "Variables and controls defined" means named baselines (persistence, climatology, SSP, HRRR, LAMP, GBM) plus ablations, for example with and without physics structure.
  - "Reproducibility" means fixed splits, recorded commands and seeds, and a hashed frozen model.
  - "Appropriate statistics" means proper-score and rare-event metrics with confidence intervals or significance tests.
  - "Sufficient data" means an event count large enough that differences between methods are not noise.

  These are inferences from the rubric wording, not quoted judge guidance.
- An atmospheric-science judging panel is likely to reward physical interpretability: showing the learned monotonic ingredient curves and checking them against known squall meteorology. A single accuracy number earns less. "Understanding of basic science" is literally a rubric line.
- NOAA's "Self Starters" award, and the rubric's independence line, reward limited outside support. Heavy AI assistance, even when properly disclosed, weakens both, so Connor's demonstrated command of the work is the counterweight.

### Gaps
- I found no AMS ISEF special-award criteria or recent AMS winner list. The AMS pages surfaced were generic award pages, and it is UNVERIFIED whether AMS still gives ISEF awards.
- I found no first-hand published guidance from ISEF judges on ML-specific expectations (baselines, leakage, held-out tests). Any such claims in the final report should be labelled as inference from the rubric.
- I did not search for AAAI's ISEF awards, which target AI projects ([AAAI-ISEF awards page](https://aaai.org/about-aaai/aaai-awards/aaai-isef-awards/), seen in search results, not fetched). They may matter if the project is entered or screened for AI awards.

## 4. Recent (2022–2026) top weather / climate / forecasting-ML projects

### Takeaway
Weather and forecasting-ML projects do win at ISEF. A 2026 EAEV Second Award went to a "physics-anchored" short-term hazard model, the closest structural analog to SquallNet. Several ML weather projects (tornado, hurricane, ensemble precipitation) appear in the 2026 awards list. Their award levels and methods could not be confirmed from abstracts in this session.

### Cited Findings
- **ISEF 2026, EAEV First Awards:** EAEV044 (prebiotic uracil stability in impact hydrothermal systems) and EAEV052 (animal-bone water filtration). Neither is a forecasting project. — [Regeneron ISEF 2026 Full Awards](https://www.societyforscience.org/press-release/regeneron-isef-2026-full-awards/)
- **ISEF 2026, EAEV Second Award:** EAEV067, Hao Lin (Mira Costa HS, CA), "Physics-Anchored Short-Term Earthquake Hazard Characterization…" (title truncated in source). Other Second Awards went to wildfire-smoke effects on wheat, AquaShift (a leading indicator for algal-toxin thresholds), and oil-spill crystallization. — [Regeneron ISEF 2026 Full Awards](https://www.societyforscience.org/press-release/regeneron-isef-2026-full-awards/)
- **Weather and environmental-prediction ML projects in the 2026 full awards list** (award level not captured by my fetch):
  - EAEV034 "TorSight": tornado prediction from pre-tornadic signatures.
  - EAEV025: ML hurricane forecasting.
  - EAEV047: ensemble precipitation prediction for Sub-Saharan Africa.
  - EAEV021 "AgriCast": ML crop-yield forecasts.
  - EAEV054 "CorAI" and EAEV024: ML coral-bleaching forecasts.

  Source: [Regeneron ISEF 2026 Full Awards](https://www.societyforscience.org/press-release/regeneron-isef-2026-full-awards/)
- **ISEF 2025:** Vedant Mittal (USVI) received an Air Force Research Laboratory special award for PHYS026, predicting clear-air turbulence with physics-informed neural networks. This is from a search summary of the 2025 special awards page and was not verified by fetch. — [Regeneron ISEF 2025 Special Awards](https://www.societyforscience.org/press-release/regeneron-isef-2025-special-awards-winners/) (UNVERIFIED detail)
- **NOAA "Taking the Pulse of the Planet" First Awards:**
  - 2022: Eliana Juarez, "Urban Ozone Forecasting and Policy Recommendations Through Photochemical Modeling and Machine Learning". This pairs a physical model with ML.
  - 2023: Sruti Peddi, "FloodCast: Real-Time Flood Mapping and Prediction in Southeast Asia Using Remote Sensing Data". This is real-time and operational.
  - 2024 Science Communication award: Nikita Agrawal, "A Novel Approach for Tropical Cyclone Track Forecast Across the Atlantic Basin".

  Source: [NOAA Special Award winners](https://www.noaa.gov/office-education/outreach-communication/international-science-and-engineering-fair/special-award-winners)

### Inferences
- **What recurs in rewarded forecasting projects (from titles only):**
  - coupling physics with ML ("photochemical modeling and machine learning", "physics-anchored", "physics-informed");
  - real-time or operational framing (FloodCast);
  - a concrete hazard with societal impact.

  SquallNet's physics-structured ingredients and live operational test fit this pattern, so the creativity and impact case should lean on them.
- ML weather-prediction entries are now common in EAEV: tornado, hurricane and precipitation all appeared in 2026. Novelty of "ML for weather" alone will not stand out. The differentiators available to SquallNet are:
  - a truly out-of-sample live season;
  - matched-false-alarm comparison with NWS warnings;
  - a released event catalog.

### Gaps
- I did not retrieve abstracts (abstracts.societyforscience.org) for EAEV067, EAEV034, EAEV025 or EAEV047, so how they demonstrated rigor (baselines, holdouts, verification metrics) is unknown. That is the most useful next lookup for the report writer if time allows.
- The 2026 award levels for the weather-ML projects and any 2026 AMS awards are not confirmed; the fetch was truncated.
- The 2022–2025 EAEV Grand Award weather-project list was not compiled.

## 5. How to disclose AI assistance and the process deviation

### Takeaway
The rules give three channels for disclosure:
- Form 2A: which AI was used, for what, and the full prompt log with responses;
- the research plan's Acknowledgements;
- citations on code and figures.

There is no published retroactive-approval mechanism. The safe path is full, truthful disclosure, no backdating, and a written question to the affiliated fair SRC, and if needed the ISEF SRC, about the early data runs. The student writes and sends that question himself.

### Cited Findings
- The 2A attestation requires "the full truth regarding all of the support received" with nothing omitted. AI disclosure includes the prompt log with prompts and responses, or a summary if the log is unavailable. — [2026–27 Rules Book, Form 2A, p. 34](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- AI-written code requires an explicit citation of which portions were AI-generated plus a prompt log. AI guidance on drafts the student already wrote requires explicit citation and a log. — [Generative AI Use Table](https://sspcdn.blob.core.windows.net/files/Documents/SEP/ISEF/2026/Rules/Generative-AI-Use-Table.pdf)
- Changes to the research plan go in an addendum. Changes after initial approval must be re-approved before data collection resumes, where approval applies. — [2026–27 Rules Book, Documentation and Approval #3, #7](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- All signed forms must be available for review by every fair SRC. That review "must occur after experimentation and before competition." — [2026–27 Rules Book, Documentation and Approval #13](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- Rules questions: SRC@societyforscience.org. Pre-review: through the affiliated fair. — [2026–27 Rules Book, p. 2](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)
- Fraud, including forgery and fabrication, results in failure to qualify and forfeiture of awards. — [2026–27 Rules Book, Form 1B and Ethics Statement](https://www.trine.edu/science-fair/ISEF%20Rules%202026-2027.pdf)

### Inferences
- **Practical disclosure checklist (advice; Connor writes all submitted text):**
  1. Preserve the complete Claude Code transcripts and `ai_log.md` now as the 2A prompt log.
  2. Keep the `# AI-assisted` code markers. In 2A, list which modules are AI-written.
  3. Say plainly in 2A that, during a dated window, an AI agent ran data downloads and analyses. State that those outputs were discarded and every reported number re-run by the student (if that is what happens). `docs/isef/provenance.md` is the internal evidence.
  4. Put the true Actual Start Date on 1A, or a post-signing start with earlier work labelled as excluded pilot work, as the SRC advises. Never backdate signatures.
  5. Ask the affiliated fair SRC in writing before the regional fair. Its answer then becomes documentation.
- Because judges score independence and SRCs read 2A, over-disclosure costs less than a judge discovering undisclosed AI work. Disqualifications so far have centred on fabricated citations and undisclosed or misrepresented work (inference from the DeLuca article and the ethics statement).
- The project's existing rules already match the Generative AI Use Table on code, plan, abstract, conclusions and citations. The gap is the data-collection row and the timing of the forms.

### Gaps
- I found no public examples of how SRCs have ruled on late-paperwork, public-data-only computational projects.
- It is unknown whether the regional fair requires pre-approval for all projects. Some fairs do; check the fair's rules.
- No official guidance was found on prompt-log format, for example whether agent tool-call transcripts count as "prompts and responses" or should be summarised.
