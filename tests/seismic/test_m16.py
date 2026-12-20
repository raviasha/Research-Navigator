"""M16 iterative review, S01–S07."""

import pytest
from research_navigator.workflow import project, scheduler
from research_navigator.workflow.graph import invalidate


def started():
    s = project.initial("demo", "Study", True)
    project.apply(s, "Alex", "review_start", {}, None, True)
    return s


def test_review_blocks_gate_and_resume():
    s = started()
    s["results"]["ingest"] = {"sources": s["sources"]}
    assert scheduler.next_node(s) is None
    assert project.nodes(s)["ingest"]["status"] == "review"
    with pytest.raises(ValueError, match="review"):
        project.gate(s, "gateA", "Sam", {"reason": "ok"})


def test_span_addresses_are_bound_to_one_source():
    from research_navigator.workflow.rounds import anchored

    data = {"passages": [{"id": "p1", "text": "First.\nAnother."}, {"id": "p2", "text": "Second."}]}

    def call(task, system, payload):
        return {"claims": [{"passage_id": "p1", "text": "Test", "span": payload["spans"][0]["id"]}]}

    assert anchored("test", data, call)["claims"][0]["quote"] in data["passages"][0]["text"]
    with pytest.raises(ValueError):
        anchored("test", data, lambda *args: {"claims": [{"passage_id": "p2", "span": "s0"}]})


from research_navigator.models.gateway import digest
from research_navigator.workflow import rounds


def respond(s, choice, k="ingest", actor="Sam", **changes):
    p = {
        "id": k,
        "version": digest(s["results"][k]),
        "choice": choice,
        "reason": "Check whether this comparison is matched",
        "passage_id": project.working_sources(s)[0]["passages"][0]["id"],
    }
    return project.apply(s, actor, "review_round", {**p, **changes}, None, True)


def test_conversation_and_invalidation():
    s = started()
    s["results"]["ingest"] = {"sources": s["sources"]}
    with pytest.raises(PermissionError):
        respond(s, "accept", actor="Alex")
    with pytest.raises(ValueError):
        respond(s, "accept", version="old")
    with pytest.raises(ValueError):
        respond(s, "question", passage_id="unknown")
    respond(s, "question", actor="Alex")
    with pytest.raises(ValueError):
        respond(s, "accept")
    respond(s, "answer")
    assert respond(s, "accept")
    assert not rounds.pending(s)
    s["running"] = False
    invalidate(s, ["ingest"])
    s["results"]["ingest"] = {"sources": s["sources"]}
    assert rounds.pending(s) == ["ingest"] and len(s["rounds"]) == 3


def test_audit_revision_returns_to_draft():
    s = started()
    s["results"].update(synthesis={"claims": []}, audit={"findings": [{"category": "scope"}]})
    s["reviewed"]["synthesis"] = digest(s["results"]["synthesis"])
    assert respond(s, "revise", "audit")
    assert "synthesis" not in s["results"] and "audit" not in s["results"]
    assert s["followups"]["synthesis"]["findings"] == [{"category": "scope"}]


def test_stage_question_rejects_unknown_passage():
    with pytest.raises(ValueError):
        rounds.critique(
            "matrix",
            "q",
            {},
            [{"id": "a"}],
            lambda *a: {"passage_id": "b", "question": "q", "answer": "a"},
        )


def test_question_cannot_be_silently_reopened():
    s = started()
    s["results"]["ingest"] = {"sources": s["sources"]}
    respond(s, "question")
    with pytest.raises(ValueError):
        respond(s, "question")
    with pytest.raises(ValueError):
        respond(s, "accept")


def test_local_critic_records_target_and_respects_cancellation():
    from types import SimpleNamespace

    s = started()
    s["mode"] = "live"
    receipts = []

    def ask(route, task, system, data, private, log):
        assert route == "local" and private and task == "stage_review"
        assert "sources" not in data["artifact"]
        log.append({"task": task})
        return {
            "question": "Which version?",
            "answer": "Check identity",
            "span": data["spans"][0]["id"],
            "target": data["targets"][0]["id"],
            "correction": "Keep",
        }

    engine = SimpleNamespace(gateway=SimpleNamespace(ask=ask))
    result = {"sources": s["sources"], "extraction": {}}
    a = scheduler.stage_review(s, "ingest", result, engine, receipts, lambda: None)
    assert a["question"] and receipts[0]["candidate_hash"] == digest(result)

    def cancel():
        raise scheduler.DispatchStopped()

    with pytest.raises(scheduler.DispatchStopped):
        scheduler.stage_review(s, "ingest", result, engine, receipts, cancel)
    assert len(receipts) == 1


def test_revision_feedback_reaches_generation_without_rewriting_sources():
    from types import SimpleNamespace

    s = started()
    s["mode"] = "live"
    s["results"]["ingest"] = {"sources": s["sources"]}
    original = digest(s["sources"])
    respond(s, "revise")

    def ask(route, task, system, data, private, log):
        assert private and data["review_question"]["question"].startswith("Check whether")
        return {"evidence": [{"metric": "not stated", "construct": "indexing"}]}

    scheduler.execute(s, "ingest", SimpleNamespace(ask=ask), [])
    assert original == digest(s["sources"])
