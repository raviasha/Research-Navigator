"""M11 · V01–V03 · T18. External section review is separate from workflow sign-off."""

import json
import time
from threading import Event

import pytest
from fastapi.testclient import TestClient
from research_navigator import evidence
from research_navigator.main import create_app
from research_navigator.workflow import project

TEXT = (
    "  Final answer accuracy rose to 68.3% [1]. Another result is contested (Wu, 2025).\n"
    "Code: https://github.com/org/research/tree/abc.  "
)
SOURCE = "Table 9 reports session Recall@5 at 68.3% for BM25.\n\nOther result."
IMPORT = {"title": "External report", "text": TEXT, "permitted": True}


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("RN_OFFLINE", "1")
    with TestClient(create_app(tmp_path)) as c:
        login(c, "Alex")
        yield c


def login(c, name):
    token = c.post("/api/session", json={"actor": name}).json()["token"]
    c.headers["Authorization"] = "Bearer " + token


def action(c, s, command, status=200, **payload):
    r = c.post(
        "/api/projects/" + s["id"],
        json={"action": command, "revision": s["revision"], "payload": payload},
    )
    assert r.status_code == status, r.text[:300]
    return r.json()


def make(c, gate=False, source=SOURCE):
    s = c.post("/api/projects", json={"name": "Review only", "private": True}).json()
    if not gate:
        return s
    # Model-free preparation of a separately reviewed source snapshot.
    store = c.app.state.service.store
    s = store.load(s["id"], "Sam")
    doc = evidence.ingest("Source.txt", source.encode(), {"title": "Study", "private": True})
    doc.update(
        resolution={"actor": "Sam", "version": doc["version"], "evidence": "Checked locally"}
    )
    s.update(mode="live", sources=[doc], question="What metric was tested?")
    s["results"][project.ids(s, "ingest")[0]] = {"sources": [doc]}
    project.gate(s, "gateA", "Sam", {"reason": "Examined this source"})
    return store.save(s, "Sam", "Controlled admission")


def test_import_preserves_source_text_without_conferring_authority(api):
    s = make(api)
    for bad in ({"text": "x" * 12001}, {"permitted": False}, {"text": " "}, {"text": "\x00"}):
        action(api, s, "manuscript_import", 422, **(IMPORT | bad))
    v = action(api, s, "manuscript_import", **IMPORT)
    m = v["manuscript"]
    assert m["original"] == m["text"] == TEXT
    assert len(m["claims"]) == 3
    for c in m["claims"]:
        assert TEXT[c["start"] : c["end"]] == c["text"]
    assert m["claims"][0]["citations"] == ["[1]"]
    assert "(Wu, 2025)" in m["claims"][1]["citations"]
    assert m["repositories"] == ["https://github.com/org/research"]
    assert "No linked passage" in m["report"]
    assert not v["sources"] and not v["approvals"] and not v["receipts"]
    assert v["decisions"] == s["decisions"]
    assert "gateC" not in v["approvals"]
    action(api, v, "manuscript_import", 422, **IMPORT)
    action(api, s, "manuscript_import", 409, **IMPORT)
    action(api, v, "manuscript_audit", 403, confirm=True)
    login(api, "Sam")
    action(api, v, "manuscript_audit", 422, confirm=True)
    action(
        api,
        v,
        "manuscript_link",
        422,
        claim=m["claims"][0]["id"],
        passage="fake",
        relation="supports",
        reason="Review",
    )


def linked(c, raw=TEXT):
    v = action(c, make(c, gate=True), "manuscript_import", **(IMPORT | {"text": raw}))
    cid = v["manuscript"]["claims"][0]["id"]
    pid = v["sources"][0]["passages"][0]["id"]
    args = {
        "claim": cid,
        "passage": pid,
        "relation": "supports",
        "reason": "Compare the reported metric.",
    }
    result = action(c, v, "manuscript_search", claim=cid)
    assert result["manuscript"]["matches"]["rows"][0]["id"] == pid
    action(c, result, "manuscript_link", 403, **args)
    login(c, "Sam")
    action(c, result, "manuscript_link", 422, **(args | {"passage": "missing"}))
    return action(c, result, "manuscript_link", **args)


