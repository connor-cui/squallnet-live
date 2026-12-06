# Diagnostic panel + challenger decision run (AI-assisted (Claude), 2026-12-02).
# Development winters only (challenger.py refuses holdout/live). Cached fits only.
import json, os, sys, time, subprocess
sys.path.insert(0, r"D:\Connor's_Drive\squallnet-live\src")
os.chdir(r"D:\Connor's_Drive\squallnet-live")
import numpy as np, pandas as pd  # noqa: E402
from squallnet import challenger, diagnostics as dg, config  # noqa: E402
from squallnet.evaluate import methods  # noqa: E402

log = lambda m: print(time.strftime("%H:%M:%S"), m, flush=True)
sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
log("code: " + sha)
frames = challenger.load_frames()
cat = pd.read_parquet(config.PROCESSED / "catalog_final.parquet")
cat = cat[cat["winter"].isin(challenger.DEV_WINTERS)]
CANDS = ["v1", "v1#1", "v1@2", "lgbm_default", "lgbm_tuned", "lgbm_mono", "v1_pw1", "v1_negbag5"]
base = challenger.baseline_frame(frames)
base["tau_min"] = pd.concat([frames[w]["tau_min"] for w in sorted(frames)], ignore_index=True).to_numpy()
for n in CANDS:
    b, sd = challenger._parse(n)
    if not challenger.is_cached(b, frames, sd):
        log(f"{n}: not fully fitted, skipped"); continue
    o = challenger.oof_predictions(b, frames, sd, log=log)
    assert (o["station"].to_numpy() == base["station"].to_numpy()).all()
    for h in dg.HORIZONS:
        base[f"{n}_p{h}"] = o[f"p{h}"].to_numpy()
del frames
for k in ("ssp", "hrrr_vis", "hrrr_vis_n10", "hrrr_vis_n25", "persistence"):
    for h in (60, 180):
        base[f"{k}_s{h}"] = base[methods(horizon=h)[k]]
# same rows as the challenger comparison: every baseline present
need = [f"{k}_s{h}" for k in ("ssp", "hrrr_vis", "hrrr_vis_n10", "hrrr_vis_n25", "persistence") for h in (60, 180)]
df = base.dropna(subset=need).reset_index(drop=True)
log(f"rows {len(df)}, onsets60 {df.loc[df.y_60 == 1, 'weight'].sum():.0f}")
res = {"run_note": "development winters 2020-2024, leave-one-winter-out, calibrated (Platt) out-of-fold",
       "code": sha, "rows": len(df), "methods": {}}
for n in CANDS:
    if f"{n}_p60" not in df:
        continue
    t0 = time.time()
    res["methods"][n] = dg.method_panel(df, n + "_p{h}", cat)
    log(f"{n} panel in {time.time() - t0:.0f} s")
for k in ("ssp", "hrrr_vis", "hrrr_vis_n10", "hrrr_vis_n25", "persistence"):
    res["methods"][k] = dg.method_panel(df, k + "_s{h}", cat, calibrated=False)
    log(f"{k} panel done")
out = config.RESULTS / "diagnostics"
out.mkdir(parents=True, exist_ok=True)
(out / "panel_dev.json").write_text(json.dumps(res, indent=2, default=float))
log(f"-> {out / 'panel_dev.json'}")

if "--no-decision" not in sys.argv:
    del df, base
    frames = challenger.load_frames()
    names = [n for n in ["v1#1", *challenger.PROTOCOL_FAMILY, "lgbm_default"]
             if challenger.is_cached(challenger._parse(n)[0], frames, challenger._parse(n)[1])]
    log(f"decision run over fully fitted members: {names}")
    challenger.compare(names, frames=frames, tag="all", log=log, n_boot=2000, decision_run=True)
log("ALL DONE")
