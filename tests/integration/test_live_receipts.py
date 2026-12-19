"""T01 · Run evidence is append-only, including redacted failures."""

import json
import runpy
from pathlib import Path


def test_evidence_rerun_preserves_earlier_output(monkeypatch, tmp_path):
    from research_navigator.models.gateway import Gateway

    test = runpy.run_path("tests/live/test_preflight.py")["test_actual_model"]
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RN_TEST_LOCAL", "1")

    def simulate(self, route, task, system, data, private, receipts):
        receipts.append({"status": "complete", "id": "local-controlled"})
        return {"metric": "Recall@5"}

    monkeypatch.setattr(Gateway, "ask", simulate)
    Path(".local").mkdir()
    first = Path(".local/local-preflight.json")
    first.write_text("original")
    for _ in range(2):
        test("local")
    assert first.read_text() == "original"
    receipts = list(Path(".local/assurance-rerun").glob("*/local-preflight.json"))
    assert len(receipts) == 2
    assert all(json.loads(p.read_text())[0]["id"] == "local-controlled" for p in receipts)
