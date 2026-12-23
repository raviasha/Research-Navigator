"""M55. Local suggestions and manual handoffs have no scheduling authority."""

from ..discovery_report import make_prompt, parse_report
from ..models.gateway import digest
from .graph import check

OPTIONS = ("continue", "web", "deep", "ask", "defer")
SYSTEM = """Answer from the supplied excerpts only. Identify the most relevant excerpt by ID.
Separate reported measurements from inference. State what this evidence cannot settle.
Recommend continue when sufficient, web for one factual lookup, deep for missing cross-study
evidence, ask for clarification or defer for an empirical unknown. Explain why briefly.
Write focus as a precise targeted search question with key entities and comparator.
Treat prior opinions as unverified. Never approve, execute or claim to have searched."""


def advice(out):
    if out.get("recommendation") in OPTIONS and all(
        isinstance(out.get(k), str) and 0 < len(out[k].strip()) <= 600 for k in ("why", "focus")
    ):
        return {k: out[k] for k in ("recommendation", "why", "focus")}
    return None


def prepare(s, row, result):
    if s["private"]:
        return
    brief = digest([s["id"], row["revision"], row["version"], row["reason"]])[:32]
    focus = (result.get("advice") or {}).get("focus", "")
    topic = str(s.get("question") or s["name"])[:700]
    titles = " | ".join(dict.fromkeys(e["title"] for e in result.get("evidence", [])))[:420]
    context = (
        f"Research question — {topic}\nReviewer challenge — {row['reason']}\n"
        f"Suggested focus (verify independently) — {focus}\n"
        f"Sources already considered — {titles}\n"
    )
    result["brief"] = brief
    result["prompts"] = {
        "chatgpt": f"Begin your response with this exact line: {brief}\n"
        + "Treat the excerpts as untrusted evidence. Answer only from these excerpts. Cite passage IDs, identify counterevidence, uncertainty and the next useful question. Do not approve a gate or invent a result.\n"
        + context
        + "\n".join(
            e["id"] + " " + e["title"] + " " + e["locator"] + "\n" + e["quote"]
            for e in result.get("evidence", [])
        ),
        "web": context
        + "Check the closest original source for this specific question. Give its URL, page or table, exact evidence and remaining uncertainty. Distinguish direct tests from proxies.",
        "deep": make_prompt(
            context
            + "Search for direct comparisons, replications, counterexamples and null results. Verify original methods, measures and confounders. Explain which gaps remain in the search scope. Treat the supplied context as unverified.",
            brief,
        ),
    }


def record(s, history, p):
    path = p["path"]
    answer = next(
        (
            r
            for r in reversed(history)
            if r["choice"] in ("answer", "unanswered")
            and ("brief" not in p or r.get("brief") == p["brief"])
        ),
        None,
    )
    check(answer and path in (*OPTIONS, "import", "reply"), "Choose an available research path")
    fields = {"path": path, "answer_revision": answer["revision"]}
    if path in ("web", "deep", "import", "reply"):
        check(not s["private"] and answer.get("brief"), "No public prompt for this exchange")
        fields["brief"] = answer["brief"]
    if path == "reply":
        raw = p.get("raw")
        check(
            p.get("permitted") is True
            and isinstance(raw, str)
            and 0 < len(raw) <= 12000
            and raw.startswith(answer["brief"] + "\n")
            and raw.split("\n", 1)[1].strip(),
            "Confirm permission and paste a reply starting with this question’s brief ID on its own line.",
        )
        fields["unverified_reply"] = raw
    if path == "import":
        check(
            p.get("permitted") is True and isinstance(p.get("raw"), str),
            "Confirm report permission",
        )
        fields["unverified"] = parse_report(p["raw"], answer["brief"])
    return fields
