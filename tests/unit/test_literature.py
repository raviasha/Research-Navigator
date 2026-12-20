"""M12 · V08 — no network during regression tests."""

from research_navigator.evidence import literature as lit

TEXT = """Results (Smith et al., 2010) 65.2. Jones (2009).
References
Amy Jones. 2009. Another experimental research design.
Joe Smith and Carol Lee. 2010. A large scale study of language.
Fred X. 2011. Erratum for a large scale study.
Amy Jones. 2014. Future research on the same subject."""


def test_rank_and_bound():
    plan = lit.plan(TEXT, 2012)
    assert plan[0]["title"] == "A large scale study of language"
    assert len([r for r in plan if r["kind"] == "citation"]) == 2
    assert all("erratum" not in r["title"].lower() for r in plan)


def test_exclude_corrections_and_untrusted_urls():
    for url in (
        "https://evil.invalid/x.pdf",
        "https://aclanthology.org/X12-0001e1.pdf",
        "https://aclanthology.org@evil.invalid/X12-0001.pdf",
        "https://arxiv.org/pdf/1710.00001v2",
    ):
        assert not lit.pdf_url(url)
    assert (
        lit.pdf_url("https://aclanthology.org/X12-0001") == "https://aclanthology.org/X12-0001.pdf"
    )


def test_legacy_location(monkeypatch):
    import httpx

    def download(url, limit):
        if url.endswith("/test10.pdf") and "/test10/" not in url:
            return b"%PDF-legacy"
        raise httpx.HTTPError("missing")

    monkeypatch.setattr(lit, "fetch", download)
    url = lit.pdf_url("https://proceedings.mlr.press/v22/test10.html")
    assert lit.public_pdf(url, lambda: True) == (
        "https://proceedings.mlr.press/v22/test10.pdf",
        b"%PDF-legacy",
    )


def test_prior_year_and_notices(monkeypatch):
    import json

    q = {"kind": "citation", "title": "Automatic search for earlier sources", "year": 2010}
    item = {
        "title": q["title"],
        "publication_year": 2010,
        "locations": [{"landing_page_url": "https://aclanthology.org/X10-1111"}],
    }
    rows = [
        item | {"publication_year": 2012},
        item | {"is_retracted": True},
        item | {"type": "erratum"},
        item | {"title": "Correction to " + q["title"]},
        item,
    ]
    monkeypatch.setattr(lit, "fetch", lambda *a: json.dumps({"results": rows}).encode())
    assert len(list(lit.candidates(q, 2012))) == 1
    assert not list(lit.candidates(q, 2010))
    monkeypatch.setattr(lit, "public_pdf", lambda u, active: (u, b"%PDF-"))
    monkeypatch.setattr(
        lit,
        "ingest",
        lambda *a: {"errors": [], "passages": [{"text": q["title"] + " Corrigendum"}]},
    )
    docs, log = lit.discover([q], 2012, lambda: True)
    assert not docs and log[0]["status"] == "Rejected by document checks"
