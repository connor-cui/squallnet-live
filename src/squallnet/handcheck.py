# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Hand-check tool: Connor judges random catalog events on archived radar.

Run (Connor):  python -m squallnet.cli handcheck --seed <seed>

How it stays fair (revised after the Stage 1 audit):
- The sample is drawn ONCE per label version and saved as a fixed queue
  (handcheck_queue.csv: order, station, onset, label_version, seed). Later
  sessions continue the same queue in order, so no event can be skipped by
  quitting and re-sampling, and "the first 50" is fixed before any verdict.
- Verdicts (handcheck.csv) carry the label_version; G1 precision only uses
  verdicts on the current label version's queue.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import config

QUEUE_COLUMNS = ["queue_order", "station", "onset", "event_class", "label_version", "sample_seed"]
HANDCHECK_COLUMNS = ["queue_order", "station", "onset", "event_class", "label_version",
                     "verdict", "note", "checked_at_utc"]
VERDICTS = {"y": "squall", "n": "not_squall", "u": "unsure"}

# IEM archived NEXRAD N0Q composite, every 5 min since 13 Nov 2010 (checked
# 2026-11-25 against IEM docs and radmap.php source). RadMap draws radar,
# counties and warning polygons in a box around the station; `ts` is UTC and
# rounded down to 5 minutes; a missing radar file gives a map without radar.
RADAR_IMG = ("https://mesonet.agron.iastate.edu/archive/data/{y:%Y/%m/%d}/GIS/"
             "uscomp/n0q_{t:%Y%m%d%H%M}.png")
# No warning-polygon layer: NWS warnings are a baseline the model is scored
# against, so the judge must not see them (Stage-1b audit).
RADMAP = ("https://mesonet.agron.iastate.edu/GIS/radmap.php?layers[]=nexrad&layers[]=uscounties"
          "&bbox={x0:.2f},{y0:.2f},{x1:.2f},{y1:.2f}&ts={t:%Y%m%d%H%M}&width=640&height=480")


def radar_links(onset: pd.Timestamp, offsets_min=(-30, -15, 0, 15, 30), lat: float | None = None,
                lon: float | None = None, half_deg: float = 1.5) -> list[str]:
    out = []
    for off in offsets_min:
        t = (onset + pd.Timedelta(minutes=off)).floor("5min")
        if lat is not None and lon is not None:
            out.append(RADMAP.format(x0=lon - half_deg, y0=lat - half_deg, x1=lon + half_deg,
                                     y1=lat + half_deg, t=t))
        else:
            out.append(RADAR_IMG.format(y=t, t=t))
    return out


def sample_events(catalog: pd.DataFrame, n: int, seed: int, classes=("squall",)) -> pd.DataFrame:
    """Seeded random sample (random order) of events from hand-check winters only."""
    cat = catalog.copy()
    cat["onset"] = pd.to_datetime(cat["onset"], utc=True)
    winters = cat["onset"].map(lambda t: config.winter_of(t.to_pydatetime()))
    cat = cat[winters.isin(config.HANDCHECK_WINTERS) & ~winters.isin(config.SPLITS["holdout"])
              & cat["event_class"].isin(classes)].reset_index(drop=True)
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(cat))[:n]
    return cat.iloc[order].reset_index(drop=True)


