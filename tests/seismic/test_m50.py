import pytest
from research_navigator.models.gateway import digest
from research_navigator.workflow import dialogue, project, rounds, scheduler


def state():
    s = project.initial("demo", "Memory", True)
    s["mandatory_review"] = True
    project.apply(s, "Alex", "run", {}, None, True)
    s["running"] = False
    s["results"]["ingest"] = {"sources": s["sources"]}
    return s


def act(s, choice="question", actor="Sam", **kw):
    return project.apply(
        s,
        actor,
        "review_round",
        dict(
            id="ingest",
            choice=choice,
            reason="Does indexing assistant replies improve Recall@5?",
            passage_id=s["sources"][0]["passages"][0]["id"],
            version=digest(s["results"]["ingest"]),
            **kw,
        ),
        None,
        True,
    )


def test_unlimited_questions_and_stop():
    s = state()
    assert rounds.pending(s) == ["ingest"] and scheduler.next_node(s) is None
    for i in range(5):
        act(s)
        assert s["rounds"][-1]["evidence"] and s["rounds"][-1]["choice"] == "answer"
    act(s)
    assert sum(r["choice"] == "question" for r in s["rounds"]) == 6
    with pytest.raises(PermissionError):
        act(s, "accept", "Alex")
    assert not s["approvals"] and rounds.pending(s)
    act(s, "accept")
    assert not rounds.pending(s) and not s["approvals"]


def test_rejected_and_invalid_evidence():
    s = state()
    docs = s["sources"]
    p = docs[0]["passages"][0]
    docs[0]["rejected"] = [p["id"]]
    with pytest.raises(ValueError):
        act(s)
    with pytest.raises(ValueError):
        dialogue.answer(docs, p["id"], "why?", [], None)


def test_role_and_caps():
    with pytest.raises(ValueError):
        dialogue.decision({"action": "approve", "reason": "ok"}, 0)
    with pytest.raises(ValueError):
        dialogue.decision({"action": "ask", "reason": "ok"}, 0)
    with pytest.raises(ValueError):
        dialogue.decision({"action": "accept", "reason": "ok", "rewrite": "X"}, 3)


def test_simulated_boundaries():
    from research_navigator.evaluation.m50 import review

    seen = []

    def ask(role, task, prompt, data):
        seen.append((role, task))
        if role == "researcher":
            return {
                "action": "ask" if data["remaining"] else "hold",
                "reason": "What does recall mean?",
            }
        return {"source": "E0", "answer": "Insufficient information."}

    log = []
    assert not review("matrix", {"scope": "memory"}, state()["sources"], [], ask, log, cap=5)
    assert seen.count(("executor", "m50_answer")) == 5
    assert seen.count(("researcher", "m50_review")) == 6
    assert log[-1]["action"] == "hold"


