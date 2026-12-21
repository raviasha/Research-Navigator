"""Bounded question-driven BM25 over a caller-supplied reviewed snapshot."""

from .retrieval import _tokens, search

STOP = {
    "evidence",
    "paper",
    "study",
    "studies",
    "sources",
    "source",
    "results",
    "data",
    "reported",
    "compared",
    "compare",
    "comparing",
    "comparison",
    "between",
    "different",
    "what",
    "which",
    "would",
    "could",
    "should",
    "there",
    "their",
    "those",
    "both",
    "only",
    "using",
    "same",
    "while",
    "show",
    "when",
    "these",
    "more",
    "across",
    "provide",
    "under",
    "with",
    "where",
    "than",
    "have",
    "been",
    "into",
    "specific",
    "s1",
    "s2",
    "this",
}


def terms(text):
    return {w for w in _tokens(text) if len(w) > 2 and w not in STOP}


def retrieve(docs, queries, known, limit=3):
    seen = set(known)
    texts = set(known.values())
    eligible = [
        {
            **s,
            "passages": [
                p for p in s["passages"] if p["id"] not in seen and p["text"] not in texts
            ],
        }
        for s in docs
    ]
    candidates = {}
    matches = {k: [] for k in queries}
    for key, q in queries.items():
        words = terms(q)
        if len(words) < 2:
            continue
        for hit in search(eligible, " ".join(sorted(words))):
            common = words & terms(hit["text"])
            if len(common) < 2:
                continue
            ref = hit["id"]
            matches[key].append(ref)
            if ref not in candidates or candidates[ref]["score"] < hit["score"]:
                candidates[ref] = {**hit, "terms": sorted(common), "trigger": key}
    selected = []
    covered = set()
    while candidates and len(selected) < limit:

        def priority(ref):
            h = candidates[ref]
            return (h.get("source_id") in covered, -h["score"], ref)

        best = candidates.pop(min(candidates, key=priority))
        if best["text"] in texts:
            continue
        best["matched_queries"] = [key for key, refs in matches.items() if best["id"] in refs]
        selected.append(best)
        covered.add(best.get("source_id"))
        texts.add(best["text"])
    return {
        "selected": selected,
        "queries": queries,
        "unmatched": [
            k for k in queries if not any(k in hit["matched_queries"] for hit in selected)
        ],
        "approved": False,
    }


def followup_queries(followup):
    if not followup:
        return {}
    report = (followup.get("prior_question") or {}).get("responses") or {}
    result = {"reviewer": followup["question"]} if followup.get("question") else {}
    for key in report.get("pending", []):
        row = report["rows"][key]
        result[key] = row["criticism"] + " " + row.get("request", "")
    return result
