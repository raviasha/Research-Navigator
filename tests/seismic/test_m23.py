"""T35. Only source-traceable consolidations can relax item counts."""

from copy import deepcopy

import pytest
from research_navigator.models.gateway import digest
from research_navigator.workflow import correction, meaning

P = [{"id": "p", "text": "Only adults. Follow-up lasted six weeks."}]
OLD = {
    "text": "Measured adults",
    "retrieval": P,
    "claims": [{"text": "Measured adults", "passage_id": "p", "quote": "Only adults.", "id": "c"}],
    "limitations": ["Adults only", "Six weeks only"],
    "hypotheses": ["A beats B"],
    "gaps": [],
    "tests": [],
}
NEW = dict(OLD, limitations=["Adults followed for six weeks only"])
AUDIT = {"complete": True, "blockers": [], "warnings": []}


def ask(task, system, payload):
    assert task == "meaning" and set(payload) == {"question", "original", "revision", "spans"}
    return {
        "mapping": {
            key: {
                "status": "merged" if key.startswith("limitations") else "preserved",
                "target": key.replace("limitations1", "limitations0"),
                "span": "s0",
                "reason": "Same scope",
            }
            for key in payload["original"]
        },
        "gains": [],
        "question": "Did the age boundary survive?",
    }


def choose(new, review):
    return correction.decide(
        OLD,
        new,
        AUDIT,
        AUDIT,
        {"version": digest(OLD), "verdict": "revise"},
        {"version": digest(new), "verdict": "revise"},
        review,
    )["choice"]


def test_count_only_loss_can_be_reconsidered():
    review = meaning.assess("Who?", OLD, NEW, ask)
    assert choose(NEW, None) == "retain"
    assert choose(NEW, review) == "propose"
    assert review["rows"][0]["quote"] == "Only adults."
    assert choose(dict(NEW, hypotheses=["B beats A"]), review) == "retain"


@pytest.mark.parametrize("failure", ["missing", "fake", "target", "gain"])
def test_invalid_mappings_rejected(failure):
    def invalid(*args):
        data = ask(*args)
        if failure == "missing":
            del data["mapping"]["hypotheses0"]
        if failure == "fake":
            data["mapping"]["claims0"]["span"] = "ghost"
        if failure == "target":
            data["mapping"]["claims0"]["target"] = "limitations0"
        if failure == "gain":
            data["gains"] = [{"target": "ghost", "span": "s0", "reason": "bad"}]
        return data

    with pytest.raises(ValueError):
        meaning.assess("Who?", OLD, NEW, invalid)


@pytest.mark.parametrize("status", ["lost", "changed", "uncertain"])
def test_same_length_semantic_regression_blocks_proposal(status):
    revised = deepcopy(OLD)
    revised["hypotheses"] = ["B beats A"]

    def flag(*args):
        data = ask(*args)
        for k, row in data["mapping"].items():
            row.update(status=status if k == "hypotheses0" else "preserved", target=k)
        return data

    assert choose(revised, meaning.assess("Who?", OLD, revised, flag)) == "retain"


def test_guide_activation_requires_bounded_correction():
    from research_navigator.workflow import project, rounds

    s = project.initial("demo", "Guide", False)
    with pytest.raises(ValueError, match="correction"):
        rounds.apply(s, "Sam", "review_start", {"meaning_review": True})
    rounds.apply(
        s,
        "Sam",
        "review_start",
        {"meaning_review": True, "auto_correct": True, "team_route": "specialist"},
    )
    assert s["meaning_review"]


def test_reviewer_can_reopen_original_and_must_record_choice():
    from research_navigator.workflow import project, rounds

    s = project.initial("demo", "Guide", True)
    rounds.apply(
        s,
        "Sam",
        "review_start",
        {"meaning_review": True, "auto_correct": True, "team_route": "local"},
    )
    s["mode"] = "live"
    s["results"].update(gateB={"matrix": [{"rows": []}]}, synthesis=NEW, audit={})
    ev = {"version": digest(OLD), "verdict": "revise"}
    review = meaning.assess("Who?", OLD, NEW, ask)
    r = {
        "original": OLD,
        "proposal": NEW,
        "initial": ev,
        "meaning": review,
        "decision": {"choice": "propose"},
    }
    s["attempts"] = [
        {
            "id": "x",
            "basis": digest(s["results"]["gateB"]),
            "node": "synthesis",
            "status": "complete",
            "correction": r,
        }
    ]
    s["suggestions"]["synthesis"] = {
        "correction_attempt": "x",
        "evaluation": dict(ev, version=digest(NEW)),
    }
    p = {
        "id": "synthesis",
        "choice": "accept",
        "version": digest(NEW),
        "reviewed_team": True,
        "passage_id": s["sources"][0]["passages"][0]["id"],
        "reason": "Keep limitations separate.",
    }
    with pytest.raises(ValueError, match="meaning"):
        rounds.apply(s, "Sam", "review_round", p)
    p["choice"] = "original"
    with pytest.raises(PermissionError):
        rounds.apply(s, "Alex", "review_round", p)
    with pytest.raises(ValueError):
        rounds.apply(s, "Sam", "review_round", dict(p, version=digest(OLD)))
    rounds.apply(s, "Sam", "review_round", p)
    assert s["results"]["synthesis"] == OLD and "audit" not in s["results"]
    assert s["suggestions"]["synthesis"]["evaluation"] == ev
    assert not s["reviewed"] and s["rounds"][-1]["choice"] == "original"


def test_multiple_additions_per_item_and_unsupported_gain():
    def extra(*args):
        result = ask(*args)
        result["gains"] = [
            {"target": "limitations0", "span": "s0", "reason": str(i), "status": "addition"}
            for i in range(5)
        ]
        result["gains"][-1]["status"] = "unsupported"
        return result

    review = meaning.assess("Who?", OLD, NEW, extra)
    assert len(review["gains"]) == 5 and choose(NEW, review) == "retain"


def test_reopening_held_proposal_requires_explanation_and_fresh_review():
    from research_navigator.workflow import project, rounds

    s = project.initial("demo", "Guide", True)
    rounds.apply(
        s,
        "Sam",
        "review_start",
        {"meaning_review": True, "auto_correct": True, "team_route": "local"},
    )
    s["mode"] = "live"
    s["results"].update(gateB={"matrix": [{"rows": []}]}, synthesis=OLD, audit={})
    r = {
        "original": OLD,
        "proposal": NEW,
        "reassessment": {"version": digest(NEW), "verdict": "revise"},
        "meaning": meaning.assess("Who?", OLD, NEW, ask),
        "decision": {"choice": "retain"},
    }
    s["attempts"] = [
        {
            "id": "x",
            "basis": digest(s["results"]["gateB"]),
            "node": "synthesis",
            "status": "complete",
            "correction": r,
        }
    ]
    s["suggestions"]["synthesis"] = {"correction_attempt": "x"}
    p = {
        "id": "synthesis",
        "choice": "proposal",
        "version": digest(OLD),
        "reviewed_meaning": True,
        "passage_id": s["sources"][0]["passages"][0]["id"],
        "reason": "Follow-up and age are both specified.",
    }
    with pytest.raises(ValueError):
        rounds.apply(s, "Sam", "review_round", p)
    r["can_reopen"] = True
    with pytest.raises(ValueError):
        rounds.apply(s, "Sam", "review_round", dict(p, reviewed_meaning=False))
    assert not rounds.apply(s, "Sam", "review_round", p)
    assert s["results"]["synthesis"] == NEW and "audit" not in s["results"]
    assert not s["reviewed"] and not s["approvals"]
