AI-assisted (Claude), 2026-12-06, see `ai_log.md`.

# Implementation dossiers for the most promising SquallNet-Live methods, and how they combine

This is advice for Connor, not text for his paper, poster, research plan or Form 2A. Open, read and cite every source yourself before using it. No real-data script, training run or scoring was run for these notes. Only code on `main` and published sources were read. The sealed 2025–26 holdout, the raw 2025–26 station files, the `live-data` branch and the live logs were not opened, listed or counted. Every method below is a retrospective, exploratory experiment on development winters 2020–21 to 2024–25 (2024–25 is now development data), or on a fresh region. None replaces the frozen live model, and none touches the holdout. Methods 3, 4 and 8 change or reweight the label. Each needs a dated `notebook.md` entry written by Connor, plus results under both label versions.

**Weak-spot codes used throughout.**
- **W1:** low top precision (AP ≈ 0.04 at 60 min).
- **W2:** clustered false alarms (55% of false-alarm weight on 5 storm days).
- **W3:** no skill change from 60 to 180 min (one HRRR snapshot; Spearman 0.984 between the 60- and 180-min forecasts).
- **W4:** few positives (237 strict onsets).
- **W5:** monotone nets collapse to 1–3 effective units.
- **W6:** seed noise (~0.006 AP).

Repo facts are cited as repo-relative `path:line`.

**One lesson from round 1 applies to every method.** The minimum detectable ΔAP at 80% power is about 0.014–0.021 pooled over five winters (`docs/research/reports/SquallNet audit and literature review.md:75`). So every development test below names a *mechanism metric* that can fail even when AP is too noisy to read.

## 1. Lift and forcing ingredient: METAR pressure tendency, isallobaric pattern, Petterssen frontogenesis, low-level convergence

### Takeaway
The plain METAR 3-h pressure tendency is **already an input**. `dpres_60` and `dpres_180` feed v1's trigger MLP (`src/squallnet/features.py:26-27,118-122`), so a lift experiment must add something new: the *spatial* pattern (isallobaric gradient and Laplacian), or *gridded or network* frontogenesis and convergence. A useful version can be built today with no download. It applies least-squares gradients over the station network to METAR obs and to the HRRR station-point T and wind already on disk. True 3-km HRRR frontogenesis needs a Colab re-extraction of 6 GRIB messages per file.

