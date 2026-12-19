"""M8 · E07–09. Controlled snapshots exercise public exports and release checks."""

import pytest
from research_navigator.evaluation import release
from research_navigator.models.gateway import digest
from research_navigator.workflow import project


def _pass(key, run="current"):
    return {
        "check": key,
        "run_id": run,
        "live": True,
        "status": "passed",
        "link": "evidence/run.json",
        "reason": "Reviewed the supporting material",
    }


def _attempt(s, node, output, tasks):
    # Isolated in-memory records, without calling a registry or a provider.
    route = next(n["route"] for n in s["nodes"] if n["id"] == node)
    calls = []
    for task in tasks:
        calls.append(f"{node}-{task}")
        s["receipts"].append(
            {
                "id": calls[-1],
                "task": task,
                "node": node,
                "run_id": "current",
                "live": True,
                "status": "complete",
                "route": route,
                "candidate_hash": output.get("candidate_hash"),
            }
        )
    s["attempts"].append(
        {
            "id": node + "-attempt",
            "run_id": "current",
            "origin": "live",
            "node": node,
            "route": route,
            "status": "complete",
            "calls": calls,
            "output_hash": digest(output),
        }
    )
    s["results"][node] = output


@pytest.fixture
def observed():
    s = project.initial("p", "Evidence", False)
    s.update(mode="live", run_id="current", revision=3)
    s["approvals"]["gateA"] = {"hash": "A"}
    s["sources"] = [
        {
            "id": "paper",
            "version": "v1",
            "passages": [{"id": "p1"}],
            "check": {
                "status": "matched",
                "mode": "live",
                "source_version": "v1",
                "response_ref": "doi-proof",
            },
        }
    ]
    s["attempts"].append(
        {"node": "ingest", "status": "complete", "origin": "preview", "run_id": "old"}
    )
    _attempt(s, "ingest", {"sources": s["sources"]}, ["ingest"])
    return s


def test_preview_run_cannot_borrow_a_current_live_match(observed):
    with pytest.raises(ValueError):
        release.record(observed, _pass("P1-03", "old"), "Sam")
    assert not observed["checks"]


def test_release_proof_tracks_its_current_attempt_without_changing_prior_decision(observed):
    release.record(observed, _pass("P1-03"), "Sam")
    observed["revision"] += 1
    current = release.export(observed, "checks")["checks"]["P1-03"]
    assert current["status"] == "passed" and current["origin"] == "live"
    assert current["evidence"]["attempts"] == ["ingest-attempt"]
    observed["approvals"].clear()
    observed["results"].clear()
    blocked = release.export(observed, "checks")["checks"]["P1-03"]
    assert blocked["status"] == "blocked" and blocked["previous_status"] == "passed"
    assert observed["checks"]["P1-03"]["status"] == "passed"
    with pytest.raises(ValueError):
        release.record(observed, _pass("P1-03"), "Sam")


@pytest.mark.parametrize("wrong", ["candidate", "run", "incomplete", "stale", "duplicate"])
def test_all_three_receipts_must_match_the_current_audit(observed, wrong):
    roles = ["coherence", "style", "topology"]
    _attempt(observed, "audit", {"complete": True, "candidate_hash": "candidate"}, roles)
    release.record(observed, _pass("P1-04"), "Sam")
    receipt = observed["receipts"][-1]
    if wrong == "candidate":
        receipt["candidate_hash"] = "different"
    elif wrong == "run":
        receipt["run_id"] = "another"
    elif wrong == "incomplete":
        receipt["status"] = "failed"
    elif wrong == "stale":
        observed["results"]["audit"]["candidate_hash"] = "revised"
    else:
        receipt["task"] = "coherence"
    with pytest.raises(ValueError):
        release.record(observed, _pass("P1-04"), "Sam")


def test_release_uses_current_specialist_translation_retrieval_and_routes(observed):
    proposed = {"claim_id": "c1", "passage_id": "p1", "locator": "page 1"}
    observed["logic"] = {"rules": [{**proposed, "approved": True}], "result": {"blockers": []}}
    observed["approvals"]["gateB"] = {"hash": "B"}
    _attempt(observed, "graph", {"rules": [proposed]}, ["graph"])
    _attempt(observed, "synthesis", {"retrieval": [{"id": "p1"}]}, ["synthesis"])
    for key in ("P1-01", "P1-02", "P1-05"):
        release.record(observed, _pass(key), "Sam")
        with pytest.raises(ValueError):
            release.record(observed, _pass(key, "old"), "Sam")
    observed["logic"]["rules"][0]["claim_id"] = "unrelated"
    with pytest.raises(ValueError):
        release.record(observed, _pass("P1-01"), "Sam")
    observed["receipts"][-2]["route"] = "local"
    with pytest.raises(ValueError):
        release.record(observed, _pass("P1-05"), "Sam")


def test_stale_comparison_cannot_be_marked_live(observed):
    from research_navigator.evaluation.runner import _fingerprint

    observed["approvals"]["gateB"] = {"hash": "B"}
    observed["benchmark"] = {
        "id": "batch",
        "origin": "live",
        "status": "ready",
        "report": {"id": "batch", "complete_live": True},
        "fingerprint": _fingerprint(observed),
    }
    release.record(observed, _pass("P1-06", "batch"), "Sam")
    observed["approvals"].pop("gateB")
    with pytest.raises(ValueError):
        release.record(observed, _pass("P1-06", "batch"), "Sam")


