"""T24 · M13. Reviewed counterevidence must survive the lexical cutoff."""

from copy import deepcopy

import pytest
from research_navigator import evidence
from research_navigator.models.gateway import Gateway


def test_extra_passage_can_be_cited_and_is_not_a_sixth_search_hit():
    docs = [
        {**evidence.ingest(f"{i}.txt", text.encode(), {}), "resolution": "Controlled fixture"}
        for i, text in enumerate(
            [f"Checklist training in workshop {i}." for i in range(5)]
            + ["Independent diagnosis declined."]
        )
    ]
    q = "checklist training"
    branches = {k: evidence.generate(k, docs, q, {}, None) for k in ("matrix", "graph")}
    p = docs[-1]["passages"][0]
    target = docs[0]["passages"][0]["claim_id"]
    branches["graph"]["edges"].append(
        {
            "source": p["claim_id"],
            "target": target,
            "type": "contradicts",
            "passage_id": p["id"],
            "locator": p["locator"],
        }
    )
    original = deepcopy(branches)

    def writer(system, data):
        assert data["passages"][-1]["id"] == p["id"]
        assert data["passages"][-1]["method"] == "reviewed-contradiction"
        assert data["passages"][-1].get("rank") is None
        first = data["passages"][0]
        return {
            "claims": [{"text": first["text"], "quote": first["text"], "passage_id": first["id"]}],
            "counterevidence": [p["id"]],
            "limitations": [],
            "gaps": [],
            "hypotheses": [],
            "tests": [],
        }

    draft = evidence.generate("synthesis", docs, q, branches, writer)
    assert draft["counterevidence"] == [p["id"]]
    assert len(evidence.search(docs, q)) == 5
    assert branches == original
    assert evidence.generate("synthesis", docs, "asteroids", branches, writer)["abstained"]
    docs[-1]["excluded"] = True
    with pytest.raises(ValueError, match="Reconcile"):
        evidence.generate("synthesis", docs, q, branches, writer)


def test_approved_limit_preserves_reservations(tmp_path):
    g = Gateway(tmp_path)
    g.reserve("old", 4)
    (tmp_path / "approved-total-usd").write_text("30")
    gateway = Gateway(tmp_path)
    gateway.reserve("new", 25)
    assert gateway.summary() == {"limit": 30, "settled": 0, "reserved": 29, "remaining": 1}
    with pytest.raises(ValueError, match="budget"):
        gateway.reserve("excess", 1.01)
    assert gateway.total() == 29


@pytest.mark.parametrize("value", ["-1", "999", "NaN", "inf", "abc", "49.01"])
def test_limits_fail_closed(tmp_path, value):
    (tmp_path / "approved-total-usd").write_text(value)
    with pytest.raises(ValueError, match="limit"):
        Gateway(tmp_path)


def test_m15_budget(tmp_path):
    (tmp_path / "approved-total-usd").write_text("35")
    assert Gateway(tmp_path).limit == 35


def test_m37_approved_ceiling(tmp_path):
    from research_navigator.models.gateway import Gateway

    (tmp_path / "approved-total-usd").write_text("43")
    assert Gateway(tmp_path).limit == 43
