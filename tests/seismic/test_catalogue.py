"""T43–44. Catalogue integrity, decisions, and audit visibility."""

import pytest
from research_navigator.assurance import catalogue as lib
from research_navigator.workflow import project


def test_snapshot_is_immutable_and_covers_sponsor_judges():
    s = project.initial("demo", "Test", False)
    project.issue_run(s)
    pin = s["assurance_pin"]
    copy = lib.snapshot()
    assert pin == copy["hash"]
    assert {r["id"] for r in copy["rules"]} >= {f"RA-{n:03}" for n in range(1, 11)}
    copy["rules"].clear()
    assert lib.snapshot()["rules"]
    s["assurance_catalogues"][pin]["rules"][0]["version"] = "99.0.0"
    with pytest.raises(ValueError, match="catalogue"):
        lib.pin(s)


def test_unresolved_and_unknown_cannot_pass_by_vote():
    s = project.initial("demo", "Test", False)
    project.issue_run(s)
    rows = lib.run(
        s,
        "audit",
        "audit",
        {
            "complete": False,
            "audits": [{"auditor": "style", "complete": True, "verdict": "pass"}],
            "blockers": ["missing"],
        },
        [],
    )
    by = {r["id"]: r for r in rows}
    assert by["RA-003"]["result"] == "unknown"
    assert by["RA-008"]["result"] == "pass"
    assert by["RA-009"]["result"] == "unknown"
    assert by["RA-007"]["result"] != "pass"


def test_policy_references_resolve_and_old_receipts_stay_historical():
    import ast

    from research_navigator.models.gateway import digest

    d = lib.snapshot()
    assert digest({k: v for k, v in d.items() if k != "hash"}) == d["hash"]
    for rule in d["rules"]:
        filename, fn = rule["implementation"].split(":")
        assert fn in {
            x.name
            for x in ast.walk(ast.parse((lib.API / filename).read_text()))
            if isinstance(x, ast.FunctionDef)
        }
        assert (lib.ROOT / rule["test"]).is_file()
        assert rule["inputs"].keys() == set(rule["stages"])
        assert rule["code_hash"] == digest((lib.API / filename).read_text())
    s = project.initial("demo", "test", False)
    project.issue_run(s)
    lib.run(s, "ingest", "ingest", {"sources": s["sources"]}, [])
    prev = s["assurance_events"][0]
    project.issue_run(s)
    assert prev["run"] != s["run_id"] and prev["pin"] == s["run_history"][0]["catalogue"]
    assert len(s["assurance_catalogues"]) == 1
    with pytest.raises(ValueError):
        lib.require(s, "audit", "RA-012")


def test_combined_verdict_does_not_override_structural_failure():
    s = project.initial("demo", "test", False)
    data = {
        "complete": True,
        "audits": [
            {"auditor": a, "complete": True, "verdict": "pass"}
            for a in ["coherence", "style", "topology"]
        ],
        "findings": [
            {
                "auditor": "topology",
                "severity": "critical",
                "category": "disconnected",
                "claim_id": "c",
            }
        ],
        "blockers": ["broken citation"],
    }
    rows = {x["id"]: x for x in lib.run(s, "audit", "audit", data, [])}
    assert rows["RA-007"]["result"] == rows["RA-009"]["result"] == "fail"
    assert not s["approvals"]
    assert s["assurance_events"][0]["evidence"][0]["claim_id"] == "c"
    failed = lib.run(s, "audit", "audit", {}, [], error=True)
    assert all(x["result"] == "unknown" for x in failed)


def test_authenticated_replay_cannot_mutate_or_release(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from research_navigator.main import create_app

    monkeypatch.setenv("RN_OFFLINE", "1")
    with TestClient(create_app(tmp_path)) as client:
        endpoint = "/api/assurance/fixture"
        assert client.post(endpoint, json={"rules": []}).status_code == 401
        client.headers["Authorization"] = (
            "Bearer " + client.post("/api/session", json={"actor": "Alex"}).json()["token"]
        )
        before = client.get("/api/projects/demo").json()
        assert client.post(endpoint, json={"rules": ["RA-007"]}).status_code == 422
        data = client.post(endpoint, json={"rules": ["RA-012"]}).json()
        assert not data["releasable"] and data["physical_calls"] == 0
        assert set(data["rules"]) == {"RA-012"}
        after = client.get("/api/projects/demo").json()
        assert after["revision"] == before["revision"] and not after["approvals"]


def test_withheld_experiment_has_provenance_without_admission(monkeypatch):
    from research_navigator.workflow import experiment

    s = project.initial("demo", "Test", False)
    monkeypatch.setattr(experiment, "reviewed", lambda *_: {"decision": "withhold"})
    rows = lib.run(s, "experiment", "pilot", {"node": "pilot"}, [])
    row = next(row for row in rows if row["id"] == "RA-006")
    assert row["result"] == "pass" and "withhold" in row["reason"]
    assert not s["approvals"]


def test_insufficient_judge_with_finding_stays_unknown():
    s = project.initial("demo", "Test", False)
    rows = lib.run(
        s,
        "audit",
        "audit",
        {
            "audits": [{"auditor": "coherence", "complete": True, "verdict": "insufficient"}],
            "findings": [{"auditor": "coherence"}],
        },
        [],
    )
    assert next(row for row in rows if row["id"] == "RA-003")["result"] == "unknown"
