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
    # Lake temperature from the SAME cycle as the 850 hPa value when the table has a
    # cycle column (HRRR lake points); a daily table (GLSEA) is read on the cycle's
    # date, never a later day. Audit fix (Claude), 2026-11-27: was a daily mean that
    # included cycles after the onset.
    by_cycle = "cycle" in lake_temps
    if by_cycle:
        lt = lake_temps.assign(cycle=pd.to_datetime(lake_temps["cycle"], utc=True)).set_index(["cycle", "lake"])["temp_c"]
    else:
        lt = lake_temps.assign(date=pd.to_datetime(lake_temps["date"]).dt.date).set_index(["date", "lake"])["temp_c"]
    lakes_of = {r.station: json.loads(r.lakes) if isinstance(r.lakes, str) else []
                for r in sector_table.itertuples(index=False)} if "lakes" in sector_table else {}
    t_list, l_list = [], []
    for s, t, lk in zip(cat["station"], on, cat["lake_effect"].astype(bool)):
        if not lk or not hrrr.has_v4_cycle(t.to_pydatetime()):
            t_list.append(np.nan); l_list.append(np.nan); continue
        c = pd.Timestamp(hrrr.usable_cycle(t.to_pydatetime()))
        t_list.append(t850.get((s, c), np.nan))
        key = c if by_cycle else c.date()
        # the warmest lake within the station's reach: lake effect needs one lake warm
        # enough (documented in results/stage2_lake_final.md)
        temps = [lt.get((key, name), np.nan) for name in lakes_of.get(s, [])]
        l_list.append(np.nanmax(temps) if temps and not np.all(np.isnan(temps)) else np.nan)
    out = apply_final_rule(cat, pd.Series(t_list, index=cat.index), pd.Series(l_list, index=cat.index))
    out["label_version_provisional"] = cat["label_version"]
    out["label_version"] = final_label_version(sorted(cat["label_version"].unique()))
    d = hashlib.sha256()             # the inputs this winter used (differs per winter by design)
    d.update(pd.Series(t_list).round(3).to_csv(index=False).encode())
    d.update(pd.Series(l_list).round(3).to_csv(index=False).encode())
    out["lake_inputs_sha"] = d.hexdigest()[:12]
    return out


# AI-assisted (Claude), 2026-11-27, see ai_log.md
HRRR_LAKE_PRODUCT = ("HRRR wrfsfc f01 TMP:surface at the usable cycle, mean over the lake_points lattice; "
                     "fixed land points left out; ice (ICEC>=0.5) counts as 0 C; water points with LAND=1 "
                     "(unknown model state) left out")


def static_land_points(rows: pd.DataFrame, lake_pts: pd.DataFrame) -> list[str]:
    """Lattice points HRRR marks as land in EVERY lake file (islands, shore).
    HRRR's LAND field also flips to 1 at many water points (535 of 608 points
    flip; never together with ICEC >= 0.5, and often at above-freezing
    temperatures, so it is not an ice flag). Made once from all 2020-21 to
    2024-25 lake files and saved, so every winter uses the same list."""
    r = rows[rows["station"].isin(lake_pts["station"])]
    g = r.groupby("station")["LAND:surface"].min()
    return sorted(g[g >= 0.5].index)


