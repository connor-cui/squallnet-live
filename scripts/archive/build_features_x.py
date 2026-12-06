# Build extended features for the development winters (AI-assisted (Claude), 2026-12-02).
import os, sys, time
sys.path.insert(0, r"D:\Connor's_Drive\squallnet-live\src")
os.chdir(r"D:\Connor's_Drive\squallnet-live")
import numpy as np
from squallnet import features_x as fx
log = lambda m: print(time.strftime("%H:%M:%S"), m, flush=True)
for w in (2020, 2021, 2022, 2023, 2024):
    fx.build_winter(w, log=log)
    d = fx.load_with_x(w)
    for a, b in (("instability", "instability_f2"), ("rh_0_2km", "rh_0_2km_f2"), ("tw2_c", "tw2_c_f2")):
        m = d[a].notna() & d[b].notna()
        log(f"{w} check {a} vs {b}: {m.mean():.3f} both present, max abs diff {np.abs(d.loc[m, a] - d.loc[m, b]).max():.2e}")
    log(f"{w} regime non-missing {d[fx.REGIME_COLS].notna().mean().round(3).to_dict()}")
log("DONE")
