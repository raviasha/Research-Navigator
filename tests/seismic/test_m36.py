import pytest
from research_navigator.assurance import catalogue
from research_navigator.workflow import response_review as rr


def test_unlocated_decisions_stay_open():
    notes = {"rival": "A plausible alternative", "control": "Check the denominator"}
    result = rr.validate(
        notes,
        {"S1": "Only on matched samples."},
        {"test": "Compare matched samples."},
        {
            "rival": {
                "choice": "incorporated",
                "field": "test",
                "excerpt": "invented wording",
                "reason": "Claimed",
            },
            "control": {
                "choice": "rejected",
                "source": "S1",
                "excerpt": "invented text",
                "reason": "No support",
            },
        },
    )
    assert rr.pending(result) == list(notes)
    assert set(rr.RULES[:3]) <= {x.id for x in catalogue.applicable("synthesis")}


def test_supported_decisions_and_qualification_restore():
    notes = {"rival": "Consider alternatives", "control": "What scope?"}
    out = {"test": "Compare matched samples.", "uncertainty": "Only at low load."}
    decisions = rr.validate(
        notes,
        {"S1": "Only on matched samples."},
        out,
        {
            "rival": {
                "choice": "incorporated",
                "field": "test",
                "excerpt": "Compare matched samples",
                "reason": "Scoped",
            },
            "control": {
                "choice": "rejected",
                "source": "S1",
                "excerpt": "Only on matched samples",
                "reason": "Already limited",
            },
        },
    )
    assert not rr.pending(decisions)
    merged = rr.merge(
        out, {"test": "Keep fix", "uncertainty": "Unbounded", "other": "no"}, ["uncertainty"]
    )
    assert merged == {"test": "Keep fix", "uncertainty": "Only at low load."}


def test_merge_gets_an_independent_recheck_and_preserves_other_edits():
    seen = []
    original = {"test": "Compare at fixed budget", "uncertainty": "Only on clean data"}

    def ask(task, prompt, data):
        seen.append(task)
        if task == "response_patch":
            return {"test": "Revised matched test", "uncertainty": "Universal"}
        return {
            "decisions": {},
            "losses": ["uncertainty"] if data["candidate"]["uncertainty"] == "Universal" else [],
        }

    selected, trace = rr.refine(
        {"control": "Match"}, {}, original, ask, lambda _: [], fields=["test", "uncertainty"]
    )
    assert trace["selection"] == "merge"
    assert selected == {"test": "Revised matched test", "uncertainty": "Only on clean data"}
    assert seen == ["response_verify", "response_patch", "response_verify", "response_verify"]


def test_human_disposition_cannot_clear_missing_evidence_or_stale_review():
    draft = {"hypotheses": ["A"]}
    from research_navigator.models.gateway import digest

    record = {"version": digest(draft), "rows": {"rival": {"choice": "unresolved"}}, "losses": []}
    for wrong in ({}, {"rival": "incorporated"}, {"rival": "rejected"}):
        with pytest.raises(ValueError):
            rr.confirm(record, draft, wrong)
    with pytest.raises(ValueError):
        rr.confirm(record, {}, {"rival": "unresolved"})
    assert rr.confirm(record, draft, {"rival": "unresolved"})["pending"] == ["rival"]


def test_identical_fields_cannot_lose_qualifications():
    answer = {"test": "Only at fixed budget", "uncertainty": "Noise"}
    record = rr.verify(
        {},
        {},
        answer,
        {**answer, "uncertainty": "Bias"},
        lambda *_: {"decisions": {}, "losses": ["test", "uncertainty"]},
    )
    assert record["losses"] == ["uncertainty"]
    assert record["unchanged_flags"] == ["test"]


def test_live_team_fresh_verification_and_human_hold():
    from types import SimpleNamespace

    from research_navigator.models.gateway import digest
    from research_navigator.workflow import project, rounds, scheduler

    s = project.initial("demo", "Review", True)
    rounds.apply(s, "Alex", "review_start", {"team_route": "specialist", "track_criticisms": True})
    s.update(mode="live", active={"team": None}, running=False)
    passage = s["sources"][0]["passages"][0]
    data = {
        "claims": [],
        "text": "A research limitation.",
        "retrieval": [passage],
        "hypotheses": ["A increases recall."],
    }
    version = digest(data)
    s["results"]["synthesis"] = data
    review = {
        "question": "What might confound the estimate?",
        "answer": "Age",
        "correction": "Match on age.",
    }
    seen = []

    def ask(route, task, system, payload, private, receipts):
        assert route == "local" and private
        seen.append(task)
        if task == "stage_review":
            return {
                **review,
                "target": payload["targets"][0]["id"],
                "span": payload["spans"][0]["id"],
            }
        if task == "team_evaluate":
            return {
                "verdict": "revise",
                "reason": "Needs matching",
                "action": "Revise",
                "evidence": [passage["id"]],
            }
        assert task == "response_verify"
        return {"decisions": {}, "losses": []}

    tip = scheduler.stage_review(
        s, "synthesis", data, SimpleNamespace(gateway=SimpleNamespace(ask=ask)), [], lambda: None
    )
    assert seen == ["stage_review", "team_evaluate", "response_verify"]
    s["suggestions"]["synthesis"] = tip
    p = {
        "choice": "accept",
        "id": "synthesis",
        "version": version,
        "reason": "Keep the limitations explicit",
        "reviewed_team": True,
        "passage_id": passage["id"],
    }
    with pytest.raises(ValueError, match="every criticism"):
        rounds.apply(s, "Sam", "review_round", p)
    p["responses"] = {k: "unresolved" for k in tip["responses"]["rows"]}
    rounds.apply(s, "Sam", "review_round", p)
    assert s["rounds"][-1]["responses"]["pending"] == ["stage", "evaluator"]
    assert not s["approvals"]


def test_fresh_rubric_and_published_score_reconciliation():
    import json
    from statistics import mean

    from research_navigator.evaluation.hypothesis_trial import protocol

    folder = catalogue.ROOT / "apps/web/src"
    new = json.loads((folder / "m36.json").read_text())
    old = json.loads((folder / "m35.json").read_text())
    assert protocol(False, True)[0][:5] == protocol(False)[0]
    assert new["weights"] == old["weights"] and new["model"] == old["model"]
    urls = {url for t in new["topics"] for url in t["urls"]}
    assert len(urls) == 20 and not urls.intersection(
        url for t in old["topics"] for url in t["urls"]
    )
    for arm in "ABC":
        assert new["scores"][arm] == mean(t["scores"][arm] for t in new["topics"])
    assert new["calls"] - new["first"]["calls"] == 2 * sum(
        bool(t["changed"]) for t in new["topics"]
    )
    assert new["cost"] < 0.60 and not any(new["failed"].values())
