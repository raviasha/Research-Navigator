"""M7 · matched arm generation, independent challenges and durable case checkpoints.

No answer keys or reviewer labels are read by this module. Only the review service
may adjudicate output or reconcile ratings. All proposals remain unsigned.
"""

import json
import os
import re
from copy import deepcopy
from uuid import uuid4

from ..assurance.auditors import ROLES, Response
from ..evidence import reconcile
from ..evidence.registry import resolved
from ..evidence.retrieval import available
from ..models.gateway import MODELS, digest
from ..workflow.graph import check
from ..workflow.project import ROOT, admitted, reviewer
from ..workflow.store import now
from .copies import propose
from .metrics import words

RUBRIC = ("fabricated", "category", "unsupported", "style", "disconnected", "circular")
PROMPTS = ROOT / "prompts" / "benchmark"


def cases():
    folder = ROOT / "fixtures" / "benchmark"
    split = json.loads((folder / "split.json").read_text())
    held = [q for q in split if q["split"] == "heldout"]
    challenges = json.loads((folder / "challenges.json").read_text())
    check(
        len(split) == 6 and len(held) == 4 and len({q["id"] for q in held}) == 4,
        "Expected two development and four distinct held-out prompts",
    )
    check(
        len(challenges) == 18 and len({c["id"] for c in challenges}) == 18,
        "Expected 18 distinct controlled challenges",
    )
    return held, challenges


def _routes(s):
    return {
        k: next(n["route"] for n in s["nodes"] if n["kind"] == k) for k in ("synthesis", "audit")
    }


def _fingerprint(s):
    return digest(
        [
            s["mode"],
            s["private"],
            s["approvals"].get("gateA"),
            s["approvals"].get("gateB"),
            s["sources"],
            _routes(s),
        ]
    )


def _busy(s):
    return s.get("running") or s.get("active") or s.get("decisions", {}).get("running")


def freeze(s, actor, request):
    """Bind one approval to this project's current revision and one batch only."""
    check(not _busy(s), "Wait for the active workflow or H2 run to finish.")
    previous = s.get("benchmark") or {}
    check(previous.get("status") != "running", "An evaluation is already running.")
    check(
        not previous
        or previous.get("status") == "failed"
        or (previous.get("status") == "ready" and previous.get("report")),
        "Finish both reviews and generate the current report first.",
    )
    operation = "retry" if previous.get("status") == "failed" else "start"
    check(
        request.get("op") == operation and request.get("parent") == previous.get("id"),
        "Start a new batch or retry the current failed batch by ID.",
    )
    fields = {"op"} | ({"parent"} if previous else set())
    if s["mode"] == "live":
        reviewer(actor)
        fields.add("confirmed")
        check(request.get("confirmed") is True, "Confirm up to 94 live calls on this revision.")
    check(set(request) == fields, "Unexpected benchmark authorisation fields.")
    check(
        {"gateA", "gateB"} <= s["approvals"].keys(),
        "Approve the corpus and evidence at Gates A and B",
    )
    frozen = s["results"]["gateB"]
    matrix = frozen["matrix"][0]
    graph = frozen["graph"][0]
    sources = admitted(s)
    check(all(resolved(x) for x in sources), "Complete source identity review")
    check(not reconcile(matrix, graph, sources)["blockers"], "Reconcile both evidence branches")
    private = s["private"] or any(x.get("private") for x in sources)
    routes = _routes(s)
    live = s["mode"] == "live"
    if live:
        check(
            not any(x.get("fixture") for x in [*sources, matrix, graph]),
            "Use reviewed sources and live extractions for live evaluation",
        )
        if private or os.getenv("RN_OFFLINE") == "1":
            check(
                set(routes.values()) == {"local"},
                "Reassign private and offline runs to the local model",
            )
    passages = available(sources)
    context = [passages[row["passage_id"]] for row in matrix["rows"]]
    held, challenges = cases()
    prompts = {
        role: (PROMPTS / f"{role}.md").read_text() + "\n" + (PROMPTS / "response.md").read_text()
        for role in ROLES
    }
    # Same instructions, context and model limits. Only the workflow receives branch extractions.
    prompts["generation"] = (PROMPTS / "generation.md").read_text()
    models = {k: MODELS[r] for k, r in routes.items()}
    manifest_hash = digest([held, challenges, prompts, context, routes, models])
    started = now()
    return deepcopy(
        {
            "id": uuid4().hex,
            "authorisation": {
                "actor": actor,
                "at": started,
                "revision": s["revision"],
                "operation": operation,
                "max_calls": 94 if live else 0,
                "manifest_hash": manifest_hash,
            },
            "parent": previous.get("id"),
            "base_revision": s["revision"],
            "status": "running",
            "started": started,
            "progress": 0,
            "total": len(held) * 2 + len(challenges),
            "origin": "live" if live else "preview",
            "private": private,
            "fingerprint": _fingerprint(s),
            "routes": routes,
            "models": models,
            "context": context,
            "context_hash": digest(context),
            "evidence_hash": digest([matrix, graph]),
            "references": [
                {k: x[k] for k in ("id", "title", "year", "authors", "doi", "version")}
                for x in sources
            ],
            "upstream": {
                "approvals": {k: s["approvals"][k] for k in ("gateA", "gateB")},
                "receipts": [r["id"] for r in s.get("receipts", [])],
            },
            "planned": {"generations": 16, "pairs": 8, "individual": 24, "challenges": 18},
            "prompts": prompts,
            "tasks": held,
            "challenge_inputs": challenges,
            "manifest_hash": manifest_hash,
            "outputs": [],
            "pairs": [],
            "challenges": {},
            "challenge_edits": {},
            "challenge_runs": {},
            "receipts": [],
            "reviews": {},
            "report": None,
        }
    )


