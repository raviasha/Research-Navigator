"""A03 M3/M8 T04/T05/T15. Compare the OS observer against the local test's other evidence."""

import hashlib
import itertools
import json
import re
import sqlite3
import sys
import zlib
from collections import Counter
from datetime import datetime
from pathlib import Path

from capture import event_row


def examine(rows, report, browser_tcp, runners):
    """Return discrepancies. Even a full match is insufficient to certify all egress."""
    gaps = []
    counts = Counter()
    for row in rows:
        role = row["role"]
        if role in ("before", "after"):
            continue
        if "unparsed" in row:
            gaps.append("Unparsed native report")
            continue
        if row["op"] != "network-outbound" or row["kind"] != "ip":
            if row["result"] != "deny":
                gaps.append("Unexpected non-IP allowance")
            continue
        result = row["result"]
        dest = row["port"]
        counts[role, result] += row["occurrences"]
        if result == "allow":
            if dest not in {"browser": {18149}, "api": {11449}, "ollama": runners}.get(role, set()):
                gaps.append("Unexpected port allowance")
        elif result != "deny" or role not in ("control", "browser") or dest != 443:
            gaps.append("Unexplained direct IP event")
    expected = {
        ("api", "allow"): report["python_model_connects"],
        ("browser", "allow"): browser_tcp,
        ("browser", "deny"): report["chrome_external_attempts"],
        ("control", "deny"): 1,
    }
    for key, target in expected.items():
        if counts[key] != target:
            gaps.append(f"{key[0]} {key[1]} count {counts[key]} vs {target}")
    if counts["ollama", "allow"] < report["paired_loopback_connections"]["ollama_runner"]:
        gaps.append("Fewer model connections than observed socket pairs")
    return gaps


def load(path):
    return json.loads(path.read_text())


