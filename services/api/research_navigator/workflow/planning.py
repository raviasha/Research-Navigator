"""M59. Signed planning preferences separate from live recommendation exports."""

from hashlib import sha256
from uuid import uuid4

from .. import decisions
from ..assurance.structural import structural
from ..evidence.registry import resolved
from ..evidence.retrieval import available
from ..evidence.synthesis import review_map
from ..models.gateway import digest
from . import completeness
from .graph import check
from .project import admitted, ids, reviewer, text
from .store import now

TASKS = {
    "coherence": "Assess whether the sources motivate the questions. Check mechanisms, populations, timing, causal assumptions and confounding. Separate proposed tests from measured benefits.",
    "style": "Inspect author prose for formulaic contrasts, editorial hooks and interface artifacts. Protect quotations, numbers, caveats and negations. Propose a targeted edit if needed.",
    "topology": "Check the source-to-claim lines and downstream reasoning for dangling citations, unsupported conclusions and cycles. Excluded contextual sources are not supporting claims.",
}


def options(rows, lead):
    keys = [r["id"] for r in rows]
    check(
        len(set(keys)) == len(rows) >= 2 and lead in keys,
        "Select one current lead and retain distinct alternatives",
    )
    return [
        {
            "id": r["id"],
            "hypothesis": r["hypothesis"],
            "status": "provisional" if r["id"] == lead else "open",
        }
        for r in rows
    ]


def validate_review(result, packet):
    check(
        isinstance(result, dict)
        and result.get("packet") == packet
        and result.get("blocking") == [],
        "Wrong packet or unresolved blocker",
    )
    for k in ("review", "rationale"):
        text(result.get(k), k)
    warnings = result.get("warnings")
    check(isinstance(warnings, list) and len(warnings) <= 50, "Invalid warning list")
    for w in warnings:
        text(w, "Warning")


def basis(s):
    return digest(
        {
            k: s.get(k)
            for k in (
                "id",
                "private",
                "question",
                "limits",
                "mode",
                "nodes",
                "edges",
                "sources",
                "results",
                "approvals",
                "logic",
                "decisions",
                "epochs",
                "rounds",
                "experiments",
                "dispositions",
                "schemas",
            )
        }
    )


def states(s, store, actor, other):
    group = [s]
    if other:
        check(other != s["id"], "Choose a different supporting project")
        group.append(store.load(other, actor))
    return group


def current(group, entry):
    return entry["basis"] == [basis(st) for st in group]


def prepare(group, packet, lead):
    anchors = {}
    choices = None
    for st in group:
        check(
            not st["private"] and not st["running"] and set(st["approvals"]) == {"gateA", "gateB"},
            "Requires idle public work with A and B approved and live C unsigned",
        )
        check(
            not st["errors"] and not st["logic"]["result"]["blockers"], "Resolve outstanding errors"
        )
        check(
            all(resolved(x) and not x.get("fixture") for x in admitted(st)),
            "Verified non-example sources required",
        )
        keys = ids(st, "synthesis")
        check(len(keys) == 1 and keys[0] in st["results"], "A current synthesis is required")
        k = keys[0]
        draft = st["results"][k]
        data = st["decisions"]
        check(
            not any(data.get(v) for v in ("proposal", "pending", "running"))
            and not st.get("experiments"),
            "Use live review for experimental decisions",
        )
        rows = data["bundle"]["ranking"]
        selected = options(sorted(rows, key=lambda r: r["id"]), lead)
        check(choices in (None, selected), "Align the lead and alternatives in both drafts")
        choices = selected
        check(
            decisions.grounded(data)
            and all(
                r["custom"] and r["binding"]["draft_hash"] == decisions.pilot.digest(draft)
                for r in rows
            )
            and sorted(draft["hypotheses"]) == sorted(r["hypothesis"] for r in rows),
            "Rebind all questions to current evidence",
        )
        graph = st["results"]["gateB"]["graph"][0]
        refs = review_map(draft, graph)
        issues, _ = structural(draft, st["sources"], available(st["sources"]), graph)
        check(
            not issues and not refs["isolated"] and not refs["differences"],
            "Resolve structural findings first",
        )
        check(
            not draft["abstained"]
            and draft["claims"]
            and draft["tests"]
            and draft["gaps"]
            and len(draft["gap_evidence"]) == len(draft["gaps"]),
            "Incomplete evidence",
        )
        completeness.review(st, k, {})
        for field in ("hypotheses", "tests", "limitations", "gaps"):
            check(all(v in packet for v in draft[field]), "Packet omits current " + field)
        for claim in draft["claims"]:
            suffix = " | " + claim["quote"].replace("\n", " ") + " => " + claim["text"]
            matches = [
                line[: -len(suffix)] for line in packet.splitlines() if line.endswith(suffix)
            ]
            check(
                len(matches) == 1 and matches[0].isalnum() and matches[0] not in anchors,
                "Include each exact source and claim with one unique label",
            )
            anchors[matches[0]] = {
                k: claim[k] for k in ("id", "source_id", "passage_id", "locator")
            }
    check(packet.count(" => ") == len(anchors), "Unrecognised claim lines")
    return choices, anchors


