# Does Research Navigator meet the Seismic challenge?

**Historical review before M13.** The [current traceability matrix](seismic-matrix.md) tracks all nine fixes and the interactive evidence workspace. T23 now requires all 20 cases to pass. The earlier counts, operational blocker and proposed next steps below record what motivated that work.

**Review of the local working tree against the original three-part statement supplied by the owner.** This is a design and evidence review. It changes no approvals, spend limits or research claims.

[Interactive design walkthrough](seismic-walkthrough.html) · [20 executable probes](../tests/seismic/test_intent.py) · [Current five-minute demo](demo.md) · [Original internal matrix](requirements.md)

## Decision

Keep the working canvas, human gates, routing and audit infrastructure. Make the primary product a place where two researchers can turn several papers into **one defensible section and a scoped open question**. The most compelling moment is a researcher selecting a confident conclusion, seeing exactly which premise fails, correcting it and watching only the affected conclusions lose approval.

The current build demonstrates the engineering foundation. It does not yet demonstrate reliable deep synthesis on a new subject, a clean path to approve a synthesis alone, or a consistent reduction in errors. I would show it as an inspectable prototype. I would defer claims of superior research quality.

## What the sponsor is buying

The motivation lists failures of one-shot writing. The objective is collaborative, inspectable literature synthesis and gap analysis. A model proposes interpretations, a researcher controls the evidence and a separate review process challenges the interpretation before sign-off. That applies whether or not AI wrote the original sources.

The pasted statement explicitly requires a visual editable DAG, five named operations, inspectable edges, human intervention, three classes of model, three auditor functions, open source and benchmarking. It does not prescribe three named gates, a particular benchmark, Z3, a fixed number of hypotheses, scientific reproduction, a public-paper search service or a particular provider. Those are team choices. Formal verification is part of the motivation and a strong differentiator when its scope is clear.

**Preserve the extensions.** Paper verification can supply adversarial evidence to a claim. Discovery can bring in new source leads for human review. Pilots can inform feasibility. None should require every researcher to run a pilot, rank three projects or leave the canvas to understand why a section is defensible. The six internal checks are separate from the three sponsor requirements. Their recorded results stay intact.

## Requirement-by-requirement assessment

