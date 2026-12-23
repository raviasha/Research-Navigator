# Requirements traceability matrix

**[Seismic sponsor statement → implementation → executable tests](seismic-matrix.md)** · [Original wording](reference/Seismic.md). Start there for the current coverage and evidence boundaries. This register retains the PRD line numbers, owners and change history.

[Revision 4](reference/Research_Navigator_Codex_Brief.md) · 17 December 2026 · [Milestones](superpowers/plans/2026-12-17-phase-1.md) · [Test definitions](acceptance.md)

[Verification and milestone status](verification.md) distinguishes tested behaviour, partial live observations, failures and open acceptance. The [six-check register](verification/checks.json) records the build rehearsal. The row IDs are local tracking IDs except for the six PRD check IDs. The source column gives PRD section and original line numbers or a dated change. Each row identifies the accountable workstream, delivery milestone and evidence a reviewer should demand. Test IDs refer to procedures, never to completed runs.

**PR** = Product and research · **CC** = Canvas and collaboration · **EM** = Execution and models · **AE** = Assurance and evaluation

## Sponsor obligations

These eight categories come from §1, lines 19–27. The team also commits to the six checks and the research decision workflow below. Retrieval and external citation checks are sponsor recommendations made mandatory for this build by the team.

| ID | Source | Obligation | Owner / milestone | Acceptance evidence |
| --- | --- | --- | --- | --- |
| S01 | §§1,3 · 21,66,86–90 | Editable executable DAG with a branch and merge | CC M1 | T02–T03 saved graph, cycle rejection and run history |
| S02 | §3 · 68–82 | Show all five named operations individually on the canvas | CC M1–M5 + M14 | T02, T04, T06–T07 one question completes all five · T25 |
| S03 | §§2–3 · 60–62,87–89 | Inspect every edge. Revise matrix, graph and synthesis. Regenerate protected outputs upstream | CC M1 + M14 | T02–T03 payload, diff, notes and restored revision · T25 |
| S04 | §§2–3 · 58–82 | Enforce human reviews on exact versions at A, B and C | CC M1, M5 | T03, T06, T08 blocked bypass, two sessions and signature |
| S05 | §4 · 119–131 | Three real model classes with per-node selection | EM M3 + M13 | T05 three receipts and changed assignment, with independent network proof after the hackathon · T24 |
| S06 | §5.1 · 137–153 | Three independent auditors with reviewable findings | AE M5 + M13 | T07–T08 three live records and rechecked edits · T23–24 |
| S07 | §7 · 279–334 | Compare harness quality against a matched single prompt | AE M7 | T12–T14 paired rates and raw drafts, with independent adjudication after the hackathon |
| S08 | §9 · 374–385 | Reproducible local open-source package | EM M8 | T15 clean installation, offline run, team licence and rerun material |

## Six internal Phase 1 assurance checks

Owner-approved timing change · 19 December 2026. The [sponsor checklist](hackathon.md) governs hackathon review. Independent traffic evidence for P1-03 and P1-05 and independent ratings for P1-06 are scheduled after the hackathon. Keep their recorded statuses and complete the original criteria before claiming full internal assurance.

[T15 demo](demo.md) · [Current evidence and reviewer requirements](verification.md) · [Latest recorded results](verification/phase1-results.json) · [18 December results](verification/assurance-2026-12-18.json) · [17 December records](verification/recheck.json) · [First attempt](verification/checks-first.json)

| ID | Source | Required demonstration | Owner / milestone | Acceptance evidence |
| --- | --- | --- | --- | --- |
| P1-01 | §§1,5.2 · 35,157–161 | Specialist proposes typed scoped rules, reviewer approves, local Z3 distinguishes incompatible and differently scoped observations | AE M4 | T06 conflict, separate 64-word scope, missing cap, corrected rerun and original history |
| P1-02 | §§1,3.1 · 36,94–100 | Uploaded-paper BM25 and grounded synthesis with abstention | PR M2, M4 | T04, T07 ranked top five, exact jump, exclusion, unsupported query and offline repeat |
| P1-03 | §§1,3.2 · 37,104–115 | Live public Crossref lookup, mismatched copy, unresolved states and no private traffic | PR M2, M3 | T04–T05 record comparison, retry, skipped check and network log |
| P1-04 | §§1,5.1 · 38,137–153 | Independent live LLM judgements on every frozen candidate | AE M5 | T07–T08 hashes, call IDs, evidence, verdicts, rationales, forced failure and retry |
| P1-05 | §§1,4 · 39,119–131 | LiteLLM routes frontier, distinct specialist and local open-weight model per node | EM M3 | T05 saved map, actual model change, selective invalidation, disconnected local run |
| P1-06 | §§1,7 · 40,279–334 | Measure each auditor against the same original and combined workflow against baseline | AE M7 | T12–T14 originals, copies, per-auditor diffs, retained failures, six metrics and controls |

