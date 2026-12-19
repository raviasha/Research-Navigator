"""Crossref is an identity signal only. Keep reviewer decisions on the source separately."""

import re
from datetime import UTC, datetime
from unicodedata import normalize
from urllib.parse import quote

import httpx

from .ingest import digest

FIELDS = ("doi", "title", "authors", "year")


def _normalized(key, text):
    text = normalize("NFKC", str(text)).casefold().strip()
    if key == "doi":
        return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", text)
    return " ".join(re.findall(r"[^\W_]+", text))


def _fields(record):
    authors = [
        author.get("name") or " ".join(author.get(k, "") for k in ("given", "family")).strip()
        for author in record.get("author", [])
    ]
    year = record.get("published", {}).get("date-parts", [[""]])[0][0]
    if not record.get("DOI") or not record.get("title"):
        raise ValueError("Incomplete record")
    return {
        "doi": record["DOI"],
        "title": record["title"][0],
        "authors": ", ".join(authors),
        "year": str(year),
    }


def verify(source: dict, private: bool, *, cached: dict | None = None) -> dict:
    original = {k: str(source.get(k, "")) for k in FIELDS}
    doi = _normalized("doi", original["doi"])
    result = {
        "source_version": source.get("version"),
        "original": original,
        "registry": {},
        "status": "unverified",
        "mode": "none",
        "differences": [],
        "reason": "",
        "checked_at": datetime.now(UTC).isoformat(),
        "response_ref": None,
    }
    if private or source.get("private"):
        return {**result, "status": "skipped", "reason": "Private or offline"}
    if not re.fullmatch(r"10\.[0-9]{4,9}/[-._;()/:a-z0-9]{1,250}", doi) or ".." in doi.split("/"):
        return {**result, "reason": "Missing or unsupported DOI"}
    if cached is not None:
        registry = cached.get("registry", {})
        if _normalized("doi", registry.get("doi", "")) != doi or not cached.get("response_ref"):
            return {**result, "reason": "No matching cached record"}
        result.update(
            mode="cached", response_ref=cached["response_ref"], checked_at=cached["checked_at"]
        )
    else:
        result["mode"] = "live"
        try:
            response = httpx.get(
                "https://api.crossref.org/works/" + quote(doi, safe="/"),
                timeout=8,
                follow_redirects=False,
            )
            if response.status_code != 200:
                return {**result, "reason": f"Crossref HTTP {response.status_code}"}
            registry = _fields(response.json()["message"])
            result["response_ref"] = "crossref:" + digest(registry)
        except httpx.HTTPError as error:
            return {**result, "reason": "Crossref " + type(error).__name__}
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            return {**result, "reason": "Incomplete Crossref response"}
    differences = [
        key
        for key in FIELDS
        if not _normalized(key, original[key])
        or _normalized(key, original[key]) != _normalized(key, registry.get(key, ""))
    ]
    return {
        **result,
        "registry": registry,
        "differences": differences,
        "status": "mismatch" if differences else "matched",
    }


def resolved(source):
    check = source.get("check") or {}
    decision = source.get("resolution")
    if isinstance(decision, dict):
        decision = (
            decision.get("evidence") if decision.get("version") == source.get("version") else None
        )
    return bool(
        (isinstance(decision, str) and decision.strip())
        or (
            check.get("status") == "matched"
            and check.get("source_version") == source.get("version")
            and check.get("original") == {k: str(source.get(k, "")) for k in FIELDS}
        )
    )
