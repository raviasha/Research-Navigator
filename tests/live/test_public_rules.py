"""M4 · P1-01 live translation of public numerical review copies. Never auto-approve."""

import json
import os
from pathlib import Path
from uuid import uuid4

import pytest
from research_navigator import evidence
from research_navigator.assurance.rules import SCOPE, Rule
from research_navigator.models.gateway import Gateway


@pytest.mark.skipif(
    os.getenv("RN_TEST_PUBLIC_RULES") != "1", reason="Opt in to specialist translation"
)
def test_specialist_proposes_scoped_rules_for_separate_review():
    # A copy of the published development findings and one deliberately incompatible
    # assertion. Only the assertions and shared scope are sent. The evaluation key
    # stays in the assertions after the call.
    case = (
        "In run H2-study, RN-BM25-1.0 on LongMemEval-S cleaned 98d7416, development split, "
        "20 single-session-assistant questions, the difference in session Recall@5 for "
        "mixed minus user-only indexing at {} words per session was {} percentage points."
    )
    data = "\n\n".join(
        case.format(cap, value) for cap, value in [(128, "+5"), (128, "at most 0"), (64, "-5")]
    )
    copy = evidence.ingest("public-review-copy.txt", data.encode(), {})
    system_path = Path("prompts/generation/graph.md")
    calls = []
    run = uuid4().hex
    folder = Path(".local/assurance-rerun", run)
    folder.mkdir(parents=True)
    service = Gateway(Path(".local"))
    report = {
        "run_id": run,
        "origin": "Live specialist on a controlled public review copy",
        "receipts": calls,
        "approval": None,
        "source": copy,
    }

    def ask(system, payload):
        assert system == system_path.read_text()
        report["proposal"] = service.ask("specialist", "graph", system, payload, False, calls)
        return report["proposal"]

    try:
        g = evidence.generate(
            "graph",
            [copy],
            "Compare mixed minus user-only indexing for session Recall@5 in the development split. Treat each numerical statement as a separate scoped rule. Use identical scope values where the same estimate is described.",
            {},
            ask,
        )
        report["graph"] = g
        rules = g["rules"]
        assert len(rules) == 3
        by_location = {r["passage_id"]: r for r in rules}
        ordered = [Rule.model_validate(by_location[p["id"]]) for p in copy["passages"]]
        assert all(not r.approved and not r.ambiguous for r in ordered)
        assert all(
            getattr(ordered[0], key) == getattr(ordered[1], key)
            and str(getattr(ordered[0], key)).casefold() not in {"none", "unknown", "unspecified"}
            for key in SCOPE
        )
        assert [(r.cap, r.op, r.value) for r in ordered] == [
            (128, "=", 5),
            (128, "<=", 0),
            (64, "=", -5),
        ]
        assert all(r.metric == ordered[0].metric and r.unit == ordered[0].unit for r in ordered)
    finally:
        (folder / "public-rules.json").write_text(json.dumps(report, indent=2))
        print(folder)
