# AI-assisted (Claude), 2026-11-27, see ai_log.md
"""Moving the HRRR extraction to Google Colab and back.

- make_bundle: one zip with the code and the few input files the Colab run
  needs (`colab-bundle` command). Connor uploads it to Google Drive.
- bundle_new: on Colab, zips result files that are not yet in any saved zip,
  so a disconnect loses at most one chunk of work (notebooks/hrrr_extract.ipynb).
- import_results: back on the laptop, extracts the result zips into
  data/raw/hrrr_points (`hrrr-import` command). Only plain result-file names
  are accepted, so a zip cannot write anywhere else.

The Colab run uses the same `hrrr-extract` command as a local run.
"""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

RESULT_NAME = re.compile(r"^(hrrr_w\d{4}_\d{10}_f\d{2}|lake_\d{10}_f\d{2})\.parquet$")
BUNDLE_INPUTS = ("data/processed/stations_v1.csv", "data/processed/lake_points.csv")


def make_bundle(root: Path, out_zip: Path, task_files: list[str]) -> list[str]:
    """Zip src/ (Python files only), requirements.txt, the station and lake-point
    tables and the task files, under the top folder squallnet-live/."""
    root = Path(root)
    names = sorted(str(p.relative_to(root)).replace("\\", "/") for p in (root / "src").rglob("*.py"))
    names += ["requirements.txt", *BUNDLE_INPUTS, *task_files]
    missing = [n for n in names if not (root / n).exists()]
    if missing:
        raise FileNotFoundError(f"missing for the bundle: {missing}")
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.write(root / n, "squallnet-live/" + n)
    return names


def saved_names(zip_dir: Path) -> set[str]:
    out: set[str] = set()
    for zp in sorted(Path(zip_dir).glob("part_*.zip")):
        with zipfile.ZipFile(zp) as z:
            out.update(n for n in z.namelist() if RESULT_NAME.match(n))
    return out


def bundle_new(out_dir: Path, zip_dir: Path, tag: str) -> int:
    """Zip result files in out_dir that no part_*.zip in zip_dir holds yet.
    Written to a temporary name first, so a half-written zip is never counted."""
    have = saved_names(zip_dir)
    new = sorted(p for p in Path(out_dir).glob("*.parquet") if RESULT_NAME.match(p.name) and p.name not in have)
    if not new:
        return 0
    Path(zip_dir).mkdir(parents=True, exist_ok=True)
    tmp = Path(zip_dir) / f"part_{tag}.zip.tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as z:   # parquet is already compressed
        for p in new:
            z.write(p, p.name)
    tmp.replace(Path(zip_dir) / f"part_{tag}.zip")
    return len(new)


def restore(zip_dir: Path, out_dir: Path) -> int:
    """Put saved results back in out_dir (on Colab, after a disconnect)."""
    return import_results(sorted(Path(zip_dir).glob("part_*.zip")), out_dir)


def import_results(zips, dest: Path) -> int:
    """Extract result files from the zips into dest. Members with any other
    name (folders, '..', other file types) are refused."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    n = 0
    for zp in zips:                       # check every name first: all or nothing
        with zipfile.ZipFile(zp) as z:
            bad = [m.filename for m in z.infolist() if not RESULT_NAME.match(m.filename)]
            if bad:
                raise ValueError(f"{zp}: unexpected members {bad[:5]}; nothing extracted")
    for zp in zips:
        with zipfile.ZipFile(zp) as z:
            for m in z.infolist():
                target = dest / m.filename
                if target.exists():
                    continue
                tmp = dest / (m.filename + ".tmp")
                with z.open(m) as src, open(tmp, "wb") as out:
                    out.write(src.read())
                tmp.replace(target)
                n += 1
    return n
