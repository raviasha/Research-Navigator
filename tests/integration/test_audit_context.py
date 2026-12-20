"""M13 · S06, A04–05. Capture actual canvas requests without model access."""

import json
from copy import deepcopy

import pytest
from research_navigator import evidence
from research_navigator.decisions import pilot
from research_navigator.workflow import project, scheduler

QUESTION = "Does supervised practice improve unfamiliar fault diagnosis?"
SCOPE = {
    "comparison": "Mentoring versus handbook",
    "outcome": "Unfamiliar fault errors",
    "setting": "Novice workshops",
}


def project_state():
    doc = evidence.ingest("workshop.txt", b"Practice improved workshop documentation.", {})
    doc["resolution"] = "Controlled specimen"
    sources = [doc]
    branches = {k: evidence.generate(k, sources, QUESTION, {}, None) for k in ("matrix", "graph")}
    draft = evidence.generate("synthesis", sources, QUESTION, branches, None)
    draft["fixture"] = branches["matrix"]["fixture"] = branches["graph"]["fixture"] = False
    branches["matrix"]["rows"][0]["mechanism"] = "Repetition on familiar examples"
    s = project.initial("test", "Teaching", True)
    s.update(
        question=QUESTION,
        limits={**SCOPE, "cost": "private resource note"},
        mode="live",
        approvals={"gateA": {}, "gateB": {}},
        sources=sources,
        results={
            "gateA": {"question": QUESTION},
            "gateB": {
                "matrix": [branches["matrix"], {"rows": ["unselected alternative"]}],
                "graph": [branches["graph"]],
            },
            "synthesis": draft,
        },
    )
    return s


class Capture:
    def __init__(self):
        self.payloads = {}

    def ask(self, route, task, system, payload, private, receipts):
        assert route == "local" and private
        self.payloads[task] = deepcopy(payload)
        receipts.append({"task": task})
        if "matrix" in payload:
            payload["matrix"]["rows"].clear()
        return {
            "verdict": "supported" if task == "coherence" else "pass",
            "rationale": "Controlled response",
            "evidence_ids": [payload["passages"][0]["id"]],
            "findings": [],
        }


def run(s):
    calls = Capture()
    receipts = []
    audit = scheduler.execute(s, "audit", calls, receipts)
    assert audit["complete"]
    assert set(calls.payloads) == {"coherence", "style", "topology"}
    assert len({json.dumps(payload, sort_keys=True) for payload in calls.payloads.values()}) == 1
    assert len(receipts) == 3
    assert {r["candidate_hash"] for r in receipts} == {audit["candidate_hash"]}
    return calls.payloads["coherence"]


def test_auditors_receive_the_same_approved_question_scope_and_selected_matrix():
    s = project_state()
    payload = run(s)
    assert payload["question"] == QUESTION and payload["scope"] == SCOPE
    assert payload["matrix"] == s["results"]["gateB"]["matrix"][0]
    assert payload["matrix"]["rows"][0]["mechanism"] == "Repetition on familiar examples"
    assert "unselected alternative" not in json.dumps(payload)
    assert "private resource note" not in json.dumps(payload)
    assert not payload["bundle"]


@pytest.mark.parametrize("field", ["question", "scope", "matrix"])
def test_coherence_receipt_binds_each_review_input(field):
    s = project_state()
    first = run(s)
    if field == "question":
        s["results"]["gateA"]["question"] = s["question"] = "Can we replace mentoring?"
    elif field == "scope":
        s["limits"]["outcome"] = "Routine fault errors"
    else:
        s["results"]["gateB"]["matrix"][0]["rows"][0]["mechanism"] = "Feedback"
    second = run(s)
    assert first["candidate_hash"] != second["candidate_hash"]
    assert first["evidence_hash"] != second["evidence_hash"]


def test_stale_approved_context_is_rejected_before_dispatch():
    s = project_state()
    s["question"] = "Question changed without reapproval"
    with pytest.raises(ValueError, match="Gate A"):
        scheduler.execute(s, "audit", None, [])
    s = project_state()
    s["results"]["gateB"]["matrix"] = []
    with pytest.raises(ValueError, match="Gate B"):
        scheduler.execute(s, "audit", None, [])


def test_example_scores_are_private_until_grounded_for_this_specific_draft():
    s = project_state()
    d = s["decisions"]
    bundle = d["bundle"]
    draft = s["results"]["synthesis"]
    bundle["reviewed"] = True
    d["resolution"] = {"action": "decline", "reason": "sentinel-pilot"}
    payload = run(s)
    assert not payload["bundle"] and "sentinel-pilot" not in json.dumps(payload)
    for row in bundle["ranking"]:
        row["binding"] = {"claim": draft["claims"][0], "draft_hash": pilot.digest(draft)}
    assert run(s)["bundle"]["scores"] == bundle
    assert run(s)["bundle"]["pilot"] == d["resolution"]
    draft["limitations"].append("A revised section")
    assert not run(s)["bundle"]
