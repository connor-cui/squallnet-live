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
        colab.import_results([good, bad], dest)
    assert not any(dest.iterdir())
    assert colab.import_results([good], dest) == 1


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
