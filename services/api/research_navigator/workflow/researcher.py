"""M51. Researcher-authored proposals are revisions, never signatures."""

import networkx as nx

from ..models.gateway import digest
from .graph import check, graph
from .store import now

FIELDS = (
    "scope",
    "gap",
    "hypothesis",
    "significance",
    "test",
    "falsifier",
    "feasibility",
    "uncertainty",
)


def current(s, k):
    return next(
        (
            r
            for r in reversed(s.get("rounds", []))
            if r["node"] == k
            and r["choice"] == "author"
            and r["epoch"] == s.get("epochs", {}).get(k, 0)
            and r["authored"] == digest(s["results"][k])
        ),
        None,
    )


def directions(s, k):
    if not s.get("researcher_led"):
        return []
    upstream = nx.ancestors(graph(s), k)
    return [
        {"stage": r["node"], "decision": r["direction"]}
        for r in s.get("rounds", [])
        if r["node"] in upstream
        and r["choice"] == "accept"
        and r.get("direction")
        and r["epoch"] == s.get("epochs", {}).get(r["node"], 0)
        and s.get("reviewed", {}).get(r["node"]) == r["version"]
    ]


def save(s, k, actor, p, history):
    from .project import edit, reason, reviewer, text

    reviewer(actor)
    check(not history or history[-1]["choice"] != "question", "Wait for the outstanding answer")
    q = p.get("proposal")
    check(isinstance(q, dict), "Researcher proposal required")
    old = s["results"][k]
    available = {x["id"]: x["text"] for x in old["retrieval"]}
    claims = q.get("claims")
    check(isinstance(claims, list) and claims, "Select at least one source")
    clean = []
    for c in claims:
        pid = c["passage_id"]
        quote = text(c["quote"], "Quotation", 4000)
        check(pid in available and quote in available[pid], "Quote must match a retrieved passage")
        clean.append({"passage_id": pid, "text": text(c["text"], "Observation"), "quote": quote})
    proposal = {f: text(q.get(f), f, 1600) for f in FIELDS}
    support = [c["passage_id"] for c in clean if c["passage_id"] not in old["counterevidence"]]
    check(support, "Choose supporting evidence separately from contrary evidence")
    value = {
        **old,
        "claims": clean,
        "hypotheses": [proposal["hypothesis"]],
        "tests": [proposal["test"] + " Refuting observation — " + proposal["falsifier"]],
        "gaps": [proposal["gap"]],
        "gap_evidence": [
            {
                "scope": proposal["scope"],
                "missing": proposal["gap"],
                "support": support,
                "against": old["counterevidence"],
            }
        ],
        "limitations": list(dict.fromkeys([*old["limitations"], proposal["uncertainty"]])),
    }
    index = p.get("replace_index")
    if index is not None:
        questions = list(old["hypotheses"])
        check(
            type(index) is int and len(questions) > 1 and 0 <= index < len(questions),
            "Select a current hypothesis",
        )
        questions[index] = proposal["hypothesis"]
        check(len(set(questions)) == len(questions), "Keep distinct hypotheses")
        proposal["open_alternatives"] = [v for i, v in enumerate(questions) if i != index]
        value["hypotheses"] = questions
        value["tests"] = list(dict.fromkeys([*old["tests"], *value["tests"]]))
        replaced = {c["passage_id"] for c in clean}
        value["claims"] = [c for c in old["claims"] if c["passage_id"] not in replaced] + clean
        check(len(old["gaps"]) == len(old["gap_evidence"]), "Link existing gaps first")
        if proposal["gap"] not in old["gaps"]:
            value["gaps"] = old["gaps"] + value["gaps"]
            value["gap_evidence"] = old["gap_evidence"] + value["gap_evidence"]
        else:
            value["gaps"] = old["gaps"]
            value["gap_evidence"] = list(old["gap_evidence"])
            value["gap_evidence"][old["gaps"].index(proposal["gap"])] = {
                "scope": proposal["scope"],
                "missing": proposal["gap"],
                "support": support,
                "against": old["counterevidence"],
            }
    value.pop("text", None)
    value.pop("abstained", None)
    note = reason(p)
    edit(s, {"id": k, "value": value, "reason": note}, actor)
    s["rounds"].append(
        {
            "node": k,
            "actor": actor,
            "at": now(),
            "choice": "author",
            "reason": note,
            "revision": s["revision"],
            "epoch": s["epochs"][k],
            "version": p["version"],
            "authored": digest(s["results"][k]),
            "proposal": proposal,
            "passage_id": support[0],
        }
    )
    return False
