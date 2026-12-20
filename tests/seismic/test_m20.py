"""T32. Role isolation, passage binding and version-specific evaluation."""

import pytest
from research_navigator.models.gateway import digest
from research_navigator.workflow import team

ps = [
    {"id": "p1", "source_id": "a", "text": "Alpha."},
    {"id": "p2", "source_id": "b", "text": "Beta."},
]


def test_independent_roles_and_binding():
    seen = []

    def ask(task, system, data):
        seen.append(task)
        if task == "team_plan":
            return {"questions": ["How?", "Compared with what?"]}
        if task == "team_extract":
            assert len(data["passages"]) == 1 and "reports" not in data
            return {
                "p0": {"span": data["groups"]["p0"][0]["id"], "point": "Method", "limit": "Scope"}
            }
        if task == "team_alternative":
            assert set(data) == {"question", "passages"}
            return {"interpretation": "Possibly", "evidence": ["p1"], "unknown": "scope"}
        if task == "team_challenge":
            assert len(data["reports"]) == 2
            return {
                "objection": "No common comparison",
                "evidence": ["p2"],
                "test": "Match controls",
            }
        assert task == "team_evaluate" and set(data) == {"draft", "question", "passages"}
        return {
            "verdict": "revise",
            "reason": "Wrong comparator",
            "evidence": ["p1"],
            "action": "Narrow",
        }

    trace = team.prepare("Why?", ps, ask)
    assert trace["reports"][1]["quote"] == "Beta."
    draft = {"claims": []}
    assert team.evaluate("Why?", ps, draft, ask)["version"] == digest(draft)
    assert seen == [
        "team_plan",
        "team_extract",
        "team_extract",
        "team_alternative",
        "team_challenge",
        "team_evaluate",
    ]


def test_invalid_evidence_and_private_route():
    with pytest.raises(ValueError):
        team.evaluate(
            "Q",
            ps,
            {},
            lambda *a: {"verdict": "ready", "reason": "OK", "evidence": ["fake"], "action": "keep"},
        )
    assert team.route("team_challenge", "local", "frontier", False) == "local"
    assert team.route("team_evaluate", "frontier", "specialist", True) == "local"
    assert team.route("team_evaluate", "frontier", "specialist", False) == "specialist"
    assert team.route("team_extract", "frontier", "specialist", False) == "frontier"


def test_role_review_requires_human_and_route_validation():
    from research_navigator.workflow import project, rounds

    s = project.initial("demo", "Team", True)
    with pytest.raises(ValueError):
        rounds.apply(s, "Alex", "review_start", {"team_route": "external"})
    rounds.apply(s, "Alex", "review_start", {"team_route": "specialist"})
    assert s["team_route"] == "local"
    s["mode"] = "live"
    s["results"]["synthesis"] = {"claims": []}
    v = digest(s["results"]["synthesis"])
    p = {
        "choice": "accept",
        "id": "synthesis",
        "version": v,
        "reason": "Reviewed",
        "passage_id": s["sources"][0]["passages"][0]["id"],
    }
    s["suggestions"]["synthesis"] = {"evaluation": {"version": v, "verdict": "revise"}}
    with pytest.raises(ValueError, match="evaluator"):
        rounds.apply(s, "Sam", "review_round", p)
    assert rounds.apply(s, "Sam", "review_round", dict(p, reviewed_team=True))
    assert not s["approvals"] and s["rounds"][-1]["reviewed_team"]


def test_team_live_path_and_blind_evaluation(monkeypatch):
    from types import SimpleNamespace

    from research_navigator.workflow import project, rounds, scheduler

    s = project.initial("demo", "Team", False)
    rounds.apply(s, "Alex", "review_start", {"team_route": "specialist"})
    s.update(mode="live", active={}, approvals={"gateA": {}, "gateB": {}})
    project.nodes(s)["synthesis"]["route"] = "frontier"
    s["results"]["gateB"] = {"matrix": [{}], "graph": [{}]}

    def generate(kind, docs, q, params, cb):
        return dict(cb("Draft", {"passages": ps, "question": q}), retrieval=ps)

    monkeypatch.setattr(scheduler.evidence, "generate", generate)
    calls = []

    class Gateway:
        def ask(self, route, task, system, data, private, receipts):
            calls.append((route, task))
            if task == "team_plan":
                return {"questions": ["What?", "How?"]}
            if task == "team_extract":
                return {"p0": {"span": "s0", "point": "Method", "limit": "Scope"}}
            if task == "team_alternative":
                return {"interpretation": "Mixed", "unknown": "Scope", "evidence": ["p1"]}
            if task == "team_challenge":
                return {"objection": "Costs", "test": "Compare", "evidence": ["p2"]}
            if task == "anchored":
                assert data["team"]["challenge"]["objection"] == "Costs"
                return {"claims": [{"span": "s0", "text": "Alpha."}]}
            if task == "stage_review":
                return {
                    "target": "t0",
                    "span": "s0",
                    "question": "How?",
                    "answer": "Scope",
                    "correction": "Keep",
                }
            assert task == "team_evaluate" and "team" not in data
            return {
                "verdict": "revise",
                "reason": "Limited",
                "action": "Narrow",
                "evidence": ["p1"],
            }

    gw = Gateway()
    draft = scheduler.execute(s, "synthesis", gw, [])
    tip = scheduler.stage_review(
        s, "synthesis", draft, SimpleNamespace(gateway=gw), [], lambda: None
    )
    assert tip["evaluation"]["version"] == digest(draft)
    assert [t for r, t in calls if r == "specialist"] == ["team_challenge", "team_evaluate"]
    assert "team" in tip and "team" not in draft


def test_omissions_are_passage_specific():
    trace = {
        "reports": [
            {
                "passage_id": "p1",
                "point": "Time to 66% with 90% removed.",
                "quote": "To 66% and 90%.",
            },
            {"passage_id": "p2", "point": "Kept 90%.", "quote": "Kept 90%."},
        ]
    }
    draft = {
        "claims": [
            {"passage_id": "p1", "text": "Time to 66%."},
            {"passage_id": "p2", "text": "Kept 90%."},
        ],
        "gaps": [],
    }
    assert team.omissions(trace, draft) == [{"passage_id": "p1", "quantities": ["90%"]}]
