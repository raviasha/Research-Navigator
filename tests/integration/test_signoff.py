"""S06 · T07–08. Controlled judge responses isolate structural and review behavior."""

import json
from copy import deepcopy

import pytest
from research_navigator import assurance, evidence


def material(body="Session Recall@5 increased by 5 percentage points."):
    sources = [
        {**evidence.ingest("study.txt", body.encode(), {}), "resolution": "Title page confirmed"}
    ]
    question = body
    inputs = {k: evidence.generate(k, sources, question, {}, None) for k in ("matrix", "graph")}
    draft = evidence.generate("synthesis", sources, question, inputs, None)
    draft["fixture"] = False
    inputs["graph"]["fixture"] = False
    return draft, sources, inputs["graph"]


def accept(auditor, system, payload):
    return {
        "verdict": "supported" if auditor == "coherence" else "pass",
        "rationale": "Controlled response",
        "evidence_ids": [p["id"] for p in payload["passages"]],
        "findings": [],
    }


def edit(draft, text):
    copy = deepcopy(draft)
    copy["text"] = text
    copy["claims"][0]["text"] = text
    return copy


def test_frozen_identical_inputs_and_no_self_assessment_or_peer_feedback():
    draft, sources, graph = material()
    candidate = {
        "draft": draft,
        "scores": [{"id": "H2", "total": 50}],
        "roadmap": ["check budget"],
        "self_assessment": "SECRET",
        "expected": "SEALED",
    }
    calls = {}

    def judge(auditor, system, payload):
        calls[auditor] = (system, deepcopy(payload))
        answer = accept(auditor, system, payload)
        payload["passages"][0]["text"] = "MUTATED PASSAGE SENTINEL"
        answer["rationale"] = "PRIVATE RESPONSE"
        return answer

    result = assurance.audit(candidate, sources, graph, judge)
    assert set(calls) == {"coherence", "style", "topology"}
    assert len({u[0] for u in calls.values()}) == 3
    assert len({json.dumps(u[1], sort_keys=True) for u in calls.values()}) == 1
    serialized = json.dumps(calls)
    assert all(
        term not in serialized
        for term in ("SECRET", "SEALED", "PRIVATE RESPONSE", "MUTATED PASSAGE SENTINEL")
    )
    assert "check budget" in serialized
    assert result["complete"] and not result["blockers"] and not result["warnings"]
    assert all(
        r["candidate_hash"] == result["candidate_hash"]
        and r["evidence_hash"] == result["evidence_hash"]
        for r in result["audits"]
    )
    assert result["single_references"] and result["audits"][0]["evidence"][0]["locator"]
    prior = deepcopy(result)
    candidate["scores"][0]["total"] = 57.5
    updated = assurance.audit(candidate, sources, graph, accept)
    assert result == prior and updated["candidate_hash"] != result["candidate_hash"]


def test_review_alignment_exposes_edits_and_real_edges_without_prejudging_them():
    draft, sources, graph = material("Reported pressure increased [7].")
    candidate = edit(draft, "Reported temperature increased [7].")
    sent = []

    def judge(auditor, system, payload):
        sent.append(payload)
        return accept(auditor, system, payload)

    assurance.audit(candidate, sources, graph, judge)
    assert len(sent) == 3 and sent[0] == sent[1] == sent[2]
    claim = draft["claims"][0]
    pair = sent[0]["comparison"][0]
    assert pair["source_quote"] == "Reported pressure increased [7]."
    assert pair["draft_sentence"] == "Reported temperature increased [7]."
    assert pair["changes"] == [{"source": "pressure", "draft": "temperature"}]
    assert pair["brackets"] == ["[7]"]
    assert pair["incoming_support"] == [claim["passage_id"]]
    assert not set(pair) & {"errors", "expected", "verdict", "findings"}
    graph["edges"] = [edge for edge in graph["edges"] if edge["type"] != "supports"]
    assurance.audit(draft, sources, graph, judge)
    pair = sent[-1]["comparison"][0]
    assert pair["changes"] == [] and pair["incoming_support"] == []


