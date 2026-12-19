"""M6 · R01–R03, R07 · T09, T11."""

import pytest
from research_navigator.decisions import apply, initial
from research_navigator.decisions.ranking import timing, weights


def grade(d, candidate="H1", criterion="unresolved", rating=1, factor=0.5, **extra):
    return apply(
        d,
        "grade",
        {
            "candidate": candidate,
            "criterion": criterion,
            "rating": rating,
            "factor": factor,
            "evidence": "Wu, Table 4",
            "reason": "Scope is uncertain.",
        }
        | extra,
        "Sam",
    )


def test_original_and_revised_policy():
    data = initial()
    current = data["bundle"]
    assert [c["score"] for c in current["ranking"]] == [53.75, 50, 41.25]
    assert all(c["status"] == "provisional" for c in current["ranking"])
    assert current["ranking"][2]["terms"]["novelty"]["points"] == 0
    assert current["ranking"][0]["sensitivity"]
    assert current["roadmap"][0]["id"] == "H2"
    revised = grade(data)
    assert revised["history"][-1] == current and current["ranking"][0]["score"] == 53.75
    assert [c["rank"] for c in revised["bundle"]["ranking"]] == [1, 1, 3]
    assert (
        grade(data, criterion="benchmark", rating=0, factor=1)["bundle"]["ranking"][2]["status"]
        == "hold"
    )
    for invalid in [
        {"evidence": " "},
        {"reason": ""},
        {"rating": 3},
        {"rating": None},
        {"rating": 1, "factor": 0},
        {"factor": True},
        {"candidate": "H2", "criterion": "feasibility"},
    ]:
        with pytest.raises(ValueError):
            grade(data, **invalid)


def test_weights_and_unrounded_tie():
    d = grade(initial())
    rubric = d["bundle"]["rubric"] | {"novelty": 24.999, "significance": 20.001}
    changed = apply(d, "rubric", {"rubric": rubric, "reason": "Faculty calibration."}, "Sam")
    assert changed["bundle"]["ranking"][0]["score"] == 50.00075
    assert changed["bundle"]["ranking"][1]["rank"] == 1
    for invalid in [{"benchmark": True}, {"benchmark": 12}, {"unknown": 0}, {"novelty": -1}]:
        with pytest.raises(ValueError):
            weights(rubric | invalid)


@pytest.mark.parametrize(
    "low,high,budget,rating",
    [
        (1, 8000, 10000, 2),
        (8000, 8001, 10000, None),
        (8001, 10000, 10000, 1),
        (9999, 10001, 10000, None),
        (10001, 10020, 10000, None),
        (1, 10, 10, None),
        (None, None, 10000, None),
        (1, float("nan"), 10000, None),
        (1, 0, 10000, None),
    ],
)
def test_timing_uses_only_projection(low, high, budget, rating):
    for delta in (-5, 0, 5):
        term = timing({"low": low, "high": high, "delta": delta}, budget)
        assert term["rating"] == rating
        assert term["factor"] == (0.5 if rating else 0)


def test_bind_current_synthesis_no_grade_carryover_or_h2_pilot():
    source = {
        "id": "C1",
        "source_id": "S1",
        "locator": "Table 1",
        "passage_id": "P1",
        "text": "Finding.",
    }
    p = {
        "candidate": "H2",
        "index": 0,
        "claim": "C1",
        "reason": "Use this source.",
        "draft": {"claims": [source], "hypotheses": ["Changing A improves B over C."]},
        "title": "New comparison",
        "population": "Scope",
        "outcome": "Measure",
        "contrary": "Transfer uncertain.",
        "question": "How large?",
        "assumption": "Same sample",
        "next": "Compare against C.",
        "yes": "Retest",
        "no": "Stop",
    }
    data = apply(initial(), "bind", p, "Sam")
    item = data["bundle"]["ranking"][-1]
    assert item["hypothesis"] == p["draft"]["hypotheses"][0] and item["score"] == 0
    assert item["anchor"] == "S1 · Table 1 · P1" and item["custom"]
    with pytest.raises(ValueError):
        apply(initial(), "bind", {**p, "claim": "X"}, "Sam")
    d = apply(data, "review", {"reason": "Verified against Table 1."}, "Sam")
    with pytest.raises(ValueError):
        apply(d, "propose", {"cap": 128, "budget_ms": 10000}, "Sam")


def test_grounding_requires_every_link_and_invalidation():
    from research_navigator import decisions

    data = initial()
    for item, phrase in zip(
        ("H1", "H2", "H3"),
        ("Temporal 63.9%, 65.4%, 62.4%", "Omitted assistant replies", "BM25 facts 63.4% and 68.3%"),
        strict=True,
    ):
        source = {
            "id": "C" + item,
            "source_id": "S",
            "locator": "Table 1",
            "passage_id": "P" + item,
            "text": phrase,
        }
        p = {
            "candidate": item,
            "claim": "C" + item,
            "reason": "Checked this source.",
            "draft": {"claims": [source]},
        }
        assert not decisions.grounded(data)
        data = apply(data, "link", p, "Sam")
    assert decisions.grounded(data)
    assert not decisions.grounded(decisions.invalidate(data))