def test_new_live_api_five_stops_and_fresh_answers(tmp_path, monkeypatch):
    import base64
    import runpy
    import time

    from fastapi.testclient import TestClient
    from research_navigator.main import create_app

    controlled = runpy.run_path("tests/integration/test_signed_recommendation.py")
    app = create_app(tmp_path)
    seen = []

    def fake(route, task, system, payload, private, receipts):
        if task == "m50_answer":
            assert route == "local"
            seen.append(payload)
            return {"source": "E0", "answer": "Only controlled evidence."}
        if task == "anchored":
            out = controlled["controlled_gateway"](
                route, "synthesis", system, payload, private, receipts
            )
            out["claims"] = [
                {"span": x["id"], "text": x["text"]}
                for x in {a["passage_id"]: a for a in payload["spans"]}.values()
            ]
            return out
        return controlled["controlled_gateway"](route, task, system, payload, private, receipts)

    monkeypatch.setattr(app.state.service.gateway, "ask", fake)
    with TestClient(app) as c:
        token = c.post("/api/session", json={"actor": "Sam"}).json()["token"]
        c.headers["Authorization"] = "Bearer " + token
        s = c.post("/api/projects", json={"name": "M50", "private": False}).json()
        path = "/api/projects/" + s["id"]

        def act(action, **p):
            nonlocal s
            r = c.post(path, json={"revision": s["revision"], "action": action, "payload": p})
            assert r.status_code == 200, r.text[:240]
            s = r.json()
            for _ in range(200):
                if not s["running"] and (
                    not s.get("rounds") or s["rounds"][-1]["choice"] != "question"
                ):
                    return
                time.sleep(0.015)
                s = c.get(path).json()
            pytest.fail("workflow stalled")

        for n in s["nodes"]:
            if n["kind"] in rounds.QUESTIONS:
                act("route", id=n["id"], route="local")
        act("mode", mode="live")
        act("question", question="How do assistant replies affect Recall@5?")
        for i, t in controlled["PASSAGES"].items():
            act("upload", filename=i + ".txt", data=base64.b64encode(t.encode()).decode())
            act("resolve", id=s["sources"][-1]["id"], reason="Controlled version")
        act("run")
        for k in rounds.QUESTIONS:
            assert list(s["review_queue"]) == [k], s["errors"]
            payload = {
                "id": k,
                "version": s["review_queue"][k]["version"],
                "passage_id": s["sources"][0]["passages"][0]["id"],
            }
            act("review_round", choice="question", reason="Check Recall@5", **payload)
            assert s["rounds"][-1]["actor"] == "Local executor"
            assert s["review_queue"][k]["questions"] == 1
            if k == "synthesis":
                proposal = {
                    "scope": "Controlled papers",
                    "gap": "Equal budget comparison",
                    "hypothesis": "Higher recall",
                    "test": "Compare paired sessions",
                    "falsifier": "No gain",
                    "significance": "Storage",
                    "feasibility": "CPU",
                    "uncertainty": "Truncation",
                    "claims": s["results"][k]["claims"],
                }
                act(
                    "review_round",
                    choice="author",
                    reason="Researcher revision",
                    proposal=proposal,
                    **payload,
                )
                payload.update(
                    version=s["review_queue"][k]["version"],
                    assessment="improved",
                    reviewed_losses=True,
                )
            items = {
                x["id"]: {"choice": "included"}
                if x["included"]
                else {"choice": "excluded", "reason": "Controlled gap"}
                for x in s["coverage"].get(k, [])
            }
            act(
                "review_round",
                choice="accept",
                reason="Checked evidence",
                coverage=items,
                **payload,
            )
            if k == "ingest":
                act("approve", id="gateA", reason="Reviewed")
            if k == "graph":
                act("rules", rules=[], reason="No rules")
                act("approve", id="gateB", reason="Reviewed evidence", ack=True)
        assert len(seen) == 5 and "gateC" not in s["approvals"]
        assert len(s["results"]["audit"]["audits"]) == 3
        act("approve", id="gateC", reason="Controlled signoff", scope="section", ack=True)
        assert "gateC" in s["approvals"]
        assert (
            s["results"]["gateC"]["researcher_proposals"]["synthesis"]["hypothesis"]
            == "Higher recall"
        )


def test_role_dispatch():
    from research_navigator.evaluation.m50 import permit

    for arm, task in [
        ("researcher", "m34_write"),
        ("executor", "m50_review"),
        ("auditor", "m34_write"),
    ]:
        with pytest.raises(ValueError):
            permit(arm, task)
    permit("researcher", "m50_review")


def test_hold_and_followup():
    s = state()
    act(s)
    act(s, "hold")
    assert rounds.pending(s) == ["ingest"] and not s["approvals"]
    act(s, "revise")
    assert s["followups"]["ingest"]["discussion"][0]["choice"] == "question"
    assert "ingest" not in s["results"]


def test_five_turns_persist_after_revision():
    s = state()
    for i in range(5):
        act(s)
    act(s, "revise")
    s["results"]["ingest"] = {"sources": s["sources"], "different": True}
    s["running"] = False
    act(s)
    assert sum(r["choice"] == "question" for r in s["rounds"]) == 6
