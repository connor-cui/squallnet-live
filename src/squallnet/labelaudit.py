# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""Audit mode for Connor's own blind check of the FROZEN label.

The audit protocol (sample sizes, seed, how non-events are drawn, what counts
as a squall) is Connor's: he writes and registers it before drawing. This
module only does what the protocol will need, and differs from the G1 rounds
in `handcheck.py`:

- It samples the frozen catalog (`catalog_final.parquet`) and refuses any
  other label version (default: final-df7aa4e7ceb3).
- It does NOT exclude events judged in earlier rounds: no human has judged
  them, and the overlap lets Connor's verdicts be compared with Claude's.
- Besides strict events it can draw two kinds of non-events, so recall can be
  studied: catalogued drops the label did NOT call strict ("nonstrict"), and
  random station-times away from every catalogued drop ("random").
- Ids are C001, C002, ... in a new folder, so they can't be confused with
  Claude's B-ids.
- The id-to-event map is written only to the gitignored data/interim folder.
  The committed draw record holds just its hash. The map is read by the panel
  builder and by `results`, which refuses to run until every id has a verdict.
- Development winters only (2020-21 to 2024-25); the holdout is never sampled.

Additions (AI-assisted (Claude), 2026-12-07, see ai_log.md; round-3 research
report, Phase 1 step 1.4):
- A second human rater ("b") judges the same ids in a separate file, so
  agreement between two people (Cohen's kappa and Gwet's AC1) can be reported.
  An AI's verdicts never count as the second rater.
- The draw records the size of each pool it sampled from (strict events,
  non-strict drops, eligible random station-hours, and radar skips per kind),
  so `results` can estimate recall: of all true squalls in the development
  winters, the share the label caught. Pools and estimator are documented in
  `recall_estimate`.

Nothing here is run on real data by Claude. Connor runs the draw with his
own seed (see docs/isef/label_audit_requirements.md).
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import config
from .handcheck import VERDICTS, wilson

FROZEN_LABEL = "final-df7aa4e7ceb3"
KINDS = ("event", "nonstrict", "random")
CATEGORIES = ("squall", "not_squall", "unsure")
RATERS = ("connor", "b")
MAP_COLUMNS = ["blind_id", "kind", "station", "onset", "event_class", "strict", "label_version"]
VERDICT_COLUMNS = ["blind_id", "verdict", "note", "checked_at_utc"]


def audit_paths() -> dict:
    vis = config.PROCESSED / "label_audit"
    hidden = config.INTERIM / "label_audit"
    return {"dir": vis, "hidden_dir": hidden,
            "ids": vis / "audit_ids.csv",                    # blind ids only, in judging order
            "record": vis / "draw_record.json",              # seed, counts, hashes; no event information
            "verdicts": vis / "verdicts.csv",
            "verdicts_b": vis / "verdicts_rater_b.csv",      # second human rater, same ids
            "map": hidden / "hidden_map.csv",                # do not open until every verdict is in
            "skipped": hidden / "radar_skipped.csv",
            "panels": config.RESULTS / "label_audit_panels",
            "results": config.RESULTS / "label_audit_results.json"}


def _sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _dev(onsets: pd.Series) -> pd.Series:
    w = pd.to_datetime(onsets, utc=True).map(lambda t: config.winter_of(t.to_pydatetime()))
    return w.isin(config.HANDCHECK_WINTERS) & ~w.isin(config.SPLITS["holdout"])


def _far_from(st: str, t: pd.Timestamp, by_station: dict, hours: float) -> bool:
    on = by_station.get(st)
    if on is None or not len(on):
        return True
    return bool((np.abs(on - t.to_datetime64()) > np.timedelta64(int(hours * 60), "m")).all())


def _far_mask(stations: pd.Series, times: pd.Series, by_station: dict, hours: float) -> np.ndarray:
    """Vectorised _far_from: True where no catalogued drop at that station lies
    within `hours` of the time."""
    tol = np.timedelta64(int(hours * 60), "m")
    t_all = pd.to_datetime(times, utc=True).dt.tz_convert(None).to_numpy("datetime64[m]")
    out = np.ones(len(t_all), bool)
    st = np.asarray(stations)
    for s, on in by_station.items():
        sel = np.flatnonzero(st == s)
        if not len(sel) or not len(on):
            continue
        on = np.sort(on)
        t = t_all[sel]
        k = np.searchsorted(on, t)
        near = np.zeros(len(t), bool)
        for j in (k - 1, k):
            ok = (j >= 0) & (j < len(on))
            near[ok] |= np.abs(on[j[ok]] - t[ok]) <= tol
        out[sel] = ~near
    return out


