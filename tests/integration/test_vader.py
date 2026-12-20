"""V09 · T22. Local measurements and separate human review."""

import os

import pytest
from test_manuscript import action, login, make
from test_manuscript import api as client_fixture

api = client_fixture


def test_vader(api, monkeypatch):
    s = make(api)
    action(api, s, "vader", 403, op="run", consent=True)
    login(api, "Sam")
    action(api, s, "vader", 422, op="run", consent=False)
    from research_navigator import vader

    monkeypatch.setattr(
        vader,
        "execute",
        lambda: {
            "table": {
                "tweets": {
                    "observed": [0.881, 0.98, 0.94, 0.96],
                    "published": [0.881, 0.99, 0.94, 0.96],
                    "matches": [True, False, True, True],
                }
            },
            "integrity": 199,
            "stress": {"archive": {"opposite": 1}, "current": {"opposite": 0}},
            "astra_pair": {"archive": [0.7, 0.7]},
        },
    )
    s = action(api, s, "vader", op="run", consent=True)
    r = s["vader_runs"][0]
    assert r["warnings"] == ["polarity", "negation", "tweets-1", "ratings"] and not r["reviews"]
    decision = {
        "op": "review",
        "id": r["id"],
        "warning": "tweets-1",
        "reason": "Independent protocol evidence",
        "verdict": "error",
        "confirm": True,
    }
    action(api, s, "vader", 422, **decision)
    s = action(api, s, "vader", op="admit", id=r["id"], reason="For testing only")
    for change in [{"confirm": False}, {"reason": " "}, {"warning": "tweets-0"}, {"id": "old"}]:
        action(api, s, "vader", 422, **(decision | change))
    s = action(api, s, "vader", **(decision | {"warning": "polarity"}))
    assert s["vader_runs"][0]["reviews"]["polarity"]["scope"] == "model behavior"
    login(api, "Alex")
    action(api, s, "vader", 403, **decision)
    login(api, "Sam")
    s = action(api, s, "vader", **decision)
    assert s["vader_runs"][0]["reviews"]["tweets-1"]["actor"] == "Sam"
    action(api, s, "vader", 422, **decision)


@pytest.mark.skipif(os.getenv("RN_TEST_VADER") != "1", reason="Requires local pinned VADER")
def test_real_vader(api):
    s = make(api)
    login(api, "Sam")
    r = action(api, s, "vader", op="run", consent=True)["vader_runs"][0]
    assert r["status"] == "pending", r
    assert len(r["warnings"]) == 12
    assert r["result"]["primary"]["archive"]["pearson"] == 0.881166
    assert r["result"]["stress"]["archive"]["opposite"] == 34
    assert r["result"]["astra_pair"]["archive"] == [0.7003, 0.7003]


def test_bad_inputs_supply_no_evidence(api, monkeypatch, tmp_path):
    from research_navigator import vader

    s = make(api)
    login(api, "Sam")
    monkeypatch.setattr(vader, "SOURCE", tmp_path)
    archive = tmp_path / vader.ARCHIVE
    archive.parent.mkdir()
    archive.write_bytes(b"modified")
    action(api, s, "vader", 422, op="run", consent=True, path="alternate")
    s = action(api, s, "vader", op="run", consent=True)
    row = s["vader_runs"][0]
    assert row["status"] == "failed" and "result" not in row and not row["warnings"]
    action(api, s, "vader", 422, op="admit", id=row["id"], reason="Should fail")
