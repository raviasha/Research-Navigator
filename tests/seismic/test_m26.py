"""T38. A correction must remove an unsupported assertion, never a caveat."""

import pytest
from research_navigator.models.gateway import digest
from research_navigator.workflow import correction, meaning


def compare(
    old="Intervals are valid.",
    new="Intervals are approximately valid.",
    status="corrected",
    gain=True,
    **extra,
):
    q = "Intervals are approximately valid."

    def draft(t):
        return {
            "text": t,
            "claims": [{"text": t, "quote": q, "passage_id": "p", "id": "c"}],
            "retrieval": [{"id": "p", "text": q}],
        }

    a, b = draft(old), draft(new)
    row = {
        "span": "s0",
        "status": status,
        "target": "claims0",
        "reason": "Correction of overstatement",
        "unsupported": "are valid",
        "replacement": "approximately valid",
        "evidence": "approximately valid",
        **extra,
    }
    guide = {
        "mapping": {"claims0": row},
        "gains": [
            {
                "span": "s0",
                "target": "claims0",
                "status": "addition",
                "reason": "Restored approximation",
            }
        ]
        if gain
        else [],
        "question": "Is the approximation justified?",
    }
    r = meaning.assess("Scope?", a, b, lambda *args: guide)
    audit = {"complete": True, "blockers": [], "warnings": []}

    def ev(x):
        return {"version": digest(x), "verdict": "revise"}

    return r, correction.decide(a, b, audit, audit, ev(a), ev(b), r)["choice"]


def test_supported_narrowing():
    r, choice = compare()
    assert choice == "propose" and not r["preserved"] and r["corrections_verified"]
    assert r["rows"][0]["evidence"] == "approximately valid"


@pytest.mark.parametrize(
    "changes",
    [
        {"evidence": "fake"},
        {"unsupported": "missing"},
        {"replacement": "exact"},
        {"new": "Intervals are approximately valid at 80%."},
    ],
)
def test_reject_unverified(changes):
    assert compare(**changes)[1] == "retain"


@pytest.mark.parametrize("status", ["preserved", "corrected"])
def test_lost_qualification(status):
    assert (
        compare(
            "Intervals are approximately valid.",
            "Intervals are valid.",
            status,
            unsupported="approximately valid",
            replacement="valid",
            evidence="valid",
        )[1]
        == "retain"
    )


def test_correction_cannot_change_hypothesis():
    d = {"hypotheses": ["A beats B"], "retrieval": [{"id": "p", "text": "Evidence."}]}

    def ask(*args):
        return {
            "mapping": {
                "hypotheses0": {
                    "target": "hypotheses0",
                    "status": "corrected",
                    "reason": "Reversed",
                    "span": "s0",
                }
            },
            "question": "Reverse?",
            "gains": [],
        }

    with pytest.raises(ValueError, match="claim"):
        meaning.assess("Outcome?", d, dict(d, hypotheses=["B beats A"]), ask)


def test_correction_needs_no_duplicate_gain():
    r, choice = compare(gain=False)
    assert choice == "propose" and r["corrections_verified"]
    assert r["corrected_targets"] == ["claims0"] and not r["gains"]
