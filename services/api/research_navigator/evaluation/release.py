"""Product release evidence, separate from research sign-off."""

from ..assurance.auditors import ROLES
from ..models.gateway import digest
from ..workflow.graph import check
from ..workflow.project import reviewer, text
from ..workflow.store import now
from .runner import _fingerprint

OWNERS = {
    f"P1-0{i + 1}": x
    for i, x in enumerate(
        ["Assurance", "Product", "Product", "Assurance", "Execution", "Assurance"]
    )
}


def _current_attempts(s, run_id, kind):
    # Never borrow a receipt from another run, a superseded retry, or a different candidate.
    latest = {a["node"]: a for a in s["attempts"]}
    receipts = {r["id"]: r for r in s["receipts"]}
    for node in s["nodes"]:
        key = node["id"]
        if kind and node["kind"] != kind:
            continue
        a = latest.get(key)
        out = s["results"].get(key)
        if not (
            a
            and out
            and not out.get("fixture")
            and a.get("origin") == "live"
            and a["run_id"] == run_id
            and a["status"] == "complete"
            and a["route"] == node["route"]
            and a.get("output_hash") == digest(out)
        ):
            continue
        calls = [receipts.get(cid, {}) for cid in a.get("calls", [])]
        audit = node["kind"] == "audit"
        tasks = set(ROLES) if audit else {node["kind"]}
        if len(calls) != len(tasks) or {r.get("task") for r in calls} != tasks:
            continue
        if audit and not (out.get("complete") and out.get("candidate_hash")):
            continue
        if all(
            r.get("live")
            and r["status"] == "complete"
            and r["run_id"] == run_id
            and r["node"] == key
            and r["route"] == a["route"]
            and (not audit or r.get("candidate_hash") == out["candidate_hash"])
            for r in calls
        ):
            yield a, out


def _evidence(s, key, run_id):
    check(s["mode"] == "live", "Live evidence required")
    if key == "P1-06":
        b = s.get("benchmark") or {}
        report = b.get("report") or {}
        check(
            b.get("status") == "ready"
            and b.get("origin") == "live"
            and b.get("id") == run_id == report.get("id")
            and report.get("complete_live")
            and {"gateA", "gateB"} <= s["approvals"].keys()
            and b["fingerprint"] == _fingerprint(s),
            "Current live comparison report required",
        )
        return {"fingerprint": b["fingerprint"], "report_hash": digest(report)}

    kind = {"P1-01": "graph", "P1-02": "synthesis", "P1-03": "ingest", "P1-04": "audit"}.get(key)
    matches = list(_current_attempts(s, run_id, kind))
    check(matches, "Select a live run with current results and matching model receipts")
    evidence = {}
    if key == "P1-01":
        logic = s.get("logic") or {}
        proposals = {
            (r["claim_id"], r["passage_id"], r["locator"])
            for a, out in matches
            if a["route"] == "specialist"
            for r in out["rules"]
        }
        check(
            "gateB" in s["approvals"]
            and not logic.get("result", {}).get("blockers")
            and any(
                r.get("approved") and (r["claim_id"], r["passage_id"], r["locator"]) in proposals
                for r in logic.get("rules", [])
            ),
            "Current approved specialist translation required",
        )
        evidence["logic_hash"] = digest(logic)
    elif key == "P1-02":
        check(any(out.get("retrieval") for _, out in matches), "Missing retrieved evidence")
    elif key == "P1-03":
        refs = []
        for doc in s["sources"]:
            lookup = doc.get("check") or {}
            if (
                not doc.get("excluded")
                and not doc.get("fixture")
                and doc.get("passages")
                and lookup.get("status") == "matched"
                and lookup.get("mode") == "live"
                and lookup.get("source_version") == doc["version"]
                and lookup.get("response_ref")
            ):
                refs.append(lookup["response_ref"])
        check("gateA" in s["approvals"] and refs, "Current admitted live DOI match required")
        evidence["registry"] = refs
    elif key == "P1-05":
        check(
            {a["route"] for a, _ in matches} == {"local", "specialist", "frontier"},
            "Three current successful model routes required in the selected run",
        )
    return {
        **evidence,
        "attempts": [a["id"] for a, _ in matches],
        "calls": [cid for a, _ in matches for cid in a["calls"]],
    }


