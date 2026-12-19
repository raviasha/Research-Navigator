"""M6 · R04–R09. Typed immutable proposal, bounded Node tool and replay validation."""

import hashlib
import json
import re
import shutil
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .ranking import text

ROOT = Path(__file__).resolve().parents[4] / "packages" / "h2"
PINS = {
    "engine.cjs": "b810473433b65107f719ec120d5eb63b635d02e3de2519a41a9e7ac51a69f3fa",
    "worker.cjs": "70bddbadeacd683640509c3b1dcebea54fc7a65c7ce3a011959e9b015ca59d62",
    "reference-run.json": "b637afaa0fb96aa9bc34309d6bf471ae827fa99e538749a6e693afb460920430",
    "data.json": "d5571242ad5f2b6f733c353c0a26a6be812515c54ea42ca7fff1c50699ab69f8",
}
PROTOCOL = {
    "protocol": "RN-BM25-1.0",
    "tool": "Node 24 · BM25 k1=1.2, b=0.75",
    "sample": "60abae43abce3a77e6ed01b614cd76d264627e7313fc9e67bbc0053d69b50ea2",
    "revision": "98d7416c24c778c2fee6e6f3006e7a073259d48f",
    "dataset": "LongMemEval-S cleaned · RN-v1 development",
    "source": "d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442",
    "question": "Does mixing in assistant replies change session Recall@5 at equal word counts?",
    "criterion": "H2 feasibility",
    "passes": 5,
    "timeout_s": 10,
    "reserve_percent": 20,
    "scope": "20 questions · 979 sessions · 27 sealed · timing scaled by 2,278 / 979",
    "files": PINS,
}


def now():
    return datetime.now(UTC).isoformat()


def identifier():
    return uuid4().hex


