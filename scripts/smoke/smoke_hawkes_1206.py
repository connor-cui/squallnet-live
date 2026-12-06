# Hawkes layer on ONE real development day (format check only; no number reported). AI-assisted (Claude), 2026-12-06.
import sys, os
sys.path.insert(0, r"D:\Connor's_Drive\squallnet-live\src")
os.chdir(r"D:\Connor's_Drive\squallnet-live")
import numpy as np, pandas as pd
from squallnet import challenger, config, hawkes as hk, newfeatures as nf
from squallnet.pipeline import load_hrrr_points, load_metars
W, day = 2021, pd.Timestamp("2021-11-12", tz="UTC")
fr = challenger.load_frames()
oof = challenger.oof_predictions("v1", fr, (0,), log=lambda *_: None)
allrows = pd.concat([fr[w] for w in sorted(fr)], ignore_index=True)
sel = (pd.to_datetime(allrows.issue, utc=True).dt.normalize() == day).to_numpy()
rows = allrows[sel].reset_index(drop=True)
st = pd.read_csv(config.PROCESSED / "stations_v1.csv"); st = st[st.covers_study]
cycles = pd.date_range(day - pd.Timedelta(hours=4), day + pd.Timedelta(hours=23), freq="h")
files = [f for f in (config.RAW_HRRR / f"hrrr_w{W}_{c:%Y%m%d%H}_f{fh:02d}.parquet" for c in cycles for fh in (1, 2, 3, 4)) if f.exists()]
new = nf.build_rows(rows, st, load_metars(st.station, W), load_hrrr_points(files))
d = pd.concat([rows, new], axis=1)
P = oof.loc[sel, [f"p{h}" for h in hk.HZ]].to_numpy(float)
print("rows", len(d), "rows with usable sources", int(hk.has_sources(d).sum()))
f = hk.fit(d, P)
print("fit keys", sorted(f), "converged", f["converged"], "parameters within bounds",
      0 <= f["alpha"] <= 50 and 0.3 <= f["s"] <= 3 and 10 <= f["sigma"] <= 120)
adj = hk.apply(d, P, f)
print("adjusted finite", np.isfinite(adj).all(), "never below base", bool((adj >= P - 1e-12).all()))
