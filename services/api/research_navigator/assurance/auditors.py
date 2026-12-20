"""S06, A04–A08. Independent evaluations consume identical frozen copies."""

import json
import re
from copy import deepcopy
from difflib import SequenceMatcher
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from ..evidence.ingest import digest
from ..evidence.retrieval import available
from .findings import Issue, apply_repair, finding
from .structural import structural

PROMPTS = Path(__file__).resolve().parents[4] / "prompts" / "auditors"
ROLES = ("coherence", "style", "topology")
DRAFT_FIELDS = (
    "text",
    "claims",
    "counterevidence",
    "limitations",
    "gaps",
    "gap_evidence",
    "hypotheses",
    "tests",
    "references",
)
BUNDLE_FIELDS = ("scores", "roadmap", "shortlist", "decision", "pilot", "ranking")


class Response(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    verdict: str
    rationale: str = Field(min_length=1, max_length=2000)
    evidence_ids: list[str] = Field(min_length=1)
    findings: list[Issue]


def _checked(auditor, answer, draft, passages):
    result = Response.model_validate(answer)
    options = (
        {"supported", "contradicted", "category mismatch", "insufficient"}
        if auditor == "coherence"
        else {"pass", "flag"}
    )
    if (
        result.verdict not in options
        or not result.rationale.strip()
        or (result.verdict in ("supported", "pass")) == bool(result.findings)
    ):
        raise ValueError("Invalid or inconsistent verdict")
    evidence = [
        {"id": key, "source_id": passages[key]["source_id"], "locator": passages[key]["locator"]}
        for key in result.evidence_ids
    ]
    claims = {c["id"]: c for c in draft["claims"]}
    for i, _ in enumerate(draft.get("gaps", []), 1):
        claims[f"gap-{i}"] = {"id": f"gap-{i}"}
    findings = []
    for item in result.findings:
        claim = claims[item.claim_id]
        severity = "critical" if auditor == "coherence" else item.severity
        f = finding(
            auditor,
            claim,
            item.category,
            item.rationale,
            severity,
            item.repair.model_dump() if item.repair else None,
        )
        if f["repair"]:
            apply_repair(draft, f)
        findings.append(f)
    return {
        "verdict": result.verdict,
        "rationale": result.rationale,
        "evidence": evidence,
        "evidence_ids": result.evidence_ids,
        "findings": findings,
        "complete": True,
    }


def checked_items(role, answer, draft, passages):
    """Quarantine broken items. Only a fully valid response can clear a judge."""
    try:
        return _checked(role, answer, draft, passages)
    except (ValueError, TypeError, KeyError, AttributeError, IndexError):
        items = answer.get("findings") if isinstance(answer, dict) else None
        if (
            not isinstance(items, list)
            or not 1 <= len(items) <= 100
            or answer.get("verdict") in ("pass", "supported")
        ):
            raise
        kept = []
        rejected = []
        for idx, item in enumerate(items):
            try:
                valid = _checked(role, {**answer, "findings": [item]}, draft, passages)
            except (ValueError, TypeError, KeyError, AttributeError, IndexError):
                rejected.append(idx)
            else:
                kept.extend(valid["findings"])
        if not kept:
            raise
        return {
            "complete": False,
            "verdict": "incomplete",
            "rationale": f"Recovered {len(kept)} findings. Quarantined {len(rejected)} invalid items. Reassessment required.",
            "findings": kept,
            "quarantined": rejected,
            "evidence": valid["evidence"],
            "evidence_ids": valid["evidence_ids"],
        }


def _comparison(draft, passages, graph):
    """Put short source spans beside the draft. No semantic classification here."""
    pairs = []
    for c in draft["claims"]:
        quote = c.get("quote") or ""
        passage = passages.get(c["passage_id"], {})
        if not quote or quote not in passage.get("text", ""):
            continue
        source, claim = quote.split(), c["text"].split()
        incoming = [
            edge["source"]
            for edge in graph["edges"]
            if edge["target"] == c["id"] and edge["type"] == "supports"
        ]
        pairs.append(
            {
                "claim_id": c["id"],
                "passage_id": c["passage_id"],
                "source_quote": quote,
                "draft_sentence": c["text"],
                "changes": [
                    {"source": " ".join(source[i:j]), "draft": " ".join(claim[k:l])}
                    for tag, i, j, k, l in SequenceMatcher(None, source, claim).get_opcodes()
                    if tag != "equal"
                ],
                "brackets": re.findall(r"\[[^\]]+\]", c["text"]),
                "incoming_support": incoming,
                "support_count": len(incoming),
            }
        )
    return pairs


def observations(role, payload):
    """Local grammar echoes literal inputs, never assigned categories or judgements."""
    keys = {
        "coherence": ("source_quote", "draft_sentence", "changes"),
        "style": ("brackets",),
        "topology": ("incoming_support", "support_count"),
    }
    rows = [
        {k: row[k] for k in ("claim_id", "passage_id", *keys[role])}
        for row in payload.get("comparison", [])
    ]
    if role == "style" and payload.get("section_review"):
        for row in rows:
            labels = row.pop("brackets")
            row["numeric_references"] = [x for x in labels if re.fullmatch(r"\[[0-9, ;–-]+\]", x)]
            row["other_brackets"] = [x for x in labels if x not in row["numeric_references"]]
    if role == "coherence":
        for row in rows:
            row["change_count"] = len(row["changes"])
            # Surface literal metric names only, leaving direction, caveats and verdict to the judge.
            metrics = (
                r"\b(?:recall(?:@\d+)?|accuracy|precision(?:@\d+)?|hit rate|F1|MRR|"
                r"nDCG(?:@\d+)?|AUC|RMSE|MAE|sensitivity|specificity)\b"
            )
            source = re.findall(metrics, row["source_quote"], re.IGNORECASE)
            draft = re.findall(metrics, row["draft_sentence"], re.IGNORECASE)
            if row["changes"] and (source or draft):
                row.update(source_metrics=source, draft_metrics=draft)
    # Large excerpts already appear in the input. Reserve space for the review itself.
    return rows if rows and len(json.dumps(rows)) <= 1000 else None


def audit(candidate: dict, sources: list, graph: dict, call, *, local=False) -> dict:
    """The gateway owns receipts and model policy. Never dispatch another judge's answer."""
    draft = candidate.get("draft", candidate)
    passages = available(sources)
    candidate_hash = digest(candidate)
    context = {k: candidate[k] for k in ("question", "scope", "matrix") if k in candidate}
    evidence_hash = digest([sources, graph, context] if context else [sources, graph])
    issues, singles = structural(draft, sources, passages, graph)
    # Restrict the context to the actual graph, references and linked passages.
    wanted = {e["passage_id"] for e in graph["edges"]} | {c["passage_id"] for c in draft["claims"]}
    wanted.update(draft.get("counterevidence", []))
    for link in draft.get("gap_evidence", []):
        wanted.update(link["support"] + link["against"])
    refs = [
        {k: s.get(k) for k in ("id", "title", "authors", "doi", "year", "version")}
        for s in sources
        if not s.get("excluded")
    ]
    selected = {k: v for k, v in passages.items() if k in wanted}
    payload = {
        **context,
        "candidate_hash": candidate_hash,
        "evidence_hash": evidence_hash,
        "draft": {k: draft[k] for k in DRAFT_FIELDS if k in draft},
        "bundle": {k: candidate[k] for k in BUNDLE_FIELDS if k in candidate},
        "graph": {k: graph[k] for k in ("nodes", "edges", "rules") if k in graph},
        "passages": list(selected.values()),
        "references": refs,
        "comparison": _comparison(draft, selected, graph),
    }
    if local and candidate.get("section_hash"):
        payload["section_review"] = True
    preview = call is None
    records = []
    for role in ROLES:
        system = (PROMPTS / f"{role}.md").read_text() + "\n" + (PROMPTS / "response.md").read_text()
        if local and (
            role == "style"
            or role == "coherence"
            and any("source_metrics" in r for r in observations(role, payload) or [])
        ):
            system += "\n" + (PROMPTS / f"local-{role}.md").read_text().strip()
        if payload.get("section_review") and role in ("style", "topology"):
            system = (
                (PROMPTS / f"manuscript-{role}.md").read_text()
                + "\n"
                + (PROMPTS / "response.md").read_text()
            )
        if role == "style" and not local:
            from . import style_review

            system = style_review.instruction(draft)
        elif draft.get("gaps") and role != "style":
            system += "\nCheck each gap against its linked evidence, contrary passages and search boundary. For a gap finding use claim_id gap-1, gap-2 etc in order, with null repair."
        record = {
            "auditor": role,
            "candidate_hash": candidate_hash,
            "evidence_hash": evidence_hash,
            "input_version": digest(payload),
            "prompt_version": digest(system),
            "complete": False,
            "verdict": "incomplete",
            "rationale": "No live evaluation in fixture preview",
            "evidence": [],
            "findings": [],
        }
        if not preview:
            try:
                answer = call(role, system, deepcopy(payload))
                if role == "style" and not local and "selections" in answer:
                    answer = style_review.convert(answer, draft, selected)
                if "observations" in answer:
                    echoed = observations(role, payload)
                    if not echoed or answer["observations"] != echoed:
                        raise ValueError("Mismatched evidence context")
                    # Do not duplicate the source quote in a potentially exportable record.
                    record["observations_hash"] = digest(echoed)
                    answer = {k: v for k, v in answer.items() if k != "observations"}
                record.update(checked_items(role, answer, draft, selected))
                issues.extend(record["findings"])
            except (
                ValueError,
                RuntimeError,
                OSError,
                KeyError,
                TypeError,
                AttributeError,
                IndexError,
            ) as exc:
                # Keep incomplete evaluations visible, without persisting a provider error body.
                record["rationale"] = "Evaluation failed or malformed · " + type(exc).__name__
        records.append(record)
    blockers = [f"{r['auditor']} · {r['rationale']}" for r in records if not r["complete"]]
    warnings = []
    if draft.get("fixture") or graph.get("fixture"):
        blockers.append("Fixture evidence cannot be signed")
    for index, f in enumerate(issues):
        f.update(
            target_version=candidate_hash, id=digest([candidate_hash, evidence_hash, index, f])[:20]
        )
        f.setdefault(
            "origin",
            "model"
            if any(f is entry for r in records for entry in r["findings"])
            else "deterministic",
        )
        (blockers if f["severity"] == "critical" else warnings).append(f["rationale"])
    return {
        "complete": all(r["complete"] for r in records),
        "candidate_hash": candidate_hash,
        "evidence_hash": evidence_hash,
        "audits": records,
        "findings": issues,
        "blockers": blockers,
        "warnings": warnings,
        "single_references": singles,
        "fixture": preview,
    }
