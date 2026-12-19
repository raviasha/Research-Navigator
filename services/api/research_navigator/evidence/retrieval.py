"""Small, stateless paper index. Callers supply a single authorised corpus snapshot."""

import re

from rank_bm25 import BM25Plus

from .ingest import digest

SETTINGS = {
    "k1": 1.5,
    "b": 0.75,
    "delta": 0.0,
    "tokenizer": "unicode-casefold-decimal-dehyphenate-2",
    "idf": "ln((N+1)/df)",
}
STOP = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "did",
        "do",
        "does",
        "for",
        "from",
        "how",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "was",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
    ]
)


def _tokens(text):
    continuous = re.sub(r"(?<=\w)-\r?\n(?=[a-z])", "", text.casefold())
    return [term for term in re.findall(r"\d+\.\d+|[^\W_]+", continuous) if term not in STOP]


def available(sources):
    for key in ("project_id", "corpus_version"):
        if len({s.get(key) for s in sources}) > 1:
            raise ValueError(f"Mixed {key} in paper index")
    admitted = [s for s in sources if not s.get("excluded") and s.get("admitted", True)]
    if len({s["id"] for s in admitted}) != len(admitted):
        raise ValueError("Resolve duplicate source versions at Gate A")
    return {
        p["id"]: p
        for s in admitted
        for p in s["passages"]
        if p["id"] not in s.get("rejected", []) and not p.get("rejected")
    }


def search(sources: list, query: str) -> list:
    passages = sorted(available(sources).values(), key=lambda p: p["id"])
    words = sorted(set(_tokens(query)))
    corpus = [_tokens(p["text"]) for p in passages]
    if not words or not any(corpus):
        return []
    # Positive IDF avoids the zero/negative single-paper weights of BM25Okapi.
    # delta=0 removes the BM25+ offset for documents with no matching tokens.
    index = BM25Plus(corpus, **{k: SETTINGS[k] for k in ("k1", "b", "delta")})
    scores = index.get_scores(words)
    ordered = sorted(zip(passages, scores), key=lambda item: -item[1])
    version = digest(
        [
            SETTINGS,
            sorted(s["version"] for s in sources if not s.get("excluded")),
            [p["id"] for p in passages],
        ]
    )
    return [
        {
            **p,
            "rank": n,
            "score": float(score),
            "method": "BM25",
            "query": query,
            "index_version": version,
            "settings": SETTINGS.copy(),
        }
        for n, (p, score) in enumerate(ordered[:5], 1)
        if score > 0
    ]
