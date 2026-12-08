# AI-assisted (Claude), 2026-11-25, see ai_log.md (revised after the Stage 4 audit)
"""Stage 4: live-season scoring, the one-time holdout score, ablations,
ingredient-curve figures and the NWS-warning comparison.

Fixed in advance (so nothing is tuned on the data being scored):
- Thresholds for the model, LightGBM and the HRRR/SSP/persistence baselines
  come from the G2 report (chosen on the 2023-24 calibration winter).
- LIVE_LAMP_CATEGORY: LAMP forecasts a collapse when its visibility category
  is <= this value. CHOICE (Connor confirms before the season): 2 (< 1 mi).
- Live scoring uses only on-time rows from the frozen model, written after the
  freeze, and only hours whose 1-minute label data exist (dataset.label_ok).
- Every winter is labeled with the frozen FINAL label (checked by label_version
  against freeze_record.json).
Connor runs every function here on real data; Claude reads the outputs.
"""
from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, dataset, evaluate
from .live import ON_TIME_MIN, load_logs

LIVE_LAMP_CATEGORY = 2
LAMP_LATENCY_MIN = 30          # UNVERIFIED; same assumption as lamp.py
METHODS_LIVE = evaluate.methods("p_{h}", "gbm_p_{h}", 60)


def _sha(p: Path) -> str:
    import hashlib
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def check_label(catalog: pd.DataFrame, freeze: dict) -> None:
    versions = set(catalog["label_version"]) if len(catalog) else set()
    want = freeze.get("label_version")
    if not want or not str(want).startswith("final-"):
        raise SystemExit("freeze record has no FINAL label_version")
    if versions and versions != {want}:
        raise SystemExit(f"catalog label {sorted(versions)} is not the frozen label {want}")


def _day_flags(df: pd.DataFrame) -> pd.Series:
    day = pd.to_datetime(df["issue"], utc=True).dt.normalize()
    ev_days = set(day[df["y_180"] == 1])
    return day.isin(ev_days)


def score_methods(df: pd.DataFrame, thresholds: dict, methods: dict, horizon: int = 60,
                  n_boot: int = 1000, seed: int = 0) -> dict:
    """Contingency + day-bootstrap CI for each method, on rows where every
    method has a score (same rows for all)."""
    y = f"y_{horizon}"
    # a method with no scores at all (e.g. a column the log did not carry yet)
    # is reported as unavailable instead of emptying the paired rows
    missing = [k for k, c in methods.items() if k != "model" and (c not in df or df[c].isna().all())]
    methods = {k: c for k, c in methods.items() if k not in missing}
    d = df.dropna(subset=list(methods.values()))
    out = {"rows_used": [len(d), len(df)], "methods": {}, "unavailable_methods": missing}
    if len(d) == 0 or d[y].sum() == 0:
        out["note"] = "no rows with every score and at least one onset"
        return out
    out["methods"] = evaluate.scores_table(d, thresholds, methods, y, n_boot, seed)
    return out


# AI-assisted (Claude), 2026-11-30, see ai_log.md
def revision_endpoints(df: pd.DataFrame, basis: dict, model_fmt: str, gbm_fmt: str,
                       n_boot: int = 1000, seed: int = 0) -> dict:
    """Endpoints pre-registered in results/stage2_revision_protocol.md
    section 4: primary = paired average precision at 60 min against the SSP
    and the three HRRR VIS baselines; key secondary = the same at 180 min;
    plus CSI at operating point (b), frequency bias 3. Same rows for every
    method at a horizon. Empty dict for a report that is not a freeze basis."""
    if basis.get("basis") != "stage2_revision":
        return {}
    out = {"protocol": basis["protocol"], "must_beat": list(evaluate.G2_MUST_BEAT)}
    for h, name in ((60, "primary_ap_60"), (180, "key_secondary_ap_180")):
        meths = evaluate.methods(model_fmt, gbm_fmt, h)
        meths = {k: c for k, c in meths.items() if c in df and df[c].notna().any()}
        d = df.dropna(subset=list(meths.values()))
        y = f"y_{h}"
        if len(d) == 0 or d[y].sum() == 0:
            out[name] = {"note": "no rows with every score and at least one onset"}
            continue
        r = evaluate.ap_table(d, meths, y, n_boot, seed)
        r["success"] = bool(all(r["methods"][k]["model_beats_with_ci"] for k in evaluate.G2_MUST_BEAT
                                if k in r["methods"])) and all(k in r["methods"] for k in evaluate.G2_MUST_BEAT)
        r["rows_used"] = [len(d), len(df)]
        out[name] = r
        thr = basis["thresholds_bias3_from_calibration" if h == 60 else "thresholds_180_bias3_from_calibration"]
        out[f"csi_bias3_{h}"] = score_methods(df, thr, meths, horizon=h, n_boot=n_boot, seed=seed)
    return out


