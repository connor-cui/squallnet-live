# AI-assisted (Claude), 2026-11-27, see ai_log.md
"""Colab bundle and result zips (made-up files only)."""
import json
import zipfile

import pytest

from squallnet import colab

A, B, C = "hrrr_w2021_2022011513_f01.parquet", "hrrr_w2021_2022011513_f02.parquet", "lake_2022011513_f01.parquet"


def test_bundle_new_zips_only_unsaved_results_and_restore(tmp_path):
    out, save = tmp_path / "out", tmp_path / "save"
    out.mkdir()
    for n in (A, B, "grid.npz", "failed_1.csv", A + ".tmp"):
        (out / n).write_bytes(n.encode())
    assert colab.bundle_new(out, save, "t1") == 2                 # A and B only
    (out / C).write_bytes(b"c")
    assert colab.bundle_new(out, save, "t2") == 1                 # only the new file
    assert colab.bundle_new(out, save, "t3") == 0 and not (save / "part_t3.zip").exists()
    assert colab.saved_names(save) == {A, B, C}
    fresh = tmp_path / "fresh"
    assert colab.restore(save, fresh) == 3 and (fresh / A).read_bytes() == A.encode()
    assert colab.restore(save, fresh) == 0                        # already there: skipped


def test_import_refuses_unexpected_members_and_extracts_nothing(tmp_path):
    good, bad = tmp_path / "part_a.zip", tmp_path / "part_b.zip"
    with zipfile.ZipFile(good, "w") as z:
        z.writestr(A, b"a")
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr(B, b"b")
        z.writestr("../evil.parquet", b"x")
    dest = tmp_path / "dest"
    with pytest.raises(ValueError):
        colab.import_results([good, bad], dest, check_columns=False)
    assert not any(dest.iterdir())
    assert colab.import_results([good], dest, check_columns=False) == 1


def test_import_refuses_hrrr_files_without_neighbourhood_columns(tmp_path):
    # AI-assisted (Claude), 2026-11-27, see ai_log.md
    import io
    import pandas as pd
    from squallnet import hrrr
    def pq(cols):
        b = io.BytesIO(); pd.DataFrame({c: [1.0] for c in cols}).to_parquet(b); return b.getvalue()
    nb = [hrrr.nbhd_col(k, a, r) for k, a in hrrr.NBHD_FIELDS.items() for r in hrrr.NBHD_RADII_KM]
    old, new = tmp_path / "part_old.zip", tmp_path / "part_new.zip"
    with zipfile.ZipFile(old, "w") as z:
        z.writestr(A, pq(["VIS:surface"]))
    with zipfile.ZipFile(new, "w") as z:
        z.writestr(B, pq(["VIS:surface", *nb])); z.writestr(C, pq(["TMP:surface"]))   # lake file: no check
    with pytest.raises(ValueError, match="neighbourhood"):
        colab.import_results([old], tmp_path / "d1")
    assert colab.import_results([new], tmp_path / "d2") == 2


def test_make_bundle_has_code_and_inputs(tmp_path):
    root = tmp_path / "repo"
    (root / "src" / "squallnet").mkdir(parents=True)
    (root / "src" / "squallnet" / "cli.py").write_text("x = 1\n")
    (root / "data" / "processed").mkdir(parents=True)
    for n in ("stations_v1.csv", "lake_points.csv", "hrrr_tasks.csv"):
        (root / "data" / "processed" / n).write_text("a\n")
    (root / "requirements.txt").write_text("pandas\n")
    z = tmp_path / "b.zip"
    colab.make_bundle(root, z, ["data/processed/hrrr_tasks.csv"])
    names = set(zipfile.ZipFile(z).namelist())
    assert "squallnet-live/src/squallnet/cli.py" in names
    assert "squallnet-live/BUNDLE_VERSION.json" in names
    assert "squallnet-live/data/processed/hrrr_tasks.csv" in names
    with pytest.raises(FileNotFoundError):
        colab.make_bundle(root, z, ["data/processed/missing.csv"])


def test_notebook_cells_are_valid_python():
    import ast
    from squallnet import config
    nb = json.loads((config.ROOT / "notebooks" / "hrrr_extract.ipynb").read_text(encoding="utf-8"))
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code) == 4
    for c in code:
        ast.parse("".join(c["source"]))
    assert "hrrr-extract" in "".join(code[2]["source"])
