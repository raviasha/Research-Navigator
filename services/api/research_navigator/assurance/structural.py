"""Deterministic reference integrity, scope guards and evidence traversal."""

import re

import networkx as nx

from ..evidence.registry import resolved
from .findings import QUOTED, finding


def _scope(claim, passage):
    text = claim["text"].casefold()
    source = passage["text"].casefold()
    recall = "recall@5" in source or (
        "metric@5" in source and "recall" in source and "session" in source
    )
    accuracy = r"answer(?:ing)?[-\s]+accuracy"
    caveat = r"\b(?:not|cannot|neither|without)\b[^.;\n]{0,60}" + accuracy
    if (
        recall
        and re.search(accuracy, text)
        and not re.search(accuracy, source)
        and not re.search(caveat, text)
    ):
        yield finding(
            "coherence",
            claim,
            "category mismatch",
            "Session retrieval does not establish final answer accuracy.",
        )
    if "percentage points" in source and re.search(r"\d\s*(?:%|percent\b)", text):
        yield finding(
            "coherence",
            claim,
            "unit mismatch",
            "Check relative percentages against the reported percentage-point difference.",
        )
    if (
        "tacit" in text
        and "written procedure" in source
        and "tacit" not in source
        and not re.search(r"\b(no|not|cannot|without|unclear)\b", text)
    ):
        yield finding(
            "coherence",
            claim,
            "insufficient",
            "Supply the premise linking experiential knowledge to explicit procedures, or narrow the claim.",
        )
    # Do not treat UI terms inside quotations as pasted application controls.
    visible = re.sub(QUOTED, lambda m: " " * len(m.group()), claim["text"])
    for match in re.finditer(
        r"\[(?:Copy link|Copy code|Show more|Edit citation)\]", visible, re.IGNORECASE
    ):
        span = match.group()
        if visible[match.end() :].startswith(" ") and visible[: match.start()].endswith(" "):
            span += " "
        yield finding(
            "style",
            claim,
            "style",
            "Review the pasted interface label.",
            "warning",
            {"before": span, "after": ""} if claim["text"].count(span) == 1 else None,
        )


def structural(draft, sources, passages, graph):
    claims = draft["claims"]
    by_id = {c["id"]: c for c in claims}
    source_by_id = {s["id"]: s for s in sources}
    nodes = {n["id"]: n["type"] for n in graph["nodes"]}
    issues = []
    singles = []

    def flag(claim, category, reason, severity="critical"):
        issues.append(finding("topology", claim, category, reason, severity))

    if not claims or draft.get("abstained"):
        flag({}, "insufficient", "The section abstained or has no grounded claims.")
    if len(by_id) != len(claims) or len(nodes) != len(graph["nodes"]):
        flag({}, "duplicate", "Resolve duplicate claim or evidence node IDs.")
    if draft["text"] != "\n".join(c["text"] for c in claims):
        flag({}, "unsupported", "Prose and cited claims disagree.")
    support = nx.DiGraph()
    support.add_nodes_from(nodes)
    papers = set()
    cited = {c["passage_id"] for c in claims} | set(draft.get("counterevidence", []))
    for e in graph["edges"]:
        a, b = e["source"], e["target"]
        p = passages.get(e["passage_id"])
        target = by_id.get(b, {"id": b, "locator": e.get("locator")})
        if a not in nodes or b not in nodes:
            flag(target, "open premise", "Missing evidence endpoint.")
            continue
        if not p or p["locator"] != e["locator"] or (nodes[a] == "passage" and p["id"] != a):
            flag(target, "disconnected", "The edge has no exact passage at its stated locator.")
            continue
        if (
            e["type"] == "derived-from"
            and a == p["id"]
            and b == p["source_id"]
            and nodes[b] == "paper"
        ):
            papers.add((a, b))
        if e["type"] == "supports":
            support.add_edge(a, b, passage=p["id"])
        elif e["type"] == "contradicts" and b in by_id and p["id"] not in cited:
            issues.append(
                finding(
                    "coherence",
                    {
                        **target,
                        "passage_id": p["id"],
                        "source_id": p["source_id"],
                        "locator": p["locator"],
                    },
                    "counterevidence",
                    "Review the contrary passage omitted from the draft.",
                    "warning",
                )
            )
        elif e["type"] == "derived-from" and nodes[a] == nodes[b] == "claim":
            support.add_edge(b, a, passage=p["id"])
    for component in nx.strongly_connected_components(support):
        for node in component:
            if len(component) > 1 or support.has_edge(node, node):
                flag(
                    by_id.get(node, {"id": node}),
                    "circular",
                    "Break the circular support path and cite an external premise.",
                )
    for key, kind in nodes.items():
        if kind == "paper" and not any(sid == key for _, sid in papers):
            flag({"id": key, "source_id": key}, "orphan", "Paper has no linked passage.")
        if kind == "claim" and not support.in_degree(key):
            flag(by_id.get(key, {"id": key}), "open premise", "Claim lacks supporting evidence.")
    for c in claims:
        pid, sid, cid = c["passage_id"], c["source_id"], c["id"]
        p = passages.get(pid)
        if not p or p["source_id"] != sid or p["locator"] != c["locator"]:
            flag(c, "disconnected", "Citation is missing, excluded or incorrectly located.")
            continue
        if not resolved(source_by_id[sid]):
            issues.append(
                finding("identity", c, "identity", "Resolve this document version at Gate A.")
            )
        if not c.get("quote", "").strip() or c["quote"] not in p["text"]:
            flag(c, "quote", "Selected quotation is absent from the cited evidence.")
        for quote in re.finditer(QUOTED, c["text"]):
            if quote.group()[1:-1] not in p["text"]:
                flag(c, "quote", "Quotation in the prose differs from the passage.")
        if (
            nodes.get(cid) != "claim"
            or nodes.get(pid) != "passage"
            or p["claim_id"] != cid
            or (pid, sid) not in papers
            or not support.has_edge(pid, cid)
        ):
            flag(c, "disconnected", "The cited passage has no valid supporting edge to this claim.")
        elif support.in_degree(cid) == 1:
            singles.append({"claim_id": cid, "passage_id": pid, "locator": p["locator"]})
        issues.extend(_scope(c, p))
    for pid in draft.get("counterevidence", []):
        if pid not in passages or not resolved(source_by_id[passages[pid]["source_id"]]):
            flag({}, "identity", "Contrary evidence is missing or unresolved.")
    for ref in draft.get("references", []):
        if ref not in {c["source_id"] for c in claims}:
            flag({"id": ref, "source_id": ref}, "unused", "Review unused reference.", "warning")
    return issues, singles
