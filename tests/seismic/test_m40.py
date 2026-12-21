import pytest
from research_navigator.evaluation import funding as f
from research_navigator.evaluation import hypotheses as h


def test_roles():
    for task in ("m34_write", "response_patch", "response_verify", "m40_evidence"):
        f.validate_role("mini", task)
        with pytest.raises(ValueError):
            f.validate_role("frontier", task)
    for task in ("m34_grade", "m40_fund", "m37_question", "m37_close"):
        f.validate_role("frontier", task)
        with pytest.raises(ValueError):
            f.validate_role("mini", task)


def test_order_and_blinding():
    case = {"statement": "q", "sources": {"S1": "example", "S2": "example", "E1": "example"}}
    proposals = {k: dict.fromkeys(h.FIELDS, k) for k in "AN"}
    calls = []

    def ask(route, task, prompt, data):
        assert route == "frontier"
        calls.append(data)
        if task == "m34_grade":
            assert set(data) == {"statement", "sources", "proposal"}
            return dict.fromkeys(h.W, 1) | {"reason": "unresolved"}
        assert set(data) == {"statement", "sources", "X", "Y"}
        return {"choice": "X", "reason": "Specific comparator", "concern": "Scale"}

    result = f.judge(case, proposals, ask, False)
    assert len(calls) == 6 and calls[-1]["X"] == calls[-2]["Y"]
    assert result["preference"] == "split"
    calls.clear()
    same = f.judge(case, {"A": proposals["A"], "N": proposals["A"]}, ask, True)
    assert same["preference"] == "identical" and len(calls) == 2


def test_ceiling_and_schema(tmp_path):
    from research_navigator.models.format import output
    from research_navigator.models.gateway import Gateway

    (tmp_path / "approved-total-usd").write_text("49")
    assert Gateway(tmp_path).limit == 49
    assert output("m40_fund", {}, hosted=True)["properties"]["choice"]["enum"] == [
        "X",
        "Y",
        "tie",
        "neither",
    ]
    assert output("m40_evidence", {"sources": {"S1": "test", "E1": "extra"}}, hosted=True)[
        "required"
    ] == ["E1"]


def test_catalogue_and_protocol():
    from research_navigator.assurance.catalogue import snapshot

    rules = {r["id"] for r in snapshot()["rules"] if "funding" in r["stages"]}
    assert rules == set(f.design(f.EVIDENCE)["rules"])
    with pytest.raises(ValueError):
        f.design("unmatched")


def test_full_dialogue():
    case = {
        "statement": "Forecasts",
        "sources": {"S1": "text", "S2": "text", "E1": "calibration controls"},
    }
    calls = []

    def ask(route, task, prompt, data):
        f.validate_role(route, task)
        calls.append(task)
        if task == "m34_write":
            return dict.fromkeys(h.FIELDS, "text")
        if task == "m40_evidence":
            return {"E1": {"choice": "limits", "quote": "fake", "reason": "limitation"}}
        if task in ("m37_question", "m40_follow"):
            return {"question": "Which endpoint?", "reason": "ambiguous", "prior": "open"}
        if task == "m37_answer":
            assert data["evidence_review"] == {}
            return {"answer": "More evidence needed.", "quote": "", "source": "neither"}
        if task == "objection_plan":
            return {
                k: {
                    "action": "human",
                    "reason": "Unknown",
                    "request": "Which endpoint?",
                    "field": "test",
                }
                for k in data["criticisms"]
            }
        if task == "response_verify":
            return {"decisions": {}, "losses": []}
        if task == "m37_close":
            return {"status": "open", "reason": "Need decision."}
        if task == "m34_grade":
            return dict.fromkeys(h.W, 1) | {"reason": "limitations"}
        pytest.fail(task)

    row = f.run(case, ask, True)
    assert len(row["pending"]) == 6 and calls.count("m40_follow") == 1
    assert row["preference"] == "identical"
    assert f.summary([row] * 10)["votes"]["identical"] == 10
    with pytest.raises(ValueError):
        f.summary([row])


def test_cost_roles():
    from research_navigator.evaluation.funding_report import cost_role

    assert cost_role("m34_write") == "shared"
    assert cost_role("m37_question") == "researcher"
    assert cost_role("response_verify") == "workflow"
    assert cost_role("m40_fund") == "evaluation"
    assert cost_role("m34_grade") == "evaluation"


