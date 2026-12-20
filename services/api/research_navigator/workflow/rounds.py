"""M16 • Version-bound questions, replies and independent reviewer decisions."""

from ..models.gateway import digest
from .graph import ROUTES, check, graph, nodes
from .store import now

QUESTIONS = {
    "ingest": "Which source or version might be missing? Check identity, coverage and exclusions before accepting the corpus.",
    "matrix": "Which comparison changes the population, measure or theoretical mechanism? Check the original passage.",
    "graph": "Which claim lacks direct support or conflicts with another source? Trace the edge and check the proposed rules.",
    "synthesis": "Which conclusion or gap goes beyond these passages? Check quantities, contrary evidence and search limits.",
    "audit": "Which finding survives a source check? Verify repairs and unresolved warnings before sign-off.",
}


def prompt(kind):
    return (
        "You are a skeptical research collaborator. "
        + QUESTIONS[kind]
        + " Ask one precise question about this output and supply a short provisional answer grounded in one listed passage. Check the prior challenge if present. State uncertainty. Do not manufacture defects or approve anything. Return question, answer and passage_id as JSON."
    )


def critique(kind, question, result, passages, ask, prior=None):
    check(passages, "A review needs a readable source")
    # Keep uploads out of the prompt except for the selected passages.
    output = (
        {"extraction": result.get("extraction")}
        if kind == "ingest"
        else {k: v for k, v in result.items() if k != "retrieval"}
    )
    data = {
        "stage": kind,
        "question": question,
        "artifact": output,
        "passages": passages,
        "prior": prior,
    }
    a = ask("stage_review", prompt(kind), data)
    check(
        isinstance(a, dict)
        and a.get("passage_id") in {x["id"] for x in passages}
        and all(
            isinstance(a.get(k), str) and 0 < len(a[k].strip()) <= 2000
            for k in ("question", "answer")
        ),
        "Invalid stage review or evidence link",
    )
    return {k: a[k] for k in ("question", "answer", "passage_id")}


def pending(s):
    if not s.get("iterative"):
        return []
    return [
        n["id"]
        for n in s["nodes"]
        if n["kind"] in ROUTES
        and n["id"] in s["results"]
        and s.get("reviewed", {}).get(n["id"]) != digest(s["results"][n["id"]])
    ]


def apply(s, actor, op, p):
    from .graph import invalidate
    from .project import issue_run, reviewer, text, working_sources

    check(
        not s["running"] and "gateC" not in s["approvals"], "Wait for a stopped, unsigned workflow"
    )
    if op == "review_start":
        check(
            not s.get("iterative") and not s["results"] and not s["approvals"],
            "Start iterative review before execution",
        )
        s.update(iterative=True, rounds=[], reviewed={}, suggestions={}, followups={})
        return False
    k = p["id"]
    check(k in pending(s), "Choose an outstanding review")
    kind = nodes(s)[k]["kind"]
    version = digest(s["results"][k])
    check(version == p.get("version"), "Review the latest version")
    pid = p.get("passage_id")
    check(
        any(x["id"] == pid for doc in working_sources(s) for x in doc["passages"]),
        "Choose a current evidence passage",
    )
    choice = p["choice"]
    check(choice in ("question", "answer", "revise", "accept"), "Unknown review choice")
    if choice in ("accept", "revise"):
        reviewer(actor)
    note = text(p.get("reason"), "Review response", 1600)
    history = [
        r
        for r in s["rounds"]
        if r["node"] == k
        and r["version"] == version
        and r["epoch"] == s.get("epochs", {}).get(k, 0)
    ]
    last = history[-1]["choice"] if history else None
    if choice == "answer":
        check(last == "question", "Ask a question first")
    if choice == "accept":
        check(last != "question", "Answer the open question first")
    if choice == "question":
        check(last != "question", "Answer the open question first")
    s["rounds"].append(
        {
            "node": k,
            "version": version,
            "epoch": s.get("epochs", {}).get(k, 0),
            "revision": s["revision"],
            "actor": actor,
            "at": now(),
            "choice": choice,
            "passage_id": pid,
            "reason": note,
            "suggestion": s["suggestions"].get(k),
        }
    )
    if choice == "accept":
        s["reviewed"][k] = version
        nodes(s)[k]["status"] = "complete"
        return True
    if choice == "revise":
        target = next(iter(graph(s).predecessors(k))) if kind == "audit" else k
        previous = s["results"][target]
        feedback = {"question": note, "passage_id": pid, "prior_question": s["suggestions"].get(k)}
        if kind == "audit":
            feedback["findings"] = s["results"][k]["findings"]
        if kind != "ingest":
            feedback["previous"] = {
                key: value for key, value in previous.items() if key != "retrieval"
            }
        invalidate(s, [target])
        s["followups"][target] = feedback
        issue_run(s)
        return True
    return False


def anchored(system, data, call):
    import re

    spans = []
    for passage in data["passages"]:
        for part in re.split(r"(?<=[.!?])\s+", passage["text"]):
            if part.strip():
                spans.append(
                    {"id": "s" + str(len(spans)), "passage_id": passage["id"], "text": part.strip()}
                )
    check(spans, "No source spans")
    result = call(
        "anchored",
        system
        + " For claims select one exact supporting span ID from spans instead of transcribing quote or passage_id. The server supplies both fields. At most one claim per passage. Use each passage once if supported.",
        {**data, "spans": spans},
    )
    lookup = {x["id"]: x for x in spans}
    claims = []
    for claim in result["claims"]:
        span = lookup.get(claim.get("span"))
        check(
            span and claim.get("passage_id", span["passage_id"]) == span["passage_id"],
            "Unknown or mismatched source span",
        )
        claims.append(
            {"text": claim["text"], "quote": span["text"], "passage_id": span["passage_id"]}
        )
    return dict(result, claims=claims)
