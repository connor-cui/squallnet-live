# SquallNet-Live

A physics-structured model that forecasts, 0 to 3 hours ahead, when a snow squall will suddenly collapse visibility
at ASOS airport weather stations. By Connor Cui. ISEF 2027 project (Earth & Environmental Sciences).

Snow squalls are short, intense bursts of snow and wind that can turn a clear highway into a whiteout within minutes,
and they cause sudden pileups because drivers can't see them coming. A warning up to three hours ahead gives drivers,
road crews and forecasters time to slow down, close roads or send alerts.

## Highlights

- **A working live forecast system.** Forecasts for 14 states run on GitHub Actions every hour through the 2026-27
  winter, with no server to maintain.
- **Built from scratch at scale.** Five winters of 1-minute visibility data, a catalogue of 365 squall events and
  27,456 HRRR weather-model files (about 750 GB) processed through Google Colab.
- **Benchmarked against the operational tools:** HRRR visibility, NOAA LAMP, the NWS Snow Squall Parameter and real NWS
  warnings.
- **Held to strict, written gates.** Each stage has pass criteria set before the check, and the results are reported
  whether they pass or fail.

## What it does

- **Region (model v1):** the Great Lakes and the Northeast, 14 states from Illinois to Maine.
- **Target:** a sharp drop in visibility measured by 1-minute ASOS data, labelled with a rule fixed before any model
  results were seen.
- **Inputs:** station observations, HRRR weather-model fields and lake surface temperatures for lake-effect snow.
- **Live:** forecasts are issued every hour at HH:20 through the 2026-27 winter, run by GitHub Actions.

## How it is tested

SquallNet has to beat the tools National Weather Service forecasters already use: HRRR visibility, NOAA LAMP
guidance, the NWS Snow Squall Parameter and the Snow Squall Warnings that actually went out. The 2025-26 winter is
held out and scored once, and the live 2026-27 season is the main test. Each stage has a gate with criteria written
down before the check (`docs/stages.md`).

## Where it stands

- **Label check (Gate G1) fell short.** In a blind hand check, 33 of the first 50 detected events were true squalls;
  the gate needed 40 (`results/g1_report.md`). A radar-confirmed label was added in response.
- **Skill check (Gate G2) failed on both attempts.** On the second, final attempt the 60-minute critical success index
  was 0.013, with no paired interval above zero (`results/g2_attempt2_review.md`).
- **The live model is frozen anyway,** under a revision protocol committed before the run
  (`results/stage2_revision_protocol.md`, `results/freeze_basis_review.md`), so the live season is a fair test of a
  fixed model.

- **Now pushing past the plateau with radar.** A development-only campaign (written down before any fit) added MRMS
  radar inputs. A radar-only model reached an average precision of 0.027 at 60 minutes, more than four times the
  Snow Squall Parameter's 0.006, while model v1 reached 0.038. A Hawkes self-exciting layer added only +0.002 and was
  not adopted. The live model stays frozen, and none of this touches the held-out winter.
- **A second-rater label audit is built,** with agreement measured by Gwet's AC1 and a recall estimate for missed squalls.

AI-written code and text are logged in `ai_log.md`; the lab notebook, `notebook.md`, is Connor's.

## Folder layout

| Path | What goes there |
|---|---|
| `START_PROMPT.md` | First message for a Claude Code build session |
| `CLAUDE.md` | Standing rules Claude Code loads every session |
| `docs/stages.md` | End result and the detailed stages with gates |
| `docs/plan.md` | Data sources, label definition, model, evaluation, live system, timeline, risks |
| `docs/research/` | Background audits the plan is based on (reference only) |
| `notebook.md` | Lab notebook, written by Connor |
| `ai_log.md` | Log of AI-written code and text, for ISEF Form 2A |
| `data/raw/asos_1min/` | 1-minute ASOS downloads (cached, not committed) |
| `data/raw/hrrr_points/` | HRRR values extracted at stations (not committed) |
| `data/raw/sqw/` | Historical NWS Snow Squall Warning archive |
| `data/raw/lamp/` | Historical LAMP guidance |
| `data/interim/` | Intermediate tables |
| `data/processed/` | `catalog.parquet`, `handcheck.csv`, the lake-sector table and model-ready features |
| `data/holdout_2025_26/` | Held-out winter: labeled with the frozen label, scored once |
| `models/` | Trained models; `models/frozen/` holds the frozen live model |
| `src/squallnet/` | Python package: download, label, features, model, scoring |
| `notebooks/` | Colab notebooks (HRRR extraction, training) |
| `live/` | Live pipeline code; the forecast log and live LAMP/warning archives go on a data branch or in releases |
| `results/figures/`, `results/tables/` | Figures and result tables |
| `tests/` | Tests on small made-up inputs |

