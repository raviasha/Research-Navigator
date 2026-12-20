# Phase 1 verification record

18 December 2026 · Research Navigator · [Presenter guide](demo.md) · [Acceptance criteria](acceptance.md) · [Six records](verification/checks.json) · [Measured results](verification/phase1-results.json)

**Hackathon review update · 19 December 2026.** See the [sponsor deliverables](hackathon.md). The owner moved independent offline capture and human benchmark assessment to post-hackathon validation. Three of six internal exercises passed at the earlier checkpoint. Full internal assurance remains open. The release decision, pilot admission and Gate C are independent. The project owner approved this recommendation at Gate C.

## Evidence at the submission checkpoint

The public paper project is **AI memory · Live assurance**. The application retained Gates A and B, the five corrected claims, an empty paper rule list, the unchanged benchmark and all earlier versions. The live call ledger totals US$1.6835355 of US$5, including the US$0.808570 benchmark. There are 0 open reservations. The ledger records model usage estimates for this workspace.

| Check | Technical exercise | Verified evidence and limit |
|---|---|---|
| P1-01 | Passed | Reviewed specialist translations in a separate controlled project. Z3 detected the planted same-cap conflict and distinguished the 64-word result. The public paper workflow contains no corresponding numerical rule. |
| P1-02 | Passed | Three targeted queries ranked the intended passages first. An unrelated query returned nothing. Five citations opened at the correct context. Revision 72 corrected Wu Table 9 while preserving the complete retrieval and quote anchors from revision 71. Two isolated private rehearsals also opened citations, abstained and excluded the rejected paper. |
| P1-03 | Blocked | Live Crossref matched Hu and detected the altered title. Wu retains its unresolved lookup plus an approved local identity. Private lookup was skipped. Independent zero-egress proof is incomplete. |
| P1-04 | Passed | Three live, separately prompted GPT-4.1 calls assessed the exact current candidate. The controlled failure blocked completion and a fresh retry succeeded. The judges share a model and provider. |
| P1-05 | Blocked | Live local Qwen 2.5 1.5B, GPT-4.1 and GPT-5.4 calls and reassignment were observed. Independent offline traffic proof remains incomplete. |
| P1-06 | Blocked | Live batch `31f0c39e783e49968730abd9872ecec5` finished 94/94 calls. The 68 initial ratings and 17 reconciliation decisions used AI assistance. Fresh independent human assessment is required. |

**Why the project counter differs.** The current project has 1 of 6 passes. The Release panel distinguishes this build rehearsal from current project approvals. The solver exercise belongs to its test project. The synthesis generation receipt matches the original draft. The human edit changed that draft's hash. Both exercises remain blocked as project-level passes. The three model routes ran across different revisions. P1-05 also needs all three current receipts from one live run. The current audit alone has matching evidence and meets its technical check. The release screen keeps the original run IDs. Independent human review remains outstanding.

## Ranking and pilot

The project owner approved three source links and eighteen starting grades. The original scores were H1 53.75, H2 50.00 and H3 41.25. Current order is **H2 57.50 → H1 53.75 → H3 41.25**. The reviewer admitted 128-word timing once, adding 7.50 indirect feasibility points to H2. Retrieval direction earned no credit.

| Cap | User only | Mixed | Change | Projected time | Evidence decision |
|---|---:|---:|---:|---:|---|
| 128 words | 18/20 | 19/20 | +5 pp | 20.30 to 27.29 ms | admit |
| 64 words | 19/20 | 18/20 | -5 pp | 13.96 to 22.05 ms | withhold |

The [project snapshot](verification/phase1-results.json) retains all five raw timings and projections per cap, the selected receipt, original ranking and conditional roadmap. The project runs use 20 public development questions, 979 sessions, five alternating paired timing passes, a 10-second scoring allowance, a 20% reserve and a separate ten-second worker stop. The direction reverses at 64 words in the development evidence. Each one-hit difference is five percentage points. Device load varied between runs. The timings establish feasibility on the prepared machine only. These runs cannot establish a population effect or equal model-token use. The 27 reserved questions remain sealed. The original standalone runs remain [separate replays](verification/pilot.json).

## System evaluation

