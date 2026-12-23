"""M5–M6 · T08–T11. Controlled API path only. No live research evidence."""

import base64
import time

import pytest
from fastapi.testclient import TestClient

PASSAGES = {
    "H1": "Wu Table 4 reports temporal session Recall@5 of 63.9%, 65.4% and 62.4%.",
    "H2": "Hu p. 13 describes missed evidence when assistant replies are omitted.",
    "H3": "Wu Table 9 reports BM25 session Recall@5 of 63.4% and 68.3% with added facts.",
}


def controlled_gateway(route, task, system, payload, private, receipts):
    """Exercise real typed parsing, retrieval, graph traversal and sign-off."""
    assert route == "local"
    receipts.append(
        {
            "id": f"controlled-{task}-{payload.get('candidate_hash', 'input')}",
            "route": route,
            "task": task,
            "live": False,
            "origin": "controlled",
            "status": "complete",
        }
    )
    passages = payload["passages"]
    rows = [{"passage_id": p["id"], "claim": p["text"]} for p in passages]
    if task == "ingest":
        return {"evidence": rows}
    if task == "matrix":
        return {"rows": rows}
    if task == "graph":
        return {"claims": rows, "relations": [], "rules": []}
    if task == "synthesis":
        return {
            "claims": [
                {"passage_id": p["id"], "text": p["text"], "quote": p["text"]} for p in passages
            ],
            "counterevidence": [],
            "limitations": ["Controlled text only."],
            "gaps": [],
            "hypotheses": [],
            "tests": [],
        }
    assert task in ("coherence", "style", "topology")
    return {
        "verdict": "supported" if task == "coherence" else "pass",
        "rationale": "Controlled grounded example.",
        "evidence_ids": [p["id"] for p in passages],
        "findings": [],
    }


