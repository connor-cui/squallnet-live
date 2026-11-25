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

# UNVERIFIED: IEM archived NEXRAD composite image (5-min). Check that this URL
# pattern loads for a known case (2022-03-28 ~1800 UTC) before the checks.
RADAR_IMG = ("https://mesonet.agron.iastate.edu/archive/data/{y:%Y/%m/%d}/GIS/"
             "uscomp/n0q_{t:%Y%m%d%H%M}.png")


def radar_links(onset: pd.Timestamp, offsets_min=(-30, -15, 0, 15, 30)) -> list[str]:
    out = []
    for off in offsets_min:
        t = (onset + pd.Timedelta(minutes=off)).floor("5min")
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
    h = handcheck[handcheck["label_version"] == version].drop_duplicates("queue_order", keep="last")
    j = q.merge(h[["queue_order", "verdict"]], on="queue_order", how="left")
    judged = j["verdict"].notna()
    yes = int((j["verdict"] == "squall").sum())
    return {"queue_positions": len(q), "judged": int(judged.sum()),
            "unjudged": int((~judged).sum()), "true_squalls": yes,
            "precision": yes / int(judged.sum()) if judged.any() else float("nan")}


def run_interactive(catalog_path: Path, queue_path: Path, out_path: Path, n: int, seed: int,
                    ask=input, show=print) -> None:
    catalog = pd.read_parquet(catalog_path)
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
        for u in radar_links(onset):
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
