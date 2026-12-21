import pytest
from research_navigator.evaluation import funding as f
from research_navigator.workflow import claims_review as c


def sample(
    kind="contradiction",
    claim="A increased recall",
    quote="A decreased recall",
    confirm="contradiction",
):
    v = {
        "conclusion": "A increased recall",
        "hypothesis": "A may improve recall in rare classes",
        "test": "Compare A and B",
        "falsifier": "Reject if worse",
    }

    def ask(task, prompt, data):
        if task == "m44_confirm":
            return {"decision": confirm, "reason": "opposite direction"}
        return {
            "strength": "clear",
            "limitation": "uncertain",
            "source": "S1",
            "quote": quote,
            "findings": [
                {
                    "field": "conclusion",
                    "claim": claim,
                    "kind": kind,
                    "source": "S1",
                    "quote": quote,
                    "reason": "direction",
                    "request": "Which benchmark?",
                }
            ],
        }

    return c.inspect(v, {"S1": "A decreased recall"}, lambda _: {}, ask)


def test_conflict_needs_both_anchors_and_confirmation():
    assert sample()["blocks"]
    for x in [
        sample(claim="unlocated"),
        sample(quote="wrong quote"),
        sample(confirm="insufficient"),
        sample(kind="unsupported"),
    ]:
        assert not x["blocks"] and x["requests"]


def test_proposal_is_preserved():
    x = sample(kind="prediction", confirm="proposal")
    assert x["requests"] and not x["blocks"]


def test_frozen_and_routes():
    old = f.design(f.EVIDENCE, True, True)
    new = f.design(f.EVIDENCE, True, True, True)
    assert old["weights"] == new["weights"] and old["prompts"][-2:] == new["prompts"][-2:]
    for task in c.TASKS:
        f.validate_role("mini", task, True, True, True)
        with pytest.raises(ValueError):
            f.validate_role("frontier", task, True, True, True)


def test_no_evidence_expected_for_prediction():
    def ask(*args):
        return {
            "strength": "specific",
            "limitation": "unproven",
            "source": "S1",
            "quote": "earlier test",
            "findings": [
                {
                    "field": "hypothesis",
                    "claim": "A may outperform B",
                    "kind": "prediction",
                    "source": "",
                    "quote": "",
                    "reason": "proposed",
                    "request": "",
                },
                {
                    "field": "conclusion",
                    "claim": "Earlier test",
                    "kind": "supported",
                    "source": "S1",
                    "quote": "earlier test",
                    "reason": "located",
                    "request": "",
                },
            ],
        }

    result = c.inspect(
        {"hypothesis": "A may outperform B", "conclusion": "Earlier test"},
        {"S1": "earlier test"},
        lambda _: {},
        ask,
    )
    assert not result["blocks"] and not result["requests"]
    assert result["audit"]["findings"][0]["disposition"] == "proposal"


def test_catalogue_and_costs():
    from research_navigator.assurance.catalogue import snapshot
    from research_navigator.evaluation.funding_report import cost_role

    assert {r["id"] for r in snapshot()["rules"] if "claim_review" in r["stages"]} == {
        "RA-054",
        "RA-055",
        "RA-056",
    }
    assert all(cost_role(t) == "workflow" for t in c.TASKS)


def test_approved_ceiling(tmp_path):
    from research_navigator.models.gateway import Gateway

    (tmp_path / "approved-total-usd").write_text("57")
    assert Gateway(tmp_path).limit == 57
