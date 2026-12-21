from research_navigator.evidence import adaptive as a


def test_adaptive_holds_and_exclusions():
    docs = [
        {
            "id": "P1",
            "version": "1",
            "passages": [
                {"id": "a", "text": "forecast calibration in unseen regions"},
                {"id": "b", "text": "forecast calibration missing", "rejected": True},
                {"id": "c", "text": "forecast calibration controls across seeds"},
            ],
        }
    ]
    result = a.retrieve(
        docs,
        {"q": "forecast calibration", "other": "ophthalmic surgery"},
        {"a": "forecast calibration in unseen regions"},
    )
    assert [p["id"] for p in result["selected"]] == ["c"]
    assert "other" in result["unmatched"]
    assert not result["approved"]
    docs[0]["excluded"] = True
    assert a.retrieve(docs, {"q": "forecast calibration"}, {})["selected"] == []


def test_match_and_blinding():
    from research_navigator.evaluation import hypotheses as h
    from research_navigator.evaluation import researcher as r

    calls = []

    def ask(route, task, prompt, data):
        calls.append((route, task))
        assert data["sources"] == case["sources"]
        if task == "m37_question":
            return {"question": "Which control?", "reason": "Need data", "prior": "open"}
        if task == "m37_answer":
            return {"answer": "Need evidence", "quote": "secondary result", "source": "E1"}
        if task == "m37_close":
            return {"reason": "Still open", "status": "open"}
        if task == "objection_plan":
            return {
                k: {
                    "field": "test",
                    "action": "literature",
                    "reason": "Missing",
                    "request": "Matched trials",
                }
                for k in data["criticisms"]
            }
        if task == "response_verify":
            assert route == "specialist" and "history" not in data
            return {"decisions": {}, "losses": []}
        if task == "m34_grade":
            assert route == "specialist" and set(data) == {"statement", "proposal", "sources"}
            return dict.fromkeys(h.W, 1) | {"reason": "Needs work"}
        assert task == "m34_write"
        return dict.fromkeys(h.FIELDS, "text") | {"statement": route}

    case = {"statement": "Test", "sources": {"S1": "text", "S2": "text", "E1": "secondary result"}}
    rows = r.run(case, ask, actions=True, independent=True)
    assert rows["C"]["turns"][0]["anchored"]
    assert calls.count(("specialist", "m34_grade")) == 4
    assert all(len(rows[k]["resolution"]["pending"]) == 5 for k in "BC")
    assert calls.count(("frontier", "m34_write")) == 1


def test_followup_and_private_route():
    import pytest
    from research_navigator.evaluation.adaptive_trial import validate_role
    from research_navigator.workflow import team

    q = a.followup_queries(
        {
            "question": "Scope",
            "prior_question": {
                "responses": {
                    "pending": ["q"],
                    "rows": {"q": {"criticism": "Missing", "request": "Find trials"}},
                }
            },
        }
    )
    assert q == {"reviewer": "Scope", "q": "Missing Find trials"}
    assert team.route("response_verify", "local", "specialist", True) == "local"
    for task, route in [
        ("response_verify", "mini"),
        ("m34_grade", "frontier"),
        ("m37_answer", "specialist"),
    ]:
        with pytest.raises(ValueError):
            validate_role(route, task)
    validate_role("specialist", "m34_grade")


def test_no_unreviewed_corpus(tmp_path):
    import pytest
    from research_navigator.evaluation.adaptive_trial import frozen

    path = tmp_path / "pool.json"
    path.write_text("[{}," + "{}," * 8 + "{}]")
    with pytest.raises(ValueError, match="snapshot"):
        frozen(path, tmp_path)
    (tmp_path / "m39-approved-evidence.sha256").write_text("changed")
    with pytest.raises(ValueError, match="snapshot"):
        frozen(path, tmp_path)


def test_rules():
    from research_navigator.assurance.catalogue import snapshot

    assert {r["id"] for r in snapshot()["rules"] if "adaptive" in r["stages"]} == {
        "RA-037",
        "RA-038",
        "RA-039",
    }


