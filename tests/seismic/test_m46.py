import pytest
from research_navigator.assurance.catalogue import snapshot
from research_navigator.evaluation import funding as f
from research_navigator.evaluation import guided as g
from research_navigator.models.format import output

v = {
    "test": "Compare with standard care on accuracy.",
    "hypothesis": "A yields superior accuracy.",
    "falsifier": "Equal accuracy refutes it.",
}
p = {
    "comparator": "standard care",
    "direction": "higher",
    "signal": "superior",
    "outcome": "accuracy",
    "refutation": "Equal accuracy",
    "refutes": True,
}


def test_structured():
    assert not g.missing(v, p)
    for k in p:
        assert g.missing(v, p | {k: False if k == "refutes" else "unknown"})


def test_passages():
    pool = g.passages({"S1": "First sentence. Second exact phrase.", "S2": "Other."}, ["quote1"])
    assert pool == {"quote1": {"S1.1": "First sentence.", "S1.2": "Second exact phrase."}}
    assert output("response_patch", {"fields": ["quote1"], "passages": pool})["properties"][
        "quote1"
    ]["enum"] == list(pool["quote1"])
    assert g.expand({"quote1": "S1.2"}, pool)["quote1"] == "Second exact phrase."
    with pytest.raises(ValueError):
        g.expand({"quote1": "S2.1"}, pool)


def test_calibration():
    raw = dict.fromkeys(f.h.W, 2) | {"anchors": {"testability": "standard care"}, "reason": "Check"}
    x = g.calibrate(raw, v)
    assert x["testability"] == 2 and x["support"] == 1 and raw["support"] == 2
    assert g.calibrate(raw | {"anchors": {"testability": "fake"}}, v)["testability"] == 1


def test_protocol():
    old = f.design(f.EVIDENCE, True, True, True, True)
    new = f.design(f.EVIDENCE, guided=True)
    assert (
        new["weights"] == old["weights"]
        and new["prompts"][-2:] == old["prompts"][-2:]
        and new["prompts"][0] == old["prompts"][0]
    )
    assert set(new["rules"][-4:]) == {
        r["id"] for r in snapshot()["rules"] if "guided" in r["stages"]
    }
    for task in ("m46_predict", "m46_assess"):
        f.validate_role("mini", task, guided=True)
        with pytest.raises(ValueError):
            f.validate_role("frontier", task, guided=True)
