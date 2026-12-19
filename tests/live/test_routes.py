"""T05 local observation. OS-level isolation still requires a separate host capture."""

import json
import os
import subprocess
import sys

import pytest


@pytest.mark.skipif(os.getenv("RN_LIVE_LOCAL") != "1", reason="Requires preloaded local Ollama")
def test_disconnected_python_path(tmp_path):
    target = tmp_path / "observed.json"
    task = subprocess.run(
        [sys.executable, "ops/offline_check.py", str(target)],
        timeout=160,
        check=False,
        capture_output=True,
        text=True,
    )
    assert target.exists(), task.stderr[-500:]
    result = json.loads(target.read_text())
    assert result["control_blocked"] and result["control"]
    assert result["external_attempts"] == 0
    assert any(
        e["host"] == "127.0.0.1" and e["port"] == 11439 and e["event"] == "socket.connect"
        for e in result["events"]
    )
    assert result["registry"] == "skipped" and result["cloud"] == "blocked"
    assert result["retrieved"] and result["excluded"] and result["abstained"]
    assert result["metric_valid"] and result["local"]["status"] == "complete"
    assert result["local"]["live"] and result["local"]["model"]
    assert "The study used" not in str(result)
    assert task.returncode == 0
