"""M1 · T02/T03. Public commands always pass through session and revision checks."""

import time

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("RN_OFFLINE", "1")
    from research_navigator.main import create_app

    with TestClient(create_app(tmp_path)) as c:
        yield c


def login(c, actor):
    c.headers["Authorization"] = (
        "Bearer " + c.post("/api/session", json={"actor": actor}).json()["token"]
    )
    return c.get("/api/projects/demo").json()


def post(c, s, action, **payload):
    return c.post(
        "/api/projects/" + s["id"],
        json={"action": action, "revision": s["revision"], "payload": payload},
    )


def act(c, s, action, **payload):
    r = post(c, s, action, **payload)
    assert r.status_code == 200, r.text[:500]
    return r.json()


def test_guards_and_history(client):
    c = client
    assert c.get("/api/projects/demo").status_code == 401
    s = login(c, "Alex")
    assert post(c, s, "approve", id="gateA", reason="no access").status_code == 403
    for f, t in [("audit", "ingest"), ("matrix", "synthesis"), ("ingest", "gateC")]:
        assert (
            post(
                c,
                s,
                "graph",
                nodes=s["nodes"],
                edges=s["edges"] + [{"id": "bad", "source": f, "target": t}],
            ).status_code
            == 422
        )
    v = act(c, s, "comment", id="matrix", text="Check Table 4")
    r = post(c, s, "pause")
    assert r.status_code == 409 and r.json()["current"]["revision"] == v["revision"]
    w = act(c, v, "restore", revision=s["revision"], reason="Return to original")
    assert w["revision"] > v["revision"]
    assert (
        c.get(f"/api/projects/demo/history/{v['revision']}").json()["comments"][-1]["text"]
        == "Check Table 4"
    )


def wait(c):
    for i in range(250):
        s = c.get("/api/projects/demo").json()
        if not s["running"]:
            if s.get("review_queue") and s["role"] == "reviewer":
                key, review = next(iter(s["review_queue"].items()))
                act(
                    c,
                    s,
                    "review_round",
                    id=key,
                    choice="accept",
                    version=review["version"],
                    reason="Checked controlled preview",
                    passage_id=s["sources"][0]["passages"][0]["id"],
                )
                continue
            return s
        time.sleep(0.02)
    pytest.fail("scheduler stalled")


def through_b(c):
    s = login(c, "Sam")
    act(c, s, "run")
    s = wait(c)
    assert "ingest" in s["results"]
    act(c, s, "approve", id="gateA", reason="Verified exercise material")
    s = wait(c)
    assert "graph" in s["results"] and "matrix" in s["results"], s.get("errors")
    return s


def test_branch_invalidation_and_gate_bypass(client):
    s = through_b(client)
    assert post(client, s, "approve", id="gateC", reason="skip").status_code == 422
    t = act(client, s, "route", id="graph", route="local")
    assert t["results"]["matrix"] == s["results"]["matrix"] and "graph" not in t["results"]
    assert "gateB" not in t["approvals"]


def test_private_project_rejects_cloud_route(client):
    login(client, "Sam")
    s = client.post("/api/projects", json={"name": "Study", "private": True}).json()
    assert post(client, s, "route", id="graph", route="frontier").status_code == 422
    assert post(client, s, "mode", mode="wrong").status_code == 422


def test_demo_cannot_sign_fixture(client):
    s = through_b(client)
    s = act(client, s, "rules", rules=[], reason="No comparable pairs")
    act(client, s, "approve", id="gateB", reason="Validated evidence", ack=True)
    s = wait(client)
    assert s["results"]["synthesis"]["retrieval"] and not s["results"]["audit"]["complete"]
    assert post(client, s, "approve", id="gateC", reason="Attempt", ack=True).status_code == 422