@pytest.mark.parametrize("section", [True, False])
def test_gate_c_signs_one_grounded_version_and_keeps_prior_signature(
    tmp_path, monkeypatch, section
):
    monkeypatch.setenv("RN_HOME", str(tmp_path))
    monkeypatch.setenv("RN_OFFLINE", "1")
    monkeypatch.setenv("RN_ENABLE_OPENAI", "0")
    from research_navigator.main import create_app

    app = create_app(tmp_path)
    monkeypatch.setattr(app.state.service.gateway, "ask", controlled_gateway)
    with TestClient(app) as client:
        token = client.post("/api/session", json={"actor": "Sam"}).json()["token"]
        client.headers["Authorization"] = "Bearer " + token
        # Historical sign-off exercises the previous Gate C coverage path.
        # New projects collect those decisions earlier, at the synthesis pause.
        from research_navigator.workflow.project import initial

        state = initial("historical", "Controlled recommendation", False)
        app.state.service.store.save(state, "Sam", "Historical fixture", True)
        path = "/api/projects/" + state["id"]

        def act(action, **payload):
            nonlocal state
            response = client.post(
                path, json={"revision": state["revision"], "action": action, "payload": payload}
            )
            assert response.status_code == 200, response.text[:500]
            state = response.json()
            deadline = time.monotonic() + 5
            while state["running"]:
                if time.monotonic() >= deadline:
                    pytest.fail("Controlled workflow did not reach a review checkpoint")
                time.sleep(0.01)
                state = client.get(path).json()
            assert not state["errors"]

        def coverage(scope):
            denied = client.post(
                path,
                json={
                    "revision": state["revision"],
                    "action": "approve",
                    "payload": {
                        "id": "gateC",
                        "scope": scope,
                        "reason": "Missing decisions",
                        "ack": True,
                    },
                },
            )
            assert denied.status_code == 422 and "finding" in denied.text
            items = state["coverage"]["synthesis"]
            assert items and all(x["included"] or x["label"] == "No structured gap" for x in items)
            return {
                "synthesis": {
                    x["id"]: {"choice": "included"}
                    if x["included"]
                    else {
                        "choice": "excluded",
                        "reason": "The controlled data supports no additional question.",
                    }
                    for x in items
                }
            }

        # Only this isolated test selects the live code path. All routes hit the test double.
        for node in state["nodes"]:
            if node["kind"] in ("ingest", "matrix", "graph", "synthesis", "audit"):
                act("route", id=node["id"], route="local")
        act("mode", mode="live")
        act(
            "question",
            question="How do temporal filters, assistant replies and BM25 affect Recall@5?",
        )
        for candidate, passage in PASSAGES.items():
            act(
                "upload",
                filename=candidate + ".txt",
                data=base64.b64encode(passage.encode()).decode(),
            )
            act(
                "resolve",
                id=state["sources"][-1]["id"],
                reason="Verified the controlled source version.",
            )
        act("run")
        act("approve", id="gateA", reason="All three text passages inspected.")
        act("rules", rules=[], reason="No formal translations were proposed.")
        act(
            "approve",
            id="gateB",
            reason="Inspected the aligned claims and evidence paths.",
            ack=True,
        )
        draft = state["results"]["synthesis"]
        if section:
            revised = {**draft, "gaps": ["Which comparator is missing?"]}
            act("edit", id="synthesis", value=revised, reason="Check evidence binding")
            assert "audit" not in state["results"]
            act("run")
            response = client.post(
                path,
                json={
                    "revision": state["revision"],
                    "action": "approve",
                    "payload": {
                        "id": "gateC",
                        "scope": "section",
                        "ack": True,
                        "reason": "Unlinked draft",
                    },
                },
            )
            assert response.status_code == 422 and "Link each gap" in response.text
            revised["gap_evidence"] = [
                {
                    "scope": "Admitted passages",
                    "missing": "Matched comparison",
                    "support": [draft["claims"][0]["passage_id"]],
                    "against": [],
                }
            ]
            act("edit", id="synthesis", value=revised, reason="Link reviewed passage")
            act("run")
            for scope in ("unknown", "recommendation"):
                assert (
                    client.post(
                        path,
                        json={
                            "revision": state["revision"],
                            "action": "approve",
                            "payload": {"id": "gateC", "scope": scope, "reason": "Review"},
                        },
                    ).status_code
                    == 422
                )
            act(
                "approve",
                id="gateC",
                coverage=coverage("section"),
                scope="section",
                reason="Reviewed only this section.",
                ack=True,
            )
            signed = state["results"]["gateC"]
            assert signed["scope"] == "section" and "opportunities" not in signed
            assert signed["graphs"][0]["graph_hash"]
            assert signed["decision"]["scope"] == "section"
            export = client.get(path + "/export/report").json()["signed"]
            assert export["scope"] == "section" and "opportunities" not in export
            assert export["drafts"][0]["gap_evidence"] == revised["gap_evidence"]
            assert all(t not in str(export) for t in PASSAGES.values())
            act("edit", id="synthesis", value=draft, reason="Withdraw proposed question")
            assert "gateC" not in state["approvals"]
            assert client.get(path + "/export/report").status_code == 422
            return
        ids = {claim["text"]: claim["id"] for claim in draft["claims"]}
        assert set(ids) == set(PASSAGES.values())
        for candidate, passage in PASSAGES.items():
            act(
                "decisions",
                op="link",
                candidate=candidate,
                claim=ids[passage],
                reason="Checked the cited measure in the supplied passage.",
            )
        act(
            "decisions", op="review", reason="Reviewed the scoped grades and all three comparisons."
        )
        act("decisions", op="decline", reason="Defer timing until the device is isolated.")
        audit = state["results"]["audit"]
        assert audit["complete"] and not audit["blockers"]
        assert {r["auditor"] for r in audit["audits"]} == {"coherence", "style", "topology"}
        assert {r["candidate_hash"] for r in audit["audits"]} == {audit["candidate_hash"]}
        assert not state["decisions"]["attempts"]
        assert all(not receipt["live"] for receipt in state["receipts"])
        act(
            "approve",
            id="gateC",
            coverage=coverage("recommendation"),
            reason="Sign this controlled recommendation only.",
            ack=True,
        )
        signed_revision = state["revision"]
        signed = state["results"]["gateC"]
        assert signed["decision"] == state["approvals"]["gateC"]
        assert signed["decision"]["actor"] == "Sam" and signed["decision"]["hash"]
        assert signed["resolution"]["action"] == "decline"
        assert signed["drafts"] == [draft]
        assert signed["opportunities"] == state["decisions"]["bundle"]
        assert {r["binding"]["claim"]["id"] for r in signed["opportunities"]["ranking"]} == set(
            ids.values()
        )
        public = client.get(path + "/export/report").json()
        assert public["redacted"] and public["signed"]["decision"] == signed["decision"]
        citations = public["signed"]["drafts"][0]["retrieval"]
        assert [p["id"] for p in citations] == [p["id"] for p in draft["retrieval"]]
        assert all(passage not in str(public) for passage in PASSAGES.values())

        act(
            "decisions",
            op="grade",
            candidate="H1",
            criterion="unresolved",
            rating=1,
            factor=0.5,
            evidence="Wu Table 4",
            reason="Qualify the estimate for the temporal subset.",
        )
        assert "gateC" not in state["approvals"] and "gateC" not in state["results"]
        assert state["results"]["audit"]["candidate_hash"] != audit["candidate_hash"]
        assert state["decisions"]["bundle"]["id"] != signed["opportunities"]["id"]
        denied = client.get(path + "/export/report")
        assert denied.status_code == 422 and "signed" in denied.json()["detail"]
        previous = client.get(f"{path}/history/{signed_revision}").json()
        assert previous["approvals"]["gateC"] == signed["decision"]
        assert previous["results"]["gateC"] == signed
