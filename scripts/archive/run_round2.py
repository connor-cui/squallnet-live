# Round 2 of results/challengers/protocol.md (section 7). AI-assisted (Claude), 2026-12-02.
# Waits for run_diagnostics.py (memory), then fits the five fixes leave-one-winter-out,
# runs the round-2 decision run (2,000 resamples) and the diagnostic panel for them.
import json, os, sys, time, subprocess
sys.path.insert(0, r"D:\Connor's_Drive\squallnet-live\src")
os.chdir(r"D:\Connor's_Drive\squallnet-live")
log = lambda m: print(time.strftime("%H:%M:%S"), m, flush=True)
DIAG_LOG = r"D:\claude\scratch\run_diagnostics.log"
while True:
    txt = open(DIAG_LOG, encoding="utf-8", errors="replace").read() if os.path.exists(DIAG_LOG) else ""
    busy = "run_diagnostics.py" in subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ForEach-Object { $_.CommandLine }"],
        capture_output=True, text=True).stdout
    if "ALL DONE" in txt or not busy:
        break
    time.sleep(60)
from squallnet import challenger, diagnostics as dg, config  # noqa: E402
import pandas as pd  # noqa: E402
log("code: " + subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    + (" (dirty)" if subprocess.run(["git", "status", "--porcelain", "src"], capture_output=True, text=True).stdout.strip() else ""))
frames = challenger.load_frames()
ORDER = ["v2_full", "v2_seg", "v2_pw1_fix", "v2_pw1_wd", "v2_prior"]
assert set(ORDER) == set(challenger.ROUND2)
for n in ORDER:
    t0 = time.time()
    try:
        challenger.compare([n], frames=frames, tag=f"r2_{n}", log=log, n_boot=200,
                           family=tuple(challenger.ROUND2))
        log(f"stage {n} done in {(time.time() - t0) / 60:.0f} min")
    except Exception as e:
        log(f"stage {n} CRASHED: {e!r}")
names = ["v1#1"] + [n for n in ORDER if challenger.is_cached(n, frames, (0,))]
log(f"round-2 decision run over fitted members: {names}")
challenger.compare(names, frames=frames, tag="round2", log=log, n_boot=2000, decision_run=True,
                   family=tuple(challenger.ROUND2))
# diagnostic panel for the round-2 candidates (same code and rows as panel_dev.json)
from squallnet.evaluate import methods  # noqa: E402
cat = pd.read_parquet(config.PROCESSED / "catalog_final.parquet")
cat = cat[cat["winter"].isin(challenger.DEV_WINTERS)]
base = challenger.baseline_frame(frames)
base["tau_min"] = pd.concat([frames[w]["tau_min"] for w in sorted(frames)], ignore_index=True).to_numpy()
for n in names[1:]:
    o = challenger.oof_predictions(n, frames, (0,), log=log)
    for h in dg.HORIZONS:
        base[f"{n}_p{h}"] = o[f"p{h}"].to_numpy()
need = [methods(horizon=h)[k] for k in ("ssp", "hrrr_vis", "hrrr_vis_n10", "hrrr_vis_n25", "persistence") for h in (60, 180)]
df = base.dropna(subset=need).reset_index(drop=True)
res = {"run_note": "round 2, development winters, same rows as panel_dev.json", "rows": len(df), "methods": {}}
for n in names[1:]:
    res["methods"][n] = dg.method_panel(df, n + "_p{h}", cat)
    log(f"{n} panel done")
(config.RESULTS / "diagnostics" / "panel_round2.json").write_text(json.dumps(res, indent=2, default=float))
log("ALL DONE")