def test_attempt_origin_persists_independently_of_project_mode(tmp_path):
    from threading import RLock
    from types import SimpleNamespace

    from research_navigator.workflow import scheduler
    from research_navigator.workflow.store import Store

    s = project.initial("demo", "Exercise", False)
    project.issue_run(s)
    s["running"] = True
    store = Store(tmp_path)
    store.save(s, "Sam", "Controlled preview", create=True)
    scheduler.run(SimpleNamespace(lock=RLock(), store=store, gateway=None), "demo", "Sam")
    result = store.load("demo", "Sam")
    assert result["attempts"][0]["origin"] == "preview"


def test_benchmark_export_keeps_provenance_and_removes_raw_inputs_even_in_preview(observed):
    passage = {
        "id": "p1",
        "locator": "page 1",
        "text": "Full passage kept on this device",
        "hash": "source-hash",
    }
    prompt = "Internal model prompt"
    draft = passage["text"] + " [p1]"
    b = observed["benchmark"] = {
        "id": "batch",
        "private": False,
        "origin": "preview",
        "context": [passage],
        "prompts": {"generation": prompt},
        "tasks": [{"id": "Q1", "task": "Hidden model task"}],
        "challenge_inputs": [{"id": "x", "passages": [passage]}],
        "outputs": [
            {
                "id": "draft",
                "hash": "draft-hash",
                "task": "Hidden model task",
                "text": draft,
                "raw": {"quote": passage["text"]},
            }
        ],
        "pairs": [
            {
                "original": "draft",
                "audits": {"style": {"input_hash": "input", "calls": ["call"], "raw": prompt}},
            }
        ],
        "receipts": [{"id": "call", "prompt_hash": "version", "raw": "Hidden provider content"}],
        "report": {
            "originals": [{"id": "draft", "text": draft}],
            "pairs": [{"combined_text": draft}],
            "individual": [{"net": -1, "diff": ["-Removed claim", "+New claim"]}],
        },
        "reviews": {"Sam": {"draft": {"label": {"coverage": 1}}}},
    }
    exported = release.export(observed, "benchmark")["evaluation"]
    for sensitive in (passage["text"], prompt, "Hidden model task", "Hidden provider content"):
        assert sensitive not in str(exported)
    assert exported["context"][0]["hash"] == "source-hash"
    assert exported["prompt_hashes"]["generation"] == digest(prompt)
    assert exported["outputs"][0]["hash"] == "draft-hash"
    assert exported["pairs"][0]["audits"]["style"]["calls"] == ["call"]
    assert exported["report"]["individual"] == b["report"]["individual"]
    assert exported["reviews"] == b["reviews"]
    assert b["report"]["originals"][0]["text"] == draft
    b["private"] = True
    with pytest.raises(ValueError):
        release.export(observed, "benchmark")


def test_signed_export_preserves_signature_and_citation_addresses_without_raw_text(observed):
    passage = {
        "id": "p1",
        "hash": "h",
        "text": "Unpublished raw passage",
        "locator": "p.1",
        "rank": 2,
    }
    claim = {"id": "c1", "text": "Approved conclusion", "passage_id": "p1", "quote": "raw passage"}
    observed["approvals"]["gateC"] = {"hash": "original-signature"}
    signed = observed["results"]["gateC"] = {
        "decision": observed["approvals"]["gateC"],
        "drafts": [{"text": "Approved conclusion", "claims": [claim], "retrieval": [passage]}],
        "opportunities": {"ranking": [{"binding": {"claim": claim}}]},
    }
    report = release.export(observed, "report")["signed"]
    assert "raw passage" not in str(report)
    assert report["decision"]["hash"] == "original-signature"
    assert report["drafts"][0]["claims"][0]["text"] == "Approved conclusion"
    assert report["drafts"][0]["retrieval"] == [
        {"id": "p1", "hash": "h", "locator": "p.1", "rank": 2}
    ]
    assert signed["drafts"][0]["claims"][0]["quote"] == "raw passage"
    observed["sources"][0]["private"] = True
    with pytest.raises(ValueError):
        release.export(observed, "report")


def test_export_drops_source_text_and_refuses_private():
    from research_navigator.evaluation.release import export

    s = {
        "id": "p",
        "revision": 2,
        "private": False,
        "checks": {},
        "nodes": [],
        "edges": [],
        "attempts": [],
        "approvals": {},
        "sources": [{"text": "private passage"}],
        "receipts": [{"id": "a", "task": "matrix", "raw": "private passage"}],
    }
    assert "private passage" not in str(export(s, "trace"))
    s["private"] = True
    with pytest.raises(ValueError):
        export(s, "trace")
    with pytest.raises(ValueError):
        export(s, "workflow")


def test_replay_cannot_satisfy_a_live_check():
    from research_navigator.evaluation.release import record

    with pytest.raises(ValueError):
        record(
            {"checks": {}, "mode": "preview", "attempts": [], "receipts": []},
            {
                "check": "P1-04",
                "status": "passed",
                "run_id": "replay",
                "link": "local:fixture",
                "reason": "Demo",
            },
            "Sam",
        )