## Canvas, sources and generation

| ID | Source | Requirement | Owner / milestone | Acceptance evidence |
| --- | --- | --- | --- | --- |
| W01 | §2 · 56–62 | Palette/templates, zoom, branch/status/history, inspector with source/schema/route/decisions, results and exports, status by text and shape | CC M1, M8 | T02, T15 tour including an approved section, claims, questions, opportunities and pilots |
| W02 | §§2–3 · 62,86–89 | Two named sessions, server permissions, proposed change, diff, comment, exact-version decision and stale-write comparison | CC M1 | T02 competing writes and cross-project denial |
| W03 | §3 · 66,82–90 | Drag, connect, remove, configure, save/reopen, run, prevent cycles, incompatible ports and gate bypass in UI and API | CC M1 | T02 client rejection and independent server rejection |
| W04 | §3 · 87–90 | Structured and JSON payloads, schema edits, links, notes, provenance, compare and non-destructive restore | CC M1 | T02 new child revision, old bytes readable, actor, time and reason |
| W05 | §3 · 88–90 | Stop dispatch on pause, show failure cause/retry, quarantine stale completions, resume current approved inputs only | EM M1 | T03 execution transitions, stale descendants and signatures, preserved sibling |
| W06 | §§3,6 · 70,167 | Capture thesis, hypothesis, contrast, outcome, important effect, setting, tools, time/cost limits and scoped search manifest | PR M2 | T04 terms, databases, dates, screening, inaccessible studies and novelty boundary |
| W07 | §§3,3.1 · 70–71,94–100 | Corpus Ingestion of readable PDF/text, stable source/version/hash, metadata, passage text, locator/offset, duplicate, exclusion and extraction log | EM M2 | T04 unreadable page isolated, new paper revision, embedded commands treated as text |
| W08 | §3 · 70–71,94–98 | Gate A admits reviewed versions only after passage/identity inspection and deduplication | PR M2 | T04 rejected sources disappear from fresh index, unresolved identity excluded from support |
| W09 | §3.1 · 94–100 | Project and revision scoped search, up to five, log method, query, rank, raw score, settings and index version, passage context and rejection | EM M2 | T04 known result opens exact location, rejected result absent on rerun, H2 isolated |
| W10 | §3.2 · 104–115 | DOI-only public lookup, preserve both records, normalised DOI/title/authors/year, diffs, time, origin and response reference | EM M2 | T04 matched, mismatch, unverified, cached, skipped and offline cases |
| W11 | §3.2 · 104–115 | Record local identity resolution on a version without overwriting registry status, invalidate changed metadata and recheck before C | PR M2, M5 | T04, T08 no unresolved citation signs, failed lookup alone never proves invention |
| W12 | §3 · 72–75 | Theoretical Alignment Matrix with every paper/claim field from line 73 and explicit unknowns | EM M4 + M14 | T06 row-to-source trace and reviewable correction · T25 |
| W13 | §3 · 66,74–75 | Knowledge Graph Extraction with typed, located relationships and stable paper, passage and claim keys, separate from the DAG | EM M4 + M14 | T06 merge with disagreements, missing links and definitions highlighted · T25 |
| W14 | §§3,5.2 · 75,157–161 | Gate B permits schema fixes, source exclusion or qualification, approves translation before solving and combined evidence after revalidation | AE M4 + M14 | T06 both branches revalidated, conflicts visible, timeout/ambiguity unresolved · T25 |
| W15 | §§3,3.1 · 76,96–100 | Section Synthesis uses admitted passages and IDs, linked facts, contrary evidence, limits, gaps, hypotheses, proposed tests and computed scores | EM M4, M6 + M13 | T07, T09 unsupported assertion omitted, missing or excluded IDs rejected · T24 |
| W16 | §§3,5 · 77–82,137–153 | Adversarial Stress-Testing on actual draft, human edit decisions, new candidate and fresh checks | AE M5 + M13 | T07–T08 accepted and rejected changes, no upstream return edge · T24 |
| W17 | §§3,5 · 78–82,153 | Gate C binds the section alone or the full recommendation with scores and roadmap, exposes prerequisites and source, requires current reviews, acknowledged warnings and cleared critical issues | CC M5, M6 | T08, T11 signature invalidated by any relevant revision, no study authority |

