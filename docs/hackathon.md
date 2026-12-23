# Research Navigator · Seismic submission review

BMS REBOOT 2.0 Faculty Hackathon · M59 · Team review copy

[Sponsor wording and implementation map](seismic-matrix.md) · [Inspect a synthesis in the application](demo.md#inspect-the-evidence). The independent traffic and human checks remain separate from this review.

**Main demonstration** · Open [the journey to Gate C](../submission/Gate-C.html) and the [consolidated summary](../submission/Summary.md). The researcher reviews the evidence, challenges the control and endorses one provisional lead. Phase 3 is deferred.

**Separate benchmark** · Open the [synthesis walkthrough](../submission/Demo.html). Challenge an overclaim, trace its denominator and identify the missing head-to-head test. Inspect the [matched evaluation](verification/m15.md).

**Optional experiment** · [Reproduce VADER](vader.md) and change only an apostrophe. Show the tie on evidence coverage, Astra’s extra finding and the difference between a mismatch and a reviewer-confirmed error.

**Second case** · [Recheck two published claims](comparison.md). Open Compare, then choose **Match the units**. The same model with matched evidence tied Navigator on discovery. Show what the numerical checks add.

A faculty researcher has two decisions to make. Which idea deserves the next experiment? Which claims in an existing report can the evidence support? Research Navigator gives both decisions an inspectable workflow, with separate model tasks and human approval.

**Start here.** Open the standalone Gate-C.html in the submission folder for recorded evidence. For the working application, follow [setup](../ops/setup.md), open [Start](http://127.0.0.1:8765/#start) and use a disposable Preview project. Follow the [presenter guide](demo.md). Reviewers of the blind benchmark must avoid the demo, source tree and reports until their returns are complete.

## Six sponsor deliverables

The [Seismic challenge on the official portal](https://reboot2.bmsit.ac.in/#problems) maps to the eight implementation rows in our [matrix](requirements.md). This table indexes the evidence supplied by the team. The jury assigns the marks.

| Deliverable | Demonstration | Evidence |
|---|---|---|
| Editable graph with five operations · S01–02 | In Workflow, inspect ingestion, alignment matrix, graph extraction, synthesis and adversarial testing. Trace the parallel branches into synthesis. | [Architecture](architecture.md) and [canvas tests](../tests/e2e/canvas.spec.ts) |
| Inspectable connections and review gates · S03–04 | Open a connection, propose an edit and restore an earlier revision. Show the reviewer gates for sources, claims and the final recommendation. | [Review procedure](acceptance.md) and [recorded signature](verification/phase1-results.json) |
| Per-node model selection · S05 | Show frontier GPT-5.4, specialist GPT-4.1 and local Qwen2.5 1.5B. Identify one changed assignment and its downstream effects. | [Route records](verification/assurance-2026-12-18.json) and [offline procedure](../ops/offline.md) |
| Three auditors · S06 | Inspect the coherence, style and citation graph verdicts on a frozen draft. The three calls used distinct prompts and shared GPT-4.1. | [Audit evidence](verification.md) and [manuscript review](verify-research.md) |
| Matched single-prompt comparison · S07 | Present the 94-call benchmark, failures and clean controls. The human ratings were AI-assisted. | [Results and limits](verification.md#system-evaluation) and [reproduction procedure](../ops/reproduce-benchmark.md) |
| Working prototype and source · S08 | Demonstrate a sample project, show the original evidence and explain a decision. | [Setup](../ops/setup.md), [source guide](../README.md), [MIT licence](../LICENSE) and [notices](../NOTICES.md) |

## What the evidence supports

**Current case.** The allocation walkthrough follows evidence review, technical feasibility, the revised control and the signed Gate C planning preference. The earlier scoring and benchmark examples below have separate scopes.

**Earlier research example.** The satellite survey returned three research directions. The initial ranking used opportunity, feasibility and pilot promise. The original selection won five of six comparisons with random subsets but followed list order. A subsequent image-guided method failed the stability rule, so the team paused that direction before testing classification. Its result is pending evidence review. The earlier ranking is historical.

**Verify research.** A claim about answer accuracy misrepresented a source describing session retrieval. The demonstration reveals the correction. A separate [Figure 6 check](reproduction.md) recomputed the five published statistics from released data. The negative correlations explain the rounding caveat. The finding covers this release and this calculation only.

**Evaluate the workflow.** Coverage increased from 4/16 to 7/16, entirely on one question. All 24 individual auditor copies remained unchanged. The challenge identified 10 of 12 planted faults and missed both invented references. There is no demonstrated reduction in errors attributable to the proposed edits. The results are provisional and cannot establish general superiority.

## Post-hackathon validation

The owner approved this change to the submission criteria on 19 December 2026. It supersedes the timing of the three internal requirements in Revision 4 for hackathon submission only. Preserve the [original register](verification/checks.json), all six tests and human gates. The following additional evidence remains necessary for full internal assurance.

| Open record | Owner and completion evidence |
|---|---|
| P1-03 · Citation privacy | Execution team and reviewer verify skipped private registry traffic under continuous independent monitoring. Public DOI match and mismatch tests already ran. |
| P1-05 · Offline model routing | Use the same controlled session to verify routing, model descendants and resolver activity from startup through shutdown. Reconcile positive and negative controls with no unexplained gaps. Follow the [operator guide](../ops/observer-kit/README.md). |
| P1-06 · Independent benchmark review | Two eligible people privately assess shuffled outputs, preserve their original judgements and resolve disagreements against evidence. Append the human result alongside the existing AI-assisted report. |

No independent zero-egress certification or independent human approval is claimed. Hackathon submission, repository publication and production release are separate decisions. The team has authorised preparation for review only.
