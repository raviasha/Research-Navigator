"""Deterministic reference integrity, scope guards and evidence traversal."""

import re

import networkx as nx

from ..evidence.registry import resolved
from .findings import QUOTED, finding, style_spans, unquoted

# A string in a citation is evidence of an attribution, never of fabrication.
# Compare author-year tokens only against the paper supporting this claim.
_NAME = r"[^\W\d_][^\W\d_’'-]{0,60}"
_AUTHORS = rf"(?P<first>{_NAME})(?:\s+et al\.?|\s+(?:&|and)\s+(?P<second>{_NAME}))?"
_YEAR = r"(?P<year>(?:18|19|20)\d{2}[a-z]?)"
_PAREN = re.compile(
    rf"(?:\(|\[|;)\s*(?:see\s+|e\.g\.,?\s+)?{_AUTHORS}(?:\s*,\s*|\s+){_YEAR}(?=[\]\s),;])",
    re.IGNORECASE,
)
_NARRATIVE = re.compile(rf"\b{_AUTHORS}\s*\(\s*{_YEAR}\s*\)", re.IGNORECASE)
_DATE_TERMS = re.compile(
    r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
    r"aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|"
    r"version|year|since|until|in|from",
    re.IGNORECASE,
)
_DOI = re.compile(r"\b10\.\d{4,9}/[-._;()/:a-z0-9]{1,250}", re.IGNORECASE)
_NOVELTY = re.compile(
    r"\b(?:no (?:prior |previous |published |other |existing )*(?:stud(?:y|ies)|research|"
    r"work|papers?|literature|evidence (?:exists|has ever)|(?:researcher|one) has)|"
    r"never (?:before |been |previously )*(?:studied|investigated|explored|examined|"
    r"tested|evaluated|compared|assessed|reported)|first(?:[- ]ever)? "
    r"(?:study|paper|work|analysis|investigation) (?:of its kind|to|ever)|"
    r"(?:entirely|completely|wholly) unexplored)\b",
    re.IGNORECASE,
)
_BOUNDED = re.compile(
    r"\b(?:this|these|our|reviewed|approved|retrieved|included|selected|supplied|provided|"
    r"admitted|screened|available)\s+(?:\w+\s+){0,2}(?:studies|sources?|papers?|corpus|"
    r"search|review|excerpts?|passages?|dataset|sample|collection)\b|"
    r"\b(?:studies|papers|sources) (?:we )?(?:reviewed|examined|found|retrieved|included)\b",
    re.IGNORECASE,
)
_GLOBAL = re.compile(r"\b(?:anywhere|worldwide|globally|ever|in the world)\b", re.IGNORECASE)


def _unscoped(text):
    return any(
        _NOVELTY.search(sentence) and (_GLOBAL.search(sentence) or not _BOUNDED.search(sentence))
        for sentence in re.split(r"[.!?;\n]", " ".join(unquoted(text).split()))
    )


def _unbound_reference(text, source):
    visible = unquoted(text)
    author_words = {s.casefold() for s in re.findall(_NAME, str(source.get("authors", "")))}
    for pattern in (_PAREN, _NARRATIVE):
        for citation in pattern.finditer(visible):
            first, second = citation["first"], citation["second"]
            if _DATE_TERMS.fullmatch(first) and "," not in citation.group():
                continue
            if pattern is _NARRATIVE and not first[0].isupper() and not second:
                continue
            if (
                citation["year"] != str(source.get("year", ""))
                or first.casefold() not in author_words
                or (second and second.casefold() not in author_words)
            ):
                return True
    doi = _DOI.search(str(source.get("doi", "")))
    expected = doi.group().casefold() if doi else ""
    return any(m.group().rstrip(".,;)").casefold() != expected for m in _DOI.finditer(visible))


def _scope(claim, passage):
    text = claim["text"].casefold()
    source = passage["text"].casefold()
    recall = "recall@5" in source or (
        "metric@5" in source and "recall" in source and "session" in source
    )
    accuracy = r"answer(?:ing)?[-\s]+accuracy"
    caveat = r"\b(?:not|cannot|neither|without)\b[^.;\n]{0,60}" + accuracy
    if (
        recall
        and re.search(accuracy, text)
        and not re.search(accuracy, source)
        and not re.search(caveat, text)
    ):
        yield finding(
            "coherence",
            claim,
            "category mismatch",
            "Session retrieval does not establish final answer accuracy.",
        )
    if "percentage points" in source and re.search(r"\d\s*(?:%|percent\b)", text):
        yield finding(
            "coherence",
            claim,
            "unit mismatch",
            "Check relative percentages against the reported percentage-point difference.",
        )
    if (
        "tacit" in text
        and "written procedure" in source
        and "tacit" not in source
        and not re.search(r"\b(no|not|cannot|without|unclear)\b", text)
    ):
        yield finding(
            "coherence",
            claim,
            "insufficient",
            "Supply the premise linking experiential knowledge to explicit procedures, or narrow the claim.",
        )
    if _unscoped(claim["text"]):
        yield finding(
            "coherence",
            claim,
            "gap scope",
            "Limit claims of novelty or missing evidence to the reviewed corpus and cite its scope.",
        )
    for span, reason, safe in style_spans(claim["text"]):
        patch = None
        if safe and claim["text"].count(span) == 1 and claim["text"].replace(span, "").strip():
            before, _, after = claim["text"].partition(span)
            if (not before or before.endswith(" ")) and after.startswith(" "):
                span += " "
            patch = {"before": span, "after": ""}
        yield finding("style", claim, "style", reason, "warning", patch)