def test_invalidate_saved_rules_and_grades(client):
    s = through_b(client)
    s = act(client, s, "rules", rules=s["example"], reason="Test controlled scope")
    assert s["logic"]["result"]["status"] == "conflict"
    assert post(client, s, "approve", id="gateB", reason="ignore", ack=True).status_code == 422
    s = act(client, s, "rules", rules=s["example"][::2], reason="Correct inequality")
    assert next(n for n in s["nodes"] if n["id"] == "gateB")["status"] == "review"
    act(client, s, "approve", id="gateB", reason="Verified", ack=True)
    s = wait(client)
    s = act(client, s, "decisions", op="review", reason="Review illustrative exercise")
    s = wait(client)
    assert s["decisions"]["bundle"]["reviewed"]
    s = act(client, s, "exclude", id=s["sources"][0]["id"])
    assert not s["decisions"]["bundle"]["reviewed"]
    assert not s["approvals"]


def test_user_cannot_supply_their_own_synthesis_in_a_binding(client):
    s = login(client, "Sam")
    r = post(
        client,
        s,
        "decisions",
        op="link",
        candidate="H2",
        claim="fake",
        reason="Example",
        draft={"claims": [{"id": "fake", "text": "assistant results"}]},
    )
    assert r.status_code == 422


def test_reviewed_schemas_and_restore_artifact(client):
    s = through_b(client)
    base = s["revision"]
    s = act(client, s, "schema", id="matrix", required=["rows"], reason="Review requirement")
    assert s["schemas"]["matrix"]["required"] == ["rows"]
    assert (
        post(
            client, s, "schema", id="matrix", required=["invalid"], reason="Unknown output"
        ).status_code
        == 422
    )
    changed = s["results"]["matrix"]
    original = changed["rows"][0]["claim"]
    changed["rows"][0]["claim"] = "Reviewed revision"
    s = act(client, s, "edit", id="matrix", value=changed, reason="Qualify claim")
    s = act(client, s, "restore_artifact", id="matrix", base=base, reason="Restore original")
    assert s["results"]["matrix"]["rows"][0]["claim"] == original
    assert "gateB" not in s["approvals"] and "gateA" in s["approvals"]


def test_pause_quarantines_late_result_and_retries_without_overwrite(client, monkeypatch):
    from threading import Event

    from research_navigator.workflow import scheduler

    started, resume = Event(), Event()
    execute = scheduler.execute

    def delayed(*args):
        started.set()
        assert resume.wait(5)
        return execute(*args)

    monkeypatch.setattr(scheduler, "execute", delayed)
    act(client, login(client, "Alex"), "run")
    assert started.wait(2)
    s = client.get("/api/projects/demo").json()
    try:
        s = act(client, s, "pause")
        s = act(client, s, "question", question="Changed during processing", limits={})
        assert s["paused"]
    finally:
        resume.set()
    s = wait(client)
    assert s["attempts"][-1]["status"] == "quarantined" and not s["results"]
    act(client, s, "resume")
    s = wait(client)
    assert [a["status"] for a in s["attempts"]] == ["quarantined", "complete"]


def test_recovery_records_interruption_without_dispatch(tmp_path):
    from research_navigator.main import Service

    service = Service(tmp_path)
    service.start()
    s = service.store.load("demo", "Alex")
    s.update(running=True, active={"node": "ingest", "id": "interrupted", "run_id": "prior"})
    service.store.save(s, "Alex", "In progress")
    Service(tmp_path).start()
    recovered = service.store.load("demo", "Sam")
    assert not recovered["running"] and recovered["attempts"][-1]["status"] == "failed"
    assert "ingest" in recovered["errors"] and not recovered["receipts"]


def test_audit_receipt_matches_only_its_frozen_candidate(client):
    s = through_b(client)
    s = act(client, s, "rules", rules=[], reason="No rules")
    act(client, s, "approve", id="gateB", reason="Reviewed", ack=True)
    s = wait(client)
    before = s["results"]["audit"]["candidate_hash"]
    s = act(client, s, "decisions", op="review", reason="Reviewed example subjects")
    s = wait(client)
    assert s["results"]["audit"]["candidate_hash"] != before
    t = act(client, s, "decisions", op="decline", reason="No applicable tool. Compare costs first.")
    t = wait(client)
    assert t["results"]["audit"]["candidate_hash"] != s["results"]["audit"]["candidate_hash"]
    assert t["nodes"][-1]["status"] == "review"


