# Freeze basis after G2 (2026-11-30)

AI-assisted (Claude), 2026-11-30, see `ai_log.md`. Follows `results/stage2_revision_protocol.md`, which was committed before this run (`b13541b`). The code was committed before the run too (`c142dac`). The protocol file is not edited after the fact; the holdout scorer checks its hash.

## Run

- Command: `freeze-basis --model-dir models/v1_20261130T105204`.
- Output: `models/v1r_20261201T002708/`, `results/tables/freeze_basis.json`.
- Network: model v1, copied byte for byte (sha256 `a41671a83e2f…6bba373b`). LightGBM copied unchanged.
- Calibration: Platt (fixed code) refitted on 2023–24 and 2024–25 pooled, 86 onsets at 60 min. The fit reproduced the weighted event rate.
- Never read: the 2025–26 holdout.

## Thresholds set on 2023–25 pooled

| Method | 60 min, (a) max CSI | 60 min, (b) bias 3 |
|---|---|---|
| Model | p ≥ 0.119 | p ≥ 0.034 |
| LightGBM | p ≥ 0.0027 | p ≥ 0.014 |
| SSP | ≥ 4.14 | ≥ 5.49 |
| HRRR VIS: grid / 10 km / 25 km | ≤ 4.10 / 0.81 / 1.12 mi | 0 mi (tightest possible) |

The 180-min thresholds are in the JSON.

**About HRRR at bias 3.** HRRR forecasts exactly 0 visibility for many station-hours. Its smallest possible alarm set is therefore already 8×, 42× and 176× the onset count at 60 min (grid, 10 km, 25 km), and the bias-3 point can't be reached. Its threshold falls back to its tightest alarm (visibility 0). This is a property of HRRR's output, not of the rule. Average precision groups tied scores, so the primary endpoint is not affected.

## Development average precision at 60 min (2023–25 pooled; development data, not a result)

| Model | LightGBM | SSP | HRRR VIS grid / 10 km / 25 km | Persistence | No skill |
|---|---|---|---|---|---|
| 0.040 | 0.0058 | 0.0055 | 0.00010 / 0.00015 / 0.00019 | 0.00008 | ≈ 0.00007 |

## Next

1. Freeze `models/v1r_20261201T002708` (`freeze --g2-report results/tables/freeze_basis.json`). Copy it to `models/frozen/`, record the hashes and tag the commit.
2. Dry-run the live pipeline for 3 days (G3). The GitHub repo and the Actions schedule need Connor's OK.
3. Score the holdout once, during the season (Stage 4). The confirmatory test is the primary endpoint in protocol section 4.
