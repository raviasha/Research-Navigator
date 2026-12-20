"""T34. Automatic suggestions must survive reassessment before review."""

import pytest
from research_navigator.models.gateway import digest
from research_navigator.workflow import correction as c

ps = [
    {
        "id": "p",
        "source_id": "src",
        "claim_id": "c",
        "locator": "p.1",
        "text": "Study X. Effect 50%. Limits apply.",
    }
]


def sample():
    return {
        "claims": {"p0": {"spans": ["s0", "s1"], "text": "Study X reported 50%."}},
        "limitations": ["Short"],
        "gaps": [],
        "gap_evidence": [],
        "hypotheses": [],
        "tests": [],
        "counterevidence": [],
    }


def test_bound_patch():
    d = c.build(sample(), ps)
    assert d["claims"][0]["quote"] == "Study X. Effect 50%."
    bad = sample()
    bad["claims"]["p0"]["spans"] = ["s9"]
    with pytest.raises(ValueError):
        c.build(bad, ps)
    with pytest.raises(ValueError):
        c.build(dict(sample(), claims={}), ps)


def test_reassessment_blocks_regressions():
    d = c.build(sample(), ps)
    a = {"complete": True, "blockers": [], "warnings": []}
    e = {"version": digest(d), "verdict": "ready"}
    assert c.decide(d, d, a, a, e, e)["choice"] == "retain"
    original = dict(d, tests=[])
    revised = dict(d, tests=["Randomized test"])
    ev = dict(e, version=digest(revised))
    assert c.decide(original, revised, a, a, e, ev)["choice"] == "propose"
    for fail in [dict(a, complete=False), dict(a, blockers=["new"])]:
        assert c.decide(original, revised, a, fail, e, ev)["choice"] == "retain"
    assert c.decide(original, revised, a, a, e, dict(ev, verdict="revise"))["choice"] == "retain"
    with pytest.raises(ValueError):
        c.decide(original, revised, a, a, e, e)


def test_longer_quote_is_not_a_scientific_correction():
    d = c.build(sample(), ps)
    updated = sample()
    updated["claims"]["p0"]["spans"].append("s2")
    new = c.build(updated, ps)
    a = {"complete": True, "blockers": [], "warnings": []}
    e = {"version": digest(d), "verdict": "revise"}
    assert c.decide(d, new, a, a, e, dict(e, version=digest(new)))["choice"] == "retain"


def test_one_pass_preserves_both_versions_and_never_signs(monkeypatch):
    from research_navigator import assurance
    from research_navigator.workflow import project, rounds

    s = project.initial("demo", "Controlled", True)
    with pytest.raises(ValueError):
        rounds.apply(s, "Alex", "review_start", {"auto_correct": True})
    rounds.apply(s, "Alex", "review_start", {"auto_correct": True, "team_route": "local"})
    assert s["auto_correct"]
    s.update(mode="live", active={})
    s["results"]["gateB"] = {
        "matrix": [{"rows": [{"passage_id": "p", "claim": "50%"}]}],
        "graph": [{}],
    }
    d = c.build(sample(), ps)
    observed = []

    def ask(task, system, data):
        observed.append(task)
        if task == "team_evaluate":
            assert set(data) == {"passages", "draft", "question"}
            return {"verdict": "revise", "reason": "Limited", "action": "Narrow", "evidence": ["p"]}
        assert task == "correction" and "draft" not in data
        return dict(sample(), tests=["Controlled comparison"])

    def audit(candidate, *args, **kwargs):
        return {
            "complete": True,
            "blockers": [],
            "warnings": [],
            "candidate_hash": digest(candidate),
        }

    monkeypatch.setattr(assurance, "audit", audit)
    result = c.run(s, "synthesis", d, [], ask, True)
    assert observed == ["team_evaluate", "correction", "team_evaluate"]
    record = s["active"]["correction"]
    assert record["original"] == d and result == record["proposal"] and result != d
    assert not s["approvals"] and not s["reviewed"]


def test_preserve_only_exact_previous_gap_links():
    d = c.build(sample(), ps)
    links = [{"support": ["p"], "against": [], "scope": "here", "missing": "a control"}]
    old = dict(d, gaps=["Where is the control?"], gap_evidence=links)
    raw = dict(sample(), gap_evidence=links)
    assert c.build(raw, ps, old)["gaps"] == old["gaps"]
    assert raw["gaps"] == []
    with pytest.raises(ValueError):
        c.build(dict(raw, gap_evidence=[dict(links[0], scope="elsewhere")]), ps, old)


def test_guided_review_requires_answer_for_current_version():
    from research_navigator.workflow import project, rounds

    s = project.initial("demo", "Research", True)
    rounds.apply(s, "Alex", "review_start", {"guided": True})
    s["results"]["ingest"] = {"sources": s["sources"]}
    p = {
        "id": "ingest",
        "version": digest(s["results"]["ingest"]),
        "passage_id": s["sources"][0]["passages"][0]["id"],
        "reason": "What is missing?",
        "choice": "accept",
    }
    with pytest.raises(ValueError, match="question"):
        rounds.apply(s, "Sam", "review_round", p)
    rounds.apply(s, "Alex", "review_round", dict(p, choice="question"))
    rounds.apply(
        s,
        "Sam",
        "review_round",
        dict(p, choice="answer", reason="Only the first period is covered."),
    )
    assert rounds.apply(s, "Sam", "review_round", p)


def test_refinement_binds_existing_gap_test_and_hypothesis():
    from research_navigator.workflow import rounds

    d = c.build(sample(), ps)
    d.update(
        gaps=["No matched comparison"],
        gap_evidence=[
            {"scope": "Two studies", "support": ["p"], "against": [], "missing": "Matched data"}
        ],
        hypotheses=["A will beat B on accuracy"],
        tests=["Compare accuracy under fixed controls. Refute if A scores below B."],
    )
    d["retrieval"] = [{"id": "p", "source_id": "src"}, {"id": "q", "source_id": "other"}]
    d["claims"].append({"passage_id": "q", "source_id": "other"})
    d["gap_evidence"][0]["support"].append("q")
    p = {
        "design": {
            "kind": "opportunity",
            "outcome": "accuracy",
            "controls": "fixed controls",
            "prediction": "higher",
            "refutation": "at_most",
            "failure": "A scores below B",
            "aligned": True,
        },
        "hypothesis": 0,
        "gap": 0,
        "test": 0,
        "falsifier": "A scores below B",
        "basis": "No matched controls in the two studies.",
    }
    assert rounds.refinement(d, p)["hypothesis"] == "A will beat B on accuracy"
    for change in [{"gap": -1}, {"test": 1}, {"hypothesis": True}, {"falsifier": " "}]:
        with pytest.raises(ValueError):
            rounds.refinement(d, dict(p, **change))


def test_guide_route_preserves_local_boundary():
    from research_navigator.workflow import project, rounds, team

    s = project.initial("demo", "Guide", False)
    with pytest.raises(ValueError):
        rounds.apply(s, "Alex", "review_start", {"guide_route": "unknown"})
    rounds.apply(s, "Alex", "review_start", {"guide_route": "frontier"})
    assert team.guide(s, "specialist") == "frontier"
    assert team.guide(s, "local") == "local"
    s["private"] = True
    assert team.guide(s, "specialist") == "local"


def test_offline_project_forces_local_guidance():
    from research_navigator.workflow import project

    s = project.initial("demo", "Offline", False)
    project.apply(
        s,
        "Alex",
        "review_start",
        {"guide_route": "frontier", "team_route": "specialist"},
        None,
        True,
    )
    assert s["guide_route"] == s["team_route"] == "local"
