"""M9 T16 W18 R10–R12 · command boundary, privacy, provenance and phase separation."""

import json

import pytest
from fastapi.testclient import TestClient
from research_navigator import discovery_report
from research_navigator.main import create_app

IDEA = "Help first-time library users find books by offering topic suggestions."
ROW = "query,subject,found\nforest,habitat,true\nsea,,false\n"


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("RN_OFFLINE", "1")
    with TestClient(create_app(tmp_path)) as c:
        login(c, "Alex")
        yield c


def login(c, actor):
    token = c.post("/api/session", json={"actor": actor}).json()["token"]
    c.headers["Authorization"] = "Bearer " + token


def project(c, private=False):
    return c.post("/api/projects", json={"name": "Catalog study", "private": private}).json()


def send(c, s, op, status=200, **fields):
    r = c.post(
        "/api/projects/" + s["id"],
        json={"revision": s["revision"], "action": "discovery", "payload": {"op": op, **fields}},
    )
    assert r.status_code == status, r.text[:240]
    return r.json()


def start(c, private=False):
    return send(c, project(c, private), "brief", idea=IDEA)


def report(c):
    s = start(c)
    raw = discovery_report.example(s["discovery"]["id"])
    raw["studies"][1]["relation"] = "contradicts"
    raw["studies"][0]["reference"] = "10.1016/library.123"
    raw["studies"][1]["reference"] = "https://publisher.org/a"
    raw["datasets"][0]["reference"] = "https://publisher.org/data"
    return send(
        c, s, "import", raw=json.dumps(raw), provider="Claude", replace=False, permitted=True
    )


def test_brief_and_report_are_scoped_and_never_admitted_as_papers(api):
    s = start(api)
    v = s["discovery"]
    assert IDEA in v["prompt"] and v["id"] in v["prompt"]
    send(api, s, "import", raw="{}", provider="Claude", permitted=True, replace=False, status=422)
    send(
        api,
        s,
        "import",
        raw=json.dumps(discovery_report.example("wrong")),
        provider="Claude",
        permitted=True,
        replace=False,
        status=422,
    )
    t = report(api)
    assert not t["sources"] and not t["approvals"] and not t["question"]
    a = t["discovery_analysis"]
    assert a["counts"]["contradicts"] == 1 and not a["matched"]
    assert "first-time library visitors" in a["question"] and "search box alone" in a["question"]
    assert a["status"] == "unverified" and t["budget"] == 0
    for export in ("workflow", "trace", "checks"):
        res = api.get(f"/api/projects/{t['id']}/export/{export}")
        assert (
            res.status_code == 200 and "library visitors" not in res.text and IDEA not in res.text
        )


def test_pilot_requires_separate_authorization_and_admission(api):
    s = report(api)
    trial = {"dataset": 0, "minimum": 2, "content": ROW, "confirm": True, "permitted": True}
    send(api, s, "pilot", status=403, **trial)
    login(api, "Sam")
    send(api, s, "pilot", status=422, **(trial | {"confirm": False}))
    p = send(api, s, "pilot", **trial)
    assert "habitat" not in json.dumps(p) and p["discovery_analysis"]["status"] == "pending"
    attempt = p["discovery"]["attempts"][-1]
    assert attempt["result"]["complete"] == 1 and attempt["result"]["outcome"] == "insufficient"
    send(api, s, "pilot", status=409, **trial)
    send(api, p, "pilot", status=422, **trial)
    send(api, p, "brief", idea="Reset", replace=True, status=422)
    send(api, p, "admit", attempt="wrong", reason="Check", status=422)
    h = send(api, p, "admit", attempt=attempt["id"], reason="Insufficient complete rows.")
    assert h["discovery_analysis"]["status"] == "hold"
    assert p["discovery_analysis"]["question"] != h["discovery_analysis"]["question"]
    send(
        api,
        h,
        "use",
        question="Force use",
        fingerprint=h["discovery_analysis"]["fingerprint"],
        confirm=True,
        status=422,
    )
    newer = send(api, h, "pilot", **(trial | {"minimum": 1}))
    old = send(
        api,
        newer,
        "withhold",
        attempt=newer["discovery"]["attempts"][-1]["id"],
        reason="Keep the earlier limit.",
    )
    assert old["discovery_analysis"]["status"] == "hold"
    assert len(old["discovery"]["attempts"]) == 2
    assert old["decisions"] == s["decisions"] and not old["receipts"]
    assert (
        api.get(f"/api/projects/{s['id']}/history/{p['revision']}").json()["discovery_analysis"][
            "status"
        ]
        == "pending"
    )


