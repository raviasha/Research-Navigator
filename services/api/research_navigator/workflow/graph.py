"""M1 · workflow topology is separate from evidentiary links."""

import networkx as nx
from pydantic import BaseModel, Field

TYPES = {
    "ingest": ["gateA"],
    "gateA": ["matrix", "graph"],
    "matrix": ["gateB"],
    "graph": ["gateB"],
    "gateB": ["synthesis"],
    "synthesis": ["audit", "experiment"],
    "audit": ["gateC"],
    "gateC": [],
    "experiment": ["gateC"],
}
ROUTES = {
    "ingest": "local",
    "matrix": "specialist",
    "graph": "specialist",
    "synthesis": "frontier",
    "audit": "specialist",
}
GATES = {"gateA", "gateB", "gateC"}
ID = r"^[A-Za-z][A-Za-z0-9_-]{0,59}$"


class Node(BaseModel):
    id: str = Field(pattern=ID)
    kind: str
    x: float = Field(ge=-10000, le=10000)
    y: float = Field(ge=-10000, le=10000)


class Edge(BaseModel):
    id: str = Field(pattern=ID)
    source: str = Field(pattern=ID)
    target: str = Field(pattern=ID)


def nodes(s):
    return {n["id"]: n for n in s["nodes"]}


def graph(s):
    dag = nx.DiGraph()
    dag.add_nodes_from(nodes(s))
    dag.add_edges_from((e["source"], e["target"]) for e in s["edges"])
    return dag


def check(condition, message):
    if not condition:
        raise ValueError(message)


def validate(s, full=True):
    by = nodes(s)
    ids = [x["id"] for x in s["nodes"] + s["edges"]]
    check(
        len(ids) == len(set(ids)) <= 70
        and not set(ids) & {"constructor", "prototype", "__proto__"},
        "IDs must be unique",
    )
    kinds = [n["kind"] for n in s["nodes"]]
    check(set(kinds) <= set(TYPES), "Unknown operation")
    for g in GATES:
        check(
            kinds.count(g) == 1 and by.get(g, {}).get("kind") == g, "All review gates are required"
        )
    for n in s["nodes"]:
        check(n["id"] not in TYPES or n["id"] == n["kind"], "Reserved node ID")
    dag = graph(s)
    check(
        len(dag) == len(by) and dag.number_of_edges() == len(s["edges"]),
        "Unknown or duplicate connection",
    )
    check(nx.is_directed_acyclic_graph(dag), "A workflow cannot contain cycles")
    for a, b in dag.edges:
        check(by[b]["kind"] in TYPES[by[a]["kind"]], "Incompatible ports or review bypass")
    if full:
        for k, n in by.items():
            if n["kind"] == "synthesis":
                check(
                    any(by[t]["kind"] == "audit" for t in dag.successors(k)),
                    "Every synthesis requires an audit",
                )
            if n["kind"] in ("audit", "experiment"):
                check(dag.in_degree(k) == 1, "Each auditor node must receive exactly one candidate")
        check(
            set(kinds) >= set(TYPES) - {"experiment"},
            "All five operations and three gates are required",
        )
        for k, n in by.items():
            check(n["kind"] == "ingest" or dag.in_degree(k), "An input is disconnected")
            check(n["kind"] == "gateC" or dag.out_degree(k), "An output is disconnected")
    return dag


def blank(kind, private):
    return {
        "status": "ready" if kind == "ingest" else "waiting",
        "route": ("local" if private else ROUTES[kind]) if kind in ROUTES else "deterministic",
        "task": kind,
        "template": "v1",
        "schema": kind + ".v1",
    }


def default(private):
    coords = [(0, 0), (350, 0), (0, 172), (350, 172), (0, 344), (350, 344), (350, 516), (0, 516)]
    return {
        "nodes": [
            dict(id=k, kind=k, x=x, y=y, **blank(k, private)) for k, (x, y) in zip(TYPES, coords)
        ],
        "edges": [
            {"id": f"e-{k}-{t}", "source": k, "target": t}
            for k, targets in TYPES.items()
            for t in targets
            if "experiment" not in (k, t)
        ],
    }


def invalidate(s, roots):
    dag = graph(s)
    affected = set(roots)
    for root in roots:
        if root in dag:
            affected.update(nx.descendants(dag, root))
    if affected:
        affected.add("gateC")
    for entry in s.get("experiments", []):
        if entry["node"] in affected:
            entry["obsolete"] = True
    for k in affected:
        if s.get("iterative"):
            from .quality import remember

            kind = nodes(s).get(k, {}).get("kind")
            remember(s, k, kind if kind in ROUTES else None)
            for field in ("reviewed", "suggestions", "followups"):
                s[field].pop(k, None)
            epochs = s.setdefault("epochs", {})
            epochs[k] = epochs.get(k, 0) + 1
        for collection in ("approvals", "results", "errors"):
            s[collection].pop(k, None)
        n = nodes(s).get(k)
        if n:
            n["status"] = "stale"
    if any(n["kind"] == "synthesis" and n["id"] in affected for n in s["nodes"]):
        from .. import decisions

        s["decisions"] = decisions.invalidate(s["decisions"])
    if "gateB" in affected:
        s["logic"] = None
    if "gateC" in affected:
        s["dispositions"] = {}
    if s.get("active", {}).get("node") in affected:
        s["active"]["stale"] = True


def change(s, p):
    old = nodes(s)
    proposed = []
    for raw in p["nodes"]:
        n = Node.model_validate(raw).model_dump()
        previous = old.get(n["id"])
        if previous:
            check(n["kind"] == previous["kind"], "Replace a node with a new ID")
        proposed.append({**(previous or blank(n["kind"], s["private"])), **n})
    edges = [Edge.model_validate(e).model_dump() for e in p["edges"]]
    next_state = {**s, "nodes": proposed, "edges": edges}
    validate(next_state, False)
    touched = {e["target"] for e in edges + s["edges"] if e not in edges or e not in s["edges"]}
    removed = set(old) - set(nodes(next_state))
    if touched or removed:
        invalidate(s, removed | touched)
    s.update(nodes=proposed, edges=edges)
    if touched or removed or set(nodes(s)) - set(old):
        invalidate(s, touched | removed | {"gateC"})
