"""T30 selective revisions and isolated style review."""

import pytest
from research_navigator.assurance import style_review
from research_navigator.workflow import quality


def test_selective_retains_without_gain():
    d = {"gaps": ["Unresolved"], "limitations": ["Small sample"]}
    assert quality.select("synthesis", d, d)["choice"] == "retain"
    assert quality.select("synthesis", d, {"claims": []})["choice"] == "retain"
    assert (
        quality.select("synthesis", d, {**d, "gap_evidence": [{"support": ["p"]}]})["choice"]
        == "propose"
    )


def test_style_scoped_and_grounded():
    draft = {
        "claims": [
            {
                "id": "a",
                "text": "Not significant, but the estimate was positive. A comparison is missing.",
            }
        ]
    }
    assert not style_review.options(draft)
    with pytest.raises(ValueError):
        style_review.convert({"selections": ["s0"]}, draft, {"p": {}})
    draft["claims"][0]["text"] += " [Copy link]"
    assert (
        style_review.convert({"selections": ["s0"]}, draft, {"p": {}})["findings"][0]["repair"][
            "before"
        ]
        == "[Copy link]"
    )


def test_retention_is_guarded_and_reopens_review():
    from copy import deepcopy

    from research_navigator.models.gateway import digest
    from research_navigator.workflow import project, rounds
    from research_navigator.workflow.graph import invalidate

    s = project.initial("demo", "Test", True)
    project.apply(s, "Alex", "review_start", {}, None, True)
    s["results"]["ingest"] = {"extraction": {"evidence": [{"construct": "A", "metric": "Time"}]}}
    original = deepcopy(s)

    class Store:
        def load(self, pid, actor, rev):
            assert pid == "demo" and rev == 0
            return original

    invalidate(s, ["ingest"])
    s["revision"] = 1
    d = {"extraction": {"evidence": []}}
    s["results"]["ingest"] = d
    quality.record(s, "ingest", d)
    assert s["comparisons"][-1]["selection"]["choice"] == "retain"
    p = {
        "id": "ingest",
        "version": digest(d),
        "choice": "retain",
        "passage_id": s["sources"][0]["passages"][0]["id"],
        "reason": "Preserve construct A.",
    }
    with pytest.raises(PermissionError):
        rounds.apply(s, "Alex", "review_round", p, Store())
    with pytest.raises(ValueError, match="context"):
        rounds.apply(dict(s, question="Changed"), "Sam", "review_round", p, Store())
    rounds.apply(s, "Sam", "review_round", p, Store())
    assert s["results"] == original["results"] and "ingest" in rounds.pending(s)
    assert s["rounds"][-1]["choice"] == "retain" and not s["approvals"]
    with pytest.raises(ValueError, match="latest"):
        rounds.apply(s, "Sam", "review_round", p, Store())
