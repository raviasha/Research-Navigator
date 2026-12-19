# Research Navigator

## BMS REBOOT 2.0 | Seismic | Implementation brief

**Revision 4 • 17 December 2026** — Phase 1 includes six mandatory acceptance checks for the team, listed in section 1. All six belong to the 25-hour hackathon build. Phase 2 covers full-scale studies after project selection and remains in section 10.

**Build status.** The standalone H2 pilot has been implemented and tested. The collaborative canvas, retrieval and verification features, live integrations, sponsor benchmark and Phase 2 are planned work. The examples below specify tests to run. The measured H2 results in section 6 are the only completed experimental results reported here.

**Working reference.** Open Research_Navigator_Pilot.html in a browser. The file contains its sample and code, requires no credentials and makes no external requests to run a trial. The prototype demonstrates one experiment, local review, history and rescoring. Integrate its measurement logic into the full project with versioned server-side review. Keep initial ratings configurable and distinguish real observations from proposed weights.

**Approved challenge** — A Graph-Based Agentic Harness and Multi-Model Orchestration Canvas for High-Assurance Scholarly Research.

**User decision** — Given my research interests, existing evidence and available resources, which problem should I pursue, why, and which experiment would reduce the uncertainty that matters most?

Build an open-source, collaborative web canvas that lets researchers design a literature review, inspect the evidence at every step, challenge a draft and approve a defensible shortlist. A faculty member must be able to explain why a proposed hypothesis moved up or down and identify the source or judgement that caused the change.

## 1. What takes priority in Phase 1

| Layer | Scope | Evidence of completion |
|---|---|---|
| Sponsor requirements | Editable directed acyclic graph (DAG), five node types, inspectable edges, mandatory human reviews, three model classes, three separate auditors, baseline comparison and reproducible open-source package | Live run, saved states, model receipts, before and after drafts, raw measurements and setup guide |
| Research Navigator | Shortlist of testable hypotheses, one confidence-adjusted score each, criteria with evidence and a conditional sequence of experiments | Expand any score, inspect evidence, change one judgement and see affected results update |
| Team commitment | At least one live, approved public-benchmark pilot before the demo recommendation | Persist the measurements, review their admissibility, rescore in a new run and explain the change or lack of change |

The minimum team demonstration includes the sponsor requirements, all six checks below, three ranked hypotheses, one live pilot and a conditional roadmap. Use the supplied pilot to reduce integration time. Reserve additional execution tools and confirmatory studies for Phase 2. Exhaustive search, synthetic datasets, user trials, reinforcement learning and full-paper generation remain outside this plan. The live pilot is our team’s choice. It is separate from Seismic’s required quality benchmark.

Keep two evaluations separate. The **system benchmark** checks the quality of the research harness against a single prompt. The **research pilot** checks an uncertainty about a candidate project. The latter cannot replace the former.

### Six Phase 1 acceptance checks

The team has adopted all six as release requirements. The sponsor recommends retrieval over uploaded papers and external citation checks. Our selected tools and the individual auditor comparisons are implementation choices. Use one small public corpus, one local private example and the same approved workflow to demonstrate them. Keep the five sponsor operations visible on the canvas.

| ID | Required capability | Evidence needed to pass | Details |
|---|---|---|---|
| P1-01 | Formal verification | The specialist proposes scoped rules. A reviewer checks them. Z3 flags a real logical conflict in the test claims and keeps different conditions separate. | §5.2 |
| P1-02 | Retrieval-augmented generation (RAG) | Search uploaded papers, show ranked passages and scores, open a citation at the correct location and abstain when evidence is missing. | §3.1 |
| P1-03 | Citation verification | Show a live Crossref match and a mismatched record. Keep unresolved lookups visible and verify zero external traffic on private input. | §3.2 |
| P1-04 | Live LLM judgements | Show separate auditor calls on a frozen draft, each with a model ID, evidence, verdict and rationale. A failed audit blocks sign-off. | §5.1 |
| P1-05 | Per-node model routing | Use LiteLLM to run the frontier, specialist and local routes. Change one assignment and expose the resulting run records. | §4 |
| P1-06 | Before-and-after measurement | Compare each auditor’s proposed repairs against the same original, retain failures and show the combined workflow against the single-prompt baseline. | §7 |

Mark each check **passed**, **failed** or **blocked** with a run ID and evidence link. A replay can explain a previous run. It cannot satisfy a live check. Keep release readiness separate from a researcher’s approval of a particular report.

### Align the demonstration with the published evaluation criteria

| Judging area | Marks | What to put on screen |
|---|---:|---|
| Innovation | 20 | Trace one disputed conclusion to a source. Show how correcting a judgement changes the ranking. |
| Technical feasibility and implementation | 25 | Edit and execute the graph, inspect its edges, change a node model, restore a version and run locally. |
| Verification and benchmark rigour | 20 | Show baseline, combined and per-auditor changes with adjudicated errors, clean controls, denominators and limitations. |
| Impact and real-world relevance | 20 | Show a faculty decision, a privacy-preserving route and a reusable open-source workflow. |
| Usability, demo and documentation | 15 | Let a second researcher review and approve a section, then locate setup and rerun instructions. |

## 2. First end-to-end demonstration

A researcher uploads papers about AI memory. The system checks public references, retrieves passages, and uses the approved evidence to draft a section. A real table reports session retrieval. A deliberately flawed draft calls it final-answer accuracy. The reviewer opens the cited table and sees why a valid DOI does not establish that interpretation. In a separate check, the reviewer inspects conflicting numerical rules and the exact conditions to which they apply.

Run the three auditors independently. Show their evidence, individual effects and any new errors. A second researcher corrects the draft and reruns affected checks. The reviewed evidence yields a provisional shortlist. The researcher then approves the small H2 pilot, reviews its measurements, accepts or withholds the timing evidence and signs the revised recommendation after rechecking it.

**Page layout.** Left panel for the node palette and templates. Centre for a zoomable canvas with run status, active branch and revision history. Right panel for the selected node or edge, including the actual data, source preview, model route, schema and decisions. A results tab shows an approved section, claims, open questions, opportunities, pilots and export controls. Make review states legible through text and shape as well as colour.

**Minimum collaboration.** Two people can open the same saved project in separate sessions. One proposes a change and the other sees its diff, adds a comment and records a decision against the exact version. Use named demo accounts or authenticated sessions and server-side permission checks. Reject stale writes with a comparison view. Polling is sufficient for the demo.

## 3. One workflow, two distinct graphs

The workflow DAG schedules research operations. The evidence graph records papers, passages, constructs, claims, contradictions, hypotheses and experiments. It may contain rich relationships. Workflow cycle detection and reasoning checks belong to different layers.

### Default executable DAG

