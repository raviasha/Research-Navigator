import json

import pytest
from research_navigator.discovery_report import example
from research_navigator.workflow import dialogue, rounds
from test_m50 import act, state


def local(s):
    act(s, local_advice=True)
    assert s["rounds"][-1]["choice"] == "question"
    dialogue.finish(
        s,
        lambda *args: {
            "answer": "Uncertain.",
            "source": "E0",
            "recommendation": "continue",
            "why": "Scope sufficient.",
            "focus": "Matched storage control",
        },
    )
    return s["rounds"][-1]


def test_guidance_override():
    s = state()
    s["private"] = False
    row = local(s)
    assert row["advice"]["recommendation"] == "continue"
    assert "Matched storage" in row["prompts"]["web"]
    assert row["brief"] in row["prompts"]["deep"]
    with pytest.raises(PermissionError):
        act(s, "hold", "Alex", path="web")
    with pytest.raises(ValueError):
        act(s, "hold", path="approve")
    act(s, "hold", path="deep")
    assert s["rounds"][-1]["path"] == "deep"
    with pytest.raises(ValueError):
        act(s, "hold", path="import", raw=json.dumps(example("other")), permitted=True)
    act(s, "hold", path="import", raw=json.dumps(example(row["brief"])), permitted=True)
    assert s["rounds"][-1]["unverified"]["brief_id"] == row["brief"]
    assert rounds.pending(s) and not s["approvals"]


def test_private_and_cycles():
    s = state()
    assert not local(s).get("prompts")
    with pytest.raises(ValueError):
        act(s, "hold", path="deep")
    with pytest.raises(ValueError):
        act(s, "hold", path="renew")
    for _ in range(12):
        act(s)
    assert sum(r["choice"] == "question" for r in s["rounds"]) == 13
    assert rounds.pending(s)


def test_return_to_earlier_question():
    s = state()
    s["private"] = False
    row = local(s)
    s["revision"] += 1
    local(s)
    act(
        s,
        "hold",
        path="import",
        brief=row["brief"],
        raw=json.dumps(example(row["brief"])),
        permitted=True,
    )
    assert s["rounds"][-1]["answer_revision"] == row["revision"]


@pytest.mark.parametrize("cap", [1, 3, 5, 7])
def test_simulation_protocol(cap):
    from research_navigator.evaluation.m50 import review

    log = []

    def ask(role, task, prompt, data):
        if role == "researcher":
            return {
                "action": "ask" if data["remaining"] else "hold",
                "reason": "What does recall mean?",
            }
        return {"source": "E0", "answer": "No direct evidence."}

    assert not review("matrix", {}, state()["sources"], [], ask, log, cap=cap)
    assert sum(r.get("action") == "ask" for r in log) == cap
