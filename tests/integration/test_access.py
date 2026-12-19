"""M0/M3. Controlled key checks and offline guards. No live API access."""

import os

import httpx
import pytest

SAMPLE = "sk-proj-" + "x" * 48


def test_rejects_unusable_credentials_before_reservation(monkeypatch, tmp_path):
    from research_navigator.models.gateway import Gateway

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("RN_OFFLINE", "0")
    monkeypatch.setenv("RN_ENABLE_OPENAI", "1")
    g = Gateway(tmp_path)
    monkeypatch.setattr(g, "_complete", lambda **kw: pytest.fail("credential dispatched"))
    for bad in ["", "placeholder", "sk-...", "••••", "Bearer " + SAMPLE, "sk-\nexample"]:
        monkeypatch.setenv("OPENAI_API_KEY", bad)
        calls = []
        with pytest.raises(ValueError, match="key"):
            g.ask("frontier", "test", "test", {}, False, calls)
        assert g.total() == 0 and calls[-1]["status"] == "blocked"


def test_setup_overrides_placeholder_without_changing_environment(monkeypatch, tmp_path):
    from research_navigator.models import access

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("OPENAI_API_KEY", "placeholder")
    monkeypatch.setenv("RN_OFFLINE", "0")
    monkeypatch.setenv("RN_ENABLE_OPENAI", "1")

    def metadata(url, **kw):
        assert url == "https://api.openai.com/v1/models"
        assert kw["headers"]["Authorization"] == "Bearer " + SAMPLE and not kw["follow_redirects"]
        return httpx.Response(200, json={"data": []})

    monkeypatch.setattr(httpx, "get", metadata)
    assert access.install(SAMPLE) == "verified"
    assert access.location().stat().st_mode & 0o777 == 0o600
    assert os.environ["OPENAI_API_KEY"] == "placeholder" and access.key() == SAMPLE
    monkeypatch.setattr(httpx, "get", lambda *a, **kw: httpx.Response(401, text=SAMPLE))
    assert access.install("sk-" + "y" * 48) == "unauthorized"
    assert access.key() == SAMPLE
    monkeypatch.setenv("RN_OFFLINE", "1")
    monkeypatch.setattr(httpx, "get", lambda *a, **kw: pytest.fail("offline contact"))
    assert access.probe(SAMPLE) == "offline" and not access.key()


def test_diagnostics_are_safe_for_missing_access_and_http_failures(monkeypatch, tmp_path):
    from research_navigator.models import access

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("RN_OFFLINE", "0")
    for code, result in [
        (401, "unauthorized"),
        (403, "forbidden"),
        (429, "limited"),
        (503, "unavailable"),
        (301, "unavailable"),
    ]:
        monkeypatch.setattr(
            httpx, "get", lambda *a, code=code, **kw: httpx.Response(code, text=SAMPLE)
        )
        assert access.probe(SAMPLE) == result
    assert access.probe("unset") == "missing"
    assert not access.location().exists()


def test_online_project_roots_share_the_preflight_cap(tmp_path, monkeypatch):
    from research_navigator.main import Service
    from research_navigator.workflow import project

    monkeypatch.setattr(project, "ROOT", tmp_path)
    monkeypatch.setenv("RN_ENABLE_OPENAI", "1")
    monkeypatch.setenv("RN_OFFLINE", "0")
    a = Service(tmp_path / "first")
    b = Service(tmp_path / "second")
    assert a.gateway.path == b.gateway.path == tmp_path / ".local/cost.sqlite3"
    a.gateway.reserve("one", 4.9)
    with pytest.raises(ValueError, match="budget"):
        b.gateway.reserve("two", 0.11)
    assert b.gateway.total() == 4.9


def test_auth_refusal_stops_follow_on_dispatches(monkeypatch, tmp_path):
    from research_navigator.models.gateway import Gateway

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("RN_ENABLE_OPENAI", "1")
    monkeypatch.setenv("RN_OFFLINE", "0")
    monkeypatch.setenv("OPENAI_API_KEY", SAMPLE)
    gateway = Gateway(tmp_path)
    requests = []

    class Refused(Exception):
        status_code = 401

    def refuse(**kw):
        requests.append(kw["model"])
        raise Refused("sensitive")

    monkeypatch.setattr(gateway, "_complete", refuse)
    calls = []
    for route in ("frontier", "specialist"):
        with pytest.raises(ValueError, match="401"):
            gateway.ask(route, "controlled", "", {}, False, calls)
    assert len(requests) == 1 and calls[-1]["status"] == "blocked"
    assert gateway.total() == 0 and SAMPLE not in str(calls)
    monkeypatch.setenv("OPENAI_API_KEY", SAMPLE + "b")
    with pytest.raises(ValueError, match="401"):
        gateway.ask("frontier", "controlled", "", {}, False, calls)
    assert len(requests) == 2


