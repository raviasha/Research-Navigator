import pytest
from research_navigator.assurance import catalogue
from research_navigator.evaluation import hypotheses as h
from research_navigator.workflow import uncertainty as u


def test_uncertainty_review_requires_distinct_predictions():
    notes = dict.fromkeys(u.FIELDS, "Same prediction")
    assert u.issues(notes)
    assert set(u.issues({})) == set(u.RULES)
    assert set(u.RULES) <= {r.id for r in catalogue.applicable("synthesis")}
    assert set(u.RULES) <= {r.id for r in catalogue.applicable("hypothesis_trial")}


def test_matched_arms_and_omissions():
    calls = []

    def ask(task, prompt, data):
        calls.append((task, prompt, data))
        if task == "lab_plan":
            return dict.fromkeys(["for", "against", "missing"], "unknown")
        if task == "m35_review":
            return {k: "Review " + k for k in u.FIELDS}
        assert task == "m34_write"
        return dict.fromkeys(h.FIELDS, "higher if a")

    case = {"statement": "q", "sources": {"S1": "higher if a", "S2": "higher if a"}}
    row = h.experiment(case, ask, 0, m35=True)
    assert calls[0] == ("m34_write", h.WRITE, case)
    feedback = [d["feedback"] for _, p, d in calls if p == h.REVISE]
    assert len(feedback) == 5
    assert set(row["arms"]) == {"A", "B", "C", *u.RULES}
    assert sorted(len(set(f) & set(u.RULES)) for f in feedback) == [0, 2, 2, 2, 3]
    assert not any("weights" in d or "ratings" in d for _, _, d in calls)


def test_unreviewed_proposal_cannot_be_accepted():
    from research_navigator.models.gateway import digest
    from research_navigator.workflow import project, rounds

    s = project.initial("demo", "Team", True)
    rounds.apply(s, "Alex", "review_start", {"team_route": "specialist"})
    s["mode"] = "live"
    s["results"]["synthesis"] = {"claims": [], "hypotheses": ["A increases recall"]}
    version = digest(s["results"]["synthesis"])
    review = {k: "Proposal " + k for k in u.FIELDS}
    s["suggestions"]["synthesis"] = {
        "team": {"uncertainty": review},
        "evaluation": {"version": version},
    }
    p = {
        "choice": "accept",
        "id": "synthesis",
        "version": version,
        "reason": "Checked the passages",
        "reviewed_team": True,
        "passage_id": s["sources"][0]["passages"][0]["id"],
    }
    with pytest.raises(ValueError, match="uncertainty"):
        rounds.apply(s, "Sam", "review_round", p)
    with pytest.raises(ValueError):
        rounds.apply(s, "Sam", "review_round", {**p, "uncertainty_choice": "tested"})
    rounds.apply(s, "Sam", "review_round", {**p, "uncertainty_choice": "propose"})
    assert s["rounds"][-1]["uncertainty"]["basis"] == digest([version, review])
    assert not s["approvals"]


def test_frozen_protocol_and_legacy_trial():
    from research_navigator.evaluation.hypothesis_trial import protocol

    old, old_rules = protocol(False)
    new, rules = protocol(True)
    assert new[:5] == old and old_rules == list(h.RULES) and rules == list(u.RULES)
    assert set(old_rules).isdisjoint(rules)


def test_incomplete_notes_do_not_pass_or_become_pilot_evidence():
    from research_navigator.workflow import project

    s = project.initial("demo", "Trial", False)
    notes = {k: k for k in u.FIELDS}
    notes["control"] = "unknown"
    notes["primary_prediction"] = notes["rival_prediction"]
    results = catalogue.run(s, "synthesis", "synthesis", {}, [], context={"_uncertainty": notes})
    flags = {r["id"]: r["result"] for r in results}
    assert flags["RA-023"] == "pass" and flags["RA-024"] == flags["RA-025"] == "unknown"
    assert not s["approvals"] and not s["results"]


def test_team_critic_returns_checked_fields():
    from research_navigator.models.format import output
    from research_navigator.workflow import team

    ps = [{"id": "p1", "source_id": "s", "text": "Evidence."}]

    def ask(task, prompt, payload):
        if task == "team_plan":
            return {"questions": ["Which?", "Why?"]}
        if task == "team_extract":
            return {
                "p0": {"span": payload["groups"]["p0"][0]["id"], "point": "One", "limit": "Scope"}
            }
        if task == "team_alternative":
            return {"interpretation": "Alternative", "unknown": "Data", "evidence": ["p1"]}
        assert task == "team_challenge" and u.PROMPT in prompt
        schema = output(task, payload, hosted=True)["properties"]["uncertainty"]
        assert set(schema["required"]) == set(u.FIELDS)
        return {
            "objection": "Control",
            "test": "Small sample",
            "evidence": ["p1"],
            "uncertainty": {k: k for k in u.FIELDS},
        }

    result = team.prepare("Which?", ps, ask)
    assert not result["uncertainty_issues"]
    assert result["uncertainty"]["confounder"] == "confounder"


def test_repeated_benchmark_scores_match_topics_and_frozen_weights():
    import json
    from statistics import mean

    data = json.loads((catalogue.ROOT / "apps/web/src/m35.json").read_text())
    prior = json.loads((catalogue.ROOT / "apps/web/src/m34.json").read_text())
    assert data["weights"] == prior["weights"] == h.W
    assert data["model"] == prior["model"]
    assert [(t["urls"], t["question"]) for t in data["topics"]] == [
        (t["urls"], t["question"]) for t in prior["topics"]
    ]
    assert set(data["effects"]) == set(u.RULES)
    for a in "ABC":
        assert mean(t["scores"][a] for t in data["topics"]) == data["scores"][a]
        assert sum(data["dimensions"][a][k] * w for k, w in h.W.items()) / 100 == data["scores"][a]
    assert data["paired"]["CA"]["difference"] == data["scores"]["C"] - data["scores"]["A"]
    assert data["topics"][7]["final"] == ["RA-014"]
