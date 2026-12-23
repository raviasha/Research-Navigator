# Seismic requirements and evidence

[Original sponsor statement](reference/Seismic.md) · [Full requirements and owners](requirements.md) · [Original intent review](seismic-review.md) · [Acceptance procedures](acceptance.md) · [Six-check record](verification.md)

The sponsor's objective is a collaborative visual workflow for deep literature synthesis and research-gap analysis. The meaningful outcome is a defensible section and a bounded question that researchers can trace to their sources. Reproduction, paper verification, hypothesis ranking and pilots are extensions. They cannot substitute for the synthesis workflow.

**How to read this matrix.** S01–S08 map the objective and three technical requirements to the team's workstreams. I01–I09 are engineering fixes to the nine failed review probes. M14-A–C describe the interactive experience. P1-01–06 are the team's separate assurance commitments. A linked test specifies what to run. A controlled pass provides no live model, independent network or human-review certification.

**Review in the app** · Open **Release → Requirements traceability**. Search an ID, term or filename, then expand the row. The [reader](../apps/web/src/Traceability.tsx) uses this Markdown file at build time. Rebuild after changing the register. [Offline verification results](verification/m13-m14.md) record the scope and remaining checks.

## Sponsor requirements

| Original clause | Work to demonstrate | Trace IDs | Reviewer can verify |
| --- | --- | --- | --- |
| Objective | Two people can inspect a synthesis and identify what the papers leave unresolved. | S01–04, S07–08 | Editable workflow, recorded benchmark and open package. Independent quality assessment remains open. |
| 1 • Weave | Run all five operations and inspect an intermediate artifact. Correct a claim and see the effects. | W01–16, M14-A–C | T02–04, T06–08 and T25. The evidence graph never schedules tasks. |
| 2 • Routing | Assign a frontier model to tension analysis, a specialist to structured reasoning and a local model to private material. | S05, A01–03 | T05, T24. Independent network capture remains open. |
| 3 • Coherence | Test the thesis against the reviewed mechanisms and counterevidence. | A04–05, I01–04 | T23–24, including abstention and conflicting passages. |
| 3 • Style | Detect rhetorical hooks, stock contrasts and pasted controls. Protect scientific meaning during repairs. | A06, I05–06, I08–09 | T23–24. Safe deletions are proposed for review. Rewriting claims requires a researcher. |
| 3 • Topology | Detect broken evidence paths, unclosed premises and citation conflicts. | A07–08, I07, M14-A | T07, T23–25. A connected graph still needs semantic review. |

The numbers in parentheses refer to the owner's original Seismic text. The [Revision 4 mapping](requirements.md#sponsor-obligations) carries the original line numbers and owners.

