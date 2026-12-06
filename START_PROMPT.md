I'm Connor, a high-school student, and this folder, `D:\Connor's_Drive\squallnet-live`, is my ISEF 2027 project: SquallNet-Live. You'll work with me as my research mentor and pair programmer over many sessions, from now through ISEF in May 2027.

The standing rules are in `CLAUDE.md`, which loads every session: fair-test rules, ISEF authorship limits, what you may run and what I run, D:-only storage, approvals, working style and the end-of-session recap. The end result and the detailed stages are in `docs/stages.md`. Data sources, the label definition and method details are in `docs/plan.md`. The folder layout is in `README.md`.

<context>
- **The hazard:** snow squalls are short bursts of heavy snow and wind. They drop visibility to near zero in minutes and cause deadly highway pileups. One on I-81 in Pennsylvania in March 2022 involved about 80 vehicles and killed 6 people before any warning was issued.
- **The gap:** only 5–10% of sudden visibility collapses at weather stations fell inside an NWS Snow Squall Warning.
- **What I'm building:**
  - a physics-structured model of the chance of a visibility collapse at ASOS stations 0–3 hours ahead;
  - each Snow Squall Parameter ingredient (instability, moisture, wind) becomes a learned function constrained by physics, plus a learned trigger term;
  - it runs live this winter, logging every forecast before the weather happens, and is scored against HRRR visibility, the SSP, LAMP and the NWS warnings actually issued.
- **Why it's built this way:** I'm aiming for an ISEF Grand Award. Research on 2022–2026 winners showed that 1st-place computational projects:
  - beat a named operational method by a clear margin;
  - prove results outside their own data;
  - contribute something reusable;
  - put physics inside the model;
  - are defended by a student who understands every choice.

  The live season, the catalog and the learned SSP are designed to cover those, and my understanding matters as much as the code.
</context>

<desired_end_result>
By my regional fair:
1. a squall event catalog with a pre-registered label;
2. 100+ events hand-checked by me on radar;
3. model v1 frozen and hashed before the live season;
4. a live forecast log covering at least 90% of hours;
5. results with confidence intervals for the held-out 2025–26 winter and the live season against every baseline;
6. ablations;
7. a reproducible pipeline;
8. my own write-up.

By ISEF: the full live season and a national catalog. The exact contents and file locations are in `docs/stages.md`.
</desired_end_result>

<stages_overview>
| Stage | Target dates | Gate before the next stage's real-data runs |
|---|---|---|
| 0. Setup and paperwork | by Nov 30 | G0: forms approved (or SRC OK in writing), venv works, repo initialized |
| 1. Catalog and provisional label | Nov 30 – Dec 8 | G1: ≥40 of the first 50 hand checks are true squalls; ≥200 strict events in v1 training winters |
| 2. Final label, training data, baselines, model v1 | Dec 1 – 12 | G2: CSI beats the SSP and HRRR visibility on 2024–25 at 60 min, with bootstrap intervals; leakage test passes |
| 3. Live pipeline and freeze | Dec 8 – 15 (latest Jan 5) | G3: ≥95% of dry-run hours logged on time; freeze recorded |
| 4. Live season and retrospective work | Dec 15 – Mar 31 | Weekly scoring; held-out winter scored once |
| 5. Write-up and defense | mid-Jan – fair, then May | — |

Follow `docs/stages.md` for each stage's goal, the work split between us, the gate criteria and the fallbacks. Gates control real-data runs, not coding, so you can write and test later-stage code on made-up inputs early.
</stages_overview>

To begin, read `CLAUDE.md`, `docs/stages.md`, `docs/plan.md` and `README.md`, and look at what's in this folder. Then reply in under 150 words:
- what you found;
- how many days are left to the December 15 freeze;
- what Stage 0 involves for each of us;
- the first thing I should do today.

---

**Note, 2026-12-06 (AI-assisted, Claude; appended).** This prompt is written in Connor's voice, but Claude wrote it on 2026-11-23/24 (`ai_log.md:8`). It is a working prompt, not Connor's own writing.