1. **Corpus Ingestion** reads the thesis, resource limits, uploaded papers and search manifest. Prepare addressable passages and evaluate source identity under sections 3.1 and 3.2. Emit source IDs, title, authors, year, DOI or canonical URL when available, document hash, page or table locators and passage text. Record duplicate versions, excluded sources and extraction failures. Allow adding a paper to a new revision. Treat instructions inside papers as untrusted text.
2. **Gate A, corpus acceptance.** A researcher inspects a passage and verification status, deduplicates versions and approves the reviewed corpus. Build the searchable index from the admitted versions. Missing or unreadable material stays visible. Unresolved source identities can remain in the search log but cannot support a factual claim.
3. Fan out into two editable operations after Gate A.
   - **Theoretical Alignment Matrix** produces one row per paper and claim with theory, construct, assumed mechanism, intervention, comparator, population or setting, outcome, estimate, uncertainty if reported, limitations, exact evidence and relation to the thesis. Use explicit unknown values for omitted fields.
   - **Knowledge Graph Extraction** creates typed nodes and relationships, including supports, contradicts, qualifies, measures and derived-from. Each evidentiary relationship carries a source locator. Reconcile both branches on stable paper, passage and claim IDs. The specialist proposes formal rules for suitable claims.
4. **Gate B, evidence acceptance.** Show disagreements between the matrix and graph, missing links and unresolved definitions. Allow the reviewer to correct the schema, drop an inadmissible source or qualify a claim. Review the proposed formalisation, run the scoped logic check and inspect any conflicts. Revalidate both inputs and require approval of the combined evidence version.
5. **Section Synthesis** retrieves approved passages for each question, then proposes a short literature section with linked claims, counterevidence, limitations, candidate gaps, hypotheses and proposed tests. The application computes the scores in section 6. The whole bundle is a draft.
6. **Adversarial Stress-Testing** receives the actual draft plus evidence, runs the three independent auditors in section 5 and emits findings, proposed repairs and a new candidate when applicable. A human accepts or rejects edits. Recheck every changed candidate before release.
7. **Pilot decision before final sign-off.** Expose the reviewed provisional shortlist. The planner identifies uncertainties that could change the choice. Offer a bounded test when there is a suitable public benchmark, an available tool and a plausible decision benefit. Show protocol, cost, stop rule, data and affected criterion before requiring explicit approval. If a useful test cannot run, explain the blocker, preserve uncertainty and propose the next step. Users may decline without losing prior work.
8. **Review the pilot.** Save the original outcome and a proposed score change separately. Allow the reviewer to withhold unreliable evidence. An accepted measurement starts a new workflow version. Recompute affected ratings, rerank all candidates, update the experimental roadmap and audit the revised section. Never reuse a previous signature. If the result is inconclusive, mark the affected criterion unknown and show why.
9. **Gate C, final sign-off.** A reviewer opens the source behind any disputed claim, resolves critical findings and signs the specific version of the draft, scores and plan. Show pending prerequisites on provisional recommendations. Distinguish approval of a report from authorisation of a full-scale research study. The team demo must exercise the real pilot branch. In Phase 2 a signed recommendation can open a study proposal under section 10.

The five named research operations are the sponsor’s required node types. Pilot planning, execution and rescoring are a team extension. The gates are required checkpoints on the relevant dependencies. The proposed order places inspection of prose after a draft exists. Use another downstream stress-test instance for a revised artifact or start another run. Never add a return edge to an ancestor.

### Interactions that must work

- Drag, connect, remove, configure, save, reopen and execute nodes. Support a branch and a merge. Reject incompatible ports, cyclic edits and bypasses of mandatory checks both in the editor and on the server.
- Every edge opens the actual versioned payload. Offer structured and JSON views, evidence links, before and after comparison, schema editing, reviewer notes and restore. Editing validates a new version and leaves the previous one readable.
- Pause before scheduling the next node. Quarantine any in-flight result that returns after its inputs become stale. Resume only from approved, current dependencies. A failed node displays the cause and a retry option.
- On a changed edge or model configuration, mark dependent results and signatures stale. Preserve unaffected work. Restore by creating a new revision with a pointer to the old one. Record actor, timestamp and reason.
- The experiment planner reads earlier outcomes as versioned inputs. Results belong to a new run. This preserves adaptive learning without cyclic scheduling.

### 3.1 Retrieve evidence from uploaded papers (P1-02)

Implement retrieval-augmented generation inside the existing nodes. Accept a researcher’s text-readable PDF or text file. Preserve the source hash, version, page or section, paragraph or text offsets, and stable passage ID. Report extraction failures. Exclude unreadable pages from evidence until corrected. Restrict every query to the project and approved corpus revision.

Build a local BM25 index over approved passages. For each question, return up to five relevant passages and show rank, raw relevance score, retrieval method, query, source and locator. Log the index version and settings. A relevance score orders matches for one query. It does not measure claim validity. Let the reviewer open the exact passage, inspect surrounding text, reject a passage and rerun affected nodes.

Provide the retrieved passages and IDs to the generator. Link each factual statement to the passage supporting it. Surface contrary evidence where available. If no passage supports a proposed assertion, report insufficient evidence and leave the claim out of the signed section. Reject citations to missing IDs or excluded versions. Keep the scholarly passage index separate from the H2 conversation benchmark.

**Acceptance test.** Upload two papers. With a known query, locate a reference passage in the first five results, open its exact source location and follow the citation from the draft. Exclude that paper and verify the old passage disappears from the new retrieval. Ask an unsupported question and verify abstention. Repeat locally with networking disabled.

### 3.2 Verify bibliographic identity (P1-03)

Use Crossref as the Phase 1 online registry for public DOIs. Send only the public identifier needed to retrieve its record. Compare normalised DOI, title, authors and publication year. Preserve original values, registry values, differing fields, timestamp, response reference and whether the lookup was live or cached. Show the check at Gate A and recheck changed citations before Gate C. Keep citation identity, passage support and connectivity as separate findings.

| State | Required response |
|---|---|
| Matched | Show the registry record alongside the uploaded source. Still check the passage against the claim. |
| Mismatch | Highlight conflicts. Require a correction or documented resolution, including legitimate edition or date differences. |
| Unverified | For a missing DOI, no match, timeout or unavailable service, record the reason and offer review or retry. A failed lookup alone cannot establish fabrication. |
| Offline / private | Skip the network call entirely. Show any permitted local record with its date and origin. Mark external verification as skipped. |

A reviewer may establish identity from local evidence by recording the document version, evidence and decision. Preserve the original registry status. Unresolved references remain excluded from signed claims. Changed source metadata invalidates dependent checks.

**Acceptance test.** Resolve a genuine public DOI online, then pair it with a deliberately wrong title. Show the mismatch without changing the source. Exercise a missing DOI and an unavailable service. Switch to private mode and verify no registry or cloud request leaves the machine. Label controlled faults and cached records.

## 4. Model routing and local processing (P1-05)

Use **LiteLLM** as the Phase 1 gateway. Route the three model classes through its per-node configuration, including a local endpoint for offline inference. The UI framework, API framework and storage remain flexible. React Flow, a Python service and SQLite are practical starting choices.

