"""T23. Synthetic sponsor probes. No API, no real reviewers, no project writes.

M13 · All original T23 outcomes are mandatory regression checks.
"""

import json
from copy import deepcopy

import pytest
from research_navigator import assurance, evidence
from research_navigator.workflow import project, scheduler
from research_navigator.workflow.graph import invalidate, nodes, validate

QUESTION = "Can a manual replace mentoring when novices diagnose unfamiliar faults?"
SOURCE = "A checklist reduced documentation time by 12% in supervised workshops."


def sources(*texts):
    return [
        {**evidence.ingest(f"synthetic-{i}.txt", text.encode(), {}), "resolution": "Test source"}
        for i, text in enumerate(texts)
    ]


def branches(docs, query):
    return {k: evidence.generate(k, docs, query, {}, None) for k in ("matrix", "graph")}


def material():
    docs = sources(SOURCE)
    inputs = branches(docs, "documentation")
    draft = evidence.generate("synthesis", docs, "documentation", inputs, None)
    # Exercise the real checks without the extra preview blocker, in memory only.
    draft["fixture"] = inputs["graph"]["fixture"] = False
    return draft, docs, inputs["graph"]


def clean_reply(role, system, payload):
    """Deliberately blind model double isolates the deterministic safety net."""
    return {
        "verdict": "supported" if role == "coherence" else "pass",
        "rationale": "Controlled reply",
        "evidence_ids": [p["id"] for p in payload["passages"]],
        "findings": [],
    }


def audit_input():
    draft, docs, graph = material()
    state = project.initial("exercise", "Mentoring", True)
    state.update(
        sources=docs,
        mode="live",
        question=QUESTION,
        approvals={"gateA": {"question": QUESTION}},
        results={"gateB": {"graph": [graph]}, "synthesis": draft},
    )
    seen = {}

    class Capture:
        def ask(self, route, task, system, payload, private, receipts):
            assert route == "local" and private
            seen[task] = deepcopy(payload)
            return clean_reply(task, system, payload)

    result = scheduler.execute(state, "audit", Capture(), [])
    assert result["complete"] and not result["blockers"]
    assert set(seen) == {"coherence", "style", "topology"}
    return seen


def test_s01_cannot_wire_around_review():
    s = project.initial("exercise", "Mentoring", True)
    validate(s)
    s["edges"].append({"id": "skip", "source": "matrix", "target": "synthesis"})
    with pytest.raises(ValueError, match="bypass"):
        validate(s)


def test_s03_changing_one_branch_preserves_its_sibling():
    s = project.initial("exercise", "Mentoring", True)
    s["results"] = {k: {"snapshot": k} for k in nodes(s)}
    invalidate(s, ["matrix"])
    assert set(s["results"]) == {"ingest", "gateA", "graph"}


def test_s05_private_auditors_receive_same_evidence():
    seen = audit_input()
    assert seen["coherence"] == seen["style"] == seen["topology"]
    assert seen["coherence"]["passages"][0]["text"] == SOURCE


def test_s06_judge_sees_the_actual_thesis():
    if QUESTION not in json.dumps(audit_input()["coherence"]):
        pytest.fail("The written question never reached the coherence judge.")


def test_s06_unrelated_examples_do_not_shape_the_review():
    if "LongMemEval" in json.dumps(audit_input()["coherence"]):
        pytest.fail("The mentoring review includes LongMemEval example material.")


def test_s02_unrelated_query_abstains():
    docs = sources(SOURCE)
    result = evidence.generate("synthesis", docs, "stellar parallax", branches(docs, SOURCE), None)
    assert result["abstained"] and result["claims"] == []


def test_s02_keep_reviewed_counterevidence_citable():
    docs = sources(
        *(f"Manual training improved routine efficiency in workshop {i}." for i in range(5)),
        "Handbook-only apprentices made more errors diagnosing unfamiliar faults.",
    )
    q = "manual training efficiency"
    inputs = branches(docs, q)
    adverse = docs[-1]["passages"][0]
    first = docs[0]["passages"][0]
    inputs["graph"]["edges"].append(
        {
            "source": adverse["id"],
            "target": first["claim_id"],
            "type": "contradicts",
            "passage_id": adverse["id"],
            "locator": adverse["locator"],
        }
    )
    checks = evidence.reconcile(inputs["matrix"], inputs["graph"], docs)
    assert not checks["blockers"] and any("contradictory" in w for w in checks["warnings"])
    # The graph and matrix remain visible. Can the author cite the actual adverse passage?
    draft = evidence.generate("synthesis", docs, q, inputs, None)
    assert not draft["abstained"]
    if adverse["id"] not in {p["id"] for p in draft["retrieval"]}:
        pytest.fail("Contrary source is in the graph but absent from citable ranked passages.")