def digest(value):
    # Preserve the same digest across a browser's JSON round trip of integral floats.
    def normalise(v):
        if isinstance(v, float) and v.is_integer():
            return int(v)
        if isinstance(v, dict):
            return {k: normalise(val) for k, val in v.items()}
        if isinstance(v, list):
            return [normalise(val) for val in v]
        return v

    raw = json.dumps(normalise(value), sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def pinned(name):
    raw = (ROOT / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError("Tool or dataset digest changed. Restore the approved version.")
    return raw


def config(cap, budget_ms, baseline):
    if type(cap) is not int or cap not in (64, 128, 256):
        raise ValueError("Select 128, 64 or 256 words.")
    if type(budget_ms) is not int or not 1 <= budget_ms <= 60000:
        raise ValueError("Specify a budget of 1 to 60,000 milliseconds.")
    if not isinstance(baseline, str) or not re.fullmatch("[0-9a-f]{32}", baseline):
        raise ValueError("Invalid shortlist baseline.")
    return {**PROTOCOL, "cap": cap, "budget_ms": budget_ms, "baseline": baseline}


def authorise(settings, actor, parent, replication=""):
    return {
        "id": identifier(),
        "at": now(),
        "actor": actor,
        "parent": parent,
        "config": settings,
        "config_hash": digest(settings),
        "replication": replication,
    }


def _stage(stage):
    c = stage["config"]
    if (
        digest(c) != digest(config(c["cap"], c["budget_ms"], c["baseline"]))
        or digest(c) != stage["config_hash"]
    ):
        raise ValueError("Pilot configuration does not match the frozen protocol.")
    if set(stage) != {"id", "at", "actor", "parent", "config", "config_hash", "replication"}:
        raise ValueError("Unexpected authorisation fields.")
    for field in ("id", "parent"):
        if not re.fullmatch("[a-f0-9]{32}", stage[field]):
            raise ValueError("Invalid pilot or parent ID.")
    text(stage["actor"], "reviewer", 100)
    if stage["replication"] != "":
        text(stage["replication"])
    if datetime.fromisoformat(stage["at"]).tzinfo is None:
        raise ValueError("Missing authorisation time zone.")


def validate(receipt):
    """Validate both raw measurements and independently pinned retrieval fields.

    Digest agreement is integrity, never proof of execution. Imported copies stay replays.
    """
    try:
        r = dict(receipt)
        if r.pop("sha256") != digest(r) or set(r) != {
            "id",
            "authorisation",
            "at",
            "elapsed_ms",
            "result",
            "arch",
            "runtime",
            "platform",
        }:
            raise ValueError("Receipt digest or schema mismatch.")
        stage = r["authorisation"]
        _stage(stage)
        if (
            r["id"] != stage["id"]
            or datetime.fromisoformat(r["at"]) < datetime.fromisoformat(stage["at"])
            or not re.fullmatch(r"v24\.\d+\.\d+", r["runtime"])
            or not all(re.fullmatch(r"[a-z0-9_-]{2,24}", r[k]) for k in ("arch", "platform"))
            or type(r["elapsed_ms"]) not in (int, float)
            or not 0 < r["elapsed_ms"] <= 10000
        ):
            raise ValueError("Receipt identity or runtime mismatch.")
        out = dict(r["result"])
        times = out.pop("times")
        if (
            not isinstance(times, list)
            or len(times) != 5
            or not all(type(t) in (int, float) and 0 < t <= 10000 for t in times)
            or sum(times) > 10000
        ):
            raise ValueError("Expected five complete, positive timings inside the safety limit.")
        projected = [t * (2278 / 979) for t in times]
        bounds = sorted(projected)
        for key, val in (
            ("projected", projected),
            ("low", bounds[0]),
            ("median", bounds[2]),
            ("high", bounds[4]),
        ):
            if digest(out.pop(key)) != digest(val):
                raise ValueError("Projection mismatch.")
        reference = json.loads(pinned("reference-run.json"))
        oracle = next(v for v in reference["runs"] if v["cap"] == stage["config"]["cap"])
        if digest(out) != digest(
            {k: v for k, v in oracle.items() if k not in ("times", "low", "median", "high")}
        ):
            raise ValueError("Paired ranks or coverage do not match the development split.")
    except (KeyError, TypeError, IndexError, StopIteration, OverflowError, OSError) as error:
        raise ValueError("Incomplete or invalid pilot receipt.") from error


def execute(stage):
    """Run a trusted, already persisted authorisation. Only server code can call this."""
    start = time.monotonic()
    try:
        _stage(stage)
        for name in PINS:
            pinned(name)
        node = shutil.which("node")
        if not node:
            raise FileNotFoundError("Node 24 unavailable")
        process = subprocess.run(
            [
                node,
                "--permission",
                f"--allow-fs-read={ROOT}/",
                "--no-addons",
                "--no-warnings",
                str(ROOT / "worker.cjs"),
                str(stage["config"]["cap"]),
            ],
            check=False,
            env={},
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if process.returncode:
            status = "unavailable" if "Node 24 required" in process.stderr else "blocked"
            return {
                "status": status,
                "error": "Coverage or tool failed. Check Node 24 and sample integrity.",
                "exit_code": process.returncode,
            }
        raw = json.loads(process.stdout)
        receipt = dict(
            id=stage["id"],
            authorisation=stage,
            at=now(),
            elapsed_ms=(time.monotonic() - start) * 1000,
            **raw,
        )
        receipt["sha256"] = digest(receipt)
        validate(receipt)
        return {"status": "pending", "receipt": receipt}
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "error": "10 s safety stop. Repeat under controlled load."}
    except OSError:
        return {
            "status": "unavailable",
            "error": "Restore Node 24 and the verified development files.",
        }
    except (KeyError, ValueError, TypeError):
        return {
            "status": "invalid",
            "error": "Invalid protocol, sample, paired ranks or timing receipt.",
        }


def rehearsals(folder):
    """Show only validated public development measurements in the demo's read-only view."""
    rows = []
    for path in sorted(folder.glob("*-*.json")):
        if not re.fullmatch(r"(64|128|256)-[a-f0-9]{32}\.json", path.name) or path.is_symlink():
            continue
        try:
            if path.stat().st_size > 1_000_000:
                continue
            receipt = json.loads(path.read_text())
            validate(receipt)
            result = receipt["result"]
            if path.stem != str(result["cap"]) + "-" + receipt["id"]:
                continue
            rows.append(
                {
                    "id": receipt["id"],
                    "at": receipt["at"],
                    **{
                        k: result[k]
                        for k in ("cap", "A", "B", "n", "delta", "low", "high", "passes")
                    },
                }
            )
        except (OSError, TypeError, KeyError, ValueError, RecursionError):
            continue
    return sorted(rows, key=lambda r: r["at"])
