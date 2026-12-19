"""Addressable PDF pages and UTF-8 text. Offsets are Unicode characters within a page."""

import json
import re
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader


def digest(data):
    return sha256(
        json.dumps(
            data, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def _pages(suffix, content):
    if suffix == ".txt":
        try:
            yield 1, content.decode("utf-8"), None
        except UnicodeDecodeError:
            yield 1, None, "Expected UTF-8 text"
        return
    try:
        reader = PdfReader(BytesIO(content))
        if reader.is_encrypted or not len(reader.pages):
            yield None, None, "Encrypted or empty PDF"
            return
        for i, page in enumerate(reader.pages, 1):
            try:
                yield i, page.extract_text(), None
            except Exception:  # noqa: BLE001 - isolate unreadable data from PDF parsing
                yield i, None, "PDF page extraction failed"
    except Exception:  # noqa: BLE001 - isolate unreadable data from PDF parsing
        yield None, None, "Unreadable PDF"


def _sections(text):
    # Separate paragraphs, splitting long unbroken PDF text at a nearby word boundary.
    start = 0
    for boundary in [m.start() for m in re.finditer(r"\r?\n(?:[ \t]*\r?\n)+", text)] + [len(text)]:
        while start < boundary:
            if text[start].isspace():
                start += 1
                continue
            end = min(boundary, start + 1400)
            if end < boundary:
                space = text.rfind(" ", start + 700, end)
                if space != -1:
                    end = space
            yield start, text[start:end].rstrip()
            start = end


def ingest(filename: str, content: bytes, metadata: dict) -> dict:
    name = Path(filename).name
    suffix = Path(name).suffix.lower()
    if suffix not in (".pdf", ".txt"):
        raise ValueError("Upload a PDF or a UTF-8 .txt file")
    checksum = sha256(content).hexdigest()
    source_id = f"s-{checksum[:20]}"
    fields = {
        k: str(metadata.get(k) or "").strip() for k in ("title", "authors", "year", "doi", "url")
    }
    fields["title"] = fields["title"] or Path(name).stem
    source = {
        **fields,
        "id": source_id,
        "hash": checksum,
        "filename": name,
        "version": digest([checksum, fields]),
        "passages": [],
        "errors": [],
        "private": bool(metadata.get("private", False)),
    }
    # Only a byte-for-byte match with a local catalogue entry can pin sample locations.
    if suffix == ".pdf" and metadata.get("hash") == checksum:
        manifest = Path(__file__).resolve().parents[4] / "fixtures" / "corpus" / "manifest.json"
        entries = json.loads(manifest.read_text())
        source["manifest_locations"] = next(
            (e["locators"] for e in entries if e["hash"] == checksum), []
        )
    for page, text, error in _pages(suffix, content):
        if error or not text or not text.strip() or "\0" in text:
            source["errors"].append({"page": page, "reason": error or "No readable text"})
            continue
        for start, span in _sections(text):
            end = start + len(span)
            tag = digest([checksum, page, start, end, span])[:20]
            source["passages"].append(
                {
                    "id": "p-" + tag,
                    "claim_id": "c-" + tag,
                    "source_id": source_id,
                    "text": span,
                    "hash": sha256(span.encode()).hexdigest(),
                    "start": start,
                    "end": end,
                    "page": page,
                    "locator": f"p. {page} · chars {start}–{end}",
                }
            )
    return source
