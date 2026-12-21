from research_navigator.workflow import objections as o


def test_four_outcomes():
    actions = ["revise", "defend", "literature", "human"]
    notes = {k: "What justifies this?" for k in actions}
    source = {"S1": "Exact support for this claim."}
    original = {"hypothesis": "Original idea", "test": "Keep this"}

    def ask(task, prompt, data):
        if task == "objection_plan":
            return {
                k: {
                    "action": k,
                    "field": "hypothesis",
                    "reason": "Scope is unclear",
                    "request": "Which setting is supported?",
                }
                for k in notes
            }
        if task == "response_patch":
            assert data["fields"] == ["hypothesis"]
            return {"hypothesis": "Narrower prediction", "test": "discard"}
        assert task == "response_verify"
        return {
            "losses": [],
            "decisions": {
                k: {
                    "choice": "incorporated" if k == "revise" else "rejected",
                    "field": "hypothesis",
                    "source": "S1",
                    "excerpt": "Narrower prediction" if k == "revise" else "Exact support",
                    "reason": "Addresses scope",
                }
                for k in notes
            },
        }

    result, trace = o.resolve(notes, source, original, ask, ["hypothesis", "test"])
    assert result == {"hypothesis": "Narrower prediction", "test": "Keep this"}
    assert [v["action"] for v in trace["decisions"].values()] == actions
    assert trace["pending"] == ["literature", "human"]
    assert not trace["approved"]


def test_open_queue_blocks_false_closure():
    import pytest
    from research_navigator.models.gateway import digest
    from research_navigator.workflow import response_review as rr

    draft = {"hypotheses": ["Original"]}
    report = {"version": digest(draft), "rows": {"q": {"choice": "incorporated"}}, "losses": []}
    trace = {"decisions": {"q": {"action": "literature", "request": "Find matched designs"}}}
    o.bind(report, trace)
    with pytest.raises(ValueError):
        rr.confirm(report, draft, {"q": "incorporated"})
    assert rr.confirm(report, draft, {"q": "literature"})["pending"] == ["q"]


def test_false_defense_and_unchanged_revision():
    def ask(task, prompt, data):
        if task == "objection_plan":
            return {
                k: {"action": k, "field": "test", "reason": "Why", "request": "Use controls"}
                for k in data["criticisms"]
            }
        if task == "response_patch":
            return {"test": "No change"}
        return {
            "losses": [],
            "decisions": {
                k: {
                    "choice": "rejected" if k == "defend" else "incorporated",
                    "excerpt": "No change",
                    "field": "test",
                    "source": "S1",
                    "reason": "claimed",
                }
                for k in data["criticisms"]
            },
        }

    _, report = o.resolve(
        {"defend": "why", "revise": "why"},
        {"S1": "No anchor"},
        {"test": "No change"},
        ask,
        ["test"],
    )
    assert report["pending"] == ["defend", "revise"]


def test_catalogue():
    from research_navigator.assurance.catalogue import snapshot

    assert {r["id"] for r in snapshot()["rules"] if "objections" in r["stages"]} == {
        f"RA-0{i}" for i in range(33, 37)
    }


def test_section_edit_and_literature_queue():
    from research_navigator.models.gateway import digest
    from research_navigator.workflow import response_review as rr

    team = {
        "uncertainty": {},
        "challenge": {"objection": "Which control?"},
        "alternative": {"interpretation": "New evidence needed"},
    }
    draft = {
        "claims": [],
        "limitations": ["Small sample"],
        "hypotheses": ["Unbounded claim"],
        "tests": ["Test"],
        "retrieval": [{"id": "P", "text": "Published text"}],
    }

    def ask(task, prompt, data):
        if task == "objection_plan":
            return {
                k: {
                    "action": "revise" if k == "objection" else "literature",
                    "field": "hypotheses0",
                    "reason": "Missing data",
                    "request": "Find matched trials",
                }
                for k in data["criticisms"]
            }
        if task == "response_patch":
            return {"hypotheses0": "Controlled change"}
        return {
            "losses": [],
            "decisions": {
                "objection": {
                    "choice": "incorporated",
                    "field": "hypotheses0",
                    "excerpt": "Controlled change",
                    "reason": "Now controlled",
                }
            },
        }

    new, trace = rr.revise_section(draft, team, ask, actions=True)
    assert new["hypotheses"] == ["Controlled change"] and trace["candidate"] == digest(
        rr.inventory(new)
    )
    assert draft["hypotheses"] == ["Unbounded claim"]
    assert trace["decisions"]["alternative"]["action"] == "literature"


def test_loss_restores_original_and_rechecks():
    calls = []

    def ask(task, prompt, data):
        calls.append(task)
        if task == "objection_plan":
            return {
                "q": {"action": "revise", "field": "test", "reason": "scope", "request": "Revise"}
            }
        if task == "response_patch":
            return {"test": "Unbounded"}
        return {"decisions": {}, "losses": ["test"]}

    result, trace = o.resolve({"q": "Who?"}, {}, {"test": "Older adults only"}, ask, ["test"])
    assert calls.count("response_verify") == 2 and trace["pending"] == ["q"]
    assert result["test"] == "Older adults only"


def test_action_report_preserves_the_attempt_before_escalation():
    from research_navigator.evaluation.researcher_report import attempts_html

    text = attempts_html(
        {
            "baseline": {"test": "Original"},
            "attempts": [
                {
                    "proposal": {"test": "New <design>"},
                    "verification": {"losses": ["test"]},
                    "defects": [],
                }
            ],
        }
    )
    assert (
        "New &lt;design&gt;" in text and "Original" in text and "Lost qualifications · test" in text
    )
