import pytest
from research_navigator.models import gateway
from research_navigator.workflow import project
from test_m50 import act, state


def test_manual():
    s = state()
    with pytest.raises(ValueError):
        act(s, assistant="manual")
    s["private"] = False
    act(s, assistant="manual")
    row = s["rounds"][-1]
    assert (
        row["brief"] in row["prompts"]["chatgpt"]
        and row["evidence"][0]["id"] in row["prompts"]["chatgpt"]
    )
    with pytest.raises(ValueError):
        act(s, "hold", path="reply", brief="wrong", raw="wrong: answer", permitted=True)
    act(s, "hold", path="reply", brief=row["brief"], raw=row["brief"] + "\nAnswer", permitted=True)
    assert s["rounds"][-1]["unverified_reply"].endswith("Answer") and not s["approvals"]


def test_route(monkeypatch):
    s = state()
    with pytest.raises(ValueError):
        act(s, assistant="frontier", confirm_hosted=True)
    monkeypatch.setattr(gateway, "installed", lambda: ["tiny:1"])
    with pytest.raises(ValueError):
        act(s, assistant="local", local_model="missing:1")
    project.apply(
        s, "Sam", "route", {"id": "ingest", "route": "local", "local_model": "tiny:1"}, None, True
    )
    assert s["nodes"][0]["local_model"] == "tiny:1" and "ingest" not in s["results"]


def test_hosted_requires_consent_and_routes(monkeypatch, tmp_path):
    from research_navigator.main import Service
    from research_navigator.models import access

    s = state()
    s["private"] = False
    s["mode"] = "live"
    monkeypatch.setattr(access, "key", lambda: "test-only")
    p = {
        "id": "ingest",
        "choice": "question",
        "reason": "What is known?",
        "version": gateway.digest(s["results"]["ingest"]),
        "passage_id": s["sources"][0]["passages"][0]["id"],
        "assistant": "specialist",
    }
    with pytest.raises(ValueError):
        project.apply(s, "Sam", "review_round", p, None, False)
    p["confirm_hosted"] = True
    with pytest.raises(ValueError):
        project.apply(s, "Sam", "review_round", p, None, True)
    project.apply(s, "Sam", "review_round", p, None, False)
    svc = Service(tmp_path)
    svc.offline = False
    seen = []

    def ask(route, task, system, data, private, receipts):
        seen.append((route, task, private))
        return {"answer": "Test only", "source": "E0"}

    monkeypatch.setattr(svc.gateway, "ask", ask)
    monkeypatch.setattr(svc.store, "load", lambda *_: s)
    monkeypatch.setattr(svc.store, "save", lambda *_: None)
    from copy import deepcopy

    changed = deepcopy(s)
    changed["private"] = True
    monkeypatch.setattr(svc.store, "load", lambda *_: changed)
    svc.answer_stage(s["id"], "Sam", s)
    assert not seen
    monkeypatch.setattr(svc.store, "load", lambda *_: s)
    svc.answer_stage(s["id"], "Sam", s)
    assert seen == [("specialist", "m50_answer", False)] and s["rounds"][-1]["actor"] == "OpenAI"


def test_no_cloud_aliases(monkeypatch):
    import httpx

    def fake(self, url):
        assert url.startswith("http://127.0.0.1:")
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json={
                "models": [
                    {"name": n, "size": 42, "details": {"format": "gguf"}}
                    for n in ("tiny:1", "demo:cloud", "../other", "remote/cloud")
                ]
            },
        )

    monkeypatch.setattr(httpx.Client, "get", fake)
    assert gateway.installed() == ["tiny:1"]