def test_s02_unsigned_gap_needs_a_source_or_a_scope_warning():
    draft, docs, graph = material()
    draft["gaps"] = ["No study anywhere has evaluated mentorship in workshops."]
    try:
        checked = evidence.validate("synthesis", draft, docs)
    except ValueError:
        return
    audit = assurance.audit(checked, docs, graph, clean_reply)
    if not (audit["warnings"] or audit["blockers"]):
        pytest.fail("An unbounded novelty statement passed structural review without a warning.")


def test_s06_absent_quote_cannot_be_saved():
    draft, docs, _ = material()
    draft["claims"][0]["quote"] = "The experiment established full replacement."
    with pytest.raises(ValueError, match="Quote"):
        evidence.validate("synthesis", draft, docs)


def test_s06_detached_claim_blocks_even_if_models_pass():
    draft, docs, graph = material()
    graph["edges"] = [e for e in graph["edges"] if e["type"] != "supports"]
    result = assurance.audit(draft, docs, graph, clean_reply)
    assert result["blockers"] and result["complete"]
    assert any(f["category"] == "disconnected" for f in result["findings"])


def test_s06_controlled_conflict_keeps_different_scopes_separate():
    report = assurance.solve([{**r, "approved": True} for r in assurance.example_rules()])
    assert report["status"] == "conflict"
    assert {g["scope"]["cap"]: g["status"] for g in report["groups"]} == {
        128: "conflict",
        64: "consistent",
    }


def style_repair(span, replacement):
    draft, _, _ = material()
    return assurance.apply_repair(
        draft,
        {
            "auditor": "style",
            "claim_id": draft["claims"][0]["id"],
            "repair": {"before": span, "after": replacement},
        },
    )


def test_s06_style_cannot_change_the_number():
    with pytest.raises(ValueError, match="protected"):
        style_repair("12%", "21%")


def test_s06_style_cannot_reverse_the_result():
    try:
        style_repair("reduced", "increased")
    except ValueError:
        return
    pytest.fail("The patch helper accepts a reversed effect. Later review is a separate check.")


def review_chip(label):
    draft, docs, graph = material()
    draft["text"] = draft["claims"][0]["text"] = SOURCE + " " + label
    audit = assurance.audit(draft, docs, graph, clean_reply)
    assert audit["complete"]
    return [
        assurance.apply_repair(draft, f)["text"]
        for f in audit["findings"]
        if f["auditor"] == "style" and f["repair"]
    ]


def test_s06_known_ui_fragment_has_a_safe_patch():
    assert review_chip("[Copy link]") == [SOURCE]


def test_s06_second_ui_fragment_has_a_safe_patch():
    if review_chip("[Expand details]") != [SOURCE]:
        pytest.fail("No correct patch for [Expand details] when the model misses it.")


def test_s06_preserve_scientific_citation():
    assert review_chip("[12]") == []


def prose_findings(text):
    draft, docs, graph = material()
    draft["text"] = draft["claims"][0]["text"] = text
    checked = evidence.validate("synthesis", draft, docs)
    result = assurance.audit(checked, docs, graph, clean_reply)
    assert result["complete"]
    return result["findings"]


def test_s06_unmapped_inline_reference():
    findings = prose_findings(SOURCE + " (FictionalAuthor, 2049).")
    if not findings:
        pytest.fail("No alert for an unbound author-year citation inside grounded prose.")


@pytest.mark.parametrize(
    "prefix",
    [
        pytest.param("Imagine a world transformed by checklists! ", id="imperative"),
        pytest.param("This is not a change, but a revolution. ", id="formulaic-contrast"),
    ],
)
def test_s06_rhetorical_residue(prefix):
    if not any(f["auditor"] == "style" for f in prose_findings(prefix + SOURCE)):
        pytest.fail("The model missed a rhetorical artifact and no fallback flagged it.")


def test_s06_keep_scientific_negation():
    body = "The experiment measured time but did not measure diagnostic accuracy."
    assert not any(f["auditor"] == "style" for f in prose_findings(body))
