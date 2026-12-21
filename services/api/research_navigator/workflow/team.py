"""M20. Separate contexts for planning, evidence, dissent and frozen-draft review."""

from copy import deepcopy

from ..models.gateway import digest
from . import uncertainty
from .graph import check
from .opportunity import GUIDANCE, inspect
from .quality import spans

CHAIR = (
    " Act as research chair. Keep the proposition being tested in hypotheses. In claims state only the supported conclusion, even when the source refutes the proposition. The team notes are fallible. Adjudicate the objection and alternative "
    "using the original passages only. State the disputed interpretation and resolution in limitations. "
    "Distinguish evidence of absence from an unanswered comparison. Preserve the original comparator, "
    "mechanism, conditions, denominators and measured boundaries. State what is unknown within this "
    "corpus. Match hypothesis direction, population, comparator, test outcome and falsifier. "
    "Explain how the rival and control could change interpretation in limitations. Propose the smallest distinguishing comparison with both predictions and an inconclusive outcome. Never imply it ran. "
    "Each claim must use a different passage. Omit an unsupported clause." + GUIDANCE
)


def route(task, author, reviewer, private):
    if private or author == "local":
        return "local"
    return reviewer if task in ("team_challenge", "team_evaluate", "response_verify") else author


def line(v):
    check(isinstance(v, str) and 0 < len(v.strip()) <= 1600, "Missing or oversized role response")
    return v.strip()


def checked(result, ps, *fields):
    ids = result.get("evidence")
    check(
        isinstance(ids, list)
        and ids
        and all(isinstance(i, str) for i in ids)
        and len(set(ids)) == len(ids)
        and set(ids) <= {p["id"] for p in ps},
        "Unknown or repeated team evidence",
    )
    return dict(evidence=ids, **{k: line(result.get(k)) for k in fields})


def plan(question, ask):
    q = ask(
        "team_plan",
        "Plan 2–5 short discriminating questions about mechanisms, assumptions, scope and tests. Do not answer them.",
        {"question": question},
    ).get("questions")
    check(isinstance(q, list) and len(q) <= 5, "Invalid question plan")
    keep = []
    for entry in q:
        if isinstance(entry, str) and 0 < len(entry.strip()) <= 1600 and entry.strip() not in keep:
            keep.append(entry.strip())
    count = max(2, len(q)) - len(keep)
    if count:
        fix = ask(
            "team_clarify",
            "Supply exactly the missing number of distinct research questions. Keep the existing questions unchanged. Ask about scope, comparator, assumptions or refutation. Return only additions.",
            {"question": question, "keep": keep.copy(), "count": count},
        ).get("questions")
        check(isinstance(fix, list) and len(fix) == count, "Unresolved question plan")
        keep.extend(line(item) for item in fix)
    check(len(set(keep)) == len(keep), "Repeated question after clarification")
    return keep


def prepare(question, ps, ask):
    check(ps, "Team review requires evidence")
    questions = plan(question, ask)
    reports = []
    for source in dict.fromkeys(p["source_id"] for p in ps):
        subset = [p for p in ps if p["source_id"] == source]
        groups = {f"p{i}": spans([p]) for i, p in enumerate(subset)}
        check(all(groups.values()), "Empty team evidence")
        answer = ask(
            "team_extract",
            "Read only this paper. For each passage select a span in its own group. Report a distinct scoped point with its comparator and a limit. Keep quantitative units and assumptions. Answer only what this source establishes.",
            {"question": question, "questions": questions, "passages": subset, "groups": groups},
        )
        check(set(answer) == set(groups), "Incomplete evidence report")
        for k, group in groups.items():
            row = answer[k]
            span = next((v for v in group if v["id"] == row.get("span")), None)
            check(span, "Unknown source span")
            reports.append(
                {
                    "source_id": source,
                    "passage_id": span["passage_id"],
                    "quote": span["text"],
                    "point": line(row.get("point")),
                    "limit": line(row.get("limit")),
                }
            )
    raw = {"question": question, "passages": ps}
    alt = checked(
        ask(
            "team_alternative",
            "Develop a competing interpretation independently. Name a plausible alternative mechanism, a remaining unknown and cite passage IDs in evidence.",
            deepcopy(raw),
        ),
        ps,
        "interpretation",
        "unknown",
    )
    response = ask(
        "team_challenge",
        "Attack the strongest cross-paper inference. Find a confounder or mismatch in measures or scope. Cite exact passage IDs in evidence. Give a discriminating controlled test. Treat notes as unverified. In uncertainty use these fields. "
        + uncertainty.PROMPT,
        dict(raw, reports=reports, alternative=alt),
    )
    review = response.get("uncertainty", {})
    check(isinstance(review, dict), "Invalid uncertainty notes")
    notes = {k: line(review[k]) if review.get(k) else "unknown" for k in uncertainty.FIELDS}
    challenge = checked(
        response,
        ps,
        "objection",
        "test",
    )
    return {
        "questions": questions,
        "reports": reports,
        "alternative": alt,
        "challenge": challenge,
        "uncertainty": notes,
        "uncertainty_issues": uncertainty.issues(notes),
    }