def test_use_is_an_explicit_reviewer_handoff_only(api):
    s = report(api)
    a = s["discovery_analysis"]
    prompt = {"fingerprint": a["fingerprint"], "confirm": True, "question": a["question"]}
    send(api, s, "use", status=403, **prompt)
    login(api, "Sam")
    send(api, s, "use", status=422, **(prompt | {"fingerprint": "old"}))
    p = send(api, s, "pilot", dataset=0, minimum=1, content=ROW, confirm=True, permitted=True)
    send(api, p, "use", status=422, **prompt)
    v = send(api, p, "admit", attempt=p["discovery"]["attempts"][-1]["id"], reason="Enough rows.")
    assert v["discovery_analysis"]["status"] == "screened"
    send(api, v, "use", status=422, **prompt)
    a = v["discovery_analysis"]
    u = send(api, v, "use", fingerprint=a["fingerprint"], confirm=True, question=a["question"])
    assert u["question"] == a["question"] and u["limits"]["databases"]
    assert not u["sources"] and not u["results"] and not u["approvals"] and not u["running"]
    assert u["discovery_origin"]["fingerprint"] == a["fingerprint"]
    assert u["discovery_analysis"]["adopted"] and not u["receipts"]


def test_private_and_example_do_not_enable_public_or_scientific_output(api):
    s = start(api, True)
    assert IDEA not in s["discovery"]["prompt"]
    e = send(api, project(api), "example")
    assert e["discovery"]["example"]
    login(api, "Sam")
    send(
        api,
        e,
        "use",
        status=422,
        question="Adopt?",
        confirm=True,
        fingerprint=e["discovery_analysis"]["fingerprint"],
    )
    assert api.get(f"/api/projects/{s['id']}/export/trace").status_code == 422


def test_prompt_placeholders_cannot_be_used_as_real_sources(api):
    s = start(api)
    blank = discovery_report.example(s["discovery"]["id"])
    send(
        api,
        s,
        "import",
        raw=json.dumps(blank),
        provider="Other",
        replace=False,
        permitted=True,
        status=422,
    )


def test_prompt_redacts_after_becoming_private_and_on_reopen(api):
    import base64

    s = start(api)
    path = "/api/projects/" + s["id"]
    r = api.post(
        path,
        json={
            "revision": s["revision"],
            "action": "upload",
            "payload": {
                "filename": "private.txt",
                "metadata": {"title": "Private note", "private": True},
                "data": base64.b64encode(b"Restrictions apply to this controlled note.").decode(),
            },
        },
    )
    assert r.status_code == 200
    for snapshot in (r.json(), api.get(path).json()):
        assert snapshot["private"] and IDEA not in snapshot["discovery"]["prompt"]
        assert snapshot["discovery"]["idea"] == IDEA


def test_no_fixed_h2_for_an_adopted_general_question(api):
    s = report(api)
    login(api, "Sam")
    a = s["discovery_analysis"]
    v = send(api, s, "use", fingerprint=a["fingerprint"], confirm=True, question=a["question"])
    r = api.post(
        "/api/projects/" + v["id"],
        json={
            "revision": v["revision"],
            "action": "decisions",
            "payload": {"op": "propose", "cap": 128, "budget_ms": 10000},
        },
    )
    assert r.status_code == 422 and "Discovery" in r.json()["detail"]


def test_handoff_preserves_budget_and_never_truncates_comparison(api):
    s = report(api)
    login(api, "Sam")
    resource = {"tools": "CPU", "time": "7 days", "cost": "10 units", "effect": "0.03"}
    path = "/api/projects/" + s["id"]
    t = api.post(
        path,
        json={
            "revision": s["revision"],
            "action": "question",
            "payload": {"question": "Original", "limits": resource},
        },
    ).json()
    a = t["discovery_analysis"]
    adopted = send(
        api, t, "use", confirm=True, question=a["question"], fingerprint=a["fingerprint"]
    )
    assert resource.items() <= adopted["limits"].items()
    long = adopted["discovery"]["report"]
    long["proposal"]["intervention"] = "A" * 4000
    send(
        api,
        adopted,
        "import",
        raw=json.dumps(long),
        provider="ChatGPT",
        permitted=True,
        replace=True,
        status=422,
    )