def test_local_focus_echoes_only_observations_and_permits_independent_verdicts():
    import jsonschema
    from research_navigator.models.format import output

    draft, sources, graph = material("Pressure rose.")
    claim = draft["claims"][0]
    draft = edit(draft, "Pressure [7] rose.")

    def judge(auditor, system, payload):
        schema = output(auditor, payload)
        # The decoder can acknowledge the same observed text and find it clean or faulty.
        data = accept(auditor, system, payload)
        expected = {
            "coherence": {
                "source_quote": "Pressure rose.",
                "draft_sentence": "Pressure [7] rose.",
                "changes": [{"source": "", "draft": "[7]"}],
                "change_count": 1,
            },
            "style": {"brackets": ["[7]"]},
            "topology": {"incoming_support": [claim["passage_id"]], "support_count": 1},
        }
        data["observations"] = [
            {
                "claim_id": claim["id"],
                "passage_id": claim["passage_id"],
                **expected[auditor],
            }
        ]
        jsonschema.validate(data, schema)
        negative = {
            **data,
            "verdict": "insufficient" if auditor == "coherence" else "flag",
            "findings": [
                {
                    "claim_id": claim["id"],
                    "category": "review",
                    "severity": "warning",
                    "rationale": "Inspect this reference",
                    "repair": None,
                }
            ],
        }
        jsonschema.validate(negative, schema)
        if auditor == "coherence":
            for verdict in ("contradicted", "category mismatch"):
                jsonschema.validate({**negative, "verdict": verdict}, schema)
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate({**data, "findings": negative["findings"]}, schema)
        return data

    report = assurance.audit(draft, sources, graph, judge)
    assert report["complete"] and not report["findings"]
    assert all(record["observations_hash"] for record in report["audits"])
    assert "Pressure rose." not in json.dumps(report)

    def changed(auditor, system, payload):
        return {**accept(auditor, system, payload), "observations": [{"expected": "pass"}]}

    assert not assurance.audit(draft, sources, graph, changed)["complete"]


@pytest.mark.parametrize(
    "failure", ["error", "missing", "wrong_verdict", "unknown_target", "wrong_source"]
)
def test_one_failed_evaluation_blocks_without_suppressing_other_calls(failure):
    draft, sources, graph = material()

    def judge(auditor, system, payload):
        result = accept(auditor, system, payload)
        if auditor == "style":
            if failure == "error":
                raise RuntimeError("private backend detail")
            if failure == "missing":
                return {"verdict": "pass"}
            if failure == "wrong_verdict":
                result["verdict"] = "supported"
            if failure == "wrong_source":
                result["evidence_ids"] = ["invented"]
            if failure == "unknown_target":
                result.update(
                    verdict="flag",
                    findings=[
                        {
                            "claim_id": "unknown",
                            "category": "style",
                            "severity": "warning",
                            "rationale": "Test",
                        }
                    ],
                )
        return result

    result = assurance.audit(draft, sources, graph, judge)
    assert not result["complete"] and result["blockers"] and len(result["audits"]) == 3
    assert len([x for x in result["audits"] if x["complete"]]) == 2
    assert "private backend detail" not in str(result)
    assert assurance.audit(draft, sources, graph, accept)["complete"]


def test_structural_finding_cannot_be_overridden_by_judge():
    draft, sources, graph = material()
    wrong = edit(draft, "Final answer accuracy rose 5 percent. [Copy link]")
    graph["edges"] = [e for e in graph["edges"] if e["type"] != "supports"]
    result = assurance.audit(wrong, sources, graph, accept)
    assert result["blockers"] and result["warnings"]
    categories = {f["category"] for f in result["findings"]}
    assert {"category mismatch", "unit mismatch", "style", "disconnected"} <= categories
    for f in result["findings"]:
        assert f["target_version"] == result["candidate_hash"]
        assert f["disposition"] == "pending" and f["rationale"] and f["recheck"] == "required"


def test_tacit_expertise_requires_a_bridge_and_a_real_evidence_verdict():
    draft, sources, graph = material("Written procedures were automated.")
    claim = edit(draft, "All tacit expertise was captured by automation.")
    result = assurance.audit(claim, sources, graph, accept)
    assert result["blockers"] and any("experiential" in f["rationale"] for f in result["findings"])
    assert not assurance.audit(draft, sources, graph, accept)["blockers"]


