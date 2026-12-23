"""M50. Isolated, local-only matched trial. Reviewer decisions never touch a project."""

from ..evidence.retrieval import search
from ..models.gateway import digest
from ..workflow import dialogue, rounds
from ..workflow.graph import check
from .hypotheses import FIELDS, JUDGE, WRITE, W

QUESTION = "At equal index token budgets, does including assistant replies improve session Recall@5 on assistant-reply questions compared with indexing user messages alone?"
TASKS = {
    "ingest": ["source_scope", "exclusions", "missing_evidence"],
    "matrix": ["study_one", "study_two", "comparison", "tension"],
    "graph": ["supported_edge", "unsupported_edge", "alternative_mechanism"],
}
AUTHOR = WRITE.replace("two published abstracts", "two published excerpts").replace(
    "No external facts.",
    "No external facts. Treat notes as fallible advice. Use only S1 and S2 as evidence.",
)
PROTOCOL = {
    "question": QUESTION,
    "stages": list(rounds.QUESTIONS),
    "weights": W,
    "judge": JUDGE,
    "writing": AUTHOR,
    "model": "qwen2.5:1.5b",
    "reviewer": "Codex session simulation",
    "scoring": "one unblinded reviewer, descriptive only",
    "hold": "stop without a score for the incomplete arm",
}


def review(kind, artifact, docs, prior, ask, log, *, cap):
    check(type(cap) is int and cap > 0, "Choose a positive simulation cap")
    history = []
    while True:
        left = cap - sum(r["choice"] == "question" for r in history)
        result = dialogue.decision(
            ask(
                "researcher",
                "m50_review",
                rounds.QUESTIONS[kind],
                {
                    "stage": kind,
                    "artifact": artifact,
                    "prior": prior,
                    "history": history,
                    "remaining": left,
                },
            ),
            left,
        )
        log.append(dict(stage=kind, version=digest(artifact), **result))
        if result["action"] != "ask":
            return result["action"] == "accept"
        query = result["reason"]
        matches = search(docs, query)
        if matches:
            reply = dialogue.answer(
                docs, matches[0]["id"], query, history, lambda *a: ask("executor", *a), artifact
            )
        else:
            reply = {"choice": "answer", "reason": "No matching evidence", "evidence": []}
        history.extend([{"choice": "question", "reason": query}, reply])
        log.append(dict(stage=kind, **reply))


def run(docs, anchors, dispatch, log, *, cap):
    def ask(role, task, prompt, data):
        permit(role, task)
        return dispatch(role, task, prompt, data)

    case = dict(question=QUESTION, **anchors)

    def write(inputs):
        result = ask("executor", "m34_write", AUTHOR, inputs)
        check(
            set(result) == set(FIELDS) and all(isinstance(v, str) for v in result.values()),
            "Malformed proposal",
        )
        return result

    baseline = write(case)
    notes = {}
    for kind in rounds.QUESTIONS:
        if kind in TASKS:
            artifact = ask(
                "executor",
                "m50_stage",
                "Analyse the research question. Give one concise sentence per field. Preserve source boundaries. No invented results.",
                dict(**case, fields=TASKS[kind], prior=notes),
            )
        elif kind == "synthesis":
            artifact = write(
                dict(
                    **case,
                    notes=notes,
                    reviewer_limits=[r["reason"] for r in log if r.get("action") == "accept"],
                )
            )
            draft = artifact
        else:
            artifact = {}
            for audit, focus in [
                ("coherence", "wrong inference or missing comparator"),
                ("style", "generic filler or loaded language"),
                ("topology", "unsupported link or dangling reference"),
            ]:
                artifact[audit] = ask(
                    "auditor",
                    "m50_stage",
                    "Independently flag "
                    + focus
                    + ". Identify exact defect or none. Never rewrite.",
                    dict(**case, proposal=draft, fields=["finding", "basis"]),
                )
        start = len(log)
        if not review(kind, artifact, docs, dict(notes), ask, log, cap=cap):
            return baseline, None
        notes[kind] = {
            "artifact": artifact,
            "answers": [x["reason"] for x in log[start:] if x.get("choice") == "answer"],
        }
    # Audit challenges inform an explicit decision on the unchanged, inspected version.
    return baseline, draft


def permit(role, task):
    allowed = {
        "researcher": {"m50_review"},
        "executor": {"m50_answer", "m50_stage", "m34_write"},
        "auditor": {"m50_stage"},
    }
    check(task in allowed.get(role, ()), "Wrong model role")
