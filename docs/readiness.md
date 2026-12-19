# Dependencies, decisions and risks

[Plan](superpowers/plans/2026-12-17-phase-1.md) · [Architecture](architecture.md) · [Acceptance](acceptance.md)

**Preflight goals** — Prove the model routes, a genuine public DOI, a local solver call, disconnected inference and two named sessions. Confirm permitted passages, the review roster and the cost ceiling. A missing dependency blocks its live check. Continue independent work with labelled fixtures while resolving the dependency.

## Access and infrastructure register

The original review questions below record dependencies and risks. The [actual profiles](../ops/preflight.md) and [verification report](verification.md) record the approved routes, budget, local runtime and unresolved dependencies.

| Need | Access and configuration | Readiness evidence and owner |
| --- | --- | --- |
| Demo host | One computer, two isolated browser profiles, local storage, permissions for an isolated offline run and network capture. Keep the API and model services on loopback | EM and CC verify start, restart, disconnected operation and both users |
| Build tools | Python 3.12 with uv and locked Python dependencies, Node 24 and npm with lockfile, cached browser binaries, packages, fonts, PDF viewer and local model weights | EM repeats installation from the documented inputs on a clean environment and starts the prepared offline bundle |
| LiteLLM | In-process SDK, static route map, no provider keys in UI. Pin gateway and provider adapter versions | EM saves assignments and proves requested and actual provider/model identities match or explicitly flags differences |
| Frontier and specialist | One or more authorised provider accounts with API credentials and quota for two distinct model IDs. Use the approved routes and [server-side key setup](../ops/preflight.md) | EM records both live receipts, context/output limits, structured response results, latency, per-token prices where known and agreed spend cap |
| Three judges | Three distinct tasks, schemas, prompt versions and calls via LiteLLM. Prefer a judge model distinct from generation. Share credentials or models where necessary and disclose overlap | AE confirms the route per task, provider overlap and actual call IDs. No requirement for three additional subscriptions |
| Local open weights | Preload a permitted quantised model and record its digest, licence, context size and hardware use. The local route maps to the loopback [LiteLLM Ollama route](https://docs.litellm.ai/docs/providers/ollama). Use [Ollama local-only mode](https://docs.ollama.com/faq) with `OLLAMA_NO_CLOUD=1` | EM tests cold start, extraction, local judging and schema correctness while disconnected. A local endpoint needs no cloud provider key |
| Offline network controls | Pin a gateway supporting [LiteLLM offline mode](https://docs.litellm.ai/docs/proxy/outbound_requests) and [telemetry controls](https://docs.litellm.ai/docs/proxy/telemetry). Set `LITELLM_OFFLINE_MODE=true` and `LITELLM_TELEMETRY_DISABLED=true` before startup. Remove remote callbacks and cloud destinations in local mode | EM verifies with a network log, including browser, API, gateway and local model processes. Offline catalogue settings alone do not restrict selected providers |
| Crossref | [Public REST access](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/) requires no API key. Send the encoded public DOI only to the works endpoint. Serialise lookups, honour service limits and back off on throttling | PR tests a live match and controlled wrong title. Candidate from [Hu et al., ACL Anthology](https://aclanthology.org/2026.acl-long.1232/) is `10.18653/v1/2026.acl-long.1232`. [Both live comparisons](verification/registry.json) completed |
| Local processing | pypdf, BM25, NetworkX, SQLite, Z3 and Node need no hosted service. Store uploads, indices, database, attempts and evidence outside tracked paths | EM checks known passage, scoped solver example, writable disk, app restart and runtime isolation |
| Inputs | Obtain permitted text-readable versions of [Wu et al.](https://arxiv.org/abs/2410.10813) Tables 4/9 and [Hu et al.](https://aclanthology.org/2026.acl-long.1232/) PDF p. 13 or equivalent approved passages. Use one consented local private example. Record hashes, rights, exclusions and locators | PR checks extraction against rendered sources. Keep restricted material local and provide import instructions. The [pilot](pilot-review.md) supplies its own transformed subset |
| Identity and review | Generate a local session secret outside Git, provision two named demo accounts with role checks, and schedule two independent human evaluators. Roles may overlap if evaluation remains independent and blinded | CC verifies concurrent access and conflict view. AE verifies reviewers cannot see prior labels before submitting their own |
| Release | Team chooses an explicit open-source licence for project code. Retain data notice, document permitted redistribution, prepare sample config without secrets, lock files and offline instructions | Product lead confirms rights and licence before packaging. Only team authorisation permits publication |

**Host observation during planning.** The workspace machine reports macOS arm64, 16 GiB RAM, about 39 GiB available disk, Node 24.24.0, uv and Python 3.12.14 via `python3.12`. The default `python3` reported 3.9.6. Use an explicit 3.12 environment. Ollama, LiteLLM and Z3 command-line programs were not found on the current PATH. This does not establish their availability in other environments or local model performance. No installation, API call with credentials or model download took place.

## Decisions for review

| Question | Proposed default | Decision point |
| --- | --- | --- |
| Who supplies model access and how much can be spent? | Use existing approved deployments if available, select exact IDs after a latency and schema trial, set a hard spend cap and log unknown cost explicitly | Team and EM before paid calls. No implied spending authorisation |
| Which corpus and local sample are permitted? | One AI-memory question, the two PRD papers where permitted and one local text with no external access. Verify identity locally for a paper without a matching DOI | PR before upload or cloud use |
| What does H2's equal “token” wording mean? | The fixed experiment equalises regex words. Label this proxy explicitly and leave model-token equality an open question | Faculty reviewer before freezing the protocol |
| What if a pilot is declined, withheld or inconclusive? | Keep prior work intact. Show a provisional decision and pending uncertainty. The team demo still needs an authorised live measurement, evidence review and checked reranking. Exercise withholding separately | PR at planning review and before the demo |
| What must pass the benchmark? | Use the PRD's proposed 2 + 4 prompts and two repeats, six metrics and all controls. Require a complete, honest report. No invented improvement threshold | AE freezes rubric and size before evaluation |
| Which research scoring policy applies? | Freeze the suggested weights, 10 s paired budget and 20% reserve as versioned demo defaults. A 10 s worker safety limit is a separate execution guard | Faculty reviewer before scoring. Treat these as uncalibrated assumptions |
| How is a signature represented? | Authenticated, timestamped decision on an immutable digest, with reason and visible history. No certificate infrastructure assumed | CC confirms the demo roles and reviewer permissions |
| Which licence and distribution rights? | Team approved MIT for its code and adapted pilot on 18 December 2026. Preserve the dataset notice. Confirm permissions for prompts, papers and published traces | Team before packaging and separately before publication |

## Capacity and failure planning

**Pilot timing limitation.** The existing 10 s safety limit covers five raw passes. A projected range entirely above 8 s would require more than 5 × 8 × 979 / 2,278 ≈ 17.19 s for those passes. The default safety limit therefore prevents a live limited-reserve or all-over-budget result with the default scoring allowance. Keep the safety limit, classify a timeout as inconclusive with no credit and test the other bands with a smaller approved scoring budget or labelled policy inputs. Do not reinterpret controlled values as measurements.

With the proposed evaluation, plan for **16 generation calls + 24 workflow judge calls + 54 challenge judge calls = 94** if all three judges see each of 18 challenge items once. This estimate excludes extraction, development, demo, rechecks, retries and other upstream work. At 60 seconds per serial call it would take 94 minutes. Measure throughput first. Estimate spend per route from input and output tokens times its respective prices, plus retries, then compare with the approved cap. Do not assume that missing cost data means a free call.

Two reviewers each inspect up to **48 output versions** (16 originals, 8 combined, 24 individual) and **18 controls/challenges**. Reuse each original adjudication across its comparisons. At four minutes per output and three per challenge this is 246 minutes per reviewer, leaving 54 minutes in the five-hour window. Six minutes per output pushes that to 342 minutes. These are planning estimates. Calibrate with development cases by hour 8, freeze by hour 12 and start blinded batches as soon as ready. Reserve hours 20–23 for reconciliation.

| Risk and early signal | Response | Owner |
| --- | --- | --- |
| Critical — quota, unavailable specialist or slow local inference | Test real routes by hour 2, pre-stage weights, shorten matched output limits before freeze, serialise local calls. Require explicit reassignment and reruns if a model changes | EM |
| Critical — reviewers cannot finish the paired comparisons | Book both early, time development examples, keep source previews adjacent and batch blind reviews. Escalate capacity early. Retain every planned denominator | AE |
| Critical — unexpected egress at process startup or private merge | Block remote dispatch, use a local-only launch profile, pre-cache assets, isolate the run, inspect logs from startup. Any observed app egress fails privacy acceptance | EM |
| High — PDF table loses captions, offsets or column semantics | Preserve the original, compare to rendered page and verify selected text. Record a corrected text version and require reapproval. Exclude unreadable portions | PR |
| High — provider drift, invalid structured reply or failed audit | Record actual IDs, schema version and failures. Expose explicit retry. Block signing and keep prior attempts. Never accept replay as live | AE |
| High — stale edit or slow result overwrites reviewed evidence | Check versions inside writes and at completion, quarantine stale results, display a conflict diff and retry only from current dependencies | CC |
| High — scoping, unit errors or label leakage corrupt evaluation | Use typed scope keys, reviewed rule translation, protected evidence spans, isolated labels and hash-checked inputs. Invalidate contaminated comparisons and document reruns | AE |
| High — 25-hour integration delay or service outage | Integrate one question by hour 8. Cut styling extras and optional integrations first. Keep a labelled replay for explanation, record any unmet check as failed or blocked | All |
| High — device load biases timing and online calls compromise offline proof | Separate H2 timing, online benchmark batches and disconnected capture. Record environment and all five times. Withhold unreliable results | EM |
| High — unsupported licence or restricted corpus in release | Use permitted extracts or a link and import recipe, keep private data out of public bundles and hold publication until cleared | PR |