Four held-out questions ran twice per condition. Original and edited evaluation copies remain separate. Workflow coverage was 7/16 against 4/16 for the single prompt, with all three gains on temporal retrieval. The workflow had 0/45 unsupported factual claims and 2/23 category errors, versus 1/36 and 1/17. No individual or combined copy changed. All three auditors left the same 11 recorded defect instances unresolved. Do not sum those counts. Ten of 12 planted faults were detected. Both invented references were missed. Sixteen extra flags on faulty snippets gave 38.46% precision, with no false alarms on six clean controls. Six controlled edits failed. Two changed copies preserved meaning and one lost it. The high-level results describe this sample only.

The [machine-readable results](verification/phase1-results.json) retain raw denominators, per-pair quality, individual changes, challenge outcomes and hashes. The supplementary evidence in the prepared ZIP includes redacted workflow, trace and benchmark records. The full local assessment text, hidden review packets, raw receipts and upload content stay outside the source package. Browser timers include idle and automated work. They cannot measure reviewer labour.

## Offline checks and remaining decisions

Both new isolated rehearsals completed with six local receipt hashes verified per trial. The second recorded 167 loopback page requests, no external URL jobs, two denied IPv6 probes and 1,366 local socket samples. The observer missed a negative control and connections, so the independent check failed closed. There is no defensible zero-egress claim. The [operator procedure](../ops/offline.md) explains the required independent evidence. The local workflow used scripted test reviews only.

### Post-hackathon validation and project-specific follow-up

For P1-01 keep the approved corpus and its empty rule list intact. Use a separate accepted workflow with source-backed, specialist-proposed rules and human review. For P1-02 and P1-05 the same workflow needs the matching generated draft and all three routes in a single current live run. Test any changes in a new project to preserve this record. For P1-03 and P1-05 have an authorised operator verify an isolated run from startup through shutdown, with known capture controls, no gaps and no dropped events. See the [capture checklist](../ops/observer-kit/README.md).

For P1-06 two people who have not seen answers or earlier ratings must complete their separate blind packets. Keep each first return, confirm authorship and compare against the frozen evidence before resolving differences. Attach an independent adjudication addendum without rewriting the closed AI-assisted report. No benchmark rerun was authorised for this step.

## Evidence history

[Earlier register](verification/checks-pre-benchmark.json) · [Solver, registry and controls](verification/assurance-2026-12-18.json) · [Earlier component observations](verification/recheck.json) · [17 December register](verification/checks-2026-12-17.json) · [Initial failures](verification/checks-first.json)

### Reviewed solver exercise

[Source translation evidence](verification/recheck.json) · [Reviewed stages and receipt](verification/assurance-2026-12-18.json) · [Solver tests](../tests/unit/test_scope.py)

The isolated test database records automated staging of the three approved test statements. It contains no research corpus approval or pilot admission. The paper project has its own Gate A decision. The measured quantity is mixed minus user-only session Recall@5 in percentage points.

| Revision | Input and observed result |
| --- | --- |
| 15–16 | Fresh specialist call, followed by restoration of the reviewed metric and estimate identifiers. The caps, scope anchors, operators and values were unchanged. |
| 17 | At 128 words, +5 conflicts with the deliberately planted Δ ≤ 0. At 64 words, −5 is in a separate consistent group. |
| 18 | Removing the inequality’s cap makes its scope unknown. Z3 received only the complete rows. |
| 19–20 | Removing the planted assertion leaves two internally consistent scopes. The result across caps is “not comparable.” No score changed. |

### Earlier observations

The 17 December [authentication failure](verification/routes.json) is retained. The account denied the initially selected mini model. The explicit routes now use GPT-5.4 and GPT-4.1 alongside local Qwen 2.5 1.5B. Both hosted routes returned the expected snapshot IDs. Each group of three independent calls shares a model and provider. See [configuration and rates](../ops/preflight.md).

Earlier [judgement failures](verification/judges.json) remain on record. An initial hosted attempt returned invalid structured findings. The updated schema binds evidence identifiers and valid severities. The local model initially missed the metric swap and omitted the repair. An interim revision raised a false alarm on the clean control. The final local decoder compares literal metric names for edited spans, permits all four verdicts and draws no verdict from the metric names alone. The public theory check accepts a documented category mismatch or missing premise and requires a precise narrowing of the claim. Its first test assertion required only one of those two valid classifications. Development examples informed these changes and cannot estimate held-out accuracy.

