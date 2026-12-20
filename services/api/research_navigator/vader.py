"""V09 · T22. Fixed, isolated VADER reproduction and human adjudication."""

import hashlib
import json
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from .models.gateway import digest
from .workflow import project
from .workflow.graph import check
from .workflow.store import now

SOURCE = project.ROOT / ".local/vader"
KIT = project.ROOT / "packages/vader"
COMMIT = "44fc044cd877310ee8278a0eadf34bcd50d41d06"
ARCHIVE = "additional_resources/hutto_ICWSM_2014.tar.gz"
SHA = "d5bb07d87474b3eb8d30b4deccbc23f19d742a6c5718fbacc65485b70b95c5fa"
PROFILE = "(version 1)(allow default)(deny network*)(deny file-write*)(deny process-fork)"


def stage(root):
    def copy(name, expected):
        source = SOURCE / name
        if source.stat().st_size > 16_000_000:
            raise ValueError("Oversized source")
        data = source.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("Source mismatch")
        target = root / "upstream" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return target

    hashes = json.loads((KIT / "expected-versions.json").read_text())
    with tarfile.open(copy(ARCHIVE, SHA)) as archive:
        (root / "assets").mkdir()
        for name, h in hashes.items():
            if name.startswith("assets/"):
                member = archive.extractfile("hutto_ICWSM_2014/" + Path(name).name)
                (root / name).write_bytes(member.read())
            elif name.startswith("upstream/"):
                copy(name.removeprefix("upstream/"), h)
    (root / "upstream/vaderSentiment/__init__.py").touch()
    code = (root / "assets/vaderSentiment.py").read_text().split("if __name__ ==")[0]
    code = (
        code.replace("reload(sys)", "")
        .replace("lambda (w, m): (w, float(m))", "lambda pair: (pair[0], float(pair[1]))")
        .replace("open(f)", 'open(f, encoding="latin-1")')
    )
    (root / "legacy.py").write_text(code)
    if any(
        hashlib.sha256((root / name).read_bytes()).hexdigest() != h for name, h in hashes.items()
    ):
        raise ValueError("Pinned inputs required")


def execute():
    with TemporaryDirectory() as tmp:
        stage(Path(tmp))
        job = subprocess.run(
            [
                "/usr/bin/sandbox-exec",
                "-p",
                PROFILE,
                sys.executable,
                "-I",
                "-B",
                str(KIT / "extend.py"),
            ],
            cwd=tmp,
            env={"HOME": "/var/empty", "PATH": "/usr/bin:/bin"},
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
        return json.loads(job.stdout)


def apply(s, actor, p):
    project.reviewer(actor)
    check("gateC" not in s["approvals"], "Select an unsigned project.")
    check(
        not s.get("running")
        and not (s.get("manuscript") or {}).get("running")
        and not s["decisions"].get("running")
        and (s.get("benchmark") or {}).get("status") != "running",
        "Wait for active work.",
    )
    runs = s.setdefault("vader_runs", [])
    op = p.get("op")
    if op == "run":
        check(
            set(p) == {"op", "consent"} and p["consent"] is True, "Authorise this fixed run first."
        )
        row = {
            "id": uuid4().hex,
            "project": s["id"],
            "actor": actor,
            "at": now(),
            "protocol": "VADER-2",
            "commit": COMMIT,
            "archive_sha256": SHA,
            "status": "failed",
            "reviews": {},
            "warnings": [],
        }
        runs.append(row)
        try:
            result = execute()
        except (OSError, ValueError, subprocess.SubprocessError, tarfile.TarError):
            row["failure"] = "No finding. Check pinned files, macOS sandbox and 30-second limit."
        else:
            warnings = []
            if any(test["opposite"] for test in result["stress"].values()):
                warnings.append("polarity")
            before, after = result["astra_pair"]["archive"]
            if before == after:
                warnings.append("negation")
            warnings += [
                f"{key}-{i}"
                for key, v in result["table"].items()
                for i, match in enumerate(v["matches"])
                if not match
            ]
            if result["integrity"]:
                warnings.append("ratings")
            row.update(
                status="pending", result=result, result_sha256=digest(result), warnings=warnings
            )
        row["finished"] = now()
        return
    row = next((r for r in runs if r["id"] == p.get("id")), None)
    check(row and row["status"] in ("pending", "admitted"), "Choose a reviewable receipt.")
    decision = {
        "actor": actor,
        "at": now(),
        "reason": project.text(p.get("reason"), "Review reason", 600),
    }
    if op in ("admit", "withhold"):
        check(
            row["status"] == "pending" and set(p) == {"op", "id", "reason"},
            "Receipt already decided or invalid.",
        )
        row.update(status="admitted" if op == "admit" else "withheld", decision=decision)
        return
    check(
        op == "review"
        and row["status"] == "admitted"
        and set(p) == {"op", "id", "reason", "warning", "verdict", "confirm"},
        "Admit the receipt first and select a warning.",
    )
    key = p["warning"]
    check(key in row["warnings"] and key not in row["reviews"], "Select an unresolved warning.")
    verdict = p["verdict"]
    check(
        verdict in ("explained", "inconclusive", "error") and p["confirm"] is True,
        "Confirm your classification.",
    )
    scope = (
        "model behavior"
        if key in ("polarity", "negation")
        else ("data consistency" if key == "ratings" else "Table 4 reproduction")
    )
    row["reviews"][key] = dict(**decision, verdict=verdict, scope=scope)
