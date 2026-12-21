"""M11 · V01–V03. Local review of a section separate from the admitted paper corpus."""

import json
import re
from bisect import bisect_right
from hashlib import sha256
from uuid import uuid4

from . import assurance, evidence, paper_review
from .assurance.findings import finding
from .assurance.structural import structural
from .evidence import literature
from .evidence.registry import resolved
from .evidence.retrieval import available
from .models.gateway import digest
from .workflow import project
from .workflow.graph import check
from .workflow.store import now

DOI = re.compile(r"\b10\.\d{4,9}/[-._;()/:a-z0-9]{1,250}", re.IGNORECASE)
CITATION = re.compile(r"\[[0-9, ;–-]+\]|\([^()\n]{0,100}(?:19|20)\d\d[^()\n]{0,35}\)")
REPO = re.compile(r"https://github\.com/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+", re.IGNORECASE)


def _fingerprint(text):
    return sha256(text.encode()).hexdigest()


def _parse(text, sequence=0, paper=None):
    check(
        isinstance(text, str)
        and 0 < len(text) <= (300000 if paper else 12000)
        and text.strip()
        and "\0" not in text,
        "Use readable text up to 300,000 characters for files or 12,000 for pasted sections.",
    )
    claims = []
    start = 0
    # Avoid splitting common scholarly abbreviations from the name, year or number.
    separator = (
        r"(?<!\bet al\.)(?<!\bfig\.)(?<!\be\.g\.)(?<!\bi\.e\.)(?<!\bp\.)(?<=[.!?])[ \t]+|[\r\n]+|\Z"
    )
    for boundary in re.finditer(separator, text, re.IGNORECASE):
        sentence = text[start : boundary.start()].strip()
        if sentence:
            pos = text.index(sentence, start)
            citations = CITATION.findall(sentence)
            dois = [s.rstrip(".,;)") for s in DOI.findall(sentence)]
            claims.append(
                {
                    "id": "ms-" + digest([len(claims), sentence])[:16],
                    "text": sentence,
                    "start": pos,
                    "end": pos + len(sentence),
                    "citations": citations + dois,
                    "dois": dois,
                    "testable": bool(
                        re.search(
                            r"\b(?:improv\w*|reduc\w*|compar\w*|increas\w*|decreas\w*|"
                            r"outperform\w*|higher|lower|accuracy|recall|precision|versus|vs)\b|\d%",
                            sentence,
                            re.IGNORECASE,
                        )
                    ),
                }
            )
        start = boundary.end()
    check(
        0 < len(claims) <= (3000 if paper else 80),
        "Use up to 3,000 statements per file or 80 per pasted section.",
    )
    if paper and not sequence:
        for c in claims:
            c["page"] = bisect_right(paper["offsets"], c["start"])
    repos = [url.rstrip(".").removesuffix(".git") for url in REPO.findall(text)]
    return {
        "text": text,
        "version": digest([sequence, text]),
        "sha256": _fingerprint(text),
        "claims": claims,
        "repositories": list(dict.fromkeys(repos)),
    }


def _gate(s):
    return s["approvals"].get("gateA")


def _docs(s):
    """Exclude manuscript copies, including files with only wrapping differences."""
    m = s["manuscript"]
    blocked = {_fingerprint(m["original"]), m["sha256"]}
    if m.get("paper"):
        blocked.add(m["paper"]["hash"])
    words = [m[key].split() for key in ("original", "text")]

    def independent(doc):
        if doc["hash"] in blocked or not resolved(doc):
            return False
        # Stop at the first token that differs from both versions of this section.
        if m.get("paper"):
            normalize = lambda v: re.sub(r"\s+", "", re.sub(r"(?<=\w)-\s+(?=[a-z])", "", v))
            corpus = normalize(" ".join(p["text"] for p in doc["passages"]))
            return all(corpus != normalize(m[key]) for key in ("original", "text"))
        possible = words
        count = 0
        for p in doc["passages"]:
            for word in p["text"].split():
                possible = [v for v in possible if count < len(v) and v[count] == word]
                if not possible:
                    return True
                count += 1
        return all(len(v) != count for v in possible)

    return [d for d in project.admitted(s) if independent(d)]


