# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Stage 2 pipeline (Connor runs every step on real data; README "Stage 2").

Order (revised after the Stage 2 audit, so the final label exists before the
day sample is drawn):
  1. lake-tasks   -> HRRR files at the usable cycle for every provisional
                     lake-effect onset (Colab)
  2. lake-final   -> apply the final lake rule, write catalog_final.parquet
                     with a new label_version; FREEZE the label here
  3. sample-days  -> event days (from the FINAL label) + sampled other days
  4. hrrr-tasks   -> HRRR files for the sampled days (Colab)
  5. metar-download, build-features (per winter), train, g2-report
The holdout winter (2025-26) is refused everywhere here unless the single
final scoring run passes allow_holdout=True.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import pickle
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, dataset, features, hrrr
from .obs import check_spacing, from_iem_csv

METAR_DIR = config.DATA / "raw" / "metar"


def _guard(winters, allow_holdout=False):
    if not allow_holdout:
        config.assert_not_holdout(winters)


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------- final lake rule ---------------------------------------------------
def lake_tasks(catalog: pd.DataFrame) -> pd.DataFrame:
    """HRRR f01 at the usable cycle for each provisional lake-effect onset
    (onsets before HRRR v4 can't be checked and keep the provisional class)."""
    rows = []
    for on in pd.to_datetime(catalog.loc[catalog["lake_effect"].astype(bool), "onset"], utc=True):
        if not hrrr.has_v4_cycle(on.to_pydatetime()):
            continue
        c = pd.Timestamp(hrrr.usable_cycle(on.to_pydatetime()))
        rows.append({"winter": config.winter_of(on.to_pydatetime()), "cycle": c, "fh": 1,
                     "url": hrrr.sfc_url(c.to_pydatetime(), 1),
                     "out": f"lake_{c:%Y%m%d%H}_f01.parquet"})
    return pd.DataFrame(rows, columns=["winter", "cycle", "fh", "url", "out"]).drop_duplicates("out")


def lake_final(catalog: pd.DataFrame, lake_points: pd.DataFrame, lake_temps: pd.DataFrame,
               sector_table: pd.DataFrame) -> pd.DataFrame:
    """lake_points: HRRR rows from lake_tasks (station, cycle, TMP:850 mb ...).
    lake_temps: columns date, lake, temp_c (e.g. GLSEA daily lake means).
    sector_table: from lakes.sector_table (with a `lakes` column)."""
    from .lakefinal import apply_final_rule
    cat = catalog.copy()
    on = pd.to_datetime(cat["onset"], utc=True)
    pts = lake_points.copy()
    pts["cycle"] = pd.to_datetime(pts["cycle"], utc=True)
    if "fh" in pts:          # same input as training: forecast hour 1 of the usable cycle
        pts = pts[pts["fh"] == 1]
    # Colab lake files carry raw GRIB fields (K); live archives carry t850_c (degC)
    t850_col = pts["t850_c"] if "t850_c" in pts else pts["TMP:850 mb"] - 273.15
    t850 = dict(zip(zip(pts["station"], pts["cycle"]), t850_col))
    lt = lake_temps.assign(date=pd.to_datetime(lake_temps["date"]).dt.date)
    lt = lt.set_index(["date", "lake"])["temp_c"]
    lakes_of = {r.station: json.loads(r.lakes) if isinstance(r.lakes, str) else []
                for r in sector_table.itertuples(index=False)} if "lakes" in sector_table else {}
    t_list, l_list = [], []
    for s, t, lk in zip(cat["station"], on, cat["lake_effect"].astype(bool)):
        if not lk or not hrrr.has_v4_cycle(t.to_pydatetime()):
            t_list.append(np.nan); l_list.append(np.nan); continue
        c = pd.Timestamp(hrrr.usable_cycle(t.to_pydatetime()))
        t_list.append(t850.get((s, c), np.nan))
        # an onset soon after 00 UTC uses the previous day's cycle, so fall back one day
        # (lake temperature changes slowly). AI-assisted (Claude), 2026-11-27.
        temps = [_lake_temp(lt, t.date(), name) for name in lakes_of.get(s, [])]
        l_list.append(np.nanmax(temps) if temps and not np.all(np.isnan(temps)) else np.nan)
    out = apply_final_rule(cat, pd.Series(t_list, index=cat.index), pd.Series(l_list, index=cat.index))
    out["label_version_provisional"] = cat["label_version"]
    out["label_version"] = final_label_version(sorted(cat["label_version"].unique()))
    d = hashlib.sha256()             # the inputs this winter used (differs per winter by design)
    d.update(pd.Series(t_list).round(3).to_csv(index=False).encode())
    d.update(pd.Series(l_list).round(3).to_csv(index=False).encode())
    out["lake_inputs_sha"] = d.hexdigest()[:12]
    return out


