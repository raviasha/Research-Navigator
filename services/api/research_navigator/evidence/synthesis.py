"""Short, grounded section drafts. The server supplies approved revisions and a gated call."""

from copy import deepcopy
from pathlib import Path

from pydantic import Field

from ..assurance.policy import exact
from .graph import expand_graph, graph, reconcile
from .matrix import Record, locate, matrix, unique
from .registry import resolved
from .retrieval import available, search

PROMPTS = Path(__file__).resolve().parents[4] / "prompts" / "generation"


class Claim(Record):
    id: str
    text: str
    passage_id: str
    source_id: str
    locator: str
    quote: str


class GapEvidence(Record):
    support: list[str] = Field(min_length=1)
    against: list[str]
    scope: str
    missing: str


def review_map(draft, graph):
    """Keep the reviewed branch intact and bind its exact labels to the new prose."""
    from ..models.gateway import digest

    labels = {n["id"]: n["label"] for n in graph["nodes"] if n["type"] == "claim"}
    touched = {e[k] for e in graph["edges"] for k in ("source", "target")}
    return {
        "graph_hash": digest(graph),
        "draft_hash": digest(draft),
        "differences": [
            {"id": c["id"], "original": labels.get(c["id"]), "draft": c["text"]}
            for c in draft["claims"]
            if labels.get(c["id"]) != c["text"]
        ],
        "isolated": [
            n["id"]
            for n in graph["nodes"]
            if n["type"] in {"construct", "hypothesis", "experiment"} and n["id"] not in touched
        ],
    }


class Draft(Record):
    claims: list[Claim]
    counterevidence: list[str]
    limitations: list[str]
    gaps: list[str]
    gap_evidence: list[GapEvidence] = Field(default_factory=list)
    hypotheses: list[str]
    tests: list[str]
    text: str
    abstained: bool
    fixture: bool = False
    retrieval: list[dict] = Field(default_factory=list)


def _draft(data, passages):
    claims = [locate(item, passages, "id") for item in data["claims"]]
    text = "\n".join(item["text"] for item in claims) or "Insufficient evidence."
    checked = Draft.model_validate(
        {"text": text, "abstained": not claims, **data, "claims": claims}
    ).model_dump()
    if checked["text"] != text or checked["abstained"] != bool(not claims):
        raise ValueError("Every sentence must belong to a cited claim")
    unique(claims, "id")
    for c in claims:
        if not exact(c["quote"], passages[c["passage_id"]]["text"]):
            raise ValueError("Quote must match an exact passage span")
    if not set(checked["counterevidence"]) <= set(passages):
        raise ValueError("Missing contrary passage")
    anchors = checked["gap_evidence"]
    if anchors and len(anchors) != len(checked["gaps"]):
        raise ValueError("Provide one evidence record per open question")
    for row in anchors:
        ids = row["support"] + row["against"]
        if (
            not row["scope"].strip()
            or not row["missing"].strip()
            or len(set(ids)) != len(ids)
            or not set(ids) <= set(passages)
        ):
            raise ValueError(
                "Use distinct reviewed passages and describe the search scope and missing evidence"
            )
    return checked


def validate(kind, artifact, sources):
    """Validate an edited artifact against current evidence. Approval never comes from the artifact."""
    try:
        if kind == "synthesis":
            return _draft(artifact, available([s for s in sources if resolved(s)]))
        if kind == "matrix":
            return matrix(artifact, available(sources))
        if kind == "graph":
            return graph(artifact, available(sources))
    except (KeyError, AttributeError, TypeError) as error:
        raise ValueError("Invalid evidence artifact") from error
    raise ValueError("Unknown evidence operation")


