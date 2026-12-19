"""M11 P01–P03. Independent checks, with no production dataset or live model."""

import json

import pytest
from research_navigator import pilot_lab as lab

DATA = "unit,baseline,variant\nsecretcase,1,3\nb,2,2\nc,5,3\nd,,4\n"
TRIAL = {
    "op": "run",
    "scope": "manuscript",
    "target": "k",
    "kind": "paired",
    "metric": "Recall",
    "minimum": 3,
    "direction": "higher",
    "margin": 1,
    "content": DATA,
    "confirm": True,
    "permitted": True,
    "source": "Dev v1",
}


def setup():
    return {
        "id": "a",
        "approvals": {},
        "revision": 1,
        "manuscript": {
            "id": "m",
            "version": "v1",
            "claims": [{"id": "k", "text": "New search improves recall."}],
        },
    }


def run(s, **args):
    lab.apply(s, "Sam", TRIAL | args)
    return s["pilot_runs"][-1]


def test_pair_trace_and_review():
    s = setup()
    r = run(s)
    assert "secretcase" not in json.dumps(s) and r["status"] == "pending"
    assert r["result"]["complete"] == 3 and r["result"]["score"] == 50
    assert lab.pilot_summary(s, "manuscript", "k")["promise"] is None
    with pytest.raises(ValueError):
        run(s)
    lab.apply(s, "Sam", {"op": "admit", "id": r["id"], "reason": "Correct units"})
    stats = lab.pilot_summary(s, "manuscript", "k")
    assert stats["promise"] == 50 and stats["feasibility"] == 75
    with pytest.raises(ValueError):
        run(s)
    s["manuscript"]["version"] = "2"
    assert not lab.current_runs(s, "manuscript", "k")


def test_reviewer_gate_and_invalid_payloads():
    s = setup()
    with pytest.raises(PermissionError):
        lab.apply(s, "Alex", TRIAL)
    for p in [
        {"confirm": False},
        {"permitted": False},
        {"minimum": 0},
        {"score": 100},
        {"target": "x"},
        {"margin": float("nan")},
    ]:
        with pytest.raises(ValueError):
            run(s, **p)
    s["approvals"]["gateC"] = {"actor": "Sam"}
    with pytest.raises(ValueError):
        run(s)


def test_inadequate_and_invalid_outcomes_are_retained():
    s = setup()
    r = run(s, minimum=4)
    assert r["result"]["score"] is None
    lab.apply(s, "Sam", {"op": "withhold", "id": r["id"], "reason": "Sample shortfall"})
    assert run(s, content=DATA + "b,2,9\n")["status"] == "failed"
    assert run(s, content=DATA.replace("1,3", "nan,3"))["status"] == "failed"
    assert not lab.pilot_summary(s, "manuscript", "k")["results"]


def test_classification_excludes_self_and_ties_are_neutral():
    s = setup()
    r = run(
        s,
        kind="classify",
        content="unit,label,x,y\na,A,2,0\nb,A,3,1\nc,B,8,7\nd,B,9,6\n",
        minimum=4,
        metric="Accuracy",
        direction="higher",
        margin=0,
    )
    assert r["result"]["variant"] == 1 and r["result"]["baseline"] == 0.5
    assert r["result"]["score"] == 75


def test_grids_are_an_independent_measurement():
    a = [(1.0, 2.0), (1.0, 5.0)]
    b = [(11.0, 5.0), (1.0, 5.0)]
    assert lab.grid_distance(a, b) == 0.5 and lab.grid_distance(b, b) == 0


def test_publication_authorisation_and_independent_controls(monkeypatch):
    from research_navigator import reproduction

    s = setup()
    plan = lab.view(s)
    control = [(1.0, 1.0), (5.0, 8.0), (2.0, 3.0)]
    monkeypatch.setattr(reproduction, "load_points", lambda: {"dino": control, "other": control})
    payload = {
        "op": "run",
        "scope": "publication",
        "target": "figure6",
        "kind": "grid",
        "confirm": True,
        "permitted": True,
        "protocol": plan["hash"],
    }
    with pytest.raises(ValueError):
        lab.apply(s, "Sam", payload | {"protocol": "different"})
    with pytest.raises(ValueError):
        lab.apply(s, "Sam", payload | {"scope": "manuscript", "target": "k"})
    lab.apply(s, "Sam", payload)
    r = s["pilot_runs"][-1]
    assert r["result"]["above"] == 0 and r["status"] == "pending"
    assert "shapes" not in s and lab.view(s)["shapes"]["dino"] == control
    assert not lab.pilot_summary(s, "manuscript", "k")["results"]
    with pytest.raises(ValueError):
        lab.apply(s, "Sam", payload)


def test_offer_protocols_and_record_priority_change_only_after_admission():
    from research_navigator import discovery
    from research_navigator.workflow.project import initial

    s = initial("controlled", "Catalog", False)
    discovery.apply(s, "Sam", {"op": "example"}, None, True)
    s["revision"] = 1
    plan = lab.view(s)["plans"]["H2"]
    assert plan["unit"] and plan["metric"] and plan["baseline"] and plan["variant"]
    r = run(s, scope="discovery", target="H2", metric=plan["metric"][:100])
    assert "ranking_change" not in r
    lab.apply(s, "Sam", {"op": "admit", "id": r["id"], "reason": "Controlled test"})
    changes = r["ranking_change"]
    assert changes["before"]["H2"]["promise"] is None
    assert changes["after"]["H2"]["promise"] == 50
    assert changes["after"]["H1"]["priority"] == changes["before"]["H1"]["priority"]
    assert not s["approvals"]


def test_exact_decimal_margin_is_neutral():
    s = setup()
    r = run(s, content="unit,baseline,variant\na,0.30,0.40\nb,0.4,0.3\nc,-0.1,0\n", margin=0.1)
    assert r["result"]["ties"] == 3
    assert r["result"]["score"] == 50