@pytest.mark.parametrize(
    "repairing,competing,classified,individual,guided",
    [
        (False, False, False, False, False),
        (True, False, False, False, False),
        (True, True, False, False, False),
        (True, True, True, False, False),
        (True, True, True, True, False),
        (True, True, True, True, True),
    ],
)
def test_two_way_offline(
    tmp_path, monkeypatch, repairing, competing, classified, individual, guided
):
    import json
    from types import SimpleNamespace as ns

    import pytest
    from research_navigator.evaluation import researcher_trial as rt
    from research_navigator.evaluation.funding_report import export

    g = rt.g
    for key in ("MODELS", "SNAPSHOTS", "RATES"):
        monkeypatch.setattr(g, key, getattr(g, key).copy())
    (tmp_path / "approved-total-usd").write_text("49")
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
    monkeypatch.setattr(f, "EVIDENCE", g.digest(packet))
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
        if list(props) == ["conclusion"]:
            result["conclusion"] = "Changed conclusion"
        if "statement" in props:
            result["statement"] = str(len(calls))
        if competing:
            if "quote1" in props:
                result.update(
                    quote1="text",
                    quote2="text",
                    conclusion="supported",
                    hypothesis="higher recall",
                    falsifier="if lower",
                )
            if "findings" in props:
                result.update(quote="forecast", source="E1")
            if "verdict" in props:
                result.update(quote="text", source="S1", verdict="clear")
            if "hypothesis" in props and "statement" not in props:
                result["hypothesis"] = "lower error in rare classes"
                result["falsifier"] = "if recall declines"
            if "options" in data:
                for k, opt in data["options"].items():
                    result[k]["merit"] = 8 if opt["hypothesis"].startswith("lower") else 3
        if guided and "refutes" in props:
            proposal = data["proposal"]
            result.update(
                direction="lower" if "lower" in proposal["hypothesis"] else "higher",
                comparator=proposal["test"],
                outcome=proposal["hypothesis"].split()[1],
                signal=proposal["hypothesis"].split()[0],
                refutation=proposal["falsifier"],
                refutes=True,
            )
        if "bounded_novelty" in props:
            assert set(data) == {"sources", "proposal", "statement"}
            if individual and model == "gpt-4o-mini":
                if data["proposal"]["hypothesis"].startswith("lower"):
                    result["testability"] = 2
                    if guided:
                        result["anchors"]["testability"] = data["proposal"]["test"]
            else:
                assert model == "gpt-6.3-astra"
        return ns(
            model=model,
            usage=ns(prompt_tokens=10, completion_tokens=5),
            choices=[ns(message=ns(content=json.dumps(result)))],
        )

    monkeypatch.setattr(g.Gateway, "_complete", stub)
    out = tmp_path / "trial"
    report = rt.trial(
        None,
        out,
        tmp_path,
        workers=1,
        pool=path,
        two_way=True,
        repairing=repairing,
        competing=competing,
        classified=classified,
        individual=individual,
        guided=guided,
    )
    assert report["calls"] == len(calls) and report["usd"] == pytest.approx(gw.total())
    assert report["means"] == dict.fromkeys("AN", 50)
    monkeypatch.setenv("RN_OFFLINE", "1")
    export(None, path, out, tmp_path, tmp_path / "export")
    assert len(calls) == report["calls"]
    assert (
        "forecast calibration controls" in (tmp_path / "export/blind/reviewer-1.html").read_text()
    )
    if competing:
        packet = rt.load(tmp_path / "export/Alternatives.json")
        assert len(packet) == 10 and all(t["final"] for t in packet)
        if guided:
            assert all(
                o["questions"] and not o["prediction"]["missing"]
                for t in packet
                for o in t["options"]
            )
        if individual:
            assert all(t["options"][1]["decision"] == "improved" for t in packet)
            assert all(
                o["proposal"]["conclusion"] == "supported" for t in packet for o in t["options"]
            )
        else:
            assert all(t["options"][1]["reviews"] for t in packet)
    assert report["votes"]["split"] == 10
    assert "Astra" in (tmp_path / "export/Report.html").read_text()
    assert rt.load(tmp_path / "export/public.json")["result"]["counts"]["m40_fund"] == 20
