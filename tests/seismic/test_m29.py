"""T41. A bad edit must not erase adjacent evidence."""

from copy import deepcopy

import pytest
from research_navigator.models.format import output
from research_navigator.models.gateway import digest
from research_navigator.workflow import correction as c
from research_navigator.workflow import rounds


def draft():
    ps = [
        {
            "id": "p",
            "claim_id": "c",
            "source_id": "z",
            "locator": "one",
            "text": "Study A may reach 50%. Sample limited.",
        },
        {
            "id": "q",
            "claim_id": "d",
            "source_id": "y",
            "locator": "two",
            "text": "Study B reached 70%.",
        },
    ]
    return c.build(
        {
            "claims": {
                "p0": {"text": "Study A may reach 60%.", "spans": ["s0"]},
                "p1": {"text": "Study B reached 70%.", "spans": ["s2"]},
            },
            "gaps": ["Which wins?"],
            "gap_evidence": [
                {"support": ["p"], "against": ["q"], "scope": "here", "missing": "trial"}
            ],
            "limitations": ["No comparison"],
            "hypotheses": ["A wins"],
            "tests": ["Measure both"],
            "counterevidence": ["q"],
        },
        ps,
    )


def patch():
    return {
        "c": {"original": "60%", "replacement": "50%", "spans": ["s0"]},
        "d": {"original": "70%", "replacement": "90%", "spans": ["s0"]},
    }


def test_isolated_change():
    d = draft()
    old = deepcopy(d)
    new, log = c.patch_claims(d, patch())
    assert old == d
    assert new["claims"][0]["text"] == "Study A may reach 50%."
    assert new["claims"][1] == d["claims"][1]
    assert {**new, "claims": d["claims"], "text": d["text"]} == d
    assert [r["applied"] for r in log] == [True, False]


@pytest.mark.parametrize(
    "change",
    [
        {"original": "may reach 60%", "replacement": "reaches 50%"},
        {"original": "missing"},
        {"replacement": "90%"},
        {"spans": []},
        {"spans": ["s2"]},
        {"spans": ["s0", "s0"]},
        {"replacement": ""},
        {"passage_id": "q"},
    ],
)
def test_reject_invalid_edits(change):
    raw = patch()
    raw["c"].update(change)
    assert c.patch_claims(draft(), raw)[0] == draft()


def test_no_field_injection():
    with pytest.raises(ValueError):
        c.patch_claims(draft(), dict(patch(), tests=[]))


def test_claim_mode_requires_review():
    with pytest.raises(ValueError, match="Claim repair"):
        rounds.apply(
            {"private": False, "running": False, "approvals": {}, "results": {}},
            "Sam",
            "review_start",
            {"claim_repair": True},
        )


def test_claim_prompt_and_schema():
    d = draft()

    def ask(task, system, payload):
        assert task == "correction"
        fields = output(task, payload)["properties"]
        assert set(fields) == {"c", "d"}
        assert fields["c"]["properties"]["spans"]["items"]["enum"] == ["s0", "s1"]
        assert "original" not in fields["c"]["properties"]
        return {
            "c": {"replacement": "Study A may reach 50%.", "spans": ["s0"]},
            "d": {"replacement": "", "spans": []},
        }

    log = {}
    v = c.propose(
        "question",
        d,
        [],
        {"version": digest(d), "action": "fix"},
        {"warnings": [], "blockers": []},
        ask,
        log,
    )
    assert v != d and log["patches"][0]["applied"]


@pytest.mark.parametrize(
    "case", ["corrected", "unverified", "lost", "wrong_source", "incomplete", "coverage", "noop"]
)
def test_independent_recheck(monkeypatch, case):
    from research_navigator import assurance
    from research_navigator.models.gateway import digest
    from research_navigator.workflow import completeness, team

    d = draft()
    s = {
        "question": "Which wins?",
        "active": {},
        "results": {"gateB": {"graph": [{}], "matrix": [{}]}},
        "meaning_review": True,
        "claim_repair": True,
    }
    seen = []

    def evaluate(q, ps, item, ask):
        seen.append(digest(item))
        return {"version": digest(item), "action": "repair", "verdict": "revise"}

    def audit(data, *args, **kwargs):
        assert digest(data["draft"]) == seen[-1]
        return {"complete": case != "incomplete" or len(seen) == 1, "warnings": [], "blockers": []}

    def inventory(state, key):
        return [
            {
                "label": "keep",
                "passage_id": "p",
                "point": "effect",
                "missing": [],
                "quote": "50%",
                "included": case != "coverage" or state["results"][key] == d,
            }
        ]

    monkeypatch.setattr(team, "evaluate", evaluate)
    monkeypatch.setattr(assurance, "audit", audit)
    monkeypatch.setattr(completeness, "inventory", inventory)

    def ask(task, system, payload):
        if task == "correction":
            return {
                "c": {
                    "rationale": "The cited effect was 50%.",
                    "replacement": d["claims"][0]["text"]
                    if case == "noop"
                    else "Study A may reach 50%.",
                    "spans": ["s0"],
                },
                "d": {"replacement": "", "spans": []},
            }
        assert task == "meaning" and payload["locked_keys"]
        schema = output(task, payload)["properties"]["mapping"]["properties"]
        assert schema["claims0"]["properties"]["span"]["enum"] == ["s0", "s1"]
        mapping = {
            k: {
                "status": "preserved",
                "target": k,
                "span": "s2" if k == "claims1" else "s0",
                "reason": "Same wording",
            }
            for k in payload["original"]
        }
        mapping["claims0"].update(
            status="preserved" if case == "unverified" else "corrected",
            unsupported="60%",
            replacement="50%",
            evidence="50%",
            span="s2" if case == "wrong_source" else "s0",
        )
        if case == "lost":
            mapping["claims1"]["status"] = "changed"
        return {"mapping": mapping, "gains": [], "question": "Verify estimate?"}

    result = c.run(s, "synthesis", d, [], ask, False)
    assert (result != d) == (case == "corrected")
    assert len(set(seen)) == (1 if case == "noop" else 2)
    assert s["active"]["correction"]["original"] == d
    assert "approvals" not in s
