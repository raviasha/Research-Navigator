"""M11 T18/19. Fixed inputs double as a stale-document and permission probe."""

import json

from fastapi.testclient import TestClient
from research_navigator.main import create_app


def test_offline_review_controls(tmp_path, monkeypatch):
    monkeypatch.setenv("RN_OFFLINE", "1")
    with TestClient(create_app(tmp_path)) as c:

        def login(name):
            token = c.post("/api/session", json={"actor": name}).json()["token"]
            c.headers["Authorization"] = "Bearer " + token

        login("Alex")
        s = c.post("/api/projects", json={"name": "Comparison", "private": True}).json()
        path = "/api/projects/" + s["id"]

        def send(action, status=200, **kw):
            r = c.post(path, json={"action": action, "revision": s["revision"], "payload": kw})
            assert r.status_code == status, r.text[:180]
            return r.json()

        assert s["lab"]["publication"]["cost_usd"] == 0
        s = send(
            "manuscript_import",
            title="Study",
            text="Intervention reduces latency [1].",
            permitted=True,
        )
        payload = {
            "op": "run",
            "scope": "manuscript",
            "target": s["manuscript"]["claims"][0]["id"],
            "kind": "paired",
            "metric": "Latency",
            "minimum": 3,
            "direction": "lower",
            "margin": 1,
            "content": "unit,baseline,variant\nu,7,3\nsecretcase,2,0\nx,8,6\n",
            "confirm": True,
            "permitted": True,
            "source": "Demo",
        }
        send("pilot_lab", 403, **payload)
        login("Sam")
        t = send("pilot_lab", **payload)
        send("pilot_lab", 409, **payload)
        s = t
        row = s["pilot_runs"][0]
        assert row["status"] == "pending" and row["result"]["score"] == 100
        assert "secretcase" not in json.dumps(s)
        s = send("pilot_lab", op="withhold", id=row["id"], reason="Test only")
        send("pilot_lab", 422, op="admit", id=row["id"], reason="Changed")
        assert s["pilot_runs"][0]["status"] == "withheld"
        assert not s["approvals"] and not s["decisions"]["attempts"]
        assert c.get(path + "/export/report").status_code == 422
