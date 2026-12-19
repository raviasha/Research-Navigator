"""T06 · M4 · P1-01, W14, A09. Recorded observations and a labelled controlled error."""

from copy import deepcopy

import pytest
import z3
from research_navigator import assurance


def observed():
    return {
        "claim_id": "observation",
        "passage_id": "prd-6-128",
        "metric": "session Recall@5",
        "unit": "percentage points",
        "left": "mixed",
        "right": "user-only",
        "population": "assistant",
        "dataset_version": "S-cleaned-98d7416",
        "split": "development",
        "cap": 128,
        "protocol": "RN-BM25-1.0",
        "estimate_id": "run1",
        "op": "=",
        "value": 5,
        "uncertainty": "not reported",
        "qualifier": "development estimate",
        "approved": True,
    }


def test_conflict_preserves_constraints_sources_and_reviewer_correction():
    observation = observed()
    fault = {**observation, "claim_id": "false", "op": "<=", "value": 0}
    sensitivity = {**observation, "claim_id": "64", "cap": 64, "value": -5}
    original = deepcopy(fault)
    result = assurance.solve([observation, fault, sensitivity])
    assert result["status"] == "conflict" and result["blockers"]
    assert len(result["groups"]) == 2
    group = next(g for g in result["groups"] if g["status"] == "conflict")
    assert group["rules"] == [observation, fault]
    fixed = assurance.solve([observation, {**fault, "op": ">"}])
    assert fixed["status"] == "consistent" and not fixed["blockers"]
    assert fault == original and group["rules"][1]["op"] == "<="


@pytest.mark.parametrize(
    "change",
    [
        {"metric": "answer accuracy"},
        {"unit": "percent"},
        {"left": "user-only", "right": "mixed"},
        {"population": "all"},
        {"dataset_version": "other"},
        {"split": "reserved"},
        {"cap": 64},
        {"protocol": "other"},
        {"estimate_id": "other"},
        {"qualifier": "different subgroup"},
    ],
)
def test_different_scopes_never_make_a_false_conflict(change):
    source = observed()
    other = {**source, "claim_id": "other", "value": -5, **change}
    result = assurance.solve([source, other])
    assert result["status"] == "not comparable" and not result["blockers"]
    assert len(result["groups"]) == 2


@pytest.mark.parametrize(
    "change", [{"cap": None}, {"split": "unknown"}, {"approved": False}, {"ambiguous": True}]
)
def test_unapproved_or_ambiguous_input_never_enters_solver(monkeypatch, change):
    monkeypatch.setattr(z3, "Solver", lambda *a, **kw: pytest.fail("unexpected solver call"))
    result = assurance.solve([{**observed(), **change}])
    assert result["status"] == "unknown" and result["blockers"]


@pytest.mark.parametrize(
    "change",
    [
        {"op": "run()"},
        {"code": "return True"},
        {"value": "5"},
        {"approved": 1},
        {"value": float("nan")},
        {"upper": 10},
        {"op": "between", "upper": 4},
    ],
)
def test_malformed_or_executable_fields_are_rejected(change):
    with pytest.raises(ValueError):
        assurance.solve([{**observed(), **change}])


def test_interval_endpoints_and_rounding_allow_compatible_estimates():
    source = observed()
    precision = {**source, "claim_id": "precise", "value": 5.04}
    assert assurance.solve([{**source, "rounding": 1}, precision])["status"] == "consistent"
    interval = {**source, "claim_id": "interval", "op": "between", "upper": 7}
    assert assurance.solve([source, interval])["status"] == "consistent"
    assert assurance.solve([source, {**interval, "lower_closed": False}])["status"] == "conflict"


def test_timeout_is_not_a_proof_of_consistency(monkeypatch):
    monkeypatch.setattr(z3.Solver, "check", lambda self: z3.unknown)
    result = assurance.solve([observed()])
    assert result["status"] == "unknown" and result["blockers"]


def test_h2_review_copy_has_no_automatic_approval():
    examples = assurance.example_rules()
    assert all(not r["approved"] for r in examples)
    result = assurance.solve([{**r, "approved": True} for r in examples])
    assert result["status"] == "conflict"
    assert {g["scope"]["cap"] for g in result["groups"]} == {64, 128}