def lines(path):
    return [json.loads(l) for l in path.read_text().splitlines() if l.startswith("{")]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def review(trial):
    (root,) = (trial / "workspace/.local").glob("isolation-*")
    data = load(root / "review.json")
    draft = data["draftExercise"]
    header = load(trial / "observer.json")
    report = load(root / "report.json")
    browser = lines(root / "browser.jsonl")
    chrome = lines(root / "chrome.jsonl")
    sockets = lines(root / "sockets.jsonl")
    sockets_time = [datetime.fromisoformat(r["at"]) for r in sockets]
    first, last = (datetime.fromisoformat(report[k]) for k in ("started", "finished"))
    ticks = [first] + sockets_time + [last]
    tag = re.search(r"RN[a-z0-9]+", (trial / "workspace/before.sb").read_text())[0]
    native = [r for e in lines(trial / "native-private.ndjson") if (r := event_row(e, tag))]
    tcp = sum(r["local"] and r["type"] == "TCP_CONNECT_ATTEMPT" for r in chrome)
    runners = {
        int(r["dest"].split(":")[-1])
        for r in sockets
        if r["role"] == "runner" and "->" not in r["dest"]
    }
    gaps = examine(native, report, tcp, runners)
    controls = {
        role: sum(e.get("occurrences", 1) for e in native if e["role"] == role)
        for role in ("before", "after")
    }
    if not header["controls_verified"] or not header["stayed_running"] or header["suspected_drops"]:
        gaps.append("OS observer control, continuity or loss check failed")
    with sqlite3.connect(
        (root / "app/navigator.sqlite3").resolve().as_uri() + "?mode=ro&immutable=1", uri=True
    ) as db:
        states = [
            json.loads(zlib.decompress(r[0]))
            for r in db.execute("SELECT value FROM versions ORDER BY revision DESC")
        ]
    state = next(s for s in states if s.get("run_id") == draft["exclusionRun"])
    receipts = state["receipts"]
    outputs = lines(root / "app/responses.jsonl")
    matched = sum(
        sha(
            json.dumps(
                json.loads(row["content"]),
                sort_keys=True,
                ensure_ascii=False,
                allow_nan=False,
                separators=(",", ":"),
            ).encode()
        )
        == receipt["output_hash"]
        for row, receipt in zip(outputs, receipts)
    )
    receipt_chain_ok = (
        matched == len(receipts) == len(outputs) == 6
        and [r["id"] for r in receipts] == [r["id"] for r in draft["receipts"]]
        and all(
            r["gateway"] == "LiteLLM"
            and r["provider"] == "Ollama"
            and r["private"]
            and r["live"]
            and r["status"] == "complete"
            and r["route"] == "local"
            and r["endpoint"] == "loopback"
            and r["model"].split("/")[-1] == "qwen2.5:1.5b"
            and r["cost"] == 0
            for r in receipts
        )
    )
    with sqlite3.connect(
        (root / "app/cost.sqlite3").resolve().as_uri() + "?mode=ro&immutable=1", uri=True
    ) as db:
        charge_count = db.execute("SELECT COUNT(*) FROM charges").fetchone()[0]
    safe_logs = [
        "browser.jsonl",
        "chrome.jsonl",
        "python.jsonl",
        "control.jsonl",
        "sockets.jsonl",
        "report.json",
        "review.json",
    ]
    raw = (
        [(root / p).read_bytes() for p in safe_logs]
        + [(trial / k).read_bytes() for k in ["kernel.jsonl", "observer.json"]]
        + [json.dumps(receipts).encode()]
    )
    markers = [
        b"construct: rainfall.",
        b"construct: session retrieval.",
        b"openai_api_key",
        b"bearer ",
        b"sk-proj-",
    ]
    suspicious = any(k in file.lower() for file in raw for k in markers)
    if not receipt_chain_ok or charge_count or suspicious or not report["rehearsal_completed"]:
        gaps.append("Application validation or redaction issue")
    return {
        "trial": trial.name,
        "run_folder": root.name,
        "build": header["build"],
        "observer_start": header["start"],
        "app_start": report["started"],
        "app_stop": report["finished"],
        "observer_stop": header["stop"],
        "intake_run": data["run_id"],
        "draft_run": draft["draftRun"],
        "exclusion_run": draft["exclusionRun"],
        "retrieval": data["retrieval"],
        "unsupported_search_abstained": data["abstained"],
        "registry": data["registry"],
        "cloud_refused": data["cloudRefused"],
        "trace_refused": data["traceRefused"],
        "reassigned": data["reassigned"],
        "extraction_opened": data["extractionOpened"],
        "metric_found": data["metricFound"],
        "draft": {
            k: draft.get(k)
            for k in [
                "simulatedReviews",
                "adjudication",
                "warningCount",
                "warningAcknowledgementEnforced",
                "liveDraft",
                "citationOpened",
                "contextOpened",
                "exclusionVerified",
            ]
        },
        "local_receipt_chain_ok": receipt_chain_ok,
        "output_hashes_matched": matched,
        "private_receipts": len(receipts),
        "local_charge_records": charge_count,
        "known_sensitive_markers_found_in_redacted_logs_or_receipts": suspicious,
        "page_requests": data["requests"],
        "page_requests_external": data["external"],
        "browser_control_blocked": data["controlBlocked"]
        and any(e["control"] and e["blocked"] for e in browser),
        "chrome_local_tcp_attempts": tcp,
        "chrome_local_url_jobs": sum(
            e["local"] and e["type"] == "URL_REQUEST_START_JOB" for e in chrome
        ),
        "chrome_external_url_jobs": sum(
            not e["local"] and e["type"] == "URL_REQUEST_START_JOB" for e in chrome
        ),
        "chrome_denied_ipv6_probes": sum(
            e.get("ipv6_probe", False) and e["error"] == -10 for e in chrome
        ),
        "python_external_attempts": report["python_external_attempts"],
        "python_model_connections": report["python_model_connects"],
        "socket_observations": len(sockets),
        "socket_observations_nonlocal": sum(r["dest"] == "external" for r in sockets),
        "paired_loopback_connections": report["paired_loopback_connections"],
        "max_socket_sample_gap_s_including_edges": max(
            (b - a).total_seconds() for a, b in itertools.pairwise(ticks)
        ),
        "os_observer_control_events": controls,
        "os_observer_resolver_denials": sum(
            r.get("occurrences", 1)
            for r in native
            if r.get("kind") == "resolver" and r.get("result") == "deny"
        ),
        "os_observer_discrepancies": gaps,
        "os_observer_direct_ip_counts": dict(
            Counter(
                f"{r['role']}_{r['result']}"
                for r in native
                if r.get("kind") == "ip"
                for _ in range(r["occurrences"])
            )
        ),
        "controlled_workflow_completed": report["rehearsal_completed"] and header["exit"] == 0,
        "independent_zero_egress_verified": False,
        "scope": "This correlation cannot account for all OS services or unreported traffic. Retain independent verification as blocked.",
    }


if __name__ == "__main__":
    result = review(Path(sys.argv[1]))
    print(json.dumps(result, indent=2))
    sys.exit(bool(result["os_observer_discrepancies"]))
