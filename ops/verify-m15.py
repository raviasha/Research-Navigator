"""Check the published receipt summary offline. No model or reviewer calls."""

import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data = json.loads((root / "submission/M15.json").read_text())
assert data == json.loads((root / "apps/web/public/m15.json").read_text())
assert len(data["cases"]) == 2
cost = 0
for case in data["cases"]:
    assert len(case["passages"]) == 4 and len(case["papers"]) == 2
    assert case["gate_b"]["approved"] is True and len(case["gate_b"]["hash"]) == 64
    assert case["gate_b"]["rules"] == 0
    calls = {r["task"]: r for r in case["calls"]}
    assert len(calls) == len(case["calls"])
    assert calls["ingest"]["route"] == "local"
    assert calls["graph"]["route"] == "specialist"
    assert calls["matrix"]["route"] == "frontier"
    for r in case["calls"]:
        assert r["status"] == "complete" and r["model"] and len(r["output_hash"]) == 64
        cost += r["cost"]
    if data["comparison_complete"]:
        assert calls["baseline"]["model"] == calls["synthesis"]["model"]
        assert {calls[k]["input_hash"] for k in ("coherence", "style", "topology")} == {
            calls["style"]["input_hash"]
        }
        assert set(case["audits"]) == {"coherence", "style", "topology"}
    for arm, draft in case["outputs"].items():
        if draft is None:
            assert not data["comparison_complete"]
            continue
        assert draft["quoted"] == draft["claims"] and draft["linked"] == draft["gaps"]
        print(case["topic"], arm, draft["claims"], "quoted claims", draft["gaps"], "linked gaps")
assert abs(cost - data["cost_usd"]) < 1e-6
assert all(a["status"] == "failed" and a["cost"] is None for a in data["failed_hosted_attempts"])
assert (
    abs(sum(a["reserved"] for a in data["failed_hosted_attempts"]) - data["unsettled_usd"]) < 1e-6
)
print(data["conclusion"])
