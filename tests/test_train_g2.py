# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""train_all + g2_report glue on made-up feature files (temp folders only)."""
import json

import numpy as np
import pandas as pd
import pytest

from squallnet import config, pipeline
from test_model_eval import synth_world


@pytest.fixture
def fake_project(tmp_path, monkeypatch):
    for name in ("PROCESSED", "MODELS", "RESULTS", "HOLDOUT"):
        d = tmp_path / name.lower()
        d.mkdir()
        monkeypatch.setattr(config, name, d)
    for k, w in enumerate([2020, 2021, 2022, 2023, 2024]):
        df = synth_world(2500, seed=20 + k, days=40)
        df["ssp_max_3h"] = df["true_p60"] * 5 + np.random.default_rng(k).normal(0, 0.3, len(df))
        df["ssp_max_1h"] = df["ssp_max_3h"]
        df["hrrr_vis_min_1h"] = 5 - df["true_p60"] * 10 + np.random.default_rng(k + 9).normal(0, 2, len(df))
        df["persist_vis_min_60"] = np.random.default_rng(k + 5).uniform(0, 10, len(df))
        df["event_day"] = df["issue"].dt.day % 2 == 0
        df.to_parquet(pipeline.features_path(w), index=False)
    return tmp_path


def test_train_then_g2_report(fake_project):
    from squallnet.model import ModelConfig
    info = pipeline.train_all(cfg=ModelConfig(epochs=15, patience=5, pos_weight=1.0), log=lambda *_: None)
    assert len(info["squallnet_sha256"]) == 64
    r = pipeline.g2_report(info["dir"], attempt=1, n_boot=50)
    out = json.loads((config.RESULTS / "tables" / "g2_attempt1.json").read_text())
    assert set(out["methods"]) == {"model", "ssp", "hrrr_vis", "persistence", "lightgbm"}
    assert isinstance(out["G2_pass_skill"], bool) and len(out["model_sha256"]) == 64
    assert out["rows_used"]["evaluation"][0] == out["rows_used"]["evaluation"][1]
    with pytest.raises(SystemExit, match="already used"):
        pipeline.g2_report(info["dir"], attempt=1, n_boot=10)
    for k in ("ssp", "hrrr_vis"):
        assert len(out["methods"][k]["model_minus_this_ci95"]) == 2
    with pytest.raises(SystemExit):
        pipeline.g2_report(info["dir"], attempt=3)


def test_train_never_reads_g2_or_holdout_winters(fake_project, monkeypatch):
    read = []
    orig = pd.read_parquet
    monkeypatch.setattr(pd, "read_parquet", lambda p, *a, **k: (read.append(str(p)), orig(p, *a, **k))[1])
    from squallnet.model import ModelConfig
    pipeline.train_all(cfg=ModelConfig(epochs=2, patience=1), log=lambda *_: None)
    assert not any("2024" in p or "2025" in p for p in read)