## Routing and assurance details

| ID | Source | Requirement | Owner / milestone | Acceptance evidence |
| --- | --- | --- | --- | --- |
| A01 | §4 · 121–131 | Frontier interprets theoretical tension and drafts, specialist parses schema/ontology/rules, local model extracts offline. Show deterministic work explicitly | EM M3 | T05 live public use of all three plus disconnected extraction |
| A02 | §4 · 127–131 | Persist task, template, output schema, actual provider, ID, endpoint class, time, usage, cost when available, errors, no silent substitution | EM M3 | T05 save, reopen, change and rerun, compare receipts |
| A03 | §§4,8 · 129–131,355 | Private derivations stay local across parsing, logs, retrieval, inference, evaluation and export. Block cloud before dispatch, disable telemetry, keep credentials server-side | EM M3 | T05 mixed inputs and private offline demonstration with redacted traffic proof |
| A04 | §5.1 · 137–139 | Separate prompts and calls, same frozen evidence/draft, no shared answers or self-assessment, disclose reused providers/models, require structured responses | AE M5 + M13 | T07 request manifest, receipts and incomplete call blocks · T24 |
| A05 | §5.1 · 143,147 | Mechanistic Coherence Judge evaluates theory, causation, context and measures | AE M5 + M13 | T07 catches retrieval vs accuracy and the tacit-expertise premise · T24 |
| A06 | §5.1 · 144 | Forensic Style Scrubber targets formulaic contrasts, commands and UI debris without damaging protected content | AE M5 + M13 | T07 targeted diff and preserved quote, negation, numbers, caveats and citations · T24 |
| A07 | §5.1 · 145 | Topological Graph Auditor combines traversal and model reasoning, checks endpoints, unused citations, open premises, cycles and support | AE M5 + M13 | T07 orphan and circular pair found, valid single reference passes · T24 |
| A08 | §5.1 · 149–153 | Code checks references, spans, locators, schema, IDs, paths, units, metric and approvals. Preserve full finding contract and require adjudication | AE M5 + M13 | T07–T08 structural failure cannot be overruled by a model · T24 |
| A09 | §5.2 · 157–161 | Compare ordered numerical measures under identical scope, retain intervals and rounding, build allowlisted expressions only | AE M4 | T06 four outcome states, claim IDs, incompatible constraints and source links |

## Research decision and live pilot

| ID | Source | Requirement | Owner / milestone | Acceptance evidence |
| --- | --- | --- | --- | --- |
| R01 | §§1,6 · 22–25,171–190 | Three ranked testable hypotheses, each with comparator, outcome, conditions, pro/con evidence, unresolved question, assumption, score change and next test | PR M6 | T09 expand any score and trace judgement to evidence |
| R02 | §6 · 173–190 | Configurable six-term ROS, frozen rubric, reviewed ratings and factors, explicit unknowns, no double penalty, full-precision ties and one-step sensitivity | PR M6 | T09 reproduce H1/H2/H3, H1 tie, reversal and unknown/hold cases |
| R03 | §6 · 192–226 | Explain H3 replication, rank checks by decision impact and cost, show ranges, readiness, uncertainty and conditional branches for each hypothesis | PR M6 | T09 qualitative roadmap, no unsupported probability claims |
| R04 | §§3,6 · 78–80,224–238 | Offer bounded H2 coverage then timing, display protocol, tool, cost, data, criterion and stop rule, require explicit authorisation | EM M6 | T10 coverage/exclusions, blocked alternative and cancel with no side effects |
| R05 | §6 · 228–236 | Reuse pinned RN-BM25-1.0, fixed 20 questions/979 sessions with 27 sealed, per-session word parity, label-free ranking and exact BM25/ties | EM M6 | T10 three cap regressions, label mutation and per-session counts |
| R06 | §6 · 236–264 | Five alternating repeats, scale by 2,278/979, bounded execution, use fresh device timing, keep retrieval direction separate | EM M6 | T10–T11 compare 128 and 64, retain 256 check, stalled run no credit |
| R07 | §6 · 238–250,266–273 | Separate admissibility decision, configurable budget and 20% reserve, no duplicate points, withholding preserves old decision | PR M6 | T11 threshold boundaries, smaller budget, reversed outcomes, failed attempt and explicit repeat |
| R08 | §§3,6 · 79–90,264–275 | Accepted evidence starts linked run, recompute affected grades, rerank all, refresh roadmap and audit before new signature | CC M6 | T08, T11 changed and unchanged ranking explanations, old signature unusable |
| R09 | §6 · 266–275 | Save attempts with configuration and provenance, distinguish unavailable, invalid, inconclusive and negative outcomes, reopen, reconsider or replicate deliberately | EM M6 | T11 history, receipt import/export, idempotence and changed-resource proposal |