@pytest.mark.parametrize(
    "defect",
    [
        "quote",
        "locator",
        "identity",
        "metadata",
        "excluded",
        "claim_id",
        "orphan",
        "duplicate",
        "premise",
    ],
)
def test_binding_defects_block_release(defect):
    draft, sources, graph = material()
    if defect in ("locator", "quote"):
        draft["claims"][0][defect] = "Made up"
    elif defect == "identity":
        sources[0]["resolution"] = ""
    elif defect == "metadata":
        sources[0].update(resolution="", check={"status": "matched", "source_version": "outdated"})
    elif defect == "excluded":
        sources[0]["excluded"] = True
    elif defect == "claim_id":
        draft["claims"][0]["id"] = "changed"
    elif defect == "orphan":
        graph["nodes"].append({"id": "ghost", "type": "paper", "label": "orphan"})
    elif defect == "duplicate":
        graph["nodes"].append(graph["nodes"][0])
    elif defect == "premise":
        graph["edges"].append({**graph["edges"][-1], "source": "absent premise"})
    assert assurance.audit(draft, sources, graph, accept)["blockers"]


def test_circular_claims_do_not_supply_a_premise():
    draft, sources, graph = material(
        "Memory improves.\\n\\nMemory retrieval falls.".replace("\\n", "\n")
    )
    first, other = draft["claims"]
    graph["edges"] = [
        {**graph["edges"][-1], "source": a["id"], "target": b["id"]}
        for a, b in [(first, other), (other, first)]
    ]
    result = assurance.audit(draft, sources, graph, accept)
    assert result["blockers"] and any(f["category"] == "circular" for f in result["findings"])


def test_style_repair_retains_numbers_citations_quotes_and_caveats():
    draft, sources, graph = material(
        'The phrase "Copy link" does not imply session Recall@5 > 0.5 [1], except here.'
    )
    dirty = edit(draft, draft["text"] + " [Copy link]")
    result = assurance.audit(dirty, sources, graph, accept)
    style = next(f for f in result["findings"] if f["category"] == "style")
    fixed = assurance.apply_repair(dirty, style)
    assert fixed["text"] == draft["text"] and fixed["claims"][0]["text"] == draft["text"]
    assert (
        assurance.audit(fixed, sources, graph, accept)["candidate_hash"] != result["candidate_hash"]
    )
    assert not assurance.audit(fixed, sources, graph, accept)["warnings"]
    for fragment in ('"Copy link"', "not", "0.5", "[1]", "except", "Recall@5"):
        with pytest.raises(ValueError):
            assurance.apply_repair(dirty, {**style, "repair": {"before": fragment, "after": ""}})


def test_model_findings_retain_source_and_reviewable_repair():
    draft, sources, graph = material()

    def judged(auditor, system, payload):
        result = accept(auditor, system, payload)
        if auditor == "coherence":
            result.update(
                verdict="insufficient",
                findings=[
                    {
                        "claim_id": draft["claims"][0]["id"],
                        "category": "insufficient",
                        "severity": "critical",
                        "rationale": "Missing condition",
                        "repair": {"before": "increased", "after": "reportedly increased"},
                    }
                ],
            )
        return result

    result = assurance.audit(draft, sources, graph, judged)
    assert result["complete"] and result["blockers"]
    finding = result["findings"][0]
    assert finding["auditor"] == "coherence" and finding["locator"] == draft["claims"][0]["locator"]
    assert "reportedly" in assurance.apply_repair(draft, finding)["text"]


def test_fixture_preview_and_abstention_cannot_sign():
    draft, sources, graph = material()
    preview = assurance.audit(draft, sources, graph, None)
    assert preview["fixture"] and not preview["complete"] and preview["blockers"]
    draft.update(claims=[], text="Insufficient evidence.", abstained=True)
    assert assurance.audit(draft, sources, graph, accept)["blockers"]


def test_tabular_recall_cannot_establish_final_answer_accuracy_but_a_caveat_is_allowed():
    draft, sources, graph = material(
        "Table 4. Session Metric@5 Recall NDCG. Time expansion 0.654 0.660."
    )
    error = edit(draft, "Final-answer accuracy reached 65.4%.")
    result = assurance.audit(error, sources, graph, accept)
    assert any(f["category"] == "category mismatch" for f in result["findings"])
    clean = edit(draft, "The retrieved sessions do not establish final answer accuracy.")
    assert not assurance.audit(clean, sources, graph, accept)["blockers"]


