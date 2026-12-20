"""V08. Bounded public literature retrieval. No paper text sent as a document."""

import re
from collections import Counter
from datetime import date
from unicodedata import normalize

import httpx

from .ingest import ingest
from .retrieval import _tokens

NOTICE = re.compile(
    r"\b(?:errata?|erratum|corrigend\w+|correction(?:s)? (?:to|of|for)|retract\w+|addendum|corrected version|expression of concern)\b",
    re.IGNORECASE,
)


def plan(text, year):
    if type(year) is not int or not 1900 <= year <= date.today().year:
        raise ValueError("Enter the publication year.")
    text = normalize("NFKC", re.sub(r"(?<=\w)-\s*\n(?=\w)", "", text))
    body, _, refs = re.sub(
        r"(?i)\b(?:references|bibliography)\b", "References", re.sub(r"\s+", " ", text)
    ).rpartition("References")
    if not body:
        body, refs = refs, ""
    rows = {}
    for hit in re.finditer(r"\b((?:19|20)\d\d)[a-z]?\.\s+([^.!?]{12,190})[.!?]", refs):
        if len(rows) >= 100:
            break
        y, title = int(hit[1]), hit[2].strip()
        if y >= year or NOTICE.search(title) or "@" in title or "/" in title:
            continue
        authors = refs[max(0, hit.start() - 250) : hit.start()].rstrip(". ").rsplit(". ", 1)[-1]
        names = {w.lower() for w in re.findall(r"[^\W\d_]{2,}", authors)} - {"and", "et", "al"}
        score = 0
        for cite in re.finditer(rf"\b{y}[a-z]?\b", body):
            context = body[max(0, cite.start() - 45) : cite.start()]
            words = re.findall(r"[^\W\d_]+", context.lower())
            if names.intersection(words[-4:]):
                nearby = body[max(0, cite.start() - 210) : cite.end() + 210]
                score += (
                    1
                    + 4 * bool(re.match(r"[) ]+\d+\.\d+", body[cite.end() :]))
                    + min(6, len(re.findall(r"\d+\.\d+", nearby)))
                )
        rows[title] = {"title": title, "year": y, "kind": "citation", "score": score}
    queries = sorted(rows.values(), key=lambda r: -r["score"])[:8]
    terms = Counter(t for t in _tokens(body) if t.isalpha() and len(t) > 4)
    if len(terms) >= 4:
        queries.append(
            {
                "title": " ".join(t for t, _ in terms.most_common(4)),
                "kind": "topic",
                "year": None,
                "score": 0,
            }
        )
    return queries


def pdf_url(url):
    if not isinstance(url, str):
        return None
    url = url.removeprefix("http://").removeprefix("https://").rstrip("/")
    if re.fullmatch(r"aclanthology\.org/[A-Z]\d\d-\d{4}(?:\.pdf)?", url):
        return "https://" + url.removesuffix(".pdf") + ".pdf"
    if re.fullmatch(r"aclanthology\.org/\d{4}\.[a-z0-9-]+\.\d+(?:\.pdf)?", url):
        return "https://" + url.removesuffix(".pdf") + ".pdf"
    if re.fullmatch(r"ceur-ws\.org/Vol-\d+/[\w-]+\.pdf", url) and not NOTICE.search(url):
        return "https://" + url
    if m := re.fullmatch(
        r"proceedings\.mlr\.press/(v\d+)/([a-z0-9]+)(?:\.html|\.pdf|/\2\.pdf)", url
    ):
        return f"https://proceedings.mlr.press/{m[1]}/{m[2]}/{m[2]}.pdf"
    if m := re.fullmatch(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})(?:v1)?(?:\.pdf)?", url):
        return f"https://arxiv.org/pdf/{m[1]}v1"
    if m := re.fullmatch(r"doi\.org/10\.18653/v1/([A-Z]\d\d-\d{4})", url):
        return pdf_url("https://aclanthology.org/" + m[1])
    return None


