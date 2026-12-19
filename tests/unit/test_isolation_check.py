"""M8 · T04/T05. Synthetic socket samples exercise the evidence checks only."""

import runpy

import pytest


def capture():
    pairs = [
        ("browser", 101, "api", 18149),
        ("api", 102, "ollama", 11449),
        ("ollama", 103, "runner", 104),
    ]
    return [{"role": "runner", "dest": "127.0.0.1:104"}] + [
        {"role": role, "dest": f"127.0.0.1:{local}->127.0.0.1:{remote}"}
        for client, src, server, dst in pairs
        for role, local, remote in [(client, src, dst), (server, dst, src)]
    ]


def test_require_two_sided_loopback_coverage_for_each_process():
    check = runpy.run_path("ops/isolation-check.py")["socket_coverage"]
    events = capture()
    assert check(events) == {"browser_api": 1, "api_ollama": 1, "ollama_runner": 1}
    for missing in range(len(events)):
        with pytest.raises(RuntimeError, match="Incomplete|Unexpected"):
            check(events[:missing] + events[missing + 1 :])


@pytest.mark.parametrize("remote", ["192.0.2.1:443", "127.0.0.1.evil:81", "127.0.0.1:11439"])
def test_reject_unexpected_endpoints_even_if_expected_connections_exist(remote):
    check = runpy.run_path("ops/isolation-check.py")["socket_coverage"]
    with pytest.raises(RuntimeError, match="Unexpected"):
        check(capture() + [{"role": "api", "dest": "127.0.0.1:105->" + remote}])


@pytest.mark.parametrize("role", ["runner", "ollama"])
def test_model_side_must_not_connect_to_an_unknown_local_service(role):
    check = runpy.run_path("ops/isolation-check.py")["socket_coverage"]
    with pytest.raises(RuntimeError, match="Unexpected"):
        check(capture() + [{"role": role, "dest": "127.0.0.1:105->127.0.0.1:11439"}])


def chrome_log():
    return {
        "constants": {
            "logEventTypes": {
                "UDP_CONNECT": 1,
                "URL_REQUEST_START_JOB": 2,
                "TCP_CONNECT_ATTEMPT": 3,
            },
            "timeTickOffset": "1700000000000",
        },
        "events": [
            {
                "type": 1,
                "phase": 1,
                "time": "13",
                "source": {"id": 7},
                "params": {"address": "[2001:db8::1]:443"},
            },
            {
                "type": 1,
                "phase": 2,
                "time": "14",
                "source": {"id": 7},
                "params": {"net_error": -10},
            },
            {
                "type": 2,
                "phase": 1,
                "time": "16",
                "source": {"id": 8},
                "params": {"url": "https://example.org/private"},
            },
            {
                "type": 2,
                "phase": 2,
                "time": "17",
                "source": {"id": 8},
                "params": {"net_error": -105},
            },
            {
                "type": 3,
                "phase": 1,
                "time": "19",
                "source": {"id": 9},
                "params": {"address": "127.0.0.1:18149"},
            },
            {"type": 3, "phase": 2, "time": "20", "source": {"id": 9}},
        ],
    }


def test_chrome_native_events_distinguish_local_and_blocked_without_exposing_destinations():
    parse = runpy.run_path("ops/isolation-check.py")["chrome_observations"]
    rows = parse(chrome_log())
    assert [(x["type"], x["local"], x["error"]) for x in rows] == [
        ("UDP_CONNECT", False, -10),
        ("URL_REQUEST_START_JOB", False, -105),
        ("TCP_CONNECT_ATTEMPT", True, 0),
    ]
    assert "example.org" not in str(rows) and "private" not in str(rows)
    assert rows[0]["at"] == "2023-11-14T22:13:20.013000+00:00"


def test_chrome_native_events_never_assume_missing_result_is_a_refusal():
    parse = runpy.run_path("ops/isolation-check.py")["chrome_observations"]
    log = chrome_log()
    log["events"].pop(1)
    assert parse(log)[0]["error"] is None


def test_even_a_failed_background_lookup_blocks_clean_browser_assurance():
    tools = runpy.run_path("ops/isolation-check.py")
    rows = tools["chrome_observations"](chrome_log())
    with pytest.raises(RuntimeError, match="unexpected browser activity"):
        tools["validate_chrome"](rows)
    with pytest.raises(RuntimeError):
        tools["validate_chrome"]([rows[0], rows[-1]])
    log = chrome_log()
    log["events"][0]["params"]["address"] = "[2001:4860:4860::8888]:443"
    probe = tools["chrome_observations"](log)[0]
    tools["validate_chrome"]([probe, rows[-1]])
    for error in (-105, None, 0):
        with pytest.raises(RuntimeError):
            tools["validate_chrome"]([{**probe, "error": error}, rows[-1]])
    with pytest.raises(RuntimeError, match="Missing native"):
        tools["validate_chrome"]([rows[0]])
