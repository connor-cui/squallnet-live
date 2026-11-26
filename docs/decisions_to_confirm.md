# Decisions to confirm (checklist)

Compiled 2026-11-25 by Claude from the code (AI-assisted, see `ai_log.md`). This is a list of choices the code currently makes, with where each lives. **The decisions and their reasons are yours.** Record each one, dated, in `notebook.md`, then change the value in the code if you decide differently. Settle the label choices during the Stage 1 hand checks, before you freeze the label.

## Label (`src/squallnet/label.py`, `LabelParams`)

Changing any of these changes `label_version`.

| Choice | Current value | What it controls |
|---|---|---|
| `hi_persist_min`, `hi_persist_count` | 10 of the 15 min before the drop at ≥ 3 mi | "Clear before" must last, not be a one-minute spike |
| `max_gap_min` | 5 min | Longest missing-data run allowed during the drop |
| `snow_at_onset_window_min` | ±10 min | How close to onset snow must be reported |
| `no_prior_snow_min` | 60 min before the top of the fall | The "sudden onset" rule |
| Unknown precip codes (P, P?, ?0–?3) | Not snow; recorded as `prior_unknown_precip` | Whether these codes block an onset (`asos1min.py`) |
| `signal_before_min`, `signal_after_min` | 30 / 30 min | Window for the 2-of-3 signals |
| `gust_baseline_start_min`, `gust_baseline_end_min` | Median over onset−75 to onset−15 | Gust-rise baseline |
| `recover_persist_min` | 5 consecutive minutes ≥ 2 mi | What counts as recovery |
| `synoptic_end_persist_min` | 5 consecutive minutes > 1 mi | When a low-visibility spell ends |
| `lake_window_min`, `lake_min_fraction` | Half the minutes in onset to onset+30 in the lake sector | Provisional lake-effect rule |
| `decluster_min` | 180 min | One event per station per 3 h |
| `min_coverage` | 80% | Data completeness needed around an event |
| Lake fetch (`sectors --fetch-km`) | 50 km | How far upwind a lake counts |
| `LAKE_850_DT_C` (`lakefinal.py`) | 13 °C | Final lake-effect rule (in the plan) |

## Data inputs

| Choice | Current value | Where |
|---|---|---|
| Station for the visibility calibration | You pick: one station-month in a training winter | `vis-calibrate --station --month` |
| Lake outlines | You download (e.g. Natural Earth 10m lakes); record source and date | `sectors --lakes` |
| Lake temperature product | One GLSEA product for every winter (GLSEA3 suggested by the docs) | `lake-temps --product` |
| Hand-check queue size and seed | 150 events, your seed | `handcheck --n --seed` |
| Non-event days per winter | 40 | `sample-days --n-nonevent` |
| HRRR forecast hours | f01–f04 | `hrrr.FORECAST_HOURS` |

## Model and evaluation

| Choice | Current value | Where |
|---|---|---|
| Rare-event weight | 20 | `ModelConfig.pos_weight` |
| Network sizes | 8 hidden units per ingredient, 16 for the trigger | `ModelConfig` |
| Ingredient directions | Instability up, RH up, wind up, 2 m wet-bulb down | `model.DIRECTION` |
| Upwind neighbors | Within 250 km and ±45° of the 0–2 km wind | `features.upstream_features` |
| G2 horizon and threshold rule | 60 min; max-CSI threshold on 2023–24 | `pipeline.g2_report` (from stages.md) |
| LAMP "yes" rule | Visibility category ≤ 2 (< 1 mi) | `season.LIVE_LAMP_CATEGORY` |

## Live system

| Choice | Current value | Where |
|---|---|---|
| Issue time and HRRR margin | HH:20, 75 min | `hrrr.ISSUE_MINUTE`, `HRRR_LATENCY_MIN` |
| On-time limit | 30 min after issue | `live.ON_TIME_MIN` (G3 says 30) |
| LAMP bulletin latency | 30 min after HH:30 (UNVERIFIED) | `lamp.LAMP_LATENCY_MIN` |
| Repository public or private | Decide what's public (CLAUDE.md, notebook.md, ai_log.md) | Before creating the GitHub repo |

## Still UNVERIFIED (check once with real data after G0)

- `ptype` codes P, P?, ?0–?3 (not in NCEI docs).
- aviationweather.gov path: `/api/data/metar` vs `/api/site/metar`.
- When the hourly LAMP bulletin actually posts.
- Whether IEM mos.json accepts several stations in one request in practice.
- GLSEA3 coverage for 2020–2022 on ERDDAP.
- Whether `keepalive.yml` keeps the schedule alive, and whether data-branch pushes count as activity.
- The first real HRRR, METAR, 1-minute and LAMP files against the parsers (the dress rehearsal used made-up files).
