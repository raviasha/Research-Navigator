"""M9 · T16 · W18, R10–R12. Controlled report and local decision transitions only."""

import json
from copy import deepcopy

import pytest
from research_navigator import discovery, discovery_report, evidence
from research_navigator.evaluation import release
from research_navigator.workflow import project

DOI = "10.18653/v1/2026.acl-long.1232"
CSV = "query,subject,found\nPRIVATE_A,weather,yes\nPRIVATE_B,,no\nPRIVATE_C,history,no\n"


def _send(s, op, **fields):
    assert not project.apply(s, "Sam", "discovery", {"op": op, **fields}, None, True)


def _report(s):
    report = discovery_report.example(s["discovery"]["id"])
    report["studies"][0]["reference"] = "https://doi.org/" + DOI.upper()
    report["studies"][1]["reference"] = "https://publisher.org/study"
    report["datasets"][0]["reference"] = "https://publisher.org/dataset"
    return report


def _start():
    s = project.initial("local", "Discovery checks", False)
    _send(s, "brief", idea="Explore catalog searches.")
    _send(s, "import", provider="Other", permitted=True, replace=False, raw=json.dumps(_report(s)))
    return s


def _paper(s, fixture=False):
    # Use the actual text-file ingest path and a controlled local identity decision.
    source = evidence.ingest("record.txt", b"Controlled metadata check only.", {"doi": DOI})
    source["resolution"] = {"version": source["version"], "evidence": "Controlled identity"}
    if fixture:
        source["fixture"] = True
    s["sources"].append(source)
    s["results"]["ingest"] = {"sources": [source]}
    assert not discovery.analysis(s)["matched"]
    project.gate(s, "gateA", "Sam", {"reason": "Local identity test."})
    return source


def _pilot(s, minimum=2, **changes):
    args = {"dataset": 0, "minimum": minimum, "content": CSV, "confirm": True, "permitted": True}
    _send(s, "pilot", **(args | changes))
    return s["discovery"]["attempts"][-1]


def _use(s, analysis):
    _send(
        s, "use", confirm=True, fingerprint=analysis["fingerprint"], question=analysis["question"]
    )


def test_adoption_with_a_matched_paper_survives_expected_gate_invalidation():
    s = _start()
    _paper(s)
    a = discovery.analysis(s)
    assert "S1" in a["matched"]
    _use(s, a)
    assert not s["approvals"] and not s["results"]
    # A new request reads serialized state, with no cached view from before handoff.
    s = json.loads(json.dumps(s))
    after = discovery.analysis(s)
    assert not after["matched"]
    assert after["adopted"]
    with pytest.raises(ValueError):
        _use(s, after)
    project.apply(s, "Alex", "question", {"question": "Manual revision?"}, None, True)
    assert not discovery.analysis(s)["adopted"] and "discovery_origin" not in s


def test_reference_is_only_a_current_identity_hint_and_exclusion_invalidates_handoff(tmp_path):
    s = _start()
    source = _paper(s)
    before = discovery.analysis(s)
    assert before["matched"] == {"S1": {k: source[k] for k in ("title", "id", "version")}}
    assert "S2" in before["opposing"]
    assert not s["retrieval"] and set(s["approvals"]) == {"gateA"}
    project.source_change(s, "exclude", {"id": source["id"]}, "Sam", tmp_path, True)
    after = discovery.analysis(s)
    assert not after["matched"] and after["fingerprint"] != before["fingerprint"]
    with pytest.raises(ValueError):
        _use(s, before)
    assert not s["question"]


def test_fixture_source_cannot_be_used_as_a_primary_source():
    s = _start()
    _paper(s, fixture=True)
    assert not discovery.analysis(s)["matched"]


@pytest.mark.parametrize(
    "activity",
    ["running", "paused", "benchmark", "h2_running", "h2_pending", "h2_proposal"],
)
def test_active_work_protects_the_discovery_brief(activity):
    s = _start()
    if activity == "benchmark":
        s["benchmark"] = {"status": "running"}
    elif activity.startswith("h2_"):
        s["decisions"][activity[3:]] = ["reserved"]
    else:
        s[activity] = True
    original = deepcopy(s)
    with pytest.raises(ValueError, match="active work"):
        _send(s, "brief", idea="Another interest.", replace=True)
    assert s == original