# ---------- live season -------------------------------------------------------
def live_frame(log_dirs, catalog: pd.DataFrame, coverage: pd.DataFrame, model_sha: str,
               start: datetime, end: datetime, season_start: datetime | None = None) -> pd.DataFrame:
    """On-time frozen-model forecasts in [max(start, season_start), end) with
    their verifying labels. Rows written before season_start (the freeze; e.g.
    the dry run) never count."""
    if coverage is None:
        raise SystemExit("coverage is required: without it station outages are scored as 'no squall'")
    lo = max(pd.Timestamp(start), pd.Timestamp(season_start)) if season_start is not None else pd.Timestamp(start)
    rows = load_logs(log_dirs, model_sha)
    rows = rows[((rows["written_utc"] - rows["issue_utc"]) <= pd.Timedelta(minutes=ON_TIME_MIN))
                & (rows["issue_utc"] >= lo) & (rows["issue_utc"] < pd.Timestamp(end))]
    if season_start is not None:
        rows = rows[rows["written_utc"] >= pd.Timestamp(season_start)]
    rows = rows.rename(columns={"issue_utc": "issue"}).reset_index(drop=True)
    t = dataset.targets(rows[["station", "issue"]], catalog, coverage=coverage)
    df = pd.concat([rows, t.drop(columns=["station", "issue"])], axis=1)
    df = df[~df["in_event"] & df["label_ok"]].reset_index(drop=True)
    df["weight"] = 1.0                       # every live hour is scored, no sampling
    # one bootstrap stratum: strata taken from outcomes would fix the number of
    # event days in every resample (CIs too narrow; audit 2026-11-27)
    df["event_day"] = True
    df = evaluate.add_baseline_scores(df)
    return df


def lamp_scores(df: pd.DataFrame, lamp_dir: Path, horizon_min: int = 60) -> tuple[pd.Series, dict]:
    """-min LAMP visibility category over (issue, issue + horizon] from the
    newest run archived at the issue time that was out by then (run time +
    latency <= issue). Field names (station, runtime, ftime, vis) match both the
    NOMADS parser and IEM mos.json (checked 2026-11-25); missing fields or files
    give NaN, and the counts are returned so empty archives are noticed."""
    out = np.full(len(df), np.nan)
    stats = {"archives_missing": 0, "archives_empty_or_unreadable": 0, "rows_scored": 0,
             "rows_from_6hourly_fallback": 0}
    cache = {}
    for i, (s, t) in enumerate(zip(df["station"], pd.to_datetime(df["issue"], utc=True))):
        p = Path(lamp_dir) / f"lav_{t:%Y%m%dT%H%M}.json"
        if p not in cache:
            a = pd.DataFrame()
            if not p.exists():
                stats["archives_missing"] += 1
            else:
                try:
                    a = pd.DataFrame(json.loads(p.read_text()))
                except Exception:  # noqa: BLE001
                    pass
                if a.empty or not {"station", "ftime", "vis", "runtime"} <= set(a.columns):
                    stats["archives_empty_or_unreadable"] += 1
                    a = pd.DataFrame()
            cache[p] = a
        a = cache[p]
        if a.empty:
            continue
        a = a[a["station"].astype(str).str.replace(r"^K", "", regex=True) == s]
        rt = pd.to_datetime(a["runtime"], utc=True)
        a = a[rt + pd.Timedelta(minutes=LAMP_LATENCY_MIN) <= t]
        if a.empty:
            continue
        a = a[pd.to_datetime(a["runtime"], utc=True) == pd.to_datetime(a["runtime"], utc=True).max()]
        ft = pd.to_datetime(a["ftime"], utc=True)
        v = pd.to_numeric(a.loc[(ft > t) & (ft <= t + pd.Timedelta(minutes=horizon_min + 40)), "vis"],
                          errors="coerce")   # LAMP valid times are on the hour: (HH:20, HH+2:00]
        if v.notna().any():
            out[i] = -float(v.min())
            stats["rows_scored"] += 1
            if "source" in a and (a["source"] == "iem_6hourly").any():
                stats["rows_from_6hourly_fallback"] += 1
    return pd.Series(out, index=df.index), stats


def check_g2_report_hash(g2_report_sha256: str | None, freeze: dict) -> None:
    """The report giving thresholds and endpoints must be byte for byte the one
    the model was frozen with (freeze_record.json `g2_report_sha256`).
    AI-assisted (Claude), 2026-12-06, see ai_log.md (method critique tier 1 #3)."""
    want = freeze.get("g2_report_sha256")
    if not want:
        raise SystemExit("freeze record has no g2_report_sha256: cannot confirm which report the model was frozen with")
    if g2_report_sha256 != want:
        raise SystemExit(f"this G2 report is not the one in the freeze record; use {freeze.get('g2_report')}")