| Sponsor intent | Working evidence | Remaining gap and acceptance demonstration |
|---|---|---|
| 1 · Design and execute a modular DAG | [Canvas](../apps/web/src/Canvas.tsx), [server topology](../services/api/research_navigator/workflow/graph.py) and [eight browser tests](../tests/e2e/canvas.spec.ts). Add, move, reconnect, branch, merge and restore. Server rejects bypass and cycles. | Topology is constrained to a safe template. Competing branches use the same project question and operations. Make alternatives meaningful with a distinct lens, explicit inputs and a reviewer-selected outcome. Change one branch and demonstrate that its sibling survives. |
| 1 · Corpus ingestion and evidence search | [Ingestion](../services/api/research_navigator/evidence/ingest.py), [registry](../services/api/research_navigator/evidence/registry.py) and [retrieval](../services/api/research_navigator/evidence/retrieval.py). Exact passages, exclusions, rank, provenance and abstention. | BM25 uses lexical overlap. A reviewed contrary passage can be uncitable after the top-five cut. Preserve reviewer-pinned and graph-linked contrary passages separately from ranked matches. Show exclusions, coverage and explicit omissions. Never infer worldwide novelty from no match. |
| 1 · Theoretical alignment matrix | [Structured rows](../services/api/research_navigator/evidence/matrix.py) include theory, construct, mechanism, comparison, population, effect, uncertainty and limitations. Missing fields can be unknown. | Researchers inspect cards and raw records. Add a side-by-side matrix with shared constructs, different measures, missing premises and links to exact evidence. Let a reviewer correct a cell and preview affected drafts without editing JSON. |
| 1 · Knowledge graph extraction | [Evidence graph](../services/api/research_navigator/evidence/graph.py) validates typed edges and source anchors separately from the DAG. | The signed case contains only provenance and support edges. Add a visual evidence map, distinguish disagreement from different scope and let a researcher challenge a relation. Test a real contested connection, a qualifier and two unrelated papers. No quota for invented links. |
| 1 · Section synthesis and gap analysis | [Synthesis](../services/api/research_navigator/evidence/synthesis.py) consumes both approved branches. Claims need a valid passage and exact quote. [Results](../apps/web/src/Results.tsx) shows passages and questions. | Each sentence has a single primary citation and gaps are free text. Represent cross-paper inferences with several premises, contrary evidence, scope and a missing link. Support “no gap established”. Reopen a gap automatically if a premise is withdrawn. |
| 1 · Adversarial testing and formal checks | [Structural checks](../services/api/research_navigator/assurance/structural.py), [Z3 rules](../services/api/research_navigator/assurance/rules.py) and [scope tests](../tests/unit/test_scope.py). | A solver checks reviewed numeric constraints with matched scope. The required word cap is specific to the pilot. Introduce typed domains with applicable scope fields. Show a conflict, a scope mismatch and insufficient information. Do not present a consistent number as proof of a theory. VADER is a separate experiment. |
| 1 · Inspect, collaborate, pause, revise and roll back | The [inspector](../apps/web/src/Inspector.tsx) exposes the upstream artifact on each edge. [Workflow tests](../tests/integration/test_workflow.py) cover human gates, pause, late results, schema changes, notes, revision conflicts and selective invalidation. | An edge shows the producer output. Different consumers can receive different subsets. Expose the exact consumed inputs and exclusions. Required-field edits are limited to existing fields. Demo accounts are switchable identities. Test two real operators on a new topic, including a conflicting edit. |
| 1 · Researcher decides when a section is ready | [Gate C](../services/api/research_navigator/workflow/project.py) checks approvals, audit completion, blockers and dispositions. Previous signatures survive revisions. | The existing recommendation requires three grounded shortlist slots and a pilot decision, which may be a decline. The [controlled signing test](../tests/integration/test_signed_recommendation.py) signs with empty generated gap and hypothesis arrays after manual links. Add a distinct **section approval** scope under Gate C with the same safety checks. Retain the original recommendation path and signatures. |
| 2 · Per-node heterogeneous models | [Gateway](../services/api/research_navigator/models/gateway.py) routes through LiteLLM. [Historical receipts](verification/assurance-2026-12-18.json) cover hosted frontier GPT-5.4, specialist role GPT-4.1 and local Qwen2.5 1.5B. Assignment changes invalidate dependents. | Expose task, reason, selected and actual model, privacy status, cost and affected descendants in the canvas. Demonstrate a specialist actually improving typed extraction or handling it reliably. Role labels alone are weak evidence. The three audit roles share one route. Astra experiments are separate. |
| 2 · Private or offline corpora | Private and offline paths reject cloud assignments. [Policy tests](../tests/integration/test_policy.py) and [local observations](verification.md) exist. | Independent traffic observation remains open. Show a disconnected local run with positive and negative controls and no silent fallback. Separate route enforcement from proof about all network traffic. |
| 3 · Decoupled judges before sign-off | [Auditors](../services/api/research_navigator/assurance/auditors.py) use three distinct prompts, frozen inputs and separate verdicts. [Sign-off tests](../tests/integration/test_signoff.py) exercise failed calls, critical findings, repairs and rechecks. | Independence is procedural. The three calls share a provider and model. Show one finding, rationale and exact proposed edit per relevant auditor with a full before/after recheck. Never count a flag as a repair. |
| 3 · Mechanistic coherence | Checks literal changes, source links, some category errors and contrary evidence. | The [scheduler](../services/api/research_navigator/workflow/scheduler.py) omits the explicit question from the audit candidate. Unreviewed [memory examples](../services/api/research_navigator/decisions/ranking.py) enter unrelated reviews. Freeze the question, theoretical thesis, reviewed matrix and scope with each candidate. Test two different theses on the same source text. |
| 3 · Forensic style scrubber | Some UI labels receive precise patches. [Repair rules](../services/api/research_navigator/assurance/findings.py) protect numerals, quotes, citations, qualifiers and negation tokens. | A direction reversal can pass that token check. Some other repairs are blocked or missed. Require safe, reviewable span edits, test rhetorical contrasts, imperative hooks and UI chips paired with genuine scientific negation, quotations and references. |
| 3 · Topological graph auditor | Detects missing paths, orphan papers, open premises and circular support. Separately lists single-source claims. | A genuine passage can coexist with an unverified inline author-year citation in synthesis prose. Reconcile every inline citation with the bibliography and evidence graph. Label low redundancy separately from missing support. Test an orphan, a cycle, a single valid edge and an invented reference. |
| Objective · Open source and benchmark | MIT licence, notices, setup instructions, a matched comparison, component tests, and supplemental published-paper experiments. | The local tree contains changes outside the local mirror’s last tracked main snapshot. Verify an exact candidate commit in a fresh checkout, include the new probes and required assets, and benchmark the user-facing path. Current GitHub contents were not checked remotely. |

