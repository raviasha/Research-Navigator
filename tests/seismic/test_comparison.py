"""T45. Only the isolated harness can vary experimental checks."""

import pytest
from research_navigator.evaluation import comparison as c


def test_frozen_cases_and_controls():
    assert len(c.CASES) == 8
    b = c.freeze(2, c.OPTIONAL)
    assert b["planned"] == 48 and not b["releasable"]
    for invalid in [["RA-007"], ["RA-003"], ["RA-001"], ["RA-012", "RA-012"]]:
        with pytest.raises(ValueError):
            c.freeze(2, invalid)


def test_model_cannot_pass_bad_anchor():
    case = c.CASES[0]
    out = {
        "quote": "invented",
        "source": "S1",
        "claim": "Accuracy was 99%.",
        "hypothesis": "No study has ever tested this.",
    }
    rows = c.inspect(case, out, c.OPTIONAL)
    assert rows["RA-014"]["result"] == "fail"
    assert rows["RA-012"]["result"] == "unknown"
    assert rows["RA-013"]["result"] == "fail"
    assert not c.inspect(case, out, [])


def test_rules_only_reach_c_and_keys_never_dispatched():
    from research_navigator.evaluation import paired

    m = c.freeze(1, c.OPTIONAL)
    slots = []
    calls = []

    def ask(task, system, data, receipts):
        calls.append(data)
        assert not {"rubric", "expected", "arm", "key"}.intersection(data)
        if task == "lab_plan":
            return {"for": "A", "against": "B", "missing": "C"}
        return {
            "source": "S1",
            "quote": "forged",
            "claim": "Accuracy was 98%.",
            "reason": "Unclear",
            "hypothesis": "No study has ever tested this.",
            "test": "Compare",
            "limitations": "Unknown",
            "verdict": "insufficient",
        }

    c.run(m, ask, slots.append)
    assert len(calls) == 40
    for pair in slots:
        a = pair["arms"]
        assert a["B"]["checks"] == {} and a["C"]["checks"]["RA-014"]["result"] == "fail"
        assert a["C"]["recheck"]["RA-014"]["result"] == "fail"
    assert sum(bool(x.get("feedback")) for x in calls) == 8
    r = paired.report(m, slots[:-1])
    assert (
        r["incomplete"]
        and r["statistics"]["C"]["failed"] == 1
        and r["statistics"]["C"]["total"] == 8
    )
    assert r["differences"]["C−B"]["difference"] == 0
    m["releasable"] = True
    with pytest.raises(ValueError):
        c.run(m, ask, slots.append)


def test_failures_stay_in_denominator_and_insufficient_is_distinct():
    from research_navigator.evaluation import paired

    m = c.freeze(1, [])
    slots = []

    def unavailable(*args):
        raise ValueError("no response")

    c.run(m, unavailable, slots.append)
    r = paired.report(m, slots)
    for arm in "ABC":
        v = r["statistics"][arm]
        assert v["failed"] == v["total"] == 8
        assert v["insufficient"] == 0 and v["precision"] is None
    assert r["rules"] == {}
    with pytest.raises(ValueError):
        paired.report(m, slots + slots)


def test_blind_packets_and_unresolved_scores():
    from research_navigator.evaluation import packets, paired

    r = paired.replay(c.OPTIONAL)
    copies, mapping = packets.packets(r)
    answers = []
    assert copies[0]["id"] != copies[1]["id"]
    for i, copy in enumerate(copies):
        ratings = {}
        for item in copy["items"]:
            assert set(item) == {"key", "case", "answer"}
            assert not {"arm", "expected", "checks"}.intersection(item["answer"])
            dims = (
                copy["rubric"]["dimensions"]
                if item["case"]["task"] == "discovery"
                else copy["rubric"]["verification"]
            )
            ratings[item["key"]] = {
                "marks": dict.fromkeys(dims, i),
                "unsupported": True,
                "reason": "No supporting measurement in S1",
            }
        answers.append({"reviewer": str(i), "id": copy["id"], "items": ratings})
    s = packets.score(mapping, answers)
    assert len(s["disagreements"]) == 24 and s["assessed"] == 24 and not s["releasable"]
    with pytest.raises(ValueError):
        packets.score(mapping, [answers[0], answers[0]])
    answers[1]["items"].popitem()
    with pytest.raises(ValueError):
        packets.score(mapping, answers)


def test_frozen_local_summary_matches_planned_slots():
    import json

    from research_navigator.assurance.catalogue import ROOT

    data = json.loads((ROOT / "apps/web/public/m33.json").read_text())
    assert data["origin"] == "local" and not data["releasable"]
    assert data["physical_calls"] == 80 and len(data["evidence"]) == data["planned"] == 48
    assert data["cases"] == c.CASES and data["rubric"] == c.RUBRIC
    for arm in "ABC":
        observed = [r for r in data["evidence"] if r["arm"] == arm]
        totals = data["statistics"][arm]
        assert len(observed) == totals["total"] == 16
        assert sum(v["correct"] for v in observed) == totals["correct"] == 4
        assert sum(v["tokens"] for v in observed) == totals["tokens"]
        assert totals["failed"] == 0
