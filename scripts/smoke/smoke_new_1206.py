# Smoke check on ONE development day (2021 winter), to find bugs on real formats.
# AI-assisted (Claude), 2026-12-06. Output is not a result and is not saved.
import sys, time
sys.path.insert(0, r"D:\Connor's_Drive\squallnet-live\src")
import os
os.chdir(r"D:\Connor's_Drive\squallnet-live")
import numpy as np, pandas as pd
from squallnet import config, features_xn as xn, newfeatures as nf
from squallnet.pipeline import features_path, load_hrrr_points, load_metars

W = 2021
days = pd.read_csv(config.PROCESSED / "day_sample.csv", parse_dates=["day"])
day = days[(days.winter == W) & days.event_day].day.iloc[0]
day = pd.Timestamp(day).tz_convert("UTC") if pd.Timestamp(day).tzinfo else pd.Timestamp(day, tz="UTC")
print("day", day.date())
st_all = pd.read_csv(config.PROCESSED / "stations_v1.csv")
st = st_all[st_all.covers_study]
cycles = pd.date_range(day - pd.Timedelta(hours=4), day + pd.Timedelta(hours=23), freq="h")
files = [config.RAW_HRRR / f"hrrr_w{W}_{c:%Y%m%d%H}_f{fh:02d}.parquet" for c in cycles for fh in (1, 2, 3, 4)]
files = [f for f in files if f.exists()]
print("hrrr files", len(files))
t0 = time.time()
pts = load_hrrr_points(files)
obs = load_metars(st.station, W)
print(f"loaded in {time.time() - t0:.0f} s; stations with metars {len(obs)}")
df = pd.read_parquet(features_path(W))
rows = df[pd.to_datetime(df.issue, utc=True).dt.normalize() == day].reset_index(drop=True)
print("feature rows that day", len(rows))
t0 = time.time()
new = nf.build_rows(rows, st, obs, pts)
print(f"newfeatures in {time.time() - t0:.0f} s, shape {new.shape}")
print(new[nf.NEW_COLS].notna().mean().round(2).to_string())
print(new[["up_tt_src_n", "lift_div_obs", "lift_fgen850", "lift_gradT850", "lag_ssp_mean_s60", "ssp_trend_f1_f3"]].describe().round(3).to_string())
t0 = time.time()
grid, n_new = xn.grid_rows([day], st, obs, pts, have=rows[xn.GRID_COLS])
reg = xn.regime_for_rows(rows, grid, st_all)
print(f"features_xn grid {len(grid)} rows, rebuilt {n_new}, in {time.time() - t0:.0f} s; regime non-missing {reg.notna().mean().mean():.2f}")
# consistency: rows kept by the filter must have the same grid inputs as the feature file
chk = rows[xn.GRID_COLS].merge(grid, on=["station", "issue"], suffixes=("", "_g"))
print("kept rows matched in grid:", len(chk), "of", len(rows))
