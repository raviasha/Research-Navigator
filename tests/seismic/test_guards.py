"""M13 · S02, S06 · W15, A06–07. Controlled guards independent of model success."""

import pytest
from research_navigator import assurance, evidence
from research_navigator.models.format import output

BODY = "The checklist reduced documentation time by 12%."
META = {"authors": "Ada Pérez, Jia Wu", "year": "2023", "doi": "10.1234/test"}


def inspect(text=BODY, *, gaps=(), body=BODY):
    docs = [{**evidence.ingest("manual.txt", body.encode(), META), "resolution": "Test only"}]
    inputs = {k: evidence.generate(k, docs, "documentation", {}, None) for k in ("graph", "matrix")}
    draft = evidence.generate("synthesis", docs, "documentation", inputs, None)
    draft["text"] = draft["claims"][0]["text"] = text
    draft["gaps"] = list(gaps)
    draft["fixture"] = inputs["graph"]["fixture"] = False

    def clean(role, system, data):
        return {
            "rationale": "Test double",
            "verdict": "supported" if role == "coherence" else "pass",
            "evidence_ids": [data["passages"][0]["id"]],
            "findings": [],
        }

    result = assurance.audit(draft, docs, inputs["graph"], clean)
    assert result["complete"]
    return draft, result


@pytest.mark.parametrize("label", ["[EXPAND DETAILS]", "[Copy link]", "[Show more]"])
def test_label_removed_without_editing_quote_or_reference(label):
    expected = f'{BODY} The UI reads "{label}" [1].'
    marked = f'{BODY} {label} The UI reads "{label}" [1].'
    draft, report = inspect(marked, body=expected)
    # The label is duplicated in a quotation. Only a uniquely targeted patch is safe.
    issue = next(f for f in report["findings"] if f["category"] == "style")
    if issue["repair"]:
        assert assurance.apply_repair(draft, issue)["text"] == expected
    else:
        assert issue["severity"] == "warning"
    draft, report = inspect(BODY + " " + label)
    (issue,) = report["findings"]
    assert assurance.apply_repair(draft, issue)["text"] == BODY
    assert draft["text"].endswith(label)
    shape = output("style", {"section_review": True, "draft": draft})["anyOf"][1]
    repair = shape["properties"]["findings"]["items"]["properties"]["repair"]
    assert repair["anyOf"][1]["properties"]["before"]["enum"] == [label]


@pytest.mark.parametrize(
    "before,after",
    [
        ("reduced", "increased"),
        ("reduced", "did not reduce"),
        ("reduced", "eliminated"),
        ("documentation time", "diagnostic accuracy"),
        ("12%", "21%"),
        ("checklist", "training"),
        ("documentation", ""),
    ],
)
def test_style_patch_must_leave_scientific_content_unchanged(before, after):
    draft, _ = inspect()
    with pytest.raises(ValueError):
        assurance.apply_repair(
            draft,
            {
                "auditor": "style",
                "claim_id": draft["claims"][0]["id"],
                "repair": {"before": before, "after": after},
            },
        )
    assert draft["text"] == BODY


@pytest.mark.parametrize(
    "intro",
    [
        "PICTURE THIS! ",
        "Imagine a world of checklists! ",
        "This is not just a change, but a revolution. ",
    ],
)
def test_rhetorical_intro_flagged_with_safe_target(intro):
    draft, report = inspect(intro + BODY)
    (issue,) = report["findings"]
    assert issue["auditor"] == "style" and issue["severity"] == "warning"
    assert assurance.apply_repair(draft, issue)["text"] == BODY


@pytest.mark.parametrize(
    "text",
    [
        'Participants saw "Imagine a world of checklists!" while reading the documentation.',
        "The paper quotes ‘[Expand details]’ in the documentation.",
        "Do not increase the dose if adverse reactions develop. See documentation.",
        "The documentation score did not increase, but adherence improved.",
        "This is not a statistically significant effect, but a trend in documentation quality.",
        "The documentation protocol (March 2024) included 2,025 records.",
        "The documentation time changed (Pérez et al., 2023).",
        "Pérez and Wu (2023) reported reduced documentation time.",
        "The documentation time changed (doi:10.1234/TEST).",
    ],
)
def test_scientific_negation_quotes_dates_and_linked_references_survive(text):
    _, report = inspect(text, body=text)
    assert not report["findings"]


@pytest.mark.parametrize(
    "citation",
    [
        "(Inventor, 2023)",
        "(Pérez, 2022)",
        "Wu et al. (2048)",
        "(Pérez, 2023; Invented, 2049)",
        "(Pérez & Invented, 2023)",
        "(doi:10.1234/wrong)",
    ],
)
def test_mismatched_inline_citation_blocks_without_claiming_fabrication(citation):
    draft, report = inspect(BODY + " " + citation)
    (issue,) = report["findings"]
    assert issue["claim_id"] == draft["claims"][0]["id"]
    assert issue["severity"] == "critical" and report["blockers"]
    assert "fabricated" not in issue["rationale"].casefold()


@pytest.mark.parametrize(
    "gap",
    [
        "No prior studies have evaluated this method.",
        "The process has never been studied.",
        "This is the first study of its kind.",
    ],
)
def test_novelty_requires_scope_even_with_passing_judges(gap):
    _, report = inspect(gaps=["Is there an effect?", gap])
    (issue,) = report["findings"]
    assert issue["category"] == "gap scope" and "2" in issue["rationale"]
    assert report["warnings"] or report["blockers"]
    _, claim = inspect(BODY + " " + gap)
    assert claim["blockers"]


def test_limited_review_and_open_questions_do_not_claim_global_novelty():
    _, report = inspect(
        gaps=[
            "No study in the reviewed corpus reports diagnostic accuracy.",
            "Which error rates were observed?",
            "No study in these two papers compared mentoring directly.",
            "The provided passages contain no evidence of a comparison.",
        ]
    )
    assert not report["findings"]


@pytest.mark.parametrize(
    "text",
    [
        "The first study measured documentation time. The second measured another outcome.",
        "Investigators found no evidence of a mean difference in documentation time.",
        "No one in the documentation cohort was excluded.",
        "Documentation was stable in the baseline year (2023).",
        "No study among the five papers we reviewed reported documentation time.",
    ],
)
def test_specific_observations_are_not_absolute_novelty_claims(text):
    _, report = inspect(text, body=text)
    assert not report["findings"]


def test_embedded_ui_tokens_cannot_join_distinct_words():
    draft, report = inspect("No[Copy link]change in documentation time.")
    (issue,) = report["findings"]
    assert issue["severity"] == "warning" and issue["repair"] is None
    with pytest.raises(ValueError):
        assurance.apply_repair(draft, {**issue, "repair": {"before": "[Copy link]", "after": ""}})


def test_hook_containing_measurements_requires_manual_review():
    _, report = inspect("Imagine a world with only 10% less paperwork! " + BODY)
    assert sorted(item["category"] for item in report["findings"]) == [
        "measurement mismatch",
        "style",
    ]
    assert all(
        item["severity"] == "warning" and item["repair"] is None for item in report["findings"]
    )


@pytest.mark.parametrize(
    "gap",
    [
        "No Study Anywhere has evaluated the output (in our sample, the metric is low).",
        "Research on this outcome is entirely unexplored worldwide.",
        "No researcher has ever tested this hypothesis.",
    ],
)
def test_global_quantifiers_are_flagged_even_with_a_nearby_qualifier(gap):
    _, report = inspect(gaps=[gap])
    assert report["warnings"] and report["findings"][0]["category"] == "gap scope"
