# AI-assisted (Claude), 2026-11-27, see ai_log.md
"""The code in this tree still produces the frozen label's identity.

The provisional (station) label version hashes the label code, the 1-minute
parsing, the visibility calibration and the lake modules. A code change there
changes the label; the 2026-11-27 audit caught one (lake_points added to
lakes.py), so this test guards it. Skips on a clone without the data files."""
import pandas as pd
import pytest

from squallnet import catalog, config, pipeline, radar
from squallnet.label import LabelParams

CAT = config.PROCESSED / "catalog_final.parquet"
SEC = config.PROCESSED / "lake_sectors.csv"


@pytest.mark.skipif(not (CAT.exists() and SEC.exists()), reason="needs the frozen catalog")
def test_station_radar_and_final_versions_reproduce():
    c = pd.read_parquet(CAT)
    v = catalog.label_version(LabelParams(), sector_table=pd.read_csv(SEC))
    assert set(c["station_label_version"]) == {v}
    assert set(c["label_version_provisional"]) == {radar.radar_label_version(v)}
    assert set(c["label_version"]) == {pipeline.final_label_version(sorted({radar.radar_label_version(v)}))}
