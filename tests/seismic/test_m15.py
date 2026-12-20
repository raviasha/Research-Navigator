"""M15 S02, S03, S04, S06. Use real evidence validation with synthetic records."""

import pytest
from research_navigator import evidence
from research_navigator.evidence.synthesis import review_map
from research_navigator.models.format import output


def sample():
    docs = [{**evidence.ingest("case.txt", b"Training reduced time.", {}), "resolution": "checked"}]
    parts = {k: evidence.generate(k, docs, "Training", {}, None) for k in ("matrix", "graph")}
    draft = evidence.generate("synthesis", docs, "Training", parts, None)
    pid = draft["claims"][0]["passage_id"]
    draft.update(
        gaps=["What happens to accuracy?"],
        gap_evidence=[
            {
                "support": [pid],
                "against": [],
                "scope": "Selected passage",
                "missing": "Accuracy measurement",
            }
        ],
    )
    return draft, docs, parts["graph"]


def test_gap_anchors():
    d, s, _g = sample()
    assert evidence.validate("synthesis", d, s)["gap_evidence"]
    assert (
        "gap_evidence" in output("synthesis", {"passages": d["retrieval"]}, hosted=True)["required"]
    )
    for changes in [
        {"support": []},
        {"against": ["lost"]},
        {"scope": " "},
        {"support": ["lost"]},
        {"against": d["gap_evidence"][0]["support"]},
    ]:
        x = {**d, "gap_evidence": [{**d["gap_evidence"][0], **changes}]}
        with pytest.raises(ValueError):
            evidence.validate("synthesis", x, s)


def test_same_id_different_wording_and_isolated_construct():
    d, _s, g = sample()
    assert not review_map(d, g)["differences"]
    g["nodes"].append({"type": "construct", "label": "Practice", "id": "aux"})
    d["claims"][0]["text"] = "Training increased time."
    r = review_map(d, g)
    assert r["differences"][0]["draft"] == "Training increased time."
    assert r["isolated"] == ["aux"]
    assert r["graph_hash"] != review_map(d, {**g, "edges": []})["graph_hash"]


def test_gap_specific_judgment():
    from research_navigator.assurance.auditors import _checked

    d, _s, _ = sample()
    p = d["retrieval"][0]
    result = _checked(
        "coherence",
        {
            "verdict": "insufficient",
            "evidence_ids": [p["id"]],
            "rationale": "No matched measurement",
            "findings": [
                {
                    "claim_id": "gap-1",
                    "category": "missing premise",
                    "severity": "critical",
                    "rationale": "Missing comparator",
                    "repair": None,
                }
            ],
        },
        d,
        {p["id"]: p},
    )
    assert result["findings"][0]["claim_id"] == "gap-1"


def test_sponsor_m15_trace():
    from pathlib import Path

    for document in [
        "docs/requirements.md",
        "docs/seismic-matrix.md",
        "docs/acceptance.md",
        "docs/superpowers/plans/2026-12-17-phase-1.md",
    ]:
        assert "T27" in Path(document).read_text()
    assert "Matched comparison missing" in Path("submission/Demo.html").read_text()
