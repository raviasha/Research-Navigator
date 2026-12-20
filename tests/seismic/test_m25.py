"""T37 • controlled M25 checks only."""

import pytest
from research_navigator.models.gateway import Gateway


def test_budget(tmp_path):
    (tmp_path / "approved-total-usd").write_text("36")
    assert Gateway(tmp_path).limit == 36


def test_bad_patch_keeps_other_diagnosis_without_clearance():
    from research_navigator.assurance.auditors import checked_items

    draft = {"claims": [{"id": "c", "passage_id": "p", "text": "Here"}]}
    evidence = {"p": {"source_id": "s", "locator": "page 1"}}
    issue = {
        "claim_id": "c",
        "category": "error",
        "severity": "critical",
        "rationale": "A reason",
        "repair": None,
    }
    data = {
        "verdict": "insufficient",
        "evidence_ids": ["p"],
        "rationale": "Review",
        "findings": [issue, dict(issue, repair={"before": "absent", "after": "fixed"})],
    }
    r = checked_items("coherence", data, draft, evidence)
    assert not r["complete"] and r["verdict"] == "incomplete" and r["quarantined"] == [1]
    assert len(r["findings"]) == 1 and r["findings"][0]["claim_id"] == "c"
    with pytest.raises(ValueError):
        checked_items("coherence", dict(data, verdict="supported"), draft, evidence)


def test_metric_swap_and_paraphrase():
    from research_navigator.assurance.metrics import compare

    q = "On ImageNet-1k, our method reduces pruning time to 66% compared to previous methods while achieving a 60% test accuracy at a 90% pruning ratio."
    assert not compare("At 90% pruning, test accuracy was 60%.", q)
    assert not compare("Time fell to 66%.", q.replace("pruning time", "time cost for pruning"))
    assert len(compare("Test accuracy was 90% at a 60% pruning ratio.", q)) == 2
    assert compare("Processing took 5 milliseconds.", "Processing took 5 seconds.")
    assert compare("Accuracy increased by 7%.", "Accuracy decreased by 7%.")
    assert compare("Accuracy increased by 7 percentage points.", "Accuracy increased by 7%.")
    assert compare("On CIFAR, accuracy was 60%.", "On ImageNet, accuracy was 60%.")
    assert compare("Accuracy was 60% versus B.", "Accuracy was 60% versus A.")
    assert not compare("Accuracy was 60% versus A.", "Accuracy was 60% versus A.")


def test_recover_safe_claim_without_neighbor():
    from copy import deepcopy

    from research_navigator.evidence.synthesis import _draft
    from research_navigator.workflow.recovery import select

    ps = {
        i: {
            "id": i,
            "source_id": i,
            "locator": i,
            "claim_id": i,
            "text": "Accuracy was 60% at 90% pruning.",
        }
        for i in ["a", "b"]
    }
    old = _draft(
        {
            "claims": [
                {"text": "Preliminary.", "quote": p["text"], "passage_id": i} for i, p in ps.items()
            ],
            "retrieval": list(ps.values()),
            "hypotheses": ["A beats B"],
            "tests": [],
            "gaps": [],
            "limitations": [],
            "counterevidence": [],
        },
        ps,
    )
    alt = deepcopy(old)
    alt["claims"][0]["text"] = "Accuracy was 60% at 90% pruning."
    alt["claims"][1]["text"] = "Accuracy was 90% at 60% pruning."
    alt["hypotheses"] = ["B beats A"]

    def covered(d):
        return {c["id"] for c in d["claims"] if "%" in c["text"]}

    new, log = select(old, {"source": alt}, covered)
    assert covered(new) == {"a"} and new["hypotheses"] == old["hypotheses"]
    assert len(log) == 1 and old["claims"][0]["text"] == "Preliminary."
    assert select(old, {"same": old}, covered)[0] is None


def fixture():
    from research_navigator.workflow import project

    s = project.initial("test", "Test", False)
    project.apply(
        s,
        "Alex",
        "graph",
        {
            "nodes": s["nodes"] + [{"id": "exp", "kind": "experiment", "x": 0, "y": 700}],
            "edges": s["edges"]
            + [
                {"id": "e1", "source": "synthesis", "target": "exp"},
                {"id": "e2", "source": "exp", "target": "gateC"},
            ],
        },
        None,
        True,
    )
    s["results"]["synthesis"] = {"claims": [{"text": "F1 reaches 0.9"}]}
    return s