def test_four_way_offline(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace as ns

    import pytest
    from research_navigator.evaluation import researcher_trial as rt
    from research_navigator.evaluation.researcher_report import export

    g = rt.g
    for key in ("MODELS", "SNAPSHOTS", "RATES"):
        monkeypatch.setattr(g, key, getattr(g, key).copy())
    (tmp_path / "approved-total-usd").write_text("43")
    gw = g.Gateway(tmp_path)
    monkeypatch.setenv("RN_OFFLINE", "0")
    monkeypatch.setenv("RN_ENABLE_OPENAI", "1")
    monkeypatch.setattr(g.access, "key", lambda: "fixture")
    topics = [{"question": "Coverage?", "papers": [{"abstract": "text"}] * 2}] * 10
    monkeypatch.setattr(rt.t, "corpus", lambda *args: topics)
    docs = [
        {
            "id": str(i),
            "version": "1",
            "url": "local",
            "title": "Title",
            "passages": [
                {
                    "source_id": str(i),
                    "id": str(i),
                    "text": "forecast calibration controls",
                    "locator": "page one",
                }
            ],
        }
        for i in range(20)
    ]
    packet = rt.ad.prepare(topics, docs, [{"Q": "forecast calibration"}] * 10)
    path = tmp_path / "pool.json"
    rt.t.record(path, packet)
    (tmp_path / "m39-approved-evidence.sha256").write_text(g.digest(packet))
    calls = []

    def stub(self, **kw):
        data = json.loads(kw["messages"][1]["content"])
        assert "E1" in data["sources"]
        props = kw["response_format"]["json_schema"]["schema"]["properties"]

        def response(v):
            if v["type"] == "object":
                return {k: response(x) for k, x in v["properties"].items()}
            if v["type"] == "array":
                return []
            if v["type"] == "integer":
                return 1
            return v.get("enum", ["example"])[0]

        result = {k: response(v) for k, v in props.items()}
        model = kw["model"].split("/")[-1]
        calls.append(model)
        if "statement" in props:
            result["statement"] = str(len(calls))
        if "bounded_novelty" in props:
            assert model == "gpt-4.1" and set(data) == {"sources", "proposal", "statement"}
        return ns(
            model=model,
            usage=ns(prompt_tokens=10, completion_tokens=5),
            choices=[ns(message=ns(content=json.dumps(result)))],
        )

    monkeypatch.setattr(g.Gateway, "_complete", stub)
    out = tmp_path / "trial"
    report = rt.trial(None, out, tmp_path, workers=1, pool=path)
    assert report["calls"] == len(calls) and report["usd"] == pytest.approx(gw.total())
    assert report["means"] == dict.fromkeys("ABCD", 50)
    monkeypatch.setenv("RN_OFFLINE", "1")
    export(None, out, tmp_path, tmp_path / "export", path)
    assert len(calls) == report["calls"]
    assert (
        "forecast calibration controls" in (tmp_path / "export/blind/reviewer-1.html").read_text()
    )
    assert (tmp_path / "export/Report.html").read_text().count("<h4>Q") == 100
    assert "GPT-4.1" in (tmp_path / "export/Report.html").read_text()


def test_separate_evaluator_and_privacy():
    import pytest
    from research_navigator.workflow import team

    state = {"team_route": "frontier", "evaluation_route": "local", "private": False}
    assert team.dispatch(state, "response_verify", "specialist") == "local"
    assert team.dispatch(state, "team_challenge", "specialist") == "frontier"
    state["evaluation_route"] = "specialist"
    with pytest.raises(ValueError):
        team.dispatch(state, "team_evaluate", "specialist")
    state["private"] = True
    assert team.dispatch(state, "team_evaluate", "specialist") == "local"


def test_search_requires_approved_matrix():
    from research_navigator import evidence

    docs = [
        {**evidence.ingest(f"doc{i}.txt", s, {}), "resolution": "checked"}
        for i, s in enumerate([b"Training reduced time.", b"Forecast calibration declined."])
    ]
    parts = {k: evidence.generate(k, docs, "Training", {}, None) for k in ("matrix", "graph")}
    parts["followup_queries"] = {"Q": "forecast calibration"}
    draft = evidence.generate("synthesis", docs, "Training", parts, None)
    assert draft["retrieval"][-1]["matched_queries"] == ["Q"]
    unreviewed = {
        k: evidence.generate(k, docs[:1], "Training", {}, None) for k in ("matrix", "graph")
    }
    unreviewed["followup_queries"] = parts["followup_queries"]
    import pytest

    with pytest.raises(ValueError, match="Reconcile"):
        evidence.generate("synthesis", docs, "Training", unreviewed, None)


def test_configuration_persists_selected_roles():
    from research_navigator.workflow import project, rounds

    s = project.initial("demo", "Test", False)
    for node in s["nodes"]:
        if node["kind"] == "synthesis":
            node["route"] = "frontier"
    rounds.apply(
        s,
        "Alex",
        "review_start",
        {
            "team_route": "specialist",
            "evaluation_route": "local",
            "track_criticisms": True,
            "adaptive_search": True,
        },
    )
    assert s["adaptive_search"] and s["evaluation_route"] == "local"
