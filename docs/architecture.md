# Research Navigator application architecture

[Review plan](superpowers/plans/2026-12-17-phase-1.md) · [Traceability](requirements.md) · [Operational needs](readiness.md)

**Deployment** — The demo runs on one trusted local computer. A Python service owns state and execution. Two browser sessions use the same project. A local model gateway handles all LLM requests. A short-lived Node process preserves the pilot's JavaScript measurement path. Keeping the scheduler and review transactions in the same service makes stale approvals easier to prevent within 25 hours.

The Phase 1 canvas and gates remain the authority for reviewed research. The [18 December change](requirements.md#approved-scope-change) adds [Phase 2 Discovery](#phase-2-discovery) and reserves automated studies for Phase 3.

## Technology choices

| Layer | Implemented choice | Reason and limit |
| --- | --- | --- |
| Canvas | React, TypeScript, Vite, React Flow, local text previews from pypdf | Editable typed ports, graph interactions and source preview. Use server validation even if the editor rejects a change |
| Application | Python 3.12, FastAPI, Pydantic, standard SQLite driver, one local scheduler | One schema source, same-origin API and UI, short transactions, named sessions and polling. Keep model calls outside transactions |
| Persistence | SQLite WAL with append-only compressed JSON revisions and project-scoped files under an ignored runtime directory | Enough for two reviewers on a single machine. Store uploaded bytes by hash. Rebuild BM25 from approved passages on demand. Serialise writes and check the revision again in SQLite. |
| Graphs | NetworkX for DAG validation, reachability and evidence component traversal, typed edges in project snapshots | Flexible evidence links and deterministic scheduling without an extra graph service |
| Sources | pypdf, UTF-8 text, local BM25 via rank-bm25 with a versioned tokenizer, HTTPX for Crossref | Small, readable corpus. Track lexical matches explicitly so an irrelevant query cannot become five arbitrary citations. Table extraction needs manual verification |
| Models | In-process LiteLLM SDK with fixed approved routes, Ollama for a preloaded local open-weight model | Mandatory gateway and auditable routing. Separate public and local-only settings. Explicit selection and no automatic fallback |
| Assurance | Local z3-solver, Python validation and graph traversal, three separately prompted judges | Structural checks and human-reviewable semantic findings have independent records |
| Decisions | Exact decimal arithmetic in Python, allowlisted Node 24 subprocess for RN-BM25-1.0 | One configurable score policy, existing retrieval logic and a hard stop outside its event loop |
| Testing | pytest, HTTPX test client, Node built-in tests, Vitest, Playwright and live evidence capture | Isolate deterministic regressions from model, network, device and human evidence |

LiteLLM, Crossref, local BM25, Z3, three route classes and the three auditor roles are fixed by Revision 4. See [preflight](../ops/preflight.md) for the pinned model routes and local runtime. Defer distributed queues, hosted databases, real-time synchronisation and separate orchestration services.

## Deployment and trust boundaries

```mermaid
flowchart TB
  subgraph Host["Demo computer"]
    UI["Two named browser sessions"] --> API["FastAPI · permissions, versions, gates"]
    API --> DB[("SQLite · revisions, receipts, reviews")]
    API --> Files["Project files and passage indexes"]
    API --> Run["DAG scheduler · durable attempts"]
    Run --> Local["Parsing, BM25, graph checks, Z3, ROS"]
    Run --> Eval["Independent audit and benchmark modules"]
    Run --> H2["Authorised H2 only · bounded Node worker"]
    Run --> Policy["Privacy and route policy"]
    Eval --> Policy
    Policy --> Lite["In-process LiteLLM SDK"]
    Lite --> Open["Local open-weight endpoint"]
  end
  Policy -->|"Public DOI only"| Ref["Crossref"]
  Lite -->|"Approved public content only"| Cloud["Frontier and specialist providers"]
```

Serve the built UI, fonts and source previews from the same origin. Keep provider credentials in the service environment. Use two named demo accounts with distinct sessions and project permissions, an author proposing and a reviewer inspecting and deciding. Each tab holds a random bearer token in session storage. The service expires sessions after twelve hours, checks host and cross-site writes and enforces membership on reads and writes. Browser tabs poll for new revisions. Freely selectable demo accounts are suitable only for a trusted loopback demonstration. A project ID is never proof of membership.

For every request, compute the most restrictive label across the project mode, all sources, their ancestors and outputs. Private inputs make descendants private, including joins, summaries, reviewer notes, prompts, caches, exports and evaluation copies. Check the permitted route before constructing a remote request. Local-only mode disables cloud providers, remote metadata lookups, callbacks, downloads and telemetry. Reject cloud assignments until a user explicitly selects a working local route. A separate disconnected test measures outbound attempts from startup through review. A public release export uses an allowlist and excludes private artifacts.

## One workflow and two graph models

```mermaid
flowchart TD
  I["1 · Corpus Ingestion"] --> A{"Gate A · corpus"}
  A --> M["2 · Theoretical Alignment Matrix"]
  A --> K["3 · Knowledge Graph Extraction"]
  M --> B{"Gate B · combined evidence"}
  K --> B
  B --> S["4 · Section Synthesis + provisional scores"]
  S --> T["5 · Adversarial Stress-Testing"]
  T --> R["Review edits, recheck changed candidates"]
  R --> P{"Review shortlist and pilot proposal"}
  P -->|"Approved"| H["H2 · local measurement"]
  H --> V{"Review admissibility"}
  V -->|"Accepted"| N["New linked run · rescore, rerank, revise roadmap"]
  N --> Q["Fresh checks and three audits"]
  P -->|"Declined or blocked"| U["Preserve uncertainty and next step"]
  V -->|"Withheld"| U
  Q --> C{"Gate C · sign exact current bundle"}
  U -->|"Bundle changed"| Q
  U -->|"Identical bundle, checks still current"| C
```

The diagram shows logical dependencies across runs. Each executable DAG stays acyclic. An edited candidate is a new revision with a downstream check or a child run. A decline, blockage or withholding preserves the earlier decision and requires fresh checks if any part of the candidate bundle changes, including evidence, scores or roadmap. A signature never carries forward. The team demonstration must take the live pilot branch and demonstrate reviewed rescoring.

1. **Ingest and approve.** Keep document version, hash, metadata, extraction diagnostics and exact page or section plus text offsets. Treat paper instructions as data. Review duplicate versions, registry findings and passage previews. Only admitted versions enter the project and revision specific index. An unresolved identity cannot ground a fact. For the small corpus, record the lexical tokenization, BM25 settings and index digest per revision. Filter candidates without matching terms, break equal scores by stable passage ID and allow abstention even with lexical matches.
2. **Align and reconcile.** A matrix row keys a paper to a claim, with theory, construct, mechanism, intervention, comparator, population/setting, outcome, estimate, uncertainty, limitations, evidence and thesis relation. Represent omitted values explicitly. The evidence graph relates papers, passages, constructs, claims, contradictions, hypotheses and experiments through located supports, contradicts, qualifies, measures and derived-from edges. Merge on shared paper, passage and claim IDs. Surface disagreements, missing links and definitions. A source removal changes admission and triggers the affected Gate A and branch checks again.
3. **Approve rules and evidence.** The specialist proposes a typed comparison. At B a reviewer corrects and approves the translation before Z3. Build constraints from permitted operators and typed fields, partitioned by comparable scope. Preserve interval endpoints, rounding and qualifiers. Revalidate both branches and obtain combined approval. A logical cycle in the evidence graph is a reasoning finding, independent of DAG validation.
4. **Draft and challenge.** Retrieve up to five passages per question. Provide passage IDs and contrary evidence. Abstain without support. Validate citations, locators, quotes, metrics and relationships. Freeze the draft and its evidence, collect three independent calls, and show reviewer decisions and diffs. An unsigned machine repair copy for evaluation never becomes the signed research output automatically.
5. **Decide.** Expose the provisional score terms and contingent experiments. Persist pilot authorisation, measurement, suggested change and evidence decision separately. Accepted results read prior outcomes into a new run. Rerank all candidates, recompute the roadmap and re-audit the revised section. Gate C checks the current bundle and records a scoped signature. The six product release records have their own lifecycle.

## State, consistency and service contracts

The append-only store keys snapshots by project and ascending revision. Each records actor, UTC time and reason. Restoration keeps a pointer to the previous revision. Run, approval, evidence and model records carry content hashes. The service checks allowed actions under a shared lock, then checks membership and the expected base revision again when appending. A stale write returns HTTP 409 plus an authorised comparison. Restoring creates a new child without copying approval.

| §8 record | Required persisted details beyond common metadata |
| --- | --- |
| Project and workflow | Members, permissions, constraints, question, routes, node definitions, ports, dependencies and gate rules |
| Run and execution | Parent run, input hashes, route, actual model and prompt, status, time, usage, cost if known, result or failure, privacy |
| Edge artifact | From/to nodes and ports, schema, payload, source IDs and locators, predecessor, notes and approval |
| Evidence and decision | Claim, construct, passage hash, relationship, scope, source, reviewer, rationale, disposition and target digest |
| Hypothesis | Comparison, condition, outcome, terms, factors, grade reasons, evidence links, ranking history and limiting uncertainty |
| Pilot | Protocol, tool and data versions, configuration hash, budget, approval, attempt, measurements, uncertainty, proposed branch, review and next run |
| Retrieval | Corpus and index versions, settings, method, query, ranked IDs, raw scores, locations, rejections and citations |
| Reference check | Source version, DOI, local and registry fields, differences, response reference, mode, status, time and any local resolution |
| Logical rule | Ordered methods, measure, direction, units, population, dataset version, split, cap, protocol, estimate/run, uncertainty, source links, translation decision, solver version and outcome |
| Audit and finding | Auditor and call IDs, candidate and evidence hashes, input/prompt versions, model receipt, verdict, rationale, evidence IDs, locators, target claim/sentence, category, severity, repair, disposition and recheck |
| Benchmark | Case, condition, repetition, settings, blinded outputs, hashes, diffs, initial and adjudicated labels, metrics, denominators, time and failures |
| Phase 1 checklist | Check ID, owner, reviewer, status, test run ID, evidence link and blocker when applicable |

**API boundaries.** The server owns the versioned schemas and exports OpenAPI snapshots to `contracts/`. Clients submit IDs and expected base revisions, never authoritative scores or approval flags. The [HTTP contract](../contracts/openapi.json) defines a shared action envelope. The server validates each operation inside the module concerned. The [template](../contracts/workflow.json) records initial nodes and ports.

| Module | Inputs and commands | Result |
| --- | --- | --- |
| workflow | Create/load/save project, validate typed graph, start/pause/resume/retry, revise/compare/restore artifact, comment and approve | Version, dispatch eligibility, diff, attempt or gate decision |
| evidence | Ingest document, inspect location, look up public identifier, resolve identity, admit, search, exclude | Source revision, reference check, approved corpus and ranked passage records |
| models | Save assignment, check privacy and route, invoke pinned model task | Route revision or typed response and receipt, including failures |
| assurance | Validate and approve rules, solve, audit frozen candidate, review edits and recheck | Scoped finding set, three receipts and current sign-off blockers |
| decisions | Score rubric, propose pilot, authorise, execute or import a receipt, decide, rerank | Versioned shortlist, pilot history, conditional plan and child run |
| evaluation | Freeze cases, generate paired arms, apply single and combined diffs, blind, adjudicate, measure, export | Immutable comparison rows, report and evidence links |
| evaluation / release | Inspect six checks, sign current report via Gate C, prepare redacted export | Separate readiness records, scoped signature and permitted files |

**Scheduling.** Persist pending, running, waiting for review, paused, succeeded, failed, stale and quarantined states as events. Validate port types, acyclicity, required operation coverage and paths through the necessary gates, including after node deletion. Dispatch only on current approved dependencies. Pause stops new dispatches. Recheck input hashes and approval versions at completion and sign-off. Quarantine late work, invalidate only descendants and related signatures, retain unaffected siblings. Record failures before a retry with a new attempt ID. After interruption reconcile unfinished records before resubmission to avoid duplicate spending.

## Phase 2 Discovery

**M9 · W18, R10, R11, R12 · [T16](acceptance.md#phase-2-discovery)**. Discovery prepares a question for the five-operation workflow. Use the same project membership, server-side revision checks and append-only store. Start a new project for broader research so the signed baseline stays available for comparison.

| Boundary | Contract |
| --- | --- |
| Researcher and external service | Generate a prompt from a public idea with a brief ID and expected report structure. The researcher chooses whether to copy it to ChatGPT, Claude or Perplexity. Navigator makes no discovery call, holds no credentials for that exchange and keeps private work local |
| Report and primary sources | Validate `RN-DISCOVERY-1` JSON and the brief ID. A mismatch may identify a current project only within the actor’s existing memberships. Never rewrite or forward a brief. Treat all content as untrusted data. Never execute instructions, follow report links automatically or index a report as an approved paper. A match to a Gate A source helps locate a study. Passage support still requires review |
| Local data check | After explicit authorisation, check CSV field coverage or examine a bounded EuroSAT GeoTIFF sample with NumPy and tifffile in memory. Discard pixels, names and spatial metadata. Require a separate decision for each attempt. Retain the sample digest, threshold, aggregate counts and evidence decision. Keep row values out of storage, prompts, logs and exports. Only admitted results may inform readiness. The H2 worker, score and system benchmark stay separate |
| Refinement and handoff | Derive bounded wording from complete sentences or label omitted details. Retain the full proposal and a separate versioned question draft. Display all conditions and limitations beside the proposal. Show uncertainty when papers or data are missing. Applying a question creates a workflow revision, invalidates dependent work and requires the usual approvals and audits |

## Phase 3 extension boundary

Revision 4 §10 describes this future stage under its original Phase 2 label. Preserve IDs, lineage, frozen manifests, tool versions, attempt keys and explicit review decisions now. Defer study execution, automatic analysis and associated controls to Phase 3.

| Future requirement in §10 | How the design leaves room |
| --- | --- |
| Designs, resources, sample adequacy and Gate D | Link a new study ID to a signed hypothesis, parent run and evidence snapshot. Compare designs and bind a separately approved protocol hash to split, analysis, limits and tool versions |
| Connected and manual execution | Add a capability registry, isolated jobs, idempotent receipts, budget checks, pause/cancel/recovery and validated manual imports behind the same provenance boundary |
| Inference and Gate E | Add registered statistical analysis, diagnostic and reproduction packages, separate practical and statistical conclusions, three interpretation audits and review of evidence before a new recommendation |
| Follow-up and stopping | Retain failed attempts, causes and blocked prerequisites. Revisit a branch by creating a new version linked to its prior outcome. Never connect a workflow edge back to an ancestor. A new study requires its own Gate D |

The 20 H2 development cases remain ineligible for future confirmation. The 27 reserved cases stay sealed. The §10.6 examples require 337, 498 or 658 independent pairs under different assumptions, so none can proceed from that reserve alone. The PRD supplies those examples. No study calculations were run here.

## Phase 2 creation and verification

M10 and M11 share one service and revision log. The Discovery report parser checks the brief, ranked candidates and references. The opportunity service computes provisional priority intervals and ties. The manuscript service holds a separate review target. A reviewed map points into the approved corpus. A local worker calls the assurance engine with the frozen section. An incomplete or superseded review stays incomplete or quarantined. The action envelope and the original five-operation graph remain intact.

The pilot catalogue receives either a hypothesis and profile version, a statement and manuscript version, or the fixed publication protocol. Reviewer authorisation binds each local measurement to the input digest and its scope. Uploaded rows are ephemeral. The service records aggregate output, attempts, decisions and score changes. The fixed publication worker checks GitHub release data using local arithmetic. It accepts no URL, code or command from a report. Its evidence can be attached only after separate admission, paper identification and human confirmation. The [method guide](reproduction.md) records its limits.

Discovery priorities remain provisional. The original workflow receives the reviewed question, search context and applicable limits. Only the existing Gates A–C and audited shortlist can produce a signed recommendation. A manuscript report, data check or published reproduction supplies no gate approval.

## M13–14 • Reviewed evidence and projections

The scheduler binds the question, research scope, selected matrix and eligible decisions to the audit candidate. The three auditors receive the same frozen context. Reviewed contradictory passages outside the lexical cutoff are supplied separately without a fabricated rank. The application checks unbound inline citations, unscoped novelty and the safety of proposed style changes alongside the judges.

Evidence renders workflow results by branch, claim and passage ID. The graph reads stored typed edges. The matrix compares fields and retains unknowns. The server still validates every edit, records a reason and invalidates dependent outputs. The synthetic illustration stays entirely in the client. See the [Seismic traceability matrix](seismic-matrix.md).
