"""M10 R13–R15 T17. Local fixtures only. Discovery stays separate from signed research."""

import json
from copy import deepcopy

import pytest
from research_navigator import discovery, discovery_report
from research_navigator.workflow import project

PROFILE = {"budget_usd": 10, "weeks": 2, "compute": "cpu", "collection": "existing"}


def send(s, op, actor="Sam", **fields):
    project.apply(s, actor, "discovery", {"op": op, **fields}, None, True)


def start():
    s = project.initial("local", "Comparison", False)
    send(s, "brief", idea="Explore catalog searches.")
    return s


def external(s, **fields):
    report = discovery_report.ranked_example(s["discovery"]["id"])
    for row in report["studies"] + report["datasets"]:
        row["reference"] = row["reference"].replace("example.invalid", "example.org")
    report.update(fields)
    return report


def load(s, r, replace=False):
    send(s, "import", provider="Other", permitted=True, replace=replace, raw=json.dumps(r))


def ranked(s):
    return {row["id"]: row for row in discovery.analysis(s)["ranking"]}


def test_prompt_requests_opportunity_ranked_by_literature_alone():
    s = start()
    prompt = discovery.prompt(s)
    parsed = discovery_report.parse_report(prompt, s["discovery"]["id"])
    assert parsed["schema"] == "RN-DISCOVERY-2"
    assert "literature alone" in prompt and "no open" in prompt
    assert parsed["hypotheses"][0]["dataset_indices"] == [0]


@pytest.mark.parametrize(
    "field,value",
    [
        ("id", "H2"),
        ("opportunity", 101),
        ("opportunity", True),
        ("opportunity", 5),
        ("status", "proven"),
        ("supporting_ids", ["S32"]),
        ("contrary_ids", ["S1"]),
        ("dataset_indices", [4]),
        ("dataset_indices", [False]),
        ("promise", 95),
        ("feasibility", 100),
        ("resources", {"budget_usd": -4}),
    ],
)
def test_import_rejects_invalid_foreign_keys_rank_or_injected_scores(field, value):
    s = start()
    r = external(s)
    r["hypotheses"][0][field] = value
    before = deepcopy(s)
    with pytest.raises(ValueError):
        load(s, r)
    assert s == before


def test_no_gap_and_settled_comparisons_cannot_be_promoted():
    s = start()
    load(s, external(s, hypotheses=[]))
    a = discovery.analysis(s)
    assert not a["ranking"] and a["status"] == "hold"
    assert not discovery.discovery_targets(s)
    with pytest.raises(ValueError):
        send(s, "use", fingerprint=a["fingerprint"], question="?", confirm=True)
    load(s, external(s), replace=True)
    assert not ranked(s)["H3"]["rank"]
    assert "H3" not in discovery.discovery_targets(s)
    with pytest.raises(ValueError):
        send(s, "select", target="H3")


def test_profile_gates_selection_and_changes_data_scope_without_signing():
    s = start()
    load(s, external(s))
    before = discovery.analysis(s)
    first_scope = discovery.discovery_scope(s)
    assert set(discovery.discovery_targets(s)) == {"H1", "H2"}
    assert ranked(s)["H1"]["promise"] is None
    for profile in (PROFILE | {"weeks": True}, PROFILE | {"promise": 88}, {"compute": "cpu"}):
        with pytest.raises(ValueError):
            send(s, "resources", profile=profile)
    send(s, "resources", profile=PROFILE, actor="Alex")
    assert first_scope != discovery.discovery_scope(s)
    assert not ranked(s)["H1"]["rank"] and ranked(s)["H2"]["rank"] == 1
    blocked = discovery.analysis(s)
    assert blocked["status"] == "hold" and blocked["fingerprint"] != before["fingerprint"]
    with pytest.raises(ValueError):
        send(s, "use", fingerprint=blocked["fingerprint"], question="?", confirm=True)
    scope = discovery.discovery_scope(s)
    send(s, "select", target="H2")
    assert discovery.discovery_scope(s) == scope
    after = discovery.analysis(s)
    assert after["selected"] == "H2" and after["status"] != "hold"
    with pytest.raises(ValueError):
        send(s, "use", fingerprint=before["fingerprint"], question="?", confirm=True)
    send(s, "use", fingerprint=after["fingerprint"], question=after["question"], confirm=True)
    assert s["discovery_origin"]["target"] == "H2" and discovery.analysis(s)["adopted"]
    assert s["limits"]["outcome"] == after["proposal"]["outcome"]
    assert not s["approvals"] and not s["results"]


