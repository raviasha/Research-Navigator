import pytest
from research_navigator.models.gateway import digest
from research_navigator.workflow import project, rounds, scheduler


def stage():
    s = project.initial("demo", "Memory", True)
    s.update(mandatory_review=True, researcher_led=True)
    rounds.apply(s, "Sam", "review_start", {})
    docs = s["sources"]
    a, b = [d["passages"][0] for d in docs]
    s["approvals"].update(gateA=True, gateB=True)
    s["results"]["synthesis"] = {
        "retrieval": [a, b],
        "claims": [],
        "counterevidence": [],
        "limitations": [],
        "gaps": [],
        "gap_evidence": [],
        "hypotheses": ["Machine proposal"],
        "tests": [],
        "text": "Insufficient evidence.",
        "abstained": True,
    }
    p = {
        "id": "synthesis",
        "version": digest(s["results"]["synthesis"]),
        "reason": "Review scope",
        "passage_id": a["id"],
        "choice": "author",
        "proposal": {
            "gap": "Missing control",
            "hypothesis": "Less error",
            "test": "Pair the cases",
            "falsifier": "No reduction",
            "significance": "Deployment choice",
            "feasibility": "Local CPU",
            "uncertainty": "Confounding",
            "scope": "Two papers",
            "claims": [{"passage_id": a["id"], "quote": a["text"], "text": "Checked observation"}],
        },
    }
    return s, p


def test_researcher_owns_version():
    s, p = stage()
    with pytest.raises(PermissionError):
        rounds.apply(s, "Alex", "review_round", p)
    rounds.apply(s, "Sam", "review_round", p)
    d = s["results"]["synthesis"]
    assert d["hypotheses"] == ["Less error"] and "No reduction" in d["tests"][0]
    assert "synthesis" in rounds.pending(s)
    assert s["rounds"][-1]["authored"] == digest(d)
    with pytest.raises(ValueError):
        rounds.apply(s, "Sam", "review_round", p)


def test_wrong_source_cannot_pass():
    s, p = stage()
    p["proposal"]["claims"][0]["quote"] = "not in source"
    with pytest.raises(ValueError, match="Quote"):
        rounds.apply(s, "Sam", "review_round", p)


def test_no_automatic_promotion():
    s, p = stage()
    s["mode"] = "live"
    with pytest.raises(ValueError, match="researcher"):
        rounds.apply(s, "Sam", "review_round", dict(p, choice="accept"))


def test_audit_scope_and_directions():
    s, p = stage()
    s["results"]["gateA"] = {"question": s["question"]}
    s["results"]["gateB"] = {"matrix": [{}]}
    rounds.apply(s, "Sam", "review_round", p)
    assert (
        scheduler._audit_candidate(s, s["results"]["synthesis"])["scope"]["researcher_proposal"][
            "hypothesis"
        ]
        == "Less error"
    )
    from research_navigator.workflow.graph import invalidate
    from research_navigator.workflow.researcher import directions

    s["results"]["matrix"] = {"rows": []}
    rounds.apply(
        s,
        "Sam",
        "review_round",
        dict(
            p,
            id="matrix",
            choice="accept",
            direction="Reject causal reading",
            version=digest(s["results"]["matrix"]),
        ),
    )
    assert directions(s, "synthesis") == [{"stage": "matrix", "decision": "Reject causal reading"}]
    assert not directions(s, "graph")
    invalidate(s, ["matrix"])
    assert not directions(s, "synthesis")


def test_frozen_independent_packet():
    from research_navigator.evaluation.blind_pair import aggregate, packets
    from research_navigator.evaluation.hypotheses import FIELDS, JUDGE, W

    a, b = [dict.fromkeys(FIELDS, key) for key in ("one", "two")]
    views, key = packets("question", {"S1": "abc", "S2": "xyz"}, a, b)
    assert views[0]["A"] == views[1]["B"] and views[0]["judge"] == JUDGE
    assert views[0]["B"] == views[1]["A"] and "method" not in views[0]
    with pytest.raises(ValueError):
        aggregate(key, [])
    assert all(
        x["mean"] == 50
        for x in aggregate(
            key, [{"A": dict.fromkeys(W, 2), "B": dict.fromkeys(W, 0)} for _ in range(2)]
        ).values()
    )


def test_redact_new_fields():
    from research_navigator.evaluation.release import _redact

    for k in ["significance", "feasibility", "uncertainty", "tests", "limitations"]:
        assert "PRIVATE PHRASE" not in str(
            _redact({k: "PRIVATE PHRASE"}, {"PRIVATE PHRASE": "[p]"})
        )