All project files live on the D: drive, in `D:\Connor's_Drive\squallnet-live`. Virtual environment: `D:\claude\venvs\squallnet` (Python 3.12).

Rebuild the venv (PowerShell; never run `pip install --upgrade pip` inside it):

```powershell
$env:TEMP = "D:\claude\scratch"; $env:TMP = "D:\claude\scratch"
py -3.12 -m venv D:\claude\venvs\squallnet
D:\claude\venvs\squallnet\Scripts\python.exe -m pip install --cache-dir D:\claude\cache\pip -r requirements.txt
```

## Stage 1 commands (Connor runs these, after Gate G0)

From the project folder, in PowerShell:

```powershell
$env:PYTHONPATH = "src"; $py = "D:\claude\venvs\squallnet\Scripts\python.exe"
& $py -m squallnet.cli stations                                   # -> data/processed/stations_v1.csv
& $py -m squallnet.cli download --winters 2020 2021 2022 2023 2024 # throttled, cached, resumable
& $py -m squallnet.cli vis-calibrate --fit ERI:2022-01 IPT:2022-03 BFD:2021-12 APN:2022-02 ART:2021-02   # the fit used
& $py -m squallnet.cli sectors --lakes data/raw/lakes/ne_10m_lakes.geojson --fetch-km 100   # frozen table: 100 km
& $py -m squallnet.cli catalog                                     # -> data/processed/catalog.parquet
& $py -m squallnet.cli radar-label                                 # radar-confirmed label (IEM composite crops, throttled)
& $py -m squallnet.cli handcheck-blind --seed <seed>               # rounds used seeds 20261126-20261129 (results/g1_report.md)
& $py -m squallnet.cli handcheck-panels                            # then handcheck-results --round <n>
& $py -m squallnet.cli g1-report                                   # Gate G1 evidence
```

Order matters: `download` → `vis-calibrate` → `sectors` → `catalog` → `radar-label`. The lake outlines are Natural Earth 10m lakes (`ne_10m_lakes.geojson`, downloaded 2026-11-25, SHA-256 `2d036f53dedec578001c5c30c2959ee7d4eebc1306900fa4367c49929ec8f2d9`); the `sectors` command above reproduces the frozen `lake_sectors.csv` byte for byte, and `tests/test_label_identity.py` checks that the code still produces the frozen label identity. Run the tests with `& $py -m pytest tests -q`.

## Stage 2 commands (Connor runs these, after Gate G1)

```powershell
& $py -m squallnet.cli lake-tasks                                     # HRRR needed at provisional lake-effect onsets (+ lake points)
& $py -m squallnet.cli hrrr-extract --tasks lake_hrrr_tasks.csv --workers 2   # small (4 fields per file): runs fine locally
& $py -m squallnet.cli lake-temps-hrrr                                # lake surface temperature per cycle (GLSEA unreachable)
& $py -m squallnet.cli lake-final --lake-temps data/processed/lake_temps_hrrr.csv   # -> catalog_final.parquet; FREEZE the label here
& $py -m squallnet.cli sample-days --seed <your seed>                 # event days (final label) + 40 other days per winter
& $py -m squallnet.cli hrrr-tasks                                     # -> data/processed/hrrr_tasks.csv
& $py -m squallnet.cli colab-bundle                                   # -> data/interim/colab/squallnet_colab.zip
# ...upload the zip to My Drive, run notebooks/hrrr_extract.ipynb on Colab (Run all; again until "left: 0"),
#    then download My Drive/squallnet_hrrr_out_v2/ ...   (colab-bundle refuses uncommitted code: commit first)
& $py -m squallnet.cli hrrr-import --zips <downloaded squallnet_hrrr_out_v2 folder>
& $py -m squallnet.cli metar-download --winters 2020 2021 2022 2023 2024
& $py -m squallnet.cli sqw-download --winters 2020 2021 2022 2023 2024   # Snow Squall Warning polygons (IEM)
& $py -m squallnet.cli provenance                                     # size + SHA-256 of every raw file -> data/provenance/
& $py -m squallnet.cli build-features --winter 2020                   # repeat for 2021 2022 2023 2024
& $py -m squallnet.cli train --seed 0                                 # -> models/v1_<time>/
& $py -m pytest tests/test_features.py -q                             # the leakage test (part of G2)
& $py -m squallnet.cli g2-report --model-dir models/v1_<time> --attempt 1
```

