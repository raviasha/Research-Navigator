import pytest
from research_navigator.evaluation import funding as f
from research_navigator.evaluation import screening as s


def test_freeze_and_score():
    old = f.design(f.EVIDENCE, True, True, True)
    new = f.design(f.EVIDENCE, True, True, True, True)
    assert old["weights"] == new["weights"] and old["prompts"][-2:] == new["prompts"][-2:]
    assert f.validate_role("mini", "m45_assess", True, True, True, True) is None
    with pytest.raises(ValueError):
        f.validate_role("frontier", "m45_assess", True, True, True, True)
    assert s.editable(["conclusion", "statement", "quote1", "quote2", "test"]) == ["test"]


def test_measurable_gain_and_tradeoffs():
    base = dict.fromkeys(s.h.W, 1)
    better = base | {"support": 2}
    assert s.choose([base, better], [0, 1]) == (1, "improved")
    assert s.choose([base, base], [0, 1]) == (0, "tie")
    assert s.choose([base, better | {"uncertainty": 0}], [0, 1]) == (0, "tradeoff")
    assert s.choose([base, better, base | {"testability": 2}], [0, 1, 2]) == (0, "tradeoff")
    assert s.choose([base, better], [0]) == (0, "unchanged")
    assert s.choose([base, base], []) == (None, "withheld")


def test_single_draft_only():
    calls = []

    def ask(task, prompt, data):
        calls.append(data)
        assert set(data) == {"statement", "sources", "proposal"}
        return dict.fromkeys(s.h.W, 1) | {"reason": "incomplete"}

    items = [{"proposal": {"hypothesis": v}, "blocks": []} for v in ("A", "B")]
    run = s.screen({"statement": "question", "sources": {"S1": "abc"}}, f.GRADE)
    assert run(items, ask) == (0, "tie")
    assert len(calls) == 4
    assert run(items, ask) == (0, "tie") and len(calls) == 4


def test_catalogue():
    from research_navigator.assurance.catalogue import snapshot
    from research_navigator.evaluation.funding_report import cost_role

    assert {r["id"] for r in snapshot()["rules"] if "screening" in r["stages"]} == {
        "RA-057",
        "RA-058",
        "RA-059",
        "RA-060",
    }
    assert cost_role("m45_assess") == "workflow"


def test_order_does_not_change_winner():
    baseline = dict.fromkeys(s.h.W, 1)
    weak = baseline | {"feasibility": 0}
    strong = baseline | {"uncertainty": 2}
    assert s.choose([baseline, weak, strong], [0, 1, 2]) == (2, "improved")
    assert s.choose([baseline, strong, weak], [0, 1, 2]) == (1, "improved")
    assert s.choose([baseline, weak], [1]) == (None, "withheld")
    assert s.choose([baseline, strong], [1]) == (1, "improved")


def test_approved_run_ceiling(tmp_path):
    from research_navigator.models.gateway import Gateway

    (tmp_path / "approved-total-usd").write_text("60")
    assert Gateway(tmp_path).limit == 60
