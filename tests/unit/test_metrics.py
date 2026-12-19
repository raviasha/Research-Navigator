"""M7 · E01, E03–E06, P1-06 · T12–T14. Arithmetic and controlled examples only."""

import json
from collections import Counter
from pathlib import Path

import pytest
from research_navigator.evaluation.metrics import challenge, pair, quality

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "benchmark"


def load(path):
    return json.loads((FIXTURES / path).read_text())


def test_split_and_blind_controls():
    rows = load("split.json")
    assert Counter(r["split"] for r in rows) == {"development": 2, "heldout": 4}
    reference = load("answer-key/reference.json")
    assert set(reference) == {r["id"] for r in rows}
    assert len({r["task"] for r in rows}) == 6
    assert all(len(items) == 2 for items in reference.values())
    cases = load("challenges.json")
    expected = load("answer-key/labels.json")
    assert {r["id"] for r in cases} == set(expected)
    assert Counter((r or {}).get("category") for r in expected.values()) == {
        "fabricated": 2,
        "category": 2,
        "unsupported": 2,
        "style": 2,
        "disconnected": 2,
        "circular": 2,
        None: 6,
    }
    assert len({r["text"] for r in cases}) == 18
    for case in cases:
        assert set(case) == {"id", "text", "passages", "claims", "references"}
        label = expected[case["id"]]
        if label:
            assert label["target"] in {c["id"] for c in case["claims"]}


def test_quality_distinguishes_undefined_and_missing():
    label = {
        "fabricated": 0,
        "references": 0,
        "unsupported": 1,
        "claims": 2,
        "category": 0,
        "inferences": 1,
        "disconnected": 0,
        "links": 1,
        "style": 2,
        "coverage": 1,
    }
    q = quality(label, 250)
    assert q["style"] == {"numerator": 2, "denominator": 0.25, "rate": 8}
    assert q["fabricated"]["rate"] is None
    assert q["unsupported"]["rate"] == 0.5
    assert q["category"]["rate"] == 0
    for q in [quality(None, 0), quality(None, 15, failed=True)]:
        assert q["coverage"] == {"numerator": 0, "denominator": 2, "rate": 0}
        assert q["unsupported"]["numerator"] is None
    for invalid in [{"coverage": 3}, {"references": True}, {"style": -1}, {"claims": 0}]:
        with pytest.raises(ValueError):
            quality(label | invalid, 250)


def test_individual_impact_requires_verified_corrections():
    row = pair(["a", "b", "c"], ["c", "d"], 1, 2, verified=["a", "b"])
    assert (row["before"], row["corrections"], row["unresolved"], row["new"]) == (3, 2, 1, 1)
    assert (row["after"], row["net"], row["coverage_change"]) == (2, 1, 1)
    assert pair(["a"], ["a", "b"], 1, 1)["net"] == -1
    assert pair(["a"], [], 2, 1, verified=["a"])["net"] == 0
    assert pair(["a"], [], 1, 1)["corrections"] == 0
    for flags in [{"failed": True}, {"changed": False}]:
        row = pair(["a"], [], 1, 2, verified=["a"], **flags)
        assert row["evaluable"] and (row["after"], row["net"], row["coverage_change"]) == (1, 0, 0)
    row = pair(None, None, 0, 0, failed=True)
    assert not row["evaluable"] and row["before"] is row["after"] is row["net"] is None
    with pytest.raises(ValueError):
        pair(["a", "a"], [], 1, 1)


def test_detection_needs_matching_target_and_type():
    one = {"target": "C1", "category": "style"}
    expected = {"one": one, "two": one, "clean": None}
    findings = {"one": [one, one], "two": [{**one, "target": "C2"}], "clean": [one]}
    result = challenge(expected, findings)
    assert (result["tp"], result["fp"], result["fn"], result["clean_false_alarms"]) == (1, 2, 1, 1)
    assert result["precision"] == 1 / 3 and result["recall"] == 0.5
    assert challenge(expected, {})["precision"] is None
    assert challenge(expected, {})["fn"] == 2
    with pytest.raises(ValueError):
        challenge(expected, {"extra": []})


def test_replacing_one_reference_item_with_another_is_still_a_loss():
    result = pair(["a"], [], 1, 1, verified=["a"], before_items=[1], after_items=[2])
    assert result["coverage_change"] == 0
    assert result["lost_items"] == [1] and result["gained_items"] == [2]
    assert result["net"] == 0 and result["unresolved"] == 1
    assert pair(["a"], [], 1, 1, verified=["a"], before_items=[1], after_items=[1])["net"] == 1
    with pytest.raises(ValueError):
        pair([], [], 1, 2, before_items=[1], after_items=[1, 1])


def test_unassessed_clean_controls_do_not_imply_zero_false_alarm_rate():
    fault = {"target": "C1", "category": "unsupported"}
    truth = {"a": None, "b": None, "c": fault}
    missing = challenge(truth, {})
    assert missing["clean_controls"] == 2
    assert missing["assessed_clean"] == 0 and missing["clean_alarm_rate"] is None
    assert missing["fn"] == 1
    partial = challenge(truth, {"a": [fault], "b": [], "c": []}, incomplete={"b", "c"})
    assert partial["assessed"] == 1 and partial["clean_alarm_rate"] == 1
    assert partial["assessed_clean"] == 1 and partial["clean_false_alarms"] == 1
    assert partial["planned"] == 3 and partial["fn"] == 1