def _clear(m):
    for key in ("audit", "receipts", "matches", "note", "audit_error"):
        m.pop(key, None)


def _current(s):
    m = dict(s["manuscript"])
    if m.get("gate") != _gate(s):
        _clear(m)
        m.pop("screen", None)
        m.pop("leads", None)
        m.pop("reviews", None)
        m.update(links={}, gate=_gate(s), stale=True)
    return m


def _frozen(s, m):
    """Give each use of a passage its own claim edge, preserving the original locator."""
    originals = _docs(s) if m["links"] else []
    docs = {d["id"]: d for d in originals}
    index = available(originals)
    nodes, edges, claims, extra, selected = {}, [], [], [], {}
    for row in m["claims"]:
        cid = row["id"]
        nodes[cid] = "claim"
        claim = {
            "id": cid,
            "text": row["text"],
            "source_id": "",
            "passage_id": "",
            "locator": "",
            "quote": "",
        }
        claims.append(claim)
        link = m["links"].get(cid)
        if not link:
            extra.append(
                finding(
                    "topology",
                    claim,
                    "unmapped",
                    "No linked passage. Inspect the source and its context.",
                )
            )
            continue
        passage = index[link["passage"]]
        sid = passage["source_id"]
        source = docs[sid]
        # The existing structural auditor uses a one-to-one passage/claim projection.
        # Keep the canonical passage ID for the first edge and alias repeated uses only.
        pid = passage["id"]
        if pid in nodes:
            pid += "-" + cid
        occurrence = {**passage, "id": pid, "claim_id": cid, "canonical_id": passage["id"]}
        selected.setdefault(sid, {**source, "passages": []})["passages"].append(occurrence)
        claim.update(
            source_id=sid, passage_id=pid, locator=passage["locator"], quote=passage["text"]
        )
        nodes[sid] = "paper"
        nodes[pid] = "passage"
        ref = {"source": pid, "passage_id": pid, "locator": passage["locator"]}
        edges.append(dict(ref, target=sid, type="derived-from"))
        edges.append(dict(ref, target=cid, type=link["relation"]))
        for other in link.get("context", []):
            q = index[other]
            qsid = q["source_id"]
            alias = other + "-context-" + cid if other in nodes else other
            extra_passage = {**q, "id": alias, "canonical_id": other, "claim_id": cid}
            selected.setdefault(qsid, {**docs[qsid], "passages": []})["passages"].append(
                extra_passage
            )
            nodes[qsid] = "paper"
            nodes[alias] = "passage"
            secondary = {"source": alias, "passage_id": alias, "locator": q["locator"]}
            edges.append(dict(secondary, target=qsid, type="derived-from"))
            edges.append(dict(secondary, target=cid, type="context"))
        if link["relation"] != "supports":
            extra.append(finding("coherence", claim, link["relation"], link["reason"]))
        for doi in row["dois"]:
            source_doi = DOI.search(source.get("doi", ""))
            if not source_doi or doi.casefold() != source_doi.group().rstrip(".,;)").casefold():
                extra.append(
                    finding(
                        "identity",
                        claim,
                        "DOI unresolved",
                        "This DOI does not match the linked paper. Check the edition and reference.",
                    )
                )
        if len(row["citations"]) > 1 or any(
            t.startswith("[") and re.search(r"[,;–-]", t) for t in row["citations"]
        ):
            extra.append(
                finding(
                    "identity",
                    claim,
                    "multiple references",
                    "One primary passage is mapped. Inspect the other references separately.",
                    "warning",
                )
            )
    graph = {
        "nodes": [{"id": k, "type": v} for k, v in nodes.items()],
        "edges": edges,
        "rules": [],
    }
    draft = {"claims": claims, "text": "\n".join(c["text"] for c in claims), "counterevidence": []}
    candidate = {"draft": draft, "section_hash": m["sha256"], "version": m["version"]}
    return candidate, list(selected.values()), graph, extra


def _inspect(s, m):
    candidate, sources, graph, extra = _frozen(s, m)
    findings, _ = structural(candidate["draft"], sources, available(sources), graph)
    # A missing link can trigger three equivalent graph errors. Keep one actionable finding.
    return extra + [
        f
        for f in findings
        if f["claim_id"] in m["links"]
        and f["category"] not in ("open premise", "counterevidence")
        and (f["category"] != "disconnected" or m["links"][f["claim_id"]]["relation"] == "supports")
    ]