class Stale(Exception):
    pass


def _cost(receipts):
    costs = [r.get("cost") for r in receipts]
    return sum(costs) if costs and all(c is not None for c in costs) else None


def _elapsed(receipts):
    times = [r.get("elapsed_ms") for r in receipts]
    return sum(times) if times and all(t is not None for t in times) else None


def _output(q, rep, arm, text, failed, receipts, **details):
    return {
        "id": uuid4().hex,
        "case": q["id"],
        "task": q["task"],
        "rep": rep,
        "arm": arm,
        "text": text,
        "hash": digest(text),
        "failed": failed,
        "elapsed_ms": _elapsed(receipts),
        "cost": _cost(receipts),
        "calls": [r["id"] for r in receipts],
        **details,
    }


def _generate(b, q, rep, arm, branches, dispatch):
    payload = {"question": q["task"], "passages": b["context"]}
    if arm == "original":
        payload.update(branches)
    start = len(b["receipts"])
    raw = None
    text = ""
    error = None
    try:
        if b["origin"] == "preview":
            raw = {
                "claims": [
                    {"text": p["text"], "passage_id": p["id"], "quote": p["text"]}
                    for p in b["context"]
                ]
            }
        else:
            raw = dispatch(arm, b["prompts"]["generation"], payload)
        # Retain bad citations as generated so reviewers can assess them without correction.
        claims = raw["claims"]
        check(isinstance(claims, list) and claims, "Empty original")
        check(
            all(isinstance(c.get("text"), str) and c["text"].strip() for c in claims),
            "Empty section text",
        )
        check(any(words(c["text"]) for c in claims), "No candidate prose")
        text = "\n".join(
            c["text"] + (" [" + str(c["passage_id"]) + "]" if c.get("passage_id") else "")
            for c in claims
        )
    except (ValueError, TypeError, AttributeError, KeyError, RuntimeError, OSError) as exc:
        error = type(exc).__name__
    return _output(
        q,
        rep,
        arm,
        text,
        bool(error),
        b["receipts"][start:],
        raw=raw,
        error=error,
        input_hash=digest(payload),
        prompt_hash=digest(b["prompts"]["generation"]),
    )


def _audit_input(payload):
    """Preserve literal identifiers, including broken links, without assigning labels."""
    details = []
    for claim in payload["claims"]:
        passage = claim.get("passage_id")
        details.append(
            {
                "claim_id": claim["id"],
                "brackets": re.findall(r"\[[^\]]+\]", claim["text"]),
                "citations": claim.get("citations", [passage] if passage else []),
                "depends_on": claim.get("depends_on", []),
            }
        )
    return {**payload, "claim_details": details}


def _judges(b, payload, dispatch):
    target_ids = {c["id"] for c in payload["claims"]}
    evidence_ids = {p["id"] for p in payload["passages"]}
    responses = {}
    for role in ROLES:
        prompt = b["prompts"][role]
        record = {
            "auditor": role,
            "input_hash": digest(payload),
            "prompt_hash": digest(prompt),
            "failed": False,
            "findings": [],
            "calls": [],
            "origin": b["origin"],
        }
        start = len(b["receipts"])
        if b["origin"] == "live":
            try:
                raw = dispatch(role, prompt, payload)
                record["raw"] = raw
                response = Response.model_validate(raw)
                allowed = (
                    {"supported", "contradicted", "insufficient", "category mismatch"}
                    if role == "coherence"
                    else {"pass", "flag"}
                )
                check(
                    response.verdict in allowed
                    and (response.verdict in ("pass", "supported")) != bool(response.findings),
                    "Inconsistent verdict",
                )
                check(set(response.evidence_ids) <= evidence_ids, "Unknown passage")
                checked = []
                for finding in response.findings:
                    check(
                        finding.claim_id in target_ids and finding.category in RUBRIC,
                        "Invalid target or category",
                    )
                    checked.append({**finding.model_dump(), "auditor": role})
                record["findings"] = checked
            except (ValueError, TypeError, AttributeError, KeyError, RuntimeError, OSError) as exc:
                record.update(failed=True, error=type(exc).__name__)
        record["calls"] = [r["id"] for r in b["receipts"][start:]]
        responses[role] = record
    return responses


