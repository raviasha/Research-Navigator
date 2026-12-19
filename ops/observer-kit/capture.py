"""M3/M8 T04,T05,T15 private rehearsal with a separate OS report stream."""

import errno
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import subprocess as sp
import sys
import tempfile
import time
import uuid
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path.cwd().resolve()
HERE = ROOT / ".local/phase1-final/offline"
now = lambda: datetime.now(UTC).isoformat()


def save(filename, data):
    filename.write_text(json.dumps(data, indent=2) + "\n")


def event_row(e, tag):
    msg = e.get("eventMessage", "")
    role = re.search(
        re.escape(tag) + r"-(before|after|api|browser|ollama|control)\b(?:-(ip|other|mach))?", msg
    )
    if not role:
        return None
    m = re.search(r"\((\d+)\) (allow|deny)(?:\(\d+\))? ([a-z-]+)(?: ([^\n]+))?", msg)
    if not m:
        return {"role": role[1], "unparsed": True}
    port = re.match(r"remote:.*:(\d+)$", m[4] or "")
    repeated = re.match(r"(\d+) duplicate reports? for Sandbox:", msg)
    kind = "ip" if port else role[2] or "non-ip"
    if "mdnsresponder" in (m[4] or "").lower():
        kind = "resolver"
    return {
        "occurrences": int(repeated[1]) if repeated else 1,
        "at": datetime.strptime(e["timestamp"], "%Y-%m-%d %H:%M:%S.%f%z")
        .astimezone(UTC)
        .isoformat(),
        "role": role[1],
        "pid": int(m[1]),
        "op": m[3],
        "result": m[2],
        "kind": kind,
        "port": int(port[1]) if port else None,
    }


def control_verified(rows, base):
    actual = Counter(
        (e["role"], e.get("port"), e.get("result"))
        for e in rows
        for _ in range(e.get("occurrences", 1))
        if e["role"] in ("before", "after")
        and e.get("op") == "network-outbound"
        and e.get("kind") == "ip"
    )
    return actual == Counter(
        (r, p, s)
        for i, r in enumerate(("before", "after"))
        for p, s in [(base + i, "allow"), (base + i + 100, "deny")]
    )


def profile(tag, role, base):
    port = {"api": "11449", "ollama": "*", "before": base, "after": base + 1}.get(role, "18149")
    marker = f"{tag}-{role}"
    return f"""(version 1)
(allow default)
(deny network-outbound (with message "{marker}-other"))
(deny network-outbound (remote ip "*:*") (with message "{marker}-ip"))
(allow network-outbound (remote tcp "localhost:{port}") (with report) (with message "{marker}-ip"))
(deny mach-lookup (global-name "com.apple.networkd") (global-name "com.apple.mDNSResponder")
 (global-name "com.apple.dnssd.service") (global-name "com.apple.nsurlsessiond") (with message "{marker}-mach"))
"""


def control(path, env, port):
    proc = sp.run(
        [
            "/usr/bin/sandbox-exec",
            "-f",
            str(path),
            sys.executable,
            "-B",
            "-c",
            f"""import socket
for host,port in [('127.0.0.1',{port}),('192.0.2.1',{port + 100})]:
    with socket.socket() as s:
        s.settimeout(.4)
        print(s.connect_ex((host,port)))
""",
        ],
        text=True,
        capture_output=True,
        env=env,
        check=True,
    )
    local, external = map(int, proc.stdout.split())
    if external != errno.EPERM or local != errno.ECONNREFUSED:
        raise RuntimeError("Restricted TEST-NET control or closed loopback control failed")
    return {"at": now(), "localhost_errno": local, "TEST_NET_1_errno": external}


