"""T37. Fixed local F1 sensitivity check on human-supplied aggregate counts."""

from ..models.gateway import digest
from .graph import check, nodes, validate
from .project import reason, reviewer, text
from .store import now


def evaluate(m, t):
    support = list(map(sum, m))
    predicted = list(map(sum, zip(*m)))
    n = sum(support)
    f = [2 * r[i] / (support[i] + predicted[i]) for i, r in enumerate(m)]
    scores = {
        "micro": sum(r[i] for i, r in enumerate(m)) / n,
        "macro": sum(f) / len(f),
        "weighted": sum(a * b for a, b in zip(f, support)) / n,
    }
    return dict(
        **scores,
        n=n,
        per_class=f,
        robust=min(scores.values()) >= t,
        limitation="Averaging sensitivity on supplied counts only. No retraining or independent verification of labels.",
    )


def binding(s, k):
    dag = validate(s)
    check(nodes(s).get(k, {}).get("kind") == "experiment", "Choose a validation node")
    parent = next(dag.predecessors(k))
    draft = s["results"].get(parent)
    check(
        draft and (not s.get("iterative") or s["reviewed"].get(parent) == digest(draft)),
        "Review the section first",
    )
    return digest([s["id"], k, parent, draft]), draft


def reviewed(s, k):
    r = s["results"][k]
    check(
        r["basis"] == binding(s, k)[0] and r["decision"] in ("admit", "withhold"),
        "Review this exact experiment",
    )
    return {
        field: r[field]
        for field in (
            "node",
            "basis",
            "threshold",
            "method",
            "plan",
            "result",
            "receipt",
            "decision",
            "reviewer",
            "reviewed",
        )
    }


def apply(s, k, p, actor):
    basis, draft = binding(s, k)
    check(
        not s["running"] and k not in s["results"] and "gateC" not in s["approvals"],
        "Validation unavailable",
    )
    history = s.setdefault("experiments", [])
    item = next((x for x in history if x["node"] == k and not x.get("obsolete")), None)
    action = p.get("action")
    if action == "plan":
        check(not item or "receipt" not in item, "Review the existing run")
        m = p.get("matrix")
        check(
            isinstance(m, list)
            and 2 <= len(m) <= 10
            and all(
                isinstance(row, list)
                and len(row) == len(m)
                and all(type(v) is int and 0 <= v <= 1000000 for v in row)
                and sum(row) > 0
                for row in m
            ),
            "Supply a square count matrix with every actual class represented",
        )
        t = p.get("threshold")
        check(
            type(t) in (int, float) and 0 < t <= 1, "Enter an F1 threshold above zero through one"
        )
        target = p.get("target")
        check(
            target in [c["text"] for c in draft["claims"]] + draft.get("hypotheses", []),
            "Choose an existing claim or hypothesis",
        )
        if item:
            item["obsolete"] = True
        x = {
            "node": k,
            "basis": basis,
            "target": target,
            "dataset": text(p.get("dataset"), "Dataset", 500),
            "matrix": m,
            "threshold": t,
            "method": "F1 averages v1",
            "author": actor,
            "at": now(),
            "index": len(history),
        }
        x["plan"] = digest(x)
        history.append(x)
        return False
    reviewer(actor)
    check(item and basis == item["basis"], "No current plan")
    if action == "execute":
        check(p.get("plan") == item["plan"] and "receipt" not in item, "Stale or executed plan")
        item.update(
            executor=actor, executed=now(), result=evaluate(item["matrix"], item["threshold"])
        )
        item["receipt"] = digest(item)
        return False
    check(
        action in ("admit", "withhold")
        and item.get("receipt")
        and p.get("receipt") == item["receipt"],
        "Review the exact receipt",
    )
    item.update(decision=action, reason=reason(p), reviewer=actor, reviewed=now())
    s["results"][k] = {a: b for a, b in item.items() if a != "matrix"}
    nodes(s)[k]["status"] = "complete"
    return True