def fetch(url, limit):
    with httpx.stream("GET", url, timeout=10, follow_redirects=False) as response:
        response.raise_for_status()
        buf = bytearray()
        for chunk in response.iter_bytes(65536):
            buf.extend(chunk)
            if len(buf) > limit:
                raise ValueError("Source too large")
        return bytes(buf)


def public_pdf(url, active):
    try:
        return url, fetch(url, 10_000_000)
    except httpx.HTTPError:
        legacy = re.fullmatch(r"https://proceedings\.mlr\.press/(v\d+)/([a-z0-9]+)/\2\.pdf", url)
        if not legacy or not active():
            raise
        url = f"https://proceedings.mlr.press/{legacy[1]}/{legacy[2]}.pdf"
        return url, fetch(url, 10_000_000)


def candidates(query, year):
    import json
    from urllib.parse import urlencode

    params = {
        "search": query["title"],
        "filter": f"to_publication_date:{year - 1}-12-31",
        "per_page": 5,
    }
    payload = json.loads(fetch("https://api.openalex.org/works?" + urlencode(params), 2_000_000))
    for work in payload["results"][:5]:
        title = work.get("title") or ""
        y = work.get("publication_year")
        if (
            not title
            or type(y) is not int
            or y >= year
            or work.get("is_retracted")
            or NOTICE.search(title)
            or work.get("type") in ("erratum", "retraction", "paratext")
        ):
            continue
        terms = set(_tokens(normalize("NFKC", title)))
        if query["kind"] == "citation":
            q = set(_tokens(query["title"]))
            if query["year"] != y or len(terms & q) < 0.75 * max(len(terms), len(q), 1):
                continue
        elif len(terms.intersection(query["title"].split())) < 2:
            continue
        for loc in work.get("locations") or []:
            url = pdf_url(loc.get("pdf_url")) or pdf_url(loc.get("landing_page_url"))
            if url:
                yield {
                    "title": title[:300],
                    "year": str(y),
                    "url": url,
                    "doi": (work.get("doi") or "")[:200],
                }
                break


def discover(queries, year, active, limit=5):
    """Only server-computed queries. Return candidates for Gate A, never approvals."""
    docs = []
    log = []
    seen = set()
    for query in queries:
        if not active():
            raise ValueError("Search no longer authorised")
        record = {"query": query, "status": "No eligible open match"}
        log.append(record)
        try:
            results = list(candidates(query, year))
        except (httpx.HTTPError, ValueError, KeyError, AttributeError, TypeError):
            record.update(status="Index unavailable")
            continue
        for meta in results[:2]:
            if meta["url"] in seen:
                continue
            seen.add(meta["url"])
            if not active():
                raise ValueError("Search no longer authorised")
            try:
                meta["url"], raw = public_pdf(meta["url"], active)
                if not raw.startswith(b"%PDF-"):
                    raise ValueError("Not a PDF")
                doc = ingest("open-paper.pdf", raw, meta)
                spans = doc["passages"]
                title = set(_tokens(normalize("NFKC", meta["title"])))
                opening = set(_tokens(normalize("NFKC", spans[0]["text"])))
                if (
                    doc["errors"]
                    or len(spans) > 350
                    or not title
                    or len(opening & title) < 0.7 * len(title)
                    or any(NOTICE.search(normalize("NFKC", p["text"])) for p in spans)
                ):
                    record.update(status="Rejected by document checks")
                    continue
            except (httpx.HTTPError, ValueError, IndexError):
                record.update(status="PDF unavailable")
                continue
            if any(d["hash"] == doc["hash"] for d in docs):
                record.update(status="Duplicate")
                continue
            record.update(
                status="Retrieved",
                url=meta["url"],
                title=meta["title"],
                year=meta["year"],
                sha256=doc["hash"],
            )
            docs.append(doc)
            break
        if len(docs) >= limit:
            break
    return docs, log
