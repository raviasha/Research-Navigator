"""T04 · Quality gate for unrelated sources in the disconnected development rehearsal."""

import json
import os
from pathlib import Path
from uuid import uuid4

import pytest
from research_navigator import evidence
from research_navigator.models.gateway import Gateway


@pytest.mark.skipif(
    os.getenv("RN_LIVE_GRAPH") != "1", reason="Opt in to the local relationship check"
)
def test_local_unrelated_sources_do_not_qualify_each_other():
    docs = [
        evidence.ingest(name + ".txt", body.encode(), {})
        for name, body in (
            ("control", "Construct: rainfall. Metric: millimeters."),
            ("private", "Construct: session retrieval. Metric: Recall@5."),
        )
    ]
    calls = []
    gateway = Gateway(Path(".local"))

    def request(prompt, payload):
        return gateway.ask("local", "graph", prompt, payload, True, calls)

    run_id = uuid4().hex
    folder = Path(".local/assurance-rerun") / run_id
    folder.mkdir(parents=True)
    try:
        proposal = evidence.generate("graph", docs, "session retrieval", {}, request)
        ownership = {p["claim_id"]: p["id"] for d in docs for p in d["passages"]}
        assert {n["id"] for n in proposal["nodes"] if n["type"] == "claim"} == ownership.keys()
        assert not proposal["rules"]
        assert not [
            e
            for e in proposal["edges"]
            if e["target"] in ownership and e["passage_id"] != ownership[e["target"]]
        ]
    finally:
        (folder / "graph.json").write_text(
            json.dumps(
                {"run_id": run_id, "receipts": calls, "output": locals().get("proposal")}, indent=2
            )
        )
        print(run_id)
