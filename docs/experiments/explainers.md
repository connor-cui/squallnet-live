AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Plain-language explainers for the 2026-12-06 methods

This is teaching material, not text for your paper, board or interview answers. Each method gets a few sentences on what it does and why, then a question to answer in your own words. Judges give 25 of the 100 points for the interview, and they ask "why did you do it this way?" Read these, then check yourself against the code: each one names its file.

---

### 1. The leak in the round-3 regime columns (`features_xn.py`)
**What:** The "how stormy is the region right now" columns were averaged over the rows left *after* the label filter dropped some rows. Whether a row was dropped depended on information from up to about four hours later: the 1-minute data coverage, and whether the station was already in an event. So the inputs quietly carried a hint about the answer. The fix recomputes the averages over every station at the issue time, which is exactly what the live job sees.
**Why it matters:** a model can look better on development data than it will be live, without anyone noticing. The new test changes only the catalog and checks that the inputs don't move. The old columns fail that test.
**Say back:** Why does dropping rows *before* computing a regional average leak information, even though no future value appears in any single row?

### 2. Statistical power and the winner's curse (`devstats.py`)
**What:** With about 85 event days, the paired AP difference needs to be roughly 0.014–0.021 before a test can reliably detect it. When you try many recipes and keep the best one, its score is partly luck, so on new data it usually comes out lower. That's the winner's curse. Shrinkage estimates how much lower.
**Why it matters:** it tells you which claims the data can support. "No detectable difference, with this interval" is an honest result.
**Say back:** If you tried 22 recipes and the best beat v1 by 0.038, why shouldn't you plan your next test around a gain of 0.038?

### 3. Multiplicity: Holm and Benjamini–Hochberg (`devstats.ledger`)
**What:** each test has a 5% chance of a false "win". With 22 tests, a few false wins are likely. Holm controls the chance of *any* false win, and Benjamini–Hochberg controls the *share* of false wins among the claimed ones. The ledger applies both across every test the project has ever run, not just within one round.
**Say back:** Why does correcting within each round separately understate the problem?

### 4. Day-swap permutation test vs bootstrap (`devstats.day_swap_test`, `block_bootstrap_diff`)
**What:** The bootstrap resamples whole days to estimate how uncertain the AP difference is. The permutation test asks a different question: if the two models were interchangeable, how often would randomly swapping their forecasts day by day produce a difference this big? Both work in whole days, because squalls cluster on storm days. Rows from the same day aren't independent.
**Say back:** Why resample days instead of individual station-hours?

### 5. Physics-offset LightGBM (`hybrid.PhysicsOffsetGBM`)
**What:** The physics forecast is the starting point. LightGBM then learns only a correction from the trigger observations, and it never sees the four SSP ingredients. At these tiny probabilities, the correction works like multiplying the physics hazard by a factor. Two starting points are built: the published SSP formula, and your learned v1 hazard. The v1 offset has to be "cross-fitted": each training winter gets its offset from a v1 trained without that winter. Otherwise the offset would already know those answers and LightGBM would learn nothing honest.
**Say back:** What goes wrong if the v1 offset for a training row comes from a v1 trained on that same row?

### 6. Stacking and frailty (`hybrid.fit_stack`, `day_context`)
**What:** A stack combines two models' forecasts with a few weights, fitted on the validation winter only. Few weights means little room to overfit. The "frailty" features tell the stack how the day is going so far: the share of stations already reporting snow with low visibility in the last six hours, compared with how much snow HRRR expected. They only ever look at earlier issue times.
**Say back:** Why might "how the day is going" reduce the false alarms that bunch up on five storm days?

### 7. I-spline curves (`splinehazard.py`)
**What:** v1's ingredient curves are small neural nets that collapsed to 1–3 working units. An I-spline curve is a sum of fixed rising pieces, each with a non-negative weight. It must rise (or fall) by construction, and it can't collapse. The "SSP start" begins each curve at the log of its own factor in the published SSP formula. That works because log SSP is a *sum* of those factors, exactly the additive form your model uses.
**Say back:** Why does taking the log of the SSP turn a product of factors into something that fits an additive hazard model?

### 8. Travel-time arrivals and the Hawkes layer (`newfeatures.py`, `hawkes.py`)
**What:** If an upwind station started reporting heavy snow with low visibility 40 minutes ago, and the line moves with the 0–2 km wind, you can estimate when it arrives here. The arrival counts per forecast window (0–30, 30–60, 60–120, 120–180 min) give the model lead-time-specific information. The Hawkes layer states the same idea as three numbers: how much an arrival raises the hazard (α), how fast lines move compared with the wind (s), and how fuzzy the timing is (σ).
**Why it's a good test:** if α comes out clearly above zero and s near 1, the physical story holds. If not, it fails in a way you can see.
**Say back:** Why use METAR reports as the upstream sources instead of the catalog's onset times?

### 9. Station-network lift (`newfeatures.lift`)
**What:** The SSP leaves out lift, the push that makes air rise. Three proxies from data already on disk stand in for it:
- pressure rising upwind faster than here;
- surface winds converging (from a flat-plane fit to neighbours' winds);
- frontogenesis, meaning winds squeezing the 850 hPa temperature contrast tighter.
**Say back:** Why would converging surface winds make a squall more likely?

### 10. Lagged HRRR members (`newfeatures.lagged`)
**What:** Older HRRR runs that forecast the same future time act like a small ensemble. Their mean and spread show how confident HRRR is for each window. The newest usable run's 4-hour forecast is deliberately skipped, because nobody measured whether it's posted by the issue time.
**Say back:** Why could skill not improve from 60 to 180 minutes when every window used the same HRRR snapshot?

### 11. Synthetic truth (`synthtruth.py`)
**What:** You plant a hazard you know (the SSP factors plus fixed trigger effects) on your real input data, generate fake outcomes from it, and see whether each model recovers the planted curves. With 3–10× more fake positives, a model that recovers the curves but couldn't at 1× is held back by too little data. A model that never recovers them is held back by its design.
**Say back:** Why plant the hazard on the real inputs instead of on random numbers?

### 12. Region transfer (`transfer.py`)
**What:** Train on three regions, test on the fourth, and compare with training on all four. The drop is the transfer gap. If physics structure really generalises, the physics model's gap should be smaller than LightGBM's. "Station z" inputs measure each ingredient against its own station's normal, a simple way to make inputs climate-neutral.
**Say back:** Why is a smaller transfer gap evidence for "physics inside the model" even if the physics model's AP isn't higher?

### 13. Relative economic value and the label-noise ceiling (`devdiag.py`)
**What:** Economic value asks: for a user who pays C to protect against a loss L, how much of the benefit of a perfect forecast does this forecast deliver, across all cost/loss ratios? The label-noise ceiling asks: if your labels are only 62–84% right and miss some squalls, what AP could even a perfect model reach?
**Say back:** If the ceiling were around 0.5 and your model scores 0.04, is the label the main reason for the low score? (Look at `ceiling_table` before you answer.)
