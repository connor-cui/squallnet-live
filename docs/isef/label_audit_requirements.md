AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Your blind label audit: the decisions your protocol must make

This lists the decisions and the facts behind each. **It contains no protocol text.** The protocol is research-plan content, so you write it and commit it yourself **before** you draw the sample. The draw record then shows the protocol came first.

## Before anything else: don't look at these

Until every one of your verdicts is in, don't open:
- Claude's verdicts and maps: `data/processed/handcheck_blind*.csv`, `data/processed/handcheck_blind_verdicts*.csv`, `data/processed/handcheck_queue*.csv`, `data/processed/handcheck_side_queue.csv`;
- `results/g1_report.md` (it gives Claude's reasons for each B-id);
- the earlier panel folders `results/handcheck_panels*/` (the same images a new draw would rebuild for overlapping events);
- the audit's hidden map `data/interim/label_audit/hidden_map.csv` and `radar_skipped.csv`.

If you have already seen some of these, write down which ones and when. Whether you have is unknown (`compliance_audit.md` item 12).

## Decisions your protocol must make

| # | Decision | Facts that bear on it |
|---|---|---|
| 1 | **Sample size, and why** | The frozen label has 237 strict events over the five development winters: train 134, calibrate 47, G2 56 (`99459a6` commit message). G1 rounds used 50 events with 40 needed (`src/squallnet/cli.py:723`; `docs/handcheck_criteria.md`). The critique asks for at least 50 events (`results/method_critique_2026-12-02.md:33`). Wilson 95% intervals for k = round(p·n) (computed with `handcheck.wilson`): n = 50, p = 0.75 → 0.63–0.86; n = 100 → 0.66–0.83; n = 150 → 0.67–0.81; at p = 0.6: n = 50 → 0.46–0.72, n = 100 → 0.50–0.69. Claude's estimates of precision so far: 0.62 (0.47–0.75) on the one fresh round (`results/g1_report.md:204`) and 0.74–0.84 overall (`results/g1_report.md:235`), all from Claude's verdicts. How long a panel takes you is unknown. Practising on catalog events could expose items that are later drawn, so any practice material is part of your protocol too |
| 2 | **Your own seed** | It goes on the draw command: `label-audit-draw --seed <your seed>`. Write it in `notebook.md`, dated, before you draw. All earlier seeds look like dates and were chosen by Claude: 20261126–29, 20261127, 20261202 (`provenance.md`, Decisions). The draw is refused a second time (`src/squallnet/labelaudit.py`, `write_draw`) |
| 3 | **Development winters only** | The tool samples 2020–21 to 2024–25 only and never 2025–26 (`src/squallnet/labelaudit.py`, `_dev`; `src/squallnet/config.py:43`). It refuses any catalog that isn't label `final-df7aa4e7ceb3` |
| 4 | **Non-events, so recall can be studied** | Two kinds are available. `--n-nonstrict`: catalogued visibility drops the label did not call strict (lake-effect, synoptic, warm, missing radar, other), which is where missed squalls would most likely be. `--n-random`: random station-times with at least 80% 1-minute coverage, at least 3 h from any catalogued drop at that station. The weighted event rate is about 6 in 100,000 station-hours (`ai_log.md:30`), so a purely random sample would almost never contain a squall. The lake rule moved 139 lake events out of the strict set (`results/stage2_lake_final.md:46-48`). Which kinds, how many, and what "recall" means for your estimate are your decisions |
| 5 | **Blinding** | Panels show only the C-id: no class, signal count or minimum visibility (`src/squallnet/panels.py:43-44`), and no NWS warning polygons (`src/squallnet/handcheck.py:35-38`). Events, non-strict drops and random times are shuffled together, so the id order says nothing. The id-to-event map is in the gitignored `data/interim/label_audit/`, and the committed draw record holds only its hash. Earlier rounds are **not** excluded, so some panels will match images Claude judged (the B-panels) |
| 6 | **A second radar source** | Not implemented. Panels use only the IEM N0Q national composite (`src/squallnet/handcheck.py:33-34`), the **same** composite the radar rule is computed from (`results/method_critique_2026-12-02.md:33`). Judging on the same image the rule used is circular. Whether to add another source (e.g. single-site NEXRAD) and how is your call; it would need new code |
| 7 | **What counts as a squall, and how "unsure" is treated** | Claude's criteria (`docs/handcheck_criteria.md`) are AI-written; your protocol needs your own. `label-audit-results` reports every share two ways: unsure left out, and unsure counted as "not a squall", each with a Wilson 95% interval (`src/squallnet/labelaudit.py`, `results`) |
| 8 | **How your results feed the reported numbers** | The critique's fix: report every absolute number as skill "against the rule-defined catalog", with your measured precision (`results/method_critique_2026-12-02.md:33`). The registered confirmatory analysis already includes the fast-fall subset (`results/stage2_revision_protocol.md:48`). Any new metric adjusted for label noise would be new analysis, which needs its own registration before the holdout is scored |
| 9 | **Comparing with Claude's verdicts** | After unblinding, `label-audit-results` reports how many of your items Claude also judged, the table of verdict pairs, percent agreement and Cohen's kappa. It reports these only after all your verdicts are in. Whether that comparison is part of your protocol, and how you'd read it, is yours to decide |
| 10 | **Radar-availability skips** | By default, items whose national composite is blank at any of the 5 panel times are skipped and logged, as in rounds 2–4. The skip depends only on radar, never on the label (`src/squallnet/handcheck.py`, `radar_available`). `--no-radar-check` turns it off. Your protocol says which |

## The commands (you run these; Claude doesn't generate the real queue)

PowerShell, from the project folder, after `$env:PYTHONPATH="src"; $py="D:\claude\venvs\squallnet\Scripts\python.exe"` (`README.md:45`):

1. Commit your protocol, and write your seed in `notebook.md`.
2. Draw the sample (once). With the radar check, allow about 13 s per item (5 frames, 2.5 s apart):
   ```powershell
   & $py -m squallnet.cli label-audit-draw --seed <your seed> --n-events <N> --n-nonstrict <M> --n-random <R>
   ```
3. Build the panels, which show only the C-ids, in `results/label_audit_panels/`:
   ```powershell
   & $py -m squallnet.cli label-audit-panels
   ```
4. Judge in order, one id at a time (the first verdict stands):
   ```powershell
   & $py -m squallnet.cli label-audit-verdict --id C001 --verdict squall --note "your note"
   ```
   Verdicts are `squall`, `not_squall` or `unsure`.
5. Only when every id has a verdict, unblind:
   ```powershell
   & $py -m squallnet.cli label-audit-results
   ```
   It writes `results/label_audit_results.json`.

The tool was tested only on made-up inputs (`tests/test_labelaudit.py`). No real draw has been made.
