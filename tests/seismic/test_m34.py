import pytest
from research_navigator.assurance import catalogue
from research_navigator.evaluation import hypotheses as h


def test_repair_once_only_invalid_fields():
    calls = []

    def ask(task, system, data):
        calls.append(data)
        return {"against": "None in scope", "for": "change"}

    original = dict(zip(["for", "against", "missing"], ["keep", "", "test"]))
    assert h.clarify(original, ask, {}) == {
        "for": "keep",
        "against": "None in scope",
        "missing": "test",
    }
    assert calls[0]["repair"] == ["against"] and original["against"] == ""
    with pytest.raises(ValueError):
        h.clarify(original, lambda *_: {}, {})


def test_challenge_only_conclusion():
    a = dict.fromkeys(h.FIELDS, "x")
    a.update(
        hypothesis="Higher recall",
        falsifier="If recall falls",
        statement="91% precision",
        conclusion="64% precision",
        quote1="91% recall and 64% precision.",
        quote2="Second source.",
    )
    c = {"sources": {"S1": a["quote1"], "S2": a["quote2"]}}
    assert not h.feedback(c, a)
    a["conclusion"] = a["statement"]
    assert set(h.feedback(c, a)) == {"RA-012", "RA-019"}
    a["quote2"] = "fake"
    assert "RA-014" in h.feedback(c, a)


def test_frozen_weights_and_catalogue():
    assert sum(h.W.values()) == 100
    assert h.score(dict.fromkeys(h.W, 2)) == 100
    with pytest.raises(ValueError):
        h.score(dict.fromkeys(h.W, True))
    assert {r.id for r in catalogue.applicable("hypothesis_trial")} >= {
        "RA-018",
        "RA-019",
        "RA-020",
        "RA-021",
    }


def test_team_plan_repair_preserves_accepted_questions():
    from research_navigator.workflow import team

    seen = []

    def ask(task, system, data):
        seen.append(task)
        if task == "team_plan":
            return {"questions": ["Which outcome?", ""]}
        assert data["keep"] == ["Which outcome?"] and data["count"] == 1
        return {"questions": ["Matched controls?"]}

    assert team.plan("Question", ask) == ["Which outcome?", "Matched controls?"]
    assert seen == ["team_plan", "team_clarify"]
    with pytest.raises(ValueError):
        team.plan("Question", lambda *_: {"questions": ["x", "x"]})


def test_removing_one_rule_and_blinding():
    from research_navigator.models.gateway import digest

    c = {"statement": "x", "sources": {"S1": "a", "S2": "b"}}
    a = dict.fromkeys(h.FIELDS, "x")
    a.update(
        hypothesis="Higher recall",
        falsifier="If recall falls",
        quote1="a",
        quote2="b",
        conclusion="y",
    )

    def ask(task, prompt, payload):
        assert not {"weights", "arm", "expected", "ratings"} & payload.keys()
        if task == "lab_plan":
            return {"for": "a", "against": "", "missing": "test"}
        if task == "m34_patch":
            return {"against": "absent"}
        if task == "m34_grade":
            return {**dict.fromkeys(h.W, 2), "reason": "scoped"}
        if "draft" in payload:
            return {**a, "conclusion": "fixed" if payload["feedback"] else "x"}
        return {**a, "conclusion": "x"}

    row = h.experiment(c, ask, 0)
    assert row["arms"]["RA-018"] is None
    assert row["arms"]["RA-019"] == row["arms"]["B"] != row["arms"]["C"]
    row["ratings"] = {digest(v): h.assess(c, v, ask) for v in row["arms"].values() if v}
    assert h.summary([row, row])["effects"]["RA-018"]["difference"] == 100


def test_published_trial_is_scoped_and_reconciles():
    import json
    from statistics import mean

    data = json.loads((catalogue.ROOT / "apps/web/src/m34.json").read_text())
    assert len(data["topics"]) == data["n"] == 10
    assert len({url for item in data["topics"] for url in item["urls"]}) == 20
    assert data["weights"] == h.W and data["cost"] <= 0.60
    for arm in "ABC":
        assert mean(t["scores"][arm] for t in data["topics"]) == data["scores"][arm]
        assert (
            sum(w * data["dimensions"][arm][k] for k, w in h.W.items()) / 100 == data["scores"][arm]
        )
    assert data["paired"]["CA"]["difference"] == data["scores"]["C"] - data["scores"]["A"]
    assert set(data["effects"]) == set(h.RULES)
    assert data["topics"][7]["final"] == ["RA-014"]


def test_corpus_allowlist_before_dispatch(tmp_path):
    from research_navigator.evaluation.hypothesis_trial import trial

    fake = tmp_path / "corpus.json"
    fake.write_text("[]")
    with pytest.raises(ValueError, match="Unexpected public corpus"):
        trial(fake, tmp_path / "trial", tmp_path)
    assert not (tmp_path / "trial").exists()


def test_review_trace_and_invalid_claim():
    from research_navigator.workflow import project

    s = project.initial("demo", "Test", False)
    data = {"hypotheses": ["Higher recall?"], "claims": [{"text": "Higher recall."}]}
    checks = catalogue.run(
        s,
        "synthesis",
        "synthesis",
        data,
        [],
        context={"_team_questions": ["Which?", "How?"], "_clarified": True},
    )
    results = {r["id"]: r for r in checks}
    assert results["RA-018"]["result"] == "pass"
    assert results["RA-019"]["result"] == "fail"
    assert not s["approvals"]