def run_local(entry, role, gateway):
    system = (
        TASKS[role]
        + " Review only research planning. Return verdict pass, warning or critical, one relevant anchor ID, concise rationale and proposed edit (none if unnecessary). Reserve critical for a material unsupported conclusion."
    )
    payload = {
        "packet": entry["packet"],
        "evidence_ids": list(entry["anchors"]),
        "decision": entry["options"],
    }
    receipts = []
    record = {
        "role": role,
        "system": system,
        "basis": entry["id"],
        "receipts": receipts,
        "complete": False,
    }
    entry["attempts"].append(record)
    try:
        result = gateway.ask("local", "planning_" + role, system, payload, False, receipts)
        record["result"] = result
        check(
            result.get("verdict") in ("pass", "warning", "critical")
            and result.get("anchor") in entry["anchors"],
            "Invalid local verdict or anchor",
        )
        text(result.get("rationale"), "Local rationale")
        text(result.get("edit"), "Local recommendation")
        check(
            len(receipts) == 1
            and receipts[0]["live"]
            and receipts[0]["status"] == "complete"
            and receipts[0]["cost"] == 0
            and receipts[0]["input_hash"] == digest(payload),
            "Missing local receipt",
        )
        record["complete"] = True
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        record["error"] = str(exc)[:400]