The lake surface temperature comes from HRRR's own `TMP:surface` at points inside each lake, because GLERL's GLSEA server refused connections (2026-11-27; `results/stage2_lake_final.md`). If GLSEA becomes reachable, `lake-temps --files <.dat files> --out data/processed/lake_temps.csv --product GLSEA3` makes a daily table (`date, lake, temp_c`) that `lake-final` also accepts, for a comparison.

Timing: forecasts are issued at **HH:20** and use the HRRR cycle from the previous hour (75-minute availability margin, from the audit's measured posting times). The 2020–21 day sample starts on 2020-12-03, the first full day of HRRR v4. IEM has no 1-minute visibility for November–December 2020, so the first catalogued onset is 2021-01-01.

**HRRR extraction cost.** Each hourly issue needs 4 forecast hours, so 96 files per day at about 27 MB of selected fields each. The day sample (84 event days, 4 pre-onset days and 198 random days; `docs/label_freeze.md`) is 27,456 files, about 750 GB fetched, including the neighbourhood fields (no extra download: they are computed from the same fields). On this laptop that is about a day of downloading (measured 3 files in 12 s); on Colab it should be a few hours over 1–3 sessions (Colab throughput UNVERIFIED). The results are the same either way: Colab runs the same `hrrr-extract` command.

## Stage 3 commands (Connor runs these, after Gate G2)

1. **Freeze:** copy the model folder that passed G2 to `models/frozen/`, then:
   ```powershell
   & $py -m squallnet.cli freeze --model-dir models/frozen --g2-report results/tables/g2_attempt1.json
   ```
   It refuses a model that isn't the one in the G2 report and won't freeze twice. Write the hashes in `notebook.md`, commit, and tag: `git tag -a model-v1-frozen -m "frozen live model"`.
2. **GitHub:** create the repository, push, then set up:
   - the repository variable `FREEZE_REF` (the tag, or the dry-run commit before the freeze);
   - optionally a secret `SQUALLNET_UA` with contact details for api.weather.gov;
   - a branch rule on `live-data` that blocks force-push and deletion.

   Enable `.github/workflows/live.yml`. It runs at :20/:35/:50, forecasts only the current HH:20 issue, never backfills, and refuses any model that differs from `freeze_record.json`.
3. **Laptop fallback:** register the scheduled task described at the top of `live/laptop_fallback.ps1`. Run the script once by hand first and check `live/log_laptop/fallback.txt`. It was not tested on this laptop.
4. **Dry run (G3):** run 3 days, fetch the `live-data` branch, then:
   ```powershell
   & $py -m squallnet.cli uptime --start 2026-12-10 --end 2026-12-13 --log-dir <live-data>/live/log live/log_laptop --model-sha <hash>
   ```
   Also compare `written_utc` with the live-data commit times.

## Stage 4 commands (Connor runs these during the season)

Weekly, about 5 days behind (the IEM 1-minute data lags):
```powershell
& $py -m squallnet.cli download --winters 2026                                  # new 1-minute data
& $py -m squallnet.cli catalog --live                                           # -> catalog_live.parquet (frozen label)
& $py -m squallnet.cli radar-label --live
& $py -m squallnet.cli lake-final --live --hrrr-archive <live-data>/live/archive/hrrr --lake-temps <lake_temps.csv>
& $py -m squallnet.cli live-score --start 2026-12-15 --end <date> --model-dir models/frozen --log-dir <live-data>/live/log live/log_laptop `
    --catalog data/processed/catalog_live_final.parquet --coverage data/processed/onemin_coverage_live.parquet `
    --g2-report results/tables/freeze_basis.json --lamp-dir <live-data>/live/archive/lamp
```
Once, for the held-out 2025–26 winter: run `download --winters 2025`, `metar-download --winters 2025`, then `catalog --holdout`, `radar-label --holdout`, `lake-tasks --holdout`, the Colab notebook with `HOLDOUT = True`, `lake-final --holdout`, `sample-days --holdout --seed <seed>`, `hrrr-tasks --holdout`, the notebook again, and `build-features --holdout`. Finally `holdout-score --model-dir models/frozen --g2-report results/tables/freeze_basis.json --warnings <sbw_2025.geojson>` (`--warnings` is required since 2026-12-06; rehearse first on 2024 with `--rehearse-winter 2024`, see `docs/isef/reproduction_runs.md` run 10) (G2 failed, so the code accepts only the freeze basis of `results/stage2_revision_protocol.md`). It runs once and refuses a second time. Don't open the holdout files before that.

For the holdout's NWS comparison, give `holdout-score` the IEM warning archive for 2025–26 (`--warnings <sbw.geojson>`). That way everything is computed in its one run.

Live-season NWS comparison after the season, using the IEM warning archive, not hourly snapshots:
```powershell
& $py -m squallnet.cli warnings-compare --start 2026-12-15 --end 2027-04-01 --log-dir <live-data>/live/log `
    --catalog data/processed/catalog_live_final.parquet --coverage data/processed/onemin_coverage_live.parquet `
    --warnings <sbw_2026_27.geojson>
```

Retrospective analyses: `ablations --model-dir models/frozen` (each learned part removed, 3 seeds, compared on 2024–25; heavy, so Colab is a better place) and `curves --model-dir models/frozen` (`results/figures/ingredient_*.png`; you write the interpretation).

Decisions still open before the season:
- `LIVE_LAMP_CATEGORY` in `season.py` (LAMP "yes" = visibility category ≤ 2).
- Hourly LAMP: the live run archives the hourly NOMADS bulletin (newest HH:30 run that is out by HH:20). If NOMADS fails it falls back to IEM's 6-hourly runs, and each row records its `source`. Check the first real archive file once (the parser follows MDL's LAMP card v2.7.0), and check how soon after HH:30 the bulletin actually posts (assumed 30 min, UNVERIFIED).
- GitHub may switch the schedule off after 60 days without activity on main. `keepalive.yml` re-enables it weekly, but commit each weekly score and notebook entry to main too.
- The live code is frozen with the model (its hash is in `freeze_record.json`). A mid-season bug fix therefore means a new, separately scored version, not a silent change.

