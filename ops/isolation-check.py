"""M8 / T04–T05. Disposable macOS loopback rehearsal. See offline.md."""

import errno
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
PROFILE = """(version 1)
(allow default)
(deny network-outbound (remote ip "*:*"))
(allow network-outbound (remote ip "localhost:*"))
"""
BOUNDARY = ["/usr/bin/sandbox-exec", "-p", PROFILE]
APP, MODEL = 18149, 11449
LOCAL = "127.0.0.1"


def now():
    return datetime.now(UTC).isoformat()


def record(path, **event):
    with path.open("a") as f:
        print(json.dumps(dict(at=now(), **event)), file=f)


def chrome_observations(log):
    """Extract only URL jobs and transport attempts. No headers, hosts or paths leave the store."""
    types = {code: name for name, code in log["constants"]["logEventTypes"].items()}
    offset = int(log["constants"]["timeTickOffset"])
    pending = {}
    rows = []
    for event in log["events"]:
        name = types[event["type"]]
        if name not in {"TCP_CONNECT_ATTEMPT", "UDP_CONNECT", "URL_REQUEST_START_JOB"}:
            continue
        key = (name, event["source"]["id"])
        params = event.get("params", {})
        if event["phase"] == 2:
            if key in pending:
                pending.pop(key)["error"] = params.get("net_error", 0)
            continue
        if event["phase"] != 1:
            continue
        if name == "URL_REQUEST_START_JOB":
            url = urlsplit(params.get("url", ""))
            local = url.scheme == "http" and url.hostname == LOCAL and url.port == APP
        else:
            local = params.get("address") == f"{LOCAL}:{APP}"
        timestamp = datetime.fromtimestamp((offset + int(event["time"])) / 1000, UTC)
        row = {"at": timestamp.isoformat(), "type": name, "local": local, "error": None}
        if name == "UDP_CONNECT" and params.get("address") == "[2001:4860:4860::8888]:443":
            row["ipv6_probe"] = True
        rows.append(row)
        pending[key] = row
    return rows


def validate_chrome(native):
    """Only a denied Chrome IPv6 probe may accompany the local workflow rehearsal."""
    if not any(
        e["type"] == "TCP_CONNECT_ATTEMPT" and e["local"] and e["error"] == 0 for e in native
    ):
        raise RuntimeError("Missing native browser connection evidence")
    for event in native:
        if not event["local"] and not (event.get("ipv6_probe") and event["error"] == -10):
            raise RuntimeError("Detected unexpected browser activity. Inspect chrome.jsonl")


def guard(target):
    def audit(event, args):
        if event in ("socket.connect", "socket.sendto", "socket.sendmsg", "socket.bind"):
            address = args[1]
            if not isinstance(address, tuple):
                return
            host, port = address[:2]
        elif event == "socket.getaddrinfo":
            host, port = args[:2]
        elif event in ("socket.gethostbyname", "socket.gethostbyaddr"):
            host, port = args[0], None
        else:
            return
        local = host in ("localhost", LOCAL, "::1")
        record(target, event=event, dest=host if local else "external", port=port, denied=not local)
        if not local:
            raise PermissionError("Nonlocal socket operation refused")

    sys.addaudithook(audit)


def serve():
    guard(Path(os.environ["RN_HOME"]).parent / "python.jsonl")
    sys.path.insert(0, str(ROOT / "services/api"))
    import uvicorn
    from research_navigator.models import gateway

    gateway.LOCAL_URL = f"http://{LOCAL}:{MODEL}"
    from research_navigator.main import app

    if not app.state.service.offline or os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("Expected isolated offline configuration")
    # Keep only the returned text for these controlled inputs in the private throwaway store.
    # Capture it before schema validation, so rejected outputs remain inspectable.
    local = app.state.service.gateway
    complete = local._complete

    def capture(**options):
        response = complete(**options)
        record(
            Path(os.environ["RN_HOME"]) / "responses.jsonl",
            content=response.choices[0].message.content,
        )
        return response

    local._complete = capture
    uvicorn.run(app, host=LOCAL, port=APP, access_log=False)