def lake_temps_from_hrrr(rows: pd.DataFrame, lake_pts: pd.DataFrame, land: list[str]) -> pd.DataFrame:
    """Lake surface temperature per (cycle, lake) from the lake-point rows of the
    lake HRRR files (f01). Used because GLSEA's server was unreachable
    (2026-11-27). Ice (ICEC >= 0.5) counts as 0 C, the water under the ice.
    A water point with LAND = 1 is in an unknown model state and is left out
    (audit 2026-11-27: those values reach 19.6 C, so they are not ice)."""
    r = rows[rows["station"].isin(lake_pts["station"]) & ~rows["station"].isin(land)].copy()
    if "fh" in r:
        r = r[r["fh"] == 1]
    r = r.merge(lake_pts[["station", "lake"]], on="station")
    unknown = r["LAND:surface"] >= 0.5
    ice = (r["ICEC:surface"] >= 0.5) & ~unknown
    r["temp_c"] = np.where(unknown, np.nan, np.where(ice, 0.0, r["TMP:surface"] - 273.15))
    r["ice"] = np.where(unknown, np.nan, ice.astype(float))
    r["unknown"] = unknown.astype(float)
    r["cycle"] = pd.to_datetime(r["cycle"], utc=True)
    out = r.groupby(["cycle", "lake"]).agg(temp_c=("temp_c", "mean"), ice_frac=("ice", "mean"),
                                          n_points=("temp_c", "count"),
                                          unknown_frac=("unknown", "mean")).reset_index()
    out["date"] = out["cycle"].dt.strftime("%Y-%m-%d")
    out["temp_c"] = out["temp_c"].round(3)
    out["product"] = HRRR_LAKE_PRODUCT
    return out[["cycle", "date", "lake", "temp_c", "ice_frac", "n_points", "unknown_frac", "product"]]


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
    # Audit fix (Claude), 2026-11-27: also pin how the lake temperature is made
    for f in (lake_final, lake_temps_from_hrrr, static_land_points):
        h.update(inspect.getsource(f).encode())
    h.update(HRRR_LAKE_PRODUCT.encode())
    h.update(repr(hrrr.LAKE_WANTED).encode())
    for name in ("lake_points.csv", "lake_points_land.csv"):
        p = config.PROCESSED / name
        h.update(p.read_bytes().replace(bytes((13, 10)), bytes((10,))) if p.exists() else b"missing")  # same on any checkout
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
    # converted once (speed only; same features: tests/test_features.py, 2026-11-30)
    pts = features.index_points(hrrr_points)
    obs_by_station = features.prepare_obs(obs_by_station)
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
def train_all(cfg=None, seed: int = 0, log=print, seeds=None) -> dict:
    """Train SquallNet + LightGBM on train winters; early stopping and
    Platt calibration on the calibration winter. Never touches 2024 or 2025.
    `seeds` (AI-assisted (Claude), 2026-11-30, see ai_log.md): train one net
    per seed and average them (EnsembleModel); LightGBM keeps `seed`."""
    from .evaluate import PlattCalibrator
    from .gbm import GBM
    from .model import ModelConfig, fit, fit_ensemble
    cfg = cfg or ModelConfig(seed=seed)
    paths = [features_path(w) for w in config.SPLITS["train"] + config.SPLITS["calibrate"]]
    tr = pd.concat([pd.read_parquet(p) for p in paths[:-1]], ignore_index=True)
    ca = pd.read_parquet(paths[-1])
    m = fit_ensemble(tr, ca, cfg, seeds, log=log) if seeds else fit(tr, ca, cfg, log=log)
    g = GBM(seed=seed).fit(tr, ca)
    cal_m = PlattCalibrator().fit(m.predict(ca), ca)
    cal_g = PlattCalibrator().fit(g.predict(ca), ca)
    out = config.MODELS / f"v1_{datetime.now(timezone.utc):%Y%m%dT%H%M%S}"
    out.mkdir(parents=True, exist_ok=True)
    sha = m.save(out / "squallnet.pt")
    with open(out / "calibrators.pkl", "wb") as f:
        pickle.dump({"model": cal_m, "gbm": cal_g}, f)
    with open(out / "gbm.pkl", "wb") as f:
        pickle.dump(g, f)
    meta = {"squallnet_sha256": sha, "config": cfg.__dict__, "ensemble_seeds": list(seeds) if seeds else None,
            "train_winters": config.SPLITS["train"],
            "calibration_winter": config.SPLITS["calibrate"], "n_train": len(tr), "n_calib": len(ca),
            "feature_files_sha256": {p.name: _sha(p) for p in paths}}
    (out / "meta.json").write_text(json.dumps(meta, indent=2, default=str))
    log(f"saved {out} (SquallNet sha256 {sha[:16]}...)")
    return {"dir": str(out), **meta}


# AI-assisted (Claude), 2026-11-30, see ai_log.md
# Candidates pre-registered in results/g2_attempt2_protocol.md (committed first).
CV_CANDIDATES = {
    "C1": {"use_upstream": True, "seeds": (0,)},
    "C2": {"use_upstream": True, "seeds": (0, 1, 2, 3, 4)},
    "C3": {"use_upstream": False, "seeds": (0,)},
    "C4": {"use_upstream": False, "seeds": (0, 1, 2, 3, 4)},
}