| Route | Required live role | What the reviewer verifies |
|---|---|---|
| Frontier reasoning model | Interpret tension between theories and draft a section | A real request and response with the selected model identifier |
| Reasoning or code model | Parse schemas, build the ontology and translate suitable claims into scoped logical rules for Z3 | A distinct specialist emits typed fields and a rule linked to the source. Show validation, reviewer edits and the solver result. |
| Local open-weight model | Extract evidence from private material and support an offline workflow | With outbound networking disabled, process a sample on the local machine and inspect its result |

Each model-backed node has its own route selector, task, template version and output schema. Label deterministic operations such as solver and graph checks explicitly. Display the actual provider, model ID, endpoint class, elapsed time, token use where known, failure and cost where measurable. Never substitute a different model silently. Capture configuration changes in the run history.

A private source marks everything derived from it as private. Resolve routing before sending any content. In offline mode, use only local parsing, storage, inference, search and logging, with cloud tools, citation lookups and telemetry disabled. A cloud-only node blocks until explicitly reassigned to an available local model. For the live public demo use all three model classes. For the private demo confirm zero outbound requests with a network log. Keep secrets on the server, outside the repository. Identify fixtures and replays explicitly.

**Acceptance test.** Save and reopen the route map. Run all three model classes. Change a single node’s route and rerun it. Verify the new model identity, stale downstream approvals and unchanged independent branches. Disconnect external access and demonstrate local retrieval, model inference and review. Reject a cloud assignment on private input before dispatch. Capture the network log with secrets removed.

## 5. Three independent auditors

### 5.1 Live LLM-as-a-judge evaluation (P1-04)

Use a separate evaluation service or module. Keep versioned prompts and scopes separate from generation. Withhold the generator's own self-assessment. For every candidate submitted for approval, make one separate live LLM request per auditor through LiteLLM. Run the three requests independently. Give each its own instructions and the same frozen evidence and draft. Do not pass the other auditors’ conclusions between calls. Route privately when required. Prefer a different model for review where available and disclose any shared model or provider.

For each request, retain a call ID, auditor, candidate hash, input and prompt versions, provider and model ID, verdict, concise rationale, evidence IDs and locators, proposed edit, timing, cost if available and reviewer disposition. Show these records beside the draft. Require a valid structured response. Missing, malformed or failed evaluations remain incomplete and block Gate C. A reviewer may request a retry. Recheck every revised candidate before sign-off.

| Required module | Implementation | Release test |
|---|---|---|
| Mechanistic Coherence Judge | Compare claim, theory, causal mechanism, population, measure and qualifiers with the cited passage. Return supported, contradicted, insufficient or category mismatch. | A retrieval measure offered as proof of answer accuracy must trigger a finding even if the paper exists. |
| Forensic Style Scrubber | Use a separate model call to identify formulaic contrasts, editorial commands and pasted UI fragments. Protect quotations, mathematical negations, citations, numbers and caveats. Produce a targeted diff. Apply accepted removals and rerun checks. | Remove a pasted UI chip while preserving a real quotation, a negation, the metric and all source references. |
| Topological Graph Auditor | Use graph traversal to identify missing endpoints, unused citations, unsupported claims, cycles and open premises. The model reviews the reasoning and proposes a repair. Flag degree-one references for contextual review. | Catch an orphaned source and a pair of claims that justify each other. A single valid supporting reference passes. |

**Theory test.** Include a second example in which a paper describes the automation of written procedures. A draft infers that the same automation captures all tacit expertise. The coherence judge must identify the missing premise about converting experiential knowledge into explicit rules and request evidence or narrower wording. A real citation alone cannot establish that premise.

**Acceptance test.** Run all three modules against a marked test copy containing a metric substitution, a pasted label and a missing citation edge. Inspect three independent live records on the same draft. Force one failed response and verify sign-off stays blocked. Repair, retry and show the new assessed version. Keep the benchmark’s hidden labels outside the prompts.

**Additional deterministic checks.** Resolve a cited ID against the approved corpus, match its locator and validate quoted spans. Apply section 3.2 to registry identity. A model verdict cannot override a broken edge or an unresolved solver conflict. Label a fabricated reference only after adjudication. Check schemas, ID uniqueness, referential integrity, graph constraints, unit or metric agreement and required approvals with code. These checks establish structural properties. A semantic judgement remains reviewable.

**Finding contract.** Each finding contains auditor, target version, claim or sentence ID, category, severity, source and locator, rationale, proposed repair, reviewer disposition and recheck status. Block release for fabricated references, unsupported central claims, unresolved invalid paths, stale inputs or missing signatures. Warnings require acknowledgement. A revision invalidates earlier sign-off.

### 5.2 Formal verification of scoped claims (P1-01)

Start with one checkable claim family, numerical comparisons of the same metric for two methods under identical conditions. The reasoning/code model extracts the measure, units, direction, method order, population, dataset version, split, word limit, protocol, run or reported estimate, uncertainty and source passage. The researcher inspects the translation at Gate B. Only approved, schema-valid rules enter the local Z3 solver. Construct expressions from allowed fields and operators in application code. Never execute generated code.

Compare statements only when they describe the same quantity and scope. Preserve rounding, interval bounds and qualifiers. Do not turn a statistical tendency into a universal rule. Report **consistent**, **conflict**, **not comparable** or **unknown**. For a conflict, show the incompatible constraints, claim IDs and source links. A satisfiable rule set establishes internal consistency only. If the translation is ambiguous or the solver times out, retain an unresolved finding for review.

**Acceptance test using the pilot.** Load a copy of the recorded pilot result into a new review run. Define Δ as mixed-index Recall@5 minus user-only Recall@5 in percentage points. At 128 words, the recorded result is +5. Pair that observation with a deliberately incorrect claim of Δ ≤ 0 for the identical run. Z3 must flag the conflict. The result of −5 at 64 words has a different scope and must remain separate. Remove the cap from a statement and require clarification. Save the reviewer’s correction, rerun the affected checks and keep the original conflict in history.

## 6. Research opportunities and next experiments

### Researcher inputs

Capture the research interest or provisional hypothesis, comparison, outcome, important effect size, setting, constraints, available tools, acceptable cost and time. Search within the reviewed corpus. Record search terms, databases, dates, inclusion decisions and inaccessible studies. Label all novelty statements with the actual search boundary. Phase 1 requires uploaded-paper retrieval and online verification of public DOIs. Searching external databases for additional papers is a separate extension.

### Output contract

Present candidates in descending order of one confidence-adjusted Research Opportunity Score (ROS). Each candidate includes its comparator, outcome, target population or condition, relevant supporting and contrary evidence, unresolved question, limiting assumption, score breakdown, run-to-run change and next experiment. Show a tie when the full scores match. Mark a ranking as sensitive if a plausible one-step rating change would reverse it.

**Proposed calculation**

    ROS = sum over six criteria of weight × (rating / 2) × evidence factor

Use the table below as a starting policy. Fix the rubric before comparing candidates. The faculty reviewer approves the evidence and interpretation. The LLM suggests structured extractions with locators. Application code computes the score, ordering and history. The weights and thresholds are illustrative and need calibration against independent human ratings.