def weekly_score(log_dirs, catalog: pd.DataFrame, coverage, g2_report: dict, freeze: dict, start, end,
                 lamp_dir: Path | None = None, n_boot: int = 1000, g2_report_sha256: str | None = None) -> dict:
    check_label(catalog, freeze)
    check_g2_report_hash(g2_report_sha256, freeze)
    sha = freeze["files_sha256"]["squallnet.pt"]
    if g2_report["model_sha256"] != sha:
        raise SystemExit("G2 report and freeze record are for different models")
    if g2_report.get("basis") != "stage2_revision" and not g2_report.get("G2_pass_skill"):
        # the primary endpoint (revision_endpoints) would come out empty
        raise SystemExit("this report is neither a G2 pass nor a freeze basis: the primary endpoint would be empty")
    df = live_frame(log_dirs, catalog, coverage, sha, start, end, season_start=freeze["created_utc"])
    thr = dict(g2_report["thresholds_from_calibration"])
    res = {"window": [str(start), str(end)], "run_utc": _now(), "n_rows": len(df),
           "onsets_60": int(df["y_60"].sum()) if len(df) else 0, "model_sha256": sha}
    if len(df) == 0 or df["y_60"].sum() == 0:
        res["note"] = "no verifying onsets in this window yet"
        return res
    res.update(score_methods(df, thr, METHODS_LIVE, n_boot=n_boot))
    res["revision_endpoints"] = revision_endpoints(df, g2_report, "p_{h}", "gbm_p_{h}", n_boot=n_boot)
    if g2_report.get("basis") == "stage2_revision" and not res["revision_endpoints"]:
        raise SystemExit("primary endpoint came out empty; refusing to report a live score without it")
    if lamp_dir is not None:
        # LAMP on its own paired subset: gaps in the LAMP archive must not drop
        # rows from the other methods. IEM's archive may hold only 00/06/12/18Z
        # runs (plan section 13); say so if that is what was archived.
        df["lamp_score"], lstats = lamp_scores(df, lamp_dir)
        res["lamp_vs_model"] = score_methods(df, {"model": thr["model"], "lamp": -float(LIVE_LAMP_CATEGORY)},
                                             {"model": "p_60", "lamp": "lamp_score"}, n_boot=n_boot)
        res["lamp_archive"] = lstats
    res["brier_60"] = {"model": evaluate.brier(df["p_60"], df["y_60"], df["weight"]),
                       "lightgbm": evaluate.brier(df["gbm_p_60"], df["y_60"], df["weight"])}
    res["reliability_60_model"] = evaluate.reliability(df["p_60"], df["y_60"], df["weight"]).to_dict("records")
    on = catalog[catalog["strict"].astype(bool)]
    ot = pd.to_datetime(on["onset"], utc=True)
    on = on[(ot >= pd.Timestamp(start)) & (ot < pd.Timestamp(end))]
    # 180-min forecasts need the 180-min threshold (was the 60-min one; fixed
    # 2026-11-30, AI-assisted (Claude), see ai_log.md)
    thr180 = g2_report["lead_time"]["thresholds_180_from_calibration"]["model"]
    lt = evaluate.lead_times(df, "p_180", thr180, onsets=on[["station", "onset"]])
    res["lead_time_min"] = {"onsets": int(len(lt)), "detected": int(lt.notna().sum()),
                            "median_detected": float(lt.median()) if lt.notna().any() else None}
    return res


# ---------- holdout: scored ONCE ----------------------------------------------
HOLDOUT_RESULT = "holdout_2025_26.json"
# Crash safety (method critique tier 1 #2). AI-assisted (Claude), 2026-12-06, see ai_log.md.
# The start marker is written after every check passes and before any holdout
# value is read, so a run that crashes still counts as the one scoring run.
HOLDOUT_STARTED = "holdout_2025_26.started.json"
HOLDOUT_PREP_RECORD = "holdout_prep_record.md"


def holdout_prep_fingerprints(record: Path | None = None) -> dict:
    """{file name: sha256} from the fingerprint table of the holdout
    preparation record (results/holdout_prep_record.md)."""
    record = Path(record or config.RESULTS / HOLDOUT_PREP_RECORD)
    if not record.is_file():
        raise SystemExit(f"{record} is missing: the holdout files can't be checked against their preparation")
    rows = re.findall(r"^\|\s*([^\s|]+)[^|]*\|\s*`([0-9a-f]{64})`\s*\|\s*$", record.read_text(encoding="utf-8"), re.M)
    if not rows:
        raise SystemExit(f"{record} has no fingerprint table")
    return dict(rows)


