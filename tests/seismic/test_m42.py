import pytest
from research_navigator.evaluation import retrospective as m


def test_roles():
    a, b, c = [dict.fromkeys(m.h.FIELDS, k) for k in "abc"]
    r = {
        "proposals": {"A": a, "N": a},
        "initial": {
            "resolution": {"attempts": [{"proposal": b}, {"proposal": b}, {"proposal": a}]}
        },
        "follow": {"resolution": {"attempts": [{"proposal": c}]}},
    }
    drafts, roles = m.collect(r)
    assert len(drafts) == 3 and len(roles["rejected"]) == 2
    assert roles["original"] == roles["retained"]
    assert roles["retries"] == 1
    assert set(m.payload({"statement": "abc", "sources": {}, "scores": 2}, a)) == {
        "statement",
        "sources",
        "proposal",
    }
    with pytest.raises(ValueError):
        m.compare([roles], {})


def test_topic_weighting():
    rows = [{"original": "a", "retained": "a", "rejected": ["b", "c"], "retries": 2}] * 9 + [
        {"original": "a", "retained": "c", "rejected": ["b"], "retries": 2}
    ]
    out = m.compare(rows, {"a": 50, "b": 40, "c": 80})
    assert out["means"]["rejected"] == 58
    assert out["means"]["retained"] == 53
    assert out["higher"] == 9


def test_catalogue():
    from research_navigator.assurance.catalogue import snapshot

    assert {r["id"] for r in snapshot()["rules"] if "retrospective" in r["stages"]} == {
        "RA-047",
        "RA-048",
        "RA-049",
    }


def test_no_role_or_invalid_score():
    draft = dict.fromkeys(m.h.FIELDS, "draft")
    draft["role"] = "rejected"
    with pytest.raises(ValueError):
        m.collect({"proposals": {"A": draft, "N": draft}, "initial": None, "follow": None})
    with pytest.raises(ValueError):
        m.compare(
            [{"original": "a", "retained": "a", "rejected": ["b"], "retries": 0}] * 10, {"a": 50}
        )
