"""T05 Python-only observation. Run in a dedicated interpreter with a preloaded Ollama.

    uv run python ops/offline_check.py

No host settings change. The hook covers audited Python socket operations only.
Ollama, native libraries, the browser, and other processes need host-level measurement.
"""

import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def time_utc():
    return datetime.now(UTC).isoformat()


def observe(result):
    events = result["control"]

    def guard(event, args):
        if event == "socket.getaddrinfo":
            host, port = args[:2]
        elif event in ("socket.gethostbyname", "socket.gethostbyaddr"):
            host, port = args[0], None
        elif event in ("socket.connect", "socket.sendto", "socket.sendmsg"):
            address = args[1]
            if not isinstance(address, tuple):
                return
            host, port = address[:2]
        else:
            return
        local = host in ("127.0.0.1", "localhost", "::1")
        events.append(
            {
                "at": time_utc(),
                "event": event,
                "host": str(host),
                "port": port,
                "blocked": not local,
            }
        )
        if not local:
            raise PermissionError("Non-loopback destination blocked by observation guard")

    sys.addaudithook(guard)
    try:
        # Emit a negative control directly into CPython. There is no real external connection.
        sys.audit("socket.connect", None, ("192.0.2.1", 443))
    except PermissionError:
        result["control_blocked"] = True
    if not result["control_blocked"]:
        raise RuntimeError("Observation guard did not block the control")
    events = result["events"]


def check(result):
    os.environ.update(RN_OFFLINE="1", RN_ENABLE_OPENAI="0", NO_PROXY="127.0.0.1,localhost,::1")
    os.environ.pop("OPENAI_API_KEY", None)
    sys.path.insert(0, str(ROOT / "services/api"))
    from research_navigator import evidence
    from research_navigator.models.gateway import Gateway

    gateway = Gateway(ROOT / ".local")
    source = evidence.ingest(
        "local.txt",
        b"The study used Recall@5 for session retrieval.",
        {"private": True, "doi": "10.18653/v1/2026.acl-long.1232"},
    )
    other = evidence.ingest("other.txt", b"A second local study.", {"private": True})
    result["registry"] = evidence.verify(source, True)["status"]
    query = "session retrieval"
    hits = evidence.search([source, other], query)
    result["retrieved"] = len(hits) == 1 and hits[0]["id"] == source["passages"][0]["id"]
    result["excluded"] = not evidence.search([{**source, "excluded": True}, other], query)
    result["abstained"] = not evidence.search([source, other], "unrelated astronomy")
    receipts = result["receipts"]
    try:
        gateway.ask("frontier", "route control", "Return JSON.", {}, True, receipts)
    except ValueError:
        result["cloud"] = receipts[-1]["status"]
    extracted = gateway.ask(
        "local",
        "evidence extraction",
        "Return one JSON object with field metric equal to the metric in the passage.",
        {"passage": hits[0]["text"]},
        True,
        receipts,
    )
    result["local"] = receipts[-1]
    result["metric_valid"] = str(extracted.get("metric", "")).casefold().strip() == "recall@5"


def main(path):
    result = {
        "run_id": uuid4().hex,
        "started": time_utc(),
        "scope": "CPython audit events only",
        "control_type": "synthetic blocked socket.connect event",
        "control": [],
        "control_blocked": False,
        "events": [],
        "receipts": [],
    }
    try:
        observe(result)
        check(result)
    except (
        ValueError,
        RuntimeError,
        OSError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
    ) as exc:
        result["error"] = type(exc).__name__
    result["finished"] = time_utc()
    result["external_attempts"] = sum(e["blocked"] for e in result["events"])
    passed = (
        not result.get("error")
        and result["control_blocked"]
        and not result["external_attempts"]
        and result.get("cloud") == "blocked"
        and result.get("registry") == "skipped"
        and all(result.get(k) for k in ("retrieved", "excluded", "abstained", "metric_valid"))
        and any(
            e["event"] == "socket.connect" and e["host"] == "127.0.0.1" and e["port"] == 11439
            for e in result["events"]
        )
    )
    result["observation_passed"] = passed
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(result, indent=2))
    print(f"Python socket observation {'passed' if passed else 'failed'} · {path}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(
        main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".local/offline-evidence.json")
    )
