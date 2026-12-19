"""M11 · P03 · T19. Protocol, supply chain and arithmetic on controls only."""

import hashlib
import json
import subprocess
import sys

import pytest
from research_navigator import reproduction as lab


def test_protocol_freezes_the_experiment_before_any_computation():
    plan = lab.protocol()
    assert plan["commit"] == "b4d82f3a2ff8ef5849fecbdfab6dccafccbc1370"
    assert plan["doi"] == "10.1145/3025453.3025912"
    assert plan["n"] == 13 * 142 and plan["groups"] == 13
    assert plan["cost_usd"] == 0 and plan["timeout_s"] == 5
    assert plan["expected"] == {
        "mean_x": 54.26,
        "mean_y": 47.83,
        "sd_x": 16.76,
        "sd_y": 26.93,
        "pearson_r": -0.06,
    }
    plan["expected"]["mean_x"] = 0
    assert lab.protocol()["expected"]["mean_x"] == 54.26


def test_pinned_assets_and_licence():
    plan = lab.protocol()
    assert hashlib.sha256(lab.WORKER.read_bytes()).hexdigest() == plan["worker_sha256"]
    assert hashlib.sha256((lab.ASSETS / "LICENSE").read_bytes()).hexdigest() == (
        "b3a9868cea00c64b04d4108e42a080a665197f6d2b134e45bd29f2ecd71857a5"
    )
    points = lab.load_points()
    assert len(points) == 13 and "dino" in points
    assert all(len(group) == 142 for group in points.values())


@pytest.mark.parametrize("component", ["DATA", "WORKER"])
def test_modified_or_missing_assets_never_reach_worker(monkeypatch, tmp_path, component):
    path = tmp_path / "wrong"
    monkeypatch.setattr(lab, component, path)
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: pytest.fail("Unexpected worker"))
    with pytest.raises(ValueError, match="Restore"):
        lab.run()
    path.write_bytes(b"altered")
    with pytest.raises(ValueError, match="Restore"):
        lab.run()


def test_three_point_control_uses_sample_standard_deviation_and_pearson():
    from research_navigator.reproduction_worker import measure

    result = measure([[1, 6], [2, 4], [3, 2]])
    assert result == pytest.approx(
        {"mean_x": 2, "mean_y": 4, "sd_x": 1, "sd_y": 2, "pearson_r": -1}
    )


def test_isolated_child_with_a_three_point_fixture(monkeypatch):
    sample = [[1, 6], [2, 4], [3, 2]]
    monkeypatch.setattr(lab, "load_points", lambda: dict.fromkeys(lab.GROUPS, sample))
    result = lab.run()
    assert result["verdict"] == "partial"
    assert result["matched"] == result["truncated_matches"] == 0
    assert result["n"] == 39
    assert {row["n"] for row in result["rows"]} == {3}
    assert 0 < result["elapsed_ms"] <= 5000


def mock_worker(monkeypatch, answer):
    def fake(args, **options):
        assert args == [sys.executable, "-I", "-B", "-S", str(lab.WORKER)]
        assert options["env"] == {} and options["timeout"] <= 5
        assert not options.get("shell")
        if isinstance(answer, Exception):
            raise answer
        return subprocess.CompletedProcess(args, 0, json.dumps(answer).encode())

    monkeypatch.setattr(subprocess, "run", fake)


def test_floor_and_truncation_stay_separate_for_negative_correlations(monkeypatch):
    control = {k: v + 0.002 for k, v in lab.protocol()["expected"].items()}
    control["pearson_r"] = -0.065
    mock_worker(monkeypatch, dict.fromkeys(lab.GROUPS, control))
    receipt = lab.run()
    assert receipt["verdict"] == "partial"
    assert receipt["comparisons"] == receipt["equal_to_seed"] == receipt["truncated_matches"] == 65
    assert receipt["matched"] == 52
    assert receipt["rows"][0]["floor"]["pearson_r"] == -0.07
    assert receipt["rows"][0]["truncated"]["pearson_r"] == -0.06
    assert "score" not in receipt


def test_full_match_and_adverse_control(monkeypatch):
    control = {k: v + 0.002 for k, v in lab.protocol()["expected"].items()}
    observations = dict.fromkeys(lab.GROUPS, control)
    mock_worker(monkeypatch, observations)
    assert lab.run()["verdict"] == "reproduced"
    observations["star"] = dict(control, mean_x=51)
    result = lab.run()
    assert result["verdict"] == "discrepancy"
    assert result["equal_to_seed"] == result["matched"] == 64


def test_bad_output_and_timeouts_never_receive_scientific_verdicts(monkeypatch):
    mock_worker(monkeypatch, {"dino": {"pearson_r": float("nan")}})
    with pytest.raises(ValueError, match="measurement"):
        lab.run()
    mock_worker(monkeypatch, subprocess.TimeoutExpired("worker", 5))
    with pytest.raises(ValueError, match="5-second"):
        lab.run()
