"""T33. Recompute evidence obligations from server records at review and signature."""

import re

from ..models.gateway import digest
from .graph import check

COUNTS = {
    word: str(i)
    for i, word in enumerate(
        [
            "zero",
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
        ]
    )
}
SIGNALS = re.compile(
    r"\b(?:"
    + "|".join(COUNTS)
    + r"|approximately|bounded|conditional|at most|at least|up to|worst[- ]case|no significant|not significant)\b",
    re.IGNORECASE,
)


def markers(text):
    # Avoid counting model suffixes and consecutive enumerated clauses as measurements.
    text = re.sub(r"\b[A-Za-z][A-Za-z0-9]*-\d+\b", " ", text)
    if "(1)" in text and "(2)" in text:
        text = re.sub(r"\(\d+\)(?=\s+[A-Za-z])", " ", text)
    quantities = set(
        re.findall(r"(?<![\w.])[−+-]?\d+(?:\.\d+)?(?:%|×)?(?!\w)", text.replace("−", "-"))
    )
    return quantities | {COUNTS.get(v, v) for v in SIGNALS.findall(text.lower())}


def inventory(s, key):
    d = s["results"][key]
    gate = s["results"].get("gateB")
    if not gate or s["mode"] != "live":
        return []
    basis = digest(gate)
    version = digest(d)
    rows = {}
    claims = {c["passage_id"]: c for c in d["claims"]}
    gaps = d.get("gap_evidence", [])
    linked = {pid for g in gaps for pid in g["support"] + g["against"]}

    def add(pid, label, point, quote=""):
        c = claims.get(pid, {})
        statement = c.get("text", "")
        missing = sorted(markers(quote or point) - markers(statement))
        match = bool(
            statement and c.get("quote") and (not quote or quote in c["quote"]) and not missing
        )
        row = {
            "passage_id": pid,
            "label": label,
            "point": point,
            "quote": quote,
            "claim": statement,
            "claim_id": c.get("id"),
            "included": match,
            "missing": missing,
            "linked": pid in linked,
        }
        rid = digest([key, basis, version, row])
        rows[rid] = dict(row, id=rid)

    for r in gate["matrix"][0]["rows"]:
        details = [
            str(r[k])
            for k in ("comparator", "estimate", "uncertainty", "limitations")
            if r.get(k) and r[k] != "unknown"
        ]
        add(r["passage_id"], "Approved matrix", " · ".join([r["claim"], *details]))
    for edge in gate.get("graph", [{}])[0].get("edges", []):
        if edge["type"] == "contradicts" and edge.get("passage_id"):
            add(
                edge["passage_id"],
                "Contrary evidence",
                f"{edge['source']} contradicts {edge['target']}",
            )
    reports = []
    for task in s.get("attempts", []):
        if (
            task.get("node") == key
            and task.get("basis") == basis
            and task.get("status") == "complete"
        ):
            reports.extend(task.get("team", {}).get("reports", []))
            reports.extend(task.get("evidence_checklist", []))
    tip = s.get("suggestions", {}).get(key) or {}
    reports.extend((tip.get("team") or {}).get("reports", []))
    for r in reports:
        add(r["passage_id"], "Research finding", r["point"] + " · " + r["limit"], r["quote"])
    covered = {r["passage_id"] for r in rows.values()}
    for pid in (
        set(d.get("counterevidence", [])) | {p["id"] for p in d.get("retrieval", [])} | set(claims)
    ):
        if pid not in covered:
            add(pid, "Additional passage", "Review relevance to the question.")
    if not d.get("gaps"):
        add(
            None,
            "No structured gap",
            "Explain why the reviewed evidence does not warrant a gap, or revise the section.",
        )
    return sorted(rows.values(), key=lambda x: (x["label"], x["id"]))


def review(s, key, decisions):
    from .project import text

    rows = inventory(s, key)
    d = s["results"][key]
    check(d.get("claims") and not d.get("abstained"), "No supported claims to accept")
    check(
        len(d.get("gaps", [])) == len(d.get("gap_evidence", [])), "Link each gap before accepting"
    )
    check(
        isinstance(decisions, dict) and set(decisions) == {r["id"] for r in rows},
        "Record a decision for every current finding",
    )
    clean = {}
    for row in rows:
        entry = decisions[row["id"]]
        check(isinstance(entry, dict), "Invalid finding decision")
        choice = entry.get("choice")
        check(choice in ("included", "excluded", "unresolved"), "Choose a finding decision")
        if choice == "included":
            check(
                row["included"],
                "Missing quantity, qualifier or matching claim. Revise or explain the omission.",
            )
            value = {"choice": choice}
        else:
            check(
                choice != "unresolved" or row["linked"],
                "Link unresolved evidence to a structured gap",
            )
            value = {
                "choice": choice,
                "reason": text(entry.get("reason"), "Finding rationale", 1000),
            }
        clean[row["id"]] = value
    return {"version": digest(d), "items": rows, "decisions": clean}


def signed(s, key, decisions):
    if not s.get("iterative"):
        return review(s, key, decisions)
    record = next(
        (
            r
            for r in reversed(s["rounds"])
            if r["node"] == key
            and r["choice"] == "accept"
            and r["epoch"] == s.get("epochs", {}).get(key, 0)
        ),
        {},
    )
    saved = record.get("coverage")
    check(
        saved and record["actor"] == "Sam" and saved == review(s, key, saved["decisions"]),
        "Repeat the evidence review on this section",
    )
    return saved
