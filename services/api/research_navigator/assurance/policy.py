"""T59. Group catalogue entries by decision authority, independently of trial severity."""

from ..models.gateway import digest

ROLES = {
    "Guard": (1, 2, 4, 6, 7, 14, 16, 26, 31, 57, 63),
    "Review": (
        3,
        5,
        8,
        9,
        12,
        13,
        15,
        17,
        18,
        19,
        23,
        24,
        27,
        28,
        33,
        34,
        35,
        37,
        44,
        45,
        46,
        50,
        52,
        54,
        55,
        56,
        62,
    ),
    "Choice": (10, 11, 25, 36, 53, 60, 64),
    "Study": (20, 21, 29, 30, 32, 38, 39, 40, 41, 42, 43, 47, 48, 49, 58, 61),
    "Retire": (22, 51, 59),
}
GROUPS = {
    "Check the evidence": (1, 2, 4, 12, 14, 15, 16, 31, 34, 41, 54, 55, 63),
    "Challenge the reasoning": (3, 5, 8, 9, 23, 24, 27, 44, 50),
    "Explore the research gap": (13, 18, 19, 35, 37, 56),
    "Improve the hypothesis": (10, 17, 22, 28, 33, 45, 46, 51, 52, 53, 57, 59, 60, 62, 64),
    "Assess feasibility": (6, 11, 25),
    "Review and approve": (7, 20, 21, 26, 29, 30, 32, 36, 38, 39, 40, 42, 43, 47, 48, 49, 58, 61),
}


def index(groups):
    mapping = {}
    for label, numbers in groups.items():
        for n in numbers:
            key = f"RA-{n:03}"
            if key in mapping:
                raise ValueError("Duplicate rule assignment")
            mapping[key] = label
    return mapping


ROLE = index(ROLES)
GROUP = index(GROUPS)


def exact(span, text):
    return isinstance(span, str) and bool(span.strip()) and isinstance(text, str) and span in text


def issues(draft, context):
    """One reference per issue in this immutable event. Avoid copying the full draft."""
    review = context.get("_response_review")
    if not isinstance(review, dict) or review.get("version") != digest(draft):
        return []
    rows = review.get("rows")
    if not isinstance(rows, dict):
        return []
    return [
        {
            "id": key,
            "pending": row.get("choice") == "unresolved",
            **{
                k: row[k]
                for k in ("target", "choice", "action", "criticism", "request", "reason", "excerpt")
                if isinstance(row.get(k), str)
            },
        }
        for key, row in rows.items()
        if isinstance(row, dict)
    ]


def assessment(n, draft, context):
    """Only server-side assessment context may establish a review outcome."""
    if n == 37:
        queries = context.get("_adaptive_queries")
        if not queries:
            return "not applicable", "No follow-up search requested"
        hits = {
            q
            for p in draft.get("retrieval", [])
            if p.get("id") and p.get("text", "").strip()
            for q in p.get("matched_queries", [])
        }
        missing = set(queries) - hits
        if missing:
            return (
                "unknown",
                f"{len(missing)} of {len(queries)} questions lack a retrieved passage. Search remains open.",
            )
        return "pass", f"Located leads for {len(queries)} questions. Check relevance separately."
    review = context.get("_response_review") or {}
    if review and review.get("version") != digest(draft):
        return "unknown", "Review belongs to another version"
    rows = review.get("rows") or {}
    if n in (26, 27, 28):
        if not rows:
            return "unknown", "No current criticism assessment"
        if n == 26:
            pending = {k for k, row in rows.items() if row.get("choice") == "unresolved"}
            if pending != set(review["pending"]) or any(
                row.get("choice") not in ("unresolved", "incorporated", "rejected")
                for row in rows.values()
            ):
                return "fail", "Incomplete disposition record"
            if pending:
                return "unknown", f"{len(pending)} criticisms remain open"
            return "pass", "All responses recorded. Human review remains separate."
        if n == 27:
            if not review.get("basis"):
                return "unknown", "Missing response basis"
            return "pass", "Fresh assessment recorded. Human review pending."
        if not review.get("compared"):
            return "not applicable", "No earlier version compared"
        return (
            "fail" if review["losses"] else "pass",
            f"Review potential losses: {len(review['losses'])}",
        )
    patch = review.get("patch") or {}
    decisions = patch.get("decisions")
    if not decisions:
        if context.get("_actions_requested"):
            return "unknown", "No current objection decisions available"
        return "not applicable", "Objection actions were not used"
    if any(
        rows.get(k, {}).get("action") not in ("revise", "defend", "literature", "human")
        for k in decisions
    ):
        return "unknown", "Current response evidence unavailable"
    if n == 36:
        pending = {k for k, x in rows.items() if x.get("choice") == "unresolved"}
        if pending != set(review["pending"]) or any(
            rows[k].get("action") not in ("literature", "human")
            or not rows[k].get("request", "").strip()
            for k in pending
        ):
            return "fail", "Unresolved objections need an explicit request and owner"
        if not pending:
            return "not applicable", "No open objections"
        return "pass", f"{len(pending)} open objections routed for review. No approval granted."
    action = {33: "revise", 34: "defend", 35: "literature"}[n]
    items = [(key, row) for key, row in rows.items() if row.get("action") == action]
    if not items:
        return "not applicable", f"No current {action} action"
    from ..workflow.response_review import inventory

    current = inventory(draft)
    sources = {p["id"]: p["text"] for p in draft.get("retrieval", [])}
    for key, row in items:
        field = row.get("target")
        excerpt = row.get("excerpt")
        if n == 33:
            before = patch["baseline"][field]
            ok = (
                row["choice"] == "incorporated"
                and exact(excerpt, current.get(field))
                and excerpt not in before
            )
        elif n == 34:
            ok = row["choice"] == "rejected" and exact(excerpt, sources.get(field))
        else:
            ok = (
                row["choice"] == "unresolved"
                and row["request"].strip()
                and key in review["pending"]
            )
        if not ok:
            return "fail", f"Missing or inconsistent evidence for {action}"
    return "pass", f"Recorded {len(items)} {action} actions. Scientific judgement remains open."