def _revision(m, text, actor, reason):
    updated = _parse(text, len(m["changes"]) + 1, m.get("paper"))
    m.pop("screen", None)
    m.pop("leads", None)
    m.pop("reviews", None)
    check(updated["text"] != m["text"], "Change the section before saving a revision.")
    m["changes"].append(
        {
            "before": m["version"],
            "after": updated["version"],
            "actor": actor,
            "reason": reason,
            "at": now(),
            "findings_before": len(m["findings"]),
        }
    )
    _clear(m)
    m.update(updated)
    # Text, numbering or scope can alter the meaning of other statements.
    m["links"] = {}
    m.pop("attachments", None)


def _publication(s, m):
    from .pilot_lab import current_runs
    from .reproduction import REPO, protocol

    doi = protocol()["doi"]
    cited = doi in {item for claim in m["claims"] for item in claim["dois"]}
    if not cited and REPO.casefold() not in {r.casefold() for r in m["repositories"]}:
        return None
    return {
        r["id"]: r
        for r in current_runs(s, "publication", "figure6")
        if r["kind"] == "reproduce" and r["status"] == "admitted"
    }


def _attach(s, m, p, actor):
    check(
        p.get("version") == m["version"] and p.get("confirm") is True,
        "Confirm the applicable claim and review version.",
    )
    cid, receipt = p["claim"], p["receipt"]
    check(cid in {r["id"] for r in m["claims"]}, "Select a current statement.")
    check(
        receipt in (_publication(s, m) or {}),
        "Cite the exact paper and use an admitted current receipt.",
    )
    m.setdefault("attachments", {})[cid] = {
        "actor": actor,
        "at": now(),
        "reason": project.reason(p),
        "receipt": receipt,
        "version": m["version"],
    }
    m.pop("note", None)


