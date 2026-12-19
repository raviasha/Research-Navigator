"""M12 • V04. Local full-text extraction and tentative evidence retrieval."""

import base64
import re
from collections import Counter, defaultdict
from hashlib import sha256
from math import log
from pathlib import Path

from .evidence.ingest import ingest
from .evidence.retrieval import _tokens, available
from .workflow.graph import check


def extract(payload):
    name = payload.get("filename")
    data = payload.get("data")
    check(
        isinstance(name, str) and isinstance(data, str) and 0 < len(data) <= 14_000_000,
        "Select a paper up to 10 MiB.",
    )
    suffix = Path(name).suffix.lower()
    check(suffix in (".pdf", ".txt", ".md"), "Use PDF, Markdown or plain text.")
    try:
        raw = base64.b64decode(data, validate=True)
    except ValueError:
        raise ValueError("Unreadable upload.") from None
    check(0 < len(raw) <= 10 * 1024 * 1024, "Select a paper up to 10 MiB.")
    pages = defaultdict(list)
    if suffix == ".pdf":
        check(raw.startswith(b"%PDF-"), "Use a text PDF.")
        try:
            doc = ingest("review.pdf", raw, {})
        except Exception:  # noqa: BLE001 - parser failures must not expose PDF contents
            raise ValueError("Unable to read PDF. Try a searchable text export.") from None
        check(
            not doc["errors"],
            "PDF contains unreadable pages. Extract text or apply OCR before review.",
        )
        for p in doc["passages"]:
            pages[p["page"]].append(p["text"])
    else:
        try:
            pages[1] = [raw.decode("utf-8-sig")]
        except UnicodeError:
            raise ValueError("Use UTF-8 text.") from None
    offsets = []
    chunks = []
    length = 0
    for spans in pages.values():
        text = " ".join(spans) if suffix == ".pdf" else spans[0]
        if suffix == ".pdf":
            text = re.sub(r"(?<=\w)-\r?\n(?=[a-z])", "", text)
            text = re.sub(r"\s+", " ", text).strip()
        offsets.append(length)
        chunks.append(text)
        length += len(text) + 1
    return "\n".join(chunks), {
        "hash": sha256(raw).hexdigest(),
        "format": suffix,
        "pages": len(pages),
        "offsets": offsets,
    }


def screen(docs, claims):
    """Sparse BM25 index built once per scan. Ranking alone never admits evidence."""
    passages = available(docs)
    check(passages, "Approve independent source passages at Gate A first.")
    size = len(passages)
    postings = defaultdict(list)
    length = {}
    for pid, p in passages.items():
        counts = Counter(_tokens(p["text"]))
        length[pid] = sum(counts.values())
        for token, n in counts.items():
            postings[token].append((pid, n))
    avg = sum(length.values()) / size or 1
    result = {}
    cache = {}
    for c in claims:
        query = c["text"][:1200]
        if query not in cache:
            scores = defaultdict(float)
            for word in sorted(set(_tokens(query))):
                rows = postings.get(word, [])
                if not rows:
                    continue
                weight = log((size + 1) / len(rows))
                for pid, n in rows:
                    scores[pid] += weight * n * 2.5 / (n + 1.5 * (0.25 + 0.75 * length[pid] / avg))
            cache[query] = [
                {"passage": pid, "score": round(scores[pid], 3)}
                for pid in sorted(scores, key=lambda x: (-scores[x], x))[:3]
            ]
        if cache[query]:
            result[c["id"]] = cache[query]
    return result


def leads(docs, claims, matches):
    """Surface possible problems for review. Never create evidence edges."""
    from .assurance.structural import _scope

    passages = available(docs)
    found = {}
    for claim in claims:
        suggestions = []
        for hit in matches.get(claim["id"], []):
            p = passages[hit["passage"]]
            shared = set(_tokens(claim["text"])) & set(_tokens(p["text"]))
            if len(shared) < 2 and not any(re.fullmatch(r"\d+\.\d+", token) for token in shared):
                continue
            for issue in _scope(claim, p):
                suggestions.append(
                    {
                        "category": issue["category"],
                        "reason": issue["rationale"],
                        "passage": p["id"],
                    }
                )
            if re.search(
                r"\b(erratum|corrigendum|mistaken|corrected value)\b", p["text"], re.IGNORECASE
            ) and re.search(r"\d+\.\d+|outperform|compar", claim["text"], re.IGNORECASE):
                suggestions.append(
                    {
                        "category": "possible correction",
                        "reason": "Check the reported number or comparison against the correction and the original table.",
                        "passage": p["id"],
                    }
                )
        if suggestions:
            found[claim["id"]] = suggestions
    return found