def check_holdout_fingerprints(record: Path | None = None) -> dict:
    """Every file fingerprinted at preparation must exist unchanged. Reads
    bytes only to hash them; reports file names, never contents."""
    fps = holdout_prep_fingerprints(record)
    bad = [n for n, want in fps.items()
           if not (config.HOLDOUT / n).is_file() or _sha(config.HOLDOUT / n) != want]
    if bad:
        raise SystemExit(f"holdout files differ from the preparation record (or are missing): {bad}")
    return fps



def scorer_provenance() -> dict:
    """Which code scored: git commit, whether src/ had uncommitted changes, and
    sha256 of the scoring files. AI-assisted (Claude), 2026-12-06, see ai_log.md
    (audit item 6: a one-shot score must say exactly which scorer made it)."""
    import subprocess
    here = Path(__file__).resolve().parent
    out = {"files_sha256": {f: _sha(here / f) for f in ("season.py", "report.py", "evaluate.py", "cli.py")
                            if (here / f).exists()}}
    try:
        root = here.parent.parent
        out["git_commit"] = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True,
                                           text=True, timeout=30).stdout.strip() or None
        out["git_src_dirty"] = bool(subprocess.run(["git", "status", "--porcelain", "src"], cwd=root,
                                                   capture_output=True, text=True, timeout=30).stdout.strip())
    except Exception as e:                       # no git: still score, but say so
        out["git_commit"], out["git_error"] = None, repr(e)
    return out


def row_sets(df: pd.DataFrame, meths: dict) -> dict:
    """Rows scored: all, complete-case (every method present; used by the paired
    comparisons) and rows with each method present. AI-assisted (Claude), 2026-12-06."""
    cols = list(meths.values())
    return {"all": int(len(df)), "complete_case": int(df.dropna(subset=cols).shape[0]),
            "per_method_present": {k: int(df[c].notna().sum()) for k, c in meths.items() if c in df}}


