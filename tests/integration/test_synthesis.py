"""W12–15 · T06–07. Controlled specialist and frontier responses; no live inference."""

from copy import deepcopy

import pytest
from research_navigator import evidence


def corpus():
    return [
        {**evidence.ingest(f"{n}.txt", body, {}), "resolution": "Reviewed catalogue entry"}
        for n, body in enumerate(
            (
                b"Temporal retrieval improved session Recall@5 by five percentage points.",
                b"Temporal retrieval declined in another subgroup.",
            )
        )
    ]


def branches(sources):
    return {
        k: evidence.generate(k, sources, "temporal retrieval", {}, None)
        for k in ("matrix", "graph")
    }


def test_matrix_and_graph_share_claim_keys_and_expose_missing_definitions():
    sources = corpus()
    inputs = branches(sources)
    matrix, graph = inputs.values()
    assert matrix["fixture"] and graph["fixture"]
    assert len(matrix["rows"]) == 2
    for row in matrix["rows"]:
        assert row["mechanism"] == "unknown" and row["uncertainty"] == "unknown"
        assert any(
            e["source"] == row["passage_id"]
            and e["target"] == row["claim_id"]
            and e["locator"] == row["locator"]
            for e in graph["edges"]
        )
    report = evidence.reconcile(matrix, graph, sources)
    assert not report["blockers"] and report["warnings"]
    altered = deepcopy(graph)
    altered["edges"] = [e for e in altered["edges"] if e["type"] != "supports"]
    assert evidence.reconcile(matrix, altered, sources)["blockers"]
    altered = deepcopy(matrix)
    altered["rows"][0]["claim"] = "All populations improved."
    assert evidence.reconcile(altered, graph, sources)["warnings"] != report["warnings"]
    assert evidence.reconcile(matrix, graph, [sources[1]])["blockers"]


def test_specialist_uses_stable_references_without_being_allowed_to_approve_rules():
    sources = corpus()
    p = sources[0]["passages"][0]

    def specialist(system, payload):
        assert p["id"] in str(payload["passages"])
        return {
            "claims": [{"passage_id": d["id"], "claim": d["text"]} for d in payload["passages"]],
            "rules": [{"claim_id": p["claim_id"], "passage_id": p["id"], "op": "=", "value": 5}],
            "relations": [],
        }

    graph = evidence.generate("graph", sources, "temporal retrieval", {}, specialist)
    assert not graph["fixture"] and graph["rules"][0]["approved"] is False
    assert graph["rules"][0]["locator"] == p["locator"]
    bad = deepcopy(graph)
    bad["rules"][0]["approved"] = True
    with pytest.raises(ValueError):
        evidence.validate("graph", bad, sources)
    bad = deepcopy(graph)
    bad["edges"][0]["target"] = "invented"
    with pytest.raises(ValueError):
        evidence.validate("graph", bad, sources)


def test_frontier_receives_ranked_passages_and_returns_only_located_claims():
    sources = corpus()
    first, other = (s["passages"][0] for s in sources)
    inputs = branches(sources)

    def frontier(system, payload):
        assert payload["passages"][0]["rank"] == 1
        assert {p["id"] for p in payload["passages"]} == {first["id"], other["id"]}
        assert "matrix" in payload and "graph" in payload
        return {
            "claims": [
                {
                    "passage_id": first["id"],
                    "text": "Temporal retrieval improved in one group.",
                    "quote": "improved session Recall@5",
                }
            ],
            "counterevidence": [other["id"]],
            "limitations": ["Population uncertain."],
            "gaps": ["Which group?"],
            "hypotheses": ["Effects may differ by group."],
            "tests": ["Compare the two groups."],
        }

    draft = evidence.generate("synthesis", sources, "temporal retrieval", inputs, frontier)
    assert not draft["fixture"] and not draft["abstained"]
    assert draft["counterevidence"] == [other["id"]]
    assert draft["claims"][0]["locator"] == first["locator"]
    assert draft["claims"][0]["id"] == first["claim_id"]
    assert draft["text"] == draft["claims"][0]["text"]
    for field, value in [
        ("passage_id", "imaginary"),
        ("locator", "p. 9"),
        ("quote", "never mentioned"),
    ]:
        wrong = deepcopy(draft)
        wrong["claims"][0][field] = value
        with pytest.raises(ValueError):
            evidence.validate("synthesis", wrong, sources)
    with pytest.raises(ValueError):
        evidence.validate("synthesis", draft, [{**sources[0], "excluded": True}, sources[1]])
    with pytest.raises(ValueError):
        evidence.validate("synthesis", {**draft, "text": "extra prose"}, sources)