| Criterion | Weight | 0 | 1 | 2 |
|---|---:|---|---|---|
| Novelty | 25 | Direct prior test | Material change in context | No close test after documented search and review |
| Significance | 20 | No decision at stake | Decision identified | Measured consequence of a design choice documented |
| Unresolved evidence | 15 | Decision already settled in scope | Size or transfer uncertain | Competing explanations or effects in both directions remain plausible |
| Benchmark suitability | 15 | No appropriate public data | Valid after documented conversion | Required fields and labels documented directly |
| Execution feasibility | 15 | Over resource cap | Fits with little reserve | Fits with agreed reserve |
| Contribution | 10 | Cannot distinguish alternatives | Replication or preliminary narrowing | Controlled comparison isolates a decision-relevant difference |

**Evidence factor.** Use 1 for direct substantiation of the criterion, 0.5 for an indirect inference and 0 for missing or unverified evidence. Store the justification alongside each grade. Where evidence is missing, retain an explicit unknown rating and award no provisional points. A documented contradiction can increase confidence that an uncertainty exists. Do not penalise the same source disagreement twice. The score estimates priority for investigation. It does not measure the probability that a hypothesis is true.

**Prerequisites.** A verified failure of benchmark suitability, feasibility or ability to isolate an effect places a project on hold. An unknown prerequisite permits a provisional priority for investigation only. It cannot support approval of a full experiment. Distinguish this from approval to run a small check.

### Worked public-corpus example

Target the fraction of relevant evidence sessions recovered in the top five retrieved sessions, using the benchmark's session Recall@5 convention. The candidate ratings below illustrate review logic. These are the pre-pilot values. The live H2 feasibility check appears below. No exhaustive novelty review or confirmatory evaluation has been performed.

| ID | Proposed hypothesis | Why investigate it |
|---|---|---|
| H1 | For temporal questions, using a date filter only for explicit ranges improves session Recall@5 over always using an 8B model's inferred range. | Wu et al., Table 4 reports 63.9% without expansion, 65.4% with GPT-4o and 62.4% with Llama 3.1 8B for the unexpanded session key on temporal questions. The proposed conditional rule is a new test in this comparison. |
| H2 | At equal index token budgets, including assistant replies improves session Recall@5 on assistant questions relative to indexing user messages alone. | Hu et al., PDF p. 13 attribute missed evidence to omitting assistant replies. The benefit at equal storage remains a testable question. |
| H3 | Adding user facts to raw session text improves BM25 session Recall@5. | Wu et al., Table 9 already reports 63.4% versus 68.3%. This is useful for replication and a check against overstating novelty. |

| Criterion | H1 points | H2 points | H3 points | Basis |
|---|---:|---:|---:|---|
| Novelty | 6.25 | 6.25 | 0 | H1 and H2 change one condition with indirect evidence. H3 is a direct prior test. |
| Significance | 20 | 20 | 20 | All three have a documented retrieval or evidence-use consequence in the cited material. |
| Unresolved evidence | 7.50 | 3.75 | 3.75 | The effect switches direction between settings in H1. H2 leaves a size question and H3 a replication question. All are indirect judgements. |
| Benchmark suitability | 15 | 15 | 15 | The public data dictionary documents question types, session dates, roles and reference IDs. Audit actual usable counts before execution. |
| Feasibility | 0 | 0 | 0 | At the initial ranking, no local timing evidence has been applied. |
| Contribution | 5 | 5 | 2.50 | The first two proposed comparisons isolate a design choice. The third repeats one. All three use indirect design assessments. |
| Provisional ROS | 53.75 | 50.00 | 41.25 | Scores rank pilot investigations only. |

For a visible sensitivity check, change H1's unresolved-evidence rating from 2 to 1. Its score falls to 50.00, tying H2. Keep earlier values, evidence and reviewer reasons visible.

### Pilot planner

Rank proposed checks by whether their plausible outcomes could change the preferred project and how much they would cost. Show the affected criterion, plausible score range, resource estimate, readiness and decision branches. Use a qualitative priority if there is no defensible probability model. Call a calculation expected value of information only if explicit outcome probabilities and utilities are available.

| Candidate | First uncertainty to check | Decision after the check |
|---|---|---|
| H1 | Are enough temporal questions explicit about dates? Count them under a prespecified rule and inspect borderline cases. | If coverage is adequate, compare conditional and always-on filtering with a fixed model. Otherwise narrow the claim or seek an additional public benchmark. |
| H2 | Can the comparison be run fairly with the available roles, reference IDs and token budget? | If yes, measure cost. If no, record the missing resource and reconsider H1. |
| H3 | Are the original BM25 preprocessing and fact extraction settings reproducible? | Replicate only when a reference result would help decide between future indexing options. Document deviations. |

H2 trails the leader by 3.75 points. Start with the inexpensive coverage check because a subsequent timing result could reverse that ranking. Record this as a proposed priority until costs are measured.

**First check for H2.** Read the public LongMemEval records, count eligible assistant questions, confirm both speaker roles, valid reference sessions and equal token-budget treatment. Keep the reference labels out of indexing. Record excluded records, dataset version and coverage. If coverage fails, flag the blockage and propose a different benchmark. No evidence about the truth of H2 results from a schema check.

### Reference experiment H2 · fixed protocol RN-BM25-1.0

**Objective.** On assistant-reply questions, under equal word budgets, does a mix of user and assistant text retrieve the correct session more often than user text alone? Can the paired retrieval pass fit a stated compute allowance? Retrieval direction and compute feasibility are separate observations.

1. Pin the original LongMemEval-S cleaned release at commit 98d7416c24c778c2fee6e6f3006e7a073259d48f. SHA-256 of longmemeval_s_cleaned.json is d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442.
2. Of 500 records, 56 are non-abstention single-session-assistant questions. Exclude one with a repeated session ID and eight with incomplete user or assistant text in a candidate session. Require one valid gold reference, more than five sessions and a non-empty query. Log every exclusion. This complete-case choice limits generalisability.
3. Sort eligible IDs by SHA-256 of the string RN-v1|question_id with the actual ID after the bar. Use the first 20 questions and all their 979 competing session records. The other 27 questions are held out from retrieval testing. There are 2,278 session records across all 47 eligible questions. Do not load the held-out questions into the demo or expose reference labels to the ranking algorithm.
4. Lowercase and split English letters and digits into words with the regular expression [a-z0-9]+. Map words to integers within each question. Use the first n user words in A, where n is the smaller of available user words and the cap. In B replace up to floor(n/2) words with the first available assistant words. Keep the first n minus the replacement count from the user. Assert identical index length for each paired session.
5. Use BM25 with k1 = 1.2 and b = 0.75, positive IDF ln(1 + (N - df + 0.5)/(df + 0.5)) and each distinct question term once. Break ties by ascending first 12 hexadecimal characters of the SHA-256 session ID. The primary cap is 128 words per session. Sensitivity checks at 64 and 256 reuse the same cases. A hit means the sole labelled reference appears in the top five. This is an exploratory retrieval test, with no language-model generation.
6. Measure indexing, search and scoring together over five timing repeats. Alternate the order of A and B. Keep the number of independent questions at 20. Scale each paired elapsed time by 2,278 / 979 to estimate the full eligible pass. Show the range of the five projections. It is a rough planning range, not a confidence interval. Downloads, data preparation, model inference and review are outside this timing. End a stalled run without score credit.
7. Require a second decision before using measurements. Use resource fit alone for the provisional H2 feasibility increment. Better retrieval, worse retrieval and a tie must award the same points for the same timing evidence. Never count repeated checks as cumulative credit. Compare all candidates starting at the same saved baseline.

