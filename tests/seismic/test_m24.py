"""T36. Selective edits and independent reassessment."""

from copy import deepcopy

import pytest
from research_navigator.evidence.synthesis import _draft
from research_navigator.models.gateway import digest
from research_navigator.workflow import merge, project, rounds

PS = [
    {
        "id": "p",
        "source_id": "src",
        "claim_id": "c",
        "locator": "p.1",
        "text": "Only adults. Follow-up lasted six weeks.",
    },
    {"id": "q", "source_id": "src2", "claim_id": "c2", "locator": "p.2", "text": "Separate trial."},
]
D = _draft(
    {
        "retrieval": PS,
        "claims": [{"passage_id": "p", "quote": "Only adults.", "text": "Adults only."}],
        "limitations": ["Small trial."],
        "gaps": [],
        "gap_evidence": [],
        "counterevidence": ["q"],
        "hypotheses": ["A beats B."],
        "tests": ["Match age."],
    },
    {p["id"]: p for p in PS},
)
N = dict(D, tests=["Measure accuracy."], hypotheses=["B beats A."])
M = {
    "before": digest(D),
    "after": digest(N),
    "preserved": False,
    "rows": [
        {"key": k, "target": k, "status": "changed", "reason": "Check scope"}
        for k in ("claims0", "tests0", "hypotheses0")
    ],
    "gains": [
        {"target": k, "span": "s1", "status": "addition", "reason": "Useful detail"}
        for k in ("claims0", "tests0", "hypotheses0")
    ],
}
PATCH = {
    "claims0": {"text": "Adults followed for six weeks.", "spans": ["s1"]},
    "tests0": {"text": "Match age and measure accuracy.", "spans": ["s1"]},
}


def test_patch_is_bounded_and_preserves_evidence():
    saved = deepcopy(D)

    def ask(task, system, data):
        assert task == "merge" and set(data["targets"]) == set(PATCH)
        return PATCH

    result = merge.propose("Test?", D, N, M, ask)
    assert result["claims"][0]["quote"] == PS[0]["text"]
    assert result["tests"] == [PATCH["tests0"]["text"]]
    for k in ("limitations", "gaps", "gap_evidence", "counterevidence", "hypotheses", "retrieval"):
        assert result[k] == D[k]
    assert D == saved


@pytest.mark.parametrize("change", ["wrong source", "unknown", "extra", "missing", "stale"])
def test_untrusted_patch_fails_closed(change):
    edits = deepcopy(PATCH)
    review = deepcopy(M)
    if change == "wrong source":
        edits["claims0"]["spans"] = ["s2"]
    if change == "unknown":
        edits["tests0"]["spans"] = ["s99"]
    if change == "extra":
        edits["hypotheses0"] = edits["tests0"]
    if change == "missing":
        del edits["claims0"]
    if change == "stale":
        review["before"] = "other"
    with pytest.raises(ValueError):
        merge.propose("Test?", D, N, review, lambda *args: edits)


def test_no_gain_no_dispatch():
    m = dict(M, gains=[dict(g, status="uncertain") for g in M["gains"]])
    assert merge.propose("Test?", D, N, m, lambda *args: pytest.fail()) is None


def test_merge_requires_semantic_review():
    s = project.initial("demo", "Review", False)
    with pytest.raises(ValueError, match="meaning"):
        rounds.apply(s, "Sam", "review_start", {"targeted_merge": True})


@pytest.mark.parametrize("outcome", ["preserved", "lost", "failed", "no_gain", "worse"])
def test_merge_requires_fresh_checks(monkeypatch, outcome):
    from research_navigator import assurance
    from research_navigator.workflow import completeness, correction, meaning, team

    state = {
        "question": "Who?",
        "mode": "live",
        "active": {},
        "meaning_review": True,
        "targeted_merge": True,
        "results": {"gateB": {"matrix": [{}], "graph": [{}]}},
    }
    seen = []

    def evaluate(question, ps, draft, ask):
        seen.append(("evaluate", digest(draft)))
        return {"version": digest(draft), "verdict": "revise"}

    def audit(candidate, *args, **kwargs):
        seen.append(("audit", digest(candidate["draft"])))
        return {
            "complete": True,
            "blockers": ["worse"] if outcome == "worse" and len(seen) == 6 else [],
            "warnings": [],
        }

    def review(question, old, new, ask):
        if outcome == "failed":
            raise ValueError("Bad span")
        return dict(
            M,
            after=digest(new),
            preserved=outcome != "lost",
            verified_gains=[] if outcome == "no_gain" else ["claims0"],
        )

    monkeypatch.setattr(team, "evaluate", evaluate)
    monkeypatch.setattr(assurance, "audit", audit)
    monkeypatch.setattr(completeness, "inventory", lambda *a: [])
    monkeypatch.setattr(correction, "propose", lambda *a: N)
    monkeypatch.setattr(meaning, "assess", lambda *a: M)
    monkeypatch.setattr(merge, "review_merge", review)
    d = correction.run(state, "synthesis", D, [], lambda *a: PATCH, False)
    r = state["active"]["correction"]
    assert r["first_pass"]["proposal"] == N and r["original"] == D
    combined = r["merge"]["proposal"]
    assert seen == [(step, digest(v)) for v in (D, N, combined) for step in ("evaluate", "audit")]
    assert d == (combined if outcome == "preserved" else D)
    assert r["decision"]["choice"] == ("propose" if outcome == "preserved" else "retain")
    assert not state.get("approvals")


def test_attribution_warning_identifies_actual_claim():
    new = deepcopy(D)
    new["claims"][0]["text"] = "We enrolled adults."
    assert merge.risk_notes(D, new) == [
        {"passage_id": "p", "issue": "first person", "text": "We enrolled adults."}
    ]