| ID | Required capability | Implementation | Executable check | Evidence and limits |
| --- | --- | --- | --- | --- |
| S01 | (1) Construct, change and execute a visual DAG with branching and merging. | [`apps/web/src/Canvas.tsx`](../apps/web/src/Canvas.tsx) [`services/api/research_navigator/workflow/graph.py`](../services/api/research_navigator/workflow/graph.py) | [`tests/e2e/canvas.spec.ts`](../tests/e2e/canvas.spec.ts) [`tests/integration/test_workflow.py`](../tests/integration/test_workflow.py) | Cycles and routes bypassing review must fail. |
| S02 | (1) Expose Corpus Ingestion, Theoretical Alignment Matrix, Knowledge Graph Extraction, Adversarial Stress-Testing and Section Synthesis. | [`services/api/research_navigator/workflow/scheduler.py`](../services/api/research_navigator/workflow/scheduler.py) [`apps/web/src/Evidence.tsx`](../apps/web/src/Evidence.tsx) [`services/api/research_navigator/evidence/synthesis.py`](../services/api/research_navigator/evidence/synthesis.py) [`services/api/research_navigator/workflow/team.py`](../services/api/research_navigator/workflow/team.py) [`services/api/research_navigator/workflow/uncertainty.py`](../services/api/research_navigator/workflow/uncertainty.py) [`services/api/research_navigator/workflow/response_review.py`](../services/api/research_navigator/workflow/response_review.py) [`services/api/research_navigator/evidence/adaptive.py`](../services/api/research_navigator/evidence/adaptive.py) [`services/api/research_navigator/evaluation/funding.py`](../services/api/research_navigator/evaluation/funding.py) | [`tests/e2e/evidence.spec.ts`](../tests/e2e/evidence.spec.ts) [`tests/integration/test_synthesis.py`](../tests/integration/test_synthesis.py) [`tests/seismic/test_m15.py`](../tests/seismic/test_m15.py) [`tests/seismic/test_m34.py`](../tests/seismic/test_m34.py) [`tests/seismic/test_m35.py`](../tests/seismic/test_m35.py) [`tests/seismic/test_m36.py`](../tests/seismic/test_m36.py) [`tests/seismic/test_m39.py`](../tests/seismic/test_m39.py) [`tests/seismic/test_m40.py`](../tests/seismic/test_m40.py) | Trace cited conclusions and review gap scope. M15 attaches retrieved passage IDs, contrary evidence, scope and missing measurements to each gap. Legacy unlinked gaps require revision before new sign-off. The example is synthetic. M34 T46 · Preserve valid questions during one clarification. M35 T47 · Compare rival predictions under the same control. M36 T48 · Locate responses to substantive criticisms. M39 T51 · Revisit open questions within the reviewed corpus. M40 T52 · Require explicit supplemental evidence review in the simulation. |
| S03 | (1) Pause, inspect edge data and citations, edit structured records, compare and restore revisions. | [`apps/web/src/Inspector.tsx`](../apps/web/src/Inspector.tsx) [`apps/web/src/History.tsx`](../apps/web/src/History.tsx) [`apps/web/src/SectionReview.tsx`](../apps/web/src/SectionReview.tsx) [`services/api/research_navigator/workflow/project.py`](../services/api/research_navigator/workflow/project.py) [`services/api/research_navigator/workflow/meaning.py`](../services/api/research_navigator/workflow/meaning.py) [`apps/web/src/ResearchGuide.tsx`](../apps/web/src/ResearchGuide.tsx) [`services/api/research_navigator/workflow/merge.py`](../services/api/research_navigator/workflow/merge.py) [`apps/web/src/Assurance.tsx`](../apps/web/src/Assurance.tsx) [`services/api/research_navigator/workflow/objections.py`](../services/api/research_navigator/workflow/objections.py) | [`tests/integration/test_workflow.py`](../tests/integration/test_workflow.py) [`tests/e2e/canvas.spec.ts`](../tests/e2e/canvas.spec.ts) [`tests/seismic/test_m23.py`](../tests/seismic/test_m23.py) [`tests/seismic/test_m24.py`](../tests/seismic/test_m24.py) [`tests/e2e/m33.spec.ts`](../tests/e2e/m33.spec.ts) [`tests/seismic/test_m38.py`](../tests/seismic/test_m38.py) | A restore creates a revision. Only dependent results lose currency. M23 compares scientific meaning before a reviewer chooses a version. M24 preserves all three candidates for inspection. M32 T44 exposes historical execution traces alongside edge inspection. M38 T50 · Retain each edit and its independent reassessment. |
| S04 | (1) Collaborate with non-bypassable human review. | [`services/api/research_navigator/workflow/store.py`](../services/api/research_navigator/workflow/store.py) [`services/api/research_navigator/workflow/project.py`](../services/api/research_navigator/workflow/project.py) [`services/api/research_navigator/assurance/catalogue.py`](../services/api/research_navigator/assurance/catalogue.py) [`services/api/research_navigator/workflow/rounds.py`](../services/api/research_navigator/workflow/rounds.py) [`services/api/research_navigator/workflow/rounds.py`](../services/api/research_navigator/workflow/rounds.py) [`services/api/research_navigator/evaluation/researcher.py`](../services/api/research_navigator/evaluation/researcher.py) [`services/api/research_navigator/workflow/response_review.py`](../services/api/research_navigator/workflow/response_review.py) | [`tests/integration/test_signoff.py`](../tests/integration/test_signoff.py) [`tests/e2e/canvas.spec.ts`](../tests/e2e/canvas.spec.ts) [`tests/seismic/test_catalogue.py`](../tests/seismic/test_catalogue.py) [`tests/seismic/test_m35.py`](../tests/seismic/test_m35.py) [`tests/seismic/test_m36.py`](../tests/seismic/test_m36.py) [`tests/seismic/test_m37.py`](../tests/seismic/test_m37.py) [`tests/seismic/test_m38.py`](../tests/seismic/test_m38.py) | Team choices include local Alex and Sam roles and Gates A, B and C. C signs a section alone or one recommendation. A section signature grants no study rights. M31 T43 pins the policy. M32 T44 preserves server gate checks. M35 T47 · Review the proposed experiment against the current version. M36 T48 · Decide each issue on the current version. M37 T49 · Keep reviewer simulation outside the gates. M38 T50 · Open requests and escalations block recommendation. |
| S05 | (2) Route each node through LiteLLM to frontier, specialist or private local inference. | [`services/api/research_navigator/models/gateway.py`](../services/api/research_navigator/models/gateway.py) [`apps/web/src/Inspector.tsx`](../apps/web/src/Inspector.tsx) [`services/api/research_navigator/evaluation/researcher_trial.py`](../services/api/research_navigator/evaluation/researcher_trial.py) [`services/api/research_navigator/workflow/team.py`](../services/api/research_navigator/workflow/team.py) [`services/api/research_navigator/evaluation/researcher_trial.py`](../services/api/research_navigator/evaluation/researcher_trial.py) | [`tests/seismic/test_context.py`](../tests/seismic/test_context.py) [`tests/integration/test_policy.py`](../tests/integration/test_policy.py) [`tests/live/test_reassignment.py`](../tests/live/test_reassignment.py) [`tests/seismic/test_m37.py`](../tests/seismic/test_m37.py) [`tests/seismic/test_m39.py`](../tests/seismic/test_m39.py) [`tests/seismic/test_m40.py`](../tests/seismic/test_m40.py) | Test policy and cumulative reservations offline. Live routing requires an authorised environment. See P1-05. M37 T49 · Check isolated writer and reviewer routes. M39 T51 · Separate the evaluator where permitted and preserve local routing. M40 T52 · Restrict all writing and internal checks to mini. |
| S06 | (3) Challenge a frozen draft with mechanistic coherence, forensic style and graph topology judges before sign-off. | [`services/api/research_navigator/assurance/auditors.py`](../services/api/research_navigator/assurance/auditors.py) [`services/api/research_navigator/assurance/structural.py`](../services/api/research_navigator/assurance/structural.py) [`services/api/research_navigator/assurance/findings.py`](../services/api/research_navigator/assurance/findings.py) [`services/api/research_navigator/assurance/catalogue.py`](../services/api/research_navigator/assurance/catalogue.py) | [`tests/integration/test_audit_context.py`](../tests/integration/test_audit_context.py) [`tests/seismic/test_guards.py`](../tests/seismic/test_guards.py) [`tests/live/test_auditors.py`](../tests/live/test_auditors.py) [`tests/seismic/test_m34.py`](../tests/seismic/test_m34.py) | Separate requests can share a model. Checks include detached evidence and reasoning loops. Reassess edits. M34 T46 · Distinguish proposed and supported statements. |
| S07 | (Objective) Benchmark against a comparable single prompt. | [`services/api/research_navigator/evaluation/runner.py`](../services/api/research_navigator/evaluation/runner.py) [`services/api/research_navigator/evaluation/metrics.py`](../services/api/research_navigator/evaluation/metrics.py) [`services/api/research_navigator/evaluation/paired.py`](../services/api/research_navigator/evaluation/paired.py) [`services/api/research_navigator/evaluation/hypotheses.py`](../services/api/research_navigator/evaluation/hypotheses.py) [`services/api/research_navigator/evaluation/hypothesis_trial.py`](../services/api/research_navigator/evaluation/hypothesis_trial.py) [`services/api/research_navigator/evaluation/hypothesis_trial.py`](../services/api/research_navigator/evaluation/hypothesis_trial.py) [`services/api/research_navigator/evaluation/researcher_report.py`](../services/api/research_navigator/evaluation/researcher_report.py) [`services/api/research_navigator/evaluation/researcher_report.py`](../services/api/research_navigator/evaluation/researcher_report.py) [`services/api/research_navigator/evaluation/adaptive_trial.py`](../services/api/research_navigator/evaluation/adaptive_trial.py) [`services/api/research_navigator/evaluation/funding_report.py`](../services/api/research_navigator/evaluation/funding_report.py) | [`tests/integration/test_benchmark.py`](../tests/integration/test_benchmark.py) [`tests/unit/test_metrics.py`](../tests/unit/test_metrics.py) [`tests/seismic/test_comparison.py`](../tests/seismic/test_comparison.py) [`tests/seismic/test_m34.py`](../tests/seismic/test_m34.py) [`tests/seismic/test_m35.py`](../tests/seismic/test_m35.py) [`tests/seismic/test_m36.py`](../tests/seismic/test_m36.py) [`tests/seismic/test_m37.py`](../tests/seismic/test_m37.py) [`tests/seismic/test_m38.py`](../tests/seismic/test_m38.py) [`tests/seismic/test_m39.py`](../tests/seismic/test_m39.py) [`tests/seismic/test_m40.py`](../tests/seismic/test_m40.py) | Preserve denominators and blinded labels. Independent assessment remains open under P1-06. M33 T45 separates local verdicts from independent quality ratings. M34 T46 · Rated research hypotheses and matched safeguard removals. M35 T47 · Freeze the M34 rubric and hold out each new review note. M36 T48 · Check the frozen rubric on fresh topics. M37 T49 · Compare two reviewers on one shared draft against both single prompts. M38 T50 · Preserve M37 and report paired outcomes on the same M34 rubric. M39 T51 · Compare four arms using a common evidence snapshot and a separate evaluator. M40 T52 · Separate the scores, funding preferences and researcher costs. |
| S08 | (Objective) Provide inspectable open source and reproducible local operation. | [`LICENSE`](../LICENSE) [`ops/setup.md`](../ops/setup.md) [`services/api/research_navigator/evaluation/release.py`](../services/api/research_navigator/evaluation/release.py) | [`tests/integration/test_package.py`](../tests/integration/test_package.py) [`tests/e2e/release.spec.ts`](../tests/e2e/release.spec.ts) | Source and release checks are distinct from publishing a new archive. |

