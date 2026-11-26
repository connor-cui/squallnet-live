# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Hand-check panels: for one catalog event, five archived radar frames
(RadMap, station at the center, crosshair added) plus the station's 1-minute
traces around onset. Saved as one PNG per event, so every verdict can be
re-checked by anyone later. Judging criteria: docs/handcheck_criteria.md.
"""
from __future__ import annotations

import gzip
import io
from pathlib import Path

import numpy as np
import pandas as pd

from . import asos1min, config, handcheck, visibility

OFFSETS = (-30, -15, 0, 15, 30)


def fetch_frames(client, onset: pd.Timestamp, lat: float, lon: float, offsets=OFFSETS) -> list[bytes]:
    return [client.get(u).content for u in handcheck.radar_links(onset, offsets, lat=lat, lon=lon, half_deg=1.0)]


def station_traces(station: str, onset: pd.Timestamp, raw_dir: Path, cal, minutes: int = 90) -> pd.DataFrame:
    """1-minute data in [onset - minutes, onset + minutes] from the cached months."""
    parts = []
    for ms in {(onset - pd.Timedelta(minutes=minutes)).replace(day=1, hour=0, minute=0),
               (onset + pd.Timedelta(minutes=minutes)).replace(day=1, hour=0, minute=0)}:
        f = asos1min.cache_path(raw_dir, station, ms.to_pydatetime())
        if f.exists():
            with gzip.open(f, "rt") as fh:
                parts.append(asos1min.parse_csv(fh, cal))
    if not parts:
        return pd.DataFrame()
    df = pd.concat(parts).sort_index()
    df = df[~df.index.duplicated()]
    return df.loc[onset - pd.Timedelta(minutes=minutes): onset + pd.Timedelta(minutes=minutes)]


def make_panel(event, lat: float, lon: float, frames: list[bytes], traces: pd.DataFrame, out: Path,
               offsets=OFFSETS, title: str | None = None) -> Path:
    """`title` (e.g. the blind id) replaces the default title; blind panels must
    not show the label's class, signal count or minimum visibility."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.image as mpimg
    import matplotlib.pyplot as plt
    onset = pd.Timestamp(event.onset)
    fig = plt.figure(figsize=(16, 7.5), dpi=90)
    gs = fig.add_gridspec(2, len(frames), height_ratios=[1.25, 1])
    for k, (b, off) in enumerate(zip(frames, offsets)):
        ax = fig.add_subplot(gs[0, k])
        try:
            img = mpimg.imread(io.BytesIO(b), format="png")
            ax.imshow(img)
            h, w = img.shape[:2]
            ax.plot([w / 2 - 18, w / 2 + 18], [h / 2, h / 2], color="magenta", lw=1.5)
            ax.plot([w / 2, w / 2], [h / 2 - 18, h / 2 + 18], color="magenta", lw=1.5)
        except Exception:  # noqa: BLE001
            ax.text(0.5, 0.5, "no image", ha="center")
        ax.set_title(f"{off:+d} min", fontsize=10)
        ax.axis("off")
    ax1 = fig.add_subplot(gs[1, :])
    if len(traces):
        t = (traces.index - onset).total_seconds() / 60
        ax1.plot(t, traces["vis_mi"], color="black", lw=1.5, label="visibility (mi)")
        ax1.set_ylim(0, 10.5)
        ax1.set_ylabel("visibility (mi)")
        ax1.axvline(0, color="red", lw=1)
        snow = traces["is_snow"] if "is_snow" in traces else traces["ptype"].isin(asos1min.SNOW_CODES)
        ax1.scatter(t[snow.to_numpy()], np.full(int(snow.sum()), 10.2), s=4, color="blue", label="snow reported")
        ax2 = ax1.twinx()
        ax2.plot(t, traces["tmpc"], color="tab:orange", lw=1, label="temp (C)")
        ax2.plot(t, traces["gust_kt"], color="tab:green", lw=0.8, label="gust (kt)")
        ax2.plot(t, traces["pres_hpa"] - traces["pres_hpa"].median(), color="tab:purple", lw=1,
                 label="pressure - median (hPa)")
        ax1.set_xlabel("minutes from onset")
        h1, l1 = ax1.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax1.legend(h1 + h2, l1 + l2, loc="lower left", fontsize=8, ncol=3)
    fig.suptitle(title or f"{event.station}  onset {onset:%Y-%m-%d %H:%M} UTC", fontsize=12)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)
    return out


def build_panels(events: pd.DataFrame, stations: pd.DataFrame, out_dir: Path, client,
                 raw_dir: Path | None = None) -> list[Path]:
    """One panel per event (skips panels that already exist). With a blind_id
    column, files and titles use only the blind id."""
    cal = visibility.VisCalibration.load(asos1min.VIS_CAL_PATH)
    loc = stations.set_index("station")
    paths = []
    for ev in events.itertuples(index=False):
        onset = pd.Timestamp(ev.onset)
        blind = getattr(ev, "blind_id", None)
        out = Path(out_dir) / (f"{blind}.png" if blind else f"{ev.station}_{onset:%Y%m%dT%H%M}.png")
        if not out.exists():
            lat, lon = float(loc.loc[ev.station, "lat"]), float(loc.loc[ev.station, "lon"])
            frames = fetch_frames(client, onset, lat, lon)
            tr = station_traces(ev.station, onset, raw_dir or config.RAW_1MIN, cal)
            if len(tr):
                tr = tr.assign(is_snow=tr["ptype"].isin(asos1min.SNOW_CODES))
            # Location added 2026-11-26 (round 1 misread a Maine panel as Lake
            # Superior). Location is not label information.
            where = f"   (station at {lat:.2f}N, {abs(lon):.2f}W; box +/-1 deg)"
            make_panel(ev, lat, lon, frames, tr, out, title=f"Event {blind}{where}" if blind else None)
        paths.append(out)
    return paths
