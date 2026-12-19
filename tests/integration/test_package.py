"""E01, E07, E09. Detect drift in offline inputs and the hand-off contracts."""

import hashlib
import json
from pathlib import Path

import jsonschema
import pytest


def test_api_and_manifest():
    from research_navigator.main import app

    schema = json.loads(Path("contracts/manifest.schema.json").read_text())
    fixtures = json.loads(Path("fixtures/corpus/manifest.json").read_text())
    jsonschema.validate(fixtures, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate([{**fixtures[0], "file": "../private/upload.pdf"}], schema)
    assert json.loads(Path("contracts/openapi.json").read_text()) == app.openapi()


def test_import_skips_known_papers_and_preserves_changed_file(tmp_path):
    import runpy

    prepare = runpy.run_path("ops/import_papers.py")["prepare"]
    tmp_path.joinpath("test.pdf").write_bytes(b"test")
    row = {"file": "test.pdf", "hash": hashlib.sha256(b"test").hexdigest()}
    prepare(row, tmp_path, False)
    with pytest.raises(ValueError):
        prepare({**row, "hash": "0" * 64}, tmp_path, False)
    assert tmp_path.joinpath("test.pdf").read_bytes() == b"test"
    with pytest.raises(FileNotFoundError):
        prepare({**row, "file": "missing.pdf"}, tmp_path, False)


def test_release_register_has_all_six_records_and_resolving_links():
    register = json.loads(Path("docs/verification/checks.json").read_text())
    assert sorted(row["check"] for row in register) == [f"P1-0{i}" for i in range(1, 7)]
    for row in register:
        assert row["status"] in ("blocked", "passed", "failed")
        assert all(
            row.get(k)
            for k in ("owner", "reviewer_role", "at", "run_id", "origin", "workflow_hash", "build")
        )
        assert row["evidence"] and all(
            (Path("docs/verification") / p).is_file() for p in row["evidence"]
        )
        assert row["blocker"] if row["status"] != "passed" else row["reviewer"]


def test_t15_release_proof_tracks_the_audited_correction_and_frozen_comparison():
    """M8 / E03, E05, E06, E09. Catch mixed drafts, lost attempts and review overclaims."""
    folder = Path("docs/verification")
    rows = {r["check"]: r for r in json.loads((folder / "checks.json").read_text())}
    assert "phase1-results.json" in rows["P1-06"]["evidence"]
    evidence = json.loads((folder / "phase1-results.json").read_text())
    comparison = evidence["benchmark"]
    assert rows["P1-06"]["run_id"] == comparison["id"]
    assert comparison["origin"] == "live"
    assert comparison["completed"] == comparison["attempts"] == 94
    assert len(comparison["pairs"]) == 8
    assert len(comparison["individual"]) == 24
    assert len(comparison["controlled"]) == 18
    assert sum(r["tp"] + r["fn"] for r in comparison["controlled"]) == 12
    edits = [c for c in comparison["controlled"] if c["original_hash"] != c["proposal_hash"]]
    assert len(edits) == 3
    assert sum(c["preservation"]["meaning"] for c in edits) == 2
    assert sum(c["failed"] for c in comparison["controlled"]) == 6
    assert len(comparison["originals"]) == 16
    hashes = {r["id"]: r["hash"] for r in comparison["originals"]}
    for item in comparison["individual"]:
        assert item["original_hash"] == hashes[item["original"]]
        assert item["after"] == item["before"] - item["corrections"] + item["new"]
        if item["failed"] or item["reason"] == "Unchanged":
            assert item["corrections"] == 0
    if not comparison["independent_humans_verified"]:
        assert rows["P1-06"]["status"] != "passed"
    proof = evidence["retrieval"]
    assert proof["generated_hash"] != proof["corrected_hash"]
    assert proof["generated_index_hash"] == proof["corrected_index_hash"]
    assert proof["unsupported_hits"] == 0
    assert len(proof["links"]) == 5
    assert all(link["verified"] and 1 <= link["rank"] <= 5 for link in proof["links"])
    audit = evidence["audit"]
    assert audit["draft_hash"] == proof["corrected_hash"]
    assert {c["task"] for c in audit["calls"]} == {"style", "coherence", "topology"}
    assert len({c["id"] for c in audit["calls"]}) == len(audit["calls"]) == 3
    assert all(
        c["candidate_hash"] == audit["candidate_hash"]
        and c["status"] == "complete"
        and c["live"]
        and c["run_id"] == rows["P1-04"]["run_id"]
        for c in audit["calls"]
    )
    recorded = evidence["project_checks"]
    assert set(recorded) == set(rows)
    assert all(rows[k]["status"] == "passed" for k, v in recorded.items() if v == "passed")
    assert recorded["P1-04"] == "passed"
    assert evidence["release_approved"] is False
    if not evidence["privacy"]["verified"]:
        assert all(rows[k]["status"] != "passed" for k in ("P1-03", "P1-05"))


def test_team_licence_keeps_the_development_data_notice_separate():
    """S08 / E09. The source release must carry both grants with distinct attribution."""
    team = Path("LICENSE").read_text()
    upstream = Path("packages/h2/LICENCE").read_text()
    assert "2026 Research Navigator contributors" in team
    assert "2024 Di Wu" in upstream
    assert (
        team.split("Permission is hereby granted")[1]
        == upstream.split("Permission is hereby granted")[1]
    )


def test_t15_pilot_keeps_the_reversal_and_uses_only_reviewed_timing():
    """M6/M8 · R05–R09, E09. Check the two runs against their decisions and saved rubric."""
    evidence = json.loads(Path("docs/verification/phase1-results.json").read_text())
    shortlist = evidence["shortlist"]
    assert shortlist["linked"] and shortlist["reviewed"]
    trials = {m["cap"]: m for m in shortlist["pilot"]}
    assert {64, 128} <= trials.keys()
    for cap, expected in [(128, (18, 19, 5)), (64, (19, 18, -5))]:
        run = trials[cap]
        assert (run["A"], run["B"], run["delta"]) == expected
        assert run["better"] + run["same"] + run["worse"] == run["n"] == 20
        assert len(run["times"]) == len(run["projected"]) == run["passes"] == 5
        assert min(run["projected"]) == run["low_ms"]
        assert max(run["projected"]) == run["high_ms"] <= 8000
        assert run["decision"] in ("admit", "withhold", None)
        if "gateC" in evidence["approvals"]:
            assert run["decision"] is not None
    admitted = [r for r in shortlist["pilot"] if r["decision"] == "admit"]
    assert admitted and shortlist["scored_receipt"] == admitted[-1]["id"]
    assert [(r["id"], r["score"]) for r in shortlist["ranking"]] == [
        ("H2", 57.5),
        ("H1", 53.75),
        ("H3", 41.25),
    ]
    assert evidence["unsettled"] == 0 and 0 < evidence["ledger_usd"] <= 5


def test_phase_two_admitted_summary_links_to_the_pinned_data_and_workers():
    """M11 T19. Check observed receipt integrity without repeating either run."""
    from research_navigator.models.gateway import digest
    from research_navigator.reproduction import protocol

    recorded = json.loads(Path("docs/verification/figure6.json").read_text())
    assert {r["kind"] for r in recorded} == {"grid", "reproduce"} and len(recorded) == 2
    for row in recorded:
        assert row["status"] == "admitted" and row["decision"]["reason"]
        assert row["scope"] == "publication" and row["target"] == "figure6"
        assert digest(row["result"]) == row["result_hash"]
        assert row["config"]["publication"]["data_sha256"] == protocol()["data_sha256"]
        assert row["config"]["publication"]["worker_sha256"] == protocol()["worker_sha256"]
        assert row["elapsed_ms"] < 5000 and row["config"]["cost_usd"] == 0
        if row["kind"] == "reproduce":
            result = row["result"]
            assert result["verdict"] == "partial"
            assert result["equal_to_seed"] == result["truncated_matches"] == 65
            assert result["matched"] == 52
        else:
            assert row["result"]["above"] == row["result"]["n"] == 12