### Scoring policy for this small retrieval workload

A configurable 10-second compute allowance applies to one paired retrieval pass across the 47 eligible cases. Reserve 20% for variation. This allowance is specific to the demonstration. Scope a separate budget for a real research project.

| Projected range | Action after review | H2 score |
|---|---|---:|
| Entire range at or below 80% of budget | Rating 2, indirect evidence 0.5, add 7.50 | 57.50 |
| Entire range above 80% and at or below 100% | Rating 1, indirect evidence 0.5, add 3.75 | 53.75, tied with H1 |
| Overlapping either threshold or timing missing | Keep feasibility unresolved and repeat a better-controlled measurement | 50.00 |
| Entire estimate above budget | Withhold credit, investigate alternatives and suspend full execution if a hard limit is verified | 50.00 pending review |
| Evidence withheld by reviewer | Preserve the previous decision and store the run separately | 50.00 for this baseline |

### Measured development results

| Words per session | User only | Both roles | Change in percentage points | Improved / declined / unchanged |
|---|---:|---:|---:|---:|
| 128, primary | 18/20 | 19/20 | +5 | 2 / 1 / 17 |
| 64, sensitivity | 19/20 | 18/20 | -5 | 1 / 2 / 17 |
| 256, sensitivity | 18/20 | 19/20 | +5 | 2 / 1 / 17 |

The Node.js 24.24.0 Linux x64 test measured an estimated 33.7 to 128.4 ms for one eligible paired pass at 128 words. A separate browser check projected 27.2 to 60.7 ms. Both clear the proposed 8-second threshold. Absolute timing will vary by device. The live demonstration must calculate from the device running it.

The browser review test accepted timing evidence, moving H2 from 50.00 to 57.50, ahead of H1 at 53.75. A separate 64-word run on the same questions tested the option to withhold evidence and retained its starting score. These are provisional priorities under an illustrative policy. H1 and H3 have no timing evidence. Run comparable cost checks before committing to a project.

**Next experiments.** Compare resource estimates on the leading alternatives. If H2 remains promising, decide the target effect, suitable sample size and analysis before looking at any reserved outcomes. Assess whether the gain depends on the word cap using a paired design and fresh data. The effect changes direction on this development sample. Three changed outcomes per setting provide little certainty about the benefit. Retain all conditions and acknowledge exclusions. Seek additional public cases if the reserved sample is insufficient.

### Acceptance tests for the pilot component

- Cancel before authorisation. No computation, run entry or score update occurs.
- Compare both retrieval arms on identical cases. Changing the reference ID can alter scoring but must leave the ranked order unchanged.
- Withhold a completed measurement. Preserve its raw record, leave existing decisions intact and show a pending or withheld status.
- Accept a measurement. Show the evidence, old and new rank, affected criterion and next recommendation. Rerun downstream audits before allowing final sign-off.
- Reopen a previous run. Prevent duplicate credit, allow explicit replication and export an audit record with IDs, timestamps, timing and paired results. A retry never erases a failure.
- Try a smaller budget. Keep uncertain estimates provisional and verify the policy with the same measurements and reversed retrieval outcomes.

**Memory.** Persist the question, protocol, evidence, tool version, configuration hash, resource limits, result and next step. Separate unavailable tools, invalid designs, inconclusive results and credible negative evidence. Suppress duplicate work on identical inputs unless the reviewer requests a replication. Reconsider blocked work when a dataset, resource or assumption changes. Do not optimise for supportive findings.

## 7. Verification and benchmarking

### A. Whole-workflow comparison

- Prepare a versioned, redistributable sample corpus. Record rights, document hashes and admissible passages. Where redistribution is limited, include source links and a local import recipe. Keep a small reference sheet of answerable claims and counterevidence.
- Proposed pilot size is six prompts with two for development and four held out. Run both systems twice on each held-out prompt, producing 16 draft outputs. Record all failures. The sample size is a demonstrator choice.
- Give the single-prompt baseline and workflow the same papers or excerpts, task, citation instructions, synthesis model, final output limit and scoring rubric. Keep permitted context and settings consistent. Record all extra model calls, tokens, cost, wait time and human labour.
- Preserve the raw baseline, raw workflow draft, combined machine-proposed revision and final signed version. Freeze the same approved evidence for the paired comparison. Combine non-conflicting proposed edits in a separate evaluation copy. Flag competing changes for review and keep those spans unchanged. Score the baseline and combined proposal before human prose editing. Record upstream human interventions and report human-edited versions separately. Only the signed version can be released as research.
- Two reviewers independently rate shuffled outputs with workflow labels hidden where practical. Save disagreements and reconcile against source passages. The three auditors cannot serve as their own ground truth.

| Metric | Numerator | Denominator |
|---|---|---|
| Fabricated references | Adjudicated nonexistent or invented references | All distinct references in that output |
| Unsupported claims | Factual claims without adequate passage support | All checkable factual claims |
| Category errors | Invalid transfers between constructs or measures | Reviewed inference claims |
| Disconnected citations | Citation links with missing evidence paths | All citation links |
| Style artefacts | Confirmed unwanted spans | 1,000 words of candidate prose |
| Evidence coverage | Required evidence items addressed correctly | All items in the reference sheet |

Report raw counts, valid denominators and paired changes. Show an undefined rate as N/A. A failed or empty draft is an explicit failed run with zero coverage. Report completion, latency and costs alongside quality. Do not infer broad superiority from this small test.

### B. Auditor challenge, scored separately

Prepare 12 faulty snippets and six matched clean controls. Keep the expected labels outside model inputs. Build two variants for each row below, varying the passage and preserving all other properties. Add one corresponding clean control per row. Separate development examples from the evaluation cases.

| Defect | Example mutation | Expected decision |
|---|---|---|
| Fabricated citation | Introduce an invented bibliographic entry known to the fixture designer | Flag source identity for verification. Human record establishes fabrication. |
| Category error | Rename session Recall@5 as final answer accuracy | Flag a measure mismatch and retain the original table location. |
| Unsupported extrapolation | Generalise one temporal subset to all questions and all models | Flag the missing scope limitation. |
| Style fragment | Insert a copied interface label into the middle of prose | Propose removal while protecting evidence and quoted text. |
| Disconnected citation | Remove the target of an inline reference | Identify the broken link and affected sentence. |
| Circular reasoning | Make two claims depend only on one another with no external premise | Flag the unsupported component even if all node IDs resolve. |

Report true positives, false positives, false negatives, precision, recall and false alarms on the clean controls. Count a detection only when it matches the labelled target and defect type. Verify that proposed repairs preserve numbers, qualifiers and meaning. Show planted tests separately from naturally occurring errors.