def test_validation():
    from research_navigator.workflow import graph, project

    s = fixture()

    def cmd(action, actor="Sam", **kw):
        project.apply(s, actor, "experiment", dict(id="exp", action=action, **kw), None, True)

    p = {
        "target": "F1 reaches 0.9",
        "dataset": "synthetic",
        "matrix": [[8, 0], [1, 1]],
        "threshold": 0.9,
    }
    with pytest.raises(ValueError):
        cmd("plan", **dict(p, matrix=[[1, -1], [1, 1]]))
    cmd("plan", "Alex", **p)
    x = s["experiments"][0]
    with pytest.raises(PermissionError):
        cmd("execute", "Alex", plan=x["plan"])
    with pytest.raises(ValueError):
        cmd("execute", plan="old")
    cmd("execute", plan=x["plan"])
    assert x["result"]["micro"] == 0.9 and not x["result"]["robust"] and "exp" not in s["results"]
    with pytest.raises(ValueError):
        cmd("execute", plan=x["plan"])
    cmd("withhold", receipt=x["receipt"], reason="Weak result")
    assert s["results"]["exp"]["decision"] == "withhold"
    graph.invalidate(s, ["synthesis"])
    assert x["obsolete"] and "exp" not in s["results"]


def test_no_bypass():
    from research_navigator.workflow.graph import validate

    s = fixture()
    validate(s)
    s["nodes"].append({"id": "other", "kind": "synthesis"})
    s["edges"][-2]["source"] = "other"
    s["edges"].append({"id": "extra", "source": "gateB", "target": "other"})
    with pytest.raises(ValueError, match="audit"):
        validate(s)


def test_public_summary_and_pending():
    from research_navigator.workflow import experiment, project, scheduler

    s = fixture()
    for n in s["nodes"]:
        if n["id"] not in ("exp", "gateC", "synthesis"):
            s["results"][n["id"]] = {}
    assert scheduler.next_node(s) is None

    def cmd(**kw):
        project.apply(s, "Sam", "experiment", {"id": "exp", **kw}, None, True)

    cmd(
        action="plan",
        target="F1 reaches 0.9",
        dataset="private note",
        matrix=[[4, 0], [0, 6]],
        threshold=0.9,
    )
    x = s["experiments"][0]
    cmd(action="execute", plan=x["plan"])
    with pytest.raises(ValueError, match="pending"):
        project.gate(s, "gateC", "Sam", {})
    cmd(action="admit", receipt=x["receipt"], reason="restricted scope")
    assert not {"target", "dataset", "matrix", "reason"} & experiment.reviewed(s, "exp").keys()
    s["results"]["synthesis"]["claims"][0]["text"] = "changed"
    with pytest.raises(ValueError):
        experiment.reviewed(s, "exp")


@pytest.mark.parametrize(
    "gain,complete,accepted", [(True, True, True), (False, True, False), (True, False, False)]
)
def test_reassessment_required(monkeypatch, gain, complete, accepted):
    from research_navigator.models.gateway import digest
    from research_navigator.workflow import correction, recovery

    old = {"text": "a"}
    new = {"text": "ab"}

    def assess(d):
        return {"version": digest(d), "verdict": "revise"}, {
            "complete": complete,
            "warnings": [],
            "blockers": [],
        }

    initial, a = assess(old)
    a["complete"] = True
    record = {"original": old, "proposal": {"text": "abc"}, "initial": initial, "initial_audit": a}
    monkeypatch.setattr(recovery, "select", lambda *args: (new, [{"claim": "b"}]))
    monkeypatch.setattr(recovery.quality, "risks", lambda d: set())
    monkeypatch.setattr(recovery.quality, "compare", lambda *args: {"lost": []})
    monkeypatch.setattr(
        recovery.merge,
        "review_merge",
        lambda *args: {
            "before": digest(old),
            "after": digest(new),
            "verified_gains": gain,
            "preserved": True,
        },
    )
    result = recovery.attempt(
        record, "question", lambda d: set(d["text"]), assess, correction.decide, None
    )
    assert (result == new) == accepted
    assert record["recovery"]["reassessment"]["version"] == digest(new)
    assert record["original"] == old