## Implementation evidence

| Milestone and matrix scope | Tested path | Remaining limits |
| --- | --- | --- |
| M0 · E01, E09 | Locked dependencies, [manifest schema](../contracts/manifest.schema.json), [prepared input verification](../ops/import_papers.py), split and grouped challenge test cases | Human reviewer assignments remain open |
| M1 · S01–S04, W01–W05, E07 | [Workflow API](../tests/integration/test_workflow.py) and [browser collaboration](../tests/e2e/canvas.spec.ts) cover editing, review gates, history, pause, stale completions and a two-session conflict | Named demo identities on a trusted loopback host. Opening another role requires no password |
| M2–M4 · S05, W06–W15, A01–A03, A09 | [Corpus](../tests/integration/test_corpus.py), [synthesis](../tests/integration/test_synthesis.py), [routing](../tests/integration/test_policy.py) and [scopes](../tests/unit/test_scope.py) cover identity, rejected passages, citations, permissions and rule review | Recheck extracted tables and generated relationships against the PDFs. BM25 ranks lexical overlap |
| M5 · S06, A04–A08, W16–W17 | [Audit tests](../tests/integration/test_signoff.py) and [controlled signature test](../tests/integration/test_signed_recommendation.py) verify blocking, warning review, frozen rechecks and invalidation after changing a grade | The successful signing test uses a simulated gateway and a documented pilot decline in disposable state. It grants no live approval |
| M6 · R01–R09 | [Ranking](../tests/unit/test_ros.py), [measurement](../tests/integration/test_pilot.py) and [engine parity](../packages/h2/parity.test.cjs) cover ties, rescaling, replay, adverse results and withholding | See the current pilot table above for project admissions |
| M7 · S07, E01–E06 | [Run authorisation](../tests/integration/test_benchmark.py), [blinded assessment](../tests/unit/test_reviews.py) and [metrics](../tests/unit/test_metrics.py) exercise failure and denominator handling | Live comparison complete. Independent human reviews remain open |
| M8 · S08, E07–E09 | [Release checks](../tests/integration/test_exports.py), [packaging](../tests/integration/test_package.py) and [walkthrough](../tests/e2e/release.spec.ts) cover redaction, stale release evidence, scoped correction, access and unsigned preview | Public export replaces passages and quotes with locations and hashes. Verify signatures against the original local record. A reviewer still checks external evidence links and free text |

## Earlier verification commands

The prepared Mac used Python 3.12.13, uv 0.11.6, Node 24.22.3, npm 11.7.0 and installed Chrome. The [setup guide](../ops/setup.md) records the host-specific npm invocation and the normal commands.

| Command | Result |
| --- | --- |
| `uv run --frozen pytest -q` | 210 passed, 14 opt-in tests skipped in the default suite. The prepared PDF test ran |
| `uv run --frozen ruff check services/api tests ops` | Passed |
| `node .local/npm11/bin/npm-cli.js test` | 15 passed |
| `node --test packages/h2/parity.test.cjs` | 5 passed |
| `node .local/npm11/bin/npm-cli.js run build` | TypeScript and production bundle passed. Vite ignored React Flow's client-only directive |
| `node node_modules/@playwright/test/cli.js test --reporter=line` | 9 passed with two browser sessions, a phone viewport and the controlled release flow |

The opt-in command `RN_LIVE_REGISTRY=1 RN_ENABLE_OPENAI=1 RN_TEST_PUBLIC_AUDIT=1 RN_TEST_PUBLIC_THEORY=1 uv run --frozen pytest -qs --disable-warnings --tb=short tests/live/test_registry.py tests/live/test_auditors.py -k 'not local'` passed four tests. Two local cases were deselected. The separate `.venv/bin/python -B ops/isolation-check.py --draft` exercise verified six hashes. Model results on the development cases cannot establish held-out accuracy.

The first handoff was tested from a clean source extraction on the same Mac using cached packages, `uv sync --frozen --offline` and `npm ci --offline --no-audit --no-fund`. This checks repeatability on the prepared host. A second device and an uncached installation remain unverified. The opt-in observations above are reported separately from automated test counts.