def _lake_temp(lt: pd.Series, day, lake: str) -> float:
    v = lt.get((day, lake), np.nan)
    return lt.get((day - pd.Timedelta(days=1).to_pytimedelta(), lake), np.nan) if np.isnan(v) else v


# AI-assisted (Claude), 2026-11-27, see ai_log.md
HRRR_LAKE_PRODUCT = ("HRRR wrfsfc f01 TMP:surface, mean over the lake_points lattice minus fixed land "
                     "points; ice (ICEC>=0.5, or LAND=1 at a point that is water in other files) counts as 0 C")


def static_land_points(rows: pd.DataFrame, lake_pts: pd.DataFrame) -> list[str]:
    """Lattice points HRRR marks as land in EVERY file (islands, shore). HRRR's
    LAND field also turns to 1 over ice-covered water (seen 2026-11-27: 535 of
    608 points flip, more often in Jan-Mar, never together with ICEC >= 0.5),
    so only points that are land in every file are treated as land. Computed
    once on the training files and saved, so every winter uses the same list."""
    r = rows[rows["station"].isin(lake_pts["station"])]
    g = r.groupby("station")["LAND:surface"].min()
    return sorted(g[g >= 0.5].index)


def lake_temps_from_hrrr(rows: pd.DataFrame, lake_pts: pd.DataFrame, land: list[str]) -> pd.DataFrame:
    """Lake surface temperature per (date, lake) from the lake-point rows of the
    lake HRRR files, in the same layout as the GLSEA table (date, lake, temp_c).
    Used because GLSEA's server was unreachable (2026-11-27). Ice counts as 0 C,
    the water temperature under ice, as a lake-mean analysis reports it."""
    r = rows[rows["station"].isin(lake_pts["station"]) & ~rows["station"].isin(land)].copy()
    if "fh" in r:
        r = r[r["fh"] == 1]
    r = r.merge(lake_pts[["station", "lake"]], on="station")
    ice = (r["ICEC:surface"] >= 0.5) | (r["LAND:surface"] >= 0.5)
    r["temp_c"] = np.where(ice, 0.0, r["TMP:surface"] - 273.15)
    r["ice"] = ice.astype(float)
    r["date"] = pd.to_datetime(r["cycle"], utc=True).dt.strftime("%Y-%m-%d")
    out = r.groupby(["date", "lake"]).agg(temp_c=("temp_c", "mean"), ice_frac=("ice", "mean"),
                                         n_points=("temp_c", "size")).reset_index()
    out["temp_c"] = out["temp_c"].round(3)
    out["product"] = HRRR_LAKE_PRODUCT
    return out


def final_label_version(provisional_versions) -> str:
    """Identity of the FINAL label DEFINITION: the provisional label (params,
    code, visibility calibration, lake sectors) plus the final lake rule's code
    and threshold. The same for every winter labeled with the frozen label."""
    import inspect
    from . import lakefinal
    h = hashlib.sha256()
    h.update(str(list(provisional_versions)).encode())
    h.update(inspect.getsource(lakefinal).encode())
    h.update(repr(lakefinal.LAKE_850_DT_C).encode())
    return "final-" + h.hexdigest()[:12]


# ---------- day sample and HRRR tasks ---------------------------------------
def make_day_sample(catalog: pd.DataFrame, winters, n_nonevent: int, seed: int,
                    allow_holdout: bool = False, coverage: pd.DataFrame | None = None) -> pd.DataFrame:
    _guard(winters, allow_holdout)
    if not str(catalog["label_version"].iloc[0]).startswith("final-"):
        raise ValueError("sample days only from the FINAL label (run lake-final first)")
    return pd.concat([dataset.sample_days(catalog, w, n_nonevent, seed + w, coverage) for w in winters],
                     ignore_index=True)