## M13 • Research integrity

T23 preserves all 20 original probes, including the 11 clean controls. T24 adds context, repair, routing and retrieval regressions. These fixes address the demonstrated failures under controlled conditions.

| ID | Regression to prevent | Implementation | Executable check | Evidence and limits |
| --- | --- | --- | --- | --- |
| I01 | Judges miss the researcher’s thesis. | [`services/api/research_navigator/workflow/scheduler.py`](../services/api/research_navigator/workflow/scheduler.py) [`services/api/research_navigator/assurance/auditors.py`](../services/api/research_navigator/assurance/auditors.py) | [`tests/seismic/test_intent.py::test_s06_judge_sees_the_actual_thesis`](../tests/seismic/test_intent.py) | Bind the question, scope and selected matrix to the same frozen audit context. |
| I02 | Unrelated example grades influence an audit. | [`services/api/research_navigator/workflow/scheduler.py`](../services/api/research_navigator/workflow/scheduler.py) | [`tests/seismic/test_intent.py::test_s06_unrelated_examples_do_not_shape_the_review`](../tests/seismic/test_intent.py) | Include only reviewed scores grounded in the current draft. |
| I03 | A reviewed contradiction falls below the retrieval cutoff. | [`services/api/research_navigator/evidence/synthesis.py`](../services/api/research_navigator/evidence/synthesis.py) | [`tests/seismic/test_intent.py::test_s02_keep_reviewed_counterevidence_citable`](../tests/seismic/test_intent.py) | Retain it as separately labelled evidence without assigning a search rank. Block unresolved references. |
| I04 | A claim of worldwide novelty lacks support or scope. | [`services/api/research_navigator/assurance/structural.py`](../services/api/research_navigator/assurance/structural.py) | [`tests/seismic/test_intent.py::test_s02_unsigned_gap_needs_a_source_or_a_scope_warning`](../tests/seismic/test_intent.py) | Flag unbounded gap language for review. No universal novelty proof. |
| I05 | A style repair reverses the result while preserving its number. | [`services/api/research_navigator/assurance/findings.py`](../services/api/research_navigator/assurance/findings.py) | [`tests/seismic/test_intent.py::test_s06_style_cannot_reverse_the_result`](../tests/seismic/test_intent.py) | Restrict automatic proposals to recognised safe edits. Other wording needs human revision and fresh review. |
| I06 | Expand details survives as a copied UI control. | [`services/api/research_navigator/assurance/structural.py`](../services/api/research_navigator/assurance/structural.py) [`services/api/research_navigator/assurance/findings.py`](../services/api/research_navigator/assurance/findings.py) | [`tests/seismic/test_intent.py::test_s06_second_ui_fragment_has_a_safe_patch`](../tests/seismic/test_intent.py) | Offer a targeted deletion and preserve nearby references. |
| I07 | A fictional inline reference accompanies a valid structured citation. | [`services/api/research_navigator/assurance/structural.py`](../services/api/research_navigator/assurance/structural.py) | [`tests/seismic/test_intent.py::test_s06_unmapped_inline_reference`](../tests/seismic/test_intent.py) | Block unmapped author-year references. Matching metadata alone cannot establish support. |
| I08 | An op-ed imperative goes unflagged. | [`services/api/research_navigator/assurance/structural.py`](../services/api/research_navigator/assurance/structural.py) | [`tests/seismic/test_intent.py::test_s06_rhetorical_residue[imperative]`](../tests/seismic/test_intent.py) | Warn on tested English opening patterns and preserve scientific instructions. |
| I09 | A formulaic contrast goes unflagged. | [`services/api/research_navigator/assurance/structural.py`](../services/api/research_navigator/assurance/structural.py) | [`tests/seismic/test_intent.py::test_s06_rhetorical_residue[formulaic-contrast]`](../tests/seismic/test_intent.py) | Flag tested rhetoric while retaining scientific negation. |

