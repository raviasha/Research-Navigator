"""T33. A missing finding requires a recorded human decision."""

import pytest
from research_navigator.workflow import team


def test_chair_addresses_are_bound():
    trace = {
        "reports": [
            {"passage_id": "b", "quote": "Rate 15%."},
            {"passage_id": "a", "quote": "First."},
        ]
    }
    rows = team.addresses(
        trace, [{"id": "a", "text": "First."}, {"id": "b", "text": "Other. Rate 15%."}]
    )
    assert [x["span"] for x in rows] == ["s2", "s0"]
    with pytest.raises(ValueError):
        team.addresses(trace, [{"id": "a", "text": "First."}])


def scenario():
    from research_navigator.workflow import project, rounds

    s = project.initial("demo", "Test", True)
    rounds.apply(s, "Alex", "review_start", {})
    s["mode"] = "live"
    pid = s["sources"][0]["passages"][0]["id"]
    s["results"]["gateB"] = {
        "matrix": [{"rows": [{"passage_id": pid, "claim": "Reported accuracy was 80%."}]}]
    }
    s["results"]["synthesis"] = {
        "claims": [
            {"id": "c", "passage_id": pid, "text": "Accuracy rose.", "quote": "Accuracy was 80%."}
        ],
        "gaps": ["How large?"],
        "gap_evidence": [{"support": [pid], "against": []}],
    }
    return s, pid


def test_review_cannot_silently_lose_evidence():
    from research_navigator.models.gateway import digest
    from research_navigator.workflow import completeness as comp
    from research_navigator.workflow import rounds

    s, pid = scenario()
    k = "synthesis"
    p = {
        "id": k,
        "version": digest(s["results"][k]),
        "passage_id": pid,
        "choice": "accept",
        "reason": "Checked",
    }
    with pytest.raises(ValueError, match="finding"):
        rounds.apply(s, "Sam", "review_round", p)
    row = comp.inventory(s, k)[0]
    assert not row["included"] and row["missing"] == ["80%"]
    for value in [
        {"choice": "included"},
        {"choice": "excluded", "reason": " "},
        {"choice": "unknown"},
    ]:
        with pytest.raises(ValueError):
            rounds.apply(s, "Sam", "review_round", dict(p, coverage={row["id"]: value}))
    assert not s["rounds"]
    p["coverage"] = {row["id"]: {"choice": "unresolved", "reason": "Missing controls"}}
    assert rounds.apply(s, "Sam", "review_round", p)
    assert comp.signed(s, k, {})["decisions"] == p["coverage"]
    s["results"][k]["claims"][0]["text"] = "Accuracy was 80%."
    with pytest.raises(ValueError):
        comp.signed(s, k, {})
    assert comp.inventory(s, k)[0]["included"]


def test_noniterative_needs_bound_dispositions_and_no_gap_reason():
    from research_navigator.workflow import completeness as comp

    s, _ = scenario()
    s["iterative"] = False
    k = "synthesis"
    s["results"][k].update(gaps=[], gap_evidence=[])
    rows = comp.inventory(s, k)
    assert len(rows) == 2
    choices = {r["id"]: {"choice": "excluded", "reason": "Comparison unavailable"} for r in rows}
    assert comp.signed(s, k, choices)["decisions"] == choices
    with pytest.raises(ValueError):
        comp.signed(s, k, dict(choices, extra={}))
    s["results"]["gateB"]["matrix"][0]["rows"][0]["claim"] = "Changed"
    with pytest.raises(ValueError):
        comp.signed(s, k, choices)


def test_qualifiers_and_counts_cannot_disappear():
    from research_navigator.workflow import completeness as comp

    s, _pid = scenario()
    s["results"]["gateB"]["matrix"][0]["rows"][0]["claim"] = (
        "Approximately valid across four real datasets under bounded shift."
    )
    r = comp.inventory(s, "synthesis")[0]
    assert not r["included"] and {"approximately", "4", "bounded"} <= set(r["missing"])
    s["results"]["synthesis"]["claims"][0]["text"] = (
        "Approximately valid across 4 real datasets under bounded shift."
    )
    assert comp.inventory(s, "synthesis")[0]["included"]


def test_report_stays_after_edit_and_requires_a_matching_quote():
    from research_navigator.models.gateway import digest
    from research_navigator.workflow import completeness as comp

    s, pid = scenario()
    s["attempts"] = [
        {
            "node": "synthesis",
            "basis": digest(s["results"]["gateB"]),
            "status": "complete",
            "team": {
                "reports": [
                    {
                        "passage_id": pid,
                        "point": "Other result",
                        "quote": "A different quote.",
                        "limit": "Uncertain",
                    }
                ]
            },
        }
    ]
    row = next(x for x in comp.inventory(s, "synthesis") if x["label"] == "Research finding")
    assert not row["included"]
