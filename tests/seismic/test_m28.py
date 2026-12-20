from research_navigator.models.gateway import Gateway


def test_ceiling(tmp_path):
    (tmp_path / "approved-total-usd").write_text("37")
    assert Gateway(tmp_path).limit == 37


def example():
    ps = [{"id": "p", "source_id": "a"}, {"id": "q", "source_id": "b"}]
    d = {
        "claims": [{"passage_id": p["id"], "source_id": p["source_id"]} for p in ps],
        "gaps": ["No matched comparison in this pair"],
        "gap_evidence": [
            {
                "support": ["p", "q"],
                "against": [],
                "scope": "Both abstracts",
                "missing": "Matched accuracy",
            }
        ],
        "hypotheses": ["A has higher accuracy than B"],
        "tests": ["Compare A and B accuracy at fixed time. Refute if A does not exceed B."],
    }
    data = {
        "kind": "opportunity",
        "prediction": "higher",
        "refutation": "at_most",
        "outcome": "accuracy",
        "controls": "fixed time",
        "failure": "A does not exceed B",
        "aligned": True,
    }
    return d, ps, data


def test_opportunity():
    from research_navigator.workflow.opportunity import inspect

    d, ps, x = example()
    assert inspect(d, ps, x)["eligible"]
    for change in [
        {"kind": "missing"},
        {"kind": "answered"},
        {"refutation": "higher"},
        {"aligned": False},
        {"outcome": "loss"},
        {"controls": "fake"},
        {"failure": "made up"},
    ]:
        assert not inspect(d, ps, dict(x, **change))["eligible"]
    d["gap_evidence"][0]["support"] = ["p"]
    assert not inspect(d, ps, x)["eligible"]
    d["gap_evidence"][0]["support"] = ["p", "q"]
    d["claims"].pop()
    assert not inspect(d, ps, x)["eligible"]


def test_hold_missing_comparison():
    from research_navigator.workflow import team

    d, ps, x = example()

    def ask(*args):
        return {
            "verdict": "ready",
            "reason": "Test",
            "action": "Check",
            "evidence": ["p"],
            "design": dict(x, kind="missing"),
        }

    assert team.evaluate("Why?", ps, d, ask)["verdict"] == "revise"


def test_guided_review():
    import pytest
    from research_navigator.workflow.rounds import refinement

    d, ps, x = example()
    d["retrieval"] = ps
    p = {
        "gap": 0,
        "hypothesis": 0,
        "test": 0,
        "basis": "Two abstracts, no matched protocol",
        "falsifier": x["failure"],
        "design": x,
    }
    assert refinement(d, p)["design"]["prediction"] == "higher"
    with pytest.raises(ValueError):
        refinement(d, dict(p, design=dict(x, refutation="higher")))
    with pytest.raises(ValueError):
        refinement(d, dict(p, design=dict(x, kind="missing")))
    assert refinement(d, dict(p, withhold=True, kind="missing"))["status"] == "withheld"