## Evaluation, packaging and hand-off

| ID | Source | Requirement | Owner / milestone | Acceptance evidence |
| --- | --- | --- | --- | --- |
| E01 | §§1,7A · 25–27,281–283 | System benchmark separate from H2. Licensed corpus or import recipe, hash and passage sheet, proposed two development and four held-out prompts | PR M0, M7 | T01, T12 frozen rights, inputs and split |
| E02 | §7A · 282–285 | Matched synthesis settings in both arms, two attempts per held-out prompt per arm. Preserve baseline, raw workflow, combined machine and signed versions separately | AE M7 | T12 sixteen original slots, eight matched pairs, conflicting spans untouched and all extra work logged |
| E03 | §§7A,7C · 285–296,328–332 | Two independent shuffled reviews, original labels, reconciliation, six denominators, completion, cost, time and labour, failed/empty drafts explicit | AE M7 | T12 raw counts, changes, N/A and zero coverage on failure |
| E04 | §7B · 300–311 | Separate hidden challenge with two variants and one clean control per defect family | PR M7 | T13 twelve faulty and six clean, target/type detection, false alarms and preservation |
| E05 | §7C · 315–332 | Freeze eight workflow originals, three independent repair copies per original, no regeneration, no addition of overlapping gains | AE M7 | T14 twenty-four planned pairs, per-copy harm and coverage |
| E06 | §7C · 328–334 | Verified correction and net error arithmetic, keep failed, unchanged and unevaluable rows, distinguish warning from fix | AE M7 | T14 calculation and failure tests, export hashes, diffs, provenance and adjudication |
| E07 | §§1,8 · 42,338–355 | Stable IDs, append-only records, full contracts, server-validated operations, access-controlled data | EM M1–M8 | T02–T15 inspect persisted records and reject invalid writes |
| E08 | §§1,9 · 31–52,359–383 | One public workflow and local private example, six evidence records, live demonstration and clearly marked replay | CC M8 | T15 release checklist with owners, reviewers, run IDs, links, status and blockers |
| E09 | §9 · 361–385 | Four workstreams, 25-hour checkpoints, clean install and complete reproducibility bundle, publication only by team authorisation | EM M8 | T01, T15 release inventory and two separate rerun guides |

## Approved scope change

