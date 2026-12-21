"""T42. Controlled failures at evidence review and precise correction requests."""

from copy import deepcopy

import pytest
from research_navigator import evidence
from research_navigator.workflow import completeness, correction, project


def example():
    s = project.initial("demo", "Review", False)
    s["approvals"]["gateA"] = {}
    s["results"]["gateA"] = {}
    s["mode"] = "live"
    docs = project.admitted(s)

    def response(system, data):
        p = data["passages"][0]
        base = {
            "claim_id": p["claim_id"],
            "passage_id": p["id"],
            "op": ">",
            "value": 2,
            "rounding": 1,
            "left": "84.4",
            "right": "87.3",
        }
        return {
            "claims": [{"passage_id": v["id"], "claim": v["text"]} for v in data["passages"]],
            "rules": [base],
            "relations": [],
        }

    s["results"]["matrix"] = evidence.generate("matrix", docs, s["question"], {}, None)
    s["results"]["graph"] = evidence.generate("graph", docs, s["question"], {}, response)
    return s


def test_explicit_review():
    s = example()
    g = s["results"]["graph"]
    held = g["held_rules"][0]
    assert not g["rules"] and held["rule"]["rounding"] == 1 and "interval" in held["reason"]
    with pytest.raises(ValueError, match="review"):
        evidence.generate("synthesis", project.admitted(s), s["question"], s["results"], None)
    payload = {"rules": [], "reason": "Read both sources"}
    for decisions in [
        [],
        [{"id": "stale", "reason": "incorrect"}],
        [{"id": held["id"], "reason": " "}],
    ]:
        with pytest.raises(ValueError):
            project.apply(s, "Sam", "rules", dict(payload, exclusions=decisions), None, True)
    assert not s["logic"]
    payload["exclusions"] = [{"id": held["id"], "reason": "Different comparators"}]
    with pytest.raises(PermissionError):
        project.apply(s, "Alex", "rules", payload, None, True)
    project.apply(s, "Sam", "rules", payload, None, True)
    assert s["logic"]["rules"] == [] and s["logic"]["exclusions"] == payload["exclusions"]
    assert "gateB" not in s["approvals"]
    project.gate(s, "gateB", "Sam", {"reason": "Read sources", "ack": True})
    assert "held_rules" not in s["results"]["gateB"]["graph"][0]
    assert g["held_rules"] == [held]


def test_edit_cannot_drop_hold():
    s = example()
    changed = deepcopy(s["results"]["graph"])
    changed.pop("held_rules")
    with pytest.raises(ValueError, match="held"):
        project.edit(s, {"id": "graph", "value": changed, "reason": "remove"}, "Alex")


def test_markers_and_request():
    quote = "We show that (1) nonlinear projection improves learning and (2) ResNet-50 gains 7%."
    assert completeness.markers(quote) == {"7%"}
    assert completeness.markers("At most 50 cases and two groups.") == {"at most", "50", "2"}
    d = {
        "claims": [{"id": "c", "passage_id": "p", "text": "Learning improves."}],
        "retrieval": [{"id": "p", "text": quote}],
    }
    tasks = correction.requests(
        d, [{"passage_id": "p", "quote": quote, "point": "Missing projection", "included": False}]
    )
    assert tasks[0]["claim_id"] == "c" and tasks[0]["spans"] == ["s0"]
    assert "7%" in tasks[0]["question"] and "projection" in tasks[0]["question"]
    assert not correction.requests(
        d, [{"passage_id": "p", "quote": "Forged 90%.", "point": "Missing", "included": False}]
    )


def test_mixed_rules_keep_only_the_valid_estimate():
    from research_navigator.evidence.graph import partition
    from research_navigator.evidence.retrieval import available

    s = example()
    g = s["results"]["graph"]
    rule = g["held_rules"][0]["rule"]
    docs = available(project.admitted(s))
    valid = {**rule, "op": "=", "left": "Method A", "right": "Method B"}
    output = partition([valid, rule, rule], docs, g["nodes"])
    assert output["rules"] == [valid]
    assert len({x["id"] for x in output["held_rules"]}) == 2
    for change in [
        {"approved": True},
        {"claim_id": "bad"},
        {"locator": "wrong page"},
        {"unknown": True},
    ]:
        with pytest.raises(ValueError):
            partition([{**rule, **change}], docs, g["nodes"])


def test_review_request_requires_rationale_and_matching_source():
    from research_navigator.models.format import output
    from research_navigator.models.gateway import digest

    quote = "Method A may improve recall by 7%."
    ps = [{"id": "p", "source_id": "a", "locator": "page one", "claim_id": "c", "text": quote}]
    d = correction.build(
        {
            "claims": {"p0": {"text": "Method A may improve recall.", "spans": ["s0"]}},
            "counterevidence": [],
            "gaps": [],
            "limitations": [],
            "hypotheses": [],
            "tests": [],
        },
        ps,
    )
    items = [
        {
            "passage_id": "p",
            "quote": quote,
            "point": "Estimate",
            "missing": ["7%"],
            "included": False,
        }
    ]
    for reason in ["", "The experiment reports a relative increase under the same conditions."]:

        def ask(task, system, data, reason=reason):
            assert "rationale" in output(task, data)["properties"]["c"]["required"]
            assert data["review_requests"][0]["quote"] == quote
            return {"c": {"replacement": quote, "rationale": reason, "spans": ["s0"]}}

        log = {}
        new = correction.propose(
            "Recall?",
            d,
            items,
            {"version": digest(d), "action": "review"},
            {"blockers": [], "warnings": []},
            ask,
            log,
        )
        assert (new != d) == bool(reason)
        assert log["patches"][0].get("rationale", "") == reason