@pytest.mark.parametrize(
    ("route", "requested", "returned", "price"),
    [
        ("frontier", "gpt-5.4", "gpt-5.4-2026-03-05", 0.0004),
        ("specialist", "gpt-4.1", "gpt-4.1-2025-04-14", 0.00028),
    ],
)
def test_approved_alias_and_version_verified_and_billed(
    monkeypatch, tmp_path, route, requested, returned, price
):
    from types import SimpleNamespace as NS

    from research_navigator.models.gateway import Gateway

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("RN_ENABLE_OPENAI", "1")
    monkeypatch.setenv("RN_OFFLINE", "0")
    monkeypatch.setenv("OPENAI_API_KEY", SAMPLE)
    g = Gateway(tmp_path)

    def fake(**kw):
        assert kw["model"] == "openai/" + requested
        assert ("reasoning_effort" in kw) == (route == "frontier")
        return NS(
            model=returned,
            usage=NS(prompt_tokens=100, completion_tokens=10),
            choices=[NS(message=NS(content="{}"))],
        )

    monkeypatch.setattr(g, "_complete", fake)
    calls = []
    g.ask(route, "test", "", {}, False, calls)
    assert calls[0]["requested"] == requested and calls[0]["model"] == returned
    assert g.total() == pytest.approx(price)
    returned = "gpt-4o"
    with pytest.raises(ValueError, match="identity"):
        g.ask(route, "test", "", {}, False, calls)


def test_hosted_judgement_contract_has_real_ids_and_valid_severity(monkeypatch, tmp_path):
    from types import SimpleNamespace as NS

    from research_navigator.models.gateway import Gateway

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("RN_ENABLE_OPENAI", "1")
    monkeypatch.setenv("RN_OFFLINE", "0")
    monkeypatch.setenv("OPENAI_API_KEY", SAMPLE)
    seen = []

    def complete(**args):
        seen.append(args["response_format"])
        return NS(model="gpt-4.1", usage=None, choices=[NS(message=NS(content="{}"))])

    g = Gateway(tmp_path)
    monkeypatch.setattr(g, "_complete", complete)
    calls = []
    g.ask(
        "specialist",
        "topology",
        "",
        {"claims": [{"id": "C1"}], "passages": [{"id": "P1"}]},
        False,
        calls,
    )
    schema = seen[0]["json_schema"]
    assert schema["strict"] is True and calls[0]["schema_hash"]
    fields = schema["schema"]["properties"]
    assert fields["evidence_ids"]["minItems"] == 1 and fields["evidence_ids"]["items"]["enum"] == [
        "P1"
    ]
    issue = fields["findings"]["items"]["properties"]
    assert issue["claim_id"]["enum"] == ["C1"] and set(issue["severity"]["enum"]) == {
        "critical",
        "warning",
    }


def test_hosted_numerical_scope_describes_translation_without_leaking_case():
    from research_navigator.models.format import output

    data = {"passages": [{"id": "p1", "claim_id": "c1", "text": "At 23 words per session"}]}
    fields = output("graph", data, hosted=True)["properties"]["rules"]["items"]["properties"]
    assert "word" in fields["cap"]["description"]
    assert "same" in fields["estimate_id"]["description"]
    assert "null" in fields["rounding"]["description"]
    assert "23" not in str(fields)
    local = output("graph", data)["properties"]["rules"]["items"]["properties"]
    assert "description" not in local["cap"]


def test_hosted_launcher_preserves_offline_mode_and_requires_opt_in(tmp_path):
    import subprocess
    from pathlib import Path
    from shutil import copyfile

    filename = "Start Navigator with OpenAI.command"
    launcher = tmp_path / filename
    copyfile(filename, launcher)
    stub = tmp_path / "Start Navigator.command"
    stub.write_text('#!/bin/bash\nprintf "%s" "$RN_ENABLE_OPENAI"\n')
    stub.chmod(0o700)
    command = ["/bin/bash", str(launcher)]
    offline = subprocess.run(command, env={"RN_OFFLINE": "1"}, capture_output=True, check=False)
    assert offline.returncode != 0 and b"offline" in offline.stdout.lower()
    online = subprocess.run(command, env={}, capture_output=True, check=False)
    assert online.returncode == 0 and online.stdout.strip().endswith(b"1")
    assert 'RN_ENABLE_OPENAI="${RN_ENABLE_OPENAI:-0}"' in Path(stub.name).read_text()
