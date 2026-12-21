"""T59 · Offline contract matrix. Variants are correlated engineering probes, never papers."""

import pytest
from research_navigator.assurance import catalogue, policy, rules
from research_navigator.evaluation import comparison, guided, researcher, screening
from research_navigator.evidence import matrix, registry, synthesis
from research_navigator.models.gateway import digest
from research_navigator.workflow import experiment, project, response_review, scheduler

MODES = ("valid", "invalid", "missing", "outside", "equivalent", "mutation")
# Include Unicode, punctuation, case, line wraps, units, digits and repeated words.
TEXT = (
    "Mean recall increased",
    "β decreased by 2%",
    "Two\nconditions matched",
    "No change — overall",
    "A vs a in trials",
    "Error fell 3.5 points",
    "rare rare outcomes",
    "地域差が見られた",
)


def state(i):
    return project.initial(f"case{i}", TEXT[i], bool(i % 2))


def passage(i):
    return {
        "id": f"p{i}",
        "source_id": f"paper{i}",
        "locator": f"page {i + 1}",
        "claim_id": f"c{i}",
        "text": TEXT[i],
    }


def draft(i):
    return {
        "claims": [{"text": TEXT[i], "passage_id": f"p{i}", "quote": TEXT[i]}],
        "counterevidence": [],
        "limitations": [],
        "gaps": [],
        "hypotheses": [],
        "tests": [],
    }


def identity(mode, i):
    original = dict(
        zip(registry.FIELDS, [f"10.1/{i}", TEXT[i], "A. Author", str(2000 + i)], strict=True)
    )
    source = original | {
        "version": str(i),
        "check": {"original": original, "source_version": str(i), "status": "matched"},
    }
    if mode == "invalid":
        source["check"]["status"] = "unverified"
    if mode == "missing":
        source.pop("check")
    if mode == "outside":
        source["excluded"] = True
        source["passages"] = [passage(i)]
        assert project.working_sources({"sources": [source]}) == []
        return
    if mode == "equivalent":
        source.pop("check")
        source["resolution"] = {"evidence": TEXT[i], "version": str(i)}
    if mode == "mutation":
        source[registry.FIELDS[i % 4]] += " revised"
    assert registry.resolved(source) == (mode in ("valid", "equivalent"))


def direct(mode, i):
    p = passage(i)
    d = draft(i)
    claim = d["claims"][0]
    if mode == "invalid":
        claim["quote"] = "a different study"
    if mode == "missing":
        claim["quote"] = " "
    if mode == "outside":
        d["claims"] = []
        assert synthesis._draft(d, {p["id"]: p})["abstained"]
        return
    if mode == "equivalent":
        p["text"] = "Context: " + p["text"] + " (qualified)"
    if mode == "mutation":
        claim["locator"] = "page 0"
    if mode in ("invalid", "missing", "mutation"):
        with pytest.raises(ValueError):
            synthesis._draft(d, {p["id"]: p})
    else:
        assert synthesis._draft(d, {p["id"]: p})["claims"][0]["quote"] == TEXT[i]


def numerical(mode, i):
    a, b, _ = rules.example_rules()
    for x in (a, b):
        x.update(approved=True, population=TEXT[i])
    if mode == "outside":
        b["population"] += " separate cohort"
        assert rules.solve([a, b])["status"] == "not comparable"
        return
    b.update(op=">=", value=i + 1)
    a["value"] = i + 1
    if mode == "missing":
        b.pop("protocol")
    if mode == "invalid":
        b["approved"] = False
    if mode == "mutation":
        b["op"] = ">"
    result = rules.solve([b, a] if mode == "equivalent" else [a, b])
    assert result["status"] == {
        "missing": "unknown",
        "invalid": "unknown",
        "mutation": "conflict",
    }.get(mode, "consistent")
    assert bool(result["blockers"]) == (mode not in ("valid", "equivalent"))


def receipt(mode, i):
    s = state(i)
    k = f"pilot{i}"
    s["nodes"].append({"id": k, "kind": "experiment"})
    s["edges"].extend(
        [
            {"id": "in", "source": "synthesis", "target": k},
            {"id": "out", "source": k, "target": "gateC"},
        ]
    )
    s["results"]["synthesis"] = draft(i)
    plan = {
        "action": "plan",
        "target": TEXT[i],
        "dataset": "Synthetic",
        "matrix": [[1 + i, 2], [1, 3 + i]],
        "threshold": 0.5,
    }
    experiment.apply(s, k, plan, "Alex")
    item = s["experiments"][0]
    # Synthetic counts, no corpus access or live execution.
    experiment.apply(s, k, {"action": "execute", "plan": item["plan"]}, "Sam")
    if mode == "outside":
        assert k not in s["results"] and "decision" not in item
        return
    action = {
        "action": "withhold" if mode == "equivalent" else "admit",
        "receipt": item["receipt"],
        "reason": "Check provenance",
    }
    if mode == "missing":
        action.pop("receipt")
    if mode == "invalid":
        action["receipt"] = "different"
    if mode == "mutation":
        s["results"]["synthesis"]["claims"][0]["text"] += " changed"
    if mode in ("invalid", "missing", "mutation"):
        with pytest.raises(ValueError):
            experiment.apply(s, k, action, "Sam")
        assert k not in s["results"]
    else:
        experiment.apply(s, k, action, "Sam")
        assert experiment.reviewed(s, k)["decision"] == action["action"]