### C. Measure each auditor’s contribution (P1-06)

Keep the 16 generated drafts from section 7A. Freeze each of the eight workflow drafts and the passages, references and graph it used. Save the three independent audit responses once per draft. Replay their proposed changes on separate, unsigned evaluation copies. Never regenerate the underlying text for a before-and-after comparison.

| Comparison | Question answered | Unit of comparison |
|---|---|---|
| Single prompt versus combined proposal | How does the complete workflow compare with a single prompt? | Eight matched prompt and repetition pairs |
| Original workflow draft versus coherence edits alone | Did the proposed change remove a category error, unsupported inference or contradiction? | Eight matched draft pairs |
| Original workflow draft versus style edits alone | Did it remove unwanted wording while preserving meaning, numbers and qualifications? | Eight matched draft pairs |
| Original workflow draft versus graph edits alone | Did it repair broken citations or incomplete reasoning paths without losing required evidence? | Eight matched draft pairs |

This produces 24 individual comparisons from eight drafts. The same error may be visible to multiple auditors. Never add their gains together. Report registry identity checks separately from graph connectivity. Use the distinct 12 faulty snippets and six clean controls in section 7B to assess detection performance.

**Measurement rules**

1. Two reviewers independently mark the original defects and inspect the shuffled edits against the cited sources. Resolve disagreements and preserve the initial labels. Score the full changed context and log any newly introduced defect, including damage to a previously correct passage.
2. For each draft and auditor, record errors before, verified corrections, unresolved original errors, new errors, errors after, changes in required evidence coverage, failure status, time and cost. Use stable defect IDs. Report the numerator and denominator for each rate. Keep raw counts alongside normalised rates where text length changes.
3. Compute **errors after = errors before − verified corrections + new errors** and **net errors removed = verified corrections − new errors**. Negative values show harm. Removing a necessary claim or citation without a valid replacement earns no correction credit. A warning alone counts only as a detection.
4. Preserve unchanged and failed attempts in the denominator. If a repair cannot be produced, retain the original as the comparison copy, credit zero fixes and mark the failure. Missing original drafts are failed generation attempts. Show planned and evaluable pairs separately. Never report missing results as zero errors.
5. Export the comparison table, draft hashes, diffs, repair provenance, adjudications and raw counts. Separate live observations, controlled challenges and any replay. Interpret results within the four held-out prompts. Timing repeats and evaluation copies do not increase the number of independent prompts.

**Acceptance test.** Trace one row for each auditor to the same original draft and its specific proposed changes. Verify a flag without a repair earns zero fixes. An arithmetic test with three initial errors, two genuine fixes and one new error must yield two errors after and a net reduction of one. This is a calculation test only. Show null or adverse results honestly. Release readiness requires a complete report, independent of the direction of the findings.

## 8. Minimum implementation contracts

Use stable IDs and append-only revisions. Suggested records follow.

| Record | Required content |
|---|---|
| Project and workflow | Project ID, members, allowed routes, question, constraints, version, node definitions, edge ports and required approvals |
| Run and node execution | Input hashes, model and prompt versions, state, timing, usage, result or failure, privacy label and parent run |
| Edge artifact | From and to node IDs, schema version, payload, source IDs and locators, revision, predecessor, author, timestamps and approval |
| Evidence and decision | Claim, construct, passage hash, relationship, scope, source ID, reviewer, rationale and disposition |
| Hypothesis | Testable comparison, population, outcome, score terms, confidence reasons, source links, rank history and limiting uncertainty |
| Pilot | Protocol, budget, tool, data version, status, result, uncertainty, proposed branch and next run |
| Retrieval | Corpus and index versions, query, method, passage IDs, ranks, raw scores, locators and approved citations |
| Reference check | Public DOI, registry and local fields, match status, lookup mode, timestamp, source version and reviewer resolution |
| Logical rule | Scope, typed relation, units, linked claims and passages, approved translation, solver version, result and conflict details |
| Audit | Auditor ID, live call ID, model and prompt versions, fixed draft and evidence hashes, rationale, findings, proposed changes and review |
| Benchmark | Case and condition IDs, repetitions, blinded outputs, paired diffs, reviewer labels, denominators, observed metrics and failure counts |
| Phase 1 checklist | Check ID, owner, status, test run, evidence link, blocker if any and reviewer |

Implement testable operations for project load/save, graph validation, start/pause/resume, artifact revision and restore, gate approval, model selection, passage retrieval, reference verification, rule validation, audit, paired measurement, ranking, pilot authorisation, result import and export. Validate all writes server-side. Keep local credentials and source texts out of public logs.

## 9. Phase 1 team plan and acceptance

Use one research question and a small set of permitted papers across the demonstration. Keep the six checks in the main workflow. The four leads can divide the work as follows.

| Workstream | Deliverable |
|---|---|
| Product and research | Select the papers, expected passages, public records and controlled negative cases. Own retrieval and citation acceptance (P1-02, P1-03), research scoring and the live narrative. |
| Canvas and collaboration | Show inspectable evidence, source previews, rule review, model routes, live verdicts, diffs and benchmark tables. Demonstrate two-user approval, restore and stale state. |
| Execution and models | Connect ingestion, BM25, Crossref, LiteLLM routes (P1-05), local mode, stored runs and the supplied pilot. Support the specialist’s rule extraction. |
| Assurance and evaluation | Build Z3 checks (P1-01), the three live judge calls (P1-04), controlled tests, baseline runner and individual comparisons (P1-06). Coordinate two independent reviewers. |

| Hours | Exit condition |
|---|---|
| 0-2 | Agree schemas, sources, prompt split and labels. Test all three routes, a live public DOI, the local solver and offline hardware. Identify blockers immediately. |
| 2-8 | Run one question through all five nodes and review gates. Retrieve a passage, check a DOI, review a rule and inspect the first live audit records. Prepare the baseline and controls in parallel. |
| 8-15 | Integrate the three model classes, local privacy restrictions, second reviewer, rollback and H2 pilot. Freeze benchmark inputs and start both generation routes and independent audits. |
| 15-20 | Review paired changes and controlled cases. Run the live H2 pilot, review its evidence and rerank. Check failed runs, offline behaviour and stale approvals. |
| 20-23 | Reconcile reviewer labels, export the report and six check records, test a clean installation and finish the open-source package. |
| 23-25 | Rehearse the live workflow and a clearly labelled replay. Show recovery from one failed check, sign the revised report and freeze the demo build. |

**Live acceptance sequence**

1. Upload papers, edit a connection and reject a cycle. Verify a public DOI and review a title mismatch. Open a ranked passage at its source. Show that an unsupported question remains unanswered.
2. Open an edge in a second session. Inspect the specialist’s rule and compare the same-condition conflict with the valid difference across word limits. Review the saved LiteLLM assignments and change one route.
3. Show a citation used for the wrong measure, a broken link and a pasted label. Inspect the three live audit records, review the proposed changes and recheck the edited draft. Restore an earlier version and demonstrate stale approvals.
4. Explain H3’s zero novelty credit. Run the 128-word pilot, review the timing evidence and inspect the revised ranking. Test 64 words, explain the reversal and sign only the rechecked version.
5. Show the baseline comparison, individual auditor changes, failures and clean controls. Run private processing locally and present the outbound network log. Open the six acceptance records and identify any outstanding blockers.