@pytest.mark.parametrize(
    "op, fields",
    [
        ("unknown", {}),
        (None, {}),
        ("example", {"idea": "Injected", "replace": True}),
        ("brief", {"replace": True}),
        ("pilot", {"confirm": True, "permitted": True, "minimum": 1, "content": CSV}),
        (
            "pilot",
            {
                "dataset": 0,
                "minimum": 1,
                "content": CSV,
                "confirm": True,
                "permitted": True,
                "replace": True,
            },
        ),
        ("admit", {"attempt": "stale", "reason": "Not current.", "actor": "Sam"}),
        ("use", {"fingerprint": "x", "confirm": True, "question": "Q", "revision": 2}),
    ],
)
def test_discovery_rejects_unknown_operations_and_fields_without_writes(op, fields):
    s = _start()
    original = deepcopy(s)
    with pytest.raises(ValueError, match="action|fields"):
        _send(s, op, **fields)
    assert s == original


def test_signed_project_refuses_reset_adoption_or_sample():
    s = _start()
    s["approvals"]["gateC"] = {"hash": "controlled-signature"}
    before = deepcopy(s)
    with pytest.raises(ValueError, match="signed"):
        _send(s, "example", replace=True)
    with pytest.raises(ValueError, match="signed"):
        _use(s, discovery.analysis(s))
    with pytest.raises(ValueError, match="signed"):
        _pilot(s)
    assert s == before


def test_fictional_exercise_stays_untrusted_even_after_admission():
    s = project.initial("local", "Controlled exercise", False)
    _send(s, "example")
    p = _pilot(s)
    _send(s, "admit", attempt=p["id"], reason="Controlled sample.")
    with pytest.raises(ValueError):
        _use(s, discovery.analysis(s))
    with pytest.raises(ValueError):
        _send(
            s, "import", provider="Claude", permitted=True, replace=True, raw=json.dumps(_report(s))
        )
    assert s["discovery"]["example"] and not s["sources"] and not s["approvals"]
    assert not s["question"] and not s["results"]


def test_replacement_requires_confirmation_and_reset_detaches_previous_results():
    s = _start()
    p = _pilot(s)
    _send(s, "admit", attempt=p["id"], reason="Threshold met.")
    before = deepcopy(s)
    original = discovery.analysis(s)
    revised = _report(s)
    revised["gap"] = "Does this transfer to a new catalog?"
    args = {"raw": json.dumps(revised), "provider": "Perplexity", "permitted": True}
    for changes in [
        {"replace": False},
        {"replace": True, "permitted": False},
        {"replace": True, "raw": "{"},
        {"replace": True, "provider": "Unknown"},
        {"replace": True, "raw": json.dumps(_report(s))},
    ]:
        with pytest.raises(ValueError):
            _send(s, "import", **(args | changes))
        assert s == before
    _send(s, "import", **args, replace=True)
    assert s["discovery"]["hash"] != before["discovery"]["hash"]
    assert not s["discovery"]["attempts"] and discovery.analysis(s)["status"] == "unverified"
    with pytest.raises(ValueError):
        _use(s, original)
    with pytest.raises(ValueError):
        _send(s, "brief", idea="Fresh topic.")
    _send(s, "brief", idea="Fresh topic.", replace=True)
    assert s["discovery"]["id"] != before["discovery"]["id"]
    assert discovery.analysis(s) is None
    with pytest.raises(ValueError):
        _send(s, "import", **args, replace=True)


@pytest.mark.parametrize(
    "access,status",
    [
        (None, "hold"),
        ("unavailable", "hold"),
        ("restricted", "unverified"),
        ("unknown", "unverified"),
    ],
)
def test_unavailable_or_uncertain_access_never_confers_readiness(access, status):
    s = _start()
    r = _report(s)
    if access is None:
        r["datasets"] = []
    else:
        r["datasets"][0]["access"] = access
    _send(s, "import", provider="ChatGPT", permitted=True, replace=True, raw=json.dumps(r))
    a = discovery.analysis(s)
    assert a["status"] == status and a["admitted"] is None
    if status == "hold":
        with pytest.raises(ValueError):
            _pilot(s)
        with pytest.raises(ValueError):
            _use(s, a)
    for invalid in ({"permitted": False}, {"dataset": True}, {"dataset": -1}, {"confirm": 1}):
        with pytest.raises(ValueError):
            _pilot(s, **invalid)
    assert not s["discovery"]["attempts"]


