"""M7 · S07 P1-06 E01–E06. Controlled development data only. Never invokes a model."""

from copy import deepcopy
from threading import RLock
from types import SimpleNamespace

import pytest
from research_navigator import evidence
from research_navigator.workflow import project
from research_navigator.workflow.store import Store


def test_contested_edits_remain_unchanged_and_individual_proposals_stay_independent():
    from research_navigator.evaluation import copies

    text = "Alpha rose. No cost change."
    a = {"auditor": "coherence", "repair": {"before": "Alpha rose", "after": "Beta rose"}}
    b = {"auditor": "style", "repair": {"before": "rose", "after": "grew"}}
    c = {"auditor": "topology", "repair": {"before": "cost", "after": "price"}}
    combined = copies.propose(text, [a, b, c])
    assert combined["text"] == "Alpha rose. No price change."
    assert len(combined["conflicts"]) == 2 and len(combined["applied"]) == 1
    assert copies.propose(text, [a])["text"] == "Beta rose. No cost change."
    assert copies.propose(text, [b])["text"] == "Alpha grew. No cost change."
    assert copies.propose(text, [a, a])["text"] == "Beta rose. No cost change."
    assert copies.propose(text, [{"auditor": "topology", "repair": None}])["text"] == text


def test_missing_ambiguous_or_damaging_repair_preserves_original():
    from research_navigator.evaluation import copies

    text = "No change. No change."
    for before in ("change", "Not found", text):
        edited = copies.propose(
            text, [{"auditor": "style", "repair": {"before": before, "after": ""}}]
        )
        assert edited["text"] == text and edited["failed"]


class Controlled:
    def __init__(self):
        self.calls = []
        self.fail = set()
        self.callback = None

    def ask(self, route, task, system, payload, private, receipts):
        call = len(self.calls)
        self.calls.append((route, task, system, deepcopy(payload)))
        receipts.append(
            {
                "id": str(call),
                "elapsed_ms": 10,
                "cost": 0.02,
                "live": False,
                "route": route,
                "status": "complete",
                "task": task,
            }
        )
        if self.callback:
            self.callback()
        if call in self.fail:
            receipts[-1]["status"] = "failed"
            raise ValueError("Controlled interruption")
        if task in ("baseline", "original"):
            return {
                "claims": [
                    {
                        "text": "Recall increased.",
                        "passage_id": payload["passages"][0]["id"],
                        "quote": "Recall",
                    }
                ],
                "counterevidence": [],
                "tests": [],
                "hypotheses": [],
                "gaps": [],
                "limitations": [],
            }
        return {
            "verdict": "supported" if task == "coherence" else "pass",
            "rationale": "Controlled evaluation",
            "evidence_ids": [payload["passages"][0]["id"]],
            "findings": [],
        }


@pytest.fixture
def batch(tmp_path, monkeypatch):
    from research_navigator.evaluation import runner

    tasks = [{"id": f"D{i}", "task": "Development task", "split": "heldout"} for i in range(4)]
    challenges = [
        {
            "id": f"case{i}",
            "text": "Local claim.",
            "passages": [{"id": "P1", "text": "Source", "locator": "p1"}],
            "references": [],
            "claims": [{"id": "C1", "text": "Local claim.", "citations": ["P1"], "depends_on": []}],
        }
        for i in range(18)
    ]
    monkeypatch.setattr(runner, "cases", lambda: (tasks, challenges))
    monkeypatch.delenv("RN_OFFLINE", raising=False)
    engine = SimpleNamespace(lock=RLock(), store=Store(tmp_path), gateway=Controlled())
    state = project.initial("p", "Test", False)
    state["mode"] = "live"
    source = evidence.ingest("paper.txt", b"Recall increased in tests.", {})
    source["resolution"] = "Control"
    state.update(sources=[source], approvals={"gateA": {"hash": "a"}, "gateB": {"hash": "b"}})
    state["results"]["gateB"] = {
        k: [{**evidence.generate(k, [source], "Recall", {}, None), "fixture": False}]
        for k in ("matrix", "graph")
    }
    engine.store.save(state, "Sam", "Development batch", create=True)
    return engine, state


def run_batch(engine, s):
    from research_navigator.evaluation import runner

    request = {"op": "start"}
    if s["mode"] == "live":
        request["confirmed"] = True
    if s.get("benchmark"):
        request["parent"] = s["benchmark"]["id"]
    s["benchmark"] = runner.freeze(s, "Sam", request)
    engine.store.save(s, "Sam", "Start evaluation")
    runner.run(engine, "p", "Sam", s)
    return engine.store.load("p", "Sam")


