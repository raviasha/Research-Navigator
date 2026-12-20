"""M19 claim-local proposals require a second evidence check."""

import pytest
from research_navigator.workflow import claim_review


def sample():
    return {
        "claims": [
            {"id": "c1", "text": "A always wins.", "quote": "A beat B.", "passage_id": "p1"},
            {"id": "c2", "text": "B tied C.", "quote": "B tied C.", "passage_id": "p2"},
        ],
        "text": "A always wins.\nB tied C.",
        "gaps": ["Unknown"],
        "counterevidence": ["p2"],
    }


def run(verdict="replace", text="A beat B.", span="s0"):
    d = sample()

    def ask(task, system, payload):
        if payload["phase"] == "verify":
            return {"decision": verdict, "reason": "Check scope."}
        return {"span": span, "wording": text, "reason": "Scope is too broad."}

    return claim_review.merge(
        d,
        [{"id": "p1", "text": "A beat B."}, {"id": "p2", "text": "B tied C."}],
        ["c1"],
        "Which comparison?",
        ask,
    )


def test_isolate_change():
    d, log = run()
    assert d == dict(
        sample(),
        claims=[dict(sample()["claims"][0], text="A beat B."), sample()["claims"][1]],
        text="A beat B.\nB tied C.",
    )
    assert log[0]["choice"] == "replace"


def test_keep_and_invalid():
    assert run("keep")[0] == sample()
    assert run(text="A won by 55%.")[0] == sample()
    assert run(text="We found A beat B.")[0] == sample()
    with pytest.raises(ValueError):
        run(span="bad")
    with pytest.raises(ValueError):
        run(verdict="yes")
    with pytest.raises(ValueError):
        claim_review.merge(sample(), [], ["unknown"], "why", None)


def test_claim_choice_version_and_role():
    from research_navigator.models.gateway import digest
    from research_navigator.workflow import project, rounds

    s = project.initial("demo", "Claim", True)
    rounds.apply(s, "Alex", "review_start", {})
    s["mode"] = "live"
    s["results"]["synthesis"] = sample()
    p = {
        "id": "synthesis",
        "choice": "claims",
        "claim_ids": ["c1"],
        "version": digest(sample()),
        "reason": "Check scope",
        "passage_id": s["sources"][0]["passages"][0]["id"],
    }
    with pytest.raises(PermissionError):
        rounds.apply(s, "Alex", "review_round", p)
    with pytest.raises(ValueError):
        rounds.apply(s, "Sam", "review_round", dict(p, claim_ids=["bad"]))
    assert not s["rounds"]
    assert rounds.apply(s, "Sam", "review_round", p)
    assert s["followups"]["synthesis"]["claim_ids"] == ["c1"] and "synthesis" not in s["results"]


def test_verify_separates_wording_and_evidence():
    def ask(task, system, data):
        if data["phase"] == "verify":
            assert data["earlier_wording"] == "A always wins."
            assert data["proposed_wording"] == "A beat B."
            assert "original" not in data and data["support"] == "A beat B."
            return {"decision": "replace", "reason": "Narrower"}
        return {"span": "s0", "wording": "A beat B.", "reason": "Unsupported"}

    claim_review.merge(sample(), [{"id": "p1", "text": "A beat B."}], ["c1"], "why", ask)


def test_coverage_requires_all_passages():
    with pytest.raises(ValueError):
        claim_review.plan("why", [{"id": "p", "text": "A."}], lambda *args: {"items": []})


def test_scheduler_rechecks_single_claim_without_rewriting_context():
    from research_navigator.evidence.retrieval import available
    from research_navigator.evidence.synthesis import _draft
    from research_navigator.models.gateway import digest
    from research_navigator.workflow import project, rounds, scheduler

    s = project.initial("demo", "Claim", True)
    rounds.apply(s, "Alex", "review_start", {})
    s["mode"] = "live"
    s["approvals"] = {"gateA": {}, "gateB": {}}
    ps = available(project.admitted(s))
    p = next(iter(ps.values()))
    d = _draft(
        {
            "claims": [{"text": "A always wins.", "quote": p["text"], "passage_id": p["id"]}],
            "limitations": ["Small sample"],
            "tests": [],
            "counterevidence": [],
            "gaps": [],
            "hypotheses": [],
            "retrieval": [p],
        },
        ps,
    )
    s["results"]["synthesis"] = d
    rounds.apply(
        s,
        "Sam",
        "review_round",
        {
            "id": "synthesis",
            "choice": "claims",
            "claim_ids": [d["claims"][0]["id"]],
            "version": digest(d),
            "reason": "Check scope",
            "passage_id": p["id"],
        },
    )
    s["active"] = {}
    calls = []

    class Mock:
        def ask(self, route, task, system, payload, private, receipts):
            assert private and route == "local" and task == "claim_review"
            calls.append(payload["phase"])
            if payload["phase"] == "verify":
                return {"decision": "keep", "reason": "Insufficient"}
            return {"span": "s0", "wording": "A beat B.", "reason": "Scope"}

    assert scheduler.execute(s, "synthesis", Mock(), []) == d
    assert calls == ["propose", "verify"] and s["active"]["claim_reviews"][0]["choice"] == "keep"