def descendants(pid):
    parents = [str(pid)]
    while parents:
        result = subprocess.run(
            ["pgrep", "-P", ",".join(parents)], check=False, capture_output=True, text=True
        )
        if result.returncode not in (0, 1):
            raise RuntimeError("Unable to enumerate child processes")
        parents = result.stdout.split()
        yield from parents


def socket_coverage(events):
    """Require at least one matched connection for each expected process pair."""
    sockets = set()
    runner_ports = set()
    for event in events:
        parts = event["dest"].split("->")
        if len(parts) > 2 or not all(re.fullmatch(r"127\.0\.0\.1:\d+", end) for end in parts):
            raise RuntimeError("Unexpected socket address")
        role = event["role"]
        local = int(parts[0].split(":")[1])
        if len(parts) == 1:
            if role == "runner":
                runner_ports.add(local)
            elif (role, local) not in {("api", APP), ("ollama", MODEL)}:
                raise RuntimeError("Unexpected listener")
            continue
        remote = int(parts[1].split(":")[1])
        sockets.add((role, local, remote))

    pairs = {"browser_api": set(), "api_ollama": set(), "ollama_runner": set()}
    for role, local, remote in sockets:
        if role == "browser" and remote == APP:
            server = "api"
        elif role == "api" and remote == MODEL:
            server = "ollama"
        elif role == "ollama" and remote in runner_ports:
            server = "runner"
        elif (role, local) in {("api", APP), ("ollama", MODEL)} or (
            role == "runner" and local in runner_ports
        ):
            continue
        else:
            raise RuntimeError("Unexpected socket destination")
        if (server, remote, local) in sockets:
            pairs[role + "_" + server].add((local, remote))
    if not all(pairs.values()):
        raise RuntimeError("Incomplete process socket coverage")
    return {name: len(values) for name, values in pairs.items()}


def sample_sockets(children, folder):
    """Snapshot child process trees, including Chrome helpers and the Ollama runner."""
    roles = {}
    for name, child in children.items():
        if child.poll() is not None:
            continue
        roles[str(child.pid)] = name
        for pid in descendants(child.pid):
            roles[pid] = "runner" if name == "ollama" else name
    if not roles:
        return
    result = subprocess.run(
        ["lsof", "-nP", "-a", "-p", ",".join(roles), "-i", "-FpPn"],
        check=False,
        capture_output=True,
        text=True,
        timeout=3,
    )
    if result.returncode not in (0, 1):
        raise RuntimeError("Socket sampling failed")
    for row in result.stdout.splitlines():
        if row.startswith("p"):
            pid = int(row[1:])
        if row.startswith("n"):
            dest = row[1:]
            local = all(end.startswith(("127.0.0.1:", "[::1]:")) for end in dest.split("->"))
            record(
                folder / "sockets.jsonl",
                pid=pid,
                role=roles[str(pid)],
                dest=dest if local else "external",
            )
            if not local:
                raise RuntimeError("Unexpected socket")


def wait_port(process, port, children, folder):
    for _ in range(150):
        if process.poll() is not None:
            raise RuntimeError(f"Startup failed on port {port}")
        sample_sockets(children, folder)
        try:
            socket.create_connection((LOCAL, port), timeout=0.2).close()
            return
        except OSError:
            time.sleep(0.1)
    raise TimeoutError(f"No local listener on port {port}")