def test_mismatch_points_to_the_authorised_matching_project_without_rebinding(api):
    first = report(api)
    second = start(api)
    raw = json.dumps(first["discovery"]["report"])
    err = send(api, second, "import", raw=raw, provider="ChatGPT", permitted=True, status=422)
    assert first["name"] in err["detail"] and "already" in err["detail"]
    assert first["discovery"]["id"][:8] in err["detail"]
    assert "catalog." not in err["detail"]
    for saved in (first, second):
        assert api.get("/api/projects/" + saved["id"]).json()["revision"] == saved["revision"]
    # No cross-project hints when this user no longer has membership.
    with api.app.state.service.store.connection(True) as db:
        db.execute("DELETE FROM members WHERE project=? AND actor='Alex'", (first["id"],))
    err = send(api, second, "import", raw=raw, provider="ChatGPT", permitted=True, status=422)
    assert first["name"] not in err["detail"] and "different brief" in err["detail"]


def test_report_question_is_short_and_full_design_survives_handoff(api):
    s = report(api)
    r = s["discovery"]["report"]
    question = "With one label per class, do selected cues beat the baseline by over 2 points?"
    r["proposal"].update(
        population="Satellite tiles. " + "Study region. " * 75,
        intervention=question + " " + "Extra detail. " * 99,
        comparator="All features. " + "More protocol. " * 72,
        condition="Geographic split. " * 100,
        outcome="Balanced accuracy. " * 120,
    )
    t = send(api, s, "import", raw=json.dumps(r), provider="ChatGPT", permitted=True, replace=True)
    a = t["discovery_analysis"]
    assert question in a["question"] and len(a["question"]) < 500
    assert "Satellite tiles" in a["hypothesis"] and "Extra detail" not in a["hypothesis"]
    assert t["discovery"]["report"]["proposal"]["condition"] == r["proposal"]["condition"].strip()
    login(api, "Sam")
    u = send(api, t, "use", fingerprint=a["fingerprint"], question=a["question"], confirm=True)
    assert u["limits"]["outcome"] == r["proposal"]["outcome"].strip()
    assert "More protocol." in u["limits"]["comparison"]


def test_reviewable_author_draft_is_not_an_adoption(api):
    s = report(api)
    key = s["discovery_analysis"]["fingerprint"]
    q = "Can a shorter search help first-time visitors?"
    for bad in ("", "x" * 1001):
        send(api, s, "draft", fingerprint=key, question=bad, status=422)
    t = send(api, s, "draft", fingerprint=key, question=q)
    assert not t["approvals"] and not t["question"] and not t["discovery_analysis"]["adopted"]
    assert t["discovery_analysis"]["question"] == q
    assert t["discovery"]["report"] == s["discovery"]["report"]
    login(api, "Sam")
    send(api, t, "use", fingerprint=key, question=q, confirm=True, status=422)
    p = send(api, t, "pilot", dataset=0, minimum=2, content=ROW, confirm=True, permitted=True)
    a = send(api, p, "admit", attempt=p["discovery"]["attempts"][-1]["id"], reason="Shortfall")
    assert a["discovery_analysis"]["status"] == "hold"
    assert a["discovery_analysis"]["question"] != q
    send(
        api, a, "draft", fingerprint=a["discovery_analysis"]["fingerprint"], question=q, status=422
    )


def test_image_sample_is_reviewed_separately_and_no_data_is_persisted(api):
    import base64

    s = report(api)
    r = s["discovery"]["report"]
    r["datasets"][0].update(name="EuroSAT multispectral images", fields=[])
    t = send(api, s, "import", raw=json.dumps(r), provider="ChatGPT", permitted=True, replace=True)
    encoded = base64.b64encode(b"invalid-private-file").decode()
    fields = {"dataset": 0, "minimum": 1, "content": [encoded], "confirm": True, "permitted": True}
    send(api, t, "images", status=403, **fields)
    login(api, "Sam")
    for permission in ("confirm", "permitted"):
        send(api, t, "images", status=422, **(fields | {permission: False}))
    k = send(api, t, "images", **fields)
    assert encoded not in json.dumps(k)
    attempt = k["discovery"]["attempts"][-1]
    assert k["discovery_analysis"]["status"] == "pending"
    assert attempt["result"]["complete"] == 0 and attempt["result"]["kind"] == "geotiff"
    assert attempt["authorization"]["kind"] == "geotiff"
    v = send(api, k, "admit", attempt=attempt["id"], reason="Image unreadable")
    assert v["discovery_analysis"]["status"] == "hold"
    assert "GeoTIFF" in v["discovery_analysis"]["question"]
    assert v["decisions"] == s["decisions"] and not v["approvals"]
