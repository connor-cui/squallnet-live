# Holdout 2025-26 preparation, part A (AI-assisted (Claude), 2026-12-02).
# Runs the README's documented holdout commands in order, one network request at a
# time. Holdout outputs print no counts on purpose; nothing here is looked at.
# Run with python -I (downloaded files are untrusted data).
import os, sys, time, traceback
SRC = r"D:\Connor's_Drive\squallnet-live\src"
sys.path.insert(0, SRC)
os.chdir(r"D:\Connor's_Drive\squallnet-live")
from squallnet.cli import main  # noqa: E402

STEPS = [
    ["download", "--winters", "2025"],               # completeness check: skips cached station-months
    ["metar-download", "--winters", "2025"],
    ["sqw-download", "--winters", "2025", "--holdout"],
    ["catalog", "--holdout"],
    ["radar-label", "--holdout"],
    ["lake-tasks", "--holdout"],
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
print(time.strftime("%H:%M:%S"), "PART A DONE", flush=True)