def hrrr_tasks(days: pd.DataFrame, fhs=hrrr.FORECAST_HOURS) -> pd.DataFrame:
    """One row per (cycle, fh) needed: each issue at HH:20 uses cycle HH-1."""
    rows = []
    for d, w in zip(pd.to_datetime(days["day"], utc=True), days["winter"]):
        for issue in features.issue_times(d):
            c = pd.Timestamp(hrrr.usable_cycle(issue.to_pydatetime()))
            for fh in fhs:
                rows.append({"winter": int(w), "cycle": c, "fh": fh,
                             "url": hrrr.sfc_url(c.to_pydatetime(), fh),
                             "out": f"hrrr_w{int(w)}_{c:%Y%m%d%H}_f{fh:02d}.parquet"})
    return pd.DataFrame(rows).drop_duplicates(["cycle", "fh"]).sort_values(["cycle", "fh"]).reset_index(drop=True)


# ---------- inputs -----------------------------------------------------------
def metar_path(station: str, winter: int) -> Path:
    """Holdout-winter METARs live in data/holdout_2025_26/metar/, apart from training files."""
    if winter in config.SPLITS["holdout"]:
        return config.HOLDOUT / "metar" / f"{station}_{winter}.csv.gz"
    return METAR_DIR / f"{station}_{winter}.csv.gz"


def load_metars(stations, winter: int) -> dict:
    out = {}
    for s in stations:
        p = metar_path(s, winter)
        if p.exists():
            with gzip.open(p, "rt") as f:
                o = from_iem_csv(f.read())
            check_spacing(o)
            out[s] = o
    return out


def load_hrrr_points(paths) -> pd.DataFrame:
    """Parquet files from the Colab notebook -> one frame with ingredients."""
    raw = pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True)
    for c in ("cycle", "valid"):
        raw[c] = pd.to_datetime(raw[c], utc=True)
    ing = hrrr.ingredients_frame(raw)
    return pd.concat([raw[["station", "cycle", "fh", "valid"]], ing], axis=1)


# ---------- features ---------------------------------------------------------
def build_features(winter: int, days: pd.DataFrame, catalog: pd.DataFrame, stations: pd.DataFrame,
                   obs_by_station: dict, hrrr_points: pd.DataFrame, coverage: pd.DataFrame | None = None,
                   allow_holdout: bool = False) -> pd.DataFrame:
    _guard([winter], allow_holdout)
    days = days[days["winter"] == winter]
    nbrs = features.neighbors_table(stations)
    pts = features.group_points(hrrr_points)
    frames = []      # one compact frame per day, not one dict per row (~1.7 KB each; Stage-1b audit)
    for d in days.itertuples(index=False):
        rows = []
        for issue in features.issue_times(pd.Timestamp(d.day)):
            of = features.obs_features_at(issue, obs_by_station)
            for s in stations["station"]:
                r = features.build_row(s, issue, obs_by_station, pts, nbrs, obs_feats=of)
                r.update(weight=d.weight, event_day=d.event_day, winter=winter)
                rows.append(r)
        day_df = dataset.targets(pd.DataFrame(rows), catalog, coverage=coverage)
        frames.append(day_df[~day_df["in_event"] & day_df["label_ok"]])
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def features_path(winter: int) -> Path:
    base = config.HOLDOUT if winter in config.SPLITS["holdout"] else config.PROCESSED
    return base / f"features_{winter}.parquet"


# ---------- training ---------------------------------------------------------
def train_all(cfg=None, seed: int = 0, log=print) -> dict:
    """Train SquallNet + LightGBM on train winters; early stopping and
    isotonic calibration on the calibration winter. Never touches 2024 or 2025."""
    from .evaluate import IsotonicCalibrator
    from .gbm import GBM
    from .model import ModelConfig, fit
    cfg = cfg or ModelConfig(seed=seed)
    paths = [features_path(w) for w in config.SPLITS["train"] + config.SPLITS["calibrate"]]
    tr = pd.concat([pd.read_parquet(p) for p in paths[:-1]], ignore_index=True)
    ca = pd.read_parquet(paths[-1])
    m = fit(tr, ca, cfg, log=log)
    g = GBM(seed=seed).fit(tr, ca)
    cal_m = IsotonicCalibrator().fit(m.predict(ca), ca)
    cal_g = IsotonicCalibrator().fit(g.predict(ca), ca)
    out = config.MODELS / f"v1_{datetime.now(timezone.utc):%Y%m%dT%H%M%S}"
    out.mkdir(parents=True, exist_ok=True)
    sha = m.save(out / "squallnet.pt")
    with open(out / "calibrators.pkl", "wb") as f:
        pickle.dump({"model": cal_m, "gbm": cal_g}, f)
    with open(out / "gbm.pkl", "wb") as f:
        pickle.dump(g, f)
    meta = {"squallnet_sha256": sha, "config": cfg.__dict__, "train_winters": config.SPLITS["train"],
            "calibration_winter": config.SPLITS["calibrate"], "n_train": len(tr), "n_calib": len(ca),
            "feature_files_sha256": {p.name: _sha(p) for p in paths}}
    (out / "meta.json").write_text(json.dumps(meta, indent=2, default=str))
    log(f"saved {out} (SquallNet sha256 {sha[:16]}...)")
    return {"dir": str(out), **meta}