def test_uncited_and_unsupported_questions_abstain_before_a_model_call():
    sources = corpus()

    def unexpected(*args):
        pytest.fail("No evidence should cause pre-dispatch abstention")

    empty = evidence.generate(
        "synthesis", sources, "exoplanet temperatures", branches(sources), unexpected
    )
    assert empty["abstained"] and not empty["claims"] and empty["retrieval"] == []
    pending = [{**s, "resolution": ""} for s in sources]
    unverified = evidence.generate("synthesis", pending, "temporal", branches(pending), unexpected)
    assert unverified["abstained"] and not unverified["claims"]

    def abstain(system, payload):
        return {
            "claims": [],
            "counterevidence": [],
            "limitations": [],
            "gaps": [],
            "hypotheses": [],
            "tests": [],
        }

    assert evidence.generate(
        "synthesis", sources, "temporal temperature", branches(sources), abstain
    )["abstained"]


def test_rejected_evidence_must_not_appear_in_inputs_or_draft():
    sources = corpus()
    sources[0]["rejected"] = [sources[0]["passages"][0]["id"]]
    inputs = branches(sources)
    draft = evidence.generate("synthesis", sources, "temporal retrieval", inputs, None)
    assert len(draft["claims"]) == 1 and draft["fixture"]
    assert "improved" not in str(inputs)
    assert "improved" not in str(draft)


def test_matrix_rows_fill_unknown_fields_and_reject_duplicate_claims():
    sources = corpus()

    def align(system, payload):
        return {
            "rows": [
                {"passage_id": p["id"], "claim": p["text"], "construct": "retrieval"}
                for p in payload["passages"]
            ]
        }

    matrix = evidence.generate("matrix", sources, "retrieval", {}, align)
    assert matrix["rows"][0]["outcome"] == "unknown"
    matrix["rows"].append(matrix["rows"][0])
    with pytest.raises(ValueError):
        evidence.validate("matrix", matrix, sources)


def test_local_sample_matrix_contains_verified_manifest_locations():
    import json
    from pathlib import Path

    sources = []
    for entry in json.loads(Path("fixtures/corpus/manifest.json").read_text()):
        path = Path(".local/papers") / entry["file"]
        if not path.exists():
            pytest.skip("Optional local public PDF import")
        source = evidence.ingest(entry["file"], path.read_bytes(), entry)
        assert source["hash"] == entry["hash"]
        sources.append({**source, "resolution": "Checked local example"})
    question = "How do assistant replies and indexing choices affect session Recall@5?"
    inputs = {k: evidence.generate(k, sources, question, {}, None) for k in ("matrix", "graph")}
    draft = evidence.generate("synthesis", sources, question, inputs, None)
    assert any("Table 4:" in p["text"] and "0.639" in p["text"] for p in draft["retrieval"])
    assert any("Table 9:" in p["text"] and "0.683" in p["text"] for p in draft["retrieval"])
    assert any(
        p["page"] == 13 and "only use user messages" in p["text"] for p in draft["retrieval"]
    )
    assert not evidence.reconcile(*inputs.values(), sources)["blockers"]
    assert len(draft["retrieval"]) <= 5


def test_measure_link_to_another_passage_needs_review():
    docs = [
        evidence.ingest(
            "examples.txt", b"Session retrieval uses Recall@5.\n\nRainfall uses millimeters.", {}
        )
    ]
    matrix = evidence.generate("matrix", docs, "retrieval rainfall", {}, None)
    graph = evidence.generate("graph", docs, "retrieval rainfall", {}, None)
    a, b = docs[0]["passages"]
    graph["edges"].append(
        {
            "source": a["id"],
            "target": b["claim_id"],
            "passage_id": a["id"],
            "locator": a["locator"],
            "type": "measures",
        }
    )
    assert any("measurement" in x for x in evidence.reconcile(matrix, graph, docs)["warnings"])


def test_decimal_table_entries_and_line_breaks_can_be_linked_to_examples():
    from research_navigator import decisions

    d = decisions.initial()
    for cid, excerpt in (
        ("H1", "Table 4. 0.639 0.654 0.624"),
        ("H2", "Assis-\ntant responses omitted"),
        ("H3", "Table 9. BM25 0.634 0.683"),
    ):
        d = decisions.apply(
            d,
            "link",
            {
                "candidate": cid,
                "claim": cid,
                "reason": "Compared original unit",
                "draft": {"claims": [{"id": cid, "text": excerpt}]},
            },
            "Sam",
        )
    assert decisions.grounded(d)
    with pytest.raises(ValueError):
        decisions.apply(
            d,
            "link",
            {
                "candidate": "H1",
                "claim": "x",
                "reason": "Wrong order of magnitude",
                "draft": {"claims": [{"id": "x", "text": "163.99 165.4 162.4"}]},
            },
            "Sam",
        )


def test_cross_claim_qualifications_require_review():
    docs = [evidence.ingest("test.txt", b"Rainfall.\n\nRecall.", {})]
    m, g = [
        evidence.generate(kind, docs, "rainfall recall", {}, None) for kind in ("matrix", "graph")
    ]
    a, b = docs[0]["passages"]
    g["edges"].append(
        {
            "source": a["id"],
            "target": b["claim_id"],
            "type": "qualifies",
            "passage_id": a["id"],
            "locator": a["locator"],
        }
    )
    assert any("qualification" in w for w in evidence.reconcile(m, g, docs)["warnings"])
