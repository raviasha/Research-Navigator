"""M7 · E02–E06, T12–T14. Two controlled human label sets and one adjudication."""

import json
from pathlib import Path

import pytest
from research_navigator.evaluation import reviews
from research_navigator.models.gateway import digest

ROOT = Path(__file__).resolve().parents[2] / "fixtures" / "benchmark"


def fixture():
    outputs = []
    tasks = [q for q in json.loads((ROOT / "split.json").read_text()) if q["split"] == "heldout"]
    for task in tasks:
        for rep in (1, 2):
            for arm in ("original", "baseline", "combined", "coherence", "topology", "style"):
                failed = (
                    task["id"] == "Q4" and rep == 1 and arm != "baseline"
                ) or arm == "topology"
                text = "Before"
                if task["id"] == "Q4" and rep == 1 and arm != "baseline":
                    text = ""
                elif arm in {"coherence", "combined"}:
                    text = "Changed"
                outputs.append(
                    {
                        "id": str(len(outputs)),
                        "case": task["id"],
                        "rep": rep,
                        "arm": arm,
                        "text": text,
                        "hash": digest(text),
                        "failed": failed,
                        "cost": None,
                        "elapsed_ms": 54,
                    }
                )
    for row in outputs:
        if row["arm"] in reviews.MACHINE:
            original = next(
                source
                for source in outputs
                if source["arm"] == "original"
                and source["case"] == row["case"]
                and source["rep"] == row["rep"]
            )
            row.update(original=original["id"], original_hash=original["hash"])
    cases = json.loads((ROOT / "challenges.json").read_text())
    data = {
        "id": "bench-1",
        "origin": "preview",
        "status": "ready",
        "outputs": outputs,
        "reviews": {},
        "context": [],
        "receipts": [],
        "report": None,
        "tasks": tasks,
        "challenge_inputs": cases,
        "progress": 26,
        "total": 26,
        "challenges": {c["id"]: [] for c in cases},
        "challenge_runs": {},
        "challenge_edits": {c["id"]: {"text": c["text"], "failed": False} for c in cases},
    }
    reviews.freeze(data)
    return data


def label(item):
    base = {"note": "Source passage reviewed.", "seconds": 10}
    if item["kind"] == "challenge":
        return {**base, "numbers": True, "meaning": True, "qualifiers": True, "evidence": True}
    edited = item["text"] == "Changed"
    return {
        **base,
        "fabricated": 0,
        "unsupported": 0 if edited else 1,
        "category": 0,
        "disconnected": 0,
        "style": 0,
        "coverage": 2,
        "references": 1,
        "claims": 1,
        "inferences": 0,
        "links": 1,
        "defects": [] if edited else ["claim1"],
        "verified": ["claim1"] if edited else [],
    }


def command(data, op, actor, item=None, values=None):
    payload = {"benchmark": data["id"]}
    if item:
        payload.update(id=item["id"], label=values or label(item))
    return reviews.apply(data, op, payload, actor)


def test_blinding_and_scope():
    data = fixture()
    a = reviews.view(data, "Alex")
    s = reviews.view(data, "Sam")
    assert a["item"]["id"] != s["item"]["id"]
    assert "arm" not in a["item"]
    assert not {"outputs", "reviews", "receipts", "challenge_inputs", "challenges", "sheet"} & set(
        a
    )
    with pytest.raises(ValueError):
        command(data, "report", "Sam")
    with pytest.raises(ValueError):
        command(data, "rate", "Alex", s["item"])
    with pytest.raises(ValueError):
        command(data, "rate", "Alex", a["item"], label(a["item"]) | {"coverage": 4})
    values = label(a["item"]) | {"note": "Do not expose my answer."}
    rated = command(data, "rate", "Alex", a["item"], values)
    assert "Do not expose my answer." not in json.dumps(reviews.view(rated, "Sam"))
    assert "Do not expose my answer." not in json.dumps(data)
    with pytest.raises(ValueError):
        command(rated, "rate", "Alex", a["item"], values)
    partial = reviews.view(
        {
            "id": "running",
            "origin": "live",
            "status": "running",
            "progress": 2,
            "total": 26,
            "outputs": [{"text": "private"}],
        },
        "Sam",
    )
    assert "private" not in json.dumps(partial)