def holdout_score(model_dir: Path, g2_report_path: Path, stations_csv: Path | None = None,
                  warnings: list | None = None, n_boot: int = 1000, rehearse_winter: int | None = None,
                  nws_options: dict | None = None) -> dict:
    """Score the held-out 2025-26 winter exactly once: frozen model (every
    frozen file checked), G2 thresholds, every baseline, lead time, the DM test
    and the NWS comparison, all in this one run.

    Crash-safe order (method critique tier 1 #2): every check first (frozen
    files, the freeze record's report hash, the preparation fingerprints,
    warnings given), then a start marker, then the computation, with tables
    staged and moved into place just before the result JSON, which is written
    last. `rehearse_winter` runs the same code path on a development winter
    (e.g. 2024) into results/tables/rehearsal_<winter>/, with no marker and no
    holdout file read."""
    from .live import verify_frozen
    from .pipeline import features_path, load_bundle, score_frame
    tables = config.RESULTS / "tables"
    rehearsal = rehearse_winter is not None
    if rehearsal:
        if rehearse_winter in config.SPLITS["holdout"] or rehearse_winter in config.SPLITS.get("live", []):
            raise SystemExit("a rehearsal uses a development winter, never the holdout or live winter")
        out_dir = tables / f"rehearsal_{rehearse_winter}"
        out, stem = out_dir / f"rehearsal_{rehearse_winter}.json", f"rehearsal_{rehearse_winter}"
        title = f"REHEARSAL of the holdout code path on {rehearse_winter} (development data, not a result)"
    else:
        out_dir, out, stem = tables, tables / HOLDOUT_RESULT, "holdout_2025_26"
        title = "Held-out winter 2025-26 (scored once)"
        marker = tables / HOLDOUT_STARTED
        if out.exists():
            raise SystemExit(f"{out} exists: the holdout winter has already been scored. It is scored once.")
        if marker.exists():
            raise SystemExit(f"{marker} exists: a holdout scoring run already started "
                             f"({json.loads(marker.read_text()).get('started_utc')}) and did not finish. "
                             "It counts as the one run; record it in notebook.md. It is not rescored automatically.")
    if warnings is None:
        raise SystemExit("warnings are required: the NWS comparison is a registered secondary endpoint "
                         "(results/stage2_revision_protocol.md section 4) and is computed in this one run")
    g2 = json.loads(Path(g2_report_path).read_text())
    if g2.get("model_sha256") != _sha(Path(model_dir) / "squallnet.pt"):
        raise SystemExit("model differs from the one in the G2 report")
    if not g2.get("G2_pass_skill"):
        # G2 failed twice; the freeze basis of the pre-registered revision
        # protocol is the other allowed route (AI-assisted (Claude), 2026-11-30)
        proto = config.RESULTS / str(g2.get("protocol", ""))
        if g2.get("basis") != "stage2_revision" or not proto.is_file() \
                or _sha(proto) != g2.get("protocol_sha256"):
            raise SystemExit("this model did not pass G2 and has no freeze basis under the committed "
                             "revision protocol; the holdout is only scored for the frozen model")
    stations_csv = Path(stations_csv or (config.PROCESSED / "stations_v1.csv"))
    verify_frozen(Path(model_dir), stations_csv)
    freeze = json.loads((Path(model_dir) / "freeze_record.json").read_text())
    check_g2_report_hash(_sha(Path(g2_report_path)), freeze)
    if rehearsal:
        winter = rehearse_winter
        cat_all = pd.read_parquet(config.PROCESSED / "catalog_final.parquet")
        hcat = cat_all[cat_all["winter"] == winter].reset_index(drop=True)
        cov_p = config.PROCESSED / "onemin_coverage.parquet"
    else:
        winter = config.SPLITS["holdout"][0]
        fingerprints = check_holdout_fingerprints()
        hcat_p = config.HOLDOUT / "catalog_final.parquet"
        check_label(pd.read_parquet(hcat_p, columns=["label_version"]), freeze)   # label column only
        # every check has passed: from here on, the run counts as the one scoring run
        tables.mkdir(parents=True, exist_ok=True)
        marker.write_text(json.dumps({"started_utc": _now(), "g2_report": Path(g2_report_path).name,
                                      "model_sha256": g2["model_sha256"], "scorer": scorer_provenance()}, indent=2))
        hcat = pd.read_parquet(hcat_p)
        cov_p = config.HOLDOUT / "onemin_coverage.parquet"
    check_label(hcat, freeze)
    fp = features_path(winter)
    m, g, cals = load_bundle(model_dir)
    df = score_frame(pd.read_parquet(fp), m, g, cals)
    from . import report
    thr = dict(g2["thresholds_from_calibration"])
    meths = evaluate.methods(horizon=60)
    res = {"run_utc": _now(), "model_sha256": g2["model_sha256"], "features_sha256": _sha(fp),
           "label_version": freeze["label_version"], "g2_report": Path(g2_report_path).name,
           "g2_report_sha256": freeze["g2_report_sha256"],
           "thresholds_from_calibration": thr, **score_methods(df, thr, meths, n_boot=n_boot)}
    res["scorer"] = scorer_provenance()
    res["row_sets"] = row_sets(df, meths)
    if rehearsal:
        res["rehearsal_winter"] = winter
    else:
        res["prep_fingerprints_checked"] = sorted(fingerprints)
    staging = out_dir / f".{stem}_staging"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    # full_report writes tables to its out_dir and the figure to out_dir/../figures,
    # so both land inside the staging folder until the end
    report.full_report(None, df, hcat, res, n_boot, 0, staging / "tables", stem, title,
                       thr180=g2["lead_time"]["thresholds_180_from_calibration"])
    common = df.dropna(subset=list(meths.values()))
    res["dm_brier_model_vs_lightgbm"] = evaluate.diebold_mariano(
        (common["model_p60"] - common["y_60"]) ** 2, (common["gbm_p60"] - common["y_60"]) ** 2,
        pd.to_datetime(common["issue"], utc=True).dt.normalize(), common["weight"])
    res["revision_endpoints"] = revision_endpoints(df, g2, "model_p{h}", "gbm_p{h}", n_boot=n_boot)
    res["strict_onsets_in_winter"] = int(hcat["strict"].astype(bool).sum())
    st = pd.read_csv(stations_csv)
    res["nws_comparison"] = warning_comparison(
        common.rename(columns={"model_p60": "p_60"}), hcat, warnings, st[st["covers_study"]],
        coverage=pd.read_parquet(cov_p) if cov_p.exists() else None, **(nws_options or {}))
    # everything computed: move the staged tables into place, then write the result last
    fig_dir = out_dir if rehearsal else config.RESULTS / "figures"
    moved = {"tables": [], "figures": []}
    for kind, dest_dir in (("tables", out_dir), ("figures", fig_dir)):
        src = staging / kind
        if not src.is_dir():
            continue
        dest_dir.mkdir(parents=True, exist_ok=True)
        for f in sorted(src.iterdir()):
            shutil.move(str(f), str(dest_dir / f.name))
            moved[kind].append(str(dest_dir / f.name))
    shutil.rmtree(staging)
    res.update(moved)
    out.write_text(json.dumps(res, indent=2, default=str))
    return res


# ---------- ablations (retrospective, on the G2 winter) ------------------------
ABLATIONS = {"full": {}, "no_ingredients": {"use_ingredients": False}, "no_trigger": {"use_trigger": False},
             "no_monotone": {"monotone": False}, "no_upstream": {"use_upstream": False}}