def test_pausing_between_judges_stops_dispatch(client, monkeypatch):
    from threading import Event

    from research_navigator.workflow import scheduler
    from research_navigator.workflow.graph import nodes

    service = client.app.state.service
    s = through_b(client)
    s = act(client, s, "rules", rules=[], reason="No translations")
    act(client, s, "approve", id="gateB", reason="Check gating", ack=True)
    wait(client)
    raw = service.store.load("demo", "Sam")
    raw["mode"] = "live"
    raw["results"].pop("audit")
    raw["running"] = True
    nodes(raw)["audit"]["route"] = "local"
    service.store.save(raw, "Sam", "Isolated test setup")
    started, proceed = Event(), Event()
    calls = []

    def ask(route, task, system, payload, private, receipts):
        calls.append(task)
        started.set()
        assert proceed.wait(5)
        return {}

    monkeypatch.setattr(service.gateway, "ask", ask)
    future = service.pool.submit(scheduler.run, service, "demo", "Sam")
    assert started.wait(2)
    try:
        s = client.get("/api/projects/demo").json()
        act(client, s, "pause")
    finally:
        proceed.set()
    future.result(5)
    s = wait(client)
    assert calls == ["coherence"] and "audit" not in s["results"] and s["paused"]


def test_rejected_passages_are_not_dispatched():
    from research_navigator import evidence
    from research_navigator.workflow import project, scheduler

    s = project.initial("public", "Study", False)
    src = evidence.ingest("paper.txt", b"Rejected text.\n\nAvailable text.", {})
    src["rejected"] = [src["passages"][0]["id"]]
    s.update(mode="live", sources=[src])

    class Spy:
        def ask(self, route, task, system, payload, *args):
            assert payload["passages"] == src["passages"][1:]
            return {"evidence": ["metric"]}

    scheduler.execute(s, "ingest", Spy(), [])
    src["rejected"].append(src["passages"][1]["id"])
    with pytest.raises(ValueError):
        scheduler.execute(s, "ingest", Spy(), [])


def test_rule_approval_covers_every_proposal(client):
    from research_navigator import assurance
    from research_navigator.workflow import project

    through_b(client)
    service = client.app.state.service
    s = service.store.load("demo", "Sam")
    s["mode"] = "live"
    first = s["sources"][0]["passages"][0]
    base = {
        **assurance.example_rules()[0],
        "claim_id": first["claim_id"],
        "passage_id": first["id"],
        "locator": first["locator"],
    }
    rules = [base, {**base, "op": "<=", "value": 0}]
    s["results"]["graph"]["rules"] = rules

    def submit(r):
        project.apply(
            s, "Sam", "rules", {"rules": r, "reason": "Checked estimates"}, service.store, True
        )

    for dropped in [[], [base], assurance.example_rules()]:
        with pytest.raises(ValueError):
            submit(dropped)
    submit(rules)
    assert s["logic"]["result"]["status"] == "conflict"
    submit([base, {**rules[1], "op": ">="}])
    assert s["logic"]["result"]["status"] == "consistent"
    assert s["logic"]["proposed"] == rules
    assert assurance.solve([])["status"] == "no applicable rules"


def test_reviewer_chooses_between_parallel_proposals(client):
    s = login(client, "Sam")
    s = act(
        client,
        s,
        "graph",
        nodes=[*s["nodes"], {"id": "matrix2", "kind": "matrix", "x": 600, "y": 165}],
        edges=[
            *s["edges"],
            {"id": "e1", "source": "gateA", "target": "matrix2"},
            {"id": "e2", "source": "matrix2", "target": "gateB"},
        ],
    )
    s = through_b(client)
    s = act(client, s, "rules", rules=[], reason="Unknown estimates")
    assert (
        post(client, s, "approve", id="gateB", reason="Missing selection", ack=True).status_code
        == 422
    )
    act(
        client,
        s,
        "approve",
        id="gateB",
        reason="Use second interpretation",
        ack=True,
        matrix="matrix2",
    )
    s = wait(client)
    assert s["results"]["gateB"]["primary"] == {"matrix": "matrix2", "graph": "graph"}