def cv_select(frames: dict | None = None, candidates: dict | None = None, cfg_kw: dict | None = None,
              horizon: int = 60, log=print) -> dict:
    """Leave-one-training-winter-out selection for G2 attempt 2
    (results/g2_attempt2_protocol.md). For each held-out training winter V:
    train on the other training winters; early stopping, Platt calibration and
    the max-CSI threshold on the calibration winter; score V at that
    threshold. Members of the 5-seed ensembles are reused for the 1-seed
    candidates (seed 0 is the same fit). Reads only train + calibrate winters.
    `frames` (winter -> features) and `cfg_kw` exist for tests."""
    from dataclasses import replace
    from sklearn.metrics import average_precision_score
    from .evaluate import PlattCalibrator, add_baseline_scores, best_csi_threshold, contingency, methods
    from .model import EnsembleModel, ModelConfig, fit
    candidates = candidates or CV_CANDIDATES
    train_w, cal_w = config.SPLITS["train"], config.SPLITS["calibrate"][0]
    _guard(train_w + [cal_w])
    if frames is None:
        frames = {w: pd.read_parquet(features_path(w)) for w in train_w + [cal_w]}
    y = f"y_{horizon}"
    meths = methods(horizon=horizon)
    need = [c for k, c in meths.items() if k not in ("model", "lightgbm")]
    ca = add_baseline_scores(frames[cal_w]).dropna(subset=need)
    folds = []
    for v in train_w:
        tr = pd.concat([frames[w] for w in train_w if w != v], ignore_index=True)
        ev = add_baseline_scores(frames[v]).dropna(subset=need)
        nets = {}                                          # (use_upstream, seed) -> fitted net
        for name, c in candidates.items():
            for s in c["seeds"]:
                key = (c["use_upstream"], s)
                if key not in nets:
                    cfg = replace(ModelConfig(seed=s, use_upstream=c["use_upstream"]), **(cfg_kw or {}))
                    nets[key] = fit(tr, ca, cfg, log=lambda m, v=v, k=key: log(f"fold {v} {k}: {m}"))
        rows = {"fold": v, "onsets": float(ev.loc[ev[y] == 1, "weight"].sum())}
        for name, c in candidates.items():
            members = [nets[(c["use_upstream"], s)] for s in c["seeds"]]
            m = members[0] if len(members) == 1 else EnsembleModel(members)
            cal = PlattCalibrator().fit(m.predict(ca), ca)
            pc = cal.transform(m.predict(ca))[f"p_{horizon}"].to_numpy()
            pv = cal.transform(m.predict(ev))[f"p_{horizon}"].to_numpy()
            thr = best_csi_threshold(pc, ca[y], ca["weight"])
            ct = contingency(pv, ev[y], ev["weight"], thr)
            ap = average_precision_score(ev[y].astype(int), pv, sample_weight=ev["weight"])
            rows[name] = {"threshold": thr, "hits": ct["hits"], "false_alarms": ct["false_alarms"],
                          "misses": ct["misses"], "csi": ct["csi"], "ap": float(ap)}
        sc = meths["ssp"]
        thr = best_csi_threshold(ca[sc], ca[y], ca["weight"])
        ct = contingency(ev[sc], ev[y], ev["weight"], thr)
        rows["SSP (context)"] = {"threshold": thr, "hits": ct["hits"], "false_alarms": ct["false_alarms"],
                                 "misses": ct["misses"], "csi": ct["csi"],
                                 "ap": float(average_precision_score(ev[y].astype(int), ev[sc], sample_weight=ev["weight"]))}
        log(f"fold {v}: " + ", ".join(f"{k} {r['hits']:.0f}H/{r['false_alarms']:.0f}FA"
                                     for k, r in rows.items() if isinstance(r, dict)))
        folds.append(rows)
    summary = {}
    for name in list(candidates) + ["SSP (context)"]:
        h = sum(f[name]["hits"] for f in folds); fa = sum(f[name]["false_alarms"] for f in folds)
        mi = sum(f[name]["misses"] for f in folds)
        summary[name] = {"hits": h, "false_alarms": fa, "misses": mi,
                         "pooled_csi": h / (h + fa + mi) if h + fa + mi else float("nan"),
                         "mean_ap": float(np.mean([f[name]["ap"] for f in folds]))}
    # Protocol: highest pooled CSI; exact tie -> higher mean AP; then simpler
    # (fewer seeds, then fewer inputs).
    order = sorted(candidates, key=lambda k: (-summary[k]["pooled_csi"], -summary[k]["mean_ap"],
                                              len(candidates[k]["seeds"]), candidates[k]["use_upstream"]))
    return {"folds": folds, "summary": summary, "chosen": order[0], "ranking": order,
            "candidates": {k: {"use_upstream": c["use_upstream"], "seeds": list(c["seeds"])}
                           for k, c in candidates.items()},
            "horizon_min": horizon, "calibration_winter": cal_w, "train_winters": train_w}


