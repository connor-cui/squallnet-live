# Runner for results/challengers/protocol.md (AI-assisted (Claude), 2026-12-02).
# Code: commit 94cdca6. Stages are provisional (200 resamples); the final
# decision run covers the fixed family (2,000 resamples).
import os, sys, time, subprocess
sys.path.insert(0, r"D:\Connor's_Drive\squallnet-live\src")
os.chdir(r"D:\Connor's_Drive\squallnet-live")
from squallnet import challenger  # noqa: E402

log = lambda m: print(time.strftime("%H:%M:%S"), m, flush=True)
log("code: " + subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    + (" (dirty)" if subprocess.run(["git", "status", "--porcelain", "src"], capture_output=True, text=True).stdout.strip() else ""))
frames = challenger.load_frames()
stages = [("s0_seednoise", ["v1#1", "v1@2"]),
          ("s1_lgbm", ["lgbm_default", "lgbm_tuned", "lgbm_mono"]),
          ("s2_pw1", ["v1_pw1"]),
          ("s3_negbag", ["v1_negbag5"]),
          ("s4_seeds", ["v1@5"])]
for tag, names in stages:
    t0 = time.time()
    try:
        challenger.compare(names, frames=frames, tag=tag, log=log, n_boot=200)
        log(f"stage {tag} done in {(time.time() - t0) / 60:.0f} min")
    except Exception as e:  # a crashed candidate is reported as crashed (protocol 3)
        log(f"stage {tag} CRASHED: {e!r}")
names = [n for n in ["v1#1", *challenger.PROTOCOL_FAMILY, "lgbm_default"]
         if challenger.is_cached(challenger._parse(n)[0], frames, challenger._parse(n)[1])]
log(f"decision run over fully fitted members: {names}")
challenger.compare(names, frames=frames, tag="all", log=log, n_boot=2000, decision_run=True)
log("ALL DONE")