def test_full_adjudication_preserves_labels_failures_and_denominators():
    data = fixture()
    first = None
    for actor in ("Alex", "Sam"):
        for _ in range(67):
            view = reviews.view(data, actor)
            if view["phase"] != "rate":
                break
            item = view["item"]
            values = label(item)
            if first is None:
                first = item["id"]
                values["coverage"] = 1
                values["covered"] = [1]
            data = command(data, "rate", actor, item, values)
    assert reviews.view(data, "Sam")["phase"] == "reconcile"
    disputed = reviews.view(data, "Sam")["item"]
    assert disputed["id"] == first
    with pytest.raises(PermissionError):
        command(data, "reconcile", "Alex", disputed)
    data = command(data, "reconcile", "Sam", disputed)
    assert data["reviews"]["Alex"][first]["label"]["coverage"] == 1
    assert data["reviews"]["Sam"][first]["label"]["coverage"] == 2
    data = command(data, "report", "Sam")
    result = reviews.view(data, "Alex")["report"]
    assert len(result["originals"]) == 16 and result["generation_failures"] == 1
    assert len(result["pairs"]) == 8 and result["evaluable_pairs"] == 7
    assert len(result["individual"]) == 24 and result["evaluable_individual"] == 21
    assert result["challenge"]["fn"] == 12 and not result["complete_live"]
    for row in result["individual"]:
        if row["arm"] == "coherence" and row["evaluable"]:
            assert row["net"] == 1
        if row["arm"] == "topology" and row["evaluable"]:
            assert row["net"] == 0 and row["failed"]
    with pytest.raises(ValueError):
        command(data, "report", "Sam")


def test_trace_units_exclude_citation_ids_and_keep_repairs():
    data = fixture()
    source = next(row for row in data["outputs"] if row["arm"] == "original")
    source.update(text="One term [p-345]", hash=digest("One term [p-345]"))
    for row in data["outputs"]:
        if row.get("original") == source["id"]:
            row["original_hash"] = source["hash"]
    labels = {}
    for row in data["outputs"]:
        values = label({"kind": "output", "text": row["text"]})
        if row["arm"] in ["original", "baseline"]:
            values["verified"] = []
        labels[row["id"]] = values
    for key in data["challenges"]:
        labels[key] = label({"kind": "challenge"})
    reported = reviews._report(data, labels)
    assert reported["originals"][1]["quality"]["style"]["denominator"] == 0.002
    assert reported["individual"][0]["diff"]
    assert reported["individual"][0]["original"] == source["id"]
    assert reported["originals"][1]["text"] == source["text"]
    assert reported["pairs"][0]["combined_text"] == "Changed"


def test_partial_coverage_needs_specific_items_and_disagreement_is_visible():
    item = {"kind": "output", "required": ["One", "Two"], "text": "Before"}
    values = label(item) | {"coverage": 1}
    for invalid in [
        {},
        {"covered": [1, 1]},
        {"covered": [3]},
        {"covered": [True]},
        {"covered": [0]},
    ]:
        with pytest.raises(ValueError):
            reviews._label(item, values | invalid)
    a = reviews._label(item, values | {"covered": [1]})
    b = reviews._label(item, values | {"covered": [2]})
    assert reviews._content(a) != reviews._content(b)


def test_invalid_or_changing_assessment_targets_are_rejected():
    data = fixture()
    item = reviews.view(data, "Sam")["item"]
    with pytest.raises(ValueError):
        reviews._label(item, label(item) | {"defects": None})
    data["outputs"][0]["id"] = data["challenge_inputs"][0]["id"]
    with pytest.raises(ValueError):
        reviews.view(data, "Sam")


