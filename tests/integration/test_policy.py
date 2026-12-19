"""M0, M3 • A01–03. A private call must fail before contacting a provider."""

import pytest


def test_no_private_cloud_or_substitution(tmp_path):
    from research_navigator.models.gateway import Gateway

    gateway = Gateway(tmp_path)
    receipts = []
    with pytest.raises(ValueError, match="private|local"):
        gateway.ask("frontier", "matrix", "never", {"secret": "hidden"}, True, receipts)
    assert receipts[0]["status"] == "blocked" and "hidden" not in str(receipts)
    with pytest.raises(ValueError):
        gateway.ask("unlisted", "test", "", {}, False, receipts)


def test_reservation_survives_reopen(tmp_path):
    from research_navigator.models.gateway import Gateway

    Gateway(tmp_path).reserve("a", 4)
    with pytest.raises(ValueError, match="budget"):
        Gateway(tmp_path).reserve("b", 1.01)


def test_malformed_local_response_keeps_receipt(monkeypatch, tmp_path):
    from types import SimpleNamespace as NS

    from research_navigator.models.gateway import Gateway

    g = Gateway(tmp_path)
    monkeypatch.setattr(
        g,
        "_complete",
        lambda *a, **kw: NS(
            model="qwen2.5:1.5b", usage=None, choices=[NS(message=NS(content="oops"))]
        ),
    )
    receipts = []
    with pytest.raises(ValueError):
        g.ask("local", "test", "task", {}, True, receipts)
    assert receipts[0]["status"] == "failed"


def test_auth_refusal_has_no_charge_or_secret_in_receipt(tmp_path, monkeypatch):
    from research_navigator.models.gateway import Gateway

    g = Gateway(tmp_path)
    monkeypatch.setenv("RN_ENABLE_OPENAI", "1")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("OPENAI_API_KEY", "sk-" + "x" * 48)
    monkeypatch.delenv("RN_OFFLINE", raising=False)

    class Refusal(Exception):
        status_code = 401

    def deny(**params):
        raise Refusal("sensitive body")

    monkeypatch.setattr(g, "_complete", deny)
    receipts = []
    with pytest.raises(ValueError, match="401"):
        g.ask("frontier", "test", "", {}, False, receipts)
    assert g.total() == 0
    assert "sensitive body" not in str(receipts)


def test_local_graph_vocabulary_separates_reserved_ids_and_metric_names():
    from research_navigator.models.format import output

    def proposal(text):
        return output(
            "graph",
            {
                "passages": [
                    {"id": "p-one", "source_id": "s-one", "claim_id": "c-one", "text": text}
                ]
            },
        )["properties"]

    fields = proposal("Session Recall@5.")
    assert "c-one" not in fields["nodes"]["items"]["properties"]["id"]["enum"]
    assert fields["rules"]["const"] == []
    assert proposal("Session Recall@5 increased by 5 percentage points.")["rules"]["items"]


def test_local_synthesis_has_at_most_one_claim_per_retrieved_passage():
    from research_navigator.models.format import output

    field = output("synthesis", {"passages": [{"id": "p1"}]})["properties"]["claims"]
    assert field["maxItems"] == 1 and field.get("minItems", 0) == 0