def ablations(seeds=(0, 1, 2), n_boot: int = 500, log=print, model_dir: Path | None = None,
              train_overrides: dict | None = None) -> dict:
    """Retrain each variant with the FROZEN model's settings (from its
    meta.json) on the training winters, early stopping and calibration on
    2023-24, comparison on 2024-25, for several seeds so training noise shows.
    2024-25 was already used for G2: this is a retrospective analysis. Five
    variants x seeds is heavy on a 6 GB laptop; Colab is a good place for it."""
    from .evaluate import PlattCalibrator
    from .model import ModelConfig, fit
    from .pipeline import features_path
    base = {}
    if model_dir is not None and (Path(model_dir) / "meta.json").exists():
        base = dict(json.loads((Path(model_dir) / "meta.json").read_text())["config"])
        for k in [k for k, v in ABLATIONS.items() for k in v]:
            base.pop(k, None)
        base.pop("seed", None)
    base.update(train_overrides or {})
    tr = pd.concat([pd.read_parquet(features_path(w)) for w in config.SPLITS["train"]], ignore_index=True)
    ca = pd.read_parquet(features_path(config.SPLITS["calibrate"][0]))
    ev = pd.read_parquet(features_path(config.SPLITS["g2_check"][0]))
    per_seed = {n: [] for n in ABLATIONS}
    res = {"run_utc": _now(), "evaluation_winter": config.SPLITS["g2_check"], "seeds": list(seeds),
           "base_config": base, "variants": {}}
    for sd in seeds:
        for name, kw in ABLATIONS.items():
            m = fit(tr, ca, ModelConfig(**{**base, **kw, "seed": sd}), log=log)
            cal = PlattCalibrator().fit(m.predict(ca), ca)
            ca[f"{name}_p60"] = cal.transform(m.predict(ca))["p_60"].to_numpy()
            ev[f"{name}_p60"] = cal.transform(m.predict(ev))["p_60"].to_numpy()
        thr = {n: evaluate.best_csi_threshold(ca[f"{n}_p60"], ca["y_60"], ca["weight"]) for n in ABLATIONS}
        for n in ABLATIONS:
            c = f"{n}_p60"
            per_seed[n].append({**evaluate.contingency(ev[c], ev["y_60"], ev["weight"], thr[n]),
                                "brier_60": evaluate.brier(ev[c], ev["y_60"], ev["weight"])})
        if sd == seeds[0]:
            for n in ABLATIONS:
                if n == "full":
                    continue

                def diff(s, n=n):
                    return (evaluate.contingency(s["full_p60"], s["y_60"], s["weight"], thr["full"])["csi"]
                            - evaluate.contingency(s[f"{n}_p60"], s["y_60"], s["weight"], thr[n])["csi"])
                res.setdefault("first_seed_full_minus_this_csi_ci95", {})[n] = evaluate.ci(
                    evaluate.day_bootstrap(ev, diff, n_boot, sd))
    for n, rows in per_seed.items():
        csi = [r["csi"] for r in rows]
        res["variants"][n] = {"csi_mean": float(np.mean(csi)), "csi_sd_across_seeds": float(np.std(csi, ddof=1))
                              if len(csi) > 1 else None,
                              "brier_60_mean": float(np.mean([r["brier_60"] for r in rows])), "per_seed": rows}
    out = config.RESULTS / "tables" / "ablations.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2, default=str))
    return res


# ---------- figures -------------------------------------------------------------
LABELS = {"instability": "Instability, -(theta-e 2 km - theta-e sfc) (K)",
          "rh_0_2km": "Mean RH, surface to 2 km (%)", "wind_0_2km": "Mean wind, surface to 2 km (m/s)",
          "tw2_c": "2 m wet-bulb temperature (deg C)"}