def run():
    os.umask(0o077)
    if (
        os.geteuid() == 0
        or sys.platform != "darwin"
        or not (ROOT / "ops/isolation-check.py").is_file()
    ):
        raise RuntimeError("Use a non-root account from the macOS project root")
    if not (ROOT / "apps/web/dist/index.html").is_file():
        raise RuntimeError("Missing built client")
    if not (ROOT / ".local/ollama/ollama").is_file():
        raise RuntimeError("Missing preloaded local runtime")
    if not __debug__:
        raise RuntimeError("Do not disable validation with -O")
    HERE.mkdir(parents=True, exist_ok=True)
    tag = "RN" + uuid.uuid4().hex
    out = Path(tempfile.mkdtemp(dir=HERE, prefix="trial-"))
    print(out.name, flush=True)
    work = out / "workspace"
    for rel in ("ops", ".local/ollama-home", "apps/web"):
        (work / rel).mkdir(parents=True)
    for rel in ("services", "fixtures", "apps/web/dist", "node_modules", ".local/ollama"):
        (work / rel).symlink_to(ROOT / rel)
    sp.run(["cp", "-cR", str(ROOT / ".local/weights"), str(work / ".local/weights")], check=True)
    base = 50000 + secrets.randbelow(14000)
    for role in ("api", "ollama", "browser", "control", "before", "after"):
        (work / f"{role}.sb").write_text(profile(tag, role, base))
    source = (ROOT / "ops/isolation-check.py").read_text()
    first = source.index("PROFILE = ")
    last = source.index("APP, MODEL =", first)
    patch = """def boundary(name):
    return ["/usr/bin/sandbox-exec", "-f", str(ROOT/(name+".sb"))]
PROFILE = {name:(ROOT/(name+".sb")).read_text() for name in ('control','api','ollama','browser')}
"""
    patched = (
        (source[:first] + patch + source[last:])
        .replace("BOUNDARY + python", 'boundary("control") + python')
        .replace("BOUNDARY + cmd", "boundary(name) + cmd")
    )
    if (
        "BOUNDARY" in patched
        or patched.count('boundary("control") + python') != 1
        or patched.count("boundary(name) + cmd") != 1
    ):
        raise RuntimeError("Unexpected harness version")
    (work / "ops/isolation-check.py").write_text(patched)
    shutil.copyfile(ROOT / "ops/isolation-check.mjs", work / "ops/isolation-check.mjs")
    env = {
        "HOME": str(work),
        "PATH": os.environ["PATH"],
        "RN_OFFLINE": "1",
        "RN_ENABLE_OPENAI": "0",
        "PYTHON_DOTENV_DISABLED": "1",
    }
    files = [
        "ops/isolation-check.mjs",
        "ops/isolation-check.py",
        "apps/web/dist/index.html",
        ".local/weights/manifests/registry.ollama.ai/library/qwen2.5/1.5b",
    ]
    header = {
        "start": now(),
        "control_base": base,
        "build": (
            sp.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
            if (ROOT / ".git").exists()
            else "extracted source"
        ),
        "hashes": {k: hashlib.sha256((ROOT / k).read_bytes()).hexdigest() for k in files},
        "node": sp.check_output(["node", "--version"], env=env, text=True).strip(),
        "python": sys.version.split()[0],
    }
    save(out / "observer.json", header)
    with (
        (out / "native-private.ndjson").open("w") as f,
        (out / "observer-private.log").open("w") as err,
    ):
        observer = sp.Popen(
            [
                "/usr/bin/log",
                "stream",
                "--style",
                "ndjson",
                "--predicate",
                f'eventMessage CONTAINS "{tag}"',
            ],
            stdout=f,
            stderr=err,
            env=env,
        )
        try:
            time.sleep(2)
            if observer.poll() is not None:
                raise RuntimeError("OS report stream did not start")
            header["before"] = control(work / "before.sb", env, base)
            time.sleep(0.3)
            with (out / "harness-private.log").open("w") as log:
                trial = sp.run(
                    [sys.executable, "-B", "ops/isolation-check.py", "--draft"],
                    check=False,
                    cwd=work,
                    env=env,
                    stdout=log,
                    stderr=sp.STDOUT,
                )
            header.update(exit=trial.returncode, after=control(work / "after.sb", env, base + 1))
            time.sleep(2)
            header["stayed_running"] = observer.poll() is None
        finally:
            observer.send_signal(signal.SIGINT)
            try:
                observer.wait(timeout=4)
            except sp.TimeoutExpired:
                observer.terminate()
                observer.wait(timeout=3)
    rows = []
    header.update(stop=now(), suspected_drops=0, malformed=0)
    for line in (out / "native-private.ndjson").read_text().splitlines():
        if not line.startswith("{"):
            if "dropped" in line.lower():
                header["suspected_drops"] += 1
            continue
        e = json.loads(line)
        if "loss" in e.get("eventType", "").lower():
            header["suspected_drops"] += 1
        row = event_row(e, tag)
        if row is not None:
            header["malformed"] += int("unparsed" in row)
            rows.append(row)
    header["controls_verified"] = control_verified(rows, base)
    header["summary"] = dict(
        Counter(
            f"{r['role']}/{r.get('op')}/{r.get('kind')}/{r.get('result')}/{r.get('port')}"
            for r in rows
            for _ in range(r.get("occurrences", 1))
        )
    )
    (out / "kernel.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    save(out / "observer.json", header)
    print(json.dumps(header, indent=2))
    if header["exit"] == 0:
        result = sp.run(
            [sys.executable, "-B", str(Path(__file__).with_name("review.py")), str(out)],
            stdout=sp.PIPE,
            check=False,
            env=env,
        )
        if result.stdout:
            (out / "summary.json").write_bytes(result.stdout)
        if result.returncode:
            raise SystemExit(
                "Observer validation incomplete. Check local summary and retained reports."
            )
    if (
        header["exit"]
        or header["malformed"]
        or header["suspected_drops"]
        or not header["controls_verified"]
        or not header["stayed_running"]
    ):
        sys.exit(1)


if __name__ == "__main__":
    run()
