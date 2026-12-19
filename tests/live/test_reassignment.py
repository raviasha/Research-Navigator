"""M3 · T05 P1-05. Exercise the real scheduler on a disposable, pre-Gate-A workflow."""

import base64
import json
import os
import time
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient


@pytest.mark.skipif(os.getenv("RN_TEST_REASSIGN") != "1", reason="Three live routes required")
def test_route_reassignment():
    from research_navigator.main import create_app
    from research_navigator.models.gateway import digest
    from research_navigator.workflow.graph import nodes

    home = Path(".local/assurance-rerun", uuid4().hex)
    home.mkdir(parents=True)
    report = {"origin": "Public development excerpt. Live routing only, no gate decisions."}
    print(home)
    with TestClient(create_app(home)) as client:
        token = client.post("/api/session", json={"actor": "Alex"}).json()["token"]
        client.headers["Authorization"] = "Bearer " + token
        p = client.post("/api/projects", json={"name": "Public route test", "private": False})
        path = "/api/projects/" + p.json()["id"]

        def load():
            return client.get(path).json()

        def act(action, **payload):
            data = {"revision": load()["revision"], "action": action, "payload": payload}
            response = client.post(path, json=data)
            assert response.status_code == 200, response.json().get("detail")

        def run(name):
            act("run")
            stop = time.monotonic() + 300
            while (s := load())["running"] and time.monotonic() < stop:
                time.sleep(0.25)
            report[name] = {k: s[k] for k in ("revision", "nodes", "run_id", "attempts", "errors")}
            assert not s["running"] and not s["errors"]
            assert nodes(s)["gateA"]["status"] == "review" and not s["approvals"]
            return s

        try:
            assert load()["hosted"]
            act("question", question="Which retrieval metric was measured?")
            sample = b"At 128 words, session Recall@5 increased by 5 percentage points."
            act("upload", data=base64.b64encode(sample).decode(), filename="public-excerpt.txt")
            act("mode", mode="live")
            state = load()
            copies = ("parseA", "parseB")
            act(
                "graph",
                nodes=state["nodes"]
                + [
                    {"id": k, "kind": "ingest", "x": 0, "y": i * 180}
                    for i, k in enumerate(copies, 1)
                ],
                edges=state["edges"]
                + [{"id": "to-gate-" + k, "source": k, "target": "gateA"} for k in copies],
            )
            act("route", id="parseA", route="specialist")
            act("route", id="parseB", route="frontier")
            first = run("before")
            assert {r["route"] for r in first["receipts"]} == {"local", "specialist", "frontier"}
            act("route", id="parseA", route="frontier")
            changed = load()
            assert nodes(changed)["parseA"]["route"] == "frontier"
            assert "parseA" not in changed["results"]
            report["invalidated"] = [n["id"] for n in changed["nodes"] if n["status"] == "stale"]
            assert {"gateA", "gateB", "gateC"} <= set(report["invalidated"])
            second = run("after")
            assert first["run_id"] != second["run_id"]
            for k in ("ingest", "parseB"):
                assert digest(first["results"][k]) == digest(second["results"][k])
            calls = second["receipts"]
            assert len(calls) == 4 and calls[:3] == first["receipts"]
            assert all(r["live"] and r["status"] == "complete" for r in calls)
            assert len({r["input_hash"] for r in calls}) == 1
            assert calls[-1]["node"] == "parseA" and calls[-1]["route"] == "frontier"
            assert calls[-1]["model"] == next(r["model"] for r in calls if r["node"] == "parseB")
        finally:
            report["receipts"] = load()["receipts"]
            (home / "routes.json").write_text(json.dumps(report, indent=2))
