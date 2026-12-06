# Holdout 2025-26 preparation, part B (AI-assisted (Claude), 2026-12-02).
# After part A: lake HRRR -> lake temperatures -> final (frozen) lake rule -> day
# sample (seed 20261202, fixed before anything is seen; 40 non-event days as in
# training) -> HRRR tasks -> HRRR extraction (resumable) -> features.
# Stops before holdout-score: the one-time scoring is Connor's moment.
# Usage: python -I holdout_chain_b.py [workers]
import os, sys, time, traceback
sys.path.insert(0, r"D:\Connor's_Drive\squallnet-live\src")
os.chdir(r"D:\Connor's_Drive\squallnet-live")
from squallnet.cli import main  # noqa: E402

W = sys.argv[1] if len(sys.argv) > 1 else "3"
H = "data/holdout_2025_26"
STEPS = [
    ["hrrr-extract", "--holdout", "--tasks", "lake_hrrr_tasks.csv", "--workers", "2"],
    ["lake-temps-hrrr", "--holdout"],
    ["lake-final", "--holdout", "--lake-temps", f"{H}/lake_temps_hrrr.csv"],
    ["sample-days", "--holdout", "--seed", "20261202"],
    ["hrrr-tasks", "--holdout"],
    ["hrrr-extract", "--holdout", "--tasks", "hrrr_tasks.csv", "--workers", W],
    ["hrrr-extract", "--holdout", "--tasks", "hrrr_tasks.csv", "--workers", "2"],   # retry pass for failures
    ["build-features", "--holdout"],
]
for argv in STEPS:
    t0 = time.time()
    print(time.strftime("%H:%M:%S"), "START", " ".join(argv), flush=True)
    try:
        main(argv)
    except SystemExit as e:
        if e.code not in (None, 0):
            print(time.strftime("%H:%M:%S"), "STOPPED at", argv, "exit", e.code, flush=True); sys.exit(1)
    except Exception:
        traceback.print_exc(); print(time.strftime("%H:%M:%S"), "CRASHED at", argv, flush=True); sys.exit(1)
    print(time.strftime("%H:%M:%S"), f"DONE {argv[0]} in {(time.time() - t0) / 60:.1f} min", flush=True)
print(time.strftime("%H:%M:%S"), "PART B DONE (holdout features built; not scored)", flush=True)