def test_freeze_guards_review_privacy_and_duplicate_spending(batch):
    from research_navigator.evaluation import runner

    _, s = batch
    with pytest.raises(ValueError):
        runner.freeze({**s, "approvals": {}}, "Sam", {"op": "start", "confirmed": True})
    with pytest.raises(ValueError):
        runner.freeze({**s, "private": True}, "Sam", {"op": "start", "confirmed": True})
    with pytest.raises(ValueError):
        runner.freeze(
            {**s, "benchmark": {"status": "running"}}, "Sam", {"op": "start", "confirmed": True}
        )
    with pytest.raises(ValueError):
        runner.freeze(
            {**s, "sources": [{**s["sources"][0], "fixture": True}]},
            "Sam",
            {"op": "start", "confirmed": True},
        )


def test_paired_budget_calls_provenance_and_no_label_leakage(batch):
    engine, s = batch
    latest = run_batch(engine, s)
    b = latest["benchmark"]
    assert b["status"] == "ready" and b["progress"] == b["total"] == 26
    assert len(b["outputs"]) == len({o["id"] for o in b["outputs"]}) == 48
    assert len(b["challenges"]) == 18 and len(b["receipts"]) == 94
    assert latest["revision"] >= 28
    assert not any(o["failed"] for o in b["outputs"])
    calls = engine.gateway.calls
    assert len(calls) == 94
    assert all("answer-key" not in str(c) and "expected_label" not in str(c) for c in calls)
    for i in range(0, 40, 5):
        baseline, original = calls[i : i + 2]
        assert baseline[0] == original[0] and baseline[2] == original[2]
        assert baseline[1] == "baseline" and original[1] == "original"
        assert baseline[3]["passages"] == original[3]["passages"]
        assert baseline[3]["question"] == original[3]["question"]
        assert "graph" in original[3] and "graph" not in baseline[3]
        assert calls[i + 2][3] == calls[i + 3][3] == calls[i + 4][3]
    for i in range(40, 94, 3):
        assert calls[i][3] == calls[i + 1][3] == calls[i + 2][3]
    assert not b["reviews"] and not b["report"]


def test_incomplete_generation_and_repair_keep_denominators_and_retries(batch):
    engine, s = batch
    engine.gateway.fail = {2, 6}
    latest = run_batch(engine, s)
    b = latest["benchmark"]
    assert b["status"] == "ready" and len(b["outputs"]) == 48

    def find(case, rep, arm):
        return next(o for o in b["outputs"] if (o["case"], o["rep"], o["arm"]) == (case, rep, arm))

    first = find("D0", 1, "coherence")
    assert first["failed"] and first["text"] == find("D0", 1, "original")["text"]
    assert find("D0", 2, "original")["failed"] and not find("D0", 2, "original")["text"]
    assert find("D0", 2, "combined")["failed"]
    # A new batch can follow only after review. The review service is tested separately.
    with pytest.raises(ValueError, match="review"):
        run_batch(engine, latest)
    b["report"] = {"controlled": True}
    engine.store.save(latest, "Sam", "Controlled completed review")
    old = deepcopy(b)
    latest["mode"] = "preview"
    calls = len(engine.gateway.calls)
    saved = run_batch(engine, latest)["benchmark"]
    assert saved["origin"] == "preview" and saved["parent"] == old["id"]
    assert saved["status"] == "ready" and len(saved["outputs"]) == 48
    assert len(engine.gateway.calls) == calls
    assert engine.store.load("p", "Sam", latest["revision"] - 1)["benchmark"] == old


def test_mid_batch_gate_change_quarantines_results_and_stops_dispatch(batch):
    engine, s = batch

    def change():
        engine.gateway.callback = None
        state = engine.store.load("p", "Sam")
        state["approvals"].pop("gateB")
        engine.store.save(state, "Sam", "Evidence changed")

    engine.gateway.callback = change
    latest = run_batch(engine, s)
    assert latest["benchmark"]["status"] == "failed" and latest["benchmark"]["quarantined"]
    assert len(engine.gateway.calls) == 1
    assert "gateB" not in latest["approvals"]


def test_frozen_review_sheet_is_not_passed_to_generators_judges_or_other_reviewers(
    batch, monkeypatch, tmp_path
):
    import json

    from research_navigator.evaluation import reviews, runner

    engine, state = batch
    tasks, items = runner.cases()
    for i, row in enumerate(tasks, 1):
        row["id"] = f"Q{i}"
    monkeypatch.setattr(reviews, "ROOT", tmp_path)
    (tmp_path / "reference.json").write_text(
        json.dumps({q["id"]: ["SEALED", "second"] for q in tasks})
    )
    (tmp_path / "labels.json").write_text(json.dumps({c["id"]: None for c in items}))
    state["benchmark"] = runner.freeze(state, "Sam", {"op": "start", "confirmed": True})
    reviews.freeze(state["benchmark"])
    engine.store.save(state, "Sam", "Freeze development review inputs")
    runner.run(engine, "p", "Sam", state)
    result = engine.store.load("p", "Sam")["benchmark"]
    assert "SEALED" not in str(engine.gateway.calls)
    one = reviews.view(result, "Alex")
    assert one["phase"] == "rate" and one["item"]["required"][0] == "SEALED"
    assert "arm" not in one["item"] and "sheet" not in one
    assert one["item"]["id"] != reviews.view(result, "Sam")["item"]["id"]


