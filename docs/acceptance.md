# Research Navigator testing and acceptance

[Requirements matrix](requirements.md) · [Implementation plan](superpowers/plans/2026-12-17-phase-1.md) · [Pilot evidence](pilot-review.md)

T01–T15 define Phase 1 acceptance. See the [verification report](verification.md) for results, limitations and the six evidence records. Run all six against one approved workflow, one small permitted public corpus and one local private example. A controlled fault tests recovery. A replay explains earlier evidence. Neither replaces a required live call. [T16](#phase-2-discovery) covers Phase 2 separately.

## Separate decisions

| Decision | Authority | Evidence required |
| --- | --- | --- |
| Run this small pilot, then admit its result | Researcher, in two separate decisions | Exact protocol, inputs, limits and stop rule first. Raw result, uncertainty and affected score term second |
| Sign this recommendation at Gate C | Authorised reviewer | Current A/B approvals, reviewed pilot disposition or documented alternative, stable evidence, complete checks for the exact candidate and signature over its draft, scores and plan |
| Review the hackathon submission | Team owner | [Sponsor deliverables](hackathon.md), working demo, benchmark report with limitations, source and setup evidence |
| Confirm full internal assurance after the hackathon | Release reviewer | Complete all six internal checks, including independent offline verification for P1-03 and P1-05 and blind human assessment for P1-06 |

Signing a particular report does not certify the build. None of these decisions authorises a full study.

### Evidence register design

One row per check per test run. Store check ID, named owner, reviewer, **passed / failed / blocked**, run ID, durable evidence link and blocker when present. Generate IDs only at execution or recorded preflight blockage. A blocked attempt links to its diagnostic record. Preserve retries and prior statuses. Attach the build version, workflow hash, timestamp and live, controlled, cached or replay origin to each evidence bundle.

| Check | Owner | Reviewer role | Minimum linked evidence |
| --- | --- | --- | --- |
| P1-01 | Assurance | Faculty reviewer | T06 approved translations, before/after constraints, scoped solver records and correction history |
| P1-02 | Product | Canvas lead | T04 and T07 index manifest, result list, source jump, exclusion, abstention and disconnected repeat |
| P1-03 | Product | Assurance lead | T04 and T05 live DOI pair, unresolved cases, original status, private skip and network log |
| P1-04 | Assurance | Faculty reviewer | T07 and T08 three independent live calls, frozen hashes, dispositions, failed audit and fresh retry |
| P1-05 | Execution | Canvas lead | T05 three receipts, saved and edited routes, affected state and disconnected local processing |
| P1-06 | Assurance | Two independent reviewers | T12–T14 paired rows, hidden challenge results, adjudications, failures, costs and export |

## Test layers

Run deterministic schema, graph, solver, ranking, scoring and arithmetic checks on each relevant change. Use disposable stores and labelled test doubles to exercise server permissions, provider failure and migration paths. Use two independent browser contexts for collaboration. Reserve live tests for authorised provider traffic, genuine public metadata, offline inference, H2 and measured evaluations. During the disconnected run start capture before the app and stop after review. Use per-process network logs and a loopback-only network boundary. Verify that the capture can detect an outbound attempt in a separate public control. Preserve redacted destinations, timestamps and counts. A blank or unvalidated capture is insufficient.

### T01 — Readiness and data freeze

Confirm the local environment and pilot checksums. Establish two named sessions, permitted papers, reference passages and counterevidence, one local-only case, two development prompts, four sealed evaluation prompts, controlled defects and a reviewer roster. Smoke-test actual routes, public DOI, offline machine and local Z3 after approval. Log dependency failures. Keep the expected labels and held-out material inaccessible to generation during development.

### T02 — Graph and collaboration

Create a project, edit the five visible node types and a fan-out/merge. Drag, connect, remove, configure, save and reopen. Attempt a cycle, wrong port and bypass of each mandatory gate through both editor and direct API. Require rejection. Open every edge in structured and JSON views, inspect linked data and schema, propose a valid change, reject an invalid schema change, comment and decide as a second person. Verify that a stale concurrent save offers a comparison without losing either user's work. Reject unauthorised project access. Restore an older artifact as a new revision and retain all prior bytes and decisions.

### T03 — Execution and invalidation

Start, pause during an active branch and verify no further dispatch. Edit its input or model route, then deliver its earlier result. Quarantine it, mark affected outputs and signatures stale and leave the sibling untouched. Resume only current approved work. Fail, retry and inspect both attempts. Interrupt and reopen a run. Verify that the scheduler reconciles pending work and cannot submit one paid request twice on a repeated click.

### T04 — Ingestion, retrieval and identity

- Capture question, effect, limits and search boundary. Upload two readable papers. Include a duplicate, an unreadable page and a passage containing embedded commands. Check version hashes, offsets, exclusion reasons and inert text. Add a new paper as a revision. Gate A requires human inspection.
- For a genuine public DOI perform a live Crossref match and compare the same DOI against a deliberately incorrect title in a separate copy. Preserve original fields and show conflicts. Test missing DOI, no match, timeout, cache and service failure. Distinguish mismatch, unverified and skipped. Verify documented local resolution leaves the original result visible.
- Query only the approved project and corpus revision. Show at most five results, with query, rank, raw BM25 score, method, index settings, source, locator and surrounding passage. Verify a known passage ranks in the first five and its draft citation opens that exact location. Reject a passage, exclude the paper, renew approval and confirm the stale passage disappears. Try an unsupported question and a cross-project ID. Require abstention and no unsupported signed assertion. With networking disabled repeat the complete two-upload search, location, citation, exclusion and unsupported-question sequence. Use local identity evidence and local generation.

### T05 — Routing and privacy

Save and reopen per-node task, route, template and schema. On public material exercise frontier interpretation/drafting, distinct specialist schema and rule production and local extraction. Inspect actual provider, model ID, endpoint class, elapsed time, known usage/cost and any errors. Reassign one node to a different eligible model. Verify identity, stale descendants and unchanged independent work. Disable a route and require an explicit failure.

Disconnect external networking. Start from a clean local profile, upload the private example, retrieve, infer and review locally. Mix a private parent into a public branch and try assigning a cloud model. Prove pre-dispatch refusal, explicit local reassignment, registry skip and **zero external requests** across all relevant processes. Check receipts, exports and logs for leaked credentials or source text. A cloud-only node must remain blocked until reassigned.

### T06 — Matrix, evidence graph and Z3

Check all §3 matrix fields and located relationships, shared IDs, explicit unknowns, unresolved definitions, branch disagreement, corrections and revalidation. Require a specialist-proposed, source-linked translation and human approval at B before solving. Reject invalid operators and generated code.

| Input using a copy of the recorded H2 result in a new review run | Expected result |
| --- | --- |
| Mixed minus user-only Recall@5 = +5 percentage points at 128 words, plus Δ ≤ 0 for the identical run and scope | Conflict with both constraints, claim IDs and locations |
| Compare the 128-word observation with −5 points at 64 words | Not comparable across those scopes. Keep both observations |
| Missing cap, ambiguous translation or solver timeout | Unknown with unresolved finding and clarification route |
| Remove the false inequality by reviewed correction and rerun | Consistent for the corrected scope, original conflict retained |

Vary method order, units, population, split, protocol and estimate ID. Prevent accidental cross-scope conflicts. Preserve qualifications, rounding and intervals. Satisfiability establishes only internal consistency. Revalidate both branches before approving combined evidence.

### T07 — Grounded synthesis and three live auditors

Provide the approved passages and IDs to the generator. Open linked claims, counterevidence, limitations, gaps, hypotheses and tests. Reject invented or excluded passage IDs, broken quote spans and metric changes even if a model approves them. On a marked test copy freeze evidence and candidate hashes. Make one separate live LiteLLM request for each auditor, with independent instructions, no generator self-assessment, peer verdicts or expected labels.

| Auditor | Required discriminating cases |
| --- | --- |
| Mechanistic Coherence Judge | Session Recall@5 described as answer accuracy produces a category mismatch despite a valid DOI. Inferring all tacit expertise from automation of written procedures requires a missing premise or narrower claim. Inspect supported, contradicted, insufficient and category-mismatch outcomes |
| Forensic Style Scrubber | Find the pasted chip, editorial command and formulaic contrast. Inspect a targeted removal. Protect real quotations, mathematical negations, numbers, metric, caveats and citations |
| Topological Graph Auditor | Combine traversal and a model critique. Detect a missing endpoint, orphan, unused citation, unsupported component and two claims supporting only one another. A degree-one reference receives contextual review and passes when valid |

Verify receipt and finding fields against the [record contracts](architecture.md). Identify any shared model or provider. Distinguish registry identity, passage support and path connectivity. Require human adjudication before labelling a reference fabricated.

### T08 — Human correction and final sign-off

Force one failed audit and one malformed response. Each blocks C until a valid live retry. Record accepted and rejected edits, review an exact-version diff in session two and re-audit every revised candidate with three fresh calls. Change citation metadata and require identity recheck. Independently test blocks for missing signatures, stale inputs, fabricated references, unsupported central claims, invalid paths, unresolved solver conflicts and unacknowledged warnings. An LLM cannot clear a structural defect. Sign only the current version. Restore an earlier artifact, verify the signature is unusable and demonstrate recovery.

### T09 — Score and plan

Freeze a configurable rubric per comparison. Compute one ROS per hypothesis as the sum of weight × (rating / 2) × evidence factor. Use ratings 0, 1 or 2 per §6, direct 1, indirect 0.5 and missing/unverified 0. Require a linked justification per grade. Preserve unknown as a separate value with zero provisional points. Avoid penalising the same disagreement twice. This ranks investigation priority, never probability of truth.

| Illustrative points | Weight | H1 conditional dates | H2 assistant replies | H3 BM25 facts |
| --- | --- | --- | --- | --- |
| Novelty | 25 | 6.25 | 6.25 | 0 |
| Significance | 20 | 20 | 20 | 20 |
| Unresolved evidence | 15 | 7.50 | 3.75 | 3.75 |
| Benchmark suitability | 15 | 15 | 15 | 15 |
| Execution feasibility | 15 | Unknown | Unknown | Unknown |
| Contribution | 10 | 5 | 5 | 2.50 |
| **Provisional ROS** | **100** | **53.75** | **50.00** | **41.25** |

Verify descending order, full-precision ties and rank sensitivity to a plausible one-step reversal. Changing H1 unresolved evidence from 2 to 1 ties H2 at 50.00. Preserve the original judgement, source and reason. H3 gets no novelty points because Wu Table 9 already tests the comparison. A verified failure of benchmark fit, feasibility or isolation puts the project on hold. An unknown prerequisite permits provisional investigation only.

Each candidate needs a target population, outcome, supporting and contrary evidence, limiting assumption, run delta and next test. The worked example uses session Recall@5.

| Candidate and proposed comparison | Evidence anchor in §6 | Conditional next step |
| --- | --- | --- |
| H1 · For temporal questions, filter dates only on explicit ranges versus always using an 8B model's inferred range | Wu Table 4, temporal subset | Prespecify and count explicit ranges. If adequate compare filters with the model fixed, otherwise narrow the claim or find other public data |
| H2 · On assistant questions, compare mixed versus user-only indexing at equal budgets | Hu PDF p. 13, assistant omission | Confirm roles, references and equal word counts, then measure time. If coverage fails seek another benchmark or reconsider H1. Leave model-token equality open |
| H3 · Add user facts to raw sessions versus raw sessions alone for BM25 | Wu Table 9, direct prior test | Check preprocessing and fact extraction settings. Replicate only if a reference result would change a future indexing decision |

Rank checks by possible decision change and cost. Show readiness, plausible score range and branches. Use qualitative priority without justified probabilities and utilities. Explain why a low-cost check could close H2's 3.75-point gap.

### T10 — Live H2 measurement

Use the [fixed protocol and case-level invariants](pilot-review.md). Preview the existing coverage manifest, protocol, budget, tool, stop rule and criterion. Cancel before authorisation and verify no computation, attempt or score update. After explicit approval validate the development sample, speaker coverage, references, exclusions, label isolation and equal word budgets. Record any coverage failure as a blockage and offer an alternative. If valid, run the 128-word pilot on the demo device. Repeat at 64 with its own approval. Exercise 256 in regression. Check all deterministic ranks and hits against the stored reference. Change a valid gold label in a test copy and verify both rankings stay unchanged. Exercise timeout and failure with zero score credit.

### T11 — Admissibility, reranking and memory

Use the five fresh paired timing observations, scaled individually by 2,278/979, for the full projected range. For a saved 50.00 H2 baseline and a 10 s budget with a 20% reserve, test these outcomes.

| Projection or decision | Expected handling |
| --- | --- |
| Maximum ≤ 8 s, valid timing | If accepted, rating 2 × indirect factor, +7.50 to 57.50 |
| Minimum > 8 s and maximum ≤ 10 s | If accepted, rating 1 × indirect factor, +3.75 to 53.75 and tie H1 |
| Range straddles 8 s or 10 s, missing or invalid timing | Unresolved, no credit, propose controlled repeat |
| Minimum > 10 s | Withhold credit, examine alternatives and hold if hard failure is verified |
| Evidence withheld | Keep raw record and prior decision, including any earlier accepted score |

Retest with a smaller budget, reversed retrieval direction and a tie. Equal timing must always give the same proposed score. Store raw results, uncertainty and proposal separately. Accept once, produce a new linked run, rerank every candidate and show old/new terms, ranking, roadmap and rationale. Recheck T08 before signing. Withhold a second measurement without undoing the first. Reopen, export and validate a receipt import, reject a changed hash, suppress accidental duplicates and allow reasoned replication under a new ID. Retain failed attempts and distinguish invalid, unavailable, inconclusive and credible negative outcomes. Changed resources may reopen a proposal without starting work.

### T12 — Matched system benchmark

Freeze the approved evidence and the §7 reference sheet before evaluation. Use the proposed two development prompts and four held-out prompts. For each held-out prompt run two repetitions of both arms. Keep all **16 generation slots** and **eight matched comparison pairs**. Match task, permitted papers/excerpts, citation directions, synthesis model, context/settings, output limit and rubric. Record upstream human interventions, extra calls, tokens, cost, latency and labour.

Keep raw baseline, raw workflow, combined machine proposal and separately human-edited or signed versions. Apply non-conflicting proposals to a separate unsigned copy. Leave contested spans unchanged and flag them. Compare baseline with combined proposal before human prose edits. Two reviewers independently assess shuffled, blinded versions against the sources. Preserve both initial labels and reconcile disagreements. Only a signed report is research output.

| Reported measure | Numerator | Denominator |
| --- | --- | --- |
| Fabricated references | Human-adjudicated invented or nonexistent references | Distinct references in that output |
| Unsupported claims | Inadequately grounded factual claims | Checkable factual claims |
| Category errors | Invalid construct or measure transfers | Reviewed inference claims |
| Disconnected citations | Links without a valid evidence path | All citation links |
| Style artefacts | Confirmed unwanted spans | Candidate word count divided by 1,000 |
| Evidence coverage | Correctly addressed required items | Reference-sheet items |

Report raw counts, valid denominators, paired changes, completion, timings and costs. Use N/A for undefined rates. An empty or failed draft is a failed attempt with zero coverage. Missing error observations stay missing. Limit any claim to the four held-out prompts.

### T13 — Controlled auditor challenge

Use two distinct faulty variants and one matched clean example for each of fabricated citation, category error, unsupported extrapolation, style fragment, disconnected citation and circular reasoning. Keep these **12 faulty and six clean** examples distinct from development and naturally occurring errors. Hide expected labels from all model prompts. Count a true detection only for the correct target and type. Export TP, FP, FN, precision = TP/(TP+FP), recall = TP/(TP+FN) and false alarms on clean controls, with counts and N/A where needed. Check repaired meaning, qualifiers, numbers and evidence.

### T14 — Individual auditor contributions

Freeze each of eight original workflow drafts with its passages, graph, references and three independent responses. Apply each proposal once to its own unsigned copy of that original. Never regenerate the underlying text. Compare eight originals against each auditor's edits, **24 planned pairs**. Trace one row per auditor back to the same draft. Keep effects separate because errors can overlap.

- Preserve stable defect IDs, two independent original assessments, full-context edit reviews, disagreements, new defects, coverage changes, timings, costs and failure states.
- Errors after = errors before − verified corrections + new errors. Net removed = corrections − new errors. Three before, two genuine fixes and one new error give two after and one net removed. Include a net-negative example.
- A flag alone or removal of required evidence earns zero fixes. A failed repair keeps the original comparison copy and zero fixes. Include failed and unchanged repairs in the evaluable denominator whenever the original exists. Retain missing originals in planned totals as failed generation and show the evaluable count separately. Never fill missing results with zero errors.
- Export original hashes, diffs, provenance, initial labels, adjudications, per-row original errors, verified fixes, unresolved originals, new errors, total after, net removed, coverage change, failure, time, cost and normalised rates. Report registry identity separately. Release requires a complete report even if gains are null or adverse.

### T15 — Clean installation, rehearsal and release

1. From a clean checkout install locked dependencies and load the permitted manifest. Show edit, cycle rejection, live DOI match and mismatch, ranked passage at source and abstention.
2. In session two inspect an edge, comment, review the scoped rule and change one saved model route. Explain the difference between same-scope conflict and different word caps.
3. Demonstrate the wrong measure, broken edge and pasted label, three live records, failed check recovery, edited candidate, restore, stale approvals and recheck.
4. Explain H3's zero novelty, run the authorised 128-word H2 branch and review timing. Show an admissible live result in a newly rescored and re-audited run, even if the order stays unchanged. If no evidence is admissible, preserve uncertainty and mark the demo step blocked. Show the 64-word reversal and test withholding separately. Sign only the rechecked recommendation.
5. Show the complete system report, individual contributions, controls and failures. Switch to disconnected local processing, present the outbound log and open all six evidence records. Demonstrate labelled replay separately.

**Package inventory** — Source, team-chosen open-source licence and notices, lockfiles, setup and offline guide, secret-free sample configuration, architecture diagram, sample import manifest, workflow export, redacted traces, six acceptance records, regression suite, labelled benchmark pack with isolated answers, before/after measurements, raw counts, known limitations and separate H2 and system reproduction guides. Verify the exported evidence links on a clean machine. Prepare locally and wait for explicit team publication authority.

| Judging area | Marks | What to show |
| --- | --- | --- |
| Innovation | 20 | Source-to-decision trace and changed ranking |
| Technical feasibility | 25 | Editable graph, saved routes, restore and local run |
| Verification and rigour | 20 | Paired changes, clean controls, adjudications, costs and limitations |
| Impact | 20 | Faculty decision, private path and reusable workflow |
| Usability and documentation | 15 | Second reviewer, sign-off, setup and rerun instructions |

## Phase 2 Discovery

### T16 — From research interest to a refined question

**M9 · W18, R10, R11, R12** · [Approved scope change](requirements.md#approved-scope-change)

Use a disposable unsigned project and two sessions. Save the signed Phase 1 project's revision and signature hash for comparison. Use controlled local reports for repeatable tests. Keep external searches manual and limited to permitted public ideas.

1. **W18 — Prompt and import.** Start with a paragraph describing an idea. Verify that the public prompt specifies the idea, brief ID and `RN-DISCOVERY-1` output. A shareable prompt must omit private project text. Exercise paste and file import with raw JSON and Markdown containing one fenced JSON block. Reject wrong brief IDs, duplicate keys, dangling study references, oversized reports and stale revisions. Verify that a failed import preserves the previous revision. Include embedded instructions and confirm that the application neither executes them nor fetches linked pages.
2. **R10 — Literature.** Include a supporting study, a contrary result, a limitation and an inaccessible study. Check that the search scope remains visible. Match one lead to a library paper. Confirm the registry status is visible before Gate A and the approved count stays zero. Admit the paper through Gate A, then exclude it. The link must reflect the current corpus. No report entry can supply an approved passage, settle novelty or approve a gate.
3. **R11 — Feasibility.** Try a missing dataset and restricted access. Check required fields before attempting a local sample. Require authorisation first. With a minimum of two complete rows, use three rows including one blank required value. Expect two complete rows. Raise the minimum to three and expect a shortfall. Remove a required column and check that the result identifies it. Test separate admission and withholding, including an adverse observation. Check that pending and withheld results grant no credit and that sample rows stay out of history, logs and exports.
4. **R12 — Refinement.** Compare the original idea with the proposed population, comparison, outcome and conditions. Identify the counterevidence, unresolved assumptions and the next test. Check how an admitted data shortfall changes the recommendation. Adopt the question explicitly, reopen it and check stale dependencies. Reject unauthorised decisions and stale writes. No automatic gate approval, H2 credit or Phase 3 study may follow.

**M9 follow-up.** Send a valid report to another brief. An authorised match must point to the right project without exposing a nonmember project or importing the data. Check a several-thousand-character proposal and unbroken long values. The draft must fit 1,000 characters and preserve the full source fields for review. Save an edit as Alex and verify it cannot bypass Sam’s handoff.

For a EuroSAT multispectral dataset with no CSV fields, use controlled georeferenced TIFFs, exact pixel duplicates, a malformed file, wrong dimensions, blank RGB, invalid spatial tags and a missing permission. Confirm the minimum, separate review, read-only pending question, adverse hold, receipt and no raw file persistence. Do not accept split manifests as images. Inspect the authorised live training sample separately. Its receipt establishes no class accuracy, full-corpus integrity, cue validity or power.

Confirm that private and offline use sends no data externally. Preserve the original signed project, the fixed H2 evidence and the benchmark. Record controlled checks separately from any live observations. T16 cannot close any of the six Phase 1 checks.

### T17 — Compare opportunities in Discovery

M10 · R13–R15. Verify the v1 import and v2 schema with up to five candidates, unknown resources, no gap, rejected extra scores, missing references, tied ranks and settled proposals. Try the [resource walkthrough](discovery.md). The original literature order remains available. A reviewed pilot changes only its matching candidate's inputs. Show both old and new priorities. A blocked alternative cannot be recommended. The researcher explicitly hands the selected question to the existing workflow. Tests live in `tests/integration/test_opportunity.py` and `tests/e2e/discovery.spec.ts`.

### T18 — Review a section and run independent pilots

M11 · V01–V03, P01–P02. Follow [Verify research](verify-research.md) in an unsigned project. Keep the original and unsupported statements, reject self-evidence and unresolved links, guard reviewer actions and invalidate stale reviews. Inspect malformed model output, a late response and corrected text. Test the redacted summary and private restrictions. Compare data limits, signed-project refusal, missing pairs, ties, duplicates, adverse results and a decision with or without credit. Confirm local raw CSV rows never enter the project. Run the manuscript, lab and independent pilot tests and `tests/e2e/research.spec.ts`. For the optional controlled local-model probe use `RN_OFFLINE=1 RN_ENABLE_OPENAI=0 RN_TEST_MANUSCRIPT_LOCAL=1 uv run --frozen pytest -q tests/integration/test_manuscript.py -k opt_in` with Qwen running.

### T19 — Reproduce one bounded published measurement

M11 · P03. Inspect the [paper, dataset and method](reproduction.md). Check hashes, a three-point arithmetic control and forced timeout. The normal test suite uses a synthetic worker control and inspects saved results without repeating the real experiment. A reviewer must approve each new real run and separately decide its evidence scope. Test that altered inputs cannot reach the worker, that a negative correlation can produce different bins under floor and truncation, and that the independent grid pilot cannot award research priority points. Compare the saved receipts' result hashes and verify the original signature and benchmark remain unchanged.

### D01 · Combined demonstration rehearsal

T15 and T17–T19. From Start open the recorded tour, reveal the adverse satellite finding, inspect the Figure 6 caption discrepancy and navigate to the six release records. Check that only local presentation assets load. Verify the standalone copy offline with no live actions. The tour must preserve historical scores, the scope of each human decision and outstanding independent checks. Keep all blind reviewers away from the demo until both independent returns are complete.

## T20 · Paper verification and challenge (M12, V04–06)

Exercise the full upload path in tests/integration/test_manuscript.py and tests/e2e/research.spec.ts. Require page numbers, file digest, no links without Gate A, no automatic promotion of retrieved evidence, context invalidation after edits, local-only judging, no private download, and explicit reviewer admission before reporting measured results. Check both threshold directions, ties, insufficient rows and a leave-one-out reversal. Open the recorded comparison in Benchmark. Confirm both prompt and input digests match within each pair, and inspect the source, correction, counterexample and scope. Neither these cases nor simulated tests count toward P1-06.

### M12 · V07 · T20 — Historical verification demo

Use the [three-way comparison](comparison.md) as the first chapter. Verify the original-only, retrieved and challenged results against the frozen records. Check both unit settings, the seven differences and the downloadable evidence in the joint tour test. Keep the matched single-prompt control visible. This recorded demonstration cannot satisfy P1-06 or independent human review.

## T21 · M12 / V08 · Original-only public lookup

Verify local preview, reviewer permission, version checks, no dispatch for private or offline projects, explicit public consent, domain and date filtering, notice rejection, late-result quarantine and no implied approval. Run the literature unit and manuscript integration tests plus the research browser suite. For the separate live comparison, start with original extractions and publication years, freeze automatically retrieved packets and log missing sources. Score top-three detection separately from auditing and local numerical checks. No correction documents, handpicked references or retry of adverse judgements.

### T22 · M12 / V09 · VADER

Run tests/integration/test_vader.py and tests/e2e/research.spec.ts. Include RN_TEST_VADER=1 only on the provisioned host. Check actor, consent, altered inputs, failed receipt, separate admission, invalid or repeated verdicts, rationale, confirmation and downloaded decision. Expect 0.881166 archived tweet correlation, 34 reversals, the unchanged repeated-word score and twelve warnings. Check that model findings retain their scope, drafts stay separate when changing warnings and saving advances to an unresolved warning. Verify offline navigation and both evidence downloads. Synthetic reviewer actions in isolated tests confer no real approvals.

### T23 · M12 · Sponsor intent review

Run `.venv/bin/python -m pytest -q --runxfail tests/seismic/test_intent.py`. All 20 original probes must pass without expected failures or skips. The [review](seismic-review.md) separates deterministic checks, model input inspection and prior live observations. A successful rehearsal supplies no new live evidence or human approval.

### T24 · M13 · Research integrity

Run tests/seismic and tests/integration/test_audit_context.py. Require identical submitted questions, scope, matrix and frozen evidence across judges. Reject stale context. Keep unrelated example material out. Retain approved contrary evidence outside the five ranked hits with its own provenance. Abstain when there are no hits. Check the nine I01–I09 regressions against clean controls, including a reversed effect with the number unchanged, a fabricated inline reference, scientific negation and a legitimate citation. Verify the gateway respects settled costs and all unresolved reservations after a restart. Use a disposable ledger.

### T25 · M14 · Evidence workspace

Run the frontend tests, build and run tests/e2e/evidence.spec.ts with Chrome. Explore the clearly labelled mentoring example and compare claim 2 with the qualifying passage. Require no project writes. In a separate disposable two-paper preview, follow a result to its graph and inspect the original passage. Edit a matrix field with a reason and observe the preserved graph and stale B and C. Add a contradictory relationship, prevent duplicates, retain the matrix and inspect that conflict from Gate B. Check inaccessible passages, missing graph nodes, multiple claims and narrow layouts. No test approves real evidence.

### T26 · M13–14 · Traceability

Run tests/seismic/test_traceability.py and the T26 browser test in tests/e2e/evidence.spec.ts. Verify that Release reads the same rows, searches all four groups and keeps build coverage separate from project approval. The [matrix](seismic-matrix.md) must cover all S and P1 IDs in the owner register, all nine fixes and all three interactive tasks exactly once. Reject absent files, misdirected links, missing test functions, disabled original probes, mismatched assurance status or missing T24–26 references. Review the original clauses for semantic coverage whenever scope changes.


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

### T38 · M26

Run tests/seismic/test_m26.py and apps/web/src/ResearchGuide.test.tsx. Verify a supported narrowing may be proposed while a missing hedge, false anchor or hypothesis relabelled as a correction cannot clear review. Confirm pending human decisions remain unsigned. Report invalid baseline outputs with the frozen denominator and valid pairs separately.

### T39 · M27

Confirm a grounded correction works without a second gain and missing source anchors still fail. Verify generated edits cannot reverse the original predictions. Inspect the scorecard for separate format and scientific results with every planned output represented, including malformed submissions. Run the T38/T39 tests, review UI checks and browser regressions.

### T40 · M28

Run tests/seismic/test_m28.py with the guided and team regressions. Confirm one-source, uncited, missing-only and answered cases cannot qualify. Check reversed refutations, changed metrics and missing controls. Preserve incomplete and adverse outputs. Inspect the new-paper benchmark exercise in tests/e2e/m28.spec.ts.

### T41 · M29

Run tests/seismic/test_m29.py and tests/e2e/m29.spec.ts. Require one eligible edit alongside an invalid one, stable source identity, no evidence regression and fresh checks before proposal. Hold missing or changed meaning and incomplete reviews. Keep automatic scores unchanged by human exceptions. Inspect [results](verification/m29.md).

### T42 · M30

Run tests/seismic/test_m30.py, tests/seismic/test_m29.py and apps/web/src/M30.test.tsx. Check mixed rule lists, missing and stale decisions, non-reviewers, forged links, reapproval, source matching, writer rationale and preservation of prior evidence. Confirm a replay cannot count as a fresh live evaluation.

### T43 · M31

Run tests/seismic/test_catalogue.py. Resolve implementation and test links, mutate a snapshot and confirm rejection. Retain earlier run pins.

### T44 · M32

Run tests/seismic/test_catalogue.py, tests/integration/test_workflow.py and tests/e2e/m33.spec.ts. Inspect recorded evidence and distinguish incomplete judges, withheld experiments, superseded revisions and gate authority. Confirm experimental switches cannot modify production policy.

### T45 · M33

Run tests/seismic/test_comparison.py and tests/e2e/m33.spec.ts. Check hidden keys, shared drafts, failed slots, repeats, blinded packets and unresolved disagreements. Follow the [local comparison guide](verification/m31-m33.md) for live evidence. Independent quality assessment remains open.

### T46 · M34

Run tests/seismic/test_m34.py, tests/seismic/test_m20.py and tests/e2e/m34.spec.ts. Check blank plan repair, preserved content, a rejected second failure, separation of a refuted proposition from the supported measurement, rubric weights and omitted-rule comparisons. Check the held quote is visible even when a rating is high. Follow the [trial record](verification/m34.md) to distinguish automated scoring, human review and signed workflow decisions.

### T47 · M35

Run tests/seismic/test_m35.py, apps/web/src/M35.test.tsx and tests/e2e/m35.spec.ts. Confirm all three catalogue entries, divergent predictions, missing-control holds, an explicit version-bound reviewer choice and separation of a proposal from execution. Check the [trial record](verification/m35.md), frozen protocol and historical M34 replay. Model ratings do not meet the independent human assessment requirement.

### T48 · M36

Run tests/seismic/test_m36.py, apps/web/src/M36.test.tsx and tests/e2e/m36.spec.ts. Confirm stale or unlocated decisions stay open. Confirm a merged proposal receives a fresh check and a reviewer cannot silently close remaining issues. Reconcile the [original and corrected benchmark](verification/m36.md) against the receipt ledger before reporting. Human research sign-off remains separate.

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

### M50 · S01–S08

Exercise tests/seismic/test_m50.py, the historical sign-off fixture and the controlled new-project path separately. Browser checks cover canvas, evidence, m16 and release. For a trial, inspect the actual model receipts, inputs, versioned decisions and each quote against its assigned source. Never count simulation as independent human validation. See [M50](m50.md).

### M51

For a fresh project run tests/seismic/test_m51.py and the controlled path in test_m50.py, plus the M51 browser case. Check that an altered quote is rejected, a stale proposal cannot be promoted, and accepted decisions on other branches are excluded. Inspect both blind graders' individual marks before interpreting a mean. A single familiar question cannot demonstrate generalisation.

### M55 · Advisory search decisions

Run tests/seismic/test_m50.py and test_m55.py and tests/e2e/m16.spec.ts. Ask beyond five turns, switch versions and verify that the reviewer remains in control. Override a continue suggestion, open both prompts, return an earlier matching report and reject mismatches. Verify that private projects lack prompts. Run simulation boundary tests at different limits. For the live local check inspect the gateway receipt and selected excerpt separately. An accurate passage address does not establish that the model interpreted it correctly.

### M56 · Routing checks

Run pytest on tests/seismic/test_m56.py and Playwright on tests/e2e/m16.spec.ts. Check missing weights, private and offline restrictions, changed permissions while queued, one-call consent, wrong brief rejection and manual reply with stage pending. Hosted dispatch uses a test double. Verify installed names via /api/local-models. A real hosted answer requires separate budget approval.

### M57 · Account review

Run tests/seismic/test_m57.py and apps/web/src/Assisted.test.tsx. On a public project select a gate and create a direct review prompt. In a fresh chat use the strongest available model or account default. Return the JSON with the same brief ID. Check the suggested next step and amend or override it. Recording a choice must leave the gate unsigned. Verify an earlier version remains historical, private projects cannot exchange, no API dispatch occurs and a tie preserves every candidate. The account model is self-reported. Test live audits separately.

### M59 · Gate C planning only

Use the planning panel on Gate C for public, grounded question sets with A and B approved. The planning path supports one synthesis per workspace and an optional matched supporting workspace. Resolve additional coverage obligations or active experiments in the live workflow. Check all three independent public chat imports and all three local calls. Inspect each warning and disputed passage. Record a specific rationale for each rejected critical finding or revise and repeat the checks. Confirm that changed dependencies make the signature stale. Check that preview remains ineligible for live export. The application hash records integrity within the local version history. Account model and reviewer identity depend on manual attribution and project session roles.