def test_mismatch_and_unmapped_claims_remain_visible_after_human_revision(api):
    v = linked(api)
    m = v["manuscript"]
    assert "category mismatch" in m["report"] and "No linked passage" in m["report"]
    newer = action(
        api,
        v,
        "manuscript_revise",
        text=TEXT.replace("Final answer accuracy", "Session Recall@5"),
        reason="Wrong measure",
    )
    n = newer["manuscript"]
    assert n["version"] != m["version"] and n["original"] == TEXT
    assert n["claims"][0]["id"] != m["claims"][0]["id"]
    assert not n["links"] and not n.get("audit")
    assert newer["approvals"] == v["approvals"]
    assert "Wrong measure" in n["report"]
    original = api.get(f"/api/projects/{v['id']}/history/{v['revision']}").json()
    assert original["manuscript"]["text"] == TEXT
    assert api.get(f"/api/projects/{v['id']}/export/report").status_code == 422


def test_self_evidence_and_stale_passages(api):
    original = action(api, make(api, True, TEXT), "manuscript_import", **IMPORT)
    login(api, "Sam")
    action(
        api,
        original,
        "manuscript_link",
        422,
        claim=original["manuscript"]["claims"][0]["id"],
        passage=original["sources"][0]["passages"][0]["id"],
        relation="supports",
        reason="Review",
    )
    login(api, "Alex")
    v = linked(api)
    invalid = action(api, v, "exclude", id=v["sources"][0]["id"])
    assert not invalid["manuscript"]["links"]
    assert "No linked passage" in invalid["manuscript"]["report"]
    action(api, invalid, "manuscript_audit", 422, confirm=True)


def wait(c, v):
    for _ in range(100):
        m = c.get("/api/projects/" + v["id"]).json()["manuscript"]
        if not m.get("running"):
            return m
        time.sleep(0.02)
    pytest.fail("Audit did not return")


def test_local_only_review_is_frozen_and_incomplete_is_visible(api, monkeypatch):
    v = linked(api, "Session Recall@5 was 68.3% (doi:10.1234/not-there).")
    assert "DOI" in v["manuscript"]["report"]
    seen = []

    def ask(route, task, system, payload, private, receipts):
        assert route == "local" and private
        seen.append((task, payload.copy()))
        receipts.append({"task": task, "id": task, "route": route})
        if task == "style":
            raise ValueError("Sensitive error body")
        return {
            "rationale": "Checked",
            "verdict": "supported" if task == "coherence" else "pass",
            "evidence_ids": [payload["passages"][0]["id"]],
            "findings": [],
        }

    monkeypatch.setattr(api.app.state.service.gateway, "ask", ask)
    action(api, v, "manuscript_audit", 422, confirm=False)
    started = action(api, v, "manuscript_audit", confirm=True)
    assert started["manuscript"]["running"]
    m = wait(api, v)
    assert [i[0] for i in seen] == ["coherence", "style", "topology"]
    assert seen[0][1] == seen[1][1] == seen[2][1]
    assert "Sensitive error body" not in json.dumps(m)
    assert m["audit"]["complete"] is False and len(m["audit"]["audits"]) == 3
    assert len(m["receipts"]) == 3 and "incomplete" in m["report"].lower()
    assert api.get("/api/projects/" + v["id"]).json()["budget"] == 0


def test_local_review_quarantines_late_results(api, monkeypatch):
    v = linked(api)
    ready, release = Event(), Event()
    sent = []

    def ask(route, task, system, payload, private, receipts):
        sent.append(task)
        ready.set()
        release.wait(2)
        raise ValueError

    monkeypatch.setattr(api.app.state.service.gateway, "ask", ask)
    started = action(api, v, "manuscript_audit", confirm=True)
    assert ready.wait(2)
    try:
        action(api, started, "exclude", id=v["sources"][0]["id"])
    finally:
        release.set()
    m = wait(api, v)
    assert sent == ["coherence"]
    assert not m["links"] and not m.get("audit")
    assert m["attempts"][-1]["status"] == "quarantined"


def test_reviewer_cannot_restore_outdated_pilot_credit_by_undoing_text(api):
    v = action(api, make(api), "manuscript_import", **IMPORT)
    login(api, "Sam")
    trial = action(
        api,
        v,
        "pilot_lab",
        op="run",
        scope="manuscript",
        target=v["manuscript"]["claims"][0]["id"],
        kind="paired",
        metric="Accuracy",
        minimum=3,
        direction="higher",
        margin=0,
        content="unit,baseline,variant\nunit-a,4,2\nunit-b,5,2\nunit-c,4,4\n",
        confirm=True,
        permitted=True,
        source="Controlled test",
    )
    receipt = trial["pilot_runs"][0]["id"]
    assert receipt not in trial["manuscript"]["report"]
    reviewed = action(api, trial, "pilot_lab", id=receipt, op="admit", reason="Different cohort")
    report = reviewed["manuscript"]["report"]
    assert receipt in report and "Different cohort" in report and "unit-b" not in report
    updated = action(api, reviewed, "manuscript_revise", text="A revised claim.", reason="Recheck")
    restored = action(
        api, updated, "manuscript_revise", text=TEXT, reason="Compare earlier wording"
    )
    assert receipt not in restored["manuscript"]["report"]
    assert receipt not in restored["lab"]["active"]


