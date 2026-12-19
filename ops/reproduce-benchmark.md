# Reproduce the system benchmark

M7 · T12–T14 · S07, P1-06, E01–E06

This comparison asks how the same synthesis model performs with one prompt and with the reviewed workflow. Use one project and two independent reviewers. The [H2 pilot](reproduce-h2.md) uses a separate dataset, tool and question.

## Verify the local machinery

Follow [setup](setup.md) from the repository root. Run the controlled tests before using a live route.

```sh
uv run --frozen pytest tests/unit/test_metrics.py tests/unit/test_reviews.py tests/integration/test_benchmark.py -v
```

The suite uses local examples and controlled model responses. It exercises rejected authorisations, stale completions, overlapping edits, failed drafts and repairs, evidence loss, blind reviews, disagreements and count arithmetic. It cannot establish live model quality.

## Freeze permitted evidence

1. Use [the source manifest](../fixtures/corpus/manifest.json) to obtain permitted local copies of Wu and Hu. Verify the recorded hashes, identity and locations. For the live comparison, use the actual documents and reviewed passages covering Wu Tables 4 and 9 and Hu PDF page 13. Keep PDFs and private text outside version control. Do not redistribute source material without clearance.
2. Inspect the [evaluation pack](../fixtures/benchmark/README.md). Use D1 and D2 only for development. Keep Q1–Q4 and all 18 controlled examples out of tuning. Leave the separate answer key out of every model prompt. The server seals the two required evidence items per question and the expected challenge labels for adjudication.
3. Set the project mode and routes before running the workflow. Preview makes no model calls. For an authorised public hosted comparison use **frontier** (`gpt-5.4`) for synthesis and **specialist** (`gpt-4.1`) for audits. Private and offline projects require local routes. Never switch to a hosted route to recover from a blocked private call.
4. Run the workflow, approve the corpus at Gate A and review the matrix, graph and scoped checks at Gate B. Verify the selected passages address the four questions and include contrary evidence. Finish any active workflow or pilot, then open **Benchmark**.
5. In Preview, choose **Start preview** to exercise the review flow. Before any hosted run, check provider access and the remaining budget below. For a live run, Sam must explicitly confirm up to 94 calls on the current revision and select **Start live benchmark**. That allowance covers 16 generations, 24 workflow audits and 54 controlled-case audits.

**Hosted preflight.** The US$5 total covers all OpenAI work, including earlier runs, retries and later checks. Subtract settled charges and outstanding reservations in the existing `cost.sqlite3` ledger. Size the full UTF-8 serialization of messages and response format, including the schema and any earlier model output. At the configured rates, 94 requests of at most 7,000 bytes each would reserve at most US$4.79 in aggregate before settlement. This example assumes 3,000 output tokens per call. The gateway enforces a 90,000-byte request ceiling and reserves per call. It can block later calls if funds run low. Recheck the balance and inputs before retrying.

The server freezes the approved passages, routes, model identities, [benchmark prompts](../prompts/benchmark/), tasks, source identities, upstream references and hashes. Each held-out task has two repetitions in each arm with the same model, question, citation requirements and 120-word instruction. Assess the cited claims section. The workflow arm also receives the reviewed matrix and graph.

For each workflow original, three independent auditors see the same frozen draft and evidence. Workflow and challenge audits include `claim_details` with literal brackets, citation IDs and dependencies. Inspected passage IDs alone establish no support. Verify prompt and input hashes against the saved batch. The server applies each proposal once to a separate copy and retains the combined proposal. Competing edits leave the original span unchanged. Originals, proposals and signed research remain separate.

## Review and reconcile

- Two people independently review the shuffled, blinded copies in separate sessions, one as Alex and one as Sam. Use the displayed source and reference sheet. Carry unique defect IDs from each original into related edits. Record new errors separately. Check each required item addressed correctly. Losing one item forfeits correction credit even if another replaces it. Verify corrections in full context. Warnings and failed repairs earn no credit.
- Count distinct references, factual claims, reviewed inferences and citation links as the respective denominators. A lookup failure alone cannot establish fabrication. Distinguish an invented source from a disconnected citation. The server counts style spans per 1,000 prose words and coverage against the two required items. Record actual review time, overriding the elapsed default for interruptions.
- Assess preservation of meaning, qualifiers, numbers and evidence for the separate planted examples and controls. The 12 faults each have a designated target and defect type. Report all six planned clean controls and the false alarm rate on fully assessed controls only. If none qualify, report N/A. The server hides initial judgements from the other reviewer until both have finished. Unchanged and failed repairs reuse the original assessment. A missing original has zero coverage and unavailable error counts.
- Sam reconciles disagreements against the source passages and chooses **Generate report**. The first two judgements remain available in the saved record. Read **Matched pairs**, **Auditors**, **Controlled cases** and **Originals** together. Report planned and evaluable denominators, failures, counts, changes, elapsed time, reviewer labour, token use and costs. Unknown costs stay unknown.
- For each of 24 individual pairs, errors after equal original errors minus verified fixes plus new errors. Net removal equals fixes minus new errors. Negative values indicate harm. Do not sum gains across auditors. Eight matched comparisons and their copies still represent four held-out questions. The result supports a local demonstration only.

For a permitted public project, use **Export comparison** after adjudication. Review the file locally for source rights and sensitive text before any distribution. Keep its batch ID, manifest and sheet digests, original hashes, diffs, call receipts, decisions and raw counts together. Private exports are disabled. Only a separately signed recommendation can be used as research output.

For P1-06 the application now checks for an evaluable matched draft with three completed auditor calls, at least one observed clean control and an assessed example in every fault family. Missing an actual defect or proposing a harmful repair still counts as an observation. A failed call cannot establish an assessment. The report retains all planned cases, including failures. These evidence checks leave the two independent reviews, adjudication and release decision in place.

A running batch or open review cannot be overwritten. Finish the report before starting a fresh comparison. If work is interrupted or inputs change, inspect the saved failure and incomplete records. Resolve the cause and select **Retry failed batch** to begin a new linked batch with its own confirmation. A retry can incur additional charges. Historical evidence and preview records cannot close a live release check.
