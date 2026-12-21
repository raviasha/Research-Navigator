from research_navigator.evaluation import hypotheses as h
from research_navigator.evaluation import researcher as r


def test_blind_researcher():
    calls = []

    def ask(route, task, prompt, data):
        calls.append((route, task, data))
        if task == "m37_question":
            return {"question": "Why this metric?", "prior": "open", "reason": "Metric unclear."}
        if task == "m37_answer":
            return {"source": "S1", "quote": "unknown", "answer": "Insufficient data"}
        if task == "m37_close":
            return {"status": "open", "reason": "Check metric."}
        if task == "m34_grade":
            assert set(data) == {"statement", "sources", "proposal"}
            return dict.fromkeys(h.W, 1) | {"reason": "unclear"}
        assert route == "mini" or prompt == h.WRITE
        return dict.fromkeys(h.FIELDS, "text") | {"statement": str(len(calls))}

    result = r.run({"statement": "why", "sources": {"S1": "text", "S2": "text"}}, ask)
    assert [t for route, t, d in calls if route == "frontier"] == ["m34_write"] + [
        "m37_question"
    ] * 5 + ["m37_close"]
    assert result["C"]["close"]["status"] == "open"
    assert not result["B"]["turns"][0]["anchored"]
    assert all(len(v["grades"]) == 2 for v in result.values())


def test_protocol_and_catalogue():
    from research_navigator.assurance.catalogue import snapshot
    from research_navigator.evaluation.researcher_trial import design

    d = design()
    assert d["human_approval"] is False and d["weights"] == h.W
    assert len([a for a in snapshot()["rules"] if "researcher_trial" in a["stages"]]) == 3


def test_reject_incomplete_and_changed(tmp_path, monkeypatch):
    import pytest
    from research_navigator.evaluation.researcher_trial import design, trial

    with pytest.raises(ValueError, match="Incomplete"):
        r.summary([])
    p = tmp_path / "private"
    p.write_text("[]")
    with pytest.raises(ValueError, match="Unexpected public"):
        trial(p, tmp_path, tmp_path)
    monkeypatch.setattr(h, "JUDGE", "new criteria")
    with pytest.raises(ValueError, match="Changed"):
        design()


def test_four_arm_packet(tmp_path):
    import json

    from research_navigator.evaluation import hypothesis_report, packets

    hypothesis_report.blind(
        [{"question": "?", "papers": []}],
        [{"arms": {k: {"statement": "x"} for k in "ABCD"}}],
        tmp_path / "blind",
        "pin",
        arms="ABCD",
    )
    mapping = json.loads((tmp_path / "blind/coordinator.json").read_text())
    assert mapping["planned"] == 4
    reviews = [
        {
            "id": p["id"],
            "reviewer": str(i),
            "items": {
                key: {"marks": dict.fromkeys(h.W, 2), "reason": "ok", "unsupported": False}
                for key in p["keys"]
            },
        }
        for i, p in enumerate(mapping["mapping"])
    ]
    assert packets.score(mapping, reviews)["summary"]["D discovery"]["assessed"] == 1


def test_matched_controlled_gateway_and_replay(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace as ns

    import pytest
    from research_navigator.evaluation import researcher_trial as rt

    g = rt.g
    for k in ("SNAPSHOTS", "MODELS", "RATES"):
        monkeypatch.setattr(g, k, getattr(g, k).copy())
    monkeypatch.setattr(g, "MAX_APPROVED_USD", 43)
    (tmp_path / "approved-total-usd").write_text("43")
    gw = g.Gateway(tmp_path)
    monkeypatch.setenv("RN_OFFLINE", "0")
    monkeypatch.setenv("RN_ENABLE_OPENAI", "1")
    monkeypatch.setattr(g.access, "key", lambda: "fixture")
    monkeypatch.setattr(
        rt.t,
        "corpus",
        lambda *args: [{"question": "Test", "papers": [{"abstract": "text"}] * 2}] * 10,
    )
    n = []

    def stub(self, **kwargs):
        n.append(1)
        schema = kwargs["response_format"]["json_schema"]["schema"]
        props = schema["properties"]
        data = {
            k: (1 if v["type"] == "integer" else v.get("enum", ["text"])[0])
            for k, v in props.items()
        }
        if "statement" in data:
            data["statement"] = str(len(n))
        return ns(
            model=kwargs["model"].split("/")[-1],
            usage=ns(prompt_tokens=100, completion_tokens=50),
            choices=[ns(message=ns(content=json.dumps(data)))],
        )

    monkeypatch.setattr(g.Gateway, "_complete", stub)
    out = tmp_path / "trial"
    result = rt.trial(None, out, tmp_path, workers=1)
    assert result["calls"] == 340 and result["means"] == dict.fromkeys("ABCD", 50)
    assert result["usd"] == pytest.approx(gw.total())
    monkeypatch.setenv("RN_OFFLINE", "1")
    assert rt.trial(None, out, tmp_path, replay=True) == result and len(n) == 340
    from research_navigator.evaluation.researcher_report import export

    export(None, out, tmp_path, tmp_path / "review")
    assert len(rt.load(tmp_path / "review/public.json")["result"]["topics"]) == 10
    roles = rt.load(tmp_path / "review/public.json")["result"]["roles"]
    assert rt.load(tmp_path / "review/public.json")["result"]["topics"][0]["reviews"][0][
        "changed"
    ] == ["statement"]
    assert sum(x["count"] for x in roles) == 340
    assert {(x["arm"], x["task"], x["count"]) for x in roles if x["model"] == rt.ASTRA} == {
        ("C", "m37_question", 50),
        ("C", "m37_close", 10),
        ("D", "m34_write", 10),
    }
    assert "Astra" in (tmp_path / "review/Report.html").read_text()
    assert len(n) == 340
    p = out / "0-00.json"
    data = rt.load(p)
    data["answer"]["statement"] = "changed"
    p.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Receipt mismatch"):
        rt.trial(None, out, tmp_path, replay=True)