def test_thresholds_missing_columns_and_reviewed_outcomes_leave_h2_separate():
    s = _start()
    baseline = deepcopy(s["decisions"])
    p = _pilot(s, minimum=2)
    assert p["result"]["complete"] == 2 and p["result"]["rows"] == 3
    assert p["authorization"]["report"] == s["discovery"]["hash"]
    assert discovery.analysis(s)["status"] == "pending"
    _send(s, "admit", attempt=p["id"], reason="Two usable rows.")
    assert discovery.analysis(s)["status"] == "screened"
    q = _pilot(s, minimum=3)
    assert q["result"]["outcome"] == "insufficient"
    _send(s, "admit", attempt=q["id"], reason="New target missed.")
    assert discovery.analysis(s)["status"] == "hold"
    r = _pilot(s, content="subject,found\nPRIVATE_D,true")
    assert r["result"]["missing"] == ["query"]
    _send(s, "withhold", attempt=r["id"], reason="Wrong file.")
    a = discovery.analysis(s)
    assert a["status"] == "hold" and a["admitted"] == q["id"]
    assert "PRIVATE_" not in json.dumps(s)
    assert s["decisions"] == baseline and not s["approvals"] and not s["receipts"]


def test_no_field_list_blocks_the_sample_before_any_measurement():
    s = _start()
    r = _report(s)
    r["datasets"][0]["fields"] = []
    _send(s, "import", raw=json.dumps(r), provider="Other", permitted=True, replace=True)
    with pytest.raises(ValueError):
        _pilot(s)
    assert not s["discovery"]["attempts"]


@pytest.mark.parametrize("action", ["admit", "withhold"])
def test_only_the_reviewer_can_dispose_of_a_pending_sample(action):
    s = _start()
    pilot = _pilot(s)
    payload = {"op": action, "attempt": pilot["id"], "reason": "Threshold reviewed."}
    with pytest.raises(PermissionError):
        project.apply(s, "Alex", "discovery", payload, None, True)
    assert discovery.analysis(s)["status"] == "pending"
    assert not pilot["decision"] and not s["approvals"]


def test_withheld_sample_data_stays_out_of_all_serialized_snapshots_and_public_exports():
    s = _start()
    pilot = _pilot(s)
    pending = json.loads(json.dumps(s))
    _send(s, "withhold", attempt=pilot["id"], reason="Ambiguous data definitions.")
    a = discovery.analysis(s)
    assert a["admitted"] is None and a["status"] == "unverified"
    for snapshot in (pending, s):
        assert "PRIVATE_" not in json.dumps(snapshot)
        for kind in ("trace", "workflow", "checks"):
            public = json.dumps(release.export(snapshot, kind))
            assert "PRIVATE_" not in public and pilot["result"]["sha256"] not in public
            assert snapshot["discovery"]["hash"] not in public


def test_unbroken_long_fields_never_overflow_the_workflow_or_drop_the_raw_report():
    s = _start()
    r = _report(s)
    r["proposal"].update(population="x" * 4000, condition="y" * 4000, outcome="z" * 4000)
    r["datasets"][0]["name"] = "a" * 4000
    _send(s, "import", raw=json.dumps(r), provider="ChatGPT", permitted=True, replace=True)
    for minimum in (1, 3):
        a = discovery.analysis(s)
        assert max(len(a["hypothesis"]), len(a["question"])) <= 1000
        rec = _pilot(s, minimum=minimum)
        _send(s, "admit", attempt=rec["id"], reason="Checked coverage.")
    assert len(discovery.analysis(s)["question"]) <= 1000
    assert s["discovery"]["report"] == r


def test_image_profile_is_for_rasters_and_cannot_certify_split_lists_or_csv():
    s = _start()
    r = _report(s)
    r["datasets"] += [
        dict(r["datasets"][0], name=name, fields=[])
        for name in ("EuroSAT MS imagery", "TorchGeo EuroSATSpatial split manifests")
    ]
    _send(s, "import", raw=json.dumps(r), provider="ChatGPT", permitted=True, replace=True)
    assert discovery.analysis(s)["image_datasets"] == [1]
    for idx in [0, 2]:
        with pytest.raises(ValueError):
            _send(
                s, "images", dataset=idx, minimum=1, content=["YQ=="], confirm=True, permitted=True
            )
    assert not s["discovery"]["attempts"]


def test_library_links_are_visible_before_gate_a_without_conferring_approval(tmp_path):
    s = _start()
    source = evidence.ingest("report.txt", b"Independent text.", {"doi": DOI})
    s["sources"].append(source)
    a = discovery.analysis(s)
    assert not a["matched"] and a["library"]["S1"]["registry"] == "unchecked"
    source["check"] = {"status": "matched", "source_version": source["version"]}
    assert discovery.analysis(s)["library"]["S1"]["registry"] == "matched"
    assert not discovery.analysis(s)["matched"]
    project.source_change(s, "exclude", {"id": source["id"]}, "Sam", tmp_path, True)
    assert not discovery.analysis(s)["library"]