def make_queue(catalog: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    s = sample_events(catalog, n, seed)
    q = pd.DataFrame({"queue_order": np.arange(1, len(s) + 1), "station": s["station"],
                      "onset": s["onset"].map(lambda t: t.isoformat()),
                      "event_class": s["event_class"],
                      "label_version": s["label_version"], "sample_seed": seed})
    return q[QUEUE_COLUMNS]


# ---------- near-miss side samples (do relaxed rules add real squalls?) -------
SIDE_GROUPS = {
    # recovered within 90 min, but fewer than 2 of the 3 supporting signals
    "near_signals": lambda c: (c["event_class"] == "other") & c["recovered"].astype(bool) & (c["n_signals"] < 2),
    # 2+ signals, but visibility not back to 2 mi within 90 min (and not synoptic)
    "near_recovery": lambda c: (c["event_class"] == "other") & ~c["recovered"].astype(bool) & (c["n_signals"] >= 2),
}


def make_side_queue(catalog: pd.DataFrame, n_each: int, seed: int) -> pd.DataFrame:
    """Seeded random sample from each near-miss group (hand-check winters only).
    Kept apart from the G1 queue: it decides whether a relaxed label would add
    real squalls, before any model is trained."""
    cat = catalog.copy()
    cat["onset"] = pd.to_datetime(cat["onset"], utc=True)
    w = cat["onset"].map(lambda t: config.winter_of(t.to_pydatetime()))
    cat = cat[w.isin(config.HANDCHECK_WINTERS)].reset_index(drop=True)
    rng = np.random.default_rng(seed)
    parts = []
    for g, rule in SIDE_GROUPS.items():
        sub = cat[rule(cat)].reset_index(drop=True)
        sub = sub.iloc[rng.permutation(len(sub))[:n_each]]
        parts.append(sub.assign(group=g))
    s = pd.concat(parts, ignore_index=True)
    return pd.DataFrame({"queue_order": np.arange(1, len(s) + 1), "group": s["group"], "station": s["station"],
                         "onset": s["onset"].map(lambda t: t.isoformat()), "event_class": s["event_class"],
                         "label_version": s["label_version"], "sample_seed": seed})


def record_verdict(path: Path, queue_row, verdict: str, note: str = "") -> None:
    """Non-interactive verdict (used when judging from saved panels)."""
    if verdict not in VERDICTS.values():
        raise ValueError(f"verdict must be one of {sorted(VERDICTS.values())}")
    append_verdict(path, dict(queue_order=queue_row.queue_order, station=queue_row.station,
                              onset=queue_row.onset, event_class=queue_row.event_class,
                              label_version=queue_row.label_version, verdict=verdict, note=note,
                              checked_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds")))


def load_csv(path: Path, columns) -> pd.DataFrame:
    if Path(path).exists():
        return pd.read_csv(path)
    return pd.DataFrame(columns=columns)


def load_handcheck(path: Path) -> pd.DataFrame:
    return load_csv(path, HANDCHECK_COLUMNS)


def append_verdict(path: Path, row: dict) -> None:
    path = Path(path)
    pd.DataFrame([row], columns=HANDCHECK_COLUMNS).to_csv(
        path, mode="a", header=not path.exists(), index=False)


def precision_first(handcheck: pd.DataFrame, queue: pd.DataFrame, version: str, n: int = 50) -> dict:
    """Precision over the first n queue positions of this label version.
    'unsure' counts as not a squall; unjudged positions are reported."""
    q = queue[queue["label_version"] == version].sort_values("queue_order").head(n)
    # merge on the event itself (not the queue position alone), first verdict wins
    keys = ["queue_order", "station", "onset"]
    h = handcheck[handcheck["label_version"] == version].drop_duplicates(keys, keep="first")
    j = q.merge(h[keys + ["verdict"]], on=keys, how="left")
    judged = j["verdict"].notna()
    yes = int((j["verdict"] == "squall").sum())
    return {"queue_positions": len(q), "judged": int(judged.sum()),
            "unjudged": int((~judged).sum()), "true_squalls": yes,
            "precision": yes / int(judged.sum()) if judged.any() else float("nan")}


def run_interactive(catalog_path: Path, queue_path: Path, out_path: Path, n: int, seed: int,
                    ask=input, show=print) -> None:
    catalog = pd.read_parquet(catalog_path)
    st_p = config.PROCESSED / "stations_v1.csv"
    coords = {}
    if st_p.exists():
        st = pd.read_csv(st_p)
        coords = dict(zip(st["station"], zip(st["lat"], st["lon"])))
    versions = catalog["label_version"].unique()
    if len(versions) != 1:
        raise ValueError(f"catalog mixes label versions {list(versions)}; rebuild it")
    version = versions[0]
    queue = load_csv(queue_path, QUEUE_COLUMNS)
    mine = queue[queue["label_version"] == version]
    if mine.empty:
        mine = make_queue(catalog, n, seed)
        mine.to_csv(queue_path, mode="a", header=not Path(queue_path).exists(), index=False)
        show(f"New queue of {len(mine)} events for label version {version} (seed {seed}).")
    elif int(mine["sample_seed"].iloc[0]) != seed:
        show(f"Queue for this label version already exists (seed {int(mine['sample_seed'].iloc[0])}); "
             "continuing it. The --seed given now is ignored.")
    done = set(load_handcheck(out_path).query("label_version == @version")["queue_order"])
    todo = mine[~mine["queue_order"].isin(done)].sort_values("queue_order")
    show(f"{len(todo)} events left. Answer y (squall), n (not), u (unsure), q (quit).")
    for ev in todo.itertuples(index=False):
        onset = pd.Timestamp(ev.onset)
        row = catalog[(catalog["station"] == ev.station) &
                      (pd.to_datetime(catalog["onset"], utc=True) == onset)].iloc[0]
        show(f"\n[{ev.queue_order}] {ev.station}  onset {onset:%Y-%m-%d %H:%M} UTC  "
             f"min vis {row.min_vis_mi:.2f} mi  signals {row.n_signals}")
        ll = coords.get(ev.station, (None, None))
        for u in radar_links(onset, lat=ll[0], lon=ll[1]):
            show("   " + u)
        while True:
            a = ask("verdict [y/n/u/q]: ").strip().lower()
            if a in VERDICTS or a == "q":
                break
        if a == "q":
            return
        note = ask("note (optional): ").strip()
        append_verdict(out_path, dict(
            queue_order=ev.queue_order, station=ev.station, onset=ev.onset,
            event_class=ev.event_class, label_version=version, verdict=VERDICTS[a], note=note,
            checked_at_utc=datetime.now(timezone.utc).isoformat(timespec="seconds")))


# ---------- blind judging (revised after the Stage-1b audit) ------------------
# G1 events and near-miss side events are shuffled into ONE blind queue with
# anonymous ids. Panels show only the id (no class, no signal count, no warning
# polygons), so a verdict can't echo the label or the NWS. The mapping from id
# to event is kept in handcheck_blind.csv and not consulted while judging.
BLIND_COLUMNS = ["blind_id", "source", "queue_order", "station", "onset", "event_class", "label_version"]
BLIND_VERDICT_COLUMNS = ["blind_id", "verdict", "note", "checked_at_utc"]


def make_blind(g1_queue: pd.DataFrame, side_queue: pd.DataFrame | None, seed: int) -> pd.DataFrame:
    parts = [g1_queue.assign(source="g1")]
    if side_queue is not None and len(side_queue):
        parts.append(side_queue.rename(columns={"group": "source"}))
    b = pd.concat(parts, ignore_index=True)
    b = b.iloc[np.random.default_rng(seed).permutation(len(b))].reset_index(drop=True)
    b["blind_id"] = [f"B{k + 1:03d}" for k in range(len(b))]
    return b[BLIND_COLUMNS]


def record_blind_verdict(blind: pd.DataFrame, verdicts_path: Path, blind_id: str, verdict: str,
                         note: str = "") -> None:
    """One verdict per blind id, in blind-id order; refuses re-judging."""
    if verdict not in VERDICTS.values():
        raise ValueError(f"verdict must be one of {sorted(VERDICTS.values())}")
    if blind_id not in set(blind["blind_id"]):
        raise ValueError(f"unknown blind id {blind_id}")
    done = load_csv(verdicts_path, BLIND_VERDICT_COLUMNS)
    if blind_id in set(done["blind_id"]):
        raise ValueError(f"{blind_id} already judged; the first verdict stands")
    expected = blind.loc[~blind["blind_id"].isin(done["blind_id"]), "blind_id"].iloc[0]
    if blind_id != expected:
        raise ValueError(f"judge in order: next is {expected}, not {blind_id}")
    pd.DataFrame([{"blind_id": blind_id, "verdict": verdict, "note": note,
                   "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}]).to_csv(
        verdicts_path, mode="a", header=not Path(verdicts_path).exists(), index=False)


# ---------- later rounds (added 2026-11-26 after G1 round 1 failed) -----------
# AI-assisted (Claude), 2026-11-26, see ai_log.md
# A revised label is re-checked on a FRESH blind draw: events judged in any
# earlier round are excluded (they were seen while revising the label). Events
# whose national radar composite is blank at onset are skipped BEFORE judging
# and logged: a blank CONUS composite in winter means missing data (round 1:
# 4 of 50 events on 2022-02-19), so the panel can't be judged. The skip depends
# only on radar availability, never on the label or a verdict.
def round_paths(k: int) -> dict:
    sfx = "" if k == 1 else f"_r{k}"
    return {"blind": config.PROCESSED / f"handcheck_blind{sfx}.csv",
            "queue": config.PROCESSED / f"handcheck_queue{sfx}.csv",
            "verdicts": config.PROCESSED / f"handcheck_blind_verdicts{sfx}.csv",
            "skipped": config.PROCESSED / f"handcheck_radar_skipped{sfx}.csv",
            "panels": config.RESULTS / ("handcheck_panels" if k == 1 else f"handcheck_panels{sfx}")}


def composite_has_echo(png: bytes) -> bool:
    """False for a blank (all-background) national composite image."""
    import io as _io

    import matplotlib.image as mpimg
    try:
        img = mpimg.imread(_io.BytesIO(png), format="png")
    except Exception:  # noqa: BLE001  (not a PNG, e.g. an error page)
        return False
    rgb = img[..., :3]
    if img.shape[-1] == 4:
        rgb = rgb[img[..., 3] > 0]
    return bool(rgb.size) and bool((rgb.reshape(-1, 3).max(axis=1) > 0).any())


def radar_available(client, onset: pd.Timestamp, offsets=(-30, -15, 0, 15, 30)) -> bool:
    """True if the national composite has echo at EVERY panel time (revised
    2026-11-26, Stage-1 audit: round 2 checked onset only, and B031 then had
    blank -30/-15 frames). A missing file (404) counts as no radar; any other
    failure raises, so a network hiccup can't silently change the draw."""
    import requests
    for off in offsets:
        t = (pd.Timestamp(onset) + pd.Timedelta(minutes=off)).floor("5min")
        try:
            r = client.get(RADAR_IMG.format(y=t, t=t))
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code == 404:
                return False
            raise
        if not composite_has_echo(r.content):
            return False
    return True


def _storm_excluded(s: pd.DataFrame, exclude: pd.DataFrame, coords: dict | None,
                    hours: float, km: float) -> np.ndarray:
    """True where an event lies within +/- hours AND km of any excluded event
    (same storm; Stage-1 audit 2026-11-26). Without coordinates, time only."""
    ex_t = pd.to_datetime(exclude["onset"], utc=True).dt.tz_convert(None).to_numpy("datetime64[m]")
    ex_st = exclude["station"].to_numpy()
    out = np.zeros(len(s), dtype=bool)
    for i, (st, on) in enumerate(zip(s["station"], pd.to_datetime(s["onset"], utc=True))):
        on64 = np.datetime64(on.tz_convert(None).to_datetime64(), "m")
        near_t = np.abs(ex_t - on64) <= np.timedelta64(int(hours * 60), "m")
        if not near_t.any():
            continue
        if coords is None or st not in coords:
            out[i] = True
            continue
        la, lo = coords[st]
        for other in ex_st[near_t]:
            if other not in coords:
                out[i] = True
                break
            la2, lo2 = coords[other]
            d = 6371.0 * 2 * np.arcsin(np.sqrt(np.sin(np.radians(la2 - la) / 2) ** 2 + np.cos(np.radians(la))
                                               * np.cos(np.radians(la2)) * np.sin(np.radians(lo2 - lo) / 2) ** 2))
            if d <= km:
                out[i] = True
                break
    return out


def make_queue_checked(catalog: pd.DataFrame, n: int, seed: int, exclude: pd.DataFrame | None,
                       has_radar, coords: dict | None = None, storm_hours: float = 3.0,
                       storm_km: float = 500.0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Seeded order over all eligible events; drop events from storms judged
    in earlier rounds (any judged onset within storm_hours and storm_km); keep
    the first n whose radar is available. Returns (queue, skipped)."""
    s = sample_events(catalog, len(catalog), seed)
    if exclude is not None and len(exclude):
        s = s[~_storm_excluded(s, exclude, coords, storm_hours, storm_km)].reset_index(drop=True)
    keep, skipped = [], []
    for i, ev in enumerate(s.itertuples(index=False)):
        if len(keep) >= n:
            break
        (keep if has_radar(ev.onset) else skipped).append(i)
    k = s.iloc[keep].reset_index(drop=True)
    q = pd.DataFrame({"queue_order": np.arange(1, len(k) + 1), "station": k["station"],
                      "onset": k["onset"].map(lambda t: t.isoformat()), "event_class": k["event_class"],
                      "label_version": k["label_version"], "sample_seed": seed})
    sk = s.iloc[skipped][["station", "onset"]].assign(onset=lambda d: d["onset"].map(lambda t: t.isoformat()),
                                                      reason="radar composite blank or missing at onset")
    return q[QUEUE_COLUMNS], sk.reset_index(drop=True)


def unblind(blind: pd.DataFrame, verdicts: pd.DataFrame) -> pd.DataFrame:
    return blind.merge(verdicts.drop_duplicates("blind_id", keep="first"), on="blind_id", how="left")


# AI-assisted (Claude), 2026-11-27, see ai_log.md
G1_MIN_N = 40   # a round smaller than this can't pass (audit 2026-11-27: 1/1 would have)


def g1_needed(n: int, share: float = 0.8) -> int:
    """Squalls needed among n drawn G1 events: ceil(0.8 n) (40 of 50, 34 of 42).
    Rounds with fewer than G1_MIN_N events can't pass (returns n + 1)."""
    if n < G1_MIN_N:
        return n + 1
    return int(np.ceil(share * n - 1e-9))


def wilson(k: int, n: int, z: float = 1.96) -> list:
    """95% Wilson score interval for k successes in n."""
    if n == 0:
        return [float("nan"), float("nan")]
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(float(c - h), 3), round(float(c + h), 3)]


def blind_results(blind: pd.DataFrame, verdicts: pd.DataFrame, g1_n: int = 50) -> dict:
    """G1 precision over the first g1_n G1 queue positions, and the squall share
    in each near-miss group."""
    u = unblind(blind, verdicts)
    g1 = u[u["source"] == "g1"].sort_values("queue_order").head(g1_n)
    judged = g1["verdict"].notna()
    out = {"g1": {"queue_positions": len(g1), "judged": int(judged.sum()), "unjudged": int((~judged).sum()),
                  "true_squalls": int((g1["verdict"] == "squall").sum())}}
    out["g1"]["precision"] = out["g1"]["true_squalls"] / out["g1"]["judged"] if out["g1"]["judged"] else float("nan")
    for grp, d in u[u["source"] != "g1"].groupby("source"):
        j = d["verdict"].notna()
        out[grp] = {"judged": int(j.sum()), "squalls": int((d["verdict"] == "squall").sum()),
                    "share": float((d["verdict"] == "squall").sum() / j.sum()) if j.any() else float("nan")}
    return out