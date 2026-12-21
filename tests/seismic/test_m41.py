from research_navigator.evaluation import funding as f
from research_navigator.workflow import repair


def test_targeted_repair():
    old = {"test": "fixed cost", "gap": "old scope", "quote": "immutable"}
    calls = []

    def ask(task, prompt, data):
        calls.append(task)
        if task == "objection_plan":
            return {
                "Q1": {
                    "action": "revise",
                    "field": "test",
                    "reason": "control",
                    "request": "match rows",
                }
            }
        if task == "response_patch":
            return {
                "test": "match rows" if calls.count(task) == 1 else "match rows at fixed cost",
                "quote": "fake",
            }
        if task == "m41_loss":
            return {
                "losses": [{"field": "test", "excerpt": "fixed cost", "reason": "budget vanished"}]
                if calls.count(task) == 1
                else []
            }
        assert task == "m41_check"
        return {
            "choice": "incorporated",
            "field": "test",
            "excerpt": "match rows",
            "reason": "matched",
            "source": "",
        }

    result, trace = repair.resolve({"Q1": "match?"}, {}, old, ask, ["test", "gap"])
    assert result == old | {"test": "match rows at fixed cost"}
    assert len(trace["attempts"]) == 2 and not trace["pending"] and not trace["approved"]
    assert calls.count("m41_check") == 2


def test_frozen():
    a = f.design(f.EVIDENCE)
    b = f.design(f.EVIDENCE, repairing=True)
    assert a["weights"] == b["weights"] and a["prompts"][-2:] == b["prompts"][-2:]
    assert b["milestone"] == "M41"


def test_role_boundary_and_rules():
    import pytest
    from research_navigator.assurance.catalogue import snapshot
    from research_navigator.evaluation.funding_report import cost_role

    for task in ("m41_loss", "m41_check"):
        f.validate_role("mini", task, True)
        with pytest.raises(ValueError):
            f.validate_role("frontier", task, True)
        assert cost_role(task) == "workflow"
    assert {r["id"] for r in snapshot()["rules"] if "repair" in r["stages"]} == {
        "RA-044",
        "RA-045",
        "RA-046",
    }


def test_unsupported_confirmation_and_loss():
    def ask(task, prompt, data):
        if task == "m41_loss":
            return {"losses": [{"field": "test", "excerpt": "invented", "reason": "unverified"}]}
        return {
            "choice": "incorporated",
            "field": "test",
            "excerpt": "not there",
            "reason": "yes",
            "source": "",
        }

    report = repair.verify({"Q1": "why?"}, {}, {"test": "old"}, {"test": "new"}, ask)
    assert report["losses"] == ["test"] and report["pending"] == ["Q1"]


def test_persistent_loss_rolls_back_only_the_affected_field():
    original = {"test": "matched time", "gap": "open question"}

    def ask(task, prompt, data):
        if task == "objection_plan":
            return {
                q: {"field": field, "action": "revise", "request": "clarify", "reason": "ambiguous"}
                for q, field in zip(data["criticisms"], original, strict=True)
            }
        if task == "response_patch":
            return {k: "narrowed comparison" for k in data["fields"]}
        if task == "m41_loss":
            return {
                "losses": [{"field": "test", "excerpt": "matched time", "reason": "lost control"}]
                if "test" in data["changed"]
                else []
            }
        return {
            "choice": "incorporated",
            "field": "gap",
            "excerpt": "narrowed comparison",
            "reason": "explicit",
            "source": "",
        }

    final, trace = repair.resolve(
        {"Q1": "budget?", "Q2": "scope?"}, {}, original, ask, list(original)
    )
    assert final == {"test": "matched time", "gap": "narrowed comparison"}
    assert trace["pending"] == ["Q1"]
    assert len(trace["attempts"]) == 3
    assert trace["candidate"] == trace["attempts"][-1]["verification"]["candidate"]


def test_loss_diagnostic_never_approves_a_change():
    from research_navigator.evaluation.funding_report import preserved_words

    assert preserved_words("Under a fixed budget.", "Under a fixed budget, measure error.")
    assert not preserved_words("Under a fixed budget.", "Measure error.")
    assert not preserved_words("4.1", "41")
    assert not preserved_words("", "Measure error.")