def _fixture(kind, passages):
    if kind == "synthesis":
        return {
            "claims": [
                {"passage_id": p["id"], "text": p["text"], "quote": p["text"]} for p in passages
            ],
            "counterevidence": [],
            "limitations": ["Extractive preview only"] if passages else [],
            "gaps": [],
            "hypotheses": [],
            "tests": [],
        }
    claims = [{"passage_id": p["id"], "claim": p["text"]} for p in passages]
    if kind == "matrix":
        return {"rows": claims}
    return {"claims": claims, "relations": [], "rules": []}


def _selection(sources, question):
    """Keep the same addresses in both parallel branches, covering every paper."""
    candidates = available(sources)
    selected = {}
    for source in sources:
        for location in source.get("manifest_locations", []):
            matches = [
                p
                for p in source["passages"]
                if p["id"] in candidates
                and (f"PDF p. {p['page']}" == location or location + ":" in p["text"])
            ]
            if matches:
                ranked = search([{**source, "passages": matches}], question)
                # A cited page can straddle multiple passage boundaries.
                for chosen in ranked or matches[:1]:
                    selected[chosen["id"]] = candidates[chosen["id"]]
    for p in search(sources, question):
        if len(selected) >= 5:
            break
        selected[p["id"]] = candidates[p["id"]]
    covered = {p["source_id"] for p in selected.values()}
    for p in candidates.values():
        if p["source_id"] not in covered:
            selected[p["id"]] = p
            covered.add(p["source_id"])
    return selected


def generate(kind: str, sources: list, question: str, inputs: dict, call) -> dict:
    if kind not in ("matrix", "graph", "synthesis"):
        raise ValueError("Unknown generation task")
    payload = {"question": question}
    if kind == "synthesis":
        if (inputs.get("graph") or {}).get("held_rules"):
            raise ValueError("Complete Gate B review of held rules before synthesis")
        approved = {row["passage_id"] for row in inputs.get("matrix", {}).get("rows", [])}
        reviewed = [
            {**s, "passages": [p for p in s["passages"] if p["id"] in approved]}
            for s in sources
            if resolved(s)
        ]
        retrieval = search(reviewed, question)
        if not retrieval:
            return _draft({**_fixture(kind, []), "fixture": call is None}, {})
        if reconcile(inputs.get("matrix"), inputs.get("graph"), sources)["blockers"]:
            raise ValueError("Reconcile the evidence branches before synthesis")
        passages = {p["id"]: p for p in retrieval}
        # T24. The lexical top five and reviewer-approved contrary evidence
        # serve different purposes. Never assign an invented rank or score.
        reviewed_by_id = available(reviewed)
        for link in inputs["graph"]["edges"]:
            if link["type"] != "contradicts" or link["passage_id"] in passages:
                continue
            pid = link["passage_id"]
            if pid not in reviewed_by_id:
                raise ValueError("Reconcile the contrary passage with the approved matrix first")
            extra = {**reviewed_by_id[pid], "method": "reviewed-contradiction"}
            passages[pid] = extra
            retrieval.append(extra)
        if queries := inputs.get("followup_queries"):
            from .adaptive import retrieve

            extra = retrieve(reviewed, queries, {k: p["text"] for k, p in passages.items()})
            for hit in extra["selected"]:
                passages[hit["id"]] = hit
                retrieval.append(hit)
            payload["unmatched_questions"] = extra["unmatched"]
        payload.update(matrix=inputs["matrix"], graph=inputs["graph"])
    else:
        passages = _selection(sources, question)
    payload["passages"] = list(passages.values())
    try:
        if call is None:
            result = _fixture(kind, payload["passages"])
        else:
            result = call((PROMPTS / f"{kind}.md").read_text(), deepcopy(payload))
        if kind == "graph":
            result = expand_graph(result, passages, {s["id"]: s["title"] for s in sources})
            return graph({**result, "fixture": call is None}, passages)
        if kind == "matrix":
            return matrix({**result, "fixture": call is None}, passages)
        return _draft({**result, "retrieval": retrieval, "fixture": call is None}, passages)
    except (KeyError, AttributeError, TypeError) as error:
        raise ValueError("Invalid extraction or generation response") from error