def _workflow_hash(s):
    # Layout and comments are independent from execution.
    return digest(
        [
            [{k: v for k, v in n.items() if k not in ("x", "y", "status")} for n in s["nodes"]],
            s["edges"],
            s["private"],
            s["mode"],
            s["question"],
            s["limits"],
            s["approvals"].get("gateA"),
        ]
    )


def current_checks(s):
    """Project stale approvals as blocked while preserving the immutable recorded decision."""
    checks = s["checks"].copy()
    for key, row in checks.items():
        if row["status"] != "passed":
            continue
        try:
            valid = (
                row.get("origin") == "live"
                and row.get("workflow_hash") == _workflow_hash(s)
                and row.get("evidence") == _evidence(s, key, row["run_id"])
            )
        except (ValueError, KeyError, StopIteration):
            valid = False
        if not valid:
            checks[key] = {
                **row,
                "previous_status": "passed",
                "status": "blocked",
                "blocker": "Evidence changed. Review the current live run.",
            }
    return checks


def record(s, p, actor):
    reviewer(actor)
    key = p["check"]
    status = p["status"]
    check(key in OWNERS and status in ("passed", "failed", "blocked"), "Invalid release record")
    run_id = text(p.get("run_id"), "Run ID", 100)
    link = text(p.get("link"), "Evidence reference", 400)
    note = text(p.get("reason"), "Reviewer rationale or blocker")
    if status == "passed":
        check(
            s["mode"] == "live"
            and p.get("live") is True
            and not any(x in link.lower() for x in ["replay", "fixture"]),
            "Live evidence required",
        )
        proof = _evidence(s, key, run_id)
    if key in s["checks"]:
        s.setdefault("check_history", []).append(s["checks"][key])
    s["checks"][key] = {
        "check": key,
        "owner": OWNERS[key],
        "origin": "live" if status == "passed" else s["mode"],
        "workflow_hash": _workflow_hash(s),
        "evidence": proof if status == "passed" else None,
        "status": status,
        "run_id": run_id,
        "link": link,
        "blocker": note if status == "blocked" else None,
        "reason": note,
        "reviewer": actor,
        "at": now(),
        "revision": s["revision"],
    }


TRACE_FIELDS = {
    "id",
    "task",
    "node",
    "route",
    "provider",
    "endpoint",
    "requested",
    "model",
    "status",
    "cost",
    "tokens",
    "elapsed_ms",
    "run_id",
    "input_hash",
    "output_hash",
    "prompt_hash",
    "schema_hash",
    "candidate_hash",
    "version",
    "origin",
    "calls",
    "live",
    "at",
    "started",
    "finished",
}
PASSAGE_FIELDS = {
    "id",
    "hash",
    "source_id",
    "claim_id",
    "page",
    "locator",
    "start",
    "end",
    "rank",
    "score",
    "index_version",
    "method",
    "settings",
}


def _select(item, fields):
    return {key: value for key, value in item.items() if key in fields}


def _trace(rows):
    return [_select(row, TRACE_FIELDS) for row in rows if not row.get("private")]