def run(folder, report, children):
    node = shutil.which("node")
    if not node or not (ROOT / "apps/web/dist/index.html").is_file():
        raise RuntimeError("Build the client and add Node to PATH")
    for port in (APP, MODEL):
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((LOCAL, port))
    env = {
        "HOME": str(folder),
        "PATH": os.environ["PATH"],
        "RN_HOME": str(folder / "app"),
        "RN_OFFLINE": "1",
        "RN_ENABLE_OPENAI": "0",
        "PYTHON_DOTENV_DISABLED": "1",
        "OLLAMA_HOST": f"{LOCAL}:{MODEL}",
        "OLLAMA_MODELS": str(ROOT / ".local/weights"),
        "OLLAMA_NO_CLOUD": "1",
        "NO_PROXY": "127.0.0.1,localhost,::1",
    }
    python = [sys.executable, "-B", str(Path(__file__).resolve())]
    control = subprocess.check_output(BOUNDARY + python + ["--control"], env=env)
    report["control"] = json.loads(control)
    if report["control"]["errno"] != errno.EPERM or not report["control"]["guard_blocked"]:
        raise RuntimeError("OS restriction unverified")
    client = [node, "ops/isolation-check.mjs", str(folder), str(APP)]
    if sys.argv[1:] == ["--draft"]:
        client.append("--draft")
    elif sys.argv[1:]:
        raise ValueError("Usage: python ops/isolation-check.py [--draft]")
    for name, cmd, port in (
        ("ollama", [str(ROOT / ".local/ollama/ollama"), "serve"], MODEL),
        ("api", python + ["--serve"], APP),
        ("browser", client, None),
    ):
        settings = env.copy()
        if name == "ollama":
            settings["HOME"] = str(ROOT / ".local/ollama-home")
        process = subprocess.Popen(
            BOUNDARY + cmd,
            env=settings,
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL if port else None,
            start_new_session=True,
        )
        children[name] = process
        report["processes"][name] = {"pid": process.pid, "started": now()}
        if port:
            wait_port(process, port, children, folder)
    deadline = time.monotonic() + 150
    # Capture socket destinations only, no request data.
    while process.poll() is None:
        if time.monotonic() > deadline:
            raise TimeoutError("Browser check timed out")
        sample_sockets(children, folder)
        time.sleep(0.1)
    sample_sockets(children, folder)
    events = [json.loads(v) for v in (folder / "python.jsonl").read_text().splitlines()]
    report["python_external_attempts"] = sum(e["denied"] for e in events)
    report["python_model_connects"] = sum(
        e["event"] == "socket.connect" and e["port"] == MODEL for e in events
    )
    sockets = [json.loads(v) for v in (folder / "sockets.jsonl").read_text().splitlines()]
    report["socket_observations"] = len(sockets)
    report["paired_loopback_connections"] = socket_coverage(sockets)
    native = chrome_observations(json.loads((folder / "app/chrome-netlog.json").read_text()))
    with (folder / "chrome.jsonl").open("w") as output:
        for row in native:
            print(json.dumps(row), file=output)
    report["chrome_native_events"] = len(native)
    report["chrome_other_destinations"] = [row for row in native if not row["local"]]
    report["chrome_external_attempts"] = len(report["chrome_other_destinations"])
    validate_chrome(native)
    if process.returncode:
        raise RuntimeError("Browser checks failed")
    if report["python_external_attempts"] or not report["python_model_connects"] or not sockets:
        raise RuntimeError("Invalid traffic observations")
    report["rehearsal_completed"] = True


def main():
    os.umask(0o077)
    folder = ROOT / ".local" / ("isolation-" + uuid4().hex)
    folder.mkdir(parents=True)
    print(folder, flush=True)
    report = {
        "started": now(),
        "profile": PROFILE,
        "processes": {},
        "rehearsal_completed": False,
        "independent_zero_egress_verified": False,
    }
    children = {}
    try:
        run(folder, report, children)
    finally:
        for child in reversed(list(children.values())):
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
        report["finished"] = now()
        (folder / "report.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] == ["--control"]:
        with socket.socket() as s:
            s.settimeout(0.5)
            destination = ("192.0.2.1", 443)
            result = {"at": now(), "dest": "192.0.2.1:443", "errno": s.connect_ex(destination)}
        guard(Path(os.environ["RN_HOME"]).parent / "control.jsonl")
        result["guard_blocked"] = False
        with socket.socket() as s:
            s.settimeout(0.5)
            try:
                s.connect(destination)
            except PermissionError as error:
                result["guard_blocked"] = str(error) == "Nonlocal socket operation refused"
        print(json.dumps(result))
    elif sys.argv[1:] == ["--serve"]:
        serve()
    else:
        main()
