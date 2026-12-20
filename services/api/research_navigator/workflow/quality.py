"""M17. Compare observable evidence coverage without inferring scientific validity."""

import re

from ..models.gateway import digest


def spans(passages):
    return [
        {"id": f"s{i}", "passage_id": pid, "text": part}
        for i, (pid, part) in enumerate(
            (p["id"], part.strip())
            for p in passages
            for part in re.split(r"(?<=[.!?])\s+", p.get("text", ""))
            if part.strip()
        )
    ]


def targets(kind, data):
    rows = []
    if kind == "ingest":
        rows = [
            str(x.get("construct", "")) + " — " + str(x.get("metric", ""))
            for x in (data.get("extraction") or {}).get("evidence", [])
            if isinstance(x, dict)
        ]
    elif kind == "matrix":
        rows = [x["claim"] for x in data.get("rows", [])]
    elif kind == "graph":
        rows = [x["label"] for x in data.get("nodes", []) if x["type"] == "claim"]
    elif kind == "synthesis":
        rows = (
            [x["text"] for x in data.get("claims", [])]
            + data.get("gaps", [])
            + data.get("hypotheses", [])
        )
    elif kind == "audit":
        rows = (
            [x["rationale"] for x in data.get("findings", [])]
            + data.get("blockers", [])
            + [x["rationale"] for x in data.get("audits", [])]
        )
    return [{"id": f"t{i}", "text": v} for i, v in enumerate(dict.fromkeys(rows)) if v]


def profile(kind, d):
    if kind == "ingest":
        return {"extracted constructs": {x["text"] for x in targets(kind, d)}}
    if kind == "matrix":
        return {
            field: {
                r["passage_id"]
                for r in d.get("rows", [])
                if str(r.get(field, "")).lower().strip() not in {"", "unknown", "not stated"}
            }
            for field in ("claim", "comparator", "limitations", "uncertainty")
        }
    if kind == "graph":
        edges = d.get("edges", [])
        return {
            rel: {(e["source"], e["target"]) for e in edges if e["type"] == rel}
            for rel in ("supports", "contradicts", "qualifies")
        }
    if kind == "audit":
        return {
            "complete judges": {x["auditor"] for x in d.get("audits", []) if x["complete"]},
            "clear judges": {
                x["auditor"] for x in d.get("audits", []) if x["verdict"] in ("pass", "supported")
            },
        }
    links = d.get("gap_evidence", [])
    return {
        "cited passages": {c["passage_id"] for c in d.get("claims", []) if c.get("quote")},
        "contrary evidence": set(d.get("counterevidence", [])),
        "gap sources": {pid for x in links for pid in x["support"] + x.get("against", [])},
        "linked gaps": set(range(min(len(links), len(d.get("gaps", []))))),
        **{
            k: set(range(len(d.get(k, [])))) for k in ("limitations", "gaps", "hypotheses", "tests")
        },
    }


def compare(kind, before, after):
    left, right = profile(kind, before), profile(kind, after)
    gained = [k for k in left if right[k] - left[k]]
    lost = [k for k in left if left[k] - right[k]]
    verdict = (
        "mixed changes"
        if gained and lost
        else "coverage lost"
        if lost
        else "stronger coverage"
        if gained
        else "unchanged coverage"
    )
    return {
        "kind": kind,
        "before": digest(before),
        "after": digest(after),
        "verdict": verdict,
        "lost": lost,
        "gained": gained,
        "counts": {k: [len(left[k]), len(right[k])] for k in left},
        "removed": [
            v["text"]
            for v in targets(kind, before)
            if v["text"] not in {x["text"] for x in targets(kind, after)}
        ],
        "added": [
            v["text"]
            for v in targets(kind, after)
            if v["text"] not in {x["text"] for x in targets(kind, before)}
        ],
    }


def remember(s, key, kind):
    if kind and key in s["results"]:
        s.setdefault("review_bases", {})[key] = {
            "kind": kind,
            "revision": s["revision"],
            "artifact": s["results"][key],
        }
    s.setdefault("current_comparison", {}).pop(key, None)


def record(s, key, result):
    base = s.get("review_bases", {}).pop(key, None)
    if not base or base["kind"] != next(n["kind"] for n in s["nodes"] if n["id"] == key):
        return
    item = compare(base["kind"], base["artifact"], result)
    item["selection"] = select(base["kind"], base["artifact"], result)
    item.update(node=key, base_revision=base["revision"], revision=s["revision"] + 1)
    log = s.setdefault("comparisons", [])
    s.setdefault("current_comparison", {})[key] = len(log)
    log.append(item)


def select(kind, before, after):
    """Recommend a version before adjudication. Never grant an approval."""
    changes = compare(kind, before, after)
    if kind == "audit":
        return {"choice": "recheck", "reason": "Only the current audit can inform sign-off."}
    if changes["lost"]:
        reason = "Evidence or qualifications were removed or replaced."
    elif before == after:
        reason = "No change to the previous result."
    elif kind == "synthesis" and (
        len(after.get("gaps", [])) != len(after.get("gap_evidence", []))
        or not after.get("claims")
        and before.get("claims")
    ):
        reason = "The proposal has incomplete evidence links."
    elif kind == "synthesis" and risks(after) - risks(before):
        reason = "A new quantity, attribution or style concern needs source review."
    elif kind == "synthesis" and risks(before) - risks(after):
        return {
            "choice": "propose",
            "reason": "Fewer unsupported quantities or literal style signals. Verify the meaning before accepting.",
        }
    elif set(changes["gained"]) - {"limitations", "hypotheses", "tests", "gaps"}:
        return {
            "choice": "propose",
            "reason": "Additional coverage needs review against the source.",
        }
    else:
        reason = "No measurable evidence gain. Review any claimed factual correction separately."
    return {"choice": "retain", "reason": reason}


def risks(draft):
    from ..assurance.style_review import options

    signals = {(x["claim_id"], x["phrase"]) for x in options(draft).values()}

    def amounts(text):
        return set(re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?:%|×)?", text))

    for claim in draft.get("claims", []):
        text = claim.get("text", "")
        pid = claim["passage_id"]
        for number in amounts(text) - amounts(claim.get("quote", "")):
            signals.add((pid, number))
        if re.search(r"\b(?:we|our)\b", text, re.IGNORECASE):
            signals.add((pid, "first person"))
    return signals