def test_repeated_passage_and_contrary_evidence_and_explicit_doi_mismatch(api):
    text = "Wu et al. (2025) report 68.3% for Recall@5 [1,2]. Another result is missing."
    v = linked(api, text)
    m = v["manuscript"]
    assert len(m["claims"]) == 2
    assert "multiple references" in m["report"]
    v = action(
        api,
        v,
        "manuscript_link",
        claim=m["claims"][1]["id"],
        passage=v["sources"][0]["passages"][0]["id"],
        relation="contradicts",
        reason="Conflicting observation",
    )
    assert "contradicts" in v["manuscript"]["report"]
    assert "disconnected" not in v["manuscript"]["report"]


def test_oversized_local_context_stays_visible_without_gateway_dispatch(api, monkeypatch):
    v = linked(api, "Recall@5 " + "word " * 1800)
    monkeypatch.setattr(
        api.app.state.service.gateway, "ask", lambda *_: pytest.fail("oversized dispatch")
    )
    action(api, v, "manuscript_audit", confirm=True)
    m = wait(api, v)
    assert m["attempts"][-1]["status"] == "incomplete"
    assert "context" in m["report"].lower() and "shorter" in m["report"].lower()


def test_local_judges_preserve_controlled_repair_and_reassess_human_edit(api, monkeypatch):
    v = linked(api, "BM25 [Copy link] session Recall@5 reached 68.3% [1].")

    def local(route, task, system, payload, private, receipts):
        claim = payload["draft"]["claims"][0]
        receipts.append({"id": task, "model": "stub", "route": "local", "task": task})
        flags = []
        if task == "style" and "[Copy link]" in claim["text"]:
            flags.append(
                {
                    "claim_id": claim["id"],
                    "category": "style",
                    "severity": "warning",
                    "rationale": "Copied link controls.",
                    "repair": {"before": "[Copy link] ", "after": ""},
                }
            )
        return {
            "verdict": "supported" if task == "coherence" else "flag" if flags else "pass",
            "rationale": "Controlled test",
            "evidence_ids": [claim["passage_id"]],
            "findings": flags,
        }

    monkeypatch.setattr(api.app.state.service.gateway, "ask", local)
    action(api, v, "manuscript_audit", confirm=True)
    first = wait(api, v)
    assert first["audit"]["complete"] and "AI · warning" in first["report"]
    assert first["text"] == first["original"] and first["audit"]["findings"]
    current = api.get("/api/projects/" + v["id"]).json()
    edited = action(
        api,
        current,
        "manuscript_revise",
        text=first["text"].replace("[Copy link] ", ""),
        reason="Accept suggested edit.",
    )
    assert not edited["manuscript"].get("audit")
    relinked = action(
        api,
        edited,
        "manuscript_link",
        claim=edited["manuscript"]["claims"][0]["id"],
        passage=v["sources"][0]["passages"][0]["id"],
        relation="supports",
        reason="Rechecked original source.",
    )
    action(api, relinked, "manuscript_audit", confirm=True)
    final = wait(api, v)
    assert first["audit"]["candidate_hash"] != final["audit"]["candidate_hash"]
    assert final["audit"]["complete"] and not final["audit"]["findings"]
    assert final["original"] == first["text"] and "AI · warning" not in final["report"]
    assert len(final["attempts"]) == 2
    assert api.get("/api/projects/" + v["id"]).json()["approvals"] == v["approvals"]


def test_manuscript_cannot_support_itself_after_rewrapping(api):
    text = TEXT.strip().replace("\n", "\n\n")
    original = action(api, make(api, True, text), "manuscript_import", **IMPORT)
    login(api, "Sam")
    action(
        api,
        original,
        "manuscript_link",
        422,
        claim=original["manuscript"]["claims"][0]["id"],
        passage=original["sources"][0]["passages"][0]["id"],
        relation="supports",
        reason="A copy with whitespace changes.",
    )


