# Smoke check of the new model code on real development data (shapes and crashes only).
# AI-assisted (Claude), 2026-12-06. No skill number is printed or saved; not a result.
import sys, time, os
sys.path.insert(0, r"D:\Connor's_Drive\squallnet-live\src")
os.chdir(r"D:\Connor's_Drive\squallnet-live")
import numpy as np, pandas as pd
from squallnet import challenger, hybrid, splinehazard as sh

fr = challenger.load_frames()
# 1. stack from the real cache (no refits): parameters only
t0 = time.time()
raw = {n: hybrid.cached_fold_raw(n, fr) for n in ("v1", "lgbm_tuned")}
oof, params = hybrid.stack_oof(raw, fr, "logistic_stack")
print(f"stack: {len(oof)} rows, {len(params)} folds, finite p60 share {np.isfinite(oof.p60).mean():.3f}, "
      f"slopes >= 0: {all(min(p['params'][60]['beta'][1:3]) >= 0 for p in params)} ({time.time() - t0:.0f} s)")
# 2. small real slices for fitting code paths
rng = np.random.default_rng(0)
def sl(w, n):
    d = fr[w]
    return d.iloc[np.sort(rng.choice(len(d), min(n, len(d)), replace=False))].reset_index(drop=True)
tr = pd.concat([sl(2020, 60000), sl(2021, 60000)], ignore_index=True)
va = sl(2022, 40000)
t0 = time.time()
m = sh.fit_spline(tr, va, sh.SplineConfig(epochs=2, patience=2), log=lambda *_: None)
p = m.predict(va)
print(f"spline: preds finite {np.isfinite(p.to_numpy()).all()}, effective basis "
      f"{ {k: m.effective_basis(k) for k in m.cfg.ingredients} } ({time.time() - t0:.0f} s)")
t0 = time.time()
g = hybrid.PhysicsOffsetGBM(offset="ssp").fit(tr, va)
q = g.predict(va)
print(f"offset gbm (ssp): preds finite {np.isfinite(q.to_numpy()).all()}, prior slopes "
      f"{ {h: [round(x, 3) for x in g.prior.coef[h][1:]] for h in (60, 180)} } ({time.time() - t0:.0f} s)")