def evaluate(question, ps, draft, ask):
    version = digest(draft)
    result = ask(
        "team_evaluate",
        "Independently evaluate this frozen section against the sources. Cite passage IDs in evidence. Check factual support, scope and whether the proposed test could falsify the hypothesis. A justified unresolved comparison can be valid. Return ready or revise, reason and suggested action. No approval. "
        "Classify the comparison as opportunity only for a consequential open comparison grounded in both papers. "
        "Use missing for absent detail only, answered for settled within scope, uncertain otherwise. "
        "Assess the first gap, first hypothesis and first test. Keep the first method as reference in BOTH comparisons. "
        "Classify the actual predicted relation and the actual stated refutation, never repair the direction. "
        "Quote exact short phrases for the shared outcome, controls and failure condition. Use empty strings and "
        "unknown when missing. Set aligned true only for matching comparators, population, metric and conditions.",
        {"question": question, "passages": ps, "draft": deepcopy(draft)},
    )
    check(result.get("verdict") in ("ready", "revise"), "Invalid evaluator verdict")
    report = inspect(draft, ps, result.get("design"))
    return dict(
        version=version,
        verdict=result["verdict"] if report["eligible"] else "revise",
        model_verdict=result["verdict"],
        opportunity=report,
        **checked(result, ps, "reason", "action"),
    )


def omissions(trace, draft):
    """Show literal quantities missing from claims on the same passage. No truth verdict."""
    import re

    def numbers(text):
        return set(re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?:%|×)?(?!\w)", text))

    missing = []
    for row in trace["reports"]:
        pid = row["passage_id"]
        text = " ".join(c["text"] for c in draft["claims"] if c["passage_id"] == pid)
        diff = numbers(row["quote"]) - numbers(text)
        if diff:
            missing.append({"passage_id": pid, "quantities": sorted(diff)})
    return missing


def addresses(trace, passages):
    """Translate paper-local extracts to stable section span addresses."""
    index = {(s["passage_id"], s["text"]): s["id"] for s in spans(passages)}
    rows = []
    for item in trace["reports"]:
        key = (item["passage_id"], item["quote"])
        check(key in index, "Finding does not match a section passage")
        rows.append({"span": index[key], "passage_id": key[0], "finding": key[1]})
    return rows


def guide(s, author):
    if s["private"] or author == "local":
        return "local"
    return s.get("guide_route") or author


def dispatch(state, task, author):
    """Preserve private dispatch and explicitly separate evaluator identity."""
    default = route(task, author, state.get("team_route"), state["private"])
    evaluator = state.get("evaluation_route")
    if (
        task not in ("team_evaluate", "response_verify")
        or not evaluator
        or state["private"]
        or author == "local"
    ):
        return default
    check(
        evaluator in ("local", "specialist", "frontier")
        and evaluator not in (author, state.get("team_route")),
        "Choose an evaluator distinct from writer and critic",
    )
    return evaluator