def draw(catalog: pd.DataFrame, coverage: pd.DataFrame | None, stations: list, seed: int,
         n_events: int, n_nonstrict: int = 0, n_random: int = 0, has_radar=None,
         label_version: str = FROZEN_LABEL, min_coverage: float = 0.8,
         clear_hours: float = 3.0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Seeded draw of strict events, non-strict drops and random times, shuffled
    into one blind list with C-ids. Each kind gets its own random stream from
    `seed`, so changing one count doesn't change the others' picks. Items whose
    radar is unavailable (has_radar(time) is False) are skipped and logged; the
    skip depends only on radar, never on the label. Returns (hidden map, skipped)."""
    cat = catalog.copy()
    versions = set(cat["label_version"].unique())
    if versions != {label_version}:
        raise SystemExit(f"catalog label {sorted(versions)} is not the frozen label {label_version}")
    cat["onset"] = pd.to_datetime(cat["onset"], utc=True)
    cat = cat[_dev(cat["onset"])].reset_index(drop=True)
    strict = cat["strict"].astype(bool)
    pools = {"event": cat[strict], "nonstrict": cat[~strict]}
    picks, skipped = [], []

    def take(kind, cand, n, rng, accept=None):
        got = 0
        for i in rng.permutation(len(cand)):
            if got >= n:
                break
            r = cand.iloc[i]
            if accept is not None and not accept(r):
                continue
            if has_radar is not None and not has_radar(r["onset"]):
                skipped.append({"kind": kind, "station": r["station"], "onset": r["onset"].isoformat()})
                continue
            picks.append({"kind": kind, "station": r["station"], "onset": r["onset"],
                          "event_class": r.get("event_class", ""), "strict": bool(r.get("strict", False))})
            got += 1
        return got

    pool = {"event": int(len(pools["event"])), "nonstrict": int(len(pools["nonstrict"])),
            "random_station_hours": 0}
    for k, kind in enumerate(("event", "nonstrict")):
        n = (n_events, n_nonstrict)[k]
        if n:
            got = take(kind, pools[kind].reset_index(drop=True), n, np.random.default_rng([seed, k]))
            if got < n:
                raise SystemExit(f"only {got} {kind} items available for {n} requested")
    if n_random:
        if coverage is None or not len(coverage):
            raise SystemExit("random non-events need the 1-minute coverage table (onemin_coverage.parquet)")
        cov = coverage.copy()
        cov["hour"] = pd.to_datetime(cov["hour"], utc=True)
        cov = cov[(cov["frac"] >= min_coverage) & cov["station"].isin(stations) & _dev(cov["hour"])]
        cov = cov.reset_index(drop=True)
        by_station = {s: g["onset"].dt.tz_convert(None).to_numpy("datetime64[m]")
                      for s, g in cat.groupby("station")}              # every catalogued drop, strict or not
        rng = np.random.default_rng([seed, 2])
        minutes = rng.integers(0, 60, size=len(cov))
        cand = pd.DataFrame({"station": cov["station"],
                             "onset": cov["hour"] + pd.to_timedelta(minutes, unit="m"),
                             "event_class": "none", "strict": False})
        pool["random_station_hours"] = int(_far_mask(cand["station"], cand["onset"], by_station,
                                                     clear_hours).sum())
        pool["random_hours_before_clear_rule"] = int(len(cand))   # the gap: hours near a catalogued drop
        got = take("random", cand, n_random, rng,
                   accept=lambda r: _far_from(r["station"], r["onset"].tz_convert(None), by_station, clear_hours))
        if got < n_random:
            raise SystemExit(f"only {got} random items available for {n_random} requested")
    m = pd.DataFrame(picks)
    m = m.iloc[np.random.default_rng([seed, 3]).permutation(len(m))].reset_index(drop=True)
    m["blind_id"] = [f"C{k + 1:03d}" for k in range(len(m))]
    m["onset"] = m["onset"].map(lambda t: pd.Timestamp(t).isoformat())
    m["label_version"] = label_version
    sk = pd.DataFrame(skipped, columns=["kind", "station", "onset"])
    out = m[MAP_COLUMNS].copy()
    pool["radar_skipped"] = {k: int((sk["kind"] == k).sum()) for k in KINDS}
    pool["drawn"] = {k: int((out["kind"] == k).sum()) for k in KINDS}
    out.attrs["pool_sizes"] = pool                      # recorded by write_draw; used for recall
    return out, sk


def write_draw(hidden_map: pd.DataFrame, skipped: pd.DataFrame, seed: int, counts: dict,
               catalog_path: Path, paths: dict | None = None) -> dict:
    """Write the draw once: ids (public), hidden map (gitignored), and a draw
    record with the seed, counts and hashes. Refuses to redraw."""
    paths = paths or audit_paths()
    if paths["map"].exists() or paths["record"].exists():
        raise SystemExit("the audit has already been drawn; it is drawn once")
    paths["dir"].mkdir(parents=True, exist_ok=True)
    paths["hidden_dir"].mkdir(parents=True, exist_ok=True)
    hidden_map.to_csv(paths["map"], index=False)
    skipped.to_csv(paths["skipped"], index=False)
    hidden_map[["blind_id"]].to_csv(paths["ids"], index=False)
    rec = {"drawn_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "seed": seed,
           "counts_requested": counts, "n_items": len(hidden_map), "n_radar_skipped": len(skipped),
           "label_version": str(hidden_map["label_version"].iloc[0]) if len(hidden_map) else None,
           "catalog_sha256": _sha(catalog_path), "hidden_map_sha256": _sha(paths["map"]),
           "pool_sizes": hidden_map.attrs.get("pool_sizes")}     # counts only, no event information
    paths["record"].write_text(json.dumps(rec, indent=2))
    return rec


def load_map(paths: dict | None = None) -> pd.DataFrame:
    """The hidden map, after checking it is the file the draw wrote."""
    paths = paths or audit_paths()
    rec = json.loads(paths["record"].read_text())
    if _sha(paths["map"]) != rec["hidden_map_sha256"]:
        raise SystemExit("the hidden map differs from the one recorded at the draw")
    return pd.read_csv(paths["map"])


def record_verdict(blind_id: str, verdict: str, note: str = "", paths: dict | None = None,
                   rater: str = "connor") -> None:
    """One verdict per id, in id order; the first verdict stands. rater "b" is
    the second human rater, who judges the same ids into a separate file."""
    paths = paths or audit_paths()
    if rater not in RATERS:
        raise ValueError(f"rater must be one of {RATERS}")
    vfile = paths["verdicts"] if rater == "connor" else paths["verdicts_b"]
    if verdict not in VERDICTS.values():
        raise ValueError(f"verdict must be one of {sorted(VERDICTS.values())}")
    ids = pd.read_csv(paths["ids"])["blind_id"].tolist()
    if blind_id not in ids:
        raise ValueError(f"unknown audit id {blind_id}")
    done = pd.read_csv(vfile) if vfile.exists() else pd.DataFrame(columns=VERDICT_COLUMNS)
    if blind_id in set(done["blind_id"]):
        raise ValueError(f"{blind_id} already judged; the first verdict stands")
    expected = next(i for i in ids if i not in set(done["blind_id"]))
    if blind_id != expected:
        raise ValueError(f"judge in order: next is {expected}, not {blind_id}")
    pd.DataFrame([{"blind_id": blind_id, "verdict": verdict, "note": note,
                   "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}]).to_csv(
        vfile, mode="a", header=not vfile.exists(), index=False)


def _claude_verdicts() -> pd.DataFrame:
    """Claude's G1-round verdicts (rounds 1-4), joined per round on blind id."""
    from .handcheck import round_paths
    parts = []
    for k in range(1, 10):
        rp = round_paths(k)
        if not (rp["blind"].exists() and rp["verdicts"].exists()):
            continue
        b = pd.read_csv(rp["blind"])
        v = pd.read_csv(rp["verdicts"]).drop_duplicates("blind_id", keep="first")
        parts.append(b.merge(v, on="blind_id")[["station", "onset", "verdict"]].assign(round=k))
    if not parts:
        return pd.DataFrame(columns=["station", "onset", "verdict", "round"])
    out = pd.concat(parts, ignore_index=True)
    out["onset"] = pd.to_datetime(out["onset"], utc=True)
    return out


def _kappa(a: pd.Series, b: pd.Series) -> float:
    cats = sorted(set(a) | set(b))
    if len(a) == 0:
        return float("nan")
    po = float((a.to_numpy() == b.to_numpy()).mean())
    pe = sum(float((a == c).mean()) * float((b == c).mean()) for c in cats)
    return float("nan") if pe >= 1 else (po - pe) / (1 - pe)


def gwet_ac1(a: pd.Series, b: pd.Series, categories=CATEGORIES) -> float:
    """Gwet's AC1 for two raters (Gwet 2008, Br. J. Math. Stat. Psychol. 61:29-48).
    Unlike kappa it stays stable when one category is rare or dominant."""
    a, b = pd.Series(a).reset_index(drop=True), pd.Series(b).reset_index(drop=True)
    q = len(categories)
    if len(a) == 0 or q < 2:
        return float("nan")
    pa = float((a == b).mean())
    pi = [(float((a == c).mean()) + float((b == c).mean())) / 2 for c in categories]
    pe = sum(x * (1 - x) for x in pi) / (q - 1)
    return float("nan") if pe >= 1 else (pa - pe) / (1 - pe)


def _agreement(x: pd.Series, y: pd.Series, names=("a", "b")) -> dict:
    t = pd.DataFrame({names[0]: x.to_numpy(), names[1]: y.to_numpy()})
    return {"n": len(t),
            "table": {f"{names[0]}={i}|{names[1]}={j}": int(n) for (i, j), n in t.groupby(list(names)).size().items()},
            "percent_agreement": float((t[names[0]] == t[names[1]]).mean()) if len(t) else float("nan"),
            "cohen_kappa": _kappa(t[names[0]], t[names[1]]), "gwet_ac1": gwet_ac1(t[names[0]], t[names[1]])}


def recall_estimate(by_kind: dict, pool: dict | None, n_sim: int = 20000, seed: int = 0,
                    random_window_min: float = 60.0) -> dict:
    """Estimated recall of the label on the development winters, with a 95%
    interval from Jeffreys Beta draws of each kind's squall share (unsure
    verdicts left out):

        caught = N_event * share_event
        missed = N_nonstrict * share_nonstrict + N_random_hours * share_random
        recall = caught / (caught + missed)

    N_k is the pool size times the share of that pool with radar (draws over
    draws + radar skips): skips depend only on radar, never on the label. A
    squall verdict on a random item means an uncatalogued squall at that
    station-hour. Without random items the result only counts the non-strict
    misses, so it is an UPPER bound and is labelled so.

    Units (review fix 2026-12-08): catches are counted per event, so a random
    item must be judged as "a squall ONSET inside the window shown", not "a
    squall in progress". With a window of W minutes around a random time, each
    missed onset is counted W/60 times on average per station-hour, so the
    random term is divided by W/60 (W = random_window_min; the audit panels
    span -30 to +30 min, so 60). Known gap, not corrected: the random pool
    leaves out hours within the draw's clear-hours of any catalogued drop
    (pool random_hours_before_clear_rule vs random_station_hours), so missed
    squalls right next to catalogued drops are never sampled; that biases
    recall upward."""
    if not pool or "event" not in by_kind or "nonstrict" not in by_kind:
        return {"available": False, "why": "needs pool sizes from the draw and both event and nonstrict items"}
    for k, d in by_kind.items():
        if d["squall"] + d["not_squall"] == 0:
            return {"available": False, "why": f"no decided (squall / not squall) verdicts for kind {k}"}
    rng = np.random.default_rng(seed)
    terms, point = {}, {}
    sizes = {"event": pool["event"], "nonstrict": pool["nonstrict"], "random": pool.get("random_station_hours", 0)}
    for k in ("event", "nonstrict", "random"):
        if k not in by_kind:
            continue
        d = by_kind[k]
        decided = d["squall"] + d["not_squall"]
        drawn, skipped = pool["drawn"].get(k, 0), pool["radar_skipped"].get(k, 0)
        n_pool = sizes[k] * (drawn / (drawn + skipped) if drawn + skipped else 1.0)
        if k == "random":
            n_pool /= random_window_min / 60.0
        terms[k] = n_pool * rng.beta(d["squall"] + 0.5, decided - d["squall"] + 0.5, n_sim)
        point[k] = n_pool * (d["squall"] / decided if decided else np.nan)
    missed = terms["nonstrict"] + terms.get("random", 0.0)
    sims = terms["event"] / (terms["event"] + missed)
    pt = point["event"] / (point["event"] + point["nonstrict"] + point.get("random", 0.0))
    return {"available": True, "upper_bound_only": "random" not in terms, "recall": float(pt),
            "ci95": [float(np.nanquantile(sims, 0.025)), float(np.nanquantile(sims, 0.975))],
            "estimated_true_squalls": {k: float(v) for k, v in point.items()},
            "random_window_min": random_window_min,
            "random_hours_excluded_near_drops": (pool.get("random_hours_before_clear_rule", 0)
                                                 - pool.get("random_station_hours", 0)) if "random" in terms else None,
            "method": "Jeffreys Beta draws per kind; pools scaled by radar availability; unsure excluded; "
                      "random items judged as an onset inside the window; near-drop hours not sampled "
                      "(upward bias)"}


def results(paths: dict | None = None, claude: pd.DataFrame | None = None) -> dict:
    """Unblinded counts, only after every id has a verdict: squall share per
    kind with 95% Wilson intervals, unsure counts, and agreement with Claude's
    earlier verdicts on the events both judged. Numbers only; no interpretation."""
    paths = paths or audit_paths()
    ids = pd.read_csv(paths["ids"])["blind_id"]
    v = pd.read_csv(paths["verdicts"]) if paths["verdicts"].exists() else pd.DataFrame(columns=VERDICT_COLUMNS)
    missing = sorted(set(ids) - set(v["blind_id"]))
    if missing:
        raise SystemExit(f"{len(missing)} ids have no verdict yet (next: {missing[0]}); "
                         "finish judging before unblinding")
    m = load_map(paths).merge(v.drop_duplicates("blind_id", keep="first"), on="blind_id")
    rec = json.loads(paths["record"].read_text())
    out = {"run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "seed": rec["seed"],
           "label_version": rec["label_version"], "hidden_map_sha256": rec["hidden_map_sha256"], "by_kind": {}}
    for kind in KINDS:
        d = m[m["kind"] == kind]
        if not len(d):
            continue
        sq, un = int((d["verdict"] == "squall").sum()), int((d["verdict"] == "unsure").sum())
        decided = len(d) - un
        out["by_kind"][kind] = {"n": len(d), "squall": sq, "not_squall": int((d["verdict"] == "not_squall").sum()),
                                "unsure": un, "squall_share_of_decided": sq / decided if decided else float("nan"),
                                "wilson95_of_decided": wilson(sq, decided),
                                "squall_share_unsure_as_not": sq / len(d), "wilson95_unsure_as_not": wilson(sq, len(d))}
    claude = _claude_verdicts() if claude is None else claude
    mm = m.assign(onset=pd.to_datetime(m["onset"], utc=True))
    both = mm.merge(claude, on=["station", "onset"], suffixes=("_connor", "_claude"))
    if len(both):
        out["agreement_with_claude"] = {
            "n_overlap": len(both),
            "table": {f"connor={a}|claude={b}": int(n) for (a, b), n in
                      both.groupby(["verdict_connor", "verdict_claude"]).size().items()},
            "percent_agreement": float((both["verdict_connor"] == both["verdict_claude"]).mean()),
            "cohen_kappa": _kappa(both["verdict_connor"], both["verdict_claude"])}
    else:
        out["agreement_with_claude"] = {"n_overlap": 0}
    # second human rater: reported only once every id has a rater-b verdict
    if paths.get("verdicts_b") is not None and paths["verdicts_b"].exists():
        vb = pd.read_csv(paths["verdicts_b"]).drop_duplicates("blind_id", keep="first")
        if set(ids) - set(vb["blind_id"]):
            out["rater_b"] = {"complete": False, "n_judged": int(len(vb)), "n_ids": int(len(ids))}
        else:
            ab = m[["blind_id", "kind", "verdict"]].merge(vb[["blind_id", "verdict"]], on="blind_id",
                                                          suffixes=("_connor", "_b"))
            out["rater_b"] = {"complete": True,
                              "all": _agreement(ab["verdict_connor"], ab["verdict_b"], ("connor", "b")),
                              "by_kind": {k: _agreement(g["verdict_connor"], g["verdict_b"], ("connor", "b"))
                                          for k, g in ab.groupby("kind")}}
    else:
        out["rater_b"] = {"complete": False, "n_judged": 0}
    out["recall"] = recall_estimate(out["by_kind"], rec.get("pool_sizes"))
    paths["results"].parent.mkdir(parents=True, exist_ok=True)
    paths["results"].write_text(json.dumps(out, indent=2, default=str))
    return out