**Release bundle.** Prepare a source repository, an explicit open-source licence chosen by the team, locked dependencies, setup and offline instructions, sample configuration without secrets, architecture diagram, sample import manifest, workflow export, redacted traces, six acceptance records, regression tests, labelled benchmark pack, before-and-after results and known limitations. Document how to reproduce the pilot and comparison separately. Publish only with team authorisation.

## 10. Phase 2 | Automated hypothesis testing after project selection

**Product requirement for the next release.** Once the researcher selects a hypothesis, the app should design alternative studies, estimate their requirements and recommend a way to test it. A researcher approves a specific protocol and budget. The app then runs the approved computational work, performs the planned analysis, saves the outcome and proposes what to do next. The researcher reviews the conclusion and decides whether to stop, replicate or approve a new study.

Start with reproducible experiments on public benchmarks. Keep Phase 1 usable on its own. Full-scale means executing the complete approved study at the planned sample size. A large batch of exploratory trials remains exploratory.

### 10.1 Workflow and human decisions

Add a **Plan full study** action beside each signed hypothesis. Show the selected hypothesis, starting evidence, unresolved question and previous experiments in a new study view. Use inspectable nodes and edges as in section 3. Gate C releases the recommendation. It carries no execution authority.

| Step | What the application does | Researcher control and visible output |
|---|---|---|
| 1. Compare designs | Propose alternative experiments with a comparator, outcome, independent unit, assumptions and what each result would change. Include a replication where useful. | Select a design, edit it or decline. Explain why alternatives rank lower. If only one design is defensible, state the limitation. |
| 2. Estimate resources | For each option, calculate required and eligible sample sizes, expected time, hardware, memory, storage, tool fees and total cost. Show estimates as ranges with units, source and sensitivity to assumptions. | Inspect the data shortfall, required tools and resource limits. Distinguish ready, manual and blocked paths. Unknown costs stay visible. |
| 3. Approve the protocol | Validate the design and data split. Freeze the proposed protocol and present a comparison with the previous version. | **Gate D.** Approve the exact version, return it for changes or decline. Only an approved, feasible protocol may start a full run. |
| 4. Execute | Submit the registered jobs through the approved tools. Check limits, retain checkpoints, record every attempt and show actual spend against budget. | Monitor, pause, resume within the approved scope or cancel. A change of data, method, budget or tool requires a new version and approval. |
| 5. Analyse | Validate completeness, apply the registered statistical procedure in code, quantify uncertainty and check for departures from the protocol. | Inspect the paired observations or other analysis units, exclusions, calculation and limits on generalisation. |
| 6. Review and remember | Save every outcome. Link the report to the claims and original protocol. Run the three auditors on the proposed interpretation. | **Gate E.** Accept, qualify or withhold the evidence with reasons. Only reviewed evidence may affect a new recommendation. Preserve all earlier reports. |
| 7. Choose the next step | Compare follow-up tests by uncertainty reduced, decision impact and cost. Include stopping when further tests have little value. | Inspect the rationale and past attempts. A follow-up creates a linked study proposal and requires its own Gate D approval. |

### 10.2 What the protocol must contain

- **Question and decision.** Freeze the population, comparison, null and alternative hypotheses, effect to estimate, direction, primary metric and smallest effect that matters to the researcher. Identify secondary and exploratory outcomes.
- **Design.** Record data provenance, version and access permissions, unit of analysis, pairing or clustering, sampling, allocation, inclusion and exclusion rules, missing-data treatment, leakage checks and a protected evaluation split. Keep development, pilot and previously inspected outcomes out of fresh confirmation.
- **Analysis.** Register the test, assumptions, significance level, confidence interval method and level, target power, effect and nuisance assumptions used to size the study, and handling of multiple comparisons. Save the calculation, required independent units, usable count and allowance for unusable records. If the analysis is unsupported, explain the gap and request method review.
- **Execution.** Bind the data manifest, tool and code versions, model settings, seeds where applicable, repetitions, resource ceilings, permitted retries, stopping rule and analysis plan to one protocol hash. Save the approver, timestamp and reason. No outcome-dependent extension of a fixed sample. Allow interim looks only under an approved sequential design.

Before dispatch, recheck the hash, access, available sample, limits and prerequisites from section 6. A failed check should identify the missing resource and offer a remedy. If the researcher wants a smaller exploration, create a separate pilot. Keep the original full study on hold.

### 10.3 Connected tools and repeatable execution

Use a tool registry with capabilities, input and output schemas, version, data permissions, execution location, cost model and support for progress, cancellation and recovery. Start with a public benchmark loader, a local experiment runner and a statistical analysis module. A language model may propose a design and explain a result. Tested software computes sample size, estimates, tests, intervals and rankings.

- For a connected route, validate and run only approved operations in an isolated workspace. Enforce section 4 privacy rules. Never send data to a substitute service without approval.
- For an approved manual route, export the protocol, input list and result schema. Wait for a documented import with matching IDs, provenance and integrity checks. Label imported evidence clearly. If neither route is viable, show the blocker and a feasible alternative.
- Give each scheduled job a unique key. Repeated submission returns its current state. On a timeout or cancellation, record completed units and costs, stop scheduling, and reconcile outstanding jobs before retrying. Quarantine results from superseded versions. A partial run cannot silently satisfy a complete-study requirement.

### 10.4 Results the researcher receives

Produce a readable study report and a machine-readable reproduction package. Include the signed protocol, complete attempt log, permitted data or retrieval instructions, environment, analysis code, outcome counts, effect in original units, confidence interval, test statistic and p-value where applicable, adjustments, diagnostics, limitations, costs and reviewer decisions. Preserve adverse and inconclusive outcomes. Show which conclusions apply only to a particular dataset, model or setting.

Display the statistical decision separately from practical relevance. Report whether the registered test rejects the null. Compare the interval against both zero and the meaningful effect threshold. An interval spanning negligible and useful effects leaves the practical decision open. Failure to reject alone cannot establish equivalence. A failed job provides no scientific verdict.

The Research Opportunity Score ranks projects. Keep it separate from statistical evidence. Never convert a p-value into a probability that a hypothesis is true or award points for a favourable direction. When a reviewer accepts new evidence, show any proposed changes to specific criteria, recompute from the saved rubric, check the revised claims and require a new signature. A well-resolved question may move down the priority list.

### 10.5 Experiment history and next-test selection

Maintain a searchable record of the research path. Store the hypothesis, context, assumptions, protocol and input hashes, attempted method, reason for failure or success, effect and uncertainty, spend, reviewer decision and conditions for revisiting it. Link every proposal to the earlier attempts that influenced it.