def structural(draft, sources, passages, graph):
    claims = draft["claims"]
    by_id = {c["id"]: c for c in claims}
    source_by_id = {s["id"]: s for s in sources}
    nodes = {n["id"]: n["type"] for n in graph["nodes"]}
    issues = []
    singles = []

    def flag(claim, category, reason, severity="critical"):
        issues.append(finding("topology", claim, category, reason, severity))

    if not claims or draft.get("abstained"):
        flag({}, "insufficient", "The section abstained or has no grounded claims.")
    if len(by_id) != len(claims) or len(nodes) != len(graph["nodes"]):
        flag({}, "duplicate", "Resolve duplicate claim or evidence node IDs.")
    if draft["text"] != "\n".join(c["text"] for c in claims):
        flag({}, "unsupported", "Prose and cited claims disagree.")
    for i, gap in enumerate(draft.get("gaps", []), start=1):
        if _unscoped(gap):
            issues.append(
                finding(
                    "coherence",
                    {"id": f"gap-{i}"},
                    "gap scope",
                    f"Gap {i} claims novelty beyond the cited evidence. Specify the searched corpus and limits.",
                    "warning",
                )
            )
    support = nx.DiGraph()
    support.add_nodes_from(nodes)
    papers = set()
    cited = {c["passage_id"] for c in claims} | set(draft.get("counterevidence", []))
    for e in graph["edges"]:
        a, b = e["source"], e["target"]
        p = passages.get(e["passage_id"])
        target = by_id.get(b, {"id": b, "locator": e.get("locator")})
        if a not in nodes or b not in nodes:
            flag(target, "open premise", "Missing evidence endpoint.")
            continue
        if not p or p["locator"] != e["locator"] or (nodes[a] == "passage" and p["id"] != a):
            flag(target, "disconnected", "The edge has no exact passage at its stated locator.")
            continue
        if (
            e["type"] == "derived-from"
            and a == p["id"]
            and b == p["source_id"]
            and nodes[b] == "paper"
        ):
            papers.add((a, b))
        if e["type"] == "supports":
            support.add_edge(a, b, passage=p["id"])
        elif e["type"] == "contradicts" and b in by_id and p["id"] not in cited:
            issues.append(
                finding(
                    "coherence",
                    {
                        **target,
                        "passage_id": p["id"],
                        "source_id": p["source_id"],
                        "locator": p["locator"],
                    },
                    "counterevidence",
                    "Review the contrary passage omitted from the draft.",
                    "warning",
                )
            )
        elif e["type"] == "derived-from" and nodes[a] == nodes[b] == "claim":
            support.add_edge(b, a, passage=p["id"])
    for component in nx.strongly_connected_components(support):
        for node in component:
            if len(component) > 1 or support.has_edge(node, node):
                flag(
                    by_id.get(node, {"id": node}),
                    "circular",
                    "Break the circular support path and cite an external premise.",
                )
    for key, kind in nodes.items():
        if kind == "paper" and not any(sid == key for _, sid in papers):
            flag({"id": key, "source_id": key}, "orphan", "Paper has no linked passage.")
        if kind == "claim" and not support.in_degree(key):
            flag(by_id.get(key, {"id": key}), "open premise", "Claim lacks supporting evidence.")
    for c in claims:
        pid, sid, cid = c["passage_id"], c["source_id"], c["id"]
        p = passages.get(pid)
        if not p or p["source_id"] != sid or p["locator"] != c["locator"]:
            flag(c, "disconnected", "Citation is missing, excluded or incorrectly located.")
            continue
        if not resolved(source_by_id[sid]):
            issues.append(
                finding("identity", c, "identity", "Resolve this document version at Gate A.")
            )
        if _unbound_reference(c["text"], source_by_id[sid]):
            issues.append(
                finding(
                    "identity",
                    c,
                    "unbound citation",
                    "Verify the inline author, year or DOI against the linked paper. Correct the citation or link its own reviewed passage.",
                )
            )
        if not c.get("quote", "").strip() or c["quote"] not in p["text"]:
            flag(c, "quote", "Selected quotation is absent from the cited evidence.")
        for quote in re.finditer(QUOTED, c["text"]):
            if quote.group()[1:-1] not in p["text"]:
                flag(c, "quote", "Quotation in the prose differs from the passage.")
        if (
            nodes.get(cid) != "claim"
            or nodes.get(pid) != "passage"
            or p["claim_id"] != cid
            or (pid, sid) not in papers
            or not support.has_edge(pid, cid)
        ):
            flag(c, "disconnected", "The cited passage has no valid supporting edge to this claim.")
        elif support.in_degree(cid) == 1:
            singles.append({"claim_id": cid, "passage_id": pid, "locator": p["locator"]})
        issues.extend(_scope(c, p))
        from .metrics import compare

        for message in compare(c["text"], c["quote"]):
            issues.append(finding("coherence", c, "measurement mismatch", message, "warning"))
    for pid in draft.get("counterevidence", []):
        if pid not in passages or not resolved(source_by_id[passages[pid]["source_id"]]):
            flag({}, "identity", "Contrary evidence is missing or unresolved.")
    for ref in draft.get("references", []):
        if ref not in {c["source_id"] for c in claims}:
            flag({"id": ref, "source_id": ref}, "unused", "Review unused reference.", "warning")
    return issues, singles