def load_bundle(model_dir: Path):
    from .model import FittedModel
    m = FittedModel.load(Path(model_dir) / "squallnet.pt")
    with open(Path(model_dir) / "calibrators.pkl", "rb") as f:
        cals = pickle.load(f)
    with open(Path(model_dir) / "gbm.pkl", "rb") as f:
        g = pickle.load(f)
    return m, g, cals


def score_frame(df: pd.DataFrame, m, g, cals) -> pd.DataFrame:
    d = df.copy()
    pm = cals["model"].transform(m.predict(d))
    pg = cals["gbm"].transform(g.predict(d))
    for h in dataset.HORIZONS:
        d[f"model_p{h}"] = pm[f"p_{h}"].to_numpy()
        d[f"gbm_p{h}"] = pg[f"p_{h}"].to_numpy()
    d["ssp_score_1h"] = d["ssp_max_1h"]
    d["hrrr_vis_score_1h"] = -d["hrrr_vis_min_1h"]
    d["persist_score"] = -d["persist_vis_min_60"]
    return d


def g2_report(model_dir: Path, attempt: int, n_boot: int = 1000, seed: int = 0) -> dict:
    """Gate G2: at 60 min, thresholds from 2023-24 (max CSI), CSI on 2024-25.
    Refuses to overwrite an attempt (G2 allows at most two)."""
    from .evaluate import brier, diebold_mariano, g2_compare, lead_times
    if attempt not in (1, 2):
        raise SystemExit("G2 allows at most two attempts (stages.md)")
    out = config.RESULTS / "tables" / f"g2_attempt{attempt}.json"
    if out.exists():
        raise SystemExit(f"{out} exists: attempt {attempt} was already used. G2 allows two attempts.")
    m, g, cals = load_bundle(model_dir)
    cal_p = features_path(config.SPLITS["calibrate"][0])
    ev_p = features_path(config.SPLITS["g2_check"][0])
    ca = score_frame(pd.read_parquet(cal_p), m, g, cals)
    ev = score_frame(pd.read_parquet(ev_p), m, g, cals)
    scores = {"model": "model_p60", "ssp": "ssp_score_1h", "hrrr_vis": "hrrr_vis_score_1h",
              "persistence": "persist_score", "lightgbm": "gbm_p60"}
    res = g2_compare(ca, ev, scores, horizon=60, n_boot=n_boot, seed=seed)
    common = ev.dropna(subset=list(scores.values()))
    day = pd.to_datetime(common["issue"], utc=True).dt.normalize()
    res["brier_60"] = {k: brier(common[c], common["y_60"], common["weight"])
                       for k, c in (("model", "model_p60"), ("lightgbm", "gbm_p60"))}
    res["dm_brier_model_vs_lightgbm"] = diebold_mariano(
        (common["model_p60"] - common["y_60"]) ** 2, (common["gbm_p60"] - common["y_60"]) ** 2,
        day, common["weight"])
    lt = lead_times(common, "model_p180", res["thresholds_from_calibration"]["model"])
    res["model_lead_time_min"] = {"median_of_detected": float(lt.median()) if lt.notna().any() else None,
                                  "detected": int(lt.notna().sum()), "onsets": int(len(lt))}
    res["G2_pass_skill"] = bool(res["methods"]["ssp"]["model_beats_with_ci"]
                                and res["methods"]["hrrr_vis"]["model_beats_with_ci"])
    res.update(attempt=attempt, model_dir=str(model_dir),
               model_sha256=_sha(Path(model_dir) / "squallnet.pt"),
               feature_files_sha256={cal_p.name: _sha(cal_p), ev_p.name: _sha(ev_p)},
               run_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
               note=("G2 passes only if G2_pass_skill is true AND the leakage test "
                     "(pytest tests/test_features.py) passes; record both in notebook.md. "
                     "Lead time here uses the 60-min threshold on P(180 min) as a rough "
                     "first look; LAMP and NWS-warning comparisons are reported separately."))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2, default=str))
    return res
