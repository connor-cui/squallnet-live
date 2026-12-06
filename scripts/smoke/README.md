AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Smoke checks on small slices of real development data

These run the 2026-12-06 code on one development day (2021-11-12) or on small random samples, to find bugs that only real formats expose. They print shapes, missing-value shares and pass/fail checks, never a skill number, and they save nothing. Under the project's rules this kind of slice run is allowed for Claude (`CLAUDE.md`, "What Claude may do itself"), and its output is not a result.

| Script | Checks | Found |
|---|---|---|
| `smoke_new_1206.py` | `newfeatures.build_rows` and `features_xn.grid_rows` on one day | The 120–180 min lagged-HRRR window was empty; a first fix (`f4c8f22`) only duplicated the 60–120 window, so the window was then dropped (second review, `docs/experiments/variants.md`); the grid rebuild matched all 4,612 kept rows |
| `smoke_models_1206.py` | stack from the real cache; short spline and SSP-offset LightGBM fits on samples | No problems |
| `smoke_hawkes_1206.py` | Hawkes fit and apply on one day with the cached v1 predictions | No problems |

Run from anywhere with the project venv (`D:\claude\venvs\squallnet\Scripts\python.exe scripts\smoke\<file>`).