def test_redacted_local_download_hides_text_sources_and_notes(api):
    private = action(api, make(api), "manuscript_import", **IMPORT)
    assert not private["manuscript"].get("download")
    public = api.post("/api/projects", json={"name": "Private words", "private": False}).json()
    public = action(api, public, "manuscript_import", **IMPORT)
    login(api, "Sam")
    public = action(api, public, "manuscript_note", reason="Sensitive annotation")
    summary = public["manuscript"]["download"]
    assert "unmapped" in summary and "Sensitive" not in summary
    assert "External report" not in summary and "accuracy" not in summary
    assert "github.com" not in summary and "Private words" not in summary
    for key in ("trace", "workflow", "checks"):
        assert "External report" not in api.get(f"/api/projects/{public['id']}/export/{key}").text


@pytest.mark.parametrize(
    "citation",
    ["10.1145/3025453.3025912", "https://github.com/jmatejka/same-stats-different-graphs"],
)
def test_publication_requires_exact_citation_and_admitted_receipt_and_scope(
    api, monkeypatch, citation
):
    from research_navigator import pilot_lab

    monkeypatch.setattr(
        pilot_lab,
        "_published",
        lambda kind: {
            "verdict": "partial",
            "interpretation": "A test only.",
            "metric": "A controlled comparison.",
        },
    )
    text = "The graphs share their means. " + citation
    s = action(api, make(api), "manuscript_import", **(IMPORT | {"text": text}))
    login(api, "Sam")
    p = action(
        api,
        s,
        "pilot_lab",
        op="run",
        scope="publication",
        target="figure6",
        kind="reproduce",
        protocol=s["lab"]["hash"],
        confirm=True,
        permitted=True,
    )
    cid = s["manuscript"]["claims"][0]["id"]
    args = {
        "version": s["manuscript"]["version"],
        "claim": cid,
        "receipt": p["pilot_runs"][0]["id"],
        "reason": "Only the published means.",
        "confirm": True,
    }
    action(api, p, "manuscript_attach", 422, **args)
    ready = action(api, p, "pilot_lab", op="admit", id=args["receipt"], reason="Controlled review")
    for bad in [{"confirm": False}, {"version": "old"}, {"reason": " "}, {"claim": "not-here"}]:
        action(api, ready, "manuscript_attach", 422, **(args | bad))
    login(api, "Alex")
    action(api, ready, "manuscript_attach", 403, **args)
    login(api, "Sam")
    linked = action(api, ready, "manuscript_attach", **args)
    report = linked["manuscript"]["report"]
    assert "Figure 6" in report and "partial" in report and args["reason"] in report
    assert "No linked passage" in report and not linked["approvals"]
    new = action(api, linked, "manuscript_revise", text=text + "other", reason="Correction")
    action(api, new, "manuscript_attach", 422, **(args | {"version": new["manuscript"]["version"]}))
    assert args["receipt"] not in new["manuscript"]["report"]


def test_opt_in_local_manuscript_review_on_control(api):
    """T18. Opt-in model observation on an isolated, intentionally incorrect sentence."""
    import os
    from pathlib import Path

    if os.getenv("RN_TEST_MANUSCRIPT_LOCAL") != "1":
        pytest.skip("Local Qwen opt-in only")
    v = linked(api, "Final answer accuracy rose to 68.3% [1].")
    started = action(api, v, "manuscript_audit", confirm=True)
    deadline = time.monotonic() + 385
    while time.monotonic() < deadline:
        m = api.get("/api/projects/" + started["id"]).json()["manuscript"]
        if not m.get("running"):
            break
        time.sleep(0.3)
    evidence = Path(".local/phase2/verification")
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / ("control-" + v["id"] + ".json")).write_text(json.dumps(m, indent=2))
    assert not m.get("running") and len(m["receipts"]) == 3
    assert all(r["route"] == "local" and r["live"] for r in m["receipts"])
    assert m["audit"]["complete"]
    assert "category mismatch" in m["report"]
    assert [j["verdict"] for j in m["audit"]["audits"]] == ["category mismatch", "pass", "pass"]


def test_local_section_schema_protects_citations_and_allows_style_flags():
    from research_navigator.models.format import output

    data = {"section_review": True, "draft": {"claims": [{"id": "X", "text": "A result [12]."}]}}

    def repair():
        spec = output("style", data)["anyOf"][1]
        return spec["properties"]["findings"]["items"]["properties"]["repair"]

    assert repair() == {"type": "null"}
    data["draft"]["claims"][0]["text"] = "A result [Copy link] [12]."
    assert repair()["anyOf"][1]["properties"]["before"]["enum"] == ["[Copy link]"]
    assert repair()["anyOf"][1]["properties"]["after"]["const"] == ""
