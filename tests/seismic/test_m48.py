"""T59 · Decisions recorded without impersonating gate approval."""

import pytest
from research_navigator.assurance import catalogue as lib
from research_navigator.models.gateway import digest
from research_navigator.workflow import project
from research_navigator.workflow import response_review as rr


def recorded(draft, context):
    state = project.initial("offline", "Test", True)
    rows = lib.run(state, "synthesis", "synthesis", draft, [], context=context)
    assert not state["approvals"]
    return {int(r["id"][-3:]): r["result"] for r in rows}


@pytest.mark.parametrize("n", range(33, 38))
def test_unused_review_is_not_failure(n):
    assert recorded({}, {})[n] == "not applicable"


def test_roles():
    from collections import Counter

    rows = lib.snapshot()["rules"]
    assert Counter(r["role"] for r in rows) == {
        "Guard": 11,
        "Review": 27,
        "Choice": 7,
        "Study": 16,
        "Retire": 3,
    }
    assert len({r["group"] for r in rows}) == 6
    assert {r["id"] for r in rows if r["role"] == "Retire"} == {"RA-022", "RA-051", "RA-059"}
    assert all(r["role"] == "Guard" for r in rows if r["severity"] == "mandatory")


def example():
    draft = {
        "hypotheses": ["A change in recall"],
        "retrieval": [{"id": "s", "text": "The published baseline", "matched_queries": ["q"]}],
    }
    rows = rr.validate(
        dict.fromkeys("abcd", "Why?"),
        {"s": "The published baseline"},
        rr.inventory(draft),
        {
            "a": {
                "choice": "incorporated",
                "field": "hypotheses0",
                "excerpt": "change in recall",
                "reason": "new",
            },
            "b": {
                "choice": "rejected",
                "source": "s",
                "excerpt": "published baseline",
                "reason": "see paper",
            },
        },
    )
    for k, action in zip(rows, ["revise", "defend", "literature", "human"], strict=True):
        rows[k].update(action=action, request="Compare with controls")
    return draft, {
        "_adaptive_queries": ["q"],
        "_response_review": {
            "version": digest(draft),
            "rows": rows,
            "pending": ["c", "d"],
            "patch": {
                "baseline": {"hypotheses0": "Old"},
                "decisions": {k: {"action": v["action"]} for k, v in rows.items()},
            },
        },
    }


def test_review_evidence_and_pending():
    d, c = example()
    r = recorded(d, c)
    assert [r[n] for n in range(33, 38)] == ["pass"] * 5
    assert r[26] != "pass"
    c["_response_review"]["rows"]["b"]["excerpt"] = "invented evidence"
    c["_response_review"]["rows"]["c"]["request"] = " "
    c["_response_review"]["pending"] = []
    c["_adaptive_queries"].append("unmatched")
    r = recorded(d, c)
    assert [r[n] for n in range(33, 38)] == ["pass", "fail", "fail", "fail", "unknown"]
    d["hypotheses"] = ["different"]
    assert recorded(d, c)[33] == "unknown"


def test_unavailable_is_distinct():
    r = recorded({}, {"_actions_requested": True, "_adaptive_queries": ["nohit"]})
    assert all(r[n] == "unknown" for n in range(33, 38))


def test_retired_policies_only_in_historical_records():
    retired = {"RA-022", "RA-051", "RA-059"}
    for rule in lib.RULES:
        if rule.id in retired:
            assert rule.status == "retired"
            assert all(rule not in lib.applicable(k) for k in rule.stages)
    assert retired <= {r["id"] for r in lib.snapshot()["rules"]}


def test_no_fallback_for_current_recorders():
    for rule in lib.RULES:
        if rule.severity == "experimental":
            continue
        for stage in rule.stages:
            rows = lib.run(project.initial("offline", "Test", True), stage, "fixture", {}, [])
            assert all(x["reason"] != "No reporting adapter available" for x in rows)


def test_one_record_per_objection_and_no_stale_credit():
    d, c = example()
    s = project.initial("x", "test", True)
    lib.run(s, "synthesis", "synthesis", d, [], context=c)
    event = s["assurance_events"][0]
    assert [x["id"] for x in event["issues"]] == list("abcd")
    assert event["issues"][1]["target"] == "s"
    assert event["issues"][2]["pending"]
    assert recorded(d, c)[26] == "unknown"
    d["hypotheses"] = ["New version"]
    assert all(recorded(d, c)[n] == "unknown" for n in (26, 27, 28, 33, 34, 35, 36))
    assert recorded({"_response_review": {"pending": []}}, {})[26] == "unknown"


def test_invalid_action_does_not_disappear():
    d, c = example()
    del c["_response_review"]["rows"]["a"]["action"]
    assert recorded(d, c)[33] == "unknown"


def test_no_credit_for_missing_audit_hash():
    s = project.initial("x", "test", True)
    from research_navigator.workflow.scheduler import _audit_candidate

    s["question"] = "Can this be signed?"
    s["results"].update(gateB={}, synthesis={"claims": []})
    key = digest(_audit_candidate(s, s["results"]["synthesis"]))
    s["results"]["audit"] = {
        "complete": True,
        "candidate_hash": key,
        "blockers": [],
        "audits": [
            {"complete": True, "candidate_hash": key, "auditor": role}
            for role in ("style", "topology", "coherence")
        ],
    }
    with pytest.raises(ValueError):
        lib.gate_ready(s, "gateC")


def test_versioned_stage_review_with_real_binding():
    d, c = example()
    old = c["_response_review"]

    def verify(task, prompt, data):
        assert task == "response_verify"
        return {
            "decisions": {
                "a": {
                    "choice": "incorporated",
                    "field": "hypotheses0",
                    "excerpt": "change in recall",
                    "reason": "Revised endpoint",
                },
                "b": {
                    "choice": "rejected",
                    "source": "s",
                    "excerpt": "published baseline",
                    "reason": "Contrary evidence",
                },
            },
            "losses": [],
        }

    for item in old["patch"]["decisions"].values():
        item["request"] = "Check controls"
    tip = {
        "question": "How?",
        "answer": "Check",
        "correction": "Revisit",
        "evaluation": {"verdict": "ready"},
    }
    prior = {
        "question": "Earlier",
        "prior_question": {
            "responses": {
                "pending": list("abcd"),
                "rows": {k: {"criticism": "Question " + k} for k in "abcd"},
            }
        },
    }
    old["patch"]["decisions"] = {
        "carry" + digest("Question " + k)[:12]: v for k, v in old["patch"]["decisions"].items()
    }

    def bound(task, prompt, data):
        result = verify(task, prompt, data)
        result["decisions"] = {
            "carry" + digest("Question " + k)[:12]: v for k, v in result["decisions"].items()
        }
        return result

    report = rr.assess_section(
        d, d["retrieval"], tip, {"response_patch": old["patch"]}, prior, bound
    )
    r = recorded(d, {"_response_review": report, "_adaptive_queries": ["q"]})
    assert [r[n] for n in range(33, 38)] == ["pass"] * 5
    assert report["pending"] and r[26] == "unknown"


def test_partial_adaptive_search_keeps_uncovered_question_open():
    d, c = example()
    c["_adaptive_queries"] = ["q", "other"]
    assert recorded(d, c)[37] == "unknown"
    d["retrieval"][0]["matched_queries"].append("other")
    assert recorded(d, c)[37] == "pass"


def test_current_revisions_cannot_reuse_an_existing_phrase():
    d, c = example()
    c["_response_review"]["patch"]["baseline"]["hypotheses0"] = "Old change in recall"
    assert recorded(d, c)[33] == "fail"
