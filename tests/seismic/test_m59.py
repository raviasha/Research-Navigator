import pytest
from research_navigator.workflow import planning, project


def test_roles_and_scope():
    s = project.initial("p", "public", False)
    with pytest.raises(PermissionError):
        project.apply(s, "Alex", "planning", {"op": "prepare"}, None, True)
    with pytest.raises(ValueError):
        project.apply(s, "Sam", "planning", {"op": "prepare"}, None, True)
    assert "gateC" not in s["approvals"]


def test_account_packet():
    result = {
        "packet": "0123456789ab",
        "review": "Qualified",
        "blocking": [],
        "warnings": ["Uncertain"],
        "rationale": "Test",
    }
    for bad in [
        {"blocking": ["unsafe"]},
        {"packet": "different"},
        {"warnings": "text"},
        {"review": ""},
    ]:
        with pytest.raises(ValueError):
            planning.validate_review({**result, **bad}, result["packet"])
    planning.validate_review(result, result["packet"])


def test_endorsement_preserves_alternatives():
    rows = [{"id": h, "hypothesis": h + " question"} for h in ("H1", "H2", "H3")]
    selected = planning.options(rows, "H1")
    assert [r["status"] for r in selected] == ["provisional", "open", "open"]
    with pytest.raises(ValueError):
        planning.options(rows, "H4")
    with pytest.raises(ValueError):
        planning.options(rows[:1] * 3, "H1")


def test_local_schema():
    from research_navigator.models.format import output

    schema = output("planning_coherence", {"evidence_ids": ["S1"]})
    assert schema["properties"]["anchor"]["enum"] == ["S1"]


def test_critical_needs_explicit_evidence_review():
    s = project.initial("p", "public", False)
    result = {"verdict": "critical", "anchor": "M6", "rationale": "No numbers", "edit": "Add"}
    record = {"role": "style", "complete": True, "result": result, "receipts": [{"id": "call"}]}
    entry = {
        "id": "p1",
        "other": None,
        "attempts": [record],
        "reviews": {},
        "basis": [planning.basis(s)],
        "anchors": {"M6": {"locator": "line 1"}},
    }
    s["planning"] = [entry]

    def act(**kw):
        planning.apply(
            s, "Sam", dict(id="p1", op="dispute", role="style", reason="Source checked", **kw), None
        )

    with pytest.raises(ValueError):
        act()
    with pytest.raises(ValueError):
        act(anchor="M6", call="other", confirmed=True)
    act(anchor="M6", call="call", confirmed=True)
    assert record["result"] == result and entry["disputes"]["style"]["actor"] == "Sam"
    with pytest.raises(ValueError):
        act(anchor="M6", call="call", confirmed=True)
    assert not s["approvals"]


def test_signature_bound_to_both_projects_and_six_reviews():
    from research_navigator.models.gateway import digest

    s = project.initial("p", "public", False)
    other = project.initial("o", "context", False)

    class Pair:
        def load(self, pid, actor):
            assert pid == "o"
            return other

    store = Pair()
    e = {
        "id": "plan",
        "packet": "Brief",
        "hash": "abcdef123456",
        "attempts": [],
        "reviews": {},
        "anchors": {"C1": {}},
        "options": [],
        "other": "o",
        "basis": [planning.basis(s), planning.basis(other)],
    }
    s["planning"] = [e]
    request = {
        "id": "plan",
        "op": "sign",
        "ack": True,
        "reason": "Choice",
        "reasons": {k: "Explained" for k in planning.TASKS},
    }

    def sign():
        planning.apply(s, "Sam", request, store)

    with pytest.raises(ValueError):
        sign()
    for k in planning.TASKS:
        result = {"verdict": "warning", "anchor": "C1"}
        receipt = {
            "id": k,
            "live": True,
            "route": "local",
            "task": "planning_" + k,
            "status": "complete",
            "cost": 0,
            "prompt_hash": digest(k),
            "output_hash": digest(result),
            "input_hash": digest({"packet": "Brief", "evidence_ids": ["C1"], "decision": []}),
        }
        e["attempts"].append(
            {
                "role": k,
                "result": result,
                "system": k,
                "complete": True,
                "basis": "plan",
                "receipts": [receipt],
            }
        )
        e["reviews"][k] = {
            "url": k,
            "result": {
                "packet": e["hash"],
                "review": k,
                "blocking": [],
                "warnings": [],
                "rationale": k,
            },
        }
    receipt["live"] = False
    with pytest.raises(ValueError):
        sign()
    receipt["live"] = True
    result["verdict"] = "critical"
    receipt["output_hash"] = digest(result)
    with pytest.raises(ValueError):
        sign()
    planning.apply(
        s,
        "Sam",
        {
            "id": "plan",
            "op": "dispute",
            "anchor": "C1",
            "call": k,
            "confirmed": True,
            "reason": "Compare C1",
            "role": k,
        },
        store,
    )
    sign()
    assert planning.status(s, store, "Sam") == "signed" and not s["approvals"]
    with pytest.raises(ValueError):
        sign()
    other["question"] = "new"
    assert planning.status(s, store, "Sam") == "stale"
    other["question"] = ""
    e["packet"] = "changed"
    assert planning.status(s, store, "Sam") == "invalid"


def test_researcher_can_replace_one_without_erasing_alternatives():
    from test_m51 import stage
    from research_navigator.workflow import rounds
    from research_navigator.models.gateway import digest

    s, p = stage()
    draft = s["results"]["synthesis"]
    draft.update(hypotheses=["First", "Second", "Third"], tests=["Existing protocol"])
    p.update(version=digest(draft), replace_index=1)
    rounds.apply(s, "Sam", "review_round", p)
    revised = s["results"]["synthesis"]
    assert revised["hypotheses"] == ["First", "Less error", "Third"]
    assert revised["tests"][0] == "Existing protocol"
    assert s["rounds"][-1]["proposal"]["open_alternatives"] == ["First", "Third"]