def test_same_draft_repairs_have_diffs_and_do_not_accumulate(batch):
    engine, s = batch
    gateway = engine.gateway
    original = gateway.ask

    def revised(route, task, system, payload, private, receipts):
        response = original(route, task, system, payload, private, receipts)
        if task in ("coherence", "style") and "graph" in payload and "claims" in payload:
            semantic = task == "coherence"
            response.update(
                verdict="insufficient" if semantic else "flag",
                findings=[
                    {
                        "claim_id": "C1",
                        "category": "unsupported" if semantic else "style",
                        "severity": "warning",
                        "rationale": "Controlled suggestion",
                        "repair": {
                            "before": "increased",
                            "after": "changed" if semantic else "improved",
                        },
                    }
                ],
            )
        return response

    gateway.ask = revised
    outputs = run_batch(engine, s)["benchmark"]["outputs"]
    row = {o["arm"]: o for o in outputs if o["case"] == "D0" and o["rep"] == 1}
    assert (
        row["combined"]["text"] == row["original"]["text"]
        and len(row["combined"]["conflicts"]) == 2
    )
    assert row["coherence"]["text"].startswith("Recall changed")
    assert row["style"]["text"].startswith("Recall improved")
    assert row["topology"]["text"] == row["original"]["text"]
    assert all(
        row[arm]["original_hash"] == row["original"]["hash"]
        for arm in ("coherence", "style", "topology")
    )


def test_http_live_benchmark_needs_exact_confirmation_and_authority(batch, monkeypatch):
    """The client checkbox cannot confer authority, including on retry."""
    from research_navigator.evaluation import runner
    from research_navigator.main import Command, Service

    engine, state = batch
    manager = Service(engine.store.home)
    enqueued = []
    monkeypatch.setattr(manager.pool, "submit", lambda *args: enqueued.append(args))
    tasks, items = runner.cases()
    for i, row in enumerate(tasks, 1):
        row["id"] = f"Q{i}"
    for i, row in enumerate(items, 1):
        row["id"] = f"V{i:02d}"

    def start(payload, actor="Sam"):
        cmd = Command(revision=state["revision"], action="benchmark", payload=payload)
        return manager.mutate("p", actor, cmd)

    for request in [
        {"op": "start"},
        {"op": "start", "confirmed": 1},
        {"op": "start", "confirmed": "yes"},
        {"op": "retry", "confirmed": True},
        {"op": "start", "confirmed": True, "mode": "preview"},
    ]:
        with pytest.raises(ValueError):
            start(request)
    with pytest.raises(PermissionError):
        start({"op": "start", "confirmed": True}, "Alex")
    assert not enqueued
    assert engine.store.load("p", "Sam")["revision"] == state["revision"]
    start({"op": "start", "confirmed": True})
    assert len(enqueued) == 1
    auth = engine.store.load("p", "Sam")["benchmark"]["authorisation"]
    assert (
        auth["actor"] == "Sam" and auth["max_calls"] == 94 and auth["revision"] == state["revision"]
    )
    assert start({"op": "start", "confirmed": True}).status_code == 409
    assert len(enqueued) == 1


@pytest.mark.parametrize(
    "blocked",
    [
        {"running": True},
        {"active": {"node": "audit"}},
        {"decisions": {"running": {"id": "pilot"}}},
        {"benchmark": {"id": "a", "status": "running"}},
        {"benchmark": {"id": "a", "status": "ready", "report": None, "reviews": {}}},
    ],
)
def test_no_overlapping_start_or_reset(batch, blocked):
    from research_navigator.evaluation import runner

    _, state = batch
    for op in ("start", "retry"):
        p = {"op": op, "confirmed": True}
        if blocked.get("benchmark"):
            p["parent"] = "a"
        with pytest.raises(ValueError):
            runner.freeze({**state, **blocked}, "Sam", p)