def apply(s, actor, p, store, gateway=None):
    reviewer(actor)
    op = p.get("op")
    history = s.setdefault("planning", [])
    if op == "prepare":
        packet = text(p.get("packet"), "Reviewed public packet", 15500)
        group = states(s, store, actor, p.get("other"))
        choices, anchors = prepare(group, packet, p.get("lead"))
        history.append(
            {
                "id": uuid4().hex,
                "other": p.get("other"),
                "basis": [basis(st) for st in group],
                "revisions": [st["revision"] for st in group],
                "packet": packet,
                "hash": sha256(packet.encode()).hexdigest(),
                "options": choices,
                "anchors": anchors,
                "actor": actor,
                "at": now(),
                "reviews": {},
                "attempts": [],
            }
        )
        return
    check(history and history[-1]["id"] == p.get("id"), "Select the current packet")
    entry = history[-1]
    group = states(s, store, actor, entry["other"])
    check(
        current(group, entry)
        and "signature" not in entry
        and not any(st["running"] for st in group),
        "Packet is signed, stale or busy",
    )
    role = p.get("role")
    if op == "account":
        check(
            role in TASKS and role not in entry["reviews"] and p.get("permission") is True,
            "Confirm a distinct public account review",
        )
        result = p.get("result")
        validate_review(result, entry["hash"][:12])
        link = text(p.get("url"), "Chat reference", 300)
        check(
            link.startswith("https://chatgpt.com/c/")
            and all(v["url"] != link and v["result"] != result for v in entry["reviews"].values()),
            "Use separate chats",
        )
        entry["reviews"][role] = {
            "result": result,
            "url": link,
            "model": text(p.get("model"), "Account model", 80),
            "actor": actor,
            "at": now(),
        }
        return
    done = {r["role"]: r for r in entry["attempts"] if r["complete"]}
    if op == "dispute":
        record = done.get(role)
        rejected = entry.setdefault("disputes", {})
        check(
            record
            and record["result"]["verdict"] == "critical"
            and role not in rejected
            and p.get("confirmed") is True
            and p.get("call") == record["receipts"][0]["id"]
            and p.get("anchor") == record["result"]["anchor"]
            and p["anchor"] in entry["anchors"],
            "Open and check the exact disputed source before rejecting this finding",
        )
        rejected[role] = {
            "actor": actor,
            "at": now(),
            "reason": text(p.get("reason"), "Evidence rationale"),
            "anchor": p["anchor"],
            "call": p["call"],
            "finding": digest(record["result"]),
        }
        return
    if op == "local":
        check(
            gateway and role in TASKS and role not in done and p.get("confirmed") is True,
            "Confirm one outstanding local audit",
        )
        run_local(entry, role, gateway)
        return
    check(
        op == "sign" and set(done) == set(entry["reviews"]) == set(TASKS) and p.get("ack") is True,
        "Complete all reviews and acknowledge limits",
    )
    check(
        len({r["receipts"][0]["id"] for r in done.values()}) == 3, "Distinct local checks required"
    )
    check(
        len({v["url"] for v in entry["reviews"].values()}) == 3, "Distinct account reviews required"
    )
    payload = {
        "packet": entry["packet"],
        "evidence_ids": list(entry["anchors"]),
        "decision": entry["options"],
    }
    for task, record in done.items():
        validate_review(entry["reviews"][task]["result"], entry["hash"][:12])
        receipt = record["receipts"][0]
        check(
            record["basis"] == entry["id"]
            and receipt["task"] == "planning_" + task
            and receipt["live"]
            and receipt["route"] == "local"
            and receipt["status"] == "complete"
            and receipt["cost"] == 0
            and receipt["input_hash"] == digest(payload)
            and receipt["prompt_hash"] == digest(record["system"])
            and receipt["output_hash"] == digest(record["result"]),
            "Audit provenance mismatch",
        )
        if record["result"]["verdict"] == "critical":
            decision = entry.get("disputes", {}).get(task)
            check(
                decision
                and decision["actor"] == actor
                and decision["call"] == receipt["id"]
                and decision["finding"] == digest(record["result"])
                and decision["reason"],
                "Revise the draft or review the disputed evidence before signing",
            )
    check(isinstance(p.get("reasons"), dict), "Review dispositions required")
    dispositions = {
        role: text(p.get("reasons", {}).get(role), "Review disposition") for role in TASKS
    }
    decision = {
        "scope": "Gate C · provisional research planning only",
        "actor": actor,
        "at": now(),
        "revision": s["revision"],
        "dispositions": dispositions,
        "reason": text(p.get("reason"), "Reason"),
        "grades": "historical, not endorsed",
        "study_authorised": False,
    }
    entry["signature"] = {**decision, "hash": digest([entry, decision])}


def status(s, store, actor):
    entry = s["planning"][-1]
    try:
        fresh = current(states(s, store, actor, entry["other"]), entry)
    except (PermissionError, ValueError):
        fresh = False
    if not fresh:
        return "stale"
    if "signature" not in entry:
        return "pending"
    packet = dict(entry)
    decision = dict(packet.pop("signature"))
    signature = decision.pop("hash")
    return "signed" if digest([packet, decision]) == signature else "invalid"