def test_repair_must_reference_its_own_frozen_draft():
    data = fixture()
    row = next(o for o in data["outputs"] if o["arm"] == "style")
    row.update(original="wrong", original_hash="wrong")
    with pytest.raises(ValueError, match="draft"):
        reviews.view(data, "Alex")


def test_challenge_calls_cannot_substitute_for_independent_workflow_audits():
    # Synthetic counterexample. No actions, signed reviews or project state.
    data = fixture()
    data["origin"] = "live"
    tasks = ["baseline", "original"] * 8 + list(reviews.JUDGES) * (18 + 7)
    data["receipts"] = [
        {"id": str(i), "live": True, "task": task, "status": "complete"}
        for i, task in enumerate(tasks)
    ]
    labels = {row["id"]: label({"kind": "output", "text": row["text"]}) for row in data["outputs"]}
    labels.update({key: label({"kind": "challenge"}) for key in data["challenges"]})
    assert not reviews._report(data, labels)["complete_live"]


@pytest.mark.parametrize(
    ("failure", "eligible"),
    [
        ("all challenge calls failed", False),
        ("no assessed clean control", False),
        ("no assessed faulty cases", False),
        ("missing one defect family", False),
        ("missing assessment records", False),
        ("incomplete assessments despite returned calls", False),
        ("failed receipts despite completion flag", False),
        ("one failed variant and one failed control", True),
        ("no verified detections and all repairs failed", True),
    ],
)
def test_live_comparison_needs_observed_challenge_evidence(failure, eligible):
    """P1-06, E04–E06. In-memory traces only. No participant or answer-key data."""
    from research_navigator.evaluation.runner import RUBRIC

    receipts = []

    def attempt(role, failed=False):
        key = str(len(receipts))
        receipts.append(
            {"id": key, "task": role, "live": True, "status": "failed" if failed else "complete"}
        )
        return {"calls": [key], "input_hash": "same", "failed": failed}

    # One matched draft with three independent responses. Seven missing drafts
    # retain their generation attempts without inventing any auditor responses.
    slots = {
        ("dev", 1, "baseline"): {"id": "b", **attempt("baseline")},
        ("dev", 1, "original"): {"id": "d", "hash": "h", **attempt("original")},
    }
    pair = {"case": "dev", "rep": 1, "evaluable": True}
    trace = {
        **pair,
        "baseline": "b",
        "original": "d",
        "draft_hash": "h",
        "audits": {role: attempt(role) for role in reviews.JUDGES},
    }
    for _ in range(7):
        attempt("baseline", True)
        attempt("original", True)

    expected, runs, detections = {}, {}, {}
    for i, category in enumerate([*RUBRIC, *RUBRIC, *([None] * 6)]):
        key = f"development-{i}"
        expected[key] = {"target": "C", "category": category} if category else None
        failed = (
            failure == "all challenge calls failed"
            or (failure == "no assessed clean control" and not category)
            or (failure == "no assessed faulty cases" and category is not None)
            or (failure == "missing one defect family" and category == "style")
            or (failure == "one failed variant and one failed control" and i in (0, 12))
        )
        responses = {role: attempt(role, failed) for role in reviews.JUDGES}
        runs[key] = {"complete": not failed, "responses": responses, "input_hash": "same"}
        if failure == "incomplete assessments despite returned calls":
            runs[key]["complete"] = False
        if failure == "failed receipts despite completion flag":
            receipts[-1]["status"] = "failed"
        if failure != "missing assessment records":
            detections[key] = []
    b = {
        "origin": "live",
        "receipts": receipts,
        "pairs": [trace],
        "sheet": {"expected": expected},
        "challenge_runs": runs,
        "challenges": detections,
        "challenge_edits": {key: {"failed": True} for key in expected},
    }
    assert reviews._live_comparison(b, slots, [pair], 73) is eligible