## Distribution

In the prepared ZIP, open `submission/START-HERE.md` and `submission/Demo.html`. The demo is recorded, works offline and makes no live calls.

The team selected the [MIT licence](../LICENSE) for its software and adapted pilot. Preserve the [notices](../NOTICES.md). The private team archive and the application do not authorise public distribution, an external submission or a full study. The final archive verification summary is a separate file bound to its SHA-256 digest.

## Phase 2 verification · 19 December 2026

The original signed project stayed at revision 202. The compressed head matched its original SHA-256 after both admissions. No new hosted charges were incurred. The [recorded publication results](reproduction.md#observed-results) and [receipts](verification/figure6.json) describe two separately authorised checks on public coordinates.

For T18, an isolated control paired the test statement about answer accuracy with a passage describing session Recall@5. The first local style review returned an invalid repair. After protecting numeric citations from deletion the second review still raised a false alarm on the reference. Separating numeric citations from possible interface commands and limiting the style task to the submitted prose yielded three complete Qwen 2.5 1.5B calls. Coherence flagged the metric mismatch. Style and graph connectivity passed. Judge explanations still require human scrutiny. This single development control informed the prompts and cannot estimate general accuracy. Its local test does not replace independent benchmark review, offline traffic proof or any Phase 1 check.

The comparison and manuscript browser tests use isolated projects and fictional measurements. The public worker test uses an arithmetic control. Reading the saved receipts verifies their consistency without running either authorised measurement again. See [T17 through T19](acceptance.md#t17--compare-opportunities-in-discovery).

## M12 / T20 · Verify Research

**Local workflow.** Full-paper review extracts searchable PDFs or UTF-8 files, screens approved sources, and lets the reviewer attach a primary passage and up to two context passages. The local auditor targets one linked statement per request. No private content is sent to Astra. Synthetic controls cover changes to the source gate, selection and manuscript, and the browser test downloads an admitted result in an isolated project.

**Recorded public-paper evaluation.** [Results, source links and matched hashes](../apps/web/public/verification-benchmark.html). On 19 December 2026 the independent single-prompt run and the earlier four-call workflow each found both published errors. Both used the same GPT-6.3 Astra screen prompt and evidence including the errata. Both matched the original quotations and correction passages. Two cases cannot establish general performance or estimate false positives. The public-paper study used an isolated evaluation script. These results do not satisfy P1-06 or authorize any project gate.

**Numerical challenge.** One authorized local run and a separate decision admitted a limited counterexample from the first five corrected baselines in Table 2, root then all phrases. Seven of ten matched contrasts were adverse. The same model is compared repeatedly. These results cannot support an independent sample inference or a claim of full experimental replication. No signed project was edited.

T20 follow-up · 19 December 2026. The live Qwen fixture used one selected statement in a 1,101-statement document. Initially the local response tried to patch the source and failed validation. Limiting factual findings to diagnosis and leaving factual edits to the human reviewer yielded a category mismatch, style pass and topology pass on rerun. The explanation still misplaced a citation marker. Treat model explanations as reviewable suggestions. This development example was used to refine the schema and supplies no independent estimate of accuracy.

### M12 · V07 · T20 — Historical verification demo

Use the [three-way comparison](comparison.md) as the first chapter. Verify the original-only, retrieved and challenged results against the frozen records. Check both unit settings, the seven differences and the downloadable evidence in the joint tour test. Keep the matched single-prompt control visible. This recorded demonstration cannot satisfy P1-06 or independent human review.

### M12 · V08 / T21 · Original-only rerun

[Recorded comparison](../apps/web/public/automatic-comparison.html) · [Redacted evidence](../apps/web/public/automatic-evidence.json). Twelve live GPT-6.3 Astra calls cost $2.32348. One prompt found one of two known issues. The retrieved screen found two. The numerical tests examined those same flags. The sentiment style edit touched protected numbers and was rejected. That audit is incomplete. The earlier PMLR path failed in this run. A later retrieval-only check succeeded after adding the legacy path. No post-run evidence entered the model packets. This isolated comparison carries no gate authority.
