import pytest
from research_navigator.evaluation import funding as f
from research_navigator.workflow import alternatives as a


def test_boundaries():
    for task in a.TASKS:
        f.validate_role("mini", task, True, True)
        with pytest.raises(ValueError):
            f.validate_role("frontier", task, True, True)
    old = f.design(f.EVIDENCE, True)
    new = f.design(f.EVIDENCE, True, True)
    assert old["weights"] == new["weights"] and old["prompts"][-2:] == new["prompts"][-2:]
    assert a.similar({"test": "Same design!"}, {"test": "same design."})
    assert not a.similar({"test": "Match rows by class"}, {"test": "Hold wall time constant"})


def test_choice():
    items = [{"blocks": []}, {"blocks": []}, {"blocks": ["fabricated"]}]
    assert a.select(items, [[1, 2, 0], [2, 1, 0]]) == 1
    assert a.select(items, [[1, 2, 0], [2, 0, 1]]) == 0
    assert a.select(items, [[2, 1, 0], [2, 1, 0]]) == 1


def test_loss_warning_is_not_a_veto():
    original = {"hypothesis": "compare accuracy", "test": "check accuracy"}

    def ask(task, prompt, data):
        if task == "m43_integrity":
            return {"verdict": "clear", "quote": "actual", "source": "S1"}
        if task == "response_patch":
            return {"hypothesis": "lower rare class error", "test": "measure recall"}
        if task == "objection_plan":
            return {}
        if task == "m43_compare":
            return {
                k: {"merit": 9 if v != original else 4, "reason": "better test"}
                for k, v in data["options"].items()
            }
        if task == "m41_loss":
            return {"losses": [{"field": "test", "reason": "narrower", "excerpt": "accuracy"}]}
        return {"choice": "unresolved", "reason": "needs review"}

    candidate, trace = a.resolve(
        {"Q1": "scope?"}, {"S1": "actual data"}, original, ask, list(original)
    )
    assert candidate != original and trace["verification"]["losses"] == ["test"]
    assert len(trace["skipped"]) == 1 and trace["pending"] == ["Q1"] and not trace["approved"]
    assert a.inspect(candidate, {}, lambda _: {}, ask)["blocks"]


def test_catalogue_and_task_mapping():
    from research_navigator.assurance.catalogue import snapshot
    from research_navigator.evaluation.funding_report import cost_role

    assert {r["id"] for r in snapshot()["rules"] if "alternatives" in r["stages"]} == {
        "RA-050",
        "RA-051",
        "RA-052",
        "RA-053",
    }
    for task in a.TASKS:
        assert cost_role(task) == "workflow"
