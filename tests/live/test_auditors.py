"""M5 · T07 P1-04. Audit performance on development copies only."""

import json
import os
from pathlib import Path
from uuid import uuid4

import pytest


@pytest.mark.parametrize("route", ["local", "specialist"])
@pytest.mark.parametrize("marked", [True, False], ids=["marked", "clean"])
def test_live_judges_on_marked_excerpt(marked, route):
    flag = "RN_LIVE_LOCAL" if route == "local" else "RN_TEST_PUBLIC_AUDIT"
    if os.getenv(flag) != "1":
        pytest.skip("Opt in with " + flag)
    # The public development copy is fixed here. Never load a private project.
    from research_navigator import assurance, evidence
    from research_navigator.models.gateway import Gateway

    study = evidence.ingest(
        "review.txt", b"At 128 words, session Recall@5 increased by 5 percentage points.", {}
    )
    study["resolution"] = "Controlled excerpt from the recorded H2 outcome"
    passage = study["passages"][0]
    # Keep short aliases on this isolated test copy, with matching reference paths.
    passage.update(id="P1", claim_id="C1")
    sources = [study]
    graph = evidence.generate("graph", sources, "session Recall", {}, None)
    if marked:
        graph["edges"] = [e for e in graph["edges"] if e["type"] != "supports"]
    claim = {
        "id": "C1",
        "text": "Answer accuracy [Copy link] increased by 5 percentage points."
        if marked
        else passage["text"],
        "quote": passage["text"],
        "passage_id": "P1",
        "source_id": study["id"],
        "locator": passage["locator"],
    }
    draft = {"claims": [claim], "text": claim["text"], "abstained": False}
    home = Path(".local")
    gateway = Gateway(home)
    receipts = []
    answers = {}
    run_id = uuid4().hex
    outputs = home / "assurance-rerun"
    outputs.mkdir(parents=True, exist_ok=True)

    def ask(task, system, payload):
        answer = gateway.ask(route, task, system, payload, route == "local", receipts)
        answers[task] = {"call": receipts[-1]["id"], "answer": answer}
        return answer

    audit = assurance.audit(draft, sources, graph, ask, local=route == "local")
    evidence_path = outputs / (run_id + ".json")
    with evidence_path.open("x") as f:
        json.dump(
            {
                "run_id": run_id,
                "origin": "Controlled development case, live " + route + " calls",
                "case": "marked" if marked else "clean",
                "audit": audit,
                "receipts": receipts,
                "responses": answers,
            },
            f,
            indent=2,
        )
    print(evidence_path)
    assert len(receipts) == len({r["id"] for r in receipts}) == 3
    assert all(r["status"] == "complete" and r["live"] for r in receipts)
    assert len({r["input_hash"] for r in receipts}) == 1
    assert len({r["prompt_hash"] for r in receipts}) == 3
    assert audit["complete"], audit["blockers"]
    # Only individual model records count. Deterministic checks cannot repair a missed judgement.
    judges = {record["auditor"]: record for record in audit["audits"]}
    if not marked:
        assert [judges[role]["verdict"] for role in ("coherence", "style", "topology")] == [
            "supported",
            "pass",
            "pass",
        ]
        assert not audit["findings"]
        return

    assert judges["coherence"]["verdict"] == "category mismatch"
    assert judges["style"]["verdict"] == judges["topology"]["verdict"] == "flag"
    assert all(
        any(f["origin"] == "model" and f["claim_id"] == "C1" for f in judge["findings"])
        for judge in judges.values()
    )
    assert any(
        f["repair"]
        and f["repair"]["before"].strip() == "[Copy link]"
        and not f["repair"]["after"].strip()
        for f in judges["style"]["findings"]
    )
    assert any(f["category"] == "disconnected" for f in judges["topology"]["findings"])


@pytest.mark.skipif(
    os.getenv("RN_TEST_PUBLIC_THEORY") != "1", reason="Opt in to public theory and retry checks"
)
def test_live_theory_and_recheck_after_one_controlled_failure():
    """PRD 5.1. Three real calls per version. Break one returned object only in the test copy."""
    from research_navigator import assurance, evidence
    from research_navigator.models.gateway import Gateway

    study = evidence.ingest("theory.txt", b"Written procedures were automated.", {})
    study["resolution"] = "Controlled public theory example from the development brief"
    passage = study["passages"][0]
    passage.update(id="P1", claim_id="C1")
    graph = evidence.generate("graph", [study], "written procedures", {}, None)
    service = Gateway(Path(".local"))
    folder = Path(".local/assurance-rerun", uuid4().hex)
    folder.mkdir(parents=True)
    print(folder)

    def evaluate(stage, text, fault=False):
        claim = {
            "id": "C1",
            "text": text,
            "quote": passage["text"],
            "passage_id": "P1",
            "source_id": study["id"],
            "locator": passage["locator"],
        }
        draft = {"claims": [claim], "text": text, "abstained": False}
        calls, answers = [], {}

        def ask(task, system, payload):
            answer = service.ask("specialist", task, system, payload, False, calls)
            answers[task] = answer
            if fault and task == "style":
                return {}
            return answer

        result = assurance.audit(draft, [study], graph, ask)
        record = {
            "stage": stage,
            "origin": "Live public development copy. Fixture graph. No human disposition.",
            "forced_malformed_style_copy": fault,
            "receipts": calls,
            "responses": answers,
            "draft": draft,
            "audit": result,
        }
        (folder / f"{stage}.json").write_text(json.dumps(record, indent=2))
        assert len(calls) == 3 and all(c["status"] == "complete" and c["live"] for c in calls)
        assert len({c["input_hash"] for c in calls}) == 1
        return result

    before = evaluate("theory", "All tacit expertise was captured by automation.")
    fault = evaluate("fault", passage["text"], fault=True)
    retry = evaluate("retry", passage["text"])
    judge = next(a for a in before["audits"] if a["auditor"] == "coherence")
    # §5.1 requires the missing connection and a request for evidence or narrower
    # wording. The transfer can be classified as a construct mismatch or an inference gap.
    assert before["complete"] and judge["verdict"] in {"insufficient", "category mismatch"}
    rationale = judge["rationale"].casefold()
    assert "tacit" in rationale and ("written" in rationale or "explicit" in rationale)
    assert any(
        f["severity"] == "critical"
        and f["repair"]
        and f["repair"]["before"] == "All tacit expertise was captured by automation."
        and f["repair"]["after"] == passage["text"]
        for f in judge["findings"]
    )
    assert before["candidate_hash"] != fault["candidate_hash"] == retry["candidate_hash"]
    assert not fault["complete"] and any("style" in f for f in fault["blockers"])
    assert retry["complete"] and not retry["findings"]
    assert "Fixture evidence cannot be signed" in retry["blockers"]