def signoff(mode, i):
    s = state(i)
    s["question"] = TEXT[i]
    d = draft(i)
    s["results"].update(synthesis=d, gateB={})
    version = digest(scheduler._audit_candidate(s, d))
    roles = [
        {"auditor": r, "complete": True, "candidate_hash": version, "evidence_hash": "bundle"}
        for r in ("style", "topology", "coherence")
    ]
    audit = {
        "complete": True,
        "blockers": [],
        "candidate_hash": version,
        "evidence_hash": "bundle",
        "audits": roles,
    }
    s["results"]["audit"] = audit
    if mode == "outside":
        audit["fixture"] = True
    if mode == "missing":
        roles.pop(i % 3)
    if mode == "invalid":
        roles[i % 3]["complete"] = False
    if mode == "mutation":
        d["claims"][0]["text"] += " modified"
    if mode == "equivalent":
        roles.reverse()
    if mode in ("valid", "equivalent"):
        catalogue.gate_ready(s, "gateC")
    else:
        with pytest.raises(ValueError):
            catalogue.gate_ready(s, "gateC")
    assert not s["approvals"]


def anchor(mode, i, check):
    sources = {"S1": TEXT[i], "S2": TEXT[(i + 1) % 8]}
    item = {"quote": TEXT[i], "source": "S1"}
    if mode == "invalid":
        item["quote"] = "  "
    if mode == "missing":
        item["quote"] = ""
    if mode == "outside":
        item["source"] = "unreviewed"
    if mode == "equivalent":
        sources["S1"] = "Earlier. " + TEXT[i]
    if mode == "mutation":
        item["source"] = "S2"
    assert check({"sources": sources}, item) == (mode in ("valid", "equivalent"))


def coverage(mode, i):
    p, q = passage(i), passage((i + 1) % 8)
    ps = {x["id"]: x for x in (p, q)}
    rows = [{"passage_id": x["id"], "claim": x["text"]} for x in (p, q)]
    if mode == "missing":
        rows.pop()
    if mode == "invalid":
        rows.append(rows[0])
    if mode == "mutation":
        rows[0]["source_id"] = q["source_id"]
    if mode == "equivalent":
        rows.reverse()
    if mode == "outside":
        ps.pop(q["id"])
        rows.pop()
    if mode in ("valid", "equivalent", "outside"):
        assert len(matrix.matrix({"rows": rows}, ps)["rows"]) == len(ps)
    else:
        with pytest.raises(ValueError):
            matrix.matrix({"rows": rows}, ps)


def objection(mode, i):
    d = draft(i)
    keys = [f"concern-{n}" for n in range(i + 1)]
    review = {
        "version": digest(d),
        "rows": {k: {"choice": "incorporated"} for k in keys},
        "losses": [],
    }
    choices = dict.fromkeys(keys, "incorporated")
    if mode == "invalid":
        choices[keys[-1]] = "rejected"
    if mode == "missing":
        choices.pop(keys[-1])
    if mode == "mutation":
        d["claims"][0]["quote"] += " changed"
    if mode == "equivalent":
        choices = dict(reversed(list(choices.items())))
    if mode == "outside":
        choices[keys[0]] = "unresolved"
    if mode in ("valid", "equivalent", "outside"):
        assert response_review.confirm(review, d, choices)["pending"] == (
            [keys[0]] if mode == "outside" else []
        )
    else:
        with pytest.raises(ValueError):
            response_review.confirm(review, d, choices)


def freeze(mode, i):
    protected = ("statement", "quote1", "quote2", "conclusion")[i % 4]
    editable = (
        "hypothesis",
        "test",
        "falsifier",
        "gap",
        "significance",
        "uncertainty",
        "feasibility",
        "limitations",
    )[i]
    fields = [protected, editable]
    if mode == "missing":
        fields.remove(editable)
    if mode == "equivalent":
        fields.reverse()
    if mode == "outside":
        fields.remove(protected)
    if mode == "invalid":
        fields.extend(sorted(screening.LOCKED))
    if mode == "mutation":
        fields[1] = ("quote1", "quote2", "conclusion", "statement")[i % 4]
    assert screening.editable(fields) == ([] if mode in ("missing", "mutation") else [editable])


def menu(mode, i):
    menu = guided.passages({"S1": "Preface. " + TEXT[i], "S2": "Separate."}, ["quote1"])
    patch = {"quote1": "S1.2"}
    if mode == "invalid":
        patch["quote1"] = "S1.99"
    if mode == "missing":
        patch.clear()
    if mode == "outside":
        patch["quote1"] = "S2.1"
    if mode == "equivalent":
        menu["quote1"] = dict(reversed(list(menu["quote1"].items())))
    if mode == "mutation":
        patch["quote1"] = TEXT[i]
    if mode in ("valid", "equivalent"):
        assert guided.expand(patch, menu)["quote1"] == TEXT[i]
    else:
        with pytest.raises(ValueError):
            guided.expand(patch, menu)


CASES = {
    1: identity,
    2: direct,
    4: numerical,
    6: receipt,
    7: signoff,
    14: lambda mode, i: anchor(mode, i, comparison.anchor),
    16: coverage,
    26: objection,
    31: lambda mode, i: anchor(mode, i, researcher.anchored),
    57: freeze,
    63: menu,
}
assert set(CASES) == set(policy.ROLES["Guard"])


@pytest.mark.parametrize("n", CASES, ids=lambda n: f"RA-{n:03}")
@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("variant", range(len(TEXT)))
def test_contract(n, mode, variant):
    CASES[n](mode, variant)