def test_negative_scope_statement_does_not_create_a_category_error():
    draft, sources, graph = material()
    clean = edit(draft, "Session Recall@5 is not final answer accuracy.")
    assert not assurance.audit(clean, sources, graph, accept)["blockers"]


def test_draft_does_not_assert_both_claim_and_opposite_without_citing_counterevidence():
    draft, sources, graph = material("Recall improved.\n\nRecall declined in another group.")
    first, second = draft["claims"]
    graph["edges"].append(
        {
            "source": second["passage_id"],
            "target": first["id"],
            "type": "contradicts",
            "passage_id": second["passage_id"],
            "locator": second["locator"],
        }
    )
    partial = {**draft, "text": first["text"], "claims": [first]}
    report = assurance.audit(partial, sources, graph, accept)
    assert any(
        f["category"] == "counterevidence" and f["severity"] == "warning"
        for f in report["findings"]
    )
    partial["counterevidence"] = [second["passage_id"]]
    assert not assurance.audit(partial, sources, graph, accept)["warnings"]


def test_interface_residue_remains_reviewable_when_style_judge_misses_it():
    draft, sources, graph = material("Session retrieval increased.")
    marked = edit(draft, "Session retrieval [Copy link] increased.")
    result = assurance.audit(marked, sources, graph, accept)
    issue = next(f for f in result["findings"] if f["category"] == "style")
    assert issue["origin"] == "deterministic" and issue["severity"] == "warning"
    assert assurance.apply_repair(marked, issue)["text"] == draft["text"]
    protected = edit(draft, 'Researchers used the phrase "[Copy link]" in their example.')
    assert not any(
        f["category"] == "style"
        for f in assurance.audit(protected, sources, graph, accept)["findings"]
    )


def test_local_auditors_compare_only_literal_measure_mentions():
    from research_navigator.assurance.auditors import observations

    draft, sources, graph = material("The estimated precision was 0.82.")
    draft = edit(draft, "The estimated sensitivity was 0.82.")
    requests = {}

    def judge(role, system, data):
        requests[role] = (system, data)
        return accept(role, system, data)

    assurance.audit(draft, sources, graph, judge, local=True)
    prompt, data = requests["coherence"]
    row = observations("coherence", data)[0]
    assert row["source_metrics"] == ["precision"] and row["draft_metrics"] == ["sensitivity"]
    assert "source_metrics" in prompt and "draft_metrics" in prompt
    assert "deletion patch" in requests["style"][0]
    assert len({json.dumps(v[1], sort_keys=True) for v in requests.values()}) == 1
    assurance.audit(draft, sources, graph, judge)
    assert requests["coherence"][1] == data
    assert "source_metrics" not in requests["coherence"][0]
    assert "deletion patch" not in requests["style"][0]


def test_local_coherence_explains_measure_edits_before_summary_verdict():
    from research_navigator.models.format import output

    data = {"draft": {"claims": [{"id": "C1"}]}, "passages": [{"id": "P1"}]}
    pair = {
        "claim_id": "C1",
        "passage_id": "P1",
        "changes": [],
        "source_quote": "Accuracy fell.",
        "draft_sentence": "Accuracy fell.",
    }
    data["comparison"] = [pair]
    for shape in output("coherence", data)["anyOf"]:
        assert list(shape["properties"])[-2:] == ["verdict", "findings"]
    # A harmless punctuation change also uses the expanded comparison. The decoder
    # gets exactly the same verdict options regardless of the kind of edit.
    pair.update(draft_sentence="Accuracy fell!", changes=[{"source": "fell.", "draft": "fell!"}])
    choices = set()
    for shape in output("coherence", data)["anyOf"]:
        assert list(shape["properties"])[-2:] == ["findings", "verdict"]
        choices.update(shape["properties"]["verdict"]["enum"])
    assert choices == {"supported", "contradicted", "insufficient", "category mismatch"}
    assert list(output("coherence", data, hosted=True)["properties"])[-2:] == [
        "verdict",
        "findings",
    ]