def _redact(value, restricted, field=None):
    """Project a new public copy. Never mutate signed objects or recalculate their hashes."""
    if isinstance(value, list):
        return [_redact(v, restricted, field) for v in value]
    if isinstance(value, dict):
        output = {}
        for key, item in value.items():
            if key in {"raw", "prompt", "prompts", "messages", "passages"}:
                continue
            if key == "coverage" and field is None and "decision" in value:
                output[key] = {
                    section: {
                        "version": record["version"],
                        "items": [
                            {
                                "id": row["id"],
                                "passage_id": row["passage_id"],
                                "label": row["label"],
                                "choice": record["decisions"][row["id"]]["choice"],
                                "decision_hash": digest(record["decisions"][row["id"]]),
                            }
                            for row in record["items"]
                        ],
                    }
                    for section, record in item.items()
                }
            elif key == "quote":
                output["quote_hash"] = digest(item)
            elif key == "retrieval":
                output[key] = [_select(p, PASSAGE_FIELDS) for p in item]
            else:
                output[key] = _redact(item, restricted, key)
        return output
    # Preview drafts are extracts. Live proposals and reviewer notes can copy input too.
    if isinstance(value, str) and field in {
        "text",
        "original",
        "draft",
        "scope",
        "missing",
        "gaps",
        "review_question",
        "hypothesis",
        "falsifier",
        "significance",
        "feasibility",
        "uncertainty",
        "limitations",
        "tests",
        "hypotheses",
        "outcome",
        "controls",
        "failure",
        "test",
        "gap",
        "combined_text",
        "before",
        "after",
        "diff",
        "note",
        "reason",
        "rationale",
        "support",
    }:
        for phrase, replacement in restricted.items():
            value = value.replace(phrase, replacement)
    return value


def _restricted(passages):
    return {p["text"]: "[" + p["id"] + "]" for p in passages if p.get("text")}


def _comparison(b):
    check(not b.get("private"), "Private comparisons cannot be publicly exported")
    # Keep adjudicated tables, paired copies, repairs, call provenance and original labels.
    # Reimport the pinned papers and prompt files locally to reconstruct input payloads.
    bundle = _select(
        b,
        {
            "id",
            "parent",
            "status",
            "authorisation",
            "base_revision",
            "started",
            "finished",
            "origin",
            "fingerprint",
            "routes",
            "models",
            "context_hash",
            "evidence_hash",
            "references",
            "upstream",
            "planned",
            "manifest_hash",
            "sheet_hash",
            "pairs",
            "challenge_runs",
            "challenges",
            "challenge_edits",
            "reviews",
            "adjudicated",
            "report",
        },
    )
    bundle["receipts"] = _trace(b.get("receipts", []))
    context = b.get("context", [])
    bundle["context"] = [_select(p, PASSAGE_FIELDS) for p in context]
    prompts = b.get("prompts", {})
    bundle["prompt_hashes"] = {k: digest(v) for k, v in prompts.items()}
    bundle["task_hashes"] = {q["id"]: digest(q["task"]) for q in b.get("tasks", [])}
    bundle["outputs"] = [
        _select(
            o,
            {
                "id",
                "case",
                "rep",
                "arm",
                "hash",
                "text",
                "original",
                "original_hash",
                "failed",
                "applied",
                "conflicts",
                "calls",
                "input_hash",
                "prompt_hash",
                "elapsed_ms",
                "cost",
            },
        )
        for o in b.get("outputs", [])
    ]
    restricted = _restricted(context)
    restricted.update({v: "[prompt]" for v in prompts.values() if v})
    restricted.update({q["task"]: "[task]" for q in b.get("tasks", []) if q.get("task")})
    return _redact(bundle, restricted)


def export(s, kind):
    check(
        not s["private"] and not any(d.get("private") for d in s.get("sources", [])),
        "Private projects cannot be publicly exported",
    )
    header = {"project": s["id"], "revision": s["revision"]}
    if kind == "workflow":
        return {**header, "nodes": s["nodes"], "edges": s["edges"]}
    if kind == "trace":
        return {**header, "receipts": _trace(s["receipts"]), "attempts": _trace(s["attempts"])}
    if kind == "checks":
        return {**header, "checks": current_checks(s), "history": s.get("check_history", [])}
    if kind == "benchmark":
        check(
            s.get("benchmark") and s["benchmark"].get("report"),
            "Complete adjudication before export",
        )
        return {**header, "redacted": True, "evaluation": _comparison(s["benchmark"])}
    if kind == "report":
        check("gateC" in s["approvals"], "Only signed sections or recommendations are exportable")
        signed = s["results"]["gateC"]
        restricted = _restricted(p for d in signed["drafts"] for p in d.get("retrieval", []))
        return {**header, "redacted": True, "signed": _redact(signed, restricted)}
    raise ValueError("Unknown export")