## M14 • Interactive evidence review

T25 exercises the same evidence from the workflow, draft and Evidence workspace. The knowledge graph represents evidence relationships. Only the workflow canvas schedules operations.

| ID | Researcher action | Implementation | Executable check | Evidence and limits |
| --- | --- | --- | --- | --- |
| M14-A | Trace and add qualifying or contradictory evidence. Inspect exact passages, focus neighbours and traverse by keyboard. | [`apps/web/src/EvidenceGraph.tsx`](../apps/web/src/EvidenceGraph.tsx) [`services/api/research_navigator/evidence/graph.py`](../services/api/research_navigator/evidence/graph.py) | [`apps/web/src/EvidenceGraph.test.tsx`](../apps/web/src/EvidenceGraph.test.tsx) [`tests/e2e/evidence.spec.ts`](../tests/e2e/evidence.spec.ts) | Show unavailable evidence explicitly. Review a conflict at Gate B and open the exact link. |
| M14-B | Compare theories, mechanisms, populations, measures, uncertainty and limitations across papers. | [`apps/web/src/Evidence.tsx`](../apps/web/src/Evidence.tsx) [`services/api/research_navigator/evidence/matrix.py`](../services/api/research_navigator/evidence/matrix.py) | [`apps/web/src/Evidence.test.tsx`](../apps/web/src/Evidence.test.tsx) [`tests/e2e/evidence.spec.ts`](../tests/e2e/evidence.spec.ts) | Filter, compare wording and distinguish missing detail. Matching text alone does not establish theoretical agreement. |
| M14-C | Trace a result to its claim, change a field with a reason and revisit Gate B. | [`apps/web/src/Results.tsx`](../apps/web/src/Results.tsx) [`apps/web/src/main.tsx`](../apps/web/src/main.tsx) [`apps/web/src/Evidence.tsx`](../apps/web/src/Evidence.tsx) | [`tests/e2e/evidence.spec.ts`](../tests/e2e/evidence.spec.ts) [`tests/integration/test_workflow.py`](../tests/integration/test_workflow.py) | Exercise real preview revisions on disposable inputs. The example and signed views are read only. |

## Internal assurance • Separate acceptance status

The following statuses refer to the [recorded build rehearsal](verification.md), independent of the selected project's current approvals. No M13 or M14 regression substitutes for these observations.

| ID | Team assurance check | Implementation | Executable check | Evidence and limits |
| --- | --- | --- | --- | --- |
| P1-01 | Check reviewed typed rules in the same scope. | [`services/api/research_navigator/assurance/rules.py`](../services/api/research_navigator/assurance/rules.py) | [`tests/unit/test_scope.py`](../tests/unit/test_scope.py) [`tests/live/test_public_rules.py`](../tests/live/test_public_rules.py) | Passed in a controlled project. No numerical rule was asserted for the signed paper project. |
| P1-02 | Retrieve anchored citations and abstain on unrelated questions. | [`services/api/research_navigator/evidence/retrieval.py`](../services/api/research_navigator/evidence/retrieval.py) [`services/api/research_navigator/evidence/synthesis.py`](../services/api/research_navigator/evidence/synthesis.py) | [`tests/integration/test_synthesis.py`](../tests/integration/test_synthesis.py) [`tests/seismic/test_context.py`](../tests/seismic/test_context.py) | Passed in the recorded exercise. A passage match alone cannot establish a claim. |
| P1-03 | Check registry identity and block private lookup. | [`services/api/research_navigator/evidence/registry.py`](../services/api/research_navigator/evidence/registry.py) | [`tests/live/test_registry.py`](../tests/live/test_registry.py) [`tests/unit/test_isolation_check.py`](../tests/unit/test_isolation_check.py) | Deferred. Independent network evidence remains open. |
| P1-04 | Evaluate a frozen synthesis with three judges and block an incomplete set. | [`services/api/research_navigator/assurance/auditors.py`](../services/api/research_navigator/assurance/auditors.py) | [`tests/live/test_auditors.py`](../tests/live/test_auditors.py) [`tests/integration/test_signoff.py`](../tests/integration/test_signoff.py) | Passed in the earlier live exercise. Revised context has controlled coverage. |
| P1-05 | Confirm live model classes, reassignment and independent offline isolation. | [`services/api/research_navigator/models/gateway.py`](../services/api/research_navigator/models/gateway.py) [`ops/isolation-check.py`](../ops/isolation-check.py) | [`tests/live/test_routes.py`](../tests/live/test_routes.py) [`tests/unit/test_isolation_check.py`](../tests/unit/test_isolation_check.py) | Deferred. Live receipts exist. Independent traffic verification remains open. |
| P1-06 | Retain the matched benchmark and obtain independent human ratings. | [`services/api/research_navigator/evaluation/reviews.py`](../services/api/research_navigator/evaluation/reviews.py) [`services/api/research_navigator/evaluation/runner.py`](../services/api/research_navigator/evaluation/runner.py) | [`tests/integration/test_benchmark.py`](../tests/integration/test_benchmark.py) [`tests/unit/test_reviews.py`](../tests/unit/test_reviews.py) | Deferred. The 94 calls completed. AI-assisted ratings do not count as independent human assessment. |

## Drift prevention • T26

Change the requirement, owner, implementation, test and evidence boundary together. Add a failing test before changing behaviour. Update this matrix and [the plan](superpowers/plans/2026-12-17-phase-1.md) in the same change. Keep the historical reviews intact.

Run `npm run check:seismic` from the repository root after [setup](../ops/setup.md) for the combined offline check. To run the layers separately, use these commands.

~~~sh
RN_OFFLINE=1 RN_ENABLE_OPENAI=0 .venv/bin/python -m pytest -q --runxfail tests/seismic tests/integration/test_audit_context.py
npm test
npm run build
npx playwright test tests/e2e/evidence.spec.ts tests/e2e/canvas.spec.ts
~~~