On 18 December 2026 the project owner designated **Phase 2** for Discovery and moved the full studies described as Phase 2 in Revision 4 §10 to **Phase 3**. The owner subsequently requested concise questions, satellite image readiness and help with mismatched report IDs. These extend M9. The original PRD and Phase 1 obligations remain intact. The following requirements come from this decision. See [M9](superpowers/plans/2026-12-17-phase-1.md#phase-2-discovery) and [T16](acceptance.md#phase-2-discovery).

| ID | Source | Phase 2 requirement | Owner / milestone | Acceptance evidence |
| --- | --- | --- | --- | --- |
| W18 | 18 Dec · Discovery | Turn a rough idea into a copyable prompt for a manual literature search. Import a matching `RN-DISCOVERY-1` report and guide recovery within authorised projects without rebinding | CC M9 | T16 public prompt, valid JSON and Markdown imports, stale or malformed report rejection, privacy checks |
| R10 | 18 Dec · Literature | Show the search boundary, supporting and contrary findings, limitations and proposed gap. Distinguish reported studies from admitted primary sources | PR M9 | T16 unresolved lead, library and registry status before Gate A, link to a current approved paper, exclusion and counterexample |
| R11 | 18 Dec · Feasibility | Review reported data access and required fields. Offer an optional local CSV or EuroSAT GeoTIFF readiness check with separate authorisation and evidence decisions | EM M9 | T16 missing columns, incomplete rows, invalid rasters, duplicate images, met and unmet thresholds, withheld and admitted results, no H2 credit |
| R12 | 18 Dec · Refinement | Create a bounded workflow question and retain the source protocol and separate saved drafts. Explain how study limits and reviewed feasibility affect the question and next step | PR M9 | T16 contrasting outcomes, explicit adoption into Workflow, stale dependencies and preserved signatures |

## Phase boundaries

X01 retains the Phase 1 exclusions. Phase 2 adds the manual report exchange and a bounded data check only. X02–X04 belong to the Phase 3 roadmap.

| ID | Source | Boundary | Design consequence |
| --- | --- | --- | --- |
| X01 | §§1,6 · 25,167 | Phase 1 excludes exhaustive search, synthetic datasets, user trials, reinforcement learning, full-paper generation, additional execution tools and external discovery | Keep the approved paper workflow and fixed H2 protocol. The researcher conducts any external search separately in Phase 2 |
| X02 | §§10.1–10.2 · 389–414 | Full-study designs, sizing, registered analysis and Gate D | Retain versioned hypotheses, decisions and hashes. Gate C cannot launch anything |
| X03 | §§10.3–10.4 · 416–430 | Tool registry, connected or manual full jobs, inference, study report and Gate E | Preserve provenance, attempt IDs and dispositions. Keep ROS separate from future scientific inference |
| X04 | §§10.5–10.7 · 432–485 | Adaptive study history, follow-ups, protected splits, power examples and future release checks | Phase 3 should preserve failed attempts and revisit a branch through a new linked run. Keep workflow graphs acyclic and reserved cases sealed |

## Phase 2 extension approved on 19 December

The owner requested both entry points, three separate scores, bounded independent experiments and one published GitHub reproduction. The original Revision 4 and the signed Phase 1 record remain unchanged. The [Create](discovery.md) and [Verify](verify-research.md) flows share a local catalogue. Study automation remains deferred to Phase 3.

| ID | Milestone | Required behaviour | Evidence |
| --- | --- | --- | --- |
| R13 | M10 | Accept ranked, literature-only hypotheses and cited evidence with a documented search boundary. Preserve v1, no-gap and settled reports. | T17 · report validation and wrong-brief tests |
| R14 | M10 | Collect resources and explain feasibility, blockers and uncertainty. Compare opportunity, feasibility and pilot promise separately. | T17 · resource and missing-value tests |
| R15 | M10 | Recompute provisional priorities with ties and show the reason for changes. Keep signed ROS separate. | T17 · paired example and handoff |
| V01 | M11 | Preserve an existing section, extract claims, references and repository leads, retain unsupported statements. | T18 · import, permissions and self-evidence tests |
| V02 | M11 | Map exact Gate A passages, separate deterministic and independent AI reviews, revise and recheck. | T18 · missing, invalid, stale or late reviews |
| V03 | M11 | Separate local evidence summary, reviewer notes, changes, scoped receipt attachments and redaction. | T18 · public versus private tests |
| P01 | M11 | Propose scoped experiments with limits, require separate execution and evidence decisions. | T18 · permissions, stale or duplicate actions, privacy |
| P02 | M11 | Run paired CSV and nearest-neighbour pilots with measured completeness, promise, exclusions and adverse outcomes. | T18 · score, integrity and threshold tests |
| P03 | M11 | Reproduce the published Figure 6 measurements from an immutable GitHub release and compare spatial patterns independently. | T19 · [reviewed receipts](verification/figure6.json) and supply-chain checks |
| D01 | M11 | Present creation, manuscript verification, publication reproduction and system evaluation in one recorded tour. Preserve the paused satellite pilot and distinguish each evidence scope. | T15, T17–T19 · joint tour browser test and offline replay |

## M12 · Verify a paper (owner extension, 19 December 2026)

| ID | Milestone | Obligation | Acceptance evidence |
|---|---|---|---|
| V04 | M12 | Review a full PDF or UTF-8 paper locally, screen reviewed sources, preserve additional context and scoped verdicts, and distinguish unverified statements from supported ones. | T20 · extraction, isolation, review invalidation and full report download |
| V05 | M12 | Challenge every-unit or average claims using approved paired observations and a separate admission decision. | T20 · direction, exclusions, margin equality, sensitivity and admitted witness |
| V06 | M12 | Compare a single prompt with the audited route using the same model and evidence. | T20 · [recorded Astra comparison](../apps/web/public/verification-benchmark.html). Separate from P1-06. |
| V07 | M12 | Retain the [three-way historical comparison](comparison.md), inspect both numerical challenges and export redacted evidence. | T20 · unit toggle, source arithmetic, offline export and matched control |
| V08 | M12 | Discover earlier open literature from the original paper and year. Require displayed queries and public opt-in. Keep admission separate. | T21 · privacy, correction exclusion, late jobs, original-only comparison and receipts |
| V09 | M12 | Retain VADER versus Astra as a verification extension, rerun pinned code with adversarial controls and require separate reviewer decisions on admission and warnings covering polarity reversals, negation, metric differences and data consistency. | T22 · [protocol and limits](vader.md), isolated execution, local receipt, recorded export |

## M12 · Sponsor intent review

[Review against the owner-supplied Seismic text](seismic-review.md) · T23 probes S01–S03 and S05–S06, with existing S04 and S07–S08 evidence reviewed separately. The nine proposed quality targets do not change sponsor terms, internal release gates or the signed recommendation.

## M13 and M14 · Approved sponsor alignment

The [test matrix](seismic-matrix.md) tracks S01–S08, I01–I09, M14-A–C and P1-01–06. Append changes to this register and update the test matrix, plan and acceptance procedures together.

| Work | Owners | Acceptance |
| --- | --- | --- |
| M13 · I01–I09 | AE, EM | T23 retains all 20 original controls and targets. T24 tests frozen context, citation, style, retrieval and cost limits. |
| M14 · M14-A–C | CC, EM | T25 traces draft → graph → matrix → exact passage and checks versioned edits in both branches. |
| M13–14 · register | PR, AE | T26 checks IDs, links, test targets and the status register. Independent validation remains separate. |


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

## M16 · T28 · Owner-requested review at all operations

Extend S01–S07 with an opt-in question, response, evidence and revision cycle on every operation. Preserve all three gates and the DAG. A model cannot accept its own work. Record previous attempts and test the same model on fixed evidence with one prompt and iterative feedback. [Implementation and tests](seismic-matrix.md#m16--t28--iterative-evidence-review) · [Evaluation](verification/m16.md).

## M17 · T29 · Revision quality

S02–S07 require traceable review and evaluation. The owner requested stronger questions, evidence-backed corrections and a measure of each revision. Preserve exact before and after references, require review of evidence losses and report quality separately from coverage. [Measured results](verification/m17.md).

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

| Sponsor link | Acceptance condition | Proof |
| --- | --- | --- |
| S02, S06 | A malformed item leaves valid findings visible. Incomplete judges block signing. Explicit measurement mismatches require review. | assurance/auditors.py, assurance/metrics.py, tests/seismic/test_m25.py and test_guards.py |
| S02–S06 | A distinct same-passage recovery must improve evidence coverage without losing prior coverage. Assess independently, retain all versions and reserve up to five more routed calls. | workflow/recovery.py, workflow/correction.py, ResearchGuide.test.tsx and tests/e2e/m20.spec.ts |
| S01, S03, S04 | Optional local F1 validation requires an exact plan, separate execution and evidence decisions, stale-result protection and Gate C acknowledgement. Preserve direct audit paths. | workflow/experiment.py, Experiment.tsx, tests/seismic/test_m25.py and tests/e2e/m16.spec.ts |
| T37 · S07 | Retain the frozen scoring key, invalid outputs and denominators. Separate proposed changes from retained drafts and local experiments. | [M25 evaluation](verification/m25.md) |

## M26 · T38 · Correcting unsupported assertions

S02, S03 and S06 require a visible distinction between lost scientific qualifications and corrections of unsupported claims. Require an exact original fragment, replacement, same-passage excerpt and a matching guide gain. Hold missing markers or uncertain mappings. A correction cannot excuse a switched hypothesis, missing control or new audit issue. S04 keeps all human gates. S05 uses the existing comparison route. S07 repeats the frozen evaluation. See [M26 results](verification/m26.md).

## M27 · T39 · Corrections, fixed predictions and two scoring views

- S02, S03, S06. An exact correction can stand on its own. Require a unique same-passage mapping, disputed wording, supported replacement and cited text. Keep source limitations, contradictory judgments and blockers visible.
- S03–S05. The server owns the starting hypothesis list during correction. Show it to the routed writer for test design and keep it out of editable output. Preserve independent reviews and human control over substantive changes.
- S07. Report validity and frozen scores separately from scientific content on the same evidence. Include malformed responses in both planned denominators. See [M27 validation](verification/m27.md).

## M28 · T40 · Evidence-backed hypothesis refinement

- S02–S04. In guided live review bind the selected gap to two distinct cited studies, a search boundary and missing comparison. Distinguish a potentially consequential open comparison from absent reporting, a resolved question or uncertainty. Permit explicit withholding.
- S02, S04, S06. Require an endpoint common to prediction and test, controls and a refuting condition copied from the test. Check opposite relations in a consistent comparator order and require reviewer confirmation. A design hold can override a model ready verdict.
- S05 and S07. Retain route controls, frozen common items and invalid-output policy. Use new precommitted evidence keys for unfamiliar papers. Preserve blocked cases. See [M28 validation](verification/m28.md).

## M29 · T41 · Individual claim corrections

- S02–S04. In claim-only mode bind replacements to original IDs and passages. Preserve evidence, gap scope, limitations, predictions and tests. Show attempted changes and reasons before human review.
- S05–S06. Preserve route and privacy policy. Reassess the changed draft with independent evaluation, three audits and fixed-identity meaning review. Require support for every edit. Retain the original on failure.
- S07. Repeat M28 on the same frozen rubric. Keep blocked results and diagnostic runs separate. See [evidence](verification/m29.md).

## M30 · T42 · Keep useful evidence under review

- S02–S04, W13–14, A09. Keep a structurally sound graph when a located numerical translation fails validation. Preserve the original, show the reason and require the reviewer to explain each exclusion before solving. Gate B remains separate. Never allow an unlocated claim or a model-supplied approval.
- S02, S05–S06, W15. Link targeted questions to claim IDs and exact retrieved wording. Request a supported edit or an explanation. Preserve routing, prior evidence, independent reassessment and researcher control.
- S07. Distinguish replay on saved cases from fresh paired measurement. Preserve the frozen M29 score.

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

## M50 · Researcher-led review

Owner clarification and [operation guide](m50.md). The cap is a project decision. Seismic requires inspectable state and human control.

| ID | Sponsor mapping | Behaviour and implementation | Acceptance |
|---|---|---|---|
| M50-1 | S01 S03 S04 | New projects activate mandatory review before execution in main.py and workflow/project.py. | test_m50.py exercises all five stops and separate A/B/C. |
| M50-2 | S02 S03 | ReviewRounds.tsx shows question, answer, evidence and hold. | m16.spec.ts and canvas.spec.ts |
| M50-3 | S04 | workflow/dialogue.py and rounds.py cap questions at five per node across revisions. | test_five_and_stop and test_five_turns_persist_after_revision |
| M50-4 | S02 S05 | Scoped retrieval and a local executor answer challenges. | test_rejected_and_invalid_evidence and test_new_live_api_five_stops_and_fresh_answers |
| M50-5 | S04 S05 S06 | Review authority, production auditors and benchmark call roles remain separate. | test_role_dispatch and test_new_live_api_five_stops_and_fresh_answers |
| M50-6 | S07 | evaluation/m50.py and m50_local.py compare a single local prompt with a researcher simulation, using Codex in place of Astra by owner direction. | test_simulated_boundaries and isolated trial |
| M50-7 | S03 S08 | Immutable decision records retain actor, evidence, rationale, version and late responses. | test_hold_and_followup and test_workflow.py |

No change to the signed baseline, model classes, experimental permissions or P1-01 through P1-06.

## M51 · Researcher authorship

| Sponsor mapping | Application decision | Verification |
|---|---|---|
| S01–S04 | New projects pause for researcher decisions. The reviewer can direct downstream operations and write a proposal from selected passages. Only exact quotations can be saved. The saved revision needs fresh review. | workflow/researcher.py, ReviewRounds.tsx, ResearcherProposal.tsx, tests/seismic/test_m51.py, tests/e2e/evidence.spec.ts |
| S05–S06 | Default synthesis requests evidence extraction and reserves the proposal for the researcher. All three auditors receive the same version, including the researcher’s design. A section alone may explicitly withhold a hypothesis. | workflow/scheduler.py, workflow/rounds.py, workflow/project.py, tests/seismic/test_m50.py |
| S07–S08 | Frozen common criteria, opposite-order anonymous packets and separate reviewer scores. Local simulation creates no project sign-off. | evaluation/blind_pair.py, tests/seismic/test_m51.py |

Existing projects keep their saved workflow. No new assurance threshold or change to P1-01 through P1-06.

## M55 · Adaptive research guidance

Owner clarification supersedes M50-3 in the interactive workflow. Question counts are informational. A simulated review may stop early and takes its ceiling from the run protocol.

| Sponsor mapping | Decision and evidence | Verification |
| --- | --- | --- |
| S01, S03, S04 | All five operations support repeated questions on the current version. A reviewer can hold, choose another path, revise or explicitly continue. Guidance cannot sign A/B/C. | workflow/rounds.py, ReviewRounds.tsx, test_m50.py, m16.spec.ts |
| S02, S05, W18 | Local LiteLLM suggests an action with source context. Public projects offer both manual prompts regardless of advice. Private projects omit external prompts. A matching report stays unverified. | workflow/guidance.py, Guidance.tsx, test_m55.py |
| S06–S08 | No change to the three auditors, benchmark rubric or historical approvals. The simulation CLI freezes the chosen limit separately. | evaluation/m50_local.py, test_simulation_protocol, test_simulated_boundaries |

### M56 · Question assistant choice

| Sponsor trace | Behaviour | Evidence |
|---|---|---|
| S03, S04, W18 | Public manual ChatGPT handoff binds the pasted answer to a brief. An unverified reply leaves the stage pending. | Guidance.tsx, workflow/guidance.py, test_m56.py, m16.spec.ts |
| S05, W18 | Select installed Ollama weights by node or question. Hosted questions require explicit consent, a public live project, online service, configured key and ledger controls. Recheck current state before dispatch. | AssistantChoice.tsx, workflow/project.py, models/gateway.py, main.py, test_m56.py |

### M57 · Model review at gates

| Sponsor and internal IDs | Owner clarification and implementation | Proof |
|---|---|---|
| S03–S05, W18 | On public stages and Gates A–C, offer a manual research exchange or direct review. A researcher selects the best accessible account model, including the free default, and can accept, edit or override advice. A configured API remains independent and opt-in. | Assisted.tsx, workflow/assisted.py, test_m57.py, Assisted.test.tsx |
| R01–R03, R08–R09 | Replace illustrative inputs through claim binding and provisional grading. Equal scores share rank. Equally urgent checks keep display order. | decisions/planner.py and test_m57.py |

### M59 · Gate C planning endorsement

| IDs | Scope | Validation |
|---|---|---|
| S03–S05, W18, R01–R03 | Preserve the complete hypothesis set and record a provisional lead separately from live synthesis authoring. Freeze source-linked versions, optional supporting project, limitations and tests. Earlier grades remain historical. | workflow/planning.py, Planning.tsx, test_m59.py |
| S04, P1-04 | Three independent account reviews are manually reported. Three local LiteLLM planning checks carry distinct receipts on one frozen input. A critical objection requires revision or a separate source-bound human rejection. Acknowledge residual limitations and record reasons per role. | test_m59.py, Planning.test.tsx |
| S04, P1-01 through P1-06 | The planning signature is a versioned application record only. No promotion of preview, account replies or planning checks to live release, signed study, or acceptance evidence. Retain the existing live release checks. | evaluation/release.py, workflow/project.py and seismic regression suite |

W15 and R01–R03 also cover the native multi-question edit in ResearcherProposal.tsx and workflow/researcher.py. Test one selected revision, retained open questions, retained protocols and mandatory downstream re-review in test_m59.py.
