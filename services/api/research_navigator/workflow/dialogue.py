"""M55. Open dialogue on an immutable operation. No authority to approve."""

from ..evidence.retrieval import available, search
from . import guidance
from .graph import check


def decision(out, left):
    check(
        isinstance(out, dict)
        and set(out) == {"action", "reason"}
        and out["action"] in (("ask", "accept", "hold") if left else ("accept", "hold"))
        and isinstance(out["reason"], str)
        and 0 < len(out["reason"].strip()) <= 1600,
        "Invalid simulated decision",
    )
    return out


def answer(docs, pid, question, history, ask, artifact=None, stage=None):
    passages = available(docs)
    check(pid in passages, "Choose a current evidence passage")
    matches = search(docs, question)
    ids = list(dict.fromkeys([pid] + [p["id"] for p in matches]))[:4]
    evidence = [
        {
            "id": k,
            "quote": passages[k]["text"][:850],
            "locator": passages[k].get("locator", ""),
            "title": doc["title"],
            "version": doc["version"],
        }
        for k in ids
        for doc in docs
        if passages[k] in doc["passages"]
    ]
    data = {
        "question": question,
        "previous": [r["reason"][:360] for r in history[-10:]],
        "artifact": artifact,
        "passages": {f"E{i}": e["quote"] for i, e in enumerate(evidence)},
    }
    response = "Preview only. Inspect these excerpts before deciding."
    if ask:
        if stage:
            data["review_stage"] = stage
        out = ask(
            "m50_answer",
            guidance.SYSTEM
            if stage
            else "Answer the challenge in two sentences from these excerpts. State what remains unknown. Never approve or invent results. Pick the closest evidence ID.",
            data,
        )
        check(
            out.get("source") in data["passages"]
            and isinstance(out.get("answer"), str)
            and 0 < len(out["answer"].strip()) <= 1600,
            "Unusable research answer",
        )
        response = out["answer"]
        pid = ids[int(out["source"][1:])]
    return {
        "reason": response,
        "advice": guidance.advice(out) if ask and stage else None,
        "passage_id": pid,
        "evidence": evidence,
        "query": question,
        "method": "selected passage + scoped BM25",
        "choice": "answer",
    }


def finish(s, ask=None):
    from .project import working_sources
    from .store import now

    row = s["rounds"][-1]
    check(row["choice"] == "question", "Question required")
    history = [r for r in s["rounds"][:-1] if r["node"] == row["node"]]
    try:
        result = answer(
            working_sources(s),
            row["passage_id"],
            row["reason"],
            history,
            ask,
            str(s["results"][row["node"]])[:1200],
            {"node": row["node"], "topic": str(s.get("question", ""))[:700]},
        )
    except (ValueError, KeyError, TypeError):
        result = {
            "choice": "unanswered",
            "reason": "No verified response. Check the model and sources. This turn remains unresolved.",
            "evidence": [],
        }
    if row.get("assistant") == "manual":
        result.update(
            choice="unanswered",
            reason="Manual exchange. Inspect the excerpts and return the ChatGPT reply for review.",
        )
    result["query"] = row["reason"]
    guidance.prepare(s, row, result)
    s["rounds"].append(
        {
            **row,
            "actor": ("Local executor" if row.get("assistant", "local") == "local" else "OpenAI")
            if ask
            else "Preview",
            "at": now(),
            "suggestion": None,
            **result,
        }
    )