Before going public, decide whether `CLAUDE.md`, `notebook.md` and `ai_log.md` (your name, school details) belong in a public repository. Every weekly snapshot (a GitHub release or Zenodo) gives the log an outside timestamp.

## Checks before real data

- `& $py -m pytest tests -q` runs the unit tests (about 1 minute).
- `$env:REHEARSAL = "1"; & $py -m pytest tests/test_rehearsal.py -q` runs the dress rehearsal (about 8 minutes). It goes through every command above in order, on a complete made-up project in a temp folder.
- Expected run times on this laptop, from synthetic benchmarks:
  - labeling: about 1.5 s per station-winter;
  - feature building: about 19 minutes per winter for 80 stations and 90 sampled days;
  - HRRR ingredients: about 1 minute per winter.

`requirements.in` lists the top-level packages; `requirements.txt` is the exact `pip freeze`. `tests/test_env.py` checks the environment.

---

**Correction, 2026-12-06 (AI-assisted, Claude; appended, the text above is unchanged).** The headings "Connor runs these" describe the plan. In fact, Claude ran the Stage 1–3 commands from 2026-11-25 to 2026-12-06, while ISEF was set aside (`docs/isef/provenance.md`). From 2026-12-06, Connor runs them again, under the restored authorship rules (`CLAUDE.md`).