def test_retry_failed_only_after_reconfirmation(batch):
    from research_navigator.evaluation import runner

    _, current = batch
    failed = {**current, "benchmark": {"id": "prior", "status": "failed"}}
    retry = {"op": "retry", "confirmed": True, "parent": "prior"}
    for invalid in ({"op": "start"}, {"confirmed": False}, {"parent": "stale"}):
        with pytest.raises(ValueError):
            runner.freeze(failed, "Sam", retry | invalid)
    valid = runner.freeze(failed, "Sam", retry)
    assert valid["id"] != "prior" and valid["parent"] == "prior"
    assert valid["authorisation"]["operation"] == "retry"
    assert valid["authorisation"]["manifest_hash"] == valid["manifest_hash"]


def test_stop_dispatch_when_project_becomes_busy(batch):
    engine, s = batch

    def change():
        engine.gateway.callback = None
        state = engine.store.load("p", "Sam")
        state["running"] = True
        engine.store.save(state, "Sam", "Controlled workflow overlap")

    engine.gateway.callback = change
    latest = run_batch(engine, s)
    assert latest["benchmark"]["status"] == "failed" and latest["benchmark"]["quarantined"]
    assert len(engine.gateway.calls) == 1


def test_copy_rejects_overlapping_anchor_and_citation_only_output():
    from research_navigator.evaluation import copies

    for text, before in [("abcabcabc", "abcabc"), ("Only prose [p-a1]", "Only prose")]:
        result = copies.propose(
            text, [{"auditor": "topology", "repair": {"before": before, "after": ""}}]
        )
        assert result["failed"] and result["text"] == text and not result["applied"]


def test_missing_call_receipts_do_not_imply_zero_cost_or_latency():
    from research_navigator.evaluation import runner

    result = runner._output({"id": "T", "task": "Controlled"}, 1, "style", "Unchanged", True, [])
    assert result["cost"] is None and result["elapsed_ms"] is None
    assert runner._cost([{"cost": 0}]) == 0


def test_citation_only_generation_is_a_failure_without_auditor_calls(batch):
    engine, state = batch
    ask = engine.gateway.ask

    def controlled(route, task, system, payload, private, receipts):
        raw = ask(route, task, system, payload, private, receipts)
        if task == "original":
            raw["claims"][0]["text"] = "[p-1234]"
        return raw

    engine.gateway.ask = controlled
    b = run_batch(engine, state)["benchmark"]
    assert all(row["failed"] for row in b["outputs"] if row["arm"] != "baseline")
    assert len(b["outputs"]) == 48 and len(b["receipts"]) == 70


def test_controlled_receipts_never_count_as_completed_live_challenges(batch):
    engine, state = batch
    b = run_batch(engine, state)["benchmark"]
    assert not any(case["complete"] for case in b["challenge_runs"].values())


def test_benchmark_dispatches_exact_frozen_prompts_and_inputs(batch):
    from research_navigator.evaluation import runner

    engine, state = batch
    b = run_batch(engine, state)["benchmark"]
    for _, task, system, _ in engine.gateway.calls:
        key = "generation" if task in ("baseline", "original") else task
        assert system == b["prompts"][key]
    for bundle in [*b["pairs"], *b["challenge_runs"].values()]:
        for role, record in (bundle.get("audits") or bundle["responses"]).items():
            _, _, message, payload = engine.gateway.calls[int(record["calls"][0])]
            assert record["input_hash"] == runner.digest(payload)
            assert record["prompt_hash"] == runner.digest(message)
            assert role == record["auditor"]
            if "responses" in bundle:
                assert bundle["input_hash"] == record["input_hash"]
    for role in runner.ROLES:
        system = b["prompts"][role]
        assert "evidence_ids" in system and "nonempty" in system
        assert "support_count" not in system and "comparison." not in system


def test_audit_observations_keep_literal_citations_and_dependencies_without_answers(batch):
    from research_navigator.evaluation import runner

    engine, state = batch
    _, cases = runner.cases()
    cases[0]["claims"][0].update(text="A [label] [PX].", citations=["PX"], depends_on=["C2"])
    cases[0]["claims"].append({"id": "C2", "text": "B.", "citations": [], "depends_on": ["C1"]})
    cases[0]["expected_label"] = "Do not expose"
    run_batch(engine, state)
    draft = engine.gateway.calls[2][3]
    challenge = engine.gateway.calls[40][3]
    assert draft["claim_details"] == [
        {
            "claim_id": "C1",
            "brackets": [],
            "citations": [draft["claims"][0]["passage_id"]],
            "depends_on": [],
        }
    ]
    assert challenge["claim_details"] == [
        {
            "claim_id": "C1",
            "brackets": ["[label]", "[PX]"],
            "citations": ["PX"],
            "depends_on": ["C2"],
        },
        {"claim_id": "C2", "brackets": [], "citations": [], "depends_on": ["C1"]},
    ]
    assert "Do not expose" not in str(engine.gateway.calls)