# AI-assisted (Claude), 2026-11-30, see ai_log.md
REVISION_PROTOCOL = "stage2_revision_protocol.md"
FREEZE_BASIS = "freeze_basis.json"
BASIS_WINTERS = config.SPLITS["calibrate"] + config.SPLITS["g2_check"]   # 2023-24 + 2024-25
FREQUENCY_BIAS = 3.0


def freeze_basis(model_dir: Path, log=print, frames: dict | None = None) -> dict:
    """results/stage2_revision_protocol.md section 3: keep the network and
    LightGBM files byte for byte, refit both Platt calibrators (fixed code) on
    2023-24 + 2024-25 pooled, and set every method's thresholds at 60 and 180
    min on the same rows by (a) max CSI and (b) frequency bias 3. Writes a new
    model folder and results/tables/freeze_basis.json, once. Never reads the
    holdout. `frames` (winter -> features) exists for tests."""
    import shutil
    from .evaluate import PlattCalibrator, add_baseline_scores, average_precision, best_csi_threshold, \
        bias_threshold, methods
    out_json = config.RESULTS / "tables" / FREEZE_BASIS
    if out_json.exists():
        raise SystemExit(f"{out_json} exists: the freeze basis is computed once.")
    proto = config.RESULTS / REVISION_PROTOCOL
    if not proto.exists():
        raise SystemExit(f"{proto} is missing: the protocol must be committed first")
    _guard(BASIS_WINTERS)
    src = Path(model_dir)
    m, g, _old = load_bundle(src)
    if frames is None:
        frames = {w: pd.read_parquet(features_path(w)) for w in BASIS_WINTERS}
    pool = pd.concat([frames[w] for w in BASIS_WINTERS], ignore_index=True)
    cal_m = PlattCalibrator().fit(m.predict(pool), pool)
    cal_g = PlattCalibrator().fit(g.predict(pool), pool)
    dst = config.MODELS / f"v1r_{datetime.now(timezone.utc):%Y%m%dT%H%M%S}"
    dst.mkdir(parents=True, exist_ok=False)
    for name in ("squallnet.pt", "gbm.pkl"):
        shutil.copy2(src / name, dst / name)
    with open(dst / "calibrators.pkl", "wb") as f:
        pickle.dump({"model": cal_m, "gbm": cal_g}, f)
    meta = json.loads((src / "meta.json").read_text()) if (src / "meta.json").exists() else {}
    meta.update(network_from=src.name, calibration_winters=BASIS_WINTERS,
                calibrator="Platt, fixed 2026-11-30 (tol 1e-10)", protocol=REVISION_PROTOCOL)
    (dst / "meta.json").write_text(json.dumps(meta, indent=2, default=str))
    d = score_frame(pool, m, g, {"model": cal_m, "gbm": cal_g})
    res = {"basis": "stage2_revision", "protocol": REVISION_PROTOCOL, "protocol_sha256": _sha(proto),
           "G2_pass_skill": False, "G2_result": "failed on both attempts (g2_attempt1.json, g2_attempt2.json)",
           "model_dir": f"models/{dst.name}", "network_from": src.name,
           "model_sha256": _sha(dst / "squallnet.pt"), "calibrators_sha256": _sha(dst / "calibrators.pkl"),
           "calibration_winters": BASIS_WINTERS, "frequency_bias": FREQUENCY_BIAS,
           "feature_files_sha256": {features_path(w).name: _sha(features_path(w)) for w in BASIS_WINTERS}
           if all(features_path(w).exists() for w in BASIS_WINTERS) else None,
           "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    for h in (60, 180):
        meths = methods(horizon=h)
        common = d.dropna(subset=list(meths.values()))
        y, w = common[f"y_{h}"], common["weight"]
        csi = {k: best_csi_threshold(common[c], y, w) for k, c in meths.items()}
        b3 = {k: bias_threshold(common[c], y, w, FREQUENCY_BIAS) for k, c in meths.items()}
        res[f"rows_used_{h}"] = [len(common), len(d)]
        res[f"onsets_{h}"] = float(w[y == 1].sum())
        res[f"development_average_precision_{h}"] = {
            k: average_precision(common[c].to_numpy(float), y.to_numpy(bool), w.to_numpy(float))
            for k, c in meths.items()}
        if h == 60:
            res["thresholds_from_calibration"] = csi
            res["thresholds_bias3_from_calibration"] = b3
        else:
            res["lead_time"] = {"thresholds_180_from_calibration": csi}
            res["thresholds_180_bias3_from_calibration"] = b3
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(res, indent=2, default=str))
    log(f"freeze basis -> {out_json}; model folder {dst}")
    return res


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
    from .evaluate import add_baseline_scores
    return add_baseline_scores(d)