def test_demo_keeps_readiness_adverse_observations_and_drafts_per_hypothesis():
    s = start()
    send(s, "example", replace=True)
    first = discovery.analysis(s)
    send(s, "draft", question="A draft for H1?", fingerprint=first["fingerprint"])
    send(
        s,
        "pilot",
        dataset=0,
        minimum=2,
        content="query,subject,found\nt,x,y\n",
        confirm=True,
        permitted=True,
    )
    with pytest.raises(ValueError):
        send(s, "select", target="H2")
    send(s, "admit", attempt=s["discovery"]["attempts"][0]["id"], reason="Insufficient.")
    assert ranked(s)["H1"]["blocked"] and ranked(s)["H1"]["promise"] is None
    send(s, "select", target="H2")
    other = discovery.analysis(s)
    assert not other["attempts"] and not other["draft"] and other["status"] == "unverified"
    with pytest.raises(ValueError):
        send(s, "use", fingerprint=other["fingerprint"], question=other["question"], confirm=True)
    send(s, "select", target="H1")
    back = discovery.analysis(s)
    assert back["draft"]["question"] == "A draft for H1?" and back["status"] == "hold"


def test_rerank_uses_only_reviewed_results_and_preserves_real_zeros(monkeypatch):
    from research_navigator import pilot_lab

    s = start()
    load(s, external(s))
    initial = ranked(s)
    snapshot = deepcopy(s["decisions"])

    def summary(state, scope, target):
        assert scope == "discovery"
        return {"promise": {"H1": 0, "H2": 100}.get(target), "feasibility": None, "results": []}

    monkeypatch.setattr(pilot_lab, "pilot_summary", summary)
    rows = ranked(s)
    assert initial["H1"]["rank"] == 1 and rows["H1"]["rank"] == 2
    assert rows["H1"]["promise"] == 0 and rows["H2"]["promise"] == 100
    assert initial["H1"]["upper"] - rows["H1"]["upper"] == pytest.approx(25)
    assert rows["H2"]["priority"] - initial["H2"]["priority"] == pytest.approx(25)
    assert s["decisions"] == snapshot and not s["approvals"]


def test_real_paired_path_uses_scoped_receipts_in_each_range():
    from research_navigator import pilot_lab

    s = start()
    send(s, "example", replace=True)
    row = {
        "op": "run",
        "kind": "paired",
        "scope": "discovery",
        "target": "H1",
        "source": "Fixture",
        "metric": "Rate",
        "direction": "higher",
        "margin": 0,
        "minimum": 4,
        "confirm": True,
        "permitted": True,
        "content": "unit,baseline,variant\ntest-x,0,1\ntest-y,0,0\ntest-z,1,0\n",
    }
    pilot_lab.apply(s, "Sam", row)
    assert "test-x" not in json.dumps(s)
    assert not ranked(s)["H1"]["results"]
    for op, payload in [("example", {"replace": True}), ("resources", {"profile": PROFILE})]:
        with pytest.raises(ValueError):
            send(s, op, **payload)

    def admit():
        pilot_lab.apply(
            s, "Sam", {"op": "admit", "id": s["pilot_runs"][-1]["id"], "reason": "Controlled."}
        )

    admit()
    insufficient = ranked(s)["H1"]
    assert insufficient["blocked"] and insufficient["promise"] is None
    assert ranked(s)["H2"]["rank"] == 1
    pilot_lab.apply(s, "Sam", row | {"minimum": 3})
    admit()
    ready = ranked(s)["H1"]
    assert not ready["blocked"] and ready["promise"] == 50
    assert ready["checks"][-1]["score"] == 100 and len(ready["results"]) == 1
    send(s, "resources", profile=PROFILE)
    assert ranked(s)["H1"]["promise"] is None
    assert len(s["pilot_runs"]) == 2


def test_missing_parent_dataset_keeps_hold_despite_complete_independent_sample(monkeypatch):
    from research_navigator import pilot_lab

    s = start()
    r = external(s)
    r["hypotheses"][0]["dataset_indices"] = []
    load(s, r)
    monkeypatch.setattr(
        pilot_lab,
        "pilot_summary",
        lambda *args: {"promise": 100, "feasibility": 100, "results": []},
    )
    assert discovery.analysis(s)["status"] == "hold"
    assert ranked(s)["H1"]["rank"] is None
    assert ranked(s)["H1"]["promise"] == 100
    with pytest.raises(ValueError):
        send(
            s,
            "pilot",
            dataset=0,
            minimum=1,
            content="query,subject,found\nt,x,y\n",
            confirm=True,
            permitted=True,
        )


def test_tied_opportunities_and_adoption_of_resources_under_current_limits():
    s = start()
    r = external(s)
    r["hypotheses"][0]["opportunity"] = r["hypotheses"][1]["opportunity"]
    load(s, r)
    assert [(h["literature_rank"], h["rank"]) for h in discovery.analysis(s)["ranking"]][:2] == [
        (1, 1),
        (1, 1),
    ]
    send(s, "resources", profile=PROFILE | {"collection": "new", "weeks": 4, "budget_usd": 0})
    a = discovery.analysis(s)
    send(s, "use", fingerprint=a["fingerprint"], question=a["question"], confirm=True)
    assert s["limits"]["time"] == "4 weeks" and s["limits"]["cost"] == "USD 0"
    assert "CPU" in s["limits"]["tools"]
    assert s["discovery_origin"]["resources"]["collection"] == "new"
