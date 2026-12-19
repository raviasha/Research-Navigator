"""M6 · R04–R09 · T10–11. Deterministic controlled receipts, never live evidence."""

import copy
import json
import subprocess
from pathlib import Path

import pytest
from research_navigator import decisions
from research_navigator.decisions import pilot


def action(data, command, **payload):
    return decisions.apply(data, command, payload, "Sam")


@pytest.fixture
def reviewed():
    return action(decisions.initial(), "review", reason="Checked the six ratings and sources.")


def start(data, cap=128, budget_ms=10_000, replication=""):
    proposal = action(data, "propose", cap=cap, budget_ms=budget_ms, replication=replication)
    return action(proposal, "authorise", proposal=proposal["proposal"]["id"])


def outcome(stage):
    cap = stage["config"]["cap"]
    reference = Path(__file__).resolve().parents[2] / "packages/h2/reference-run.json"
    oracle = json.loads(reference.read_text())
    result = next(row for row in oracle.pop("runs") if row["cap"] == cap)
    result["projected"] = [t * (2278 / 979) for t in result["times"]]
    return {**oracle, "result": result}


@pytest.fixture
def controlled(monkeypatch):
    def simulate(cmd, **kwargs):
        assert kwargs["timeout"] == 10
        assert kwargs["env"] == {}
        assert cmd[-2].endswith("worker.cjs")
        payload = outcome({"config": {"cap": int(cmd[-1])}})
        return subprocess.CompletedProcess(cmd, 0, json.dumps(payload), "")

    monkeypatch.setattr(pilot.subprocess, "run", simulate)


def finish(data):
    stage = data["running"]
    return decisions.complete(data, stage, decisions.execute(stage))


def h2(data):
    return next(row for row in data["bundle"]["ranking"] if row["id"] == "H2")


def test_preview_cancel_and_authority(reviewed, monkeypatch):
    monkeypatch.setattr(pilot.subprocess, "run", lambda *a, **k: pytest.fail("Unapproved"))
    proposed = action(reviewed, "propose", cap=128, budget_ms=10_000)
    with pytest.raises(ValueError):
        action(proposed, "authorise", proposal="stale")
    with pytest.raises(ValueError):
        action(proposed, "authorise", proposal=proposed["proposal"]["id"], cap=64)
    with pytest.raises(ValueError):
        action(reviewed, "propose", cap=999, budget_ms=10_000)
    cancelled = action(proposed, "cancel")
    assert not cancelled["attempts"] and cancelled["bundle"] == reviewed["bundle"]
    assert not decisions.ready(cancelled)
    assert decisions.ready(action(cancelled, "decline", reason="Need approved compute access."))


def test_timing_requires_separate_decision_and_never_stacks(reviewed, controlled):
    started = start(reviewed)
    pending = finish(started)
    assert pending["bundle"] == reviewed["bundle"]
    assert not decisions.ready(pending)
    attempt_id = pending["pending"][0]
    accepted = action(pending, "admit", attempt=attempt_id, reason="Stable five passes.")
    assert h2(accepted)["score"] == 57.5 and h2(accepted)["rank"] == 1
    assert h2(accepted)["delta"] == 7.5
    assert accepted["bundle"]["parent"] == reviewed["bundle"]["id"]
    assert accepted["bundle"]["roadmap"] != reviewed["bundle"]["roadmap"]
    assert decisions.ready(accepted)
    with pytest.raises(ValueError):
        action(accepted, "admit", attempt=attempt_id, reason="Duplicate.")
    with pytest.raises(ValueError):
        start(accepted)
    repeated = finish(start(accepted, replication="Check thermal drift."))
    repeated = action(repeated, "admit", attempt=repeated["pending"][0], reason="Within range.")
    assert h2(repeated)["score"] == 57.5 and h2(repeated)["delta"] == 0
    sensitivity = finish(start(repeated, 64))
    assert sensitivity["attempts"][-1]["receipt"]["result"]["delta"] == -5
    kept = action(sensitivity, "withhold", attempt=sensitivity["pending"][0], reason="Other load.")
    assert kept["bundle"] == repeated["bundle"]
    assert len(kept["attempts"]) == 3 and decisions.ready(kept)
    # Changing the budget produces a new proposal only. The same measured times would straddle 80 ms.
    smaller = finish(start(kept, budget_ms=100))
    unresolved = action(smaller, "admit", attempt=smaller["pending"][0], reason="Uncertain.")
    assert (
        h2(unresolved)["score"] == 50 and h2(unresolved)["terms"]["feasibility"]["rating"] is None
    )