def _proposal(text, records):
    if not text or any(r["failed"] for r in records):
        return {"text": text, "failed": True, "applied": [], "conflicts": []}
    return propose(text, [f for r in records for f in r["findings"]])


def _pair(b, q, rep, branches, dispatch):
    baseline = _generate(b, q, rep, "baseline", branches, dispatch)
    original = _generate(b, q, rep, "original", branches, dispatch)
    b["outputs"].extend([baseline, original])
    if original["failed"]:
        judges = {r: {"failed": True, "findings": [], "calls": []} for r in ROLES}
    else:
        claims = [
            {**{k: c[k] for k in ("text", "passage_id", "quote") if k in c}, "id": f"C{i}"}
            for i, c in enumerate(original["raw"]["claims"], 1)
        ]
        payload = {
            "text": original["text"],
            "claims": claims,
            "references": b["references"],
            "passages": b["context"],
            "graph": branches["graph"],
        }
        judges = _judges(b, _audit_input(payload), dispatch)
    b["pairs"].append(
        {
            "case": q["id"],
            "rep": rep,
            "baseline": baseline["id"],
            "original": original["id"],
            "draft_hash": original["hash"],
            "audits": judges,
        }
    )
    for arm in ("combined", *ROLES):
        records = list(judges.values()) if arm == "combined" else [judges[arm]]
        call_ids = {c for r in records for c in r["calls"]}
        receipts = [r for r in b["receipts"] if r["id"] in call_ids]
        b["outputs"].append(
            _output(
                q,
                rep,
                arm,
                receipts=receipts,
                original=original["id"],
                original_hash=original["hash"],
                **_proposal(original["text"], records),
            )
        )


def _challenge(b, case, dispatch):
    key = case["id"]
    payload = _audit_input({k: case[k] for k in ("text", "passages", "claims", "references")})
    start = len(b["receipts"])
    responses = _judges(b, payload, dispatch)
    records = list(responses.values())
    receipts = b["receipts"][start:]
    b["challenge_runs"][key] = {
        "responses": responses,
        "input_hash": digest(payload),
        "missing_receipts": 3 - len(receipts),
        "complete": b["origin"] == "live"
        and len(receipts) == len(ROLES)
        and len({r["id"] for r in receipts}) == len(ROLES)
        and {r.get("task") for r in receipts if r.get("live") and r.get("status") == "complete"}
        == set(ROLES)
        and not any(r["failed"] for r in records),
        "elapsed_ms": _elapsed(receipts),
        "cost": _cost(receipts),
    }
    b["challenge_edits"][key] = _proposal(case["text"], records)
    b["challenges"][key] = [
        {"target": f["claim_id"], "category": f["category"]} for r in records for f in r["findings"]
    ]


def run(engine, pid, actor, s):
    """Execute once from the initiating snapshot. No retry of missing or failed attempts."""
    b = deepcopy(s["benchmark"])

    def current():
        latest = engine.store.load(pid, actor)
        active = latest.get("benchmark") or {}
        if (
            active.get("id") != b["id"]
            or active.get("status") != "running"
            or active.get("authorisation") != b["authorisation"]
            or b["authorisation"]["actor"] != actor
            or _busy(latest)
            or _fingerprint(latest) != b["fingerprint"]
        ):
            raise Stale
        return latest

    def dispatch(task, system, payload):
        with engine.lock:
            current()
            if len(b["receipts"]) >= b["authorisation"]["max_calls"]:
                raise Stale
        route = b["routes"]["synthesis" if task in ("original", "baseline") else "audit"]
        return engine.gateway.ask(
            route, task, system, deepcopy(payload), b["private"], b["receipts"]
        )

    def checkpoint():
        with engine.lock:
            latest = current()
            b["progress"] += 1
            if b["progress"] == b["total"]:
                b.update(status="ready", finished=now())
            latest["benchmark"] = b
            engine.store.save(latest, actor, "Evaluation case " + str(b["progress"]))

    try:
        branches = {k: s["results"]["gateB"][k][0] for k in ("matrix", "graph")}
        for q in b["tasks"]:
            for rep in (1, 2):
                _pair(b, q, rep, branches, dispatch)
                checkpoint()
        for case in b["challenge_inputs"]:
            _challenge(b, case, dispatch)
            checkpoint()
    except Exception as exc:  # noqa: BLE001 - persist the failure at the worker boundary
        with engine.lock:
            latest = engine.store.load(pid, actor)
            if (latest.get("benchmark") or {}).get("id") != b["id"]:
                return
            b.update(
                status="failed",
                finished=now(),
                error=type(exc).__name__,
                quarantined=isinstance(exc, Stale),
            )
            latest["benchmark"] = b
            engine.store.save(latest, actor, "Interrupted evaluation")
