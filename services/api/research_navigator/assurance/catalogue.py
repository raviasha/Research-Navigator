"""T43–44. Immutable catalogue and adapters for existing gate and audit decisions."""

from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ..models.gateway import digest
from ..workflow.store import now
from . import policy

ROOT = Path(__file__).resolve().parents[4]
API = Path(__file__).resolve().parents[1]


class Rule(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    id: str = Field(pattern=r"^RA-\d{3}$")
    version: str = Field(default="1.0.0", pattern=r"^\d+\.\d+\.\d+$")
    status: Literal["draft", "active", "revised", "retired"] = "active"
    name: str
    stages: tuple[str, ...]
    kind: Literal["deterministic", "model-assisted", "hybrid", "human review"]
    severity: Literal["mandatory", "review", "experimental"]
    action: str
    evidence: str
    implementation: str
    test: str
    rationale: str
    owner: str = "Research assurance"
    depends: tuple[str, ...] = ()
    evaluation: str = "Controlled checks only. Independent effect unmeasured."
    history: str = "1.0.0 · first registered in M31–M33"


def spec(n, name, stages, kind, severity, action, evidence, reference, test, why, *deps):
    return Rule(
        id=f"RA-{n:03}",
        name=name,
        stages=tuple(stages.split()),
        kind=kind,
        severity=severity,
        action=action,
        evidence=evidence,
        implementation=reference,
        test="tests/" + test + ".py",
        rationale=why,
        depends=tuple(f"RA-{x:03}" for x in deps),
    )


D = "deterministic"
H = "hybrid"
M = "model-assisted"
_DEFINITIONS = (
    spec(
        1,
        "Source identity",
        "ingest gateA",
        H,
        "mandatory",
        "Resolve or exclude",
        "Source version and resolution",
        "evidence/registry.py:resolved",
        "integration/test_corpus",
        "An identifier alone cannot verify the edition.",
    ),
    spec(
        2,
        "Passage and quotation",
        "synthesis",
        D,
        "mandatory",
        "Block invalid citation",
        "Claim, locator and exact excerpt",
        "evidence/synthesis.py:_draft",
        "integration/test_synthesis",
        "Quoted evidence must exist in the selected source.",
        1,
    ),
    spec(
        3,
        "Mechanistic coherence",
        "audit verify",
        M,
        "review",
        "Review the inference",
        "Coherence verdict and cited passages",
        "assurance/auditors.py:checked_items",
        "seismic/test_intent",
        "A citation can be correct while the inference is unsupported.",
        2,
    ),
    spec(
        4,
        "Scoped numerical consistency",
        "graph rules gateB",
        H,
        "mandatory",
        "Hold translation or resolve conflict",
        "Held translations, reviewed constraints and solver result",
        "assurance/rules.py:solve",
        "seismic/test_m30",
        "Compare estimates only under the same reviewed conditions.",
    ),
    spec(
        5,
        "Counterevidence and limits",
        "synthesis audit verify",
        H,
        "review",
        "Investigate omitted evidence",
        "Contrary links, limitations and reviewer findings",
        "assurance/structural.py:structural",
        "seismic/test_intent",
        "Omitted qualifications can change the conclusion.",
        2,
    ),
    spec(
        6,
        "Experimental provenance",
        "experiment",
        H,
        "mandatory",
        "Withhold unreviewed evidence",
        "Plan, bound receipt and reviewer decision",
        "workflow/experiment.py:reviewed",
        "seismic/test_m25",
        "A recorded run does not imply evidence admission.",
    ),
    spec(
        7,
        "Current audit and sign-off",
        "audit gateC",
        D,
        "mandatory",
        "Block sign-off",
        "Current audit records, dispositions and approvals",
        "workflow/project.py:gate",
        "integration/test_signoff",
        "Incomplete checks must remain visible.",
        3,
        8,
        9,
    ),
    spec(
        8,
        "Forensic style",
        "audit verify",
        H,
        "review",
        "Inspect proposed repair",
        "Style verdict and target version",
        "assurance/style_review.py:convert",
        "seismic/test_m18",
        "Editing prose can erase a scientific qualification.",
    ),
    spec(
        9,
        "Evidence topology",
        "audit verify",
        H,
        "review",
        "Reconnect citations or revise",
        "Support edges, structural findings and topology judge",
        "assurance/structural.py:structural",
        "integration/test_audit_context",
        "A disconnected citation or circular premise cannot support an inference.",
    ),
    spec(
        10,
        "Scoped hypothesis and falsifier",
        "synthesis",
        H,
        "review",
        "Check controls and refutation",
        "Gap links, test and evaluator design",
        "workflow/opportunity.py:inspect",
        "seismic/test_m28",
        "An unresolved comparison needs a measurable way to disprove it.",
        2,
    ),
    spec(
        11,
        "Discovery feasibility",
        "discovery",
        H,
        "review",
        "Review source and resource holds",
        "Discovery status and dataset availability",
        "discovery.py:analysis",
        "integration/test_discovery",
        "Literature leads require source review and feasible data.",
    ),
    spec(
        12,
        "Measurement challenge",
        "comparison hypothesis_trial",
        D,
        "experimental",
        "Recheck metric and units",
        "Statement and evidence sentence",
        "assurance/metrics.py:compare",
        "seismic/test_comparison",
        "A matched number can refer to another metric.",
    ),
    spec(
        13,
        "Novelty challenge",
        "comparison hypothesis_trial",
        D,
        "experimental",
        "Narrow the search claim",
        "Proposed gap and search scope",
        "assurance/structural.py:_unscoped",
        "seismic/test_comparison",
        "Bound novelty to the inspected literature.",
    ),
    spec(
        14,
        "Citation challenge",
        "comparison hypothesis_trial",
        D,
        "experimental",
        "Repair evidence anchor",
        "Source ID and quoted text",
        "evaluation/comparison.py:anchor",
        "seismic/test_comparison",
        "Check a proposed citation before the final revision.",
    ),
    spec(
        15,
        "Manuscript links",
        "manuscript",
        H,
        "review",
        "Inspect flagged statements",
        "Versioned claims and linked evidence",
        "manuscript.py:_inspect",
        "integration/test_manuscript",
        "A published claim needs independent evidence.",
    ),
    spec(
        16,
        "Matrix coverage",
        "matrix",
        D,
        "mandatory",
        "Repair evidence row",
        "Claim identifiers and passage locators",
        "evidence/matrix.py:matrix",
        "integration/test_synthesis",
        "Alignment requires traceable source rows.",
    ),
    spec(
        17,
        "Claim-specific correction",
        "synthesis",
        H,
        "review",
        "Review retained or proposed wording",
        "Targeted requests and reassessment",
        "workflow/correction.py:run",
        "seismic/test_m29",
        "Protect earlier supported details during revision.",
        2,
    ),
    spec(
        18,
        "Plan clarification",
        "hypothesis_trial synthesis",
        "hybrid",
        "review",
        "Request missing fields once",
        "Original questions and additions. Study adapter in evaluation/hypotheses.py:clarify",
        "workflow/team.py:plan",
        "seismic/test_m34",
        "Preserve usable content and stop if unresolved.",
    ).model_copy(
        update={
            "history": "1.0.0 · M34",
            "evaluation": "Isolated hypothesis comparison. Human review pending.",
        }
    ),
    spec(
        19,
        "Statement and conclusion",
        "hypothesis_trial synthesis",
        "deterministic",
        "review",
        "Inspect possible restatement",
        "Statement, supported conclusion and passages. Team check in assurance/catalogue.py:_outcome",
        "evaluation/hypotheses.py:feedback",
        "seismic/test_m34",
        "Check the supported conclusion separately from a conjecture.",
    ).model_copy(
        update={
            "history": "1.0.0 · M34",
            "evaluation": "Isolated hypothesis comparison. Human review pending.",
        }
    ),
    spec(
        20,
        "Blind hypothesis grading",
        "hypothesis_trial",
        "model-assisted",
        "experimental",
        "Review provisional scores",
        "Two isolated ratings and reasons",
        "evaluation/hypotheses.py:assess",
        "seismic/test_m34",
        "Measure six dimensions without disclosing workflow identity.",
    ).model_copy(
        update={
            "history": "1.0.0 · M34",
            "evaluation": "Isolated hypothesis comparison. Human review pending.",
        }
    ),
    spec(
        21,
        "Matched rule removal",
        "hypothesis_trial",
        "deterministic",
        "experimental",
        "Compare each omission",
        "Shared draft, enabled checks and paired scores",
        "evaluation/hypotheses.py:summary",
        "seismic/test_m34",
        "Untriggered rules have no demonstrated incremental benefit.",
    ).model_copy(
        update={
            "history": "1.0.0 · M34",
            "evaluation": "Isolated hypothesis comparison. Human review pending.",
        }
    ),
    spec(
        22,
        "Directional prediction and falsifier",
        "hypothesis_trial",
        "deterministic",
        "experimental",
        "Ask for a refuting condition",
        "Hypothesis wording and falsifier",
        "evaluation/hypotheses.py:feedback",
        "seismic/test_m34",
        "Lexical cues can suggest a question but cannot certify a design.",
    ).model_copy(
        update={
            "history": "1.0.0 · M34",
            "evaluation": "Isolated hypothesis comparison. Human review pending.",
        }
    ),
    spec(
        23,
        "Rival explanation",
        "synthesis hypothesis_trial",
        H,
        "review",
        "Review with the researcher before endorsing a hypothesis",
        "Alternative mechanism and prediction under control",
        "workflow/uncertainty.py:issues",
        "seismic/test_m35",
        "Ask what else could explain the observation.",
    ).model_copy(
        update={
            "history": "1.0.0 · M35",
            "evaluation": "M35 matched feedback omission. Blinded model grades only.",
        }
    ),
    spec(
        24,
        "Confounding and control",
        "synthesis hypothesis_trial",
        H,
        "review",
        "Review with the researcher before endorsing a hypothesis",
        "Variable, bias pathway and matched control",
        "workflow/uncertainty.py:issues",
        "seismic/test_m35",
        "Expose how an apparent effect could change interpretation.",
    ).model_copy(
        update={
            "history": "1.0.0 · M35",
            "evaluation": "M35 matched feedback omission. Blinded model grades only.",
        }
    ),
    spec(
        25,
        "Minimal discriminating experiment",
        "synthesis hypothesis_trial",
        H,
        "review",
        "Review with the researcher before endorsing a hypothesis",
        "Matched pilot, endpoint, distinct predictions, decision and resources",
        "workflow/uncertainty.py:issues",
        "seismic/test_m35",
        "Prefer the smallest informative comparison. Require a researcher to assess ambiguity.",
    ).model_copy(
        update={
            "history": "1.0.0 · M35",
            "evaluation": "M35 matched feedback omission. Blinded model grades only.",
        }
    ),
    spec(
        26,
        "Criticism decisions",
        "synthesis hypothesis_trial",
        H,
        "review",
        "Inspect the criticism and the evidence",
        "Every note and located response or source rebuttal",
        "workflow/response_review.py:validate",
        "seismic/test_m36",
        "Missing evidence stays unresolved.",
    ).model_copy(
        update={
            "history": "1.0.0 · M36",
            "evaluation": "Fresh topic comparison. Model assessment only.",
        }
    ),
    spec(
        27,
        "Fresh response verification",
        "synthesis hypothesis_trial",
        H,
        "review",
        "Inspect the criticism and the evidence",
        "Frozen proposal, source text and independent critique assessment",
        "workflow/response_review.py:verify",
        "seismic/test_m36",
        "Check the substance outside the writing context.",
    ).model_copy(
        update={
            "history": "1.0.0 · M36",
            "evaluation": "Fresh topic comparison. Model assessment only.",
        }
    ),
    spec(
        28,
        "Preserve qualifications",
        "synthesis hypothesis_trial",
        H,
        "review",
        "Inspect the criticism and the evidence",
        "Prior and edited fields, losses and fresh assessment",
        "workflow/response_review.py:merge",
        "seismic/test_m36",
        "Restore lost conditions without discarding unrelated gains.",
    ).model_copy(
        update={
            "history": "1.0.0 · M36",
            "evaluation": "Fresh topic comparison. Model assessment only.",
        }
    ),
    spec(
        29,
        "Matched fresh-topic evaluation",
        "hypothesis_trial",
        H,
        "experimental",
        "Inspect the criticism and the evidence",
        "Fresh corpus digest, frozen rubric and blind ratings",
        "evaluation/hypothesis_trial.py:protocol",
        "seismic/test_m36",
        "Compare all planned cases and disclose incomplete work.",
    ).model_copy(
        update={
            "history": "1.0.0 · M36",
            "evaluation": "Fresh topic comparison. Model assessment only.",
        }
    ),
    spec(
        30,
        "Simulated researcher dialogue",
        "researcher_trial",
        H,
        "experimental",
        "Review the transcript before relying on the proposal",
        "Public abstract pair and frozen question",
        "evaluation/researcher.py:dialogue",
        "seismic/test_m37",
        "Five questions, prior responses and final concerns remain advisory.",
    ).model_copy(
        update={
            "history": "1.0.0 · M37",
            "evaluation": "Simulated review only. Human assessment pending.",
        }
    ),
    spec(
        31,
        "Answer evidence check",
        "researcher_trial",
        H,
        "experimental",
        "Review the transcript before relying on the proposal",
        "Public abstract pair and frozen question",
        "evaluation/researcher.py:anchored",
        "seismic/test_m37",
        "Check the excerpt in its named source. A match cannot establish entailment.",
    ).model_copy(
        update={
            "history": "1.0.0 · M37",
            "evaluation": "Simulated review only. Human assessment pending.",
        }
    ),
    spec(
        32,
        "Matched reviewer comparison",
        "researcher_trial",
        H,
        "experimental",
        "Review the transcript before relying on the proposal",
        "Public abstract pair and frozen question",
        "evaluation/researcher_trial.py:design",
        "seismic/test_m37",
        "Shared draft, two reviewer models, blind scoring and two single prompts.",
    ).model_copy(
        update={
            "history": "1.0.0 · M37",
            "evaluation": "Simulated review only. Human assessment pending.",
        }
    ),
    spec(
        33,
        "Targeted objection revision",
        "objections synthesis",
        H,
        "review",
        "Inspect the decision before recommendation",
        "Source passages, original, proposed correction and independent assessment",
        "workflow/objections.py:resolve",
        "seismic/test_m38",
        "Change only selected fields and check the new excerpt against the current draft.",
    ).model_copy(
        update={
            "history": "1.0.0 · M38",
            "evaluation": "Matched four-way comparison. Human ratings pending.",
        }
    ),
    spec(
        34,
        "Evidence-backed defense",
        "objections synthesis",
        H,
        "review",
        "Inspect the decision before recommendation",
        "Source passages, original, proposed correction and independent assessment",
        "workflow/objections.py:decide",
        "seismic/test_m38",
        "Require a fresh assessment and exact source evidence before defending a claim.",
    ).model_copy(
        update={
            "history": "1.0.0 · M38",
            "evaluation": "Matched four-way comparison. Human ratings pending.",
        }
    ),
    spec(
        35,
        "Request missing literature",
        "objections synthesis",
        H,
        "review",
        "Inspect the decision before recommendation",
        "Source passages, original, proposed correction and independent assessment",
        "workflow/objections.py:decide",
        "seismic/test_m38",
        "Retain a searchable evidence request without performing an external lookup.",
    ).model_copy(
        update={
            "history": "1.0.0 · M38",
            "evaluation": "Matched four-way comparison. Human ratings pending.",
        }
    ),
    spec(
        36,
        "Escalate unresolved decisions",
        "objections synthesis",
        H,
        "review",
        "Inspect the decision before recommendation",
        "Source passages, original, proposed correction and independent assessment",
        "workflow/objections.py:bind",
        "seismic/test_m38",
        "Require human review for unsupported or ambiguous responses. Keep recommendations on hold.",
    ).model_copy(
        update={
            "history": "1.0.0 · M38",
            "evaluation": "Matched four-way comparison. Human ratings pending.",
        }
    ),
    spec(
        37,
        "Adaptive evidence search",
        "adaptive synthesis",
        D,
        "review",
        "Check sources and model identities",
        "Frozen extracts, question identifiers and model receipts",
        "evidence/adaptive.py:retrieve",
        "seismic/test_m39",
        "Search reviewed passages for unresolved questions. A lexical match remains a lead.",
    ).model_copy(
        update={
            "history": "1.0.0 · M39",
            "evaluation": "Independent model evaluation is distinct from human assessment.",
        }
    ),
    spec(
        38,
        "Matched evidence snapshot",
        "adaptive",
        D,
        "experimental",
        "Check sources and model identities",
        "Frozen extracts, question identifiers and model receipts",
        "evaluation/adaptive_trial.py:frozen",
        "seismic/test_m39",
        "Give all arms identical extracts. Refuse changes to frozen evidence.",
    ).model_copy(
        update={
            "history": "1.0.0 · M39",
            "evaluation": "Independent model evaluation is distinct from human assessment.",
        }
    ),
    spec(
        39,
        "Separate blinded evaluator",
        "adaptive",
        D,
        "experimental",
        "Check sources and model identities",
        "Frozen extracts, question identifiers and model receipts",
        "evaluation/adaptive_trial.py:validate_role",
        "seismic/test_m39",
        "Require an evaluator outside both author models and exclude labels and history from grades.",
    ).model_copy(
        update={
            "history": "1.0.0 · M39",
            "evaluation": "Independent model evaluation is distinct from human assessment.",
        }
    ),
    spec(
        40,
        "Mini author and checker",
        "funding",
        D,
        "experimental",
        "Inspect the isolated comparison",
        "Fixed sources, role receipts and assessment history",
        "evaluation/funding.py:validate_role",
        "seismic/test_m40",
        "Only mini writes, revises and checks the drafts. Astra questions and evaluates.",
    ).model_copy(
        update={
            "history": "1.0.0 · M40",
            "evaluation": "Model simulation only. Human evaluation remains separate.",
        }
    ),
    spec(
        41,
        "Inspect every supplemental extract",
        "funding",
        H,
        "experimental",
        "Inspect the isolated comparison",
        "Fixed sources, role receipts and assessment history",
        "evaluation/funding.py:read",
        "seismic/test_m40",
        "Require a response for each extract. Exclude unlocated quotes from review notes.",
    ).model_copy(
        update={
            "history": "1.0.0 · M40",
            "evaluation": "Model simulation only. Human evaluation remains separate.",
        }
    ),
    spec(
        42,
        "Bounded researcher follow-up",
        "funding",
        H,
        "experimental",
        "Inspect the isolated comparison",
        "Fixed sources, role receipts and assessment history",
        "evaluation/funding.py:run",
        "seismic/test_m40",
        "Revisit remaining issues once. Recheck the combined draft and preserve unresolved concerns.",
    ).model_copy(
        update={
            "history": "1.0.0 · M40",
            "evaluation": "Model simulation only. Human evaluation remains separate.",
        }
    ),
    spec(
        43,
        "Blind funding comparison",
        "funding",
        H,
        "experimental",
        "Inspect the isolated comparison",
        "Fixed sources, role receipts and assessment history",
        "evaluation/funding.py:judge",
        "seismic/test_m40",
        "Score frozen proposals separately, then compare both presentation orders. Preserve split votes and ties.",
    ).model_copy(
        update={
            "history": "1.0.0 · M40",
            "evaluation": "Model simulation only. Human evaluation remains separate.",
        }
    ),
    spec(
        44,
        "Check one objection at a time",
        "repair",
        H,
        "experimental",
        "Inspect revision history",
        "Original proposal, challenges, per-field changes and review receipts",
        "workflow/repair.py:verify",
        "seismic/test_m41",
        "Validate an exact candidate excerpt or a direct source rebuttal. Keep unsupported responses open.",
    ).model_copy(
        update={
            "history": "1.0.0 · M41",
            "evaluation": "Isolated comparison only. Human review required.",
        }
    ),
    spec(
        45,
        "Identify lost evidence",
        "repair",
        H,
        "experimental",
        "Inspect revision history",
        "Original proposal, challenges, per-field changes and review receipts",
        "workflow/repair.py:verify",
        "seismic/test_m41",
        "Request the missing excerpt and reason for changed fields. Even an unverified loss flag triggers caution.",
    ).model_copy(
        update={
            "history": "1.0.0 · M41",
            "evaluation": "Isolated comparison only. Human review required.",
        }
    ),
    spec(
        46,
        "Repair before rollback",
        "repair",
        H,
        "experimental",
        "Inspect revision history",
        "Original proposal, challenges, per-field changes and review receipts",
        "workflow/repair.py:resolve",
        "seismic/test_m41",
        "Retry only disputed fields once. Reassess the combined proposal and restore unsafe changes. No sign-off.",
    ).model_copy(
        update={
            "history": "1.0.0 · M41",
            "evaluation": "Isolated comparison only. Human review required.",
        }
    ),
    spec(
        47,
        "Preserve distinct drafts",
        "retrospective",
        D,
        "experimental",
        "Inspect revision audit",
        "Frozen versions and blinded scores",
        "evaluation/retrospective.py:collect",
        "seismic/test_m42",
        "Keep original and retained identities. Count identical retries once.",
    ).model_copy(
        update={"history": "1.0.0 · M42", "evaluation": "Retrospective only. No human sign-off."}
    ),
    spec(
        48,
        "Blind revision scoring",
        "retrospective",
        H,
        "experimental",
        "Inspect revision audit",
        "Frozen versions and blinded scores",
        "evaluation/retrospective.py:run",
        "seismic/test_m42",
        "Freeze M41 evidence. Send no roles or earlier scores. Require two fresh Astra grades per distinct text.",
    ).model_copy(
        update={"history": "1.0.0 · M42", "evaluation": "Retrospective only. No human sign-off."}
    ),
    spec(
        49,
        "Weight topics equally",
        "retrospective",
        D,
        "experimental",
        "Inspect revision audit",
        "Frozen versions and blinded scores",
        "evaluation/retrospective.py:compare",
        "seismic/test_m42",
        "Compare the mean of discarded alternatives with the retained proposal per topic. No automatic promotion.",
    ).model_copy(
        update={"history": "1.0.0 · M42", "evaluation": "Retrospective only. No human sign-off."}
    ),
    spec(
        50,
        "Separate evidence blocks from warnings",
        "alternatives",
        H,
        "experimental",
        "Review competing proposals",
        "Frozen proposals and evidence",
        "workflow/alternatives.py:inspect",
        "seismic/test_m43",
        "Block evidence conflicts and failed checks. Preserve scope and loss concerns for human review.",
    ).model_copy(
        update={"history": "1.0.0 · M43", "evaluation": "Provisional research comparison only."}
    ),
    spec(
        51,
        "Compare before rollback",
        "alternatives",
        H,
        "experimental",
        "Review competing proposals",
        "Frozen proposals and evidence",
        "workflow/alternatives.py:select",
        "seismic/test_m43",
        "Compare eligible proposals in both orders with mini before blind Astra grading.",
    ).model_copy(
        update={"history": "1.0.0 · M43", "evaluation": "Provisional research comparison only."}
    ),
    spec(
        52,
        "Avoid repeated hypotheses",
        "alternatives",
        D,
        "experimental",
        "Review competing proposals",
        "Frozen proposals and evidence",
        "workflow/alternatives.py:similar",
        "seismic/test_m43",
        "Request a rival explanation and suppress repeated hypothesis and test text.",
    ).model_copy(
        update={"history": "1.0.0 · M43", "evaluation": "Provisional research comparison only."}
    ),
    spec(
        53,
        "Show competing proposals",
        "alternatives",
        H,
        "experimental",
        "Review competing proposals",
        "Frozen proposals and evidence",
        "workflow/alternatives.py:resolve",
        "seismic/test_m43",
        "Present strengths, limitations, warnings and passages to a researcher. Keep preferences separate from approval.",
    ).model_copy(
        update={"history": "1.0.0 · M43", "evaluation": "Provisional research comparison only."}
    ),
    spec(
        54,
        "Require direct conflict evidence",
        "claim_review",
        H,
        "experimental",
        "Inspect claim decisions",
        "Proposal fields, excerpts and review receipts",
        "workflow/claims_review.py:inspect",
        "seismic/test_m44",
        "Locate the exact assertion and source text and independently recheck the conflict before a model-based veto.",
    ).model_copy(
        update={
            "history": "1.0.0 · M44",
            "evaluation": "No model judgment substitutes for sign-off.",
        }
    ),
    spec(
        55,
        "Request missing evidence",
        "claim_review",
        H,
        "experimental",
        "Inspect claim decisions",
        "Proposal fields, excerpts and review receipts",
        "workflow/claims_review.py:inspect",
        "seismic/test_m44",
        "Ask for support or narrower wording when factual support is incomplete. Keep the question open.",
    ).model_copy(
        update={
            "history": "1.0.0 · M44",
            "evaluation": "No model judgment substitutes for sign-off.",
        }
    ),
    spec(
        56,
        "Preserve testable predictions",
        "claim_review",
        H,
        "experimental",
        "Inspect claim decisions",
        "Proposal fields, excerpts and review receipts",
        "workflow/claims_review.py:inspect",
        "seismic/test_m44",
        "A proposed experiment may be new. Missing results alone cannot reject it. Preserve structural checks.",
    ).model_copy(
        update={
            "history": "1.0.0 · M44",
            "evaluation": "No model judgment substitutes for sign-off.",
        }
    ),
    spec(
        57,
        "Protect the literature summary",
        "screening",
        D,
        "experimental",
        "Inspect proposal selection",
        "Protected fields, isolated ratings and dimension changes",
        "evaluation/screening.py:editable",
        "seismic/test_m45",
        "Keep the original conclusion, question and located quotations fixed through both rounds.",
    ).model_copy(
        update={"history": "1.0.0 · M45", "evaluation": "Research preferences do not sign gates."}
    ),
    spec(
        58,
        "Grade one draft at a time",
        "screening",
        H,
        "experimental",
        "Inspect proposal selection",
        "Protected fields, isolated ratings and dimension changes",
        "evaluation/screening.py:screen",
        "seismic/test_m45",
        "Use two independent mini ratings per distinct proposal per topic and isolate Astra grading.",
    ).model_copy(
        update={"history": "1.0.0 · M45", "evaluation": "Research preferences do not sign gates."}
    ),
    spec(
        59,
        "Require a measurable gain",
        "screening",
        D,
        "experimental",
        "Inspect proposal selection",
        "Protected fields, isolated ratings and dimension changes",
        "evaluation/screening.py:choose",
        "seismic/test_m45",
        "Only replace a draft if at least one dimension improves without any dimension falling against each alternative.",
    ).model_copy(
        update={"history": "1.0.0 · M45", "evaluation": "Research preferences do not sign gates."}
    ),
    spec(
        60,
        "Reserve tradeoffs for researchers",
        "screening",
        H,
        "experimental",
        "Inspect proposal selection",
        "Protected fields, isolated ratings and dimension changes",
        "evaluation/screening.py:choose",
        "seismic/test_m45",
        "Display score differences, preserve competing drafts and leave the final preference to a researcher.",
    ).model_copy(
        update={"history": "1.0.0 · M45", "evaluation": "Research preferences do not sign gates."}
    ),
    spec(
        61,
        "Require evidence for full credit",
        "guided",
        H,
        "experimental",
        "Review revised hypothesis",
        "Exact spans, missing fields and guided questions",
        "evaluation/guided.py:calibrate",
        "seismic/test_m46",
        "Limit unsupported internal top marks and retain raw marks.",
    ).model_copy(update={"history": "1.0.0 · M46"}),
    spec(
        62,
        "Extract a falsifiable prediction",
        "guided",
        H,
        "experimental",
        "Review revised hypothesis",
        "Exact spans, missing fields and guided questions",
        "evaluation/guided.py:missing",
        "seismic/test_m46",
        "Check comparator, outcome, directional language and refutation against exact draft spans.",
    ).model_copy(update={"history": "1.0.0 · M46"}),
    spec(
        63,
        "Select an exact source sentence",
        "guided",
        D,
        "experimental",
        "Review revised hypothesis",
        "Exact spans, missing fields and guided questions",
        "evaluation/guided.py:expand",
        "seismic/test_m46",
        "Repair missing quotes by source-specific sentence ID. Review meaning separately.",
    ).model_copy(update={"history": "1.0.0 · M46"}),
    spec(
        64,
        "Guide competing research decisions",
        "guided",
        H,
        "experimental",
        "Review revised hypothesis",
        "Exact spans, missing fields and guided questions",
        "evaluation/guided.py:questions",
        "seismic/test_m46",
        "Compare proposals and record answers and rationale locally without approval or score changes.",
    ).model_copy(update={"history": "1.0.0 · M46"}),
)


# Historical protocols retain their own frozen selectors. Current dispatch excludes them.
RULES = tuple(
    r.model_copy(
        update={
            "status": "retired",
            "version": "2.0.0",
            "history": "M48 · historical comparisons only",
        }
    )
    if policy.ROLE[r.id] == "Retire"
    else r.model_copy(update={"version": "1.1.0", "history": "M48 · current review evidence"})
    if r.id in {"RA-026", "RA-027", "RA-028", "RA-033", "RA-034", "RA-035", "RA-036", "RA-037"}
    else r
    for r in _DEFINITIONS
)

CONTRACTS = {
    "guided": "Grounded review and researcher questions",
    "screening": "Review isolated grades and tradeoffs",
    "claim_review": "Field-level claims, predictions and exact passages",
    "alternatives": "Candidate integrity and two-order comparison",
    "retrospective": "Distinct proposals and paired grades",
    "repair": "Isolated per-question assessment and targeted repair",
    "funding": "Matched mini proposals and counterbalanced Astra judgments",
    "adaptive": "Unresolved questions, evidence snapshot and role assignments",
    "objections": "Current objection, evidence, disposition and unresolved request",
    "researcher_trial": "Isolated public research simulation",
    "hypothesis_trial": "Two abstracts, research question, proposal and blinded assessments",
    "ingest": "Source[]",
    "matrix": "Matrix",
    "graph": "Graph",
    "rules": "Rule[]",
    "gateA": "Corpus approval",
    "gateB": "Evidence approval",
    "gateC": "Reviewed drafts and current audits",
    "synthesis": "Draft",
    "audit": "Frozen candidate and three judges",
    "verify": "Manuscript audit",
    "experiment": "Bound plan and receipt",
    "discovery": "Reviewed discovery report",
    "comparison": "Synthetic Answer",
    "manuscript": "Statement links",
}


@lru_cache(maxsize=1)
def _build():
    rows = [r.model_dump(mode="json") for r in RULES]
    ids = {r.id for r in RULES}
    if len(ids) != len(rows) or any(set(r.depends) - ids for r in RULES):
        raise ValueError("Invalid catalogue dependencies")
    if ids != policy.GROUP.keys() or ids != policy.ROLE.keys():
        raise ValueError("Unassigned assurance rule")
    for row in rows:
        row.update(role=policy.ROLE[row["id"]], group=policy.GROUP[row["id"]])
        if int(row["id"][-3:]) in (26, 27, 28, 33, 34, 35, 36, 37):
            row["reporting"] = "assurance/policy.py:assessment"
    paths = list((ROOT / "prompts").rglob("*.md")) + list(API.rglob("*.py"))
    files = {str(f.relative_to(ROOT)): digest(f.read_text()) for f in sorted(paths)}
    for row in rows:
        path = row["implementation"].partition(":")[0]
        row["code_hash"] = files["services/api/research_navigator/" + path]
        row["inputs"] = {stage: CONTRACTS[stage] for stage in row["stages"]}
        row["prompts"] = [
            key
            for key in files
            if key.startswith("prompts/")
            and (
                any(key.endswith("/" + n + ".md") for n in row["stages"])
                or ("audit" in row["stages"] and "/auditors/" in key)
            )
        ]
    data = {
        "schema": 1,
        "rules": rows,
        "files": files,
        "policy": "unknown requires review, mandatory failures block, no automatic approval",
    }
    return {**data, "hash": digest(data)}


def snapshot():
    return deepcopy(_build())


def pin(s, new=False):
    current = _build()
    key = current["hash"]
    saved = s.setdefault("assurance_catalogues", {})
    if not new and s.get("assurance_pin", key) != key:
        raise ValueError("The assurance catalogue changed. Start a new run.")
    if s.get("assurance_pin") == key and key not in saved:
        raise ValueError("Missing assurance catalogue snapshot")
    if key in saved and saved[key] != current:
        raise ValueError("Invalid assurance catalogue snapshot")
    if key not in saved:
        saved[key] = snapshot()
    s["assurance_pin"] = key
    return key


def applicable(stage):
    return [r for r in RULES if stage in r.stages and r.status == "active"]


def _outcome(r, s, stage, data):
    from ..evidence.registry import resolved
    from ..evidence.synthesis import validate
    from ..workflow.project import working_sources

    def test(ok, note):
        return ("pass" if ok else "fail", note)

    n = int(r.id[-3:])
    if n in (23, 24, 25):
        from ..workflow.uncertainty import issues

        notes = data.get("_uncertainty")
        if not notes:
            return "unknown", "No current uncertainty review. Inspect the hypothesis manually."
        issue = issues(notes).get(r.id)
        return (
            ("unknown", issue)
            if issue
            else (
                "pass",
                "Review fields present. Scientific assessment remains with the researcher.",
            )
        )
    if n == 18:
        questions = data.get("_team_questions")
        if not questions:
            return "not applicable", "No question plan in this step"
        return test(
            2 <= len(set(questions)) == len(questions) <= 5,
            "Plan completed after one clarification"
            if data.get("_clarified")
            else "Initial questions complete",
        )
    if n == 19:
        proposals = data.get("hypotheses", [])
        if not proposals:
            return "not applicable", "No hypothesis to compare"

        def norm(text):
            return " ".join(text.lower().split()).rstrip(".?!")

        if any(norm(c["text"]) == norm(x) for c in data.get("claims", []) for x in proposals):
            return "fail", "Proposed hypothesis repeated as a source conclusion. Review both."
        return (
            "unknown",
            "No literal duplication. Review whether the evidence supports each conclusion.",
        )
    if n == 1:
        docs = working_sources(s)
        return test(docs and all(resolved(d) for d in docs), "Source resolution in this version")
    if n in (2, 16):
        if n == 2 and not data.get("claims"):
            return "unknown", "No claim to verify"
        validate(stage, data, working_sources(s))
        return "pass", "Existing source validator accepted this artifact"
    if n == 4:
        if stage == "graph":
            if data.get("held_rules"):
                return "fail", "Held comparisons need a reviewer"
            return (
                ("unknown", "Awaiting translation approval")
                if data["rules"]
                else ("not applicable", "No numerical proposal")
            )
        logic = s["logic"]
        if not logic["rules"]:
            return "not applicable", "No approved numerical constraints"
        return test(not logic["result"]["blockers"], logic["result"]["status"])
    if n == 5:
        if stage == "synthesis":
            return (
                ("unknown", "Review limits and counterevidence with the judges")
                if data.get("limitations")
                else ("fail", "No limitations stated")
            )
        if any(f.get("category") in ("counterevidence", "gap scope") for f in data["findings"]):
            return "fail", "Review contrary evidence or scope"
        return "unknown", "Absence of a flag cannot certify completeness"
    if n in (3, 8, 9):
        role = {3: "coherence", 8: "style", 9: "topology"}[n]
        judge = next((a for a in data["audits"] if a["auditor"] == role), {})
        if not judge.get("complete") or judge.get("verdict") in (
            "insufficient",
            "incomplete",
            None,
        ):
            return "unknown", "Judge incomplete or evidence insufficient"
        if any(f.get("auditor") == role for f in data.get("findings", [])):
            return "fail", "Inspect recorded findings"
        return test(judge["verdict"] in ("pass", "supported"), judge["verdict"])
    if n == 6:
        from ..workflow.experiment import reviewed

        item = reviewed(s, data["node"])
        return test(
            item["decision"] in ("admit", "withhold"),
            "Provenance verified · decision to " + item["decision"],
        )
    if n == 7:
        if stage == "gateC":
            return test("gateC" in s["approvals"], "Gate C recorded")
        if not data.get("complete"):
            return "unknown", "Required audit missing"
        return test(not data["blockers"], "Audit prerequisites only. Sign-off is separate.")
    if n == 10:
        if not data.get("hypotheses"):
            return "not applicable", "No hypothesis proposed"
        design = data.get("_opportunity")
        if not design:
            return "unknown", "No matching design evaluation"
        return test(design["eligible"], "Reviewed comparison and falsifier")
    if n == 11:
        if not data or data.get("status") in (None, "pending", "unverified"):
            return "unknown", "Feasibility remains open"
        return test(data["status"] != "hold", "Resource screen · " + data["status"])
    if n == 15:
        if not data.get("links"):
            return "unknown", "No linked claims"
        return test(not data["findings"], "Linked claims only")
    if n == 17:
        d = data.get("_correction")
        if not d:
            return "not applicable", "No claim revision"
        return ("pass" if d["choice"] == "propose" else "unknown", d["reason"])
    return "unknown", "No reporting adapter available"


def run(s, stage, node, data, receipts, *, error=False, context=None, actor=None):
    """Record the existing validators' decisions. Never grant a workflow transition."""
    key = pin(s)
    inputs = context or {}
    rows = []
    refs = [
        {k: c[k] for k in ("id", "claim_id", "passage_id", "source_id", "locator") if k in c}
        for c in data.get("claims", []) + data.get("findings", []) + data.get("rows", [])
        if isinstance(c, dict)
    ]
    for judge in data.get("audits", []):
        refs.extend(
            {k: x[k] for k in ("id", "source_id", "locator") if k in x}
            for x in judge.get("evidence", [])
            if isinstance(x, dict)
        )
    for rule in applicable(stage):
        if rule.severity == "experimental":
            continue
        try:
            n = int(rule.id[-3:])
            if error:
                result, note = "unknown", "Attempt failed or superseded"
            elif n in (26, 27, 28) or 33 <= n <= 37:
                result, note = policy.assessment(n, data, inputs)
            else:
                result, note = _outcome(rule, s, stage, {**data, **inputs})
        except ValueError:
            result, note = "fail", "Validation failed. Inspect the evidence."
        except (KeyError, TypeError, IndexError, AttributeError):
            result, note = "unknown", "Evidence unavailable"
        rows.append(
            {
                "id": rule.id,
                "version": rule.version,
                "result": result,
                "reason": note,
                "action": rule.action if result in ("fail", "unknown") else "None",
                "severity": rule.severity,
            }
        )
    for rule in data.get("rules", []):
        refs.append({k: rule.get(k) for k in ("claim_id", "passage_id", "locator")})
    for held in data.get("held_rules", []):
        refs.append(
            {
                "id": held["id"],
                "passage_id": held["rule"]["passage_id"],
                "locator": held["rule"]["locator"],
            }
        )
    if stage in ("ingest", "gateA"):
        refs.extend(
            {"source_id": doc["id"], "version": doc.get("version")}
            for doc in s["sources"]
            if not doc.get("excluded")
        )
    event = {
        "issues": policy.issues(data, inputs) if stage == "synthesis" and not error else [],
        "run": s.get("run_id"),
        "pin": key,
        "stage": stage,
        "node": node,
        "at": now(),
        "actor": actor,
        "revision": s.get("revision", 0) + 1,
        "origin": ("local manuscript" if stage in ("verify", "manuscript") else s.get("mode")),
        "input_hash": digest([s.get("question"), inputs, [r.get("input_hash") for r in receipts]]),
        "output_hash": digest(data),
        "evidence": refs,
        "results": rows,
        "calls": [
            {
                k: r.get(k)
                for k in (
                    "id",
                    "task",
                    "model",
                    "provider",
                    "status",
                    "prompt_hash",
                    "input_hash",
                    "output_hash",
                    "cost",
                    "tokens",
                    "elapsed_ms",
                )
            }
            for r in receipts
        ],
    }
    s.setdefault("assurance_events", []).append(event)
    return rows


def require(s, stage, rule_id):
    """Bind a mandatory transition to the installed, pinned implementation."""
    pin(s)
    rule = next((r for r in applicable(stage) if r.id == rule_id), None)
    if not rule or rule.severity != "mandatory":
        raise ValueError("Mandatory assurance rule unavailable")
    return rule


def gate_ready(s, stage):
    from ..workflow.graph import check, graph
    from ..workflow.project import ids
    from ..workflow.scheduler import _audit_candidate

    if stage == "gateA":
        rule = require(s, stage, "RA-001")
        check(
            _outcome(rule, s, stage, {})[0] == "pass",
            "Resolve or exclude each source before approval",
        )
    elif stage == "gateB":
        rule = require(s, stage, "RA-004")
        check(
            s["logic"] and _outcome(rule, s, stage, {})[0] in ("pass", "not applicable"),
            "Review rules and resolve all solver findings",
        )
    elif stage == "gateC":
        rule = require(s, stage, "RA-007")
        check(ids(s, "audit"), "Required audit missing")
        for key in ids(s, "audit"):
            data = s["results"][key]
            check(
                _outcome(rule, s, "audit", data)[0] == "pass" and not data.get("fixture"),
                "Incomplete audit or critical finding",
            )
            draft = s["results"][next(graph(s).predecessors(key))]
            expected = digest(_audit_candidate(s, draft))
            roles = data.get("audits", [])
            check(
                len(roles) == 3
                and {r.get("auditor") for r in roles} == {"coherence", "style", "topology"}
                and data.get("candidate_hash") == expected
                and isinstance(data.get("evidence_hash"), str)
                and data["evidence_hash"].strip()
                and all(
                    r.get("complete")
                    and r.get("candidate_hash") == expected
                    and r.get("evidence_hash") == data.get("evidence_hash")
                    for r in roles
                ),
                "Review all three auditors on the current candidate",
            )


def solve(s, checked):
    from .rules import solve as run_solver

    require(s, "rules", "RA-004")
    return run_solver(checked)
