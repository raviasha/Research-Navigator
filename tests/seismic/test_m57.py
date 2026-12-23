import json
import pytest
from research_navigator.workflow import project


def test_manual_review():
    s = project.initial("test", "public", False)

    def act(op, actor="Sam", **p):
        return project.apply(
            s,
            actor,
            "assisted",
            dict(op=op, brief=s.get("assisted", [{}])[-1].get("brief"), stage="gateC", **p),
            None,
            True,
        )

    with pytest.raises(PermissionError):
        act("start", "Alex", task="check")
    s["private"] = True
    with pytest.raises(ValueError):
        act("start", task="check")
    s["private"] = False
    assert not act("start", task="check")
    r = s["assisted"][-1]
    with pytest.raises(ValueError):
        act("reply", reply="wrong", permission=True)
    act("reply", reply=r["brief"] + "\nresult", permission=True)
    advice = json.dumps(
        dict(brief=r["brief"], critique="Missing controls", route="search", prompt="Find controls")
    )
    act("advice", reply=advice, permission=True)
    assert not s["approvals"] and "choice" not in r
    s["question"] = "changed"
    with pytest.raises(ValueError):
        act("choose", route="ask", prompt="Custom")
    s["question"] = ""
    act("choose", route="ask", prompt="Custom")
    assert r["choice"]["prompt"] == "Custom" and not s["approvals"]
    with pytest.raises(ValueError):
        act("choose", route="continue", prompt="")


def test_tied_custom_plans():
    from research_navigator.decisions.planner import plan

    rows = [
        dict(
            id=h,
            score=33.75,
            held=[],
            custom=True,
            yes="a",
            no="b",
            next="check",
            terms={"feasibility": {"points": 0}},
        )
        for h in ("H1", "H2", "H3")
    ]
    choices = plan(rows, {"feasibility": 15}, None)
    assert [x["id"] for x in choices] == ["H1", "H2", "H3"]
    assert all(x["impact"] == "Can change the lead" for x in choices)


def test_direct_account_gate_review():
    s = project.initial("p", "public", False)

    def call(**p):
        return project.apply(s, "Sam", "assisted", dict(stage="gateB", **p), None, True)

    call(op="direct", task="Check a public claim", model="Account default")
    row = s["assisted"][0]
    assert row["model"] == "Account default" and "gateB" in row["review_prompt"]
    advice = dict(
        brief=row["brief"], critique="Needs replication", route="approve", prompt="Investigate"
    )
    with pytest.raises(ValueError):
        call(op="advice", brief=row["brief"], reply=json.dumps(advice), permission=True)
    advice["route"] = "ask"
    call(op="advice", brief=row["brief"], reply=json.dumps(advice), permission=True)
    assert not s["approvals"] and "choice" not in row