### Cited Findings
- **Banacos et al. 2014.** The SSP leaves lift out on purpose. In the authors' words, "Lift is assessed independently". Surface isallobaric couplets and low-level frontogenesis are "helpful for finding areas of linear ascent (often coincident with cold or arctic frontal boundaries)". Their 36-event composite found "frontogenetic forcing, and strong surface isallobaric (rise/fall) couplets" with squalls, and CAPE was "the best discriminator" against the control set — [Banacos et al. 2014, NWA JOM, doi:10.15191/nwajom.2014.0212](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf).
- **Pressure rises come after the squall.** The same paper reports "Median sea-level pressure rises of 2.5 hPa (3.7 hPa) over 2 h (3 h) … following squall occurrence". Its isallobar advice is to plot 2-h or 3-h isallobars, "where the leading edge of the strongest isallobaric rise gradient is generally along the axis of strongest low-level convergence". The paper shows 925-hPa Petterssen frontogenesis contoured "every 10 K (100 km)⁻¹ (3 h)⁻¹" — [Banacos et al. 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf).
- **MetPy's 2-D kinematic frontogenesis** is F = ½|∇θ|(D cos 2β − δ), with θ the potential temperature, D the total deformation, β the angle between the dilatation axis and the isentropes, and δ the divergence. Inputs are θ, u and v on an (…, M, N) grid with dx and dy. Output units are K m⁻¹ s⁻¹; multiplying by 1.08 × 10⁹ gives K (100 km)⁻¹ (3 h)⁻¹. The cited reference is Bluestein 1993, pp. 248–253. Geospatial use needs `parallel_scale`/`meridional_scale` or lat/lon plus a CRS — [MetPy `frontogenesis` docs](https://unidata.github.io/MetPy/latest/api/generated/metpy.calc.frontogenesis.html).
- **Isallobaric wind.** The AMS Glossary defines it as the wind resulting when the Coriolis force balances a locally accelerating geostrophic wind. It is directed normal to the isallobars toward falling pressure, with magnitude proportional to the isallobaric gradient — [AMS Glossary (test mirror; confirm on the main site)](https://glossarytest.ametsoc.net/wiki/Isallobaric_wind).
- **Other environments.** A CSTAR study of 56 Cheyenne events attributes squalls to shallow upright convection, symmetric instability and/or 700-hPa frontogenesis. No peer-reviewed study validating 850-hPa frontogenesis as an HRRR squall predictor was found — [Capella CSTAR poster](https://www.ametsoc.org/2021/assets/File/Capella_CSTAR_SNSQ%20.pdf) (summarised from a search snippet). NWS mesoanalysis pages pair 850-hPa frontogenesis with the SSP — [NWS ZBW winter diagnostics](https://www.weather.gov/zbw/zbw_winter_diag).
- **On disk in the repo:**
  - HRRR station points carry TMP, DPT, UGRD and VGRD at 1000/925/850/700 hPa, 2 m and 10 m, plus `PRES:surface` (`src/squallnet/hrrr.py:43-48,283`).
  - Neighbourhood statistics exist **only** for VIS (min), REFC (max) and CSNOW (max) at 10 and 25 km (`src/squallnet/hrrr.py:224-225`). No gridded T or wind is stored, so true grid gradients cannot be computed from disk.
  - HRRR u/v are grid-relative and are rotated to earth-relative only for wind direction (`src/squallnet/hrrr.py:264`).
  - A station neighbour table within 250 km already exists (`src/squallnet/features.py:132`).
- **Fields in HRRR `wrfsfc` that are not extracted.** A saved 2026 HRRR `wrfsfc` index (an audit sample, used only to check format) lists `MSLMA` (sea-level pressure), `MAXUVV`/`MAXDVV` (hourly max up/down vertical velocity, 100–1000 mb), `RELV` (0–1 and 0–2 km hourly max relative vorticity), `CAPE:surface`, `FRICV`, `SNOD` and `SNOWC`. None is in `WANTED` (local file `D:\claude\research_downloads\audit2_squall\data_hrrr\sfc_t14_f01.idx`, read this session; not project data).
- **The label overlaps pressure features.** A "pressure jump ≥ 0.5 hPa within 15 min", searched from 30 min before to 30 min after onset, is one of the label's 2-of-3 signals (`src/squallnet/label.py:64-67`).
- **The 2-h HRRR forecast lead is uncalibrated for latency.** f04 posting latency was never measured; the code cites measured latencies for f01–f03 only (`src/squallnet/hrrr.py:11`; round-1 report line 41).

### Inferences
**Definitions and units** (AI derivation; check against Bluestein or MetPy).
- **Kinematic Petterssen frontogenesis**, horizontal and adiabatic: F = −(1/|∇θ|)[θ_x² u_x + θ_x θ_y (v_x + u_y) + θ_y² v_y], in K m⁻¹ s⁻¹. Report ×1.08 × 10⁹ as K (100 km)⁻¹ (3 h)⁻¹. It equals MetPy's ½|∇θ|(D cos 2β − δ).
- **Convergence:** C = −(u_x + v_y), reported in 10⁻⁵ s⁻¹.
- **Isallobaric wind:** V_isa = −(1/(ρ f²)) ∇(∂p/∂t). Its divergence is −(1/(ρ f²)) ∇²(∂p/∂t), so isallobaric *convergence* is proportional to +∇²(∂p/∂t).
- **Station tendency acceleration:** a_p ≈ `dpres_60` − (`dpres_180` − `dpres_60`)/2, in hPa h⁻¹ per hour. It can be built from the existing columns.

**Three tiers, cheapest first.**
- **Tier A (on disk, CPU, about 1 day of code).** Use the METAR network at issue time − 10 min (the same cutoff as `OBS_CUTOFF_MIN`, `src/squallnet/features.py:38`).
  - For each station, fit a least-squares plane to its neighbours within about 150 km for the 3-h altimeter tendency Δp₃: Δp₃,j − Δp₃,i ≈ a·dx_ij + b·dy_ij. A quadratic fit adds a Laplacian, which needs at least 7 neighbours.
  - Features: |∇Δp₃| (hPa (3 h)⁻¹ (100 km)⁻¹); the along-flow component of ∇Δp₃, signed so that larger upstream rises count positive; and ∇²Δp₃.
  - From METAR T (θ from T plus an elevation correction) and wind (`sknt`, `drct`), compute surface F and C the same way.
  - The plane-fit "triangle" method of estimating derivatives from irregular stations is standard. The comparison paper usually cited, Spencer & Doswell 2001 (*MWR*), was found only through secondary citations: **UNVERIFIED**.
- **Tier B (on disk, CPU, hours).** Apply the same network fit to the HRRR **station-point** θ and u/v at 925 and 850 hPa, using f02/f03/f04 of the usable cycle. This gives F and C at about 50–150 km scale per segment.
  - Also add the HRRR forecast pressure tendency at the station: p_sfc(f04) − p_sfc(f02), in hPa per 2 h, from `PRES:surface` (on disk). This is a lead-aware "front arrives later" signal and overlaps method 5.
- **Tier C (Colab, new download).** Byte-range fetch only TMP/UGRD/VGRD at 925 and 850 (6 messages, all already matched by `WANTED`). Smooth with a Gaussian of σ about 15–20 km, compute F and C on the native 3-km Lambert grid with MetPy, and keep the station value plus the neighbourhood max within 25 and 50 km.
  - **Key detail:** for finite differences on the native grid, use the *grid-relative* u/v as stored. Rotating to earth-relative first would mix components incorrectly.
  - The same pass could add 1-message fields: `MAXUVV` (a direct model-ascent proxy), `MSLMA` and `CAPE:surface`.
  - Cost: the files are the same (cycle, fh) set as `hrrr_tasks` (`src/squallnet/pipeline.py:178-188`, about 285 sampled days × 24 cycles × 3–4 fh). With about 6–9 of the ~30 current messages, it is roughly a quarter of the original extraction's download. That is an estimate, not a measurement.

**How it enters the model.**
- Add F (or the HRRR `MAXUVV` max) as a **5th monotone ingredient**, direction +, in the log-additive hazard. This completes the SSP's missing "lift". Use method 7's spline curve so it cannot collapse.
- Put the isallobaric pattern into the trigger or excitation side, since it is observational and advective.

**Leakage traps.**
1. A pressure jump is a label signal. For onsets within about 0–30 min of issue, a tendency feature can partly *measure the onset in progress*. Report the 30-min horizon separately, and check that the gain is not confined to onsets that occur less than 20 min after the last observation used.
2. Banacos's rises follow the squall. A station's own 3-h rise therefore mostly marks fronts that have already passed, which overlap `in_event` exclusion and the decluster window. The *upstream* rise gradient is the informative quantity.
3. Network features must be computed over the **full station × issue grid before any `~in_event & label_ok` filter**. This repeats the round-3 lesson (`src/squallnet/pipeline.py:240`; round-1 report lines 35–41).
4. Any f04-based term inherits the unmeasured f04 latency. Prefer cycle c−1's f04 (posted at least 1 h earlier; see method 5), or measure latency first.
5. Do not add T850 itself. The final lake rule uses lake − T850 ≥ 13 °C (`src/squallnet/lakefinal.py:18`). Gradients of θ850 are weaker proxies, but report a masked score with lake-sector stations or lake-hybrid onsets removed.

**Expected effect.** W2, by separating forced from unforced stormy days, and the first station of a line, which method 2 cannot help. Also some W1. Evidence for the SSP-plus-lift framing is a single 36-event composite, so the expected gain is a judgement call.

**Falsifiable development test** (register first).
- Fit v1 + F as a 5th monotone ingredient against v1, 3 seeds × 5 leave-one-winter-out folds, event-day bootstrap. Pass requires all of:
  - (a) the share of false-alarm weight on the top-5 false-alarm days falls (from 55%);
  - (b) within-day station AP (averaged over event days) rises, with a CI above 0;
  - (c) the learned F curve is non-flat (range of exp(g) > 1.5 across the 5th–95th percentiles) in at least 4 of 5 folds;
  - (d) pooled AP is not worse than v1 by more than the registered margin.
- If (c) fails, lift adds nothing the existing ingredients and trigger lack, at this resolution.

### Gaps
- No study validating HRRR frontogenesis for snow-squall *point* onsets was found. All prior evidence is composites and case studies.
- The f04 latency is unmeasured.
- Per-message byte sizes for TMP/UGRD/VGRD in `wrfsfc` were not measured, so the Tier C cost is an estimate.
- Spencer & Doswell 2001 is UNVERIFIED (not reached).
- The AMS glossary entry was read on a test subdomain; confirm it on the main site.

## 2. Travel-time-matched upstream drops and a small Hawkes (self-exciting) term in the discrete-time hazard

### Takeaway
A **discrete-time self-exciting model with covariates already exists as a standard tool**: the "endemic–epidemic" `hhh4` model, whose mean is an endemic covariate part plus an autoregressive part plus a neighbour-driven part with power-law spatial weights. So does a self-exciting Bernoulli hazard (Porter & White 2012). SquallNet's version is the same idea with a flow-aligned, travel-time kernel and v1's log-hazard as the "endemic" offset, giving 4–6 parameters fitted by survival likelihood in seconds to minutes on CPU. **The decisive trap:** catalogued onsets come from 1-minute data that live arrives about 4.5 days late and that needs up to 90 min of future data to confirm. The excitation sources must therefore be **METAR- and SPECI-observed drops**, never catalogue onsets.

### Cited Findings
- **Reinhart's review** covers self-exciting spatio-temporal point processes (Hawkes, ETAS) and their applications — [Reinhart 2018, *Statistical Science* 33(3):299–318, doi:10.1214/17-STS629](https://projecteuclid.org/journals/statistical-science/volume-33/issue-3/A-Review-of-Self-Exciting-Spatio-Temporal-Point-Processes-and/10.1214/17-STS629.pdf); [arXiv 1708.02647](https://arxiv.org/abs/1708.02647v1).
- **Mohler et al.** carried earthquake-style self-exciting models over to urban crime (LAPD burglary) — [Mohler et al. 2011, *JASA* 106(493):100–108, doi:10.1198/jasa.2011.ap09546](https://mshort9.math.gatech.edu/papers/crime3.pdf) (DOI confirmed via search; page is an author copy).
- **Porter & White** used a *discrete-time* (daily) self-exciting **Bernoulli** hurdle model, driven by a shot-noise process, for attack versus no-attack days — [Porter & White 2012, *Ann. Appl. Stat.* 6(1):106–124, doi:10.1214/11-AOAS513](https://projecteuclid.org/journals/annals-of-applied-statistics/volume-6/issue-1/Self-exciting-hurdle-models-for-terrorist/10.1214/11-AOAS513.pdf).
- **`hhh4` model form.** The conditional mean is μ_it = λ y_i,t−1 + φ Σ_{j≠i} w_ji y_j,t−1 + e_it ν_t, with log-linear covariate models for the components. The likelihood is Poisson or negative binomial. Spatial weights w_ji can be estimated as a power law of adjacency order (Meyer & Held 2014). The original references are Held, Höhle & Hofmann 2005 (*Stat. Modelling* 5(3):187–199) and Paul, Held & Toschke 2008 (*Stat. Med.* 27(29):6250–6267) — [hhh4 vignette (R package surveillance)](https://mirror.linux.duke.edu/cran/web/packages/surveillance/vignettes/hhh4.pdf); package overview in [Meyer, Held & Höhle 2017, *J. Stat. Softw.* 77(11), doi:10.18637/jss.v077.i11](https://cran.r-project.org/web/packages/surveillance/).
- **Weather precedents.** An ETAS (Hawkes-type) model was fitted to US hail and thunderstorm-wind reports for 1996–2022 — [Lo Galbo & Chiodi 2024, *Environ. Ecol. Stat.* 31:409–431, doi:10.1007/s10651-023-00593-4](https://iris.unipa.it/bitstream/10447/623714/3/s10651-023-00593-4.pdf) (first pages read). A spatio-temporal Hawkes model was applied to extreme rainfall in Brazil — [GMD 19:5689, 2026](https://gmd.copernicus.org/articles/19/5689/2026/) (abstract-level only).
- **Advection benefit.** In a CNN thunderstorm nowcast, advected inputs helped mainly beyond about 2 h of lead, more so at higher wind speed — [arXiv 2504.09994](https://arxiv.org/abs/2504.09994v2) (as summarised in the round-1 report; not re-read).
- **SPECI triggers.** A SPECI is issued when visibility falls below, or rises back to, 3, 2, 1 and ½ mi; a later change added ½ and ¼ mi criteria — [FAA JO 7900.5E Change 1](https://www.faa.gov/documentLibrary/media/Order/JO_7900.5E_CHANGE_1.pdf). So METAR plus SPECI streams record threshold crossings soon after they happen.
- **Repo facts:**
  - Current upstream features use stations within 250 km and ±45° of the 0–2 km wind-from direction, with no travel time (`src/squallnet/features.py:149-176`).
  - Training METARs exclude 5-min data so they match the live feed (`src/squallnet/obs.py:45-55`).
  - 1-minute data "Lags about 4.5 days, so it is for scoring, not live inputs" (`docs/plan.md:32`).
  - The label needs recovery within 90 min and signals up to 30 min after onset (`src/squallnet/label.py:67,75-78`), and declusters at 180 min (`src/squallnet/label.py:97`).
  - Falling snow excludes BLSN (`src/squallnet/obs.py:110-114`).
  - Round 3 did not run travel-time features or the Hawkes term (`results/challengers/protocol.md:124-125`).

### Inferences
**Source events** (causal at issue time t, available at t − 10 min). At an upstream station u, a drop event k at time t_k is a METAR or SPECI with visibility ≤ 1 mi and falling snow (`has_snow`), where the previous report within 90 min had visibility ≥ 3 mi. Marks: m_k = minimum visibility so far (severity), and whether the temperature drop or wind shift exceeded thresholds. Optionally add a second severity tier at ≤ 0.5 mi.

**Geometry.** Use the steering vector V (registered once; for example the HRRR 0–2 km mean wind, already used for direction, or the 850–700 hPa mean) from the usable cycle at the target station. For a source at distance r_k and bearing b_k from the target:
- along-flow distance d_k = r_k cos(b_k − b_wind-from);
- cross-flow offset y_k = r_k sin(·);
- predicted arrival t̂_k = t_k + d_k / (c·|V|), where c is a speed multiplier (lines move slower or faster than the mean wind).

**Kernel and hazard.** For segment j with interval (a_j, b_j] after issue, the expected kernel mass inside the segment is:

K_j = Σ_k ρ(m_k) · [Φ((t + b_j − t̂_k)/σ_t) − Φ((t + a_j − t̂_k)/σ_t)] · exp(−y_k² / (2σ_y²)) · exp(−(t − t_k)/τ) · 1[d_k > 0]

- Φ is the normal CDF, giving timing uncertainty σ_t (min).
- The cross-flow Gaussian has width σ_y (km).
- Source "memory" decays with τ.
- ρ(m) = 1 + β·1[m ≤ 0.5 mi] is the severity weight.

Two hazard forms:
- **Multiplicative (recommended):** Λ_ij = exp(η_ij^v1) · (1 + α K_j) / Δ_j.
- **Additive (hhh4 or Hawkes-faithful):** Λ_ij = exp(η_ij^v1) + α K_j / Δ_j.

The multiplicative form lets excitation fire only where the environment supports squalls. This matters because a line crossing into warm or SSP = 0 air should not raise the hazard. The additive form is the textbook Hawkes form and makes a useful ablation. Keep v1's out-of-fold log-hazard η^v1 **fixed** as an offset, the analogue of the endemic term. Parameters: α, c, σ_t, σ_y, τ, optionally β, so 4–6.

**Fitting** (CPU, seconds to minutes).
- Precompute per row a sparse list of (source, d_k, y_k, t_k, m_k) within 300 km upstream and 0–4 h old.
- Write the existing `survival_nll` (`src/squallnet/model.py:147`) with segment hazards from the form above.
- Optimise the log-parameters with L-BFGS (`torch` autograd or `scipy.optimize`).
- Use day-weighted rows as now. Get CIs by event-day bootstrap and use profile likelihood for α. Fit within leave-one-winter-out folds.
- Prior work on identifiability (`hhh4` uses the same branching-with-covariates logic) suggests α and σ_t trade off. Fix σ_y from the line geometry, or put a weak prior on it.

**Travel-time features without the Hawkes term** (an ablation: a GBM can use them).
- Count of sources with predicted arrival inside each segment.
- Minimum |t̂_k − (t + segment midpoint)|.
- An "ETA already passed" flag.
- Severity of the nearest-ETA source.

**Leakage traps.**
1. **Never use catalogue onsets as sources.** They are unavailable live (4.5-day lag) and are confirmed by future data (recovery within 90 min, signals up to +30 min). Training on them would build in a train–live mismatch, and Kapoor & Narayanan treat train–deploy feature differences as leakage.
2. Source detection must use only reports with time ≤ t − 10 min. Store the report time, not the hour.
3. Do not exclude upstream stations by their `in_event` or `label_ok` status. That status depends on the future (round-1 regime lesson).
4. Exclude the target station's own earlier drops from K, or model them as a separate "recent own event" term, because the 180-min decluster makes own-station recurrence structurally rare.
5. Hard-negative or day sampling must keep **whole days**, because the excitation needs the previous 4 h of history (see the compatibility notes in section 10).

**Expected effect.**
- W2: later stations on a line rise, stations with no upstream activity fall.
- W3: an ETA kernel gives segment-specific hazard, so the 60- and 180-min rankings can differ.
- W1 for the second and later stations of a day.
- It cannot help the first station of a storm (method 1 covers that).

**Falsifiable development test.**
- α > 0 with an event-day bootstrap 95% CI excluding 0.
- Held-out survival log-likelihood beats the v1 offset alone in at least 4 of 5 folds.
- AP at 30 and 60 min rises for onsets that were the second or later station on their day.
- The top-5-day share of false-alarm weight falls below 45%.
- **Mechanism check:** the fitted c·|V| lies within 0.5–1.5 times the 0–2 km wind speed. A wildly different speed means the kernel fits clustering, not propagation.
- If α's CI includes 0, or log-likelihood improves in fewer than 4 folds, observed upstream activity adds nothing to the ingredients and the existing ±45° upstream inputs.

### Gaps
- No Hawkes or ETAS application to precipitation onset, snowbands or station visibility drops was found, so effect sizes cannot be borrowed.
- The ETAS severe-storm paper's kernel scales were not extracted (first pages only).
- Whether automated ASOS sites in the v1 region issue SPECIs at every threshold crossing (versus routine hourly only) should be checked in the METAR files on disk.
- The Spearman between the steering-wind speed and observed line speed is unknown.

## 3. Ordinal multi-threshold hazard (visibility below 1 mi, 0.5 mi and 0.25 mi)

### Takeaway
Fit one discrete-time hazard per severity threshold that shares a single linear predictor and differs only by ordered offsets. This is a cumulative-link (proportional-hazards-across-severity) form, trained as a weighted sum of per-threshold survival likelihoods. It adds positives at 1 mi and supplies the ¼ SM sub-label the SQW comparison needs. It keeps the strict ≤ 0.5 mi AP as the primary score. It is a label change (new catalogues at new thresholds), so it needs a notebook entry and both-version results. It mostly duplicates round 3's any-collapse auxiliary (`AuxGBMX`), so run the near-miss diagnostic first.

### Cited Findings
- **Kneringer et al. 2019** used ordered logistic regression to forecast low-visibility-procedure *states* at Vienna airport for short (30 min and longer) leads, benchmarked against climatology, persistence and human forecasters. An EGU abstract reports that it beat persistence and was competitive with forecasters — [Kneringer, Dietz, Mayr & Zeileis, *Pure Appl. Geophys.*, doi:10.1007/s00024-018-1863-4](https://link.springer.com/article/10.1007/s00024-018-1863-4); [working paper](https://www2.uibk.ac.at/downloads/c4041030/wpaper/2017-21.pdf).
- **Dietz et al. 2019:** boosted proportional-odds trees beat ordered logistic regression by about 10% at short leads, and observations dominated up to +2 h — [Dietz et al. 2019, ASCMO](https://ascmo.copernicus.org/articles/5/101/2019/) (as cited in the round-1 report).
- **Discrete-time hazards as ordinal models.** The logistic discrete hazard is the "proportional continuation-ratio model"; the reference text is Tutz & Schmid 2016. Discrete competing-risks extensions are mostly multinomial-logit models (Tutz 1995) — [Tutz & Schmid, *Modeling Discrete Time-to-Event Data*, Springer 2016](https://www.springer.com/978-3-319-28158-2); [discSurv R package](https://cran.r-project.org/web/packages/discSurv/refman/discSurv.html); [Berger & Schmid tutorial, arXiv 1704.04087](https://arxiv.org/pdf/1704.04087); [competing-risks review, arXiv 2212.05157](https://arxiv.org/pdf/2212.05157).
- **SSP near misses.** SSP false alarms run 0.4–0.5 at 0.5 mi but 0.1–0.25 at 3 mi, so many are near misses — [Banacos 2014](https://www.weather.gov/media/btv/research/Snow%20Squalls%20Forecasting%20and%20Hazard%20Mitigation.pdf) (as cited in round 1).
- **SQW threshold.** Warnings target visibility ≤ ¼ SM — [NWS Instruction 10-513](https://www.weather.gov/media/directives/010_pdfs/pd01005013curr.pdf) (as cited in round 1).
- **Repo facts:**
  - The label is a drop from ≥ 3 mi to ≤ 0.5 mi within 30 min (`src/squallnet/label.py:28-30`), with every threshold held in `LabelParams`, so new catalogues at `lo_vis_mi` = 1.0 or 0.25 come from one parameter.
  - Round 3 already trains an any-collapse auxiliary on all catalogued collapses as an `init_score` (`src/squallnet/model_v3.py:76-87,96-150`).
  - Only 3% of false-alarm weight falls on non-strict visibility drops (`docs/research/reports/ML methods for squall weak spots.md:9`, citing `analysis_dev.md`). That argues *against* a large near-miss share for v1.

### Inferences
**Targets.** Build K = 3 nested sudden-onset catalogues with the frozen station rules, changing only `lo_vis_mi` ∈ {1.0, 0.5, 0.25}. Keep the snow, sudden-onset and radar rules; ≤ 0.5 mi is the existing label. Do not use < 3 mi as a level: the clear-before rule is ≥ 3 mi (`hi_vis_mi`), so a "< 3 mi onset" is undefined without a second rule change.

**Model.** For threshold k and segment j:
- log Λ_ij^(k) = η_ij(x) + θ_k, with θ_1.0 > θ_0.5 > θ_0.25 enforced by θ_0.5 = θ_1.0 − softplus(δ₁) and θ_0.25 = θ_0.5 − softplus(δ₂).
- Loss = Σ_k w_k · NLL_k, each NLL_k the existing `survival_nll` with that threshold's τ and at-risk rows.
- Optional partial-proportionality relaxation: one severity-specific coefficient on wind (blowing snow and heavy snow reduce visibility differently).
- The K likelihoods are dependent, because the same drop crosses 1 mi before 0.5 mi. Treat the sum as a working (composite) likelihood and rely on the event-day bootstrap for intervals.
- Strict AP is computed from the k = 0.5 head only.

**Leakage traps.**
1. Each new catalogue must be built with the same coverage, `in_event` and decluster logic. The `in_event` mask for scoring stays the strict one.
2. Inputs that encode current low visibility (`vis_last`, `vis_min_60`) predict the 1-mi head trivially when a drop is already in progress. Score onset-only, as now.
3. The holdout may be labelled only with the frozen label. The 1-mi and ¼-mi catalogues are for development winters.
4. The radar rule was tuned at the strict level. Applying it unchanged at 1 mi is a choice to record.

**Cost.** Catalogue rebuild: hours of CPU per threshold (the label code exists). Model: about the same as v1 (one extra offset per threshold), minutes to an hour per fit.

**Expected effect.** W4 (more positives at 1 mi) and some W1. Also the ¼-mi head for a fairer SQW comparison.

**Falsifiable development test.**
- First run the **near-miss diagnostic**: the share of v1's top-k false alarms that had a sudden drop below 1 mi in the window. If it is below about 10%, stop. Ordinal training cannot fix false alarms that are not near misses.
- If the share is large: strict-onset AP non-inferior to v1 within the margin, *and* lower seed variance of strict AP (SD across 5 seeds at most 0.7 × v1's), *and* a fitted θ gap consistent with the empirical log count ratio between thresholds.
- Compare against `AuxGBMX` on the same folds. If it does no better, the ordinal hazard is not worth a separate track.

### Gaps
- No paper was found on ordinal *discrete-time survival* applied to visibility; the method is assembled from ordinal regression and discrete hazards.
- The count of 1-mi and ¼-mi onsets is unknown until Connor builds the catalogues.

## 4. Multiclass collapse type (falling-snow squall, blowing snow, fog, stratiform or synoptic)

### Takeaway
Treat collapse type as **competing risks** in the discrete-time hazard: one cause-specific log-hazard per class with shared ingredient curves where physics agrees and separate ones where it does not. Classes come from the catalogue's existing `event_class` and radar classes plus METAR present weather (BLSN, FG/BR). The blowing-snow head needs a blowing-snow ingredient, which current data can approximate (10 m wind, temperature, hours since last snowfall). HRRR has the proper fields (`FRICV`, `SNOD`, `SNOWC`), but they are not extracted. Class definitions use radar, so radar inputs are off-limits here.

### Cited Findings
- **Corrie et al. 2024.** "Numerical weather prediction models in the United States do not capture the movement of snow once it reaches the ground". Their blowing-snow diagnostic, applied to HRRR and RRFS for 12 Wyoming events from 2018 to 2023, "tend[s] to be overpredicted" because it assumes full driftability.
  - The saltation rate follows Pomeroy & Gray 1990: Q = 0.68 (ρ/(u* g)) u*t (u*² − u*t²), in kg m⁻¹ s⁻¹.
  - u* is the HRRR friction velocity (`FRICV`), and the threshold friction velocity u*t is held at 0.2 m s⁻¹.
  - The visibility extinction from blowing snow is combined with HRRR's own extinction.
  - [Corrie et al. 2024, *Wea. Forecasting* 39(9):1319–1334, doi:10.1175/WAF-D-23-0195.1](https://repository.library.noaa.gov/view/noaa/65901/noaa_65901_DS1.pdf) (accepted manuscript read).
  - **Correction to round 1:** the round-1 report says HRRR visibility "is usually over-reduced on windy days". The over-reduction belongs to the *added blowing-snow diagnostic*, not to operational HRRR visibility, which omits blowing snow.
- **Blowing-snow thresholds.** Threshold 10-m wind speeds are about 7.7 m s⁻¹ for dry snow and 9.9 m s⁻¹ for wet snow, with a temperature-dependent formula from Prairie observations (Li & Pomeroy 1997a). These parameterisations are validated only in limited areas — [Hydrol. Earth Syst. Sci. 25:3783 (2021)](https://hess.copernicus.org/articles/25/3783/2021/hess-25-3783-2021.pdf). The primary Li & Pomeroy 1997 *J. Appl. Meteor.* paper was not reached: **UNVERIFIED**.
- **Multiclass hazard targets** are recommended in rare-hazard ML — [Flora et al. 2021](https://arxiv.org/abs/2012.00679) (as cited in round 1). Discrete competing risks are usually multinomial-logit hazards — [arXiv 2212.05157](https://arxiv.org/pdf/2212.05157).
- **Repo facts:**
  - Catalogue classes include `lake_effect`, `synoptic`, `warm`, `squall` and `other`, plus radar rejects `no_echo` (cov10 < 0.15, so fog or no echo) and `broad_echo` (cov100 > 0.40, so a synoptic shield) (`src/squallnet/lakefinal.py:52-59`; `src/squallnet/radar.py:249-252,291-292`).
  - METAR `wx` is parsed, and BLSN is explicitly not falling snow (`src/squallnet/obs.py:110-114`).
  - HRRR `FRICV`, `SNOD` and `SNOWC` exist in `wrfsfc` (local index, see method 1) but are not in `WANTED` (`src/squallnet/hrrr.py:43-48`).

### Inferences
**Class definitions** for development winters, written once in a registered rule before any fit. Apply them to every catalogued collapse that passes the sudden-drop rule:
- **(S) squall:** strict.
- **(B) blowing snow:** BLSN in METAR during the event, or 1-min ptype NP with wind ≥ 15 kt, and no falling snow.
- **(F) fog:** `no_echo` plus small dewpoint depression, or FG/BR in METAR.
- **(N) stratiform or synoptic:** `synoptic` or `broad_echo`.
- **(O)** other or ambiguous: an absorbing "censored" class, not modelled.

**Model.**
- Per segment j: Λ_ij^(c) = exp(b_c + Σ_i s_ci g_i(x_i) + h_c(trigger)).
- The shared monotone curves g_i get class-specific positive scales s_ci. Instability gets a near-zero scale for B, and wind is + for both S and B.
- Add a class-specific blowing-snow ingredient for B: u_excess = max(0, U10 − U_t(T)), in m s⁻¹, with U_t from Li & Pomeroy (UNVERIFIED primary) or a fixed 7.7 m s⁻¹. Multiply it by a snow-availability proxy: hours since the last METAR falling-snow report, decaying with a registered 12–24 h time scale.
- If a Colab pass happens (method 1, Tier C), add `FRICV` and the Corrie Q with u*t = 0.2 m s⁻¹.
- The likelihood is the discrete cause-specific survival likelihood: survive all causes, or the event of cause c in segment j. The squall probability is the S-specific cumulative incidence.

**Leakage traps.**
1. Classes F and N are defined partly by **radar coverage at onset**. Any radar input would predict the class definition, so keep radar out of this model, or score with a masked target.
2. METAR `wx` at issue time (BLSN now) is a legitimate input, but for in-progress events it encodes the class. Keep onset-only scoring.
3. Class rules must not be tuned on model output, and the holdout is never class-tagged (round-1 item 13 forbids holdout tagging).

**Cost.** Class tagging: hours of CPU (rules over existing catalogue columns and METARs). Model: about 2 times v1. Diagnostic: hours.

**Expected effect.** W2 and W1 on windy post-frontal days, *if* blowing snow is a real share of top false alarms. Some W4, because the extra classes give the shared curves more events.

**Falsifiable development test.**
- **Diagnostic first:** the share of v1's top-k false alarms that are windy (U10 ≥ 8 m s⁻¹), with no METAR falling snow in the next 3 h and HRRR CSNOW = 0 or PRATE small. If it is below about 10%, stop.
- If it is large: the S-head's strict AP non-inferior to v1, *and* that false-alarm share falls by at least a third, *and* the B-head's learned u_excess curve is increasing with a CI above 0.

### Gaps
- No ASOS-based blowing-snow versus squall separation study was found for the Northeast or Great Lakes.
- The count of B events in the catalogue is unknown.
- Li & Pomeroy's primary paper is UNVERIFIED.

## 5. Lead-time awareness: time-lagged HRRR, exceedance features, f02→f04 trends, per-segment trigger weights

### Takeaway
Much of this is **already on disk**. Each sampled day has every cycle's f01–f04 at station points, plus 10/25 km neighbourhood min/max of VIS/REFC/CSNOW. So for each segment, 1–3 time-lagged "members" exist (c, c−1, c−2), and the **neighbourhood maximum ensemble probability (NMEP)** can be computed directly from the stored neighbourhood maxima. Forecast pressure, temperature and wind trends from f02 to f04 are also on disk. Fractional-coverage exceedance (Schwartz & Sobash's other neighbourhood type) needs re-extraction. v3 already does lead-matched segments, so check round-3 Spearman(p60, p180) before building more. Using c−1's f04 sidesteps the unmeasured f04 latency.

### Cited Findings
- **HRRR-TLE** combines the 3 most recent HRRR initialisations as members. Time-lagged ensembles are underdispersive and need spatial filtering — [GSL HRRR-TLE page](https://rapidrefresh.noaa.gov/hrrr/hrrrtle/Welcome.cgi); [GSL article](https://publications.gsl.noaa.gov/articles/1606) (snippet).
- **Neighbourhood approaches** come in two types: grid-scale "neighbourhood ensemble probability" (fractional coverage) and NMEP, the probability of exceedance *anywhere* within a radius. They can lead to statistically different conclusions — [Schwartz & Sobash 2017, *MWR* 145(9), doi:10.1175/MWR-D-16-0400.1](https://impacts.ucar.edu/en/publications/generating-probabilistic-forecasts-from-convection-allowing-ensem/).
- **Wade & Jirak 2022:** the 12 UTC HREF "proved difficult to outperform", even against HRRR runs from as late as 18 UTC, and blending usually beat discarding older HREF runs in favour of newer HRRR runs — [Wade & Jirak 2022, *Wea. Forecasting* 37(5):699–708, doi:10.1175/WAF-D-21-0193.1](https://repository.library.noaa.gov/view/noaa/47684).
- **Timing tolerance:** small timing tolerances "dramatically" improve HRRR snowband scores — [Radford, Lackmann & Baxter 2019](https://repository.library.noaa.gov/view/noaa/60360) (as cited in round 1).
- **Observations versus NWP:** observations dominate early and NWP gains from about +3 h — [Dietz et al. 2019](https://ascmo.copernicus.org/articles/5/101/2019/).
- **Repo facts:**
  - HRRR tasks cover every cycle used by an HH:20 issue on each sampled day, each with f01–f04 (`src/squallnet/pipeline.py:178-188`). Cycles from the previous day are missing for the first issues of a day unless that day was also sampled.
  - The usable cycle is c = HH−1 with a 75-min latency (`src/squallnet/hrrr.py:33`). f04 latency is unmeasured (`src/squallnet/hrrr.py:11`).
  - v1 reads one HRRR hour, nearest issue + 60 min, for every segment (`src/squallnet/features.py:179-205`).
  - v3 uses f02/f02/f03/f04 per segment with shared curves and per-segment scales (`src/squallnet/model_v3.py:43,182-199`).
  - v1's trigger MLP already outputs one value per segment (`src/squallnet/model.py:11-15`).
  - The round-3 lead features use f02–f04 of c only (`src/squallnet/features_x.py:32-40`).

### Inferences
**Member table** for an HH:20 issue (c = HH−1). Each segment's valid hour can be read from:
- 0–60 min (valid HH+1): c f02, c−1 f03, c−2 f04, so **3 members**;
- 60–120 min (valid HH+2): c f03, c−1 f04, so **2 members**;
- 120–180 min (valid HH+3): c f04, so **1 member**.

All are on disk, except c−1 and c−2 for the first 1–2 issues of a day; treat those as missing, not zero.

**Features per segment s.**
- Lagged mean and max of SSP and of each ingredient.
- **NMEP_s(REFC ≥ 30 dBZ) = (1/M_s) Σ_m 1[REFC_n25,max,m ≥ 30]**, and likewise CSNOW_n25 > 0 and VIS_n25,min ≤ 1 mi.
- Member spread (SD of SSP).
- dprog/dt, the cycle-to-cycle trend for the same valid time: SSP(c, f02) − SSP(c−1, f03).
- Within-cycle trends from f02 to f04: Δp_sfc (hPa), ΔT₂m (°C) and the wind-direction change at 10 m (deg). These are front-arrival timing signals, all from on-disk columns.
- The hour of maximum SSP within the window as a separate timing feature. As an ingredient choice it was rejected in 2026-11-27 (`src/squallnet/features.py:182-185`), but as a "when" feature per segment it is legitimate.

**Per-segment trigger weights.**
- v1 already has per-segment trigger outputs. The new part is *structure*: h_s(x) = w_s · h(x), with w_s = softplus(·) and an optional monotone-decreasing constraint across s. This tests the Dietz pattern (observations matter early, NWP later).
- In the same spirit, give ingredient curves per-segment scales, as v3 does.
- Fit both in long format (one row per station × issue × segment), the "time-varying covariate" hazard.

**Leakage traps.**
1. f04 latency. Lagged members never use a later file than c's f04, and c−1's f04 is always posted at least 1 h before c's. If f04 latency is unmeasured, run a sensitivity check with segment 3 built from c−1 (f03 → valid HH+2, which would mismatch, so instead use only f02/f03 of c and c−1's f04).
2. Missingness of lagged cycles is tied to time of day (00:20 and 01:20 issues). Add a missing flag and check that skill is not driven by it.
3. Fractional coverage (NEP) is **not** on disk; do not approximate it from min/max.

**Cost.** All CPU, hours, no download. A Colab pass for fractional coverage or more members (f05, more cycles) costs extra downloads; fold it into method 1's Tier C.

**Expected effect.** W3 is the main target. It is the only method family that can, by construction, make p180 rank differently from p60. Some W2, since member disagreement signals an uncertain squall day.

**Falsifiable development test.**
- Registered first: v3-style lead-matched model plus lagged and trend features against v1 and against v3 without them.
- Spearman(p60, p180) falls from 0.984 to at most 0.95, *and* AP at 180 min rises with a CI above 0 against v1, *and* AP at 60 min is non-inferior.
- Mechanism: the learned per-segment trigger weights decrease from segment 1 to 4 in at least 4 of 5 folds.
- If Spearman does not fall, lead information is not reaching the ranking. If Spearman falls but AP at 180 does not rise, the HRRR timing signal is not skilful at 2–3 h for squalls.

### Gaps
- The round-3 v3 results for Spearman(p60, p180) were not read here (they are in an untracked development JSON and were not needed for this dossier). Read them first.
- No HRRR-TLE verification specific to snow squalls was found.

## 6. Radar-crop band features (length, orientation, motion toward the station, reflectivity gradient)

### Takeaway
**The radar crops on disk cannot be used as features.** They exist only at −30, 0 and +30 min around catalogued candidate onsets (`src/squallnet/radar.py:31,125-132`). Any feature built from them is selected on the outcome. A valid version needs **new national N0Q frames at every issue time** (frame time at or before issue − 10 min, plus a second frame for motion), computing scalars on the fly. That is about 285 sampled days × 24 issues × 2 frames ≈ 13,700 frames of about 4 MB each. Because the label itself uses radar coverage at onset, masked scoring against a station-strict (no radar rule) target is mandatory. Physically this is the same signal as method 2's approaching line, with better spatial coverage but label overlap.

### Cited Findings
- **Repo facts:**
  - Crops are saved for `OFFSETS = (-30, 0, 30)` minutes from onset of candidate events (`src/squallnet/radar.py:31,125-132`).
  - Each national frame is about 4 MB (`src/squallnet/radar.py:12`). The IEM N0Q composite is 0.005° and 5-minute (`src/squallnet/radar.py:1-12`; `docs/plan.md:194`).
  - The radar-confirmed label requires echo ≥ 10 dBZ covering ≥ 15% of the 10-km disk and ≤ 40% of the 100-km disk at the onset frame (`src/squallnet/radar.py:249-252`).
- **Snowband detection.** Ganetis et al. 2018 classify snowband objects with an aspect-ratio test (minor/major axis ≤ 0.5) and call bands ≥ 250 km primary. Sources disagree between 200 and 250 km, so check the original. Tomkins, Yuter & Miller 2024 detect faint and strong winter-storm echo features with a dual adaptive differential threshold on NEXRAD composites of the Northeast — [Tomkins et al. 2024, *AMT* 17:3377, doi:10.5194/amt-17-3377-2024](https://amt.copernicus.org/articles/17/3377/2024/); Ganetis criteria from the same search (secondary).
- **pysteps** is an open-source Python library for 0–6 h radar nowcasting with optical-flow motion estimation (Lucas–Kanade and others), tested on US composites — [Pulkkinen et al. 2019, *GMD* 12:4185–4219, doi:10.5194/gmd-12-4185-2019](https://gmd.copernicus.org/articles/12/4185/2019/).
- **Cross-source fusion:** adding a second source cut false alarms in convective-initiation nowcasts — [Mecikalski et al. 2015](https://impacts.ucar.edu/en/publications/probabilistic-0-1-h-convective-initiation-nowcasts-that-combine-g/) (as cited in round 1).

### Inferences
**Feature recipe** per station at issue t, with frames F₁ at floor₅(t − 10 min) and F₀ 10–15 min earlier:
1. Decode the dBZ crop (the `radar.crop` and `to_dbz` code exists).
2. Threshold at a registered level (for example 25 or 30 dBZ, or Tomkins's adaptive rule) and label connected components with `skimage.measure.label`.
3. For each object within 150 km, use `regionprops` for major-axis length (km), orientation (deg), minor/major ratio and max dBZ.
4. The **leading-edge gradient** is the max Sobel |∇dBZ| (dBZ km⁻¹) along the object edge facing the station.
5. Get **motion** from pysteps Lucas–Kanade between F₀ and F₁ (or FFT phase correlation over the crop).
6. **Closing speed** v_c = motion · unit vector toward the station (m s⁻¹). **ETA** = distance to the nearest object pixel / v_c, clipped to 0–4 h.

Scalars per row: `band_len_km`, `band_aspect`, `band_orient_rel_flow`, `band_max_dbz`, `edge_grad`, `closing_speed`, `eta_min`, `band_present` (aspect ≤ 0.5 and length ≥ a registered value). ETA feeds segment-specific terms, the same idea as method 2's kernel.

**Leakage traps.**
1. Outcome-selected crops: never use the existing crop folder for features.
2. **Label overlap.** The label keeps an onset only if radar coverage at onset passes thresholds. A model with radar inputs can learn "this will pass the radar rule" rather than "a squall will happen". Register two scores: radar-confirmed strict (as now) and station-strict (radar rule removed). Report gains on both; a gain that appears only on the radar-confirmed target is an artefact.
3. Frame time at or before t − 10 min. IEM composite **posting latency is UNVERIFIED**, so measure it from HTTP `Last-Modified` on a sample before relying on frames this close to issue.
4. Blank or outage frames must be treated as missing, as `radar.py` already does.
5. Compute everything on the unfiltered station × issue grid.

**Cost.** About 13,700 national frames (about 55 GB transfer). Throttled one request at a time, this is roughly 10–20 h of downloading (estimate), spread over Colab sessions or overnight on the laptop. Store only scalars, not crops (207 crops × 13,700 frames would be about 2.8 M files). Feature code: about 3–5 days.

**Expected effect.** W2 and W1 for the 0–60 min segments, where radar extrapolation is strongest, and W3 through ETA. It overlaps strongly with method 2.

**Falsifiable development test.**
- An input-group ablation registered first: v1 + radar group against v1, and v1 + method 2 against v1 + method 2 + radar.
- Pass: storm-day false-alarm share falls beyond what method 2 achieves, *on the station-strict target*, and the ETA term's learned effect peaks in the segment matching ETA in at least 4 of 5 folds.
- If the gain appears only on the radar-confirmed target, radar is predicting the label rule.

### Gaps
- IEM N0Q posting latency is unknown.
- Whether the ~4 MB frame size holds for every winter is unknown.
- No published radar-object feature set for snow-squall *point onset* forecasting was found.
- The original Ganetis 2018 length criterion (200 versus 250 km) was not confirmed.

## 7. Monotone I-spline (shape-constrained) ingredient curves with physics-guided initialisation

### Takeaway
The collapse of v1's tanh monotone nets has a known cause. Constrained monotone networks with **bounded activations (sigmoid or tanh) "are hard to train and do not converge to a good solution"** (Runje & Shankaranarayana 2023). v3's spread-knot tanh fix keeps that activation. A fixed spline basis with non-negative increments, the SCAM-style reparameterisation, cannot collapse by construction, has interpretable degrees of freedom, fits in PyTorch with about 10 parameters per curve, and can start from the SSP's own factor curves.

### Cited Findings
- **Runje & Shankaranarayana 2023:** in monotone-constrained MLPs, bounded activations are hard to train, and convex unbounded ones give only convex functions. They fix this with paired monotone activations — [Runje & Shankaranarayana 2023, ICML, PMLR 202:29338–29353](https://proceedings.mlr.press/v202/runje23a.html); [arXiv 2205.11775](https://arxiv.org/abs/2205.11775v4). A 2025 follow-up shows that non-negative-weight MLPs with activations saturating on alternating sides are universal monotone approximators — [Sartor et al., arXiv 2505.02537](https://arxiv.org/abs/2505.02537).
- **I-splines** were introduced by Ramsay as integrated M-splines; they are monotone non-decreasing. Later sources note errors in the original formulas — [Ramsay 1988, *Statistical Science* 3(4):425–441, doi:10.1214/ss/1177012761](https://projecteuclid.org/journals/statistical-science/volume-3/issue-4/Monotone-Regression-Splines-in-Action/10.1214/ss/1177012761.full).
- **Shape-constrained additive models (SCAM):** mildly non-linear reparameterised P-splines with constraints on first and second derivatives, with smoothness selection and intervals — [Pya & Wood 2015, *Stat. Comput.* 25(3):543–559, doi:10.1007/s11222-013-9448-7](https://link.springer.com/article/10.1007/s11222-013-9448-7).
- **Gupta et al. 2016** learn monotone calibrated interpolated look-up tables with jointly learned per-feature piecewise-linear calibrators — [Gupta et al. 2016, *JMLR* 17(109):1–47](https://www.jmlr.org/papers/v17/15-243.html).
- **Repo facts:**
  - v1's `MonotoneNet` uses softplus-positive weights with tanh units, starting nearly flat (`src/squallnet/model.py:42-57`).
  - v3's `SpreadMonotone` spreads tanh centres from −2.5 to 2.5 (`src/squallnet/model_v3.py:165-179`).
  - The SSP factors are (RH − 60)/15, (4 − Δθe)/4 and wind/9, zeroed when negative or when Tw > 1 °C (`src/squallnet/thermo.py:107-119`).

### Inferences
**Curve.** On standardised x:
- Build a cubic B-spline basis B_m(x), m = 1…M, with M ≈ 8 and interior knots at training-winter quantiles 5–95% (`sklearn.preprocessing.SplineTransformer` builds it; precompute once).
- Coefficients γ_m = γ₁ + Σ_{l=2..m} softplus(δ_l). Non-decreasing B-spline coefficients give a non-decreasing spline (the SCAM-type reparameterisation).
- g(x) = Σ_m γ_m B_m(x) − mean. Decreasing curves (wet bulb) use DIRECTION = −1 as now.
- Penalty λ Σ (Δ²δ)², a P-spline-style smoothness term, with λ chosen on the validation winter.
- Effective degrees of freedom ≈ trace of the penalised hat matrix, or more simply the number of non-negligible softplus(δ).
- Outside the knot range, extrapolate linearly with the boundary slope, or hold flat (register which).

**Physics-guided initialisation.**
- Target curves are the log SSP factors: log max(ε, (RH − 60)/15), log max(ε, (4 − Δθe)/4) and log(wind/9), with ε about 0.05. The wet bulb gets a logistic gate centred at 1 °C.
- Fit δ by non-negative least squares (`scipy.optimize.nnls` on cumulative-basis columns) to these targets over the training-data range, then train normally.
- This uses only the published SSP formula, not labels, so there is no leakage. If any init is fitted to data, use training winters only.
- **Alternatives:** Gupta-style piecewise-linear calibrators are the degree-1 version of the same thing. Or keep the net and switch to alternating-saturation activations (Sartor et al.), a smaller change to existing code.

**Leakage traps.** None specific. Knot quantiles come from the training winters of each fold, never pooled over the test winter.

**Cost.** CPU, about 1–2 days of code. Fitting is no slower than v1, because the basis is fixed and precomputed.

**Expected effect.** W5 directly. W6 indirectly: stable curves should reduce seed spread. Small on AP. It is also the enabler for method 1's lift ingredient and for interpretable curves with bootstrap bands, the interview benefit.

**Falsifiable development test.**
- Effective df > 3 for at least 3 of 4 ingredient curves.
- The 5-seed curve band width (5th–95th percentile of exp(g) across seeds, averaged over x) at most half of v1's.
- Validation survival log-likelihood at or above v1's in at least 4 of 5 folds.
- Pooled AP non-inferior within the margin.
- Pair this with round 1's synthetic-truth recovery test: plant known SSP-shaped curves and check whether splines recover them at 237 positives where tanh nets do not.

### Gaps
- pyGAM's constraint API could not be checked (its docs URL returned 404). The PyTorch route above needs no extra package.
- No weather-ML paper using I-splines for hazard ingredients was found.

## 8. Hard negatives from high-SSP hours and one-sided smoothing of doubtful positives (TorNet-style)

### Takeaway
Do this as **stratified day sampling with correct inverse-probability weights**, not as class rebalancing. Add extra non-event days drawn from a high-regional-SSP or high-activity stratum, weight each stratum by N/n, and never subsample or smooth the test data. Smooth doubtful positives through a **noisy-positive likelihood** (event-term mixture), not by editing targets. The catch: HRRR exists only on sampled days, so hard-negative days need new HRRR extraction (Colab), and must be chosen with METAR-only regional proxies. Positive smoothing reweights the label: notebook entry plus both versions.

### Cited Findings
- **TorNet:**
  - Non-tornadic samples come from tornado-warned polygons with no tornado within 30 min, about one-third of the negatives, plus random severe-thunderstorm or random cells, subsetted toward balance.
  - "Label smoothing of 10–20% was found to be effective at stabilizing training", motivated by confirmed tornadoes with weak signatures and nulls with strong rotation. Whether the smoothing was one- or two-sided is not stated.
  - Balanced weighting raised AUC by "less than half a percent".
  - The test split is by time and keeps the imbalance (an always-"no" model scores 93% accuracy).
  - [Veillette et al., arXiv 2401.16437](https://arxiv.org/html/2401.16437v1).
- **One-sided label smoothing** (real targets only, as 0.9) was introduced for GAN discriminators — [Salimans et al. 2016, NeurIPS, arXiv 1606.03498](https://arxiv.org/abs/1606.03498). The exact α was confirmed only via a secondary summary.
- **Positive-unlabelled learning.** When labelled positives are a random sample of all positives, a classifier trained on positive versus unlabelled data differs from the true probability by a constant factor — [Elkan & Noto 2008, KDD](https://members.cbio.mines-paristech.fr/~jvert/svn/bibli/local/Elkan2008Learning.pdf).
- **Never subsample the test set** — [McGovern et al. 2024, BAMS, doi:10.1175/BAMS-D-23-0196.1](https://doi.org/10.1175/BAMS-D-23-0196.1) (as cited in round 1). The 2026-12-02 critique found uniform two-sided smoothing harmful at this base rate (round-1 report line 125).
- **Repo facts:**
  - The day sample takes 40 non-event days per winter by default (`src/squallnet/cli.py:804`; `src/squallnet/pipeline.py:169-174`).
  - HRRR tasks are generated only for sampled days (`src/squallnet/pipeline.py:178-188`).
  - Slow-fall precision was 20/36 = 0.56, against fast-fall rates near 0.85 (round-1 report line 29; `src/squallnet/label.py` comments at lines 33–41).

### Inferences
**Hard-negative days.**
- Define strata on whole winter days using **METAR only** (on disk for every day): the regional share of stations reporting falling snow with gust ≥ 25 kt or a temperature drop ≥ 3 °C/h. Optionally use SQW or Winter Storm Warning days from IEM, but SQW-based selection would bias the SQW comparison, so leave it out.
- Draw n_h extra non-event days per winter from the top stratum, extract HRRR for them (Colab), and set the day weight = N_stratum / n_stratum. Strict onsets remain all included, as now.
- This keeps the weighted likelihood unbiased while concentrating negatives where the model errs (W2).
- Select hard negatives by *day*, so method 2's history windows stay intact.

**Noisy-positive smoothing.** For a positive row with doubt score q ∈ [0, 1] (registered from label covariates only, for example fall time > 10 min or radar coverage within 20% of a threshold), the event term becomes:

ll = log[(1 − ε q) P(event in segment j) + ε q P(survive all segments)]

with ε fixed at a registered 0.1–0.2, or fitted and checked against the audit's precision interval. Negatives are never smoothed.

**Leakage traps.**
1. Hard-negative selection must not use catalogue outcomes beyond "non-event day", which is already how days are drawn. It must not use model scores from the test fold.
2. Doubt scores must come from label covariates fixed in advance, not from Claude's hand-check verdicts on specific events (those were not independent; `docs/isef/provenance.md`).
3. Test folds are scored on the natural day sample with natural weights.

**Cost.**
- Colab HRRR extraction for, say, 20 extra days per winter is about 20 × 24 × 4 = 1,920 files per winter, a few sessions (estimate).
- Model: the same as v1.
- The smoothing alone is CPU-only, under a day of code.

**Expected effect.** W2 and W1 (hard negatives). Some W6 and W4 robustness (smoothing).

**Falsifiable development test.**
- Top-k precision (k = registered alarm budget per winter) rises at the natural test base rate, with the event-day bootstrap CI above 0.
- The top-5-day false-alarm share falls.
- With fitted ε, the implied label precision 1 − ε falls inside the human audit's Wilson interval. If it falls far outside, the doubt score is mis-specified.

### Gaps
- TorNet's smoothing direction is not stated in the paper.
- The size and composition of the METAR "high-activity" stratum are unknown until computed.
- The extra Colab cost depends on per-file timing, not measured here.

## 9. Genuinely new (2023–2026) methods, judged against the 237-positive limit

### Takeaway
None of the newer methods beats the eight candidates on expected value at 237 positives. Two are worth small, specific uses:
- **Learn-then-Test or conformal risk control,** to choose and justify an *alarm threshold* with a stated precision or false-negative guarantee. It is an evaluation and decision tool, needs day-block care because clustering breaks exchangeability, and its bound will be wide.
- **A storm-day shared frailty,** as a diagnostic of W2.

TabPFN v2 on a case-control subsample is feasible as a benchmark only. Evidential heads and contrastive pretraining are not justified here.

### Cited Findings
- **Conformal risk control** controls the expected value of any monotone loss, including the false negative rate, by threshold choice — [Angelopoulos et al., ICLR 2024, arXiv 2208.02814](https://arxiv.org/abs/2208.02814).
- **Learn then Test** recasts risk control as multiple testing, with finite-sample guarantees for bounded risks and no refitting — [Angelopoulos et al., arXiv 2110.01052](https://arxiv.org/abs/2110.01052v4).
- **Weighted conformal methods** handle non-exchangeable or drifting data — [Barber, Candès, Ramdas & Tibshirani 2023, *Ann. Statist.* 51(2):816–845, doi:10.1214/23-AOS2276](https://doi.org/10.1214/23-AOS2276).
- **TabPFN v2** is reported dominant on datasets up to 10,000 samples and 500 features — [Hollmann et al. 2025, *Nature*](https://pmc.ncbi.nlm.nih.gov/articles/PMC11711098/). TabPFN-2.5 targets up to 50,000 rows — [Prior Labs report, arXiv 2511.08667](https://arxiv.org/html/2511.08667v1). The 2026-12-02 report rejected TabPFN for 1.2 M rows and GPU needs (`docs/research/reports/ML methods for squall weak spots.md:5`).
- **Evidential deep learning** matched standard accuracy in an earth-science precipitation-type test while giving aleatoric and epistemic uncertainty. A follow-up notes that its KL regularisation coefficient needs tuning and varies across applications — [Schreck et al. 2024, *AIES* 3(4), doi:10.1175/AIES-D-23-0093.1](https://arxiv.org/abs/2309.13207v1); [arXiv 2512.13899](https://arxiv.org/pdf/2512.13899).
- **Tree-based models** remain state of the art on medium-sized tabular data — [Grinsztajn, Oyallon & Varoquaux 2022, NeurIPS D&B, arXiv 2207.08815](https://arxiv.org/abs/2207.08815). This weighs against expecting gains from tabular self-supervised or contrastive pretraining.
- **Storm-day random effects** as a diagnostic, and GPBoost, were proposed in the 2026-12-02 report (`docs/research/reports/ML methods for squall weak spots.md:35`).

### Inferences
- **Learn-then-Test alarm threshold (recommended, small).**
  - On the calibration winter, choose the score threshold λ̂ so that "precision ≥ q" or "onset recall ≥ r" holds with probability 1 − δ, testing λ values in fixed-sequence order.
  - Replace the i.i.d. unit with **event days**, by testing on day-level aggregated losses, because station-hours within a day are dependent.
  - With about 45 onsets on about 17 event days per winter, the certified precision will be loose. Report it as an honest decision rule for a live alert budget, not as a skill claim. It never touches the holdout for tuning.
- **Shared frailty (diagnostic).** Add a day random intercept to the out-of-fold log-hazard. A drop in its variance is the cleanest single mechanism metric for methods 1, 2, 6 and 8 together. It cannot forecast a new day.
- **TabPFN v2 (benchmark only).**
  - Train on a case-control sample: all 237 positives plus about 9,700 day-stratified negatives. Correct the prior by an intercept shift of log(sampling fraction).
  - Score on the full rows in batches. CPU speed on about 1.2 M prediction rows is **UNVERIFIED** and may be the binding cost.
  - It can only show "a generic small-data learner gets X". It carries no physics structure.
- **Evidential heads and contrastive pretraining: skip.** Epistemic estimates from 237 positives are not identifiable in any testable way, and tabular SSL has weak evidence against GBDTs.

### Gaps
- No application of conformal risk control or Learn-then-Test to clustered rare-event weather alarms was found.
- The CPU throughput of TabPFN inference at 1 M+ rows is unknown.

## 10. Compatibility matrix and the most promising bundles

### Takeaway
The candidates split into four families:
- **evidence that a line is coming:** 1 (lift), 2 (upstream and Hawkes), 6 (radar);
- **timing:** 5;
- **curve form:** 7;
- **target and sample design:** 3, 4, 8.

Pairs across families are complementary. Pairs within a family are partly redundant, so run one at a time and pick by a diagnostic. The best first bundle needs **no new download and no label change**: methods 2, 1 (on-disk tiers) and 7.

### Cited Findings
- The pairwise judgements below rest on the mechanisms and repo facts cited in sections 1–9. They are AI judgement, not measured interactions.
- The round-1 report's prerequisites also apply before citing any bundle result:
  - rebuild network or regime features on the unfiltered grid;
  - measure f04 latency;
  - register a masked score for lake, T850 or radar inputs;
  - run at least 3 seeds;
  - keep a project-wide multiplicity ledger.
  (`docs/research/reports/SquallNet audit and literature review.md:92-95`.)

### Inferences
**Pairwise matrix.**

Key: **+** complementary (different weak spots or mechanisms); **=** partly redundant (same signal; run one first); **!** interaction that needs a specific safeguard; **E** enabler (one makes the other work).

| | 1 Lift | 2 Upstream/Hawkes | 3 Ordinal | 4 Multiclass | 5 Lead-time | 6 Radar | 7 Splines | 8 Hard neg./smoothing |
|---|---|---|---|---|---|---|---|---|
| **1** | — | **+** first vs later stations of a line | **+** | **!** a post-frontal pressure rise is also a blowing-snow cue; needs 4 to disambiguate | **=** if lift comes from HRRR (put it inside 5's per-segment frame); **+** if METAR | **=** both mark the line; radar adds label overlap | **E** (7 keeps the 5th curve from collapsing) | **+** hard high-SSP days are where lift should discriminate |
| **2** | | — | **+** multi-threshold METAR drops become graded sources | **!** exclude blowing-snow drops as sources (class-specific excitation) | **+** obs-based vs NWP-based timing; both hit W3 | **=** strongly: same approaching-line signal; 2 has no label overlap, so do it first | **+** (Hawkes fits on the cleaner offset) | **!** select hard negatives by whole day so the 4-h source history exists |
| **3** | | | — | **=** both expand targets with the ~980 non-strict events; choose by diagnostic; the full grid (type × severity) is too many cells for 237 positives | **+** | **!** radar rule tuned at strict level only; masked score | **E** more events identify curves | **=** ordinal severity is the principled form of "doubtful positive" smoothing |
| **4** | | | | — | **+** | **!** classes F/N are defined by radar coverage, so no radar inputs | **+** (class-specific scales double the curves) | **=** 4 makes blowing-snow hard negatives an explicit class |
| **5** | | | | | — | **+** radar extrapolation for 0–60 min, HRRR for 60–180 min (classic blend) | **E** (shared spline curves across segments, as in v3) | **+** |
| **6** | | | | | | — | **+** | **+** |
| **7** | | | | | | | — | **+** |

**Bundles, in priority order.**

**Bundle A: "Is the line coming, and is it forced?"** Methods 2 + 1 (Tiers A and B) + 7.
- Targets W2, W1 and W3; enables W5.
- **Data:** all on disk (METAR network, HRRR station points). **No label change, no radar.**
- **Build order:**
  1. Method 7's spline curves on v1, as the new "endemic" offset.
  2. Method 2's travel-time features plus the Hawkes term fitted on that offset.
  3. Method 1's network frontogenesis or convergence as a 5th spline ingredient, and the isallobaric gradient as an extra excitation mark or trigger input.
- **Why they fit:** 1 covers the first station, 2 the later stations, and 7 keeps the new curve identifiable.
- **Combined mechanism test:**
  - the storm-day frailty variance falls by at least 30%;
  - the top-5-day false-alarm share drops below 45%;
  - α's CI excludes 0;
  - the F curve is non-flat;
  - AP is non-inferior at 60 min.
- **Cost:** CPU, about 1–1.5 weeks of code. Fits take minutes to hours.

**Bundle B: "Right environment at the right time."** Method 5 (on-disk lagged members, NMEP, f02→f04 trends, structured per-segment weights) + 7 + method 1 Tier B as a per-segment ingredient.
- Targets W3 and W5.
- **Data:** on disk.
- **Test:** Spearman(p60, p180) at most 0.95, AP at 180 min up with a CI above 0, per-segment trigger weights decreasing.
- **Cost:** CPU, about 1 week.
- **Interaction with A:** both can share the spline curves. Run A and B as separate registered arms before merging, so each mechanism metric can be read cleanly.

**Bundle C: "More and better-defined positives"** (label-changing). Near-miss and blowing-snow diagnostics first (hours). Then **either** 3 (if the near-miss share is large) **or** 4 (if the blowing-snow share is large), never both at once, plus 8's stratified hard-negative days and noisy-positive likelihood.
- Targets W4, W1 and W2.
- **Needs:** a dated notebook entry, both-version results, and Colab HRRR extraction for the extra days.
- **Test:** per sections 3, 4 and 8. The strict-target AP is always the primary score.
- **Cost:** about 1–2 weeks plus Colab sessions.

**Bundle D (deferred): "Radar nowcast blend."** Method 6 + 5.
- Do it only if Bundle A shows the approaching-line signal matters (α > 0) **and** the station network misses lines between stations, judged by the share of second-station onsets with no upstream METAR source.
- **Needs:** about 13,700 new radar frames, a measured composite latency, and a mandatory station-strict masked score.
- **Cost:** about 2 weeks of code plus 10–20 h of throttled downloading.

**Schedule note.** The model freeze target (2026-12-15) and the live model are unaffected: all bundles are retrospective. If time is short, keep the plan's cut order, which already lists weak-supervision labels and extra regions before core work. Bundle A gives the most interview-defensible physics ("lift, propagation, monotone ingredients") for the least cost.

### Gaps
- No pair has been tested together. The matrix is a mechanism-based prior, and real interactions could differ, for example if lift and upstream signals turn out collinear on line days.
- Round-3 v3 lead-matched results (relevant to Bundle B's baseline) were not read here.
- Cost figures are estimates: no per-file HRRR timing or radar-frame size was measured in this session.
