"""S02, S04, S06, S07 • Evidence and revision comparisons."""

import pytest
from research_navigator.workflow import quality, rounds


def test_select_only_actual_target_and_source():
    passages = [{"id": "p1", "text": "A beat B. C was absent."}]
    draft = {"claims": [{"id": "c1", "text": "A beat C.", "passage_id": "p1"}]}

    def ask(task, system, payload):
        return {
            "target": "t0",
            "span": "s1",
            "question": "Did the study test C?",
            "answer": "C was absent.",
            "correction": "Remove the comparison with C.",
        }

    tip = rounds.critique("synthesis", "A?", draft, passages, ask)
    assert tip["quote"] == "C was absent." and tip["original"] == "A beat C."
    with pytest.raises(ValueError):
        rounds.critique("synthesis", "A?", draft, passages, lambda *a: {**ask(*a), "span": "s9"})


def test_no_reward_for_deleting_an_unsupported_gap():
    d = {"gaps": ["Unknown?"], "limitations": ["Only one dataset"]}
    result = quality.compare("synthesis", d, {"gaps": []})
    assert result["lost"] and result["verdict"] != "stronger coverage"


def test_missing_anchor_restored():
    d = {"gaps": ["Unknown?"]}
    improved = {
        **d,
        "gap_evidence": [{"support": ["p1"], "scope": "two studies", "missing": "control"}],
    }
    assert quality.compare("synthesis", d, improved)["verdict"] == "stronger coverage"
    assert quality.compare("synthesis", improved, d)["lost"]


def test_revised_live_versions_require_assessment():
    from research_navigator.models.gateway import digest
    from research_navigator.workflow import project
    from research_navigator.workflow.graph import invalidate

    s = project.initial("demo", "Example", True)
    project.apply(s, "Alex", "review_start", {}, None, True)
    s["mode"] = "live"
    s["results"]["ingest"] = {"extraction": {"evidence": [{"construct": "A", "metric": "Time"}]}}
    invalidate(s, ["ingest"])
    d = {"extraction": {"evidence": [{"construct": "B", "metric": "Time"}]}}
    s["results"]["ingest"] = d
    quality.record(s, "ingest", d)
    p = {
        "id": "ingest",
        "version": digest(d),
        "reason": "Recheck B",
        "passage_id": s["sources"][0]["passages"][0]["id"],
        "choice": "accept",
    }
    with pytest.raises(ValueError, match="assessment"):
        rounds.apply(s, "Sam", "review_round", p)
    rounds.apply(s, "Sam", "review_round", {**p, "assessment": "mixed", "reviewed_losses": True})
    assert s["rounds"][-1]["assessment"] == "mixed"
    assert s["comparisons"][-1]["lost"] == ["extracted constructs"]


def test_hosted_style_does_not_offer_nonexistent_patches():
    from research_navigator.models.format import output

    schema = output(
        "style", {"draft": {"claims": [{"id": "c", "text": "Effects were mixed."}]}}, hosted=True
    )
    issue = schema["properties"]["findings"]["items"]["properties"]
    assert issue["repair"] == {"type": "null"}


def test_lost_evidence_requires_specific_acknowledgement():
    from research_navigator.models.gateway import digest
    from research_navigator.workflow import project
    from research_navigator.workflow.graph import invalidate

    s = project.initial("demo", "Example", True)
    project.apply(s, "Alex", "review_start", {}, None, True)
    s["results"]["ingest"] = {"extraction": {"evidence": [{"construct": "A", "metric": "Time"}]}}
    invalidate(s, ["ingest"])
    d = {"extraction": {"evidence": []}}
    s["results"]["ingest"] = d
    quality.record(s, "ingest", d)
    p = {
        "id": "ingest",
        "version": digest(d),
        "reason": "Retire the erroneous measure",
        "passage_id": s["sources"][0]["passages"][0]["id"],
        "choice": "accept",
        "assessment": "mixed",
    }
    with pytest.raises(ValueError, match="removed"):
        rounds.apply(s, "Sam", "review_round", p)
    rounds.apply(s, "Sam", "review_round", {**p, "reviewed_losses": True})
    assert s["rounds"][-1]["reviewed_losses"]
