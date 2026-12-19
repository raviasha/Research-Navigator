"""T01, T04 · Public Crossref lookup. Never enabled by the offline test suite."""

import json
import os
from pathlib import Path
from uuid import uuid4

import pytest
from research_navigator import evidence


@pytest.mark.skipif(
    os.getenv("RN_LIVE_REGISTRY") != "1" or os.getenv("RN_OFFLINE") == "1",
    reason="Enable the public DOI test explicitly",
)
def test_hu_live_crossref_match_and_control():
    source = {
        "doi": "10.18653/v1/2026.acl-long.1232",
        "title": "Does Memory Need Graphs? A Unified Framework and Empirical Analysis for Long-Term Dialog Memory",
        "authors": "Sen Hu, Yuxiang Wei, Jiaxin Ran, Xueran Han, Zhiyuan Yao, Huacan Wang, Ronghao Chen, Lei Zou",
        "year": "2026",
    }
    actual = evidence.verify(source, False)
    control = evidence.verify({**source, "title": "Controlled mismatch"}, False)
    path = Path(".local/assurance-rerun", uuid4().hex, "registry.json")
    print(path)
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"match": actual, "controlled_mismatch": control}, indent=2))
    assert actual["status"] == "matched" and actual["mode"] == "live", actual["reason"]
    assert control["status"] == "mismatch" and control["mode"] == "live", control["reason"]
    assert control["differences"] == ["title"]