def test_reopen_receipt_replay_only_and_integrity(reviewed, controlled):
    original = finish(start(reviewed))
    receipt = original["attempts"][0]["receipt"]
    imported = action(reviewed, "import", receipt=receipt)
    assert not imported["pending"] and imported["attempts"][-1]["status"] == "replay"
    with pytest.raises(ValueError):
        action(imported, "admit", attempt=receipt["id"], reason="Try bypass")
    with pytest.raises(ValueError):
        action(imported, "import", receipt=receipt)
    for rehash in [True, False]:
        edited = copy.deepcopy(receipt)
        edited["result"]["cases"][2]["rankA"] += 1
        if rehash:
            edited.pop("sha256")
            edited["sha256"] = pilot.digest(edited)
        with pytest.raises(ValueError):
            action(reviewed, "import", receipt=edited)


def test_quarantine_late_completion(reviewed, controlled):
    started = start(reviewed)
    stage = started["running"]
    execution = decisions.execute(stage)
    stale = decisions.complete(started, stage, execution, stale=True)
    assert not stale["pending"] and stale["attempts"][0]["status"] == "quarantined"
    assert stale["bundle"] == reviewed["bundle"]
    with pytest.raises(ValueError):
        decisions.complete(stale, stage, execution)


@pytest.mark.parametrize(
    "failure,expected",
    [
        (subprocess.TimeoutExpired("node", 10), "timeout"),
        (FileNotFoundError(), "unavailable"),
        (subprocess.CompletedProcess("node", 0, "{}", ""), "invalid"),
        (subprocess.CompletedProcess("node", 1, "", "Bad coverage"), "blocked"),
    ],
)
def test_retain_failures(reviewed, monkeypatch, failure, expected):
    def faulty(*args, **kwargs):
        if isinstance(failure, Exception):
            raise failure
        return failure

    monkeypatch.setattr(pilot.subprocess, "run", faulty)
    observed = finish(start(reviewed))
    assert observed["attempts"][-1]["status"] == expected
    assert not observed["pending"] and observed["bundle"] == reviewed["bundle"]
    assert not decisions.ready(observed)


def test_invalidation_requires_fresh_shortlist_and_quarantines_pending(reviewed, controlled):
    current = finish(start(reviewed))
    attempt = current["pending"][0]
    stale = decisions.invalidate(current)
    assert not stale["pending"] and not stale["bundle"]["reviewed"]
    assert stale["attempts"][0]["status"] == "quarantined"
    assert stale["attempts"][0]["receipt"] == current["attempts"][0]["receipt"]
    assert not decisions.ready(stale)
    with pytest.raises(ValueError):
        action(stale, "admit", attempt=attempt, reason="Stale bypass")


@pytest.mark.parametrize("mutation", ["timing", "projection", "hash", "configuration", "schema"])
def test_import_rejects_rehashed_incomplete_or_changed_protocol(reviewed, controlled, mutation):
    receipt = finish(start(reviewed))["attempts"][0]["receipt"]
    receipt.pop("sha256")
    if mutation == "timing":
        receipt["result"]["times"].pop()
    if mutation == "projection":
        receipt["result"]["low"] = 1
    if mutation == "hash":
        receipt["authorisation"]["config_hash"] = "0" * 64
    if mutation == "configuration":
        stage = receipt["authorisation"]
        stage["config"]["timeout_s"] = 15
        stage["config_hash"] = pilot.digest(stage["config"])
    if mutation == "schema":
        receipt["admitted"] = True
    receipt["sha256"] = pilot.digest(receipt)
    with pytest.raises(ValueError):
        action(reviewed, "import", receipt=receipt)


def test_prepared_receipts_are_read_only_and_validated(tmp_path, reviewed, controlled):
    data = finish(start(reviewed))
    r = data["attempts"][0]["receipt"]
    (tmp_path / ("128-" + r["id"] + ".json")).write_text(json.dumps(r))
    (tmp_path / "128-invalid.json").write_text("broken")
    assert pilot.rehearsals(tmp_path) == [
        {
            "id": r["id"],
            "at": r["at"],
            **{k: r["result"][k] for k in ("cap", "A", "B", "n", "delta", "low", "high", "passes")},
        }
    ]
    assert not reviewed["resolution"] and not reviewed["attempts"]