def handle(s, action, p, actor, engine):
    check("gateC" not in s["approvals"], "Open an unsigned project to review a manuscript.")
    check(
        not s["running"] and not (s.get("manuscript") or {}).get("running"),
        "Wait for the current review or workflow to finish.",
    )
    if action == "manuscript_import":
        check(p.get("permitted") is True, "Confirm permission for local review.")
        check(not s.get("manuscript"), "Use a new project for another manuscript.")
        text, paper = paper_review.extract(p) if "data" in p else (p.get("text"), None)
        m = {
            **_parse(text, paper=paper),
            "paper": paper,
            "title": project.text(p.get("title"), "Title", 180),
            "id": uuid4().hex,
            "original": text,
            "actor": actor,
            "at": now(),
            "links": {},
            "gate": _gate(s),
            "attempts": [],
            "changes": [],
        }
        s["manuscript"] = m
    else:
        check(s.get("manuscript"), "Import a section first.")
        m = s["manuscript"] = _current(s)
        if action in ("manuscript_plan", "manuscript_discover"):
            project.reviewer(actor)
            check(m.get("paper") and not _gate(s), "Use a full paper before Gate A.")
            if action == "manuscript_plan":
                queries = literature.plan(m["original"], p.get("year"))
                check(queries, "No usable title or topic found.")
                m["lookup_plan"] = {"year": p["year"], "queries": queries}
                return
            check(public_search(engine, s), "Public online projects only.")
            check(len(s["sources"]) < 20, "Source library full.")
            check(
                p.get("public") is True and m.get("lookup_plan"),
                "Preview and authorise public search.",
            )
            m["running"] = {
                "id": uuid4().hex,
                "kind": "literature",
                "actor": actor,
                "at": now(),
                "revision": s["revision"] + 1,
                "version": m["version"],
            }
            return
        if action == "manuscript_scan":
            docs = _docs(s)
            m["screen"] = paper_review.screen(docs, m["claims"])
            m["leads"] = paper_review.leads(docs, m["claims"], m["screen"])
            m["findings"] = _inspect(s, m)
            return
        if action != "manuscript_search":
            project.reviewer(actor)
        if action in ("manuscript_search", "manuscript_link"):
            row = next((c for c in m["claims"] if c["id"] == p.get("claim")), None)
            check(row, "Select a statement from the current version.")
            docs = _docs(s)
            if action == "manuscript_search":
                query = project.text(p.get("query", row["text"][:600]), "Query", 600)
                matches = evidence.search(docs, query)
                m["matches"] = {"claim": row["id"], "query": query, "rows": matches}
                return
            relation = p.get("relation")
            check(
                relation in ("supports", "contradicts", "unclear", "unlink"), "Choose a relation."
            )
            reason = project.reason(p)
            if relation == "unlink":
                check(row["id"] in m["links"], "Select a linked statement.")
                del m["links"][row["id"]]
            else:
                passage = available(docs).get(p.get("passage"))
                check(passage, "Choose a current, independent Gate A passage.")
                context = p.get("context", [])
                check(
                    isinstance(context, list)
                    and len(context) <= 2
                    and all(
                        isinstance(q, str) and q in available(docs) and q != passage["id"]
                        for q in context
                    )
                    and len(set(context)) == len(context),
                    "Choose up to two distinct Gate A context passages.",
                )
                m["links"][row["id"]] = {
                    "context": context,
                    "passage": passage["id"],
                    "source": passage["source_id"],
                    "locator": passage["locator"],
                    "relation": relation,
                    "reason": reason,
                    "actor": actor,
                    "at": now(),
                }
            m.get("reviews", {}).pop(row["id"], None)
            _clear(m)
        elif action == "manuscript_revise":
            _revision(m, p.get("text"), actor, project.reason(p))
        elif action == "manuscript_attach":
            _attach(s, m, p, actor)
            return
        elif action == "manuscript_note":
            m["note"] = {"actor": actor, "at": now(), "reason": project.reason(p)}
            return
        elif action == "manuscript_audit":
            check(p.get("confirm") is True, "Confirm three local requests.")
            check(s["mode"] == "live" and m["links"], "Use Live and link a Gate A passage first.")
            check(all(not d.get("fixture") for d in _docs(s)), "Replace exercise sources first.")
            check(
                not s["decisions"].get("running")
                and (s.get("benchmark") or {}).get("status") != "running",
                "Wait for active work to finish.",
            )
            target = p.get("claim")
            if m.get("paper") or target is not None:
                check(
                    isinstance(target, str) and target in m["links"],
                    "Link the selected statement before reviewing.",
                )
                m.get("reviews", {}).pop(target, None)
            _clear(m)
            m["running"] = {
                "claim": target,
                "id": uuid4().hex,
                "actor": actor,
                "at": now(),
                "version": m["version"],
                "revision": s["revision"] + 1,
            }
            return
        else:
            raise ValueError("Unknown manuscript operation.")
    m["stale"] = False
    m["findings"] = _inspect(s, m)
    if action == "manuscript_revise":
        m["changes"][-1]["findings_after"] = len(m["findings"])


def public_search(engine, s):
    return not (engine.offline or s["private"] or any(d.get("private") for d in s["sources"]))


def search_public(engine, pid, actor, frozen):
    stage = frozen["manuscript"]["running"]
    plan = frozen["manuscript"]["lookup_plan"]

    def valid(s):
        return (
            s["revision"] == stage["revision"]
            and public_search(engine, s)
            and (s.get("manuscript") or {}).get("running") == stage
            and not _gate(s)
        )

    def active():
        with engine.lock:
            return valid(engine.store.load(pid, actor))

    try:
        docs, log = literature.discover(
            plan["queries"], plan["year"], active, min(5, 20 - len(frozen["sources"]))
        )
        status = "completed"
    except Exception:  # noqa: BLE001 - Do not expose URLs, query strings or transport errors.
        docs, log, status = [], [], "failed"
    with engine.lock:
        s = engine.store.load(pid, actor)
        m = s.get("manuscript") or {}
        if m.get("running") != stage:
            s.setdefault("quarantined_manuscripts", []).append(dict(stage, status="superseded"))
        else:
            if not valid(s):
                status, docs, log = "superseded", [], []
            existing = {d["hash"] for d in s["sources"]} | {m["paper"]["hash"]}
            added = [d for d in docs if d["hash"] not in existing]
            if added:
                s["sources"].extend(added)
                project.invalidate(s, project.ids(s, "ingest"))
                s["retrieval"] = []
            m.pop("running")
            m.setdefault("lookups", []).append(
                dict(
                    stage,
                    status=status,
                    finished=now(),
                    year=plan["year"],
                    log=log,
                    added=len(added),
                )
            )
        engine.store.save(s, actor, "Public literature search · " + status)


