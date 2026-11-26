# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Formats checked against official docs on 2026-11-25: hourly LAMP bulletin,
GLSEA lake temperatures, RadMap links, METAR chunking, LAMP archive fallback."""
import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from squallnet import glsea, handcheck, lamp, live

T = lambda s: pd.Timestamp(s, tz="UTC")

# Shortened from the sample in MDL's LAMP card v2.7.0 (format reference).
LAV = """ KDCA   WASHINGTON            GFS LAMP 1330 UTC   6/06/2023
 DT /JUNE  6                        /JUNE  7
 HR   01 02 03 04 05 06
 UTC  14 15 16 17 18 19
 TMP  71 73 76 78 80 81
 VIS   7  7  2  1 99  7
 CVS   7  7  7  7  7  7
KBUF   BUFFALO               GFS LAMP 1330 UTC   6/06/2023
HR   01 02 03
VIS   3  4  5
"""


def test_parse_lavtxt_rows_and_valid_times():
    df = lamp.parse_lavtxt(LAV)
    d = df[df.station == "KDCA"]
    assert d["ftime"].tolist()[:3] == ["2023-06-06 14:00", "2023-06-06 15:00", "2023-06-06 16:00"]
    assert d["vis"].tolist()[2:4] == [2, 1] and pd.isna(d["vis"].tolist()[4])     # 99 = missing
    assert (d["runtime"] == "2023-06-06 13:30").all()
    b = df[df.station == "KBUF"]                     # lines without the leading space
    assert b["vis"].tolist() == [3, 4, 5]
    assert lamp.parse_lavtxt(LAV, {"KBUF"})["station"].unique().tolist() == ["KBUF"]


def test_newest_lamp_run_and_url():
    assert lamp.newest_lamp_run(T("2026-12-20 14:20")) == T("2026-12-20 13:30")
    assert lamp.newest_lamp_run(T("2026-12-20 14:05")) == T("2026-12-20 13:30")
    assert lamp.newest_lamp_run(T("2026-12-20 13:59")) == T("2026-12-20 12:30")
    assert lamp.lavtxt_url(T("2026-12-20 13:30")).endswith("lmp.20261220/lmp.t1330z.lavtxt.ascii")


class R:
    def __init__(self, text="", payload=None, status=200):
        self.text, self.payload, self.status_code = text, payload, status

    def json(self):
        return self.payload


def test_archive_lamp_prefers_nomads_and_falls_back_to_iem(tmp_path):
    class Good:
        def get(self, url, params=None, **kw):
            assert "nomads" in url
            return R(LAV.replace("KDCA", "KAAA"))

    class Bad:
        def get(self, url, params=None, **kw):
            if "nomads" in url:
                raise RuntimeError("404")
            return R(payload={"data": [{"station": "KAAA", "runtime": "2026-12-20 12:00",
                                        "ftime": "2026-12-20 15:00", "vis": 4}]})
    issue = datetime(2026, 12, 20, 14, 20, tzinfo=timezone.utc)
    assert live.archive_lamp(Good(), tmp_path / "a", issue, ["AAA"]) == 6
    rows = json.loads((tmp_path / "a" / "lamp" / "lav_20261220T1420.json").read_text())
    assert {r["source"] for r in rows} == {"nomads_hourly"} and rows[0]["runtime"] == "2023-06-06 13:30"
    assert live.archive_lamp(Bad(), tmp_path / "b", issue, ["AAA"]) == 1
    rows = json.loads((tmp_path / "b" / "lamp" / "lav_20261220T1420.json").read_text())
    assert rows[0]["source"] == "iem_6hourly" and "404" in rows[0]["nomads_error"]


def test_metar_requests_are_chunked_under_the_400_report_limit():
    calls = []

    class C:
        def get(self, url, params=None, **kw):
            calls.append(params["ids"].count(",") + 1)
            return R("[]", payload=[])
    live.fetch_metars(C(), [f"S{i:02d}" for i in range(85)], datetime(2026, 12, 20, 14, 20, tzinfo=timezone.utc))
    assert calls == [15, 15, 15, 15, 15, 10]               # 15 per call since the Stage-1b audit


def test_glsea_parse():
    txt = """Lake-averaged surface water temperature (C)
GLSEA
Year Day  Sup.  Mich.  Huron  Erie  Ont.  St.Clr
2025 355  3.10  4.20   3.90   2.50  4.80  0.80
2025 356  3.00  4.10   3.80   2.20  4.70  0.60
2026   1  2.90  4.00   3.70   2.00  4.60  0.40
"""
    df = glsea.parse_glsea_dat(txt)
    assert len(df) == 18
    erie = df[df.lake == "Lake Erie"].set_index("date")["temp_c"]
    assert erie["2025-12-21"] == 2.5 and erie["2026-01-01"] == 2.0


def test_radmap_links_box_the_station():
    links = handcheck.radar_links(T("2022-03-28 18:07"), offsets_min=(0,), lat=41.2, lon=-77.0)
    assert "radmap.php" in links[0] and "ts=202203281805" in links[0]
    assert "bbox=-78.50,39.70,-75.50,42.70" in links[0] and "sbw" not in links[0]   # no warning layer (blind)
    assert handcheck.radar_links(T("2022-03-28 18:07"), offsets_min=(0,))[0].endswith("n0q_202203281805.png")


def test_live_receipt_time_format():
    from squallnet.obs import from_aviationweather_json
    df = from_aviationweather_json([{"icaoId": "KBUF", "obsTime": 1642255500, "temp": -3, "visib": 5,
                                     "wspd": 5, "wdir": 270, "receiptTime": "2022-01-15 13:56:03.000Z"}])
    assert df["receipt"].iloc[0] == T("2022-01-15 13:56:03")
