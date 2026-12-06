# Round 3 resume (decision run, panel, blend; all fits cached) of results/challengers/protocol.md (section 9). AI-assisted (Claude), 2026-12-02.
import json, os, sys, time, subprocess
sys.path.insert(0, r"D:\Connor's_Drive\squallnet-live\src")
os.chdir(r"D:\Connor's_Drive\squallnet-live")
log = lambda m: print(time.strftime("%H:%M:%S"), m, flush=True)
BUILD_LOG = r"D:\claude\scratch\build_features_x.log"
while False and "DONE" not in (open(BUILD_LOG, encoding="utf-8", errors="replace").read() if os.path.exists(BUILD_LOG) else ""):
    time.sleep(60)
import numpy as np, pandas as pd  # noqa: E402
from squallnet import challenger, diagnostics as dg, config  # noqa: E402
from squallnet.evaluate import average_precision, ci, methods  # noqa: E402
log("code: " + subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    + (" (dirty)" if subprocess.run(["git", "status", "--porcelain", "src"], capture_output=True, text=True).stdout.strip() else ""))
frames = challenger.load_frames()   # base frames: every round-3 fit is cached and the cache key ignores the extended columns
FAM = challenger.ROUND3_FAMILY
names = ["v1#1"] + [n for n in [*FAM, "lgbm_add_x", "lgbm_tuned", "lgbm_mono"]
                    if challenger.is_cached(challenger._parse(n)[0], frames, challenger._parse(n)[1])]
log(f"round-3 decision run over fitted members: {names}")
assert len(names) == 8, f"cache miss, refusing to refit: {names}"
challenger.compare(names, frames=frames, tag="round3", log=log, n_boot=2000, decision_run=True, family=FAM)

# diagnostic panel + blend (same rows as compare)
cat = pd.read_parquet(config.PROCESSED / "catalog_final.parquet")
cat = cat[cat["winter"].isin(challenger.DEV_WINTERS)]
base = challenger.baseline_frame(frames)
base["tau_min"] = pd.concat([frames[w]["tau_min"] for w in sorted(frames)], ignore_index=True).to_numpy()
cands = [n for n in ["v1", "lgbm_tuned", "lgbm_mono", "lgbm_x", "lgbm_mono_x", "lgbm_add_x", "lgbm_aux_x", "v3@3"]
         if challenger.is_cached(challenger._parse(n)[0], frames, challenger._parse(n)[1])]
for n in cands:
    b, sd = challenger._parse(n)
    o = challenger.oof_predictions(b, frames, sd, log=log)
    for h in dg.HORIZONS:
        base[f"{n}_p{h}"] = o[f"p{h}"].to_numpy()
del frames
need = [methods(horizon=h)[k] for k in ("ssp", "hrrr_vis", "hrrr_vis_n10", "hrrr_vis_n25", "persistence") for h in (60, 180)]
df = base.dropna(subset=need).reset_index(drop=True)
res = {"run_note": "round 3, development winters, same rows as compare_round3", "rows": len(df), "methods": {}}
if "v3@3_p60" in df and "lgbm_mono_x_p60" in df:
    for h in dg.HORIZONS:
        df[f"blend_x_p{h}"] = 0.5 * (df[f"v3@3_p{h}"] + df[f"lgbm_mono_x_p{h}"])
    cands.append("blend_x")
for n in cands:
    res["methods"][n] = dg.method_panel(df, n + "_p{h}", cat)
    pw = {h: res["methods"][n][h]["per_winter"] for h in ("60", "180")}
    res["methods"][n]["per_winter_mean_ap"] = {h: float(np.mean([v["ap"] for k, v in pw[h].items() if k != "ap_spread"]))
                                              for h in pw}
    log(f"{n} panel done")
if "blend_x" in cands:
    res["blend_x_vs_v1"] = {}
    for h in (60, 180):
        fb = challenger.FastAPBootstrap(df, f"y_{h}", {"v1": f"v1_p{h}", "blend": f"blend_x_p{h}"})
        pt = fb.point(); dist = fb.run(2000, 0); diff = dist[:, 1] - dist[:, 0]
        won = sum(average_precision(g[f"blend_x_p{h}"], g[f"y_{h}"], g["weight"]) >
                  average_precision(g[f"v1_p{h}"], g[f"y_{h}"], g["weight"]) for _, g in df.groupby("winter"))
        res["blend_x_vs_v1"][str(h)] = {"ap_v1": float(pt[0]), "ap_blend": float(pt[1]), "minus_v1": float(pt[1] - pt[0]),
                                        "ci95": ci(diff), "p_one_sided_better": float(np.mean(diff <= 0)), "folds_won": int(won)}
        log(f"blend_x {h}: {res['blend_x_vs_v1'][str(h)]}")
res["vs_lgbm_tuned"] = {}
for n in [c for c in cands if c not in ("v1", "lgbm_tuned")]:
    res["vs_lgbm_tuned"][n] = {}
    for h in (60, 180):
        fb = challenger.FastAPBootstrap(df, f"y_{h}", {"ref": f"lgbm_tuned_p{h}", "c": f"{n}_p{h}"})
        pt = fb.point(); dist = fb.run(2000, 1); diff = dist[:, 1] - dist[:, 0]
        won = sum(average_precision(g[f"{n}_p{h}"], g[f"y_{h}"], g["weight"]) >
                  average_precision(g[f"lgbm_tuned_p{h}"], g[f"y_{h}"], g["weight"]) for _, g in df.groupby("winter"))
        res["vs_lgbm_tuned"][n][str(h)] = {"ap_lgbm_tuned": float(pt[0]), "ap": float(pt[1]), "minus_lgbm_tuned": float(pt[1] - pt[0]),
                                           "ci95": ci(diff), "p_one_sided_better": float(np.mean(diff <= 0)), "folds_won": int(won)}
        log(f"{n} vs lgbm_tuned {h}: {res['vs_lgbm_tuned'][n][str(h)]}")
(config.RESULTS / "diagnostics" / "panel_round3.json").write_text(json.dumps(res, indent=2, default=float))
log("ALL DONE")