For the full regression suites also run the following.

~~~sh
RN_OFFLINE=1 RN_ENABLE_OPENAI=0 .venv/bin/python -m pytest -q -rs
npx playwright test
~~~

The [traceability test](../tests/seismic/test_traceability.py) checks unique rows, file and test references, named regression coverage and disabled probes. Run the full suites before release. A human reviewer still needs to check that each test meaningfully covers its requirement and that any new requirement has been registered.


## M15 · T27 · Sponsor alignment

The owner approved seven changes on 20 December. The [Seismic statement](reference/Seismic.md) governs sponsor scope. The recommendation workflow and its historical signatures remain intact. V09 is an optional verification demonstration.

1. **S02, S06 · W15.** Review each gap’s supporting and contrary passages, search boundary and missing comparison. Reject unknown or overlapping references. Allow no gap. Reassess edits.
2. **S02–04 · W13.** Inspect graph and draft wording together. Amend a claim or connect it to a construct using its supporting passage. Reopen Gate B on edits and preserve the matrix. Flag isolated concepts for review.
3. **S04 · W17.** Sam may approve a reviewed section with no shortlist or pilot. Keep live evidence, version checks, complete audits and warning dispositions mandatory. A recommendation still requires its original prerequisites.
4. **S05 · A01–03.** Inspect per-node task, configured route, returned model, timing and cost. Demonstrate local extraction, frontier reasoning and specialist graph extraction. Never substitute a hosted route for private work.
5. **S07.** Compare unedited outputs with a strong single prompt using the same four papers, eight passages and schema. Count missing outputs, review effort and cost. Preserve P1-06 independent human ratings.
6. **S01–07.** Challenge a planted change of denominator, trace the missing link and present an open question. Preserve the verification tour separately.
7. **S08.** Test a clean checkout. Check hashes, offline demo, API import, UI build and release contents before publishing to the review branch.

Checks include tests/seismic/test_m15.py, tests/integration/test_signed_recommendation.py, apps/web/src/Results.test.tsx and tests/e2e/{m15,canvas,evidence}.spec.ts. Controlled tests and recordings cannot certify live gates or network isolation.

## M16 · T28 · Iterative evidence review

| Sponsor trace | Implementation | Acceptance evidence |
| --- | --- | --- |
| S01, S03, S04 · Collaborative canvas | ReviewRounds.tsx, workflow/rounds.py and scheduler.py pause the five operations, version the questions and preserve mandatory decisions. | tests/e2e/m16.spec.ts exercises an exchange, revision and the three gates in preview. |
| S02, S06 · Grounding and critique | models/format.py constrains span IDs. The server resolves literal quotes. A disputed audit can request another synthesis. | tests/seismic/test_m16.py checks mismatched IDs, stale versions, permissions and downstream invalidation. |
| S05 · Routes | Each live critique inherits its node route and records a receipt. | The local dispatch test checks privacy and cancellation. Network isolation remains separate. |
| S07, S08 · Evaluation | [Matched results and limitations](verification/m16.md) distinguish evidence from approval. | Live comparison on two topics. No superiority claim, independent rating or new public release. |

## M17 · T29 · Evidence-backed corrections and revision assessment

| Sponsor trace | Implementation | Verification |
| --- | --- | --- |
| S02, S03, S04 | workflow/rounds.py selects an exact target and source. workflow/quality.py and ReviewRounds.tsx expose changes and preserve reviewer assessments. | tests/seismic/test_m17.py and tests/e2e/m16.spec.ts exercise passage validation, revision differences and explicit review of losses. |
| S05, S06 | Existing routes and privacy apply. models/format.py constrains hosted style proposals to available labels. The server still validates the specific target. | Invalid patches remain incomplete. The same model served both evaluation arms. |
| S07 · T29 | [Measured revision effects](verification/m17.md) separate extraction, graph changes and section quality. | Retain every version, recovery and diagnostic. No automatic sign-off. |

## M18 · T30 · Selective revision and style review

S02–S04 preserve the version, evidence, reviewer decision and downstream invalidation. S05 keeps the configured model gateway. S06 separates style from evidence sufficiency. S07 compares retained drafts with the matched baseline. Check tests/seismic/test_m18.py and tests/e2e/m16.spec.ts. [Results and limitations](verification/m18.md).

## M19 · T31 · Claim-level revision

S02–S04 bind edits to a reviewed passage and exact section version, preserve untouched content and require human review. S05 routes both checks through the section gateway. S06 invalidates downstream audits. S07 compares frozen drafts against a matched single prompt. See tests/seismic/test_m19.py and [results](verification/m19.md).

## M20 · T32 · Research team review

S01–S04 preserve the canvas, reviewed sources and human decisions while exposing role outputs. S05 routes the critic and evaluator separately with local privacy constraints. S06 preserves the independent audits. S07 compares matched public evidence under a frozen scoring rubric. See tests/seismic/test_m20.py, tests/e2e/m20.spec.ts and [benchmark results](verification/m20.md).

## M21 · T33 · Evidence completeness

S02–S04 require a version-bound reviewer decision for each finding before accepting a live section. S06 keeps completeness separate from the judges. S07 repeats the frozen M20 comparison without retrospective repairs. See tests/seismic/test_m21.py, tests/integration/test_signed_recommendation.py and [verification](verification/m21.md).

## M22 · T34 · Guided hypothesis review

S01–S04 preserve the five-operation canvas, evidence inspection and human gates. Guided review requires questions and answers tied to the current version, followed by a scoped hypothesis or an explicit withholding decision. S05 separates guide and execution routes with local constraints and a cost estimate. S06 keeps a single correction proposal, fresh reassessment and three independent audits separate from approval. S07 retains the frozen comparison and reports diagnostics separately. See tests/seismic/test_m22.py, apps/web/src/ResearchGuide.test.tsx, tests/e2e/m16.spec.ts, tests/e2e/m20.spec.ts and [M22 validation](verification/m22.md).

## M23 · T35 · Scientific meaning across revisions