def g2_report(model_dir: Path, attempt: int, n_boot: int = 1000, seed: int = 0) -> dict:
    """Gate G2: at 60 min, thresholds from 2023-24 (max CSI), CSI on 2024-25.
    Refuses to overwrite an attempt (G2 allows at most two)."""
    from .evaluate import diebold_mariano, g2_compare
    if attempt not in (1, 2):
        raise SystemExit("G2 allows at most two attempts (stages.md)")
    out = config.RESULTS / "tables" / f"g2_attempt{attempt}.json"
    if out.exists():
        raise SystemExit(f"{out} exists: attempt {attempt} was already used. G2 allows two attempts.")
    # every G2 run is logged before it is computed, saved or not (audit 2026-11-27)
    (config.RESULTS / "tables").mkdir(parents=True, exist_ok=True)
    with open(config.RESULTS / "tables" / "g2_runs.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} attempt={attempt} "
                f"model_dir={model_dir} sha256={_sha(Path(model_dir) / 'squallnet.pt')}\n")
    m, g, cals = load_bundle(model_dir)
    cal_p = features_path(config.SPLITS["calibrate"][0])
    ev_p = features_path(config.SPLITS["g2_check"][0])
    ca = score_frame(pd.read_parquet(cal_p), m, g, cals)
    ev = score_frame(pd.read_parquet(ev_p), m, g, cals)
    from . import report
    from .evaluate import G2_MUST_BEAT, methods
    scores = methods(horizon=60)
    res = g2_compare(ca, ev, scores, horizon=60, n_boot=n_boot, seed=seed)
    cat = pd.read_parquet(config.PROCESSED / "catalog_final.parquet")
    report.full_report(ca, ev, cat, res, n_boot, seed, config.RESULTS / "tables", f"g2_attempt{attempt}",
                       f"G2 check winter 2024-25, attempt {attempt}")
    common = ev.dropna(subset=list(scores.values()))
    day = pd.to_datetime(common["issue"], utc=True).dt.normalize()
    res["dm_brier_model_vs_lightgbm"] = diebold_mariano(
        (common["model_p60"] - common["y_60"]) ** 2, (common["gbm_p60"] - common["y_60"]) ** 2,
        day, common["weight"])
    res["G2_must_beat"] = list(G2_MUST_BEAT)
    res["G2_pass_skill"] = bool(all(res["methods"][k]["model_beats_with_ci"] for k in G2_MUST_BEAT))
    res.update(attempt=attempt, model_dir=str(model_dir),
               model_sha256=_sha(Path(model_dir) / "squallnet.pt"),
               feature_files_sha256={cal_p.name: _sha(cal_p), ev_p.name: _sha(ev_p)},
               run_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
               note=("G2 passes only if G2_pass_skill is true AND the leakage test "
                     "(pytest tests/test_features.py) passes; record both in notebook.md. "
                     "G2_pass_skill needs the paired 95% CI of model CSI minus each of "
                     "G2_must_beat above zero. LAMP and NWS-warning comparisons are reported "
                     "separately (no hourly LAMP archive for past winters)."))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2, default=str))
    return res
