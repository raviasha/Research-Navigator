"""Located evidence relationships. These edges never schedule a workflow task."""

from typing import Literal

from pydantic import Field, ValidationError

from ..assurance.rules import Rule
from .matrix import Record, locate, matrix, unique
from .retrieval import available


class Node(Record):
    id: str
    type: Literal[
        "paper", "passage", "claim", "construct", "hypothesis", "experiment", "contradiction"
    ]
    label: str


class Edge(Record):
    source: str
    target: str
    type: Literal["supports", "contradicts", "qualifies", "measures", "derived-from"]
    passage_id: str
    locator: str


class HeldRule(Record):
    id: str
    reason: str
    rule: dict


def partition(rules, passages, nodes):
    """Only hold numerical errors. Bad anchors, extra fields and approvals still fail."""
    from decimal import Decimal, InvalidOperation

    from ..models.gateway import digest

    valid, held = [], []
    claims = {n["id"] for n in nodes if n["type"] == "claim"}
    for i, rule in enumerate(rules):
        locate(rule, passages)
        if rule.get("approved", False) is not False or rule["claim_id"] not in claims:
            raise ValueError("Rule needs an unapproved, located claim")
        reasons = []
        try:
            Rule.model_validate(rule)
        except ValidationError as exc:
            for issue in exc.errors():
                if issue["loc"] not in ((), ("value",), ("upper",), ("rounding",), ("op",)):
                    raise
                reasons.append(issue["msg"].removeprefix("Value error, "))
        for side in ("left", "right"):
            try:
                Decimal(str(rule.get(side, "")).strip().rstrip("%"))
            except InvalidOperation:
                continue
            reasons.append("Name the compared methods or groups instead of using measured values")
            break
        if reasons:
            held.append({"id": digest([i, rule]), "rule": rule, "reason": " · ".join(reasons)})
        else:
            valid.append(rule)
    return {"rules": valid, **({"held_rules": held} if held else {})}


class Graph(Record):
    nodes: list[Node] = Field(min_length=1)
    edges: list[Edge]
    rules: list[Rule]
    held_rules: list[HeldRule] | None = None
    fixture: bool = False


def expand_graph(data, passages, titles):
    """Expand a compact specialist response using only canonical source identifiers."""
    if set(data) - {"claims", "relations", "rules", "nodes"}:
        raise ValueError("Unexpected graph proposal fields")
    nodes = list(data.get("nodes", []))
    links = []
    papers = set()
    for item in data["claims"]:
        p = passages[item["passage_id"]]
        sid = p["source_id"]
        if sid not in papers:
            nodes.append({"id": sid, "type": "paper", "label": titles[sid]})
            papers.add(sid)
        nodes.extend(
            [
                {"id": p["id"], "type": "passage", "label": p["locator"]},
                {"id": p["claim_id"], "type": "claim", "label": item["claim"]},
            ]
        )
        for target, kind in [(sid, "derived-from"), (p["claim_id"], "supports")]:
            links.append(
                {
                    "source": p["id"],
                    "target": target,
                    "type": kind,
                    "passage_id": p["id"],
                    "locator": p["locator"],
                }
            )
    for link in data["relations"]:
        links.append({"locator": passages[link["passage_id"]]["locator"], **link})
    rules = [{"locator": passages[r["passage_id"]]["locator"], **r} for r in data["rules"]]
    return {"nodes": nodes, "edges": links, **partition(rules, passages, nodes)}


def graph(data, passages):
    checked = Graph.model_validate(data).model_dump(exclude_none=True)
    unique(checked["nodes"], "id")
    nodes = {n["id"]: n["type"] for n in checked["nodes"]}
    ids = {
        "paper": {p["source_id"] for p in passages.values()},
        "passage": set(passages),
        "claim": {p["claim_id"] for p in passages.values()},
    }
    if any(kind in ids and key not in ids[kind] for key, kind in nodes.items()):
        raise ValueError("Graph references an unknown paper, passage or claim")
    for edge in checked["edges"]:
        p = passages.get(edge["passage_id"])
        if not p or p["locator"] != edge["locator"] or nodes.get(p["id"]) != "passage":
            raise ValueError("Invalid relationship locator")
        if edge["source"] not in nodes or edge["target"] not in nodes:
            raise ValueError("Missing relationship endpoint")
        if nodes[edge["source"]] == "passage" and edge["source"] != p["id"]:
            raise ValueError("Relationship cites the wrong passage")
        if nodes[edge["target"]] == "paper" and edge["target"] != p["source_id"]:
            raise ValueError("Relationship cites the wrong paper")
    for held in checked.get("held_rules", []):
        locate(held["rule"], passages)
        if nodes.get(held["rule"]["claim_id"]) != "claim":
            raise ValueError("Missing held claim")
    for rule in checked["rules"]:
        locate(rule, passages)
        if rule["approved"] or nodes.get(rule["claim_id"]) != "claim":
            raise ValueError("Rules require a linked claim and separate reviewer approval")
    if partition(checked["rules"], passages, checked["nodes"]).get("held_rules"):
        raise ValueError("Correct the numerical comparison before adding it to the graph")
    return checked


def reconcile(matrix_data, graph_data, sources):
    blockers = []
    warnings = []
    try:
        passages = available(sources)
        rows = matrix(matrix_data, passages)["rows"]
        checked = graph(graph_data, passages)
        claims = {n["id"]: n["label"] for n in checked["nodes"] if n["type"] == "claim"}
        edges = {(e["source"], e["type"], e["target"]) for e in checked["edges"]}
        attached = {v for a, _, b in edges for v in (a, b)}
        for n in checked["nodes"]:
            if n["type"] in ("construct", "experiment", "hypothesis") and n["id"] not in attached:
                warnings.append(f"{n['id']} · Unlinked concept. Check its role before using it.")
        for edge in checked["edges"]:
            if (
                edge["type"] in {"measures", "qualifies"}
                and edge["target"] in claims
                and edge["target"] != passages[edge["passage_id"]]["claim_id"]
            ):
                link = "measurement" if edge["type"] == "measures" else "qualification"
                warnings.append(
                    f"{edge['target']} · Review {link} linked to a different passage at {edge['locator']}"
                )
        if set(claims) != {r["claim_id"] for r in rows}:
            blockers.append("Claim IDs disagree between the two branches")
        for row in rows:
            pid, cid = row["passage_id"], row["claim_id"]
            if (pid, "supports", cid) not in edges or (
                pid,
                "derived-from",
                row["source_id"],
            ) not in edges:
                blockers.append(f"{cid} · Missing path from the cited paper to the claim")
            if claims.get(cid) != row["claim"]:
                warnings.append(f"{cid} · Compare the wording proposed by each branch")
            unknown = [
                k for k in ("theory", "construct", "mechanism", "outcome") if row[k] == "unknown"
            ]
            if unknown:
                warnings.append(f"{cid} · Review missing definitions for " + ", ".join(unknown))
            if any(e[1] == "contradicts" and e[2] == cid for e in edges):
                warnings.append(f"{cid} · Review contradictory evidence")
    except (KeyError, AttributeError, TypeError, ValueError):
        blockers.append("Revalidate the branch schemas and their source identifiers")
    return {"blockers": blockers, "warnings": warnings}
