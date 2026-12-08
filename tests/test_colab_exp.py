# AI-assisted (Claude), 2026-12-06, see ai_log.md
"""Experiment bundle: development files only; sealed winters refused."""
import pandas as pd
import pytest

from squallnet import colab


def _touch(root, rel):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"x")


def test_experiment_files_take_development_winters_only(tmp_path):
    for w in (2020, 2021, 2022, 2023, 2024):
        _touch(tmp_path, f"data/processed/features_{w}.parquet")
        _touch(tmp_path, f"data/interim/features_x/features_xn_{w}.parquet")
    _touch(tmp_path, "data/holdout_2025_26/features_2025.parquet")
    _touch(tmp_path, "data/processed/features_2025.parquet")
    pd.DataFrame({"winter": [2020, 2024]}).to_parquet(tmp_path / "data/processed/catalog_final.parquet")
    names = colab.experiment_files(tmp_path)
    assert "data/processed/features_2024.parquet" in names and "data/interim/features_x/features_xn_2020.parquet" in names
    assert not any("2025" in n or "holdout" in n for n in names)


def test_catalog_with_a_sealed_winter_is_refused(tmp_path):
    _touch(tmp_path, "data/processed/features_2020.parquet")
    pd.DataFrame({"winter": [2020, 2025]}).to_parquet(tmp_path / "data/processed/catalog_final.parquet")
    with pytest.raises(ValueError):
        colab.experiment_files(tmp_path)


def test_cache_folder_can_be_overridden(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path
    src = str(Path(__file__).resolve().parents[1] / "src")      # the child has no conftest path (fix 2026-12-08)
    env = dict(os.environ, SQUALLNET_CACHE=str(tmp_path / "c"),
               PYTHONPATH=os.pathsep.join(p for p in (src, os.environ.get("PYTHONPATH")) if p))
    out = subprocess.run([sys.executable, "-c", "from squallnet import challenger; print(challenger.CACHE)"],
                         env=env, capture_output=True, text=True, check=True).stdout.strip()
    assert out == str(tmp_path / "c")                    # separate process: no module reload in this one