def recover(s):
    m = s.get("manuscript")
    if not m or not m.get("running"):
        return False
    m["attempts"].append(dict(m.pop("running"), status="interrupted", finished=now()))
    m["audit_error"] = "The review was interrupted. Check the runtime before retrying."
    return True


def review(engine, pid, actor, frozen):
    """Run without holding the project write lock. Never send any section to a hosted route."""
    stage = frozen["manuscript"]["running"]
    receipts = []
    audit = None
    issue = None

    def current(s):
        m = s.get("manuscript") or {}
        return (
            m.get("running") == stage
            and m.get("gate") == _gate(s)
            and s["mode"] == "live"
            and "gateC" not in s["approvals"]
        )

    def ask(task, system, payload):
        nonlocal issue
        with engine.lock:
            check(current(engine.store.load(pid, actor)), "Review superseded")
        # Keep an explicit limit for Qwen's short local context. No silent truncation.
        if len(json.dumps(payload, ensure_ascii=False).encode()) > 12000:
            issue = "Evidence exceeds this local context limit. Review a shorter section."
            raise ValueError(issue)
        return engine.gateway.ask("local", task, system, payload, True, receipts)

    try:
        scope = frozen["manuscript"]
        if stage.get("claim"):
            scope = {**scope, "claims": [c for c in scope["claims"] if c["id"] == stage["claim"]]}
        candidate, sources, graph, _ = _frozen(frozen, scope)
        audit = assurance.audit(candidate, sources, graph, ask, local=True)
        status = "complete" if audit["complete"] else "incomplete"
    except Exception:  # noqa: BLE001 - fail closed without exposing private review text
        status = "failed"
        issue = "Local review failed. Check the runtime and retry."
    with engine.lock:
        s = engine.store.load(pid, actor)
        if not current(s):
            status = "quarantined"
        m = s.get("manuscript")
        if not m or m.get("running") != stage:
            s.setdefault("quarantined_manuscripts", []).append(
                dict(stage, status="quarantined", finished=now(), receipts=receipts)
            )
        else:
            m.pop("running")
            m["attempts"].append(dict(stage, status=status, finished=now(), receipts=receipts))
            if status != "quarantined":
                if stage.get("claim"):
                    m.setdefault("reviews", {})[stage["claim"]] = audit or {
                        "complete": False,
                        "audits": [],
                        "findings": [],
                        "error": issue,
                    }
                else:
                    m.update(receipts=receipts, audit=audit, audit_error=issue)
        if status != "quarantined":
            from .assurance.catalogue import run as record_rules

            record_rules(
                s, "verify", "verify", audit or {}, receipts, error=status == "failed", actor=actor
            )
        engine.store.save(s, actor, "Local manuscript review · " + status)


def _experiments(s, m):
    if not s.get("pilot_runs"):
        return {}
    from .pilot_lab import current_runs

    return {
        c["id"]: [r for r in current_runs(s, "manuscript", c["id"]) if r["status"] == "admitted"]
        for c in m["claims"]
    }


