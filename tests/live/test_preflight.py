"""M0 and P1-05. Paid calls require opt-in on the same durable ledger as the app."""

import json
import os
from pathlib import Path
from uuid import uuid4

import pytest


def test_local_toolchain():
    import subprocess

    import z3

    assert int(subprocess.check_output(["node", "-p", "process.versions.node.split('.')[0]"])) >= 24
    solver = z3.Solver()
    x = z3.Real("delta")
    solver.add(x == 5, x <= 0)
    assert solver.check() == z3.unsat


@pytest.mark.parametrize("route", ["local", "frontier", "specialist"])
def test_actual_model(route):
    if os.getenv("RN_TEST_" + route.upper()) != "1":
        pytest.skip("Explicit live activation required")
    from research_navigator.models.gateway import Gateway

    g = Gateway(Path(".local"))
    receipts = []
    try:
        response = g.ask(
            route,
            "evidence extraction",
            "Return one JSON object with field metric equal to the metric in the passage.",
            {"passage": "The study used Recall@5 for session retrieval."},
            route == "local",
            receipts,
        )
        assert response["metric"] == "Recall@5"
        assert receipts[-1]["status"] == "complete"
    finally:
        folder = Path(".local/assurance-rerun", uuid4().hex)
        folder.mkdir(parents=True)
        path = folder / (route + "-preflight.json")
        path.write_text(json.dumps(receipts, indent=2))
        print(path)
