"""T39. Lock predictions and distinguish invalid envelopes from scientific quality."""

import pytest
from research_navigator.models.format import output
from research_navigator.models.gateway import digest
from research_navigator.workflow import correction


def test_protected_prediction():
    ps = [{"id": "p", "source_id": "src", "claim_id": "c", "locator": "p.1", "text": "Study X."}]
    raw = {
        "claims": {"p0": {"spans": ["s0"], "text": "Study X."}},
        "limitations": [],
        "gaps": [],
        "gap_evidence": [],
        "tests": [],
        "counterevidence": [],
    }
    old = correction.build(dict(raw, hypotheses=["A beats B"]), ps)

    def ask(task, system, data):
        assert data["fixed_hypotheses"] == ["A beats B"]
        assert "hypotheses" not in output(task, data, hosted=True)["properties"]
        return raw

    new = correction.propose(
        "Who?",
        old,
        [],
        {"version": digest(old), "action": "Check"},
        {"blockers": [], "warnings": []},
        ask,
    )
    assert new["hypotheses"] == old["hypotheses"] and "hypotheses" not in raw
    with pytest.raises(ValueError, match="hypothesis"):
        correction.build(dict(raw, hypotheses=["B beats A"]), ps, old)
    changed = dict(old, hypotheses=["B beats A"])
    assert (
        correction.decide(
            old, changed, {}, {}, {"version": digest(old)}, {"version": digest(changed)}
        )["choice"]
        == "retain"
    )


def test_split_scores():
    from research_navigator.evaluation.metrics import split_scores

    assert split_scores("invalid", [1] * 9) == {"valid": False, "frozen": 0, "science": 9}
    assert split_scores("valid", [1] * 8 + [0]) == {"valid": True, "frozen": 9, "science": 8}
    assert split_scores("missing", [0] * 9)["science"] == 0
    for status, items in [
        ("missing", [1] * 9),
        ("valid", [0] * 8),
        ("invalid", [2] * 9),
        ("maybe", [1] * 9),
    ]:
        with pytest.raises(ValueError):
            split_scores(status, items)


def test_merge_credits_an_anchored_correction_without_a_second_gain():
    from research_navigator.workflow import merge

    def candidate(t):
        return {
            "claims": [{"text": t, "passage_id": "p", "quote": "Approximately valid."}],
            "retrieval": [{"id": "p", "text": "Approximately valid."}],
        }

    def ask(*args):
        return {
            "mapping": {
                "claims0": {
                    "status": "corrected",
                    "target": "claims0",
                    "span": "s0",
                    "reason": "The source qualifies validity.",
                    "unsupported": "Always valid",
                    "replacement": "Approximately valid",
                    "evidence": "Approximately valid",
                }
            },
            "gains": [],
            "question": "Is the qualification retained?",
        }

    review = merge.review_merge(
        "Validity?", candidate("Always valid."), candidate("Approximately valid."), ask
    )
    assert review["verified_gains"] == ["claims0"] and not review["gains"]