def _report(s, m, *, redacted=False):
    audit = m.get("audit") or {}
    docs = {d["id"]: d for d in s["sources"]}
    lines = [
        "RESEARCH NAVIGATOR  /  LOCAL VERIFICATION REPORT",
        "Redacted local summary · manuscript " + m["id"] if redacted else m["title"],
        f"Project revision {s['revision']} · text SHA-256 {m['sha256']}",
        "Advisory review only. No research approval or certification of truth.",
        "Sentence boundaries and citation markers are estimates. Inspect the original paper.",
        f"Gate A links · {len(m['links'])} of {len(m['claims'])} statements",
        f"Rule checks · {sum(f['category'] != 'unmapped' for f in m['findings'])} findings · {len(m['claims']) - len(m['links'])} unmapped statements (unverified, not errors)",
        "Local AI review · "
        + (
            "in progress"
            if m.get("running")
            else "three calls completed"
            if audit.get("complete")
            else "incomplete"
            if audit or m.get("receipts") or m.get("audit_error")
            else "not run on this version"
        ),
    ]
    reviews = m.get("reviews", {})
    if m.get("paper") or reviews:
        lines[-1] = (
            f"Local AI review · {sum(bool(v['complete']) for v in reviews.values())} of {len(m['claims'])} statements completed · {len(reviews)} attempted"
        )
        if m.get("paper"):
            lines.append(
                f"Original file SHA-256 {m['paper']['hash']} · {m['paper']['pages']} page(s). Page markers apply to original extraction only."
            )
        if m.get("running"):
            lines.append("Review in progress")
    if m.get("audit_error"):
        lines.append(m["audit_error"])
    findings = m["findings"] + [f for f in audit.get("findings", []) if f["origin"] == "model"]
    pilots = _experiments(s, m)
    if m.get("paper"):
        lines.extend(["", "REVIEW PRIORITIES"])
        for num, c in enumerate(m["claims"], 1):
            cid = c["id"]
            if cid in m["links"]:
                lines.append(f"Statement {num} · reviewer marked {m['links'][cid]['relation']}")
            elif cid in m.get("leads", {}):
                lines.append(f"Statement {num} · Unconfirmed · inspect retrieved passages")
            for run in pilots.get(cid, []):
                lines.append(f"Statement {num} · {run['title']} · {run['result']['verdict']}")
            if cid in reviews:
                lines.append(
                    f"Statement {num} · "
                    + (" / ".join(a["verdict"] for a in reviews[cid]["audits"]) or "incomplete")
                )
        if lines[-1] == "REVIEW PRIORITIES":
            lines.append("No reviewed evidence or suggested flags yet. Review source coverage.")
        lines += ["", "STATEMENT REGISTER"]
    grouped = {}
    for f in findings:
        grouped.setdefault(f["claim_id"], []).append(f)
    passages = available(_docs(s)) if m["links"] or m.get("leads") else {}
    for i, c in enumerate(m["claims"], 1):
        page = f"p. {c['page']} · " if c.get("page") else ""
        lines += ["", f"{i}. {page}{c['id'] if redacted else c['text']}"]
        if c["id"] not in m["links"]:
            lines.append("  Unverified · no reviewed link")
            for lead in m.get("leads", {}).get(c["id"], []):
                q = passages[lead["passage"]]
                lines.append(
                    f"  Unconfirmed · {lead['category']} · {q['source_id']} · {q['locator']} · {q['id']}"
                )
                if not redacted:
                    lines.append("  " + docs[q["source_id"]]["title"] + " · " + lead["reason"])
        if review := reviews.get(c["id"]):
            if not review["complete"]:
                lines.append("  Incomplete AI checks")
            for judgement in review["audits"]:
                lines.append(
                    f"  {judgement['auditor']} · {judgement['verdict']}"
                    + ("" if redacted else " · " + judgement["rationale"])
                )
            grouped.setdefault(c["id"], []).extend(
                f for f in review["findings"] if f.get("origin") == "model"
            )
        if link := m["links"].get(c["id"]):
            d = docs[link["source"]]
            status = (d.get("check") or {}).get("status", "unverified")
            lines += [
                f"  {d['id'] if redacted else d['title']} · {link['locator']} · registry {status} · {link['passage']}",
                f"  {link['actor']} · {link['relation']}"
                + ("" if redacted else " · " + link["reason"]),
            ]
            for n, pid in enumerate([link["passage"], *link.get("context", [])]):
                q = passages[pid]
                source = docs[q["source_id"]]
                if n:
                    lines.append(f"  Context · {q['source_id']} · {q['locator']} · {pid}")
                if not redacted:
                    lines.append(
                        f"  {source['title']} · {source.get('doi') or source.get('url') or source['id']} · {q['locator']}"
                    )
                    lines.append("  | " + q["text"].replace("\n", "\n  | "))
        for f in grouped.get(c["id"], []):
            if f["claim_id"] == c["id"]:
                label = "AI" if f.get("origin") == "model" else "Rule"
                category = "model finding" if redacted and label == "AI" else f["category"]
                lines.append(
                    f"  {label} · {f['severity']} · {category}"
                    + ("" if redacted else " · " + f["rationale"])
                )
                if not redacted and (repair := f.get("repair")):
                    lines.append(f"  Suggested edit · {repair['before']} → {repair['after']}")
        link = m.get("attachments", {}).get(c["id"])
        if link and (receipt := (m.get("publication") or {}).get(link["receipt"])):
            result = receipt["result"]
            lines += [
                f"  Figure 6 statistics only · {result['verdict']} · {receipt['id']}",
                f"  {result['metric']}",
            ]
            if not redacted:
                lines += [f"  Application to this statement · {link['actor']} · {link['reason']}"]
        for r in pilots.get(c["id"], []):
            if redacted:
                lines.append(
                    f"  Pilot · {r['id']} · {r['result']['verdict']} · {r['result']['complete']} usable"
                )
                continue
            lines += [
                f"  Reviewed pilot · {r['title']} · {r['id']}",
                f"  {r['decision']['actor']} · {r['decision']['reason']}",
                (
                    f"  {r['result']['metric']} · {r['result']['verdict']} · "
                    f"{r['result']['complete']} of {r['result']['n']} usable"
                ),
                f"  {r['result']['interpretation']}",
            ]
            result = r["result"]
            if r["kind"] == "challenge":
                cfg = r["config"]
                lines += [
                    f"  Stress condition · {cfg['scenario']}",
                    f"  {cfg['criterion']} · {cfg['direction']} is better · required improvement > {cfg['margin']} · minimum {cfg['minimum']}",
                    f"  Input SHA-256 {cfg['sha256']} · {cfg['source']}",
                ]
                if "worst" in result:
                    lines += [
                        f"  Worst gain {result['worst']:.6g} at usable pair {result['witness_row']} · mean gain {result['mean_gain']:.6g} · excluding strongest pair {result['stress_mean']:.6g}"
                    ]
            if result["score"] is not None:
                lines += [
                    (
                        f"  Baseline {result['baseline']:.4g} → variant {result['variant']:.4g}"
                        f" · {result['wins']} wins, {result['losses']} losses, {result['ties']} ties"
                        f" · promise {result['score']}/100"
                    ),
                ]
    for run in s.get("pilot_runs", []):
        if (
            run["scope"] == "manuscript"
            and run["status"] != "admitted"
            and run["fingerprint"] == digest([m["id"], m["version"]])
        ):
            lines.append(f"Excluded pilot · {run['target']} · {run['status']}")
    if audit:
        lines += ["", "Local judges · shared model. Check each response against its sources."]
        for a in audit["audits"]:
            lines.append(
                f"{a['auditor']} · {a['verdict']}" + ("" if redacted else " · " + a["rationale"])
            )
    if m["changes"] and not redacted:
        lines += ["", "Revisions"]
        for change in m["changes"]:
            lines.append(
                f"{change['before'][:10]} → {change['after'][:10]} · {change['actor']} · {change['reason']}"
            )
    if not redacted:
        for run in m.get("lookups", []):
            lines.append(
                f"OpenAlex · before {run['year']} · {run['status']} · {run['added']} candidates added, subject to Gate A"
            )
            for row in run["log"]:
                lines.append(
                    f"{row['query']['title']} · {row['status']} · {row.get('url', '')} {row.get('sha256', '')}"
                )
    if not redacted and (note := m.get("note")):
        lines += ["", f"Reviewer note · {note['actor']} · {note['reason']}"]
    return "\n".join(lines)


def refresh(s):
    """Derive current evidence status for authenticated local display only."""
    if not s.get("manuscript"):
        return
    m = s["manuscript"] = _current(s)
    if m.get("stale"):
        m["findings"] = _inspect(s, m)
    receipts = _publication(s, m)
    if receipts is not None:
        m["publication"] = {
            key: {"id": key, "result": {k: r["result"][k] for k in ("verdict", "metric")}}
            for key, r in receipts.items()
        }
    m["report"] = _report(s, m)

    # Keep the full manuscript, quoted passages, free-text notes and model prose local.
    if not s["private"] and not any(d.get("private") for d in s["sources"]):
        m["download"] = _report(s, m, redacted=True)