def plot_ingredient_curves(model_dir: Path, train: pd.DataFrame, out_dir: Path | None = None,
                           made_by: str | None = None) -> list[Path]:
    """One figure per learned ingredient factor. Interpretation is Connor's."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from .model import FittedModel
    m = FittedModel.load(Path(model_dir) / "squallnet.pt")
    out_dir = Path(out_dir or (config.RESULTS / "figures"))
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in m.cfg.ingredients:
        c = m.ingredient_curve(name, train)
        fig, ax = plt.subplots(figsize=(4.5, 3.2), dpi=150)
        ax.plot(c[name], c["factor"], color="#1f4e79", lw=2)
        ax.axhline(1.0, color="0.6", lw=0.8, ls="--")
        ax.set_xlabel(LABELS.get(name, name))
        ax.set_ylabel("Learned factor (relative hazard)")
        ax.set_yscale("log")
        fig.tight_layout()
        p = out_dir / f"ingredient_{name}.png"
        fig.savefig(p)
        plt.close(fig)
        # The caption names whoever actually ran this. 2026-12-06 correction: it used to say
        # "Graph created by Connor" whoever ran it (docs/isef/compliance_audit.md item 18).
        who = f"Graph created by {made_by} using matplotlib" if made_by else \
            "Graph made with matplotlib; who ran the plotting code was not recorded"
        p.with_suffix(".caption.txt").write_text(f"{who}; plotting code AI-assisted (Claude), see ai_log.md.\n")
        paths.append(p)
    return paths


# ---------- NWS warnings --------------------------------------------------------
def dedupe_warnings(warnings: list[dict]) -> list[dict]:
    """One warning per VTEC event (wfo, year, event id): polygon updates and
    hourly re-archived copies are merged into one, spanning first begin to
    last end. Warnings without an event id are kept as they are."""
    merged, out = {}, []
    for w in warnings:
        key = (w.get("wfo"), w.get("year"), w.get("eventid"))
        if None in key:
            out.append(w)
            continue
        if key not in merged:
            merged[key] = dict(w)
        else:
            m = merged[key]
            m["begin"], m["end"] = min(m["begin"], w["begin"]), max(m["end"], w["end"])
            m["rings"] = m["rings"] + w["rings"]
    return out + list(merged.values())


def warning_comparison(frame: pd.DataFrame, catalog: pd.DataFrame, warnings: list[dict],
                       stations: pd.DataFrame, score_col: str = "p_60",
                       coverage: pd.DataFrame | None = None, *,
                       exclude_intervals: pd.DataFrame | None = None,
                       max_vis_mi: float | None = None) -> dict:
    """Warning-eligible strict events only (plan section 7). Use the IEM SBW
    archive after the season (sqw.parse_sbw_geojson), not hourly snapshots.
    NWS: POD = eligible events inside a warning at onset; FAR = warnings (over
    >= 1 v1 station with label data) with no strict onset at those stations
    while in effect. Model: threshold set so its station-hour FAR matches the
    NWS FAR on the scored rows (that matching is the comparison's definition,
    not tuning); POD = eligible onsets with score >= threshold at an issue in
    the 60 min before onset. Caveat for the write-up: NWS FAR is per warning
    polygon, the model's per station-hour; the match is approximate.

    Optional eligibility rules (AI-assisted (Claude), 2026-12-07, see
    ai_log.md; defaults keep the earlier behaviour; using them is Connor's
    registration decision):
    - exclude_intervals (station, begin, end; see sqw.station_exclusion_intervals):
      hours under a Winter Storm or Blizzard Warning, when NWS does not issue
      Snow Squall Warnings. Eligible onsets inside them are dropped from both
      sides, and model alert objects are built only from rows outside them
      (no NWS warning could exist there). Rows inside them still count in the
      60-min look-back before an eligible onset just after an interval
      (review fix 2026-12-08).
    - max_vis_mi: keep only eligible onsets whose minimum visibility is at or
      below this (0.25 = the warning criterion of 1/4 mile).
    Warning polygons that contain no study station with label data are left
    out of the NWS FAR and counted (warnings_skipped_no_station_or_data)."""
    from .sqw import in_intervals, station_in, tag_events
    warnings = dedupe_warnings([w for w in warnings if pd.notna(w["begin"]) and pd.notna(w["end"])])
    cat = catalog[catalog["strict"].astype(bool) & catalog["warning_eligible"].astype(bool)].copy()
    elig = {"exclude_intervals": exclude_intervals is not None, "max_vis_mi": max_vis_mi,
            "polygon_rule": "polygons with no study station with label data are left out of NWS FAR and counted"}
    if exclude_intervals is not None:
        drop = in_intervals(cat["station"], cat["onset"], exclude_intervals)
        rdrop = in_intervals(frame["station"], frame["issue"], exclude_intervals)
        elig.update(n_events_excluded_ws_bz=int(drop.sum()), n_rows_excluded_ws_bz=int(rdrop.sum()))
        cat, frame_far = cat[~drop].copy(), frame[~rdrop].copy()
    else:
        frame_far = frame
    if max_vis_mi is not None:
        keep = cat["min_vis_mi"].astype(float) <= max_vis_mi
        elig["n_events_above_max_vis"] = int((~keep).sum())
        cat = cat[keep].copy()
    if cat.empty:
        return {"eligible_events": 0, "eligibility": elig}
    cat = tag_events(cat, stations, warnings)
    allstrict = catalog[catalog["strict"].astype(bool)]
    on_all = pd.to_datetime(allstrict["onset"], utc=True)
    loc = stations.set_index("station")
    cov = None
    if coverage is not None:
        cov = coverage.assign(hour=pd.to_datetime(coverage["hour"], utc=True)).set_index(["station", "hour"])["frac"]
    n_w, n_fa, n_skipped = 0, 0, 0
    for w in warnings:
        inside = [s for s in loc.index if station_in(w, loc.loc[s, "lat"], loc.loc[s, "lon"])]
        if cov is not None:   # only stations whose label data exist during the warning
            hrs = pd.date_range(w["begin"].floor("h"), w["end"].floor("h"), freq="h")
            inside = [s for s in inside if all(cov.get((s, h), 0.0) >= 0.8 for h in hrs)]
        if not inside:
            n_skipped += 1
            continue
        n_w += 1
        hit = allstrict[allstrict["station"].isin(inside) & (on_all >= w["begin"]) & (on_all <= w["end"])]
        n_fa += hit.empty
    nws_far = n_fa / n_w if n_w else float("nan")
    # Revised after the 2026-11-27 audit (AI-assisted (Claude), see ai_log.md):
    # (1) both sides are scored on the same eligible onsets: those with at least
    #     one scoreable model row in the 60 min before onset;
    # (2) the model's FAR is counted per alert object (a run of consecutive
    #     hourly issues at a station over the threshold), like NWS's per warning;
    # (3) the threshold is the one with the highest POD whose object FAR is at
    #     or below the NWS FAR.
    ft = pd.to_datetime(frame["issue"], utc=True)
    best = {}
    for (st, t), sc in zip(zip(frame["station"], ft), frame[score_col]):
        best.setdefault(st, []).append((t, sc))
    win = []
    for st, on in zip(cat["station"], pd.to_datetime(cat["onset"], utc=True)):
        vals = [sc for t, sc in best.get(st, []) if on - pd.Timedelta(minutes=60) <= t < on and pd.notna(sc)]
        win.append(max(vals) if vals else np.nan)
    cat["model_best_60"] = win
    sc_cat = cat[cat["model_best_60"].notna()]
    res = {"eligible_events": int(len(cat)), "eligible_events_scoreable": int(len(sc_cat)), "eligibility": elig,
           "nws": {"pod": float(sc_cat["warned"].mean()) if len(sc_cat) else float("nan"),
                   "pod_all_eligible": float(cat["warned"].mean()), "far": nws_far,
                   "warnings_with_station": n_w, "warnings_skipped_no_station_or_data": n_skipped}}
    if not np.isnan(nws_far) and len(sc_cat):
        chosen = None
        for thr in sorted(sc_cat["model_best_60"].unique()):       # low threshold = high POD
            far, n_obj = alert_object_far(frame_far, score_col, thr, allstrict)
            if n_obj and far <= nws_far:
                chosen = (thr, far, n_obj)
                break
        if chosen is None:
            res["model"] = {"note": "no threshold reaches the NWS false-alarm rate"}
        else:
            thr, far, n_obj = chosen
            res["model"] = {"threshold": float(thr), "far_objects": float(far), "alert_objects": int(n_obj),
                            "pod": float((sc_cat["model_best_60"] >= thr).mean())}
    res["note"] = ("Same eligible onsets for both (a scoreable model row in the 60 min before onset). "
                   "NWS FAR per warning; model FAR per alert object (consecutive hourly issues over the "
                   "threshold at one station; false alarm if no strict onset from its first issue to 60 min "
                   "after its last). Model alert objects are weighted by day weight (day sample).")
    return res


def alert_object_far(frame: pd.DataFrame, score_col: str, thr: float, strict: pd.DataFrame,
                     horizon_min: int = 60) -> tuple[float, int]:
    """Weighted FAR over alert objects and their count. An object is a run of
    issues at one station with score >= thr, consecutive hours (gap <= 60
    min). False alarm if no strict onset in (first issue, last issue + horizon].
    Each object carries the largest row weight in it (its day's weight)."""
    # AI-assisted (Claude), 2026-11-27, see ai_log.md
    f = frame.loc[frame[score_col] >= thr, ["station", "issue", "weight"]].copy()
    if f.empty:
        return float("nan"), 0
    f["issue"] = pd.to_datetime(f["issue"], utc=True)
    f = f.sort_values(["station", "issue"])
    new = (f["station"] != f["station"].shift()) | (f["issue"].diff() > pd.Timedelta(minutes=60))
    f["obj"] = new.cumsum()
    o = f.groupby("obj").agg(station=("station", "first"), t0=("issue", "first"), t1=("issue", "last"),
                             w=("weight", "max"))
    on = strict.assign(onset=pd.to_datetime(strict["onset"], utc=True)).groupby("station")["onset"]
    on = {s: np.sort(g.dt.tz_convert(None).to_numpy()) for s, g in on}
    fa = np.zeros(len(o), bool)
    for j, r in enumerate(o.itertuples(index=False)):
        ts = on.get(r.station)
        lo = r.t0.tz_convert(None).to_datetime64()
        hi = (r.t1 + pd.Timedelta(minutes=horizon_min)).tz_convert(None).to_datetime64()
        fa[j] = ts is None or not ((ts > lo) & (ts <= hi)).any()
    w = o["w"].to_numpy(float)
    return float(w[fa].sum() / w.sum()), int(len(o))