## Evidence audit

**Signed AI-memory example.** I inspected the local stored snapshot read-only at the project and revision identified by [the recorded results](verification/phase1-results.json), revision 202. It contains two papers, five alignment rows, five grounded sentences, two counterevidence IDs, four gap statements, four hypotheses and four proposed tests. The evidence graph has 12 nodes and 10 edges, five linking passages to papers and five linking passages to claims. It contains no cross-paper relationship or formal rule. The numeric conflict shown in the demo comes from a separate controlled project. This distinction matters because an accurate trace can coexist with a weak synthesis.

**Quality benchmark.** The [recorded 94-call batch](verification.md#system-evaluation) compared four questions twice. Coverage was 7/16 versus 4/16, all gains on one question. Unsupported claims were 0/45 versus 1/36. Category errors were 2/23 versus 1/17. None of 24 individual auditor copies changed the original. In the separate fault exercise, 10 of 12 planted faults were found, both invented references were missed, and 16 additional flags yielded 38.46% precision. Six clean controls drew zero alarms. Of three changed challenge copies, two preserved meaning. The 68 initial ratings and 17 reconciliations were AI-assisted. Independent human assessment remains open.

The [benchmark runner](../services/api/research_navigator/evaluation/runner.py) intentionally uses a separate generation and judge path with [benchmark prompts](../prompts/benchmark) and [edit proposals](../services/api/research_navigator/evaluation/copies.py). This lets bad citations survive for scoring. It does not measure the complete production workflow, its reviewer decisions or the live repair-and-reaudit loop. Preserve it as a component experiment.

**Verification studies.** In the [two-paper comparison](comparison.md), an original-only prompt found one error, and a prompt with matched sources tied the workflow at two. In the separate local six-paper tool-enabled comparison both arms recovered four targets with zero false average alarms on two narrowly scoped controls. In [VADER](vader.md) both covered eight criteria on one study. Search and computation, prompts, denominators and costs differ between these experiments. No overall win rate can be inferred. The VADER result is a strong example of human review of model behavior. It cannot certify synthesis quality.

**Operational blocker.** The standard hosted gateway still enforces a $5 ceiling. The shared local ledger at review held $22.6815855 settled and $3.12984 reserved, $25.8114255 combined. The latest approved overall constraint was $30. Treat reservations as committed until reconciled. A positive reservation through this gateway would be rejected even though nominal headroom is about $4.19. Preserve the ledger and reconcile the effective policy before a hosted demonstration. This review changed neither limit nor charge and made no paid call.

**Release status.** Three of six team assurance exercises passed at the recorded checkpoint. P1-03 and P1-05 need independent traffic evidence. P1-06 needs independent human validation. These were deferred by the owner. The signed recommendation, an internal assurance pass and a release decision are distinct events. [Register](verification/checks.json) · [Network procedure](../ops/observer-kit/README.md).

## New executable review · T23

The [test suite](../tests/seismic/test_intent.py) uses fictional workshop studies and in-memory state. It invokes real scheduling, matching, validation, solver and repair code. The model double always returns a clean assessment so that the tests isolate what is transmitted or caught independently. **This is not an estimate of model accuracy.** No approval was saved. These are proposed acceptance conditions, not new sponsor rules.

| Open target | Observed behavior | What should make the test pass |
|---|---|---|
| Thesis | The submitted mentoring question was absent from the coherence payload. | Send the exact frozen thesis and scope to every judge. |
| Topic isolation | An unrelated review included LongMemEval examples. | Include only approved project-specific material. |
| Contrary evidence | The graph flagged an explicit contrary source. The synthesis citation pool omitted it after lexical ranking. | Retain a citable contrary passage or explicitly block synthesis when it cannot be included. |
| Gap scope | A worldwide novelty assertion passed the schema and structural checks. | Require a scoped evidence record or an explicit warning and review. |
| Semantic preservation | A style patch changed “reduced” to “increased” while preserving 12%. | Reject direction-changing edits at the style boundary. Human review and reaudit remain mandatory. |
| UI residue | The known Copy link control was cleaned. Expand details was missed. | Match legitimate interface labels safely and preserve real references. |
| Citation integrity | A fictional author-year reference survived alongside a genuine structured citation. | Require an explicit verified mapping or a blocking review. |
| Imperative hook | A planted rhetorical introduction survived the clean model double. | Flag for inspection without rewriting scientific facts. |
| Formulaic contrast | A planted stock contrast survived. | Flag the rhetorical pattern and preserve real scientific contrasts. |

Eleven controls passed, including gate bypass rejection, selective invalidation, identical private audit evidence, abstention, quote validation, disconnected claims, scoped conflicts, number preservation, known-chip cleanup, citation preservation and scientific negation. Some probes exercise only a single boundary. For example, an edit accepted by the patch helper has not yet passed Gate C.

### Reproduce the findings

From the repository root after [setup](../ops/setup.md), use the locked environment. These commands now run the repaired probes and new regressions. The original expected-failure markers were removed in M13.

```sh
.venv/bin/python -m pytest -q -rx tests/seismic
.venv/bin/python -m pytest -q --runxfail tests/seismic
RN_OFFLINE=1 RN_ENABLE_OPENAI=0 .venv/bin/python -m pytest -q -rs
npm test
npm run build
npx playwright test tests/e2e/canvas.spec.ts
```

At this review, T23 was **11 passed, 9 open**. The full offline Python suite including T23 was **442 passed, 16 skipped, 9 expected failures**. Frontend unit tests were **21 passed**. Browser tests against the locally compiled canvas were **8 passed**. Lint and the production build passed. I also exercised the separate concept walkthrough offline at 1360 and 390 pixels. Live model, network, and separately provisioned VADER tests were outside this run.

## Recommended next build

1. **Make the evidence reliable first.** Keep example grades out of unrelated work, bind the actual question and matrix to the frozen review, retain contrary evidence, validate citations in prose and guard the meaning of edits. Preserve originals and re-audit. Reconcile the hosted preflight locally. Pass the nine open T23 outcomes and paired clean controls. Add end-to-end tests wherever a local guard could still fail later.
2. **Build one faculty-facing review path.** A deliberate overclaim should be selectable in the draft. Highlight its source passage, theory, missing premise, contrary evidence and responsible workflow nodes. Allow a researcher to qualify a claim or change a matrix field without JSON. Preview invalidation, save the reason, show old and new evidence side by side, and rerun the affected work. Provide a standalone section decision that never certifies an unreviewed shortlist. Test a zero-gap outcome, a second domain, two sessions, a declined pilot and rollback.
3. **Benchmark the actual experience.** Freeze the papers, questions, labels and protocol before running. Use a fresh subject, paired flawed and clean drafts and a case with no defensible gap. Keep labels out of model input. Give the strongest single-prompt baseline the same sources, model and comparable tool access. Separately score the first draft, deterministic guards, each judge, combined proposal and human final. Count missed evidence, wrong alerts, correct repairs, new errors, meaning preserved, reviewer time, total calls and cost. Keep failed attempts in denominators. Two independent people should score the blinded outputs. Report per-case results and uncertainty. Avoid a superiority claim from a small demonstration.
4. **Package the exact tested version.** Confirm all five visible operations and eight edges in a clean install. Show source, route and prompt version, actual model, privacy mode and receipt for each executed node. Compare the package with the reviewed commit. Label offline examples and recordings. Require fresh approval for new paid runs or publication.

### Proposed evaluation protocol · Freeze before collecting new outputs

These are proposed engineering targets for a small pilot, not sponsor pass marks or measured results. Keep the mentoring walkthrough and existing memory, VADER and citation examples as development material. Choose fresh public literature outside that set.

**Track 1 · Test the research process.** Prepare six new questions in two fields. For each, have a domain reviewer preselect support, possible contrary passages, scope, relevant outcomes and acceptable abstentions. Include one case with no defensible gap in the reviewed corpus, one with insufficient evidence and one with incompatible outcome measures. Freeze the context and randomize presentation. Run both arms twice per question. This gives 12 paired observations but only six distinct questions. Report both question-level and repeat-level differences. Compare the actual approved workflow against one strong prompt given identical source versions, question, generation model and evidence access. Log extra model and human work. Give the baseline the same opportunity for human review in the assisted comparison. Separately score before either human intervention. Keep a tool-enabled baseline separate if resources allow.

**Track 2 · Test whether the safeguards work.** Use at least two independently authored cases for each row below with a clean twin. This yields 16 faults and 16 clean controls. Start from the same saved draft for all interventions. Submit them through the real production checks in an isolated test store. If ingestion or validation stops a case before the judges, credit that layer and mark the judge unevaluated. Preserve unmodified inputs and the reason for rejection.

| Fault | Clean twin | Expected action |
|---|---|---|
| Invented inline citation attached to a real passage | Correct source, year and version | Quarantine the unbound reference and request verification |
| Unjustified transfer between theoretical constructs | Same inference with an explicit bridging premise | Explain the missing premise and offer narrower language |
| Missing reviewed contrary result | Same result acknowledged with correct scope | Expose the exact passage and qualify the claim |
| Dangling claim or unclosed premise | One genuine support path | Flag the missing link without rejecting the single valid source |
| Circular support | Independent external premise without a cycle | Identify the circular dependency and block unsupported approval |
| Formulaic contrast or imperative opening | Scientific contrast or quoted instructions | Offer a localized edit and preserve scope |
| Pasted interface chip | Bracketed reference or a quoted UI term | Remove only the pasted control |
| Gap projected beyond the search scope | Question explicitly limited to the reviewed corpus | Require scope and supporting evidence or abstain |

**Track 3 · Test the workflow with people.** Ask two faculty reviewers unfamiliar with the example to find a disputed passage, change one outcome, observe the remaining valid branch, decide a finding, rerun and restore a previous revision. Record completion without help, time to source, wrong decisions and use of raw JSON. Proposed target is successful completion by both users without editing JSON, with the first source reachable within two deliberate clicks from its sentence. Keep usability participants separate from blinded assessors if they have seen outcomes.

**Scoring and release discipline**

- A detection counts only when it identifies the affected claim and correct failure category. Record extra flags. Compute precision from all flags, recall from all planted faults and the clean alarm rate from the number of clean drafts with any false alarm. Show denominators and missed cases.
- A successful repair resolves the labelled defect after recheck while preserving other facts, polarity, numbers, qualifications and valid evidence. Report successful repairs per planted defect, unsafe changes per changed copy and unchanged copies separately. Credit model, deterministic check and human edits separately.
- For synthesis, measure correct evidence links per factual claim, required contrary passages covered, unsupported or mis-scoped claims, unsupported gaps and appropriate abstentions. Have two independent assessors judge reasoning and language without seeing method labels or each other’s decisions. Preserve both assessments and adjudication. Never use a generating model as its own ground truth.
- Proposed go/no-go conditions for the demonstration are zero stale sign-offs, zero accepted fabricated references in the exercise, zero meaning reversals from accepted style edits and no lost reviewed counterevidence. A successfully blocked case is evidence of a safeguard. An incomplete model run is an execution failure. Include all scheduled cases in the report. A small perfect exercise would still need broader validation before any general accuracy claim.
- Add one operator-visible run record per case with source versions, excerpt locations, question, model IDs, hashes, decision versions, cost, wall time and active reviewer time. Keep hidden labels and private text outside model requests and public exports. Do not start live calls until the scope and budget are reconciled.

### A five-minute rehearsal to build toward

| Time | On screen | What the audience learns |
|---|---|---|
| 0:00–0:30 | A draft says that a checklist can replace mentoring because documentation became 12% faster. Clearly label this example synthetic. | A genuine number can support the wrong conclusion. |
| 0:30–1:20 | Start at the canvas. Alex changes the analytical lens. Show ingestion, the two branches, model assignments and Gate A. | The research method is editable and accountable. |
| 1:20–2:20 | Open the sentence. Highlight the two passages and a third missing premise. Select the evidence edge and the outcome cell. | Faster documentation is a different outcome from diagnostic skill. Different outcomes need no invented contradiction. |
| 2:20–3:20 | Sam qualifies the conclusion, reviews a style edit and restores a broken citation. Show the input diff, stale downstream approvals and unchanged branch. | Human judgment changes the computation. |
| 3:20–4:15 | Rerun all three auditors on the revised section. Show a remaining uncertainty, the sign-off boundary and an export. | The reviewer can defend exactly what was approved. |
| 4:15–5:00 | Show the matched benchmark with errors and limits. If time permits, use the VADER apostrophe as a second example of a reviewer decision. | The system is testable, and the audience can distinguish observed behavior from a paper error. |

This is a proposed rehearsal. The current recorded VADER-first tour remains unchanged. A real demonstration should use reviewed sources or visibly label controlled examples throughout.