S02–S04 link changed claims, qualifications, gaps, hypotheses and tests to source sentences. A reviewer can reopen eligible alternatives for fresh review. S05 uses the selected guide with local restrictions and one additional estimated call per corrected section. S06 keeps all three audits and downstream sign-off. S07 compares untouched, proposed and retained versions under the frozen rubric. See tests/seismic/test_m23.py, apps/web/src/ResearchGuide.test.tsx, tests/e2e/m20.spec.ts and [M23 validation](verification/m23.md).

## M24 · T36 · Targeted merging and reassessment

S02–S04 restrict one merge to evidence-linked original items while preserving researcher control and human gates. S05 budgets up to six additional routed calls with local restrictions. S06 requires fresh evaluation, three separate audits and a new scientific comparison for a distinct combined draft. S07 reports all candidates and the retained version against the fixed single prompt. See tests/seismic/test_m24.py, apps/web/src/ResearchGuide.test.tsx, tests/e2e/m20.spec.ts and [M24 validation](verification/m24.md).

## M25 · T37 · Selective recovery and experimental validation

S01, S03 and S04 retain all five mandatory operations and versioned human gates. Experimental Validation is an optional team extension in parallel with the auditors. S02 and S06 add measurement warnings, partial diagnosis without clearance and a separately judged claim recovery. S05 preserves route and privacy policy and estimates five possible reassessment calls. S07 preserves the fixed comparison and separates diagnostic variants from retained outputs. See [acceptance and test mapping](requirements.md#m25--t37--selective-recovery-and-experimental-validation) and [results](verification/m25.md).

## M26 · T38 · Correcting unsupported assertions

S02–S04 and S06 link original wording, replacement and source evidence in [the review pane](../apps/web/src/ResearchGuide.tsx). The [guide validator](../services/api/research_navigator/workflow/meaning.py) and [selector](../services/api/research_navigator/workflow/correction.py) enforce the distinction before human review. S05 retains the selected guide model. S07 retains the frozen key. See [controlled checks](../tests/seismic/test_m26.py), [UI check](../apps/web/src/ResearchGuide.test.tsx) and [comparison](verification/m26.md).

## M27 · T39 · Corrections, fixed predictions and two scoring views

S02, S03 and S06 connect [guide validation](../services/api/research_navigator/workflow/meaning.py) to [targeted merges](../services/api/research_navigator/workflow/merge.py) without requiring duplicate gain entries. S03–S05 preserve gate control and routing with a [server-owned hypothesis list](../services/api/research_navigator/workflow/correction.py). S07 separates [content scoring](../services/api/research_navigator/evaluation/metrics.py) from format failures. See [correction controls](../tests/seismic/test_m26.py), [T39 tests](../tests/seismic/test_m27.py), [review pane tests](../apps/web/src/ResearchGuide.test.tsx) and [results](verification/m27.md).

## M28 · T40 · From a literature question to a testable prediction

S02–S04 connect [reviewed synthesis](../services/api/research_navigator/workflow/rounds.py), [comparison checks](../services/api/research_navigator/workflow/opportunity.py) and [researcher review](../apps/web/src/ResearchGuide.tsx). S05–S06 use the selected [evaluator](../services/api/research_navigator/workflow/team.py) alongside the original three judges. S07 covers [new-paper evidence](verification/m28.md). These design checks are team enhancements. See [controlled checks](../tests/seismic/test_m28.py), [UI](../apps/web/src/ResearchGuide.test.tsx) and [browser](../tests/e2e/m28.spec.ts).

## M29 · T41 · Optional claim repair

S02–S04 map to [claim patches](../services/api/research_navigator/workflow/correction.py) and [human inspection](../apps/web/src/ResearchGuide.tsx). S05–S06 retain model routing and [meaning checks](../services/api/research_navigator/workflow/meaning.py). S07 maps to the [paired repeat](verification/m29.md). Verify with [server cases](../tests/seismic/test_m29.py) and [browser flow](../tests/e2e/m29.spec.ts). This option supports the sponsor's review workflow and adds no new gate.

## M30 · T42 · Researcher control over imperfect proposals

S02–S04 and W14 link [graph checks](../services/api/research_navigator/evidence/graph.py), [review decisions](../services/api/research_navigator/workflow/project.py) and [Gate B](../apps/web/src/Inspector.tsx). S02, S05–S06 and W15 link [claim requests](../services/api/research_navigator/workflow/correction.py) and [researcher review](../apps/web/src/ResearchGuide.tsx). S07 distinguishes [offline evidence](verification/m30.md) from model comparisons. [Server tests](../tests/seismic/test_m30.py) and [UI tests](../apps/web/src/M30.test.tsx) cover the team enhancement.

## M31–M33 · [Research assurance and comparison](verification/m31-m33.md)

| Milestone | Sponsor and project scope | Implementation and acceptance |
| --- | --- | --- |
| M31 · T43 | S02–S06, W14–15 · Inspectable policy | Server catalogue and project run history. Pin versions, dependencies and fingerprints. Reject snapshot tampering. See tests/seismic/test_catalogue.py. |
| M32 · T44 | S01–S06, W04, A04–09 · Human control | Workflow scheduler, project gates and Assurance.tsx. Show evidence, actions and uncertainty. Keep five operations, three model classes, three judges and A/B/C intact. See tests/seismic/test_catalogue.py and tests/e2e/m33.spec.ts. |
| M33 · T45 | S07–S08 · Matched evaluation | evaluation/comparison.py, paired.py and packets.py. Hold inputs fixed, isolate optional challenges, report failures and blind scoring separately. See tests/seismic/test_comparison.py and tests/e2e/m33.spec.ts. |

These additions preserve all six P1 obligations. P1-03, P1-05 and P1-06 remain post-hackathon validation. Paper verification remains an extension.

## M34 · T46 · [Quality of refined hypotheses](verification/m34.md)

| Trace | Delivery | Verification |
| --- | --- | --- |
| S02–S06, W14–15 | RA-018 and RA-019 preserve existing team questions, request missing items once on the same route, and separate the reviewed proposition from evidence. Gates and three judges remain authoritative. | tests/seismic/test_m34.py and tests/seismic/test_m20.py |
| S07, S08 | RA-020 freezes blinded ratings, RA-021 measures paired omissions, RA-022 prompts a falsifier review. Benchmark → Hypothesis quality shows all ten questions and residual flags. | tests/e2e/m34.spec.ts and tests/seismic/test_m34.py |

The evaluation uses published abstract pairs, isolated from signed runs. P1-03, P1-05 and P1-06 remain independent obligations. No study execution or new gate.

## M35 · T47 · [Review uncertainty](verification/m35.md)

| Trace | Delivery | Verification |
| --- | --- | --- |
| S02–S06, W15 | RA-023 rival explanation, RA-024 confounding and control, RA-025 minimal discriminating experiment. Keep evidence, questions, version-bound reviewer decisions and the three existing judges separate. | tests/seismic/test_m35.py and apps/web/src/M35.test.tsx |
| S07–08 | GPT-4o mini matched comparison and omission of one feedback note at a time. M34 grades remain historical. | tests/e2e/m35.spec.ts and tests/seismic/test_m35.py |

The pilot is a proposed design only. No automatic experiment, new approval gate or waiver of the six P1 checks.

## M36 · T48 · [Criticism review and fresh evaluation](verification/m36.md)

| Trace | Delivery | Verification |
| --- | --- | --- |
| S02–06, W14–15 | RA-026 record incorporated, evidence-rejected or unresolved issues. RA-027 reassess the exact candidate separately. RA-028 restore qualifications, preserve independent edits and recheck the merge. | tests/seismic/test_m36.py and apps/web/src/M36.test.tsx |
| S07–08 | RA-029 binds the fresh corpus, fixed M34 scoring protocol, denominator and blinded assessments. Keep the original and corrected results separate. | tests/e2e/m36.spec.ts and tests/seismic/test_m36.py |

These controls supplement team review. All five operations, human gates, route restrictions, three judges and six P1 commitments remain in force.

## M37 · T49 · [Simulated researcher comparison](verification/m37.md)

| Trace | Testable outcome | Verification |
| --- | --- | --- |
| S02–05 · RA-030, RA-031 | Five questions with answers, source checks and a closing concern. Only the reviewer model changes between B and C. No simulation has gate authority. | tests/seismic/test_m37.py, tests/e2e/m37.spec.ts |
| S07–08 · RA-032 | Ten paired questions, fixed abstract digest, two identical single prompts, frozen M34 scoring and blind packets. A changed receipt or missing topic blocks reporting. | tests/seismic/test_m37.py, apps/web/src/M37.test.tsx |

The isolated trial preserves the five canvas operations, all production routes, three S06 judges and human Gates A/B/C. P1-03, P1-05 and P1-06 remain separate post-hackathon obligations.

## M38 · T50 · [Objection outcomes](verification/m38.md)

| Trace | Testable outcome | Verification |
| --- | --- | --- |
| S02–S04, W15 · RA-033–034 | Revise a selected field or defend with exact source evidence. Reassess the candidate, restore lost qualifications and retain unsuccessful attempts. | tests/seismic/test_m38.py |
| S03–S06 · RA-035–036 | Request literature without dispatch or escalate to a researcher. Both block recommendation while pending. Preserve private routing, human gates and the three independent auditors. | apps/web/src/M38.test.tsx and tests/seismic/test_m38.py |
| S07–S08 | Ten paired topics. Separate simulated decisions from human approval. Preserve M37. | tests/e2e/m38.spec.ts and verified receipt replay |

These project safeguards support the five sponsor operations. All six P1 checks remain in scope. Independent P1-03, 05 and 06 validation stays deferred.

## M39 · T51 · [Adaptive evidence and independent evaluation](verification/m39.md)

| Trace | Testable outcome | Verification |
| --- | --- | --- |
| S02–S04 · RA-037 | Search only admitted matrix passages on full revision. Retain source links and matched questions. Never accept a lexical hit as proof. | tests/seismic/test_m39.py and apps/web/src/M39.test.tsx |
| S05–S08 · RA-038–039 | Freeze the evidence for all four arms. Require a separate model for benchmark grading and reassessment. Keep local projects local and never simulate a signature. | tests/seismic/test_m39.py and tests/e2e/m39.spec.ts |

The five visual operations, Gates A/B/C, three auditors and six P1 checks retain their previous scope.

## M40 · T52 · [Two-way review](verification/m40.md)

| Trace | Testable outcome | Verification |
| --- | --- | --- |
| S02–S05 · RA-040–042 | Both arms share the same mini draft. Check all extracts, challenge five stages and document remaining objections after at most one follow-up. | tests/seismic/test_m40.py |
| S07–S08 · RA-043 | Use fresh blinded Astra ratings and two orders for the funding comparison. Preserve abstentions, conflicts, roles and costs. | tests/seismic/test_m40.py, apps/web/src/M40.test.tsx and tests/e2e/m40.spec.ts |

The five sponsor operations, human approvals, S06 judges and all six P1 checks stay separate from this simulation.

## M41 · T53 · [Targeted repair](verification/m41.md)

| Sponsor mapping | Experimental outcome | Checks |
| --- | --- | --- |
| S02, S03, S05 · RA-044–046 | Mini assesses each objection, records possible losses and retries disputed fields once per round. Retain versions and unresolved items in the local report. | services/api/research_navigator/workflow/repair.py and tests/seismic/test_m41.py |
| S07, S08 · RA-040–043 | Preserve the M40 scoring rubric, blind paired evaluation and original results. Inspect each comparison separately. | tests/seismic/test_m40.py and tests/e2e/m41.spec.ts |

The simulation cannot approve gates, replace S06 auditors or satisfy independent human checks.

## M42 · T54 · [Blind revision audit](verification/m42.md)

| Sponsor mapping | Experimental outcome | Checks |
| --- | --- | --- |
| S03, S05 · RA-047–048 | Freeze M41 proposals and evidence. Blind each Astra grade and preserve duplicate mappings. | services/api/research_navigator/evaluation/retrospective.py and tests/seismic/test_m42.py |
| S07, S08 · RA-049 | Inspect topic-weighted differences and both ratings. The comparison cannot sign gates or replace S06. | apps/web/src/RevisionAudit.tsx and tests/e2e/m42.spec.ts |

## M43 · T55 · [Competing hypotheses](verification/m43.md)

| Sponsor mapping | Experimental outcome | Checks |
| --- | --- | --- |
| S02, S03, S05 · RA-050–052 | Separate mandatory checks and warnings. Compare competing proposals before selection, suppress duplicate retries and preserve review history. | services/api/research_navigator/workflow/alternatives.py and tests/seismic/test_m43.py |
| S03, S04, S07, S08 · RA-053 | Inspect alternatives with evidence, record a local preference and preserve the frozen comparison. No score or gate changes. | apps/web/src/ProposalReview.tsx, tests/e2e/m43.spec.ts and tests/seismic/test_m40.py |

The simulation leaves S06 and independent human acceptance unchanged.

## M44 · T56 · [Claim review](verification/m44.md)

| Sponsor mapping | Experimental outcome | Checks |
| --- | --- | --- |
| S02, S03, S05 · RA-054 | Require an exact assertion, located passage and independent second check for a model-reported contradiction. | services/api/research_navigator/workflow/claims_review.py and tests/seismic/test_m44.py |
| S03, S04, S07, S08 · RA-055–056 | Request clarification for unsupported facts, retain prospective tests and expose both dispositions. Preserve anonymous scoring, role separation and human approval. | apps/web/src/ProposalReview.tsx, tests/e2e/m44.spec.ts and tests/seismic/test_m40.py |

This review never replaces the S06 synthesis judges.

## M45 · T57 · [Individual scoring](verification/m45.md)

| Sponsor mapping | Experimental outcome | Checks |
| --- | --- | --- |
| S02, S03, S05 · RA-057–059 | Freeze established evidence, isolate Mini ratings and require strict dimension improvement before automatic replacement. | services/api/research_navigator/evaluation/screening.py and tests/seismic/test_m45.py |
| S03, S04, S07, S08 · RA-060 | Show tradeoffs, permit an explicit human choice and preserve immutable comparison scores. | apps/web/src/ProposalReview.tsx, tests/e2e/m45.spec.ts and tests/seismic/test_m40.py |

The comparison preserves the M44 rubric, all human gates and S06 auditors. Model ratings do not fulfill independent human validation.

## M46 · T58 · [Guided review](verification/m46.md)

| Sponsor mapping | Experiment | Verification |
| --- | --- | --- |
| S02, S03, S05 · RA-061–063 | Require traceable internal top marks, structured prediction checks and exact source selections. | services/api/research_navigator/evaluation/guided.py and tests/seismic/test_m46.py |
| S03, S04, S07, S08 · RA-064 | Compare competing proposals with guided answers and preserve the matched benchmark independently. | apps/web/src/ProposalReview.tsx, tests/e2e/m46.spec.ts and tests/seismic/test_m40.py |

Preserve the five operations, mandatory gates, S06 judges and frozen external rubric. A local note never signs a gate. Controlled tests and live results are reported separately.

## M48 · T59 · [Decision authority and offline validation](verification/m48.md)

| Sponsor mapping | Preserved requirement or change | Implementation and checks |
| --- | --- | --- |
| S01, S02, S03 | Keep the editable five-operation DAG. Group 64 entries by six researcher tasks. Record current objection decisions and adaptive coverage for RA-026–028 and RA-033–037. Annotate old failures without rewriting them. | assurance/policy.py, workflow/scheduler.py, apps/web/src/Assurance.tsx, tests/seismic/test_m48.py, tests/e2e/m48.spec.ts, tests/e2e/canvas.spec.ts |
| S04, S05, S06 | Preserve human gates and per-node routing including private local execution. Require three complete current audit records with a nonempty evidence hash. | assurance/catalogue.py, tests/integration/test_policy.py, tests/integration/test_audit_context.py, tests/integration/test_signoff.py |
| S07, S08 | Retire RA-022, RA-051 and RA-059 from current dispatch. Preserve prior experiment definitions. Exercise 11 contracts across six scenario families and eight variants offline. | [Rule register](verification/m48-register.csv), tests/seismic/test_m48_contracts.py, ops/check-m48.sh |

The task labels are an internal navigation aid. No change to the sponsor requirements, P1-01–06 acceptance status or research approval authority.

### M50 review checkpoints

[Seven mapped controls](requirements.md#m50--researcher-led-review) extend S01–S08. Verify all five operation pauses, then confirm that the project still requires A, B and C. Trace a question into local excerpts, request a revision, inspect the previous version and check that the question allowance persists. The [benchmark](m50.md) uses simulated review only. A quality score has no gate authority.

### M51 · Researcher-led default

[Traceability](requirements.md#m51--researcher-authorship) covers S01–S08. Demonstrate a challenge, reject an interpretation, enter a direction, author a source-linked proposal and inspect the fresh audit. The application separates evidence-only sign-off from a recommendation. An anonymous benchmark is separate from Gate C.

### M55 · Researcher discretion

[M55 traceability](requirements.md#m55--adaptive-research-guidance) supersedes M50's interactive allowance. Trace the local suggestion to the original excerpt, override it with a manual search prompt and check that the review is still pending. Simulation caps belong only to individual benchmark protocols.

### M56 · Assistant routing

[S03–S05 and W18](requirements.md#m56--question-assistant-choice) preserve three execution classes. The manual public ChatGPT exchange provides unverified input only. It cannot substitute for audit calls or sign a gate.

### M57 · Suggested actions

S03–S05 retain researcher control over all three gates. [Account review](requirements.md#m57--model-review-at-gates) is advisory. Only a human can decide. Manual imports never satisfy a live judge requirement.

### M59 · Researcher decision

S03–S05 and P1-04 map to [planning endorsement](requirements.md#m59--gate-c-planning-endorsement). Retain evidence, review objections, human dispositions and open alternatives. The planning receipt has a separate scope from live execution certification.
