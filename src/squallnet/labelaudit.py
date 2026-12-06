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
MAP_COLUMNS = ["blind_id", "kind", "station", "onset", "event_class", "strict", "label_version"]
VERDICT_COLUMNS = ["blind_id", "verdict", "note", "checked_at_utc"]


def audit_paths() -> dict:
    vis = config.PROCESSED / "label_audit"
    hidden = config.INTERIM / "label_audit"
    return {"dir": vis, "hidden_dir": hidden,
            "ids": vis / "audit_ids.csv",                    # blind ids only, in judging order
            "record": vis / "draw_record.json",              # seed, counts, hashes; no event information
            "verdicts": vis / "verdicts.csv",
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
        got = take("random", cand, n_random, rng,
                   accept=lambda r: _far_from(r["station"], r["onset"].tz_convert(None), by_station, clear_hours))
        if got < n_random:
            raise SystemExit(f"only {got} random items available for {n_random} requested")
    m = pd.DataFrame(picks)
    m = m.iloc[np.random.default_rng([seed, 3]).permutation(len(m))].reset_index(drop=True)
    m["blind_id"] = [f"C{k + 1:03d}" for k in range(len(m))]
    m["onset"] = m["onset"].map(lambda t: pd.Timestamp(t).isoformat())
    m["label_version"] = label_version
    return m[MAP_COLUMNS], pd.DataFrame(skipped, columns=["kind", "station", "onset"])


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
           "catalog_sha256": _sha(catalog_path), "hidden_map_sha256": _sha(paths["map"])}
    paths["record"].write_text(json.dumps(rec, indent=2))
    return rec


def load_map(paths: dict | None = None) -> pd.DataFrame:
    """The hidden map, after checking it is the file the draw wrote."""
    paths = paths or audit_paths()
    rec = json.loads(paths["record"].read_text())
    if _sha(paths["map"]) != rec["hidden_map_sha256"]:
        raise SystemExit("the hidden map differs from the one recorded at the draw")
    return pd.read_csv(paths["map"])


def record_verdict(blind_id: str, verdict: str, note: str = "", paths: dict | None = None) -> None:
    """One verdict per id, in id order; the first verdict stands."""
    paths = paths or audit_paths()
    if verdict not in VERDICTS.values():
        raise ValueError(f"verdict must be one of {sorted(VERDICTS.values())}")
    ids = pd.read_csv(paths["ids"])["blind_id"].tolist()
    if blind_id not in ids:
        raise ValueError(f"unknown audit id {blind_id}")
    done = pd.read_csv(paths["verdicts"]) if paths["verdicts"].exists() else pd.DataFrame(columns=VERDICT_COLUMNS)
    if blind_id in set(done["blind_id"]):
        raise ValueError(f"{blind_id} already judged; the first verdict stands")
    expected = next(i for i in ids if i not in set(done["blind_id"]))
    if blind_id != expected:
        raise ValueError(f"judge in order: next is {expected}, not {blind_id}")
    pd.DataFrame([{"blind_id": blind_id, "verdict": verdict, "note": note,
                   "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}]).to_csv(
        paths["verdicts"], mode="a", header=not paths["verdicts"].exists(), index=False)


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
    paths["results"].parent.mkdir(parents=True, exist_ok=True)
    paths["results"].write_text(json.dumps(out, indent=2, default=str))
    return out
