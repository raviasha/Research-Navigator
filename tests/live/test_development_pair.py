"""M7 · P1-06. Component smoke test with development prompts and exercise summaries.

No approved project, held-out evaluation, ratings, pilot data or benchmark release record.
"""

import json
import os
from pathlib import Path
from uuid import uuid4

import pytest


@pytest.mark.skipif(os.getenv("RN_TEST_DEV_PAIRS") != "1", reason="Opt in to public D1/D2 calls")
def test_live_pair_components_with_exercise_summaries():
    from research_navigator import evidence
    from research_navigator.evaluation import runner
    from research_navigator.models.gateway import Gateway, digest
    from research_navigator.workflow.project import initial

    home = Path(".local/assurance-rerun", uuid4().hex)
    home.mkdir(parents=True)
    print(home)
    service = Gateway(Path(".local"))
    prompts = {
        role: (runner.PROMPTS / f"{role}.md").read_text()
        + "\n"
        + (runner.PROMPTS / "response.md").read_text()
        for role in runner.ROLES
    }
    prompts["generation"] = (runner.PROMPTS / "generation.md").read_text()
    split = json.loads(Path("fixtures/benchmark/split.json").read_text())
    dev = [q for q in split if q["split"] == "development"]
    assert [q["id"] for q in dev] == ["D1", "D2"]
    fixture = initial("demo", "Development", False)
    sources = fixture["sources"]
    assert all(s["fixture"] and not s.get("private") for s in sources)
    branches = {
        k: evidence.generate(k, sources, fixture["question"], {}, None) for k in ("matrix", "graph")
    }
    b = {
        "origin": "live",
        "scope": "Development only. Fixture summaries, matrix and graph. No release evidence.",
        "prompts": prompts,
        "context": [p for s in sources for p in s["passages"]],
        "references": [
            {k: s[k] for k in ("id", "title", "year", "authors", "doi", "version")} for s in sources
        ],
        "receipts": [],
        "pairs": [],
        "outputs": [],
    }

    def ask(task, prompt, data):
        assert len(b["receipts"]) < 10
        route = "frontier" if task in ("original", "baseline") else "specialist"
        return service.ask(route, task, prompt, data, False, b["receipts"])

    try:
        for q in dev:
            runner._pair(b, q, 1, branches, ask)
    finally:
        (home / "development.json").write_text(json.dumps(b, indent=2))
    assert len(b["outputs"]) == 12 and len(b["receipts"]) == 10
    assert all(r["live"] and r["status"] == "complete" for r in b["receipts"])
    for pair in b["pairs"]:
        rows = {o["arm"]: o for o in b["outputs"] if o["case"] == pair["case"]}
        assert all(not r["failed"] for r in rows.values())
        assert len({r["input_hash"] for r in pair["audits"].values()}) == 1
        for role in ("combined", *runner.ROLES):
            assert (
                rows[role]["original_hash"]
                == pair["draft_hash"]
                == digest(rows["original"]["text"])
            )