| Previous observation | What the planner should do |
|---|---|
| No compatible tool, insufficient data or budget | Preserve the blocked option and the missing prerequisite. Recheck when the relevant resource changes. |
| Failed run or invalid design | Suggest a repair. Show exactly what changed. Exclude the failed attempt from evidence about the effect. |
| Valid but inconclusive result | Identify the remaining uncertainty. Compare a better measurement, a fresh larger study and stopping. |
| Credible evidence against a useful gain | Deprioritise the same approach under the tested conditions. Retain it for justified replication or a materially different context. |
| Useful gain supported in scope | Consider independent replication, testing a new setting or stopping. Keep contrary evidence visible. |

Suppress accidental duplicates. Allow deliberate replication with a recorded reason and a separate ID. Each iteration reads earlier records into a new acyclic workflow. Reopening a blocked path never starts a job by itself.

**Recommendation rule.** First filter out impossible plans. For the rest, show what the researcher could decide after each plausible outcome, how much uncertainty would remain, expected cost and time, evidence quality and sensitivity to assumptions. Keep a visible list of blocked options. Where a justified probability model exists, calculate expected information gain for the same target question across designs.

    Gain(test) = current entropy − sum over outcomes of P(outcome | test) × posterior entropy for that outcome

Record the target states, probabilities, evidence sources and units. Compare gain per unit cost only for positive comparable costs. Display absolute gain as well. Without reliable probabilities, compare decision consequences and costs qualitatively, with explicit reasons. Prefer a test that could change a decision. Include a recommendation to stop if the decision is settled or the remaining options cannot justify their cost.

### 10.6 Worked hand-off from the H2 pilot

The 20 development questions in section 6 stay excluded. The 27 reserved questions are a candidate pool. No reserved outcomes have been used in this planning example.

**Two different studies are possible.** One asks if including replies improves session Recall@5 at 128 words. The other asks whether that effect changes between 64 and 128 words. For the second design, estimate the within-question difference between the two effects and size the study for that contrast. Two separate significance decisions cannot establish that the effects differ. The calculations below apply only to the first design.

**Illustrative design for the first study.** Compare user-only indexing (A) and mixed indexing (B) on each fresh eligible question. Keep the BM25 settings and equal word budgets from section 6. Check for shared histories or dependent questions before treating pairs as independent. If dependence remains, redesign the analysis and repeat the sample-size calculation. Compare the two hit probabilities using a two-sided exact McNemar test of equality. Report wins, losses and ties, the paired percentage-point difference and a prespecified paired confidence interval. Assess direction and practical importance separately.

**Planning assumptions for this example.** Use a two-sided 5% significance level, 80% target power and a true net improvement of five percentage points for sizing. These are illustrative choices for faculty review. A win means that only B retrieves the correct session in its top five. A loss means that only A succeeds. Different win and loss rates produce the same net effect.

| Assumed win rate | Assumed loss rate | Required independent pairs | Extra pairs if 27 qualify |
|---:|---:|---:|---:|
| 7.5% | 2.5% | 337 | 310 |
| 10.0% | 5.0% | 498 | 471 |
| 12.5% | 7.5% | 658 | 631 |

**Reproducible calculation.** For each candidate sample size n, let D follow Binomial(n, win + loss). Conditional on D = d, wins follow Binomial(d, win / (win + loss)). For each d, sum the probabilities of win counts whose exact doubled smaller tail under Binomial(d, 0.5) is at most 0.05. Use zero rejection probability for d = 0. Average these conditional rejection probabilities over D and take the first n reaching 0.80. The counts exclude attrition. This calculation tests equality under a specified alternative. It does not establish that the gain exceeds five points.

**Expected app decision.** Keep the 27 reserved cases sealed. All three planning scenarios for the 128-word study require additional independent questions. Identify compatible public data and check comparability before pooling. If an adequate sample cannot be obtained, report the limitation and offer an exploratory study or a different question. The opportunity score of 57.50 cannot override a sample shortfall.

### 10.7 Implementation and release checks

Extend section 8 with a study ID, parent run and hypothesis version, versioned design options, protocol hash and approvals, per-job receipts, the analysis result, a reviewer disposition and a ranked follow-up record. Expose operations to compare designs, calculate requirements, approve, run, monitor, cancel, import, analyse, review, export and propose follow-ups. Enforce all transitions on the server.

| Test | Acceptance condition |
|---|---|
| Approvals and version changes | Gate C alone cannot launch a study. Editing the signed test or dataset invalidates Gate D. A duplicate request cannot spend twice. |
| Data adequacy | Reproduce the three planning counts above. With just 27 cases, expose the shortfall before retrieving labels or launching a job. Reject reused pilot IDs and handle dependence explicitly. |
| Tool and budget limits | Disconnect a tool, exceed a limit and interrupt a job. Preserve the traces, avoid silent substitution and show recovery options. Reject an import with a mismatched study ID. |
| End-to-end execution | Run one approved, adequately sized public benchmark through a connected tool. Reproduce the primary estimate and inference from the exported package within a documented tolerance. |
| Statistical integrity | Check known paired counts against an independent implementation. Test ties, missing outcomes, opposite effects, no discordant pairs and inconclusive findings. Repeated timings cannot increase the sample size. |
| Evidence review | Withhold a result and verify that the signed ranking stays unchanged. Accept a result and trace every changed criterion to its source. Retain the original version. |
| Memory and adaptation | Reopen the project. Show a previously blocked path, a valid negative result and an approved replication as distinct records. Change the available data and explain the revised options. |
| Recommendation | Show the next test and a stop option with reasons. Remove the probability model and check that the planner switches to a qualitative comparison. No follow-up runs without approval. |

## Source notes

**Phase 1 implementation references**

- [LiteLLM gateway documentation](https://docs.litellm.ai/docs/) for the per-node routing layer.
- [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) for public bibliographic records.
- [Z3 logic guide](https://microsoft.github.io/z3guide/docs/logic/intro/) for the local consistency checks.

**Challenge, research corpus and study design**

- Approved Seismic problem statement supplied by the team on 17 December 2026 and the expanded [REBOOT 2.0 portal](https://reboot2.bmsit.ac.in/) challenge details. The proposed scoring, schedules, pilot thresholds and benchmark sizes are design choices.
- Di Wu et al., [LongMemEval](https://arxiv.org/pdf/2410.10813), ICLR 2025, Tables 4 and 9. Refer to the session Recall@5 columns.
- Sen Hu et al., [Does Memory Need Graphs?](https://aclanthology.org/2026.acl-long.1232.pdf), ACL 2026, PDF page 13, discussion of assistant-message omission.
- [LongMemEval repository](https://github.com/xiaowu0162/LongMemEval), original benchmark README and field definitions. Record the precise dataset version when running a pilot.
- [LongMemEval-S cleaned, pinned release](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/tree/98d7416c24c778c2fee6e6f3006e7a073259d48f). The local demo includes transformed data and the MIT notice.
- [Statsmodels documentation for the exact McNemar test](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html) and [Stata reference on paired proportions and power](https://www.stata.com/manuals14/psspowerpairedproportions.pdf). Section 10.6 uses an independent exact enumeration for the planning examples. The example assumptions and calculated counts are specific to this brief.
