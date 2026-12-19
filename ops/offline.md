# Local processing and the offline rehearsal

M3/M8 · P1-02, P1-03, P1-05 · A01–A03, S08, E08–E09 · T04, T05, T15

## Submission checkpoint

The two additional isolated rehearsals and their observer discrepancies are in the [Phase 1 results](../docs/verification/phase1-results.json). In both runs six local response hashes matched. The separate macOS observer lost known events, including an expected control. **Zero external traffic remains unverified.** Retain both attempts. Use the [observer procedure](observer-kit/README.md) for a repeat and an authorised independent observer for acceptance.

## Prepare the host

Use the locked Python environment and a built client from the setup guide. Before disconnecting, install Chrome and the project’s Playwright dependency. Stage the Ollama executable at `.local/ollama/ollama` with its runtime libraries and the approved `qwen2.5:1.5b` weights in `.local/weights`. Keep its local home in `.local/ollama-home`. Do not pull weights or install packages during measurement.

For a manual walkthrough, isolate the demo host from external networking before starting any component. Start an independent process traffic capture with a separate validated blocked control. In two terminals at the project root, start the model and API respectively.

```sh
HOME="$PWD/.local/ollama-home" OLLAMA_NO_CLOUD=1 OLLAMA_MODELS="$PWD/.local/weights" \
  OLLAMA_HOST=127.0.0.1:11439 .local/ollama/ollama serve
```

```sh
env -u OPENAI_API_KEY PYTHON_DOTENV_DISABLED=1 RN_OFFLINE=1 RN_ENABLE_OPENAI=0 \
  NO_PROXY=127.0.0.1,localhost,::1 RN_HOME="$(mktemp -d "$PWD/.local/isolation-manual-XXXXXXXX")" \
  .venv/bin/python -m uvicorn research_navigator.main:app --app-dir services/api --host 127.0.0.1 --port 18149
```

Use a clean browser profile at `http://127.0.0.1:18149`. Create a private project, select Live and confirm every model node uses Local. Add two permitted sources and a question. Record the offline registry skip, inspect each identity and the ingestion output, then have the reviewer decide Gate A. Search the admitted evidence and open the exact passage. Inspect a locally generated draft and its citation after reviewing the evidence branches at Gate B. Test abstention, exclude a source, renew review and repeat search. Retain redacted traffic and receipts through review. Stop both servers when finished. Use a trusted local device with controlled examples for the demo accounts.

## Automated macOS rehearsal

With Node 24 on PATH, Chrome installed and ports 11449 and 18149 free, run the following from the project root.

```sh
.venv/bin/python -B ops/isolation-check.py
```

This independent check starts separate Ollama, API and Node/Chrome processes under macOS `sandbox-exec` with direct outbound IP restricted to localhost. It uses the production gateway with an in-process endpoint override to port 11449. A fresh application directory, clean environment and fresh browser context isolate this run. Only the disposable test Chrome process disables server-backed autofill and Safe Browsing's online hash-prefix lookups, maps external name resolution to failure and records native network events. Do not use this profile for ordinary browsing. No system network settings change. The runner checks for an OS refusal to connect to TEST-NET before startup. A separate browser tab verifies interception before application navigation.

Two controlled text uploads transition a public project to private. Browser API calls set up the test, verify a skipped lookup, check rejection of a cloud assignment and trace export, then explicitly select local routes. The browser opens the live extraction on the ingestion edge. Automated test-account decisions admit the controlled corpus. The script pauses after the next branch starts, opens the exact BM25 match, checks an unsupported search and posts a review note. These are simulated reviewer actions. No human decision, pilot, sign-off or release status is recorded as evidence of acceptance.

To exercise the disconnected T04 sequence, run the extended check.

```sh
.venv/bin/python -B ops/isolation-check.py --draft
```

The extended check resumes the graph branch. If both branches reconcile without blockers and contain no numerical rules, scripted Gate B inputs exercise live local synthesis in this disposable project. The browser checks the draft citation against the original ranked passage ID, source, locator, quotation and surrounding text. It rejects the passage, excludes the corresponding paper, reruns ingestion, renews test admission and repeats the original search against the new corpus. An invalid model response can block drafting. The script still tests exclusion independently and exits unsuccessfully if no draft citation could be verified. A complete model receipt means the gateway returned an object. Check the corresponding node attempt for validation failures. Inspect proposed relationships separately. Automated reviewers do not adjudicate correctness.

At Gate B the script compares the visible review notes with the API response. For any qualification or measurement that targets a different claim, it looks for a warning with the affected claim and locator. If there are warnings, it first attempts approval without acknowledgement. HTTP 422 and an unchanged revision are required before the controlled test can continue.

The command prints the private, Git-ignored `.local/isolation-<id>/` directory. Keep its entire contents local. The `app/` subdirectory contains raw test uploads, revision history, the native Chrome NetLog and `responses.jsonl` with model output text captured before validation. Never use the rehearsal server for actual private material.

| File | Interpretation |
| --- | --- |
| `report.json` | Process IDs, UTC interval, boundary profile, OS control and observation counts |
| `browser.jsonl` | Intercepted requests by origin and type. The blocked control is labelled separately |
| `chrome.jsonl` | Redacted native Chrome URL jobs and TCP/UDP attempts with timestamps and outcome codes. Includes browser activity outside page interception |
| `control.jsonl` | Separate rejected attempt testing the Python guard after the OS control |
| `python.jsonl` | CPython socket audit events from before API imports |
| `sockets.jsonl` | Sampled IP sockets for the API, Ollama, browser and their observed descendants |
| `review.json` | Workflow run ID, selected local receipt fields, application checks and browser counts |

The runner requires matching socket endpoints for Chrome to API, API to Ollama and Ollama to its model runner. Counts represent distinct endpoint pairs seen during sampling. Chrome native events outside the app endpoint remain visible even when the resolver or OS denied them. Any external URL job, including a failed lookup, fails the rehearsal. Chrome's IPv6 reachability check is the only external socket operation that can accompany a completed workflow. It must match the observed probe address and return access denied. Each probe still counts toward `chrome_external_attempts`.

**A successful rehearsal cannot certify zero egress.** Socket snapshots can miss short-lived connections and denied attempts. Chrome NetLog observes selected browser events. The profile does not independently measure system resolver traffic, service-mediated networking or loopback relays. A complete independent startup-through-review capture remains open. The narrower `ops/offline_check.py` uses the standard 11439 endpoint and covers Python events only.

## Local observations on 18 December 2026

The completed draft run in `.local/isolation-f5d63839f90c4fe185d0042b0c7647ab/` recorded 160 loopback URL requests, one OS-denied native Chrome IPv6 probe and 1,277 sampled socket observations. The largest sample gap was 0.272 seconds rounded up. All six local response hashes matched. The exact citation, no-match and exclusion checks passed. No external connection succeeded in the observations. Automated test decisions have no human authority.

The device denied this account read access to the four available packet-capture devices. Independent verification for the full interval remains open. Local permission observations and timing checks are under `.local/isolation-permissions-ONVudwn1/`. The earlier run `isolation-cedd3f72b0714d4c926cd7c37193b29a` had a large clock gap and is excluded from the coverage claim.

## Local observations on 17 December 2026

### Assurance reruns

The final `--draft` run that day completed in `.local/isolation-9c730a9af3f54f44b24d8a84c8441f00/`. All six local model outputs matched their saved receipt hashes. The browser opened the exact live citation and surrounding passage and verified a fresh search after exclusion. The server refused approval until warnings were acknowledged. Automated decisions were confined to the disposable project.

| Intake | Draft | Exclusion |
| --- | --- | --- |
| `45acb5fb89ee432ea1e45a7a3707b313` | `052f2f263d4c4590a64d0335b313b38f` | `a1b9bd94ef1548dc9103e9811caaf377` |

Chrome recorded 391 local URL jobs, 20 local TCP connection attempts and **seven denied external IPv6 reachability probes**. With online hash-prefix lookups disabled, the external URL job seen earlier disappeared. The 2,153 socket observations included both ends of 20 browser-to-API, two API-to-Ollama and six Ollama-to-runner connections. No successful external connection was observed. Independent verification remains open.

The preceding `--draft` run completed in `.local/isolation-58ec83f0501c45bf93ee90ad9fa69c67/`. All six local model outputs matched the saved receipt hashes. No Gate C signature or release decision was made.

| Run | Observation |
| --- | --- |
| `37a6733d22fd4d64bf6e2259659135bd` | Offline registry skip, cloud and trace export refusals, first-ranked exact passage and abstention on the unrelated search |
| `1d6aba630da144d8a9056b6a3be3e025` | No unrelated claim links, two review warnings, refusal without acknowledgement and exact live draft citation with context |
| `8dc52859b0bc4a31be8b8ba4f74ac7cd` | Renewed test admission after exclusion, stale draft invalidated, zero results on the original query |

All 263 page requests used loopback. The 996 socket observations included both ends of 17 browser-to-API, two API-to-Ollama and six Ollama-to-runner connections. No successful external connection was observed. Chrome recorded **one failed external name resolution and seven denied UDP probes** outside the page interception log. Independent zero-egress verification remains open.

On the earlier graph prompt, revision 30 of run `00c6178079464edd9c16e5cab36a02c5` in `.local/isolation-c7fb7e6fad9d44dfa00e484bdfcc62b2/` stored six Gate B warnings, including both reciprocal qualifications and their passage locators. The revised graph prompt removed both unsupported edges on this controlled pair. The application retained both claims and their canonical passage links. The later runs displayed the two remaining missing-definition warnings and rejected approval without acknowledgement. Scripted gate actions carry no human authority.

Native Chrome logging added evidence that page interception alone missed. In `.local/isolation-9d5baf76dce84b4bbe34fb738b9087ef/` all 210 intercepted page requests were local. The browser also attempted 19 external URL jobs, including 18 for autofill, which failed name resolution. Eleven UDP probes were denied. In `.local/isolation-f61df8d066834c919e6a85bbc941704b/` disabling autofill removed those requests. Six other external URL jobs failed resolution and nine UDP probes were denied. The final browser profile also preserves Playwright's startup restrictions on optimization hints, network time and search.

### Extended run after the model output constraints changed

The command with `--draft` completed in `.local/isolation-a797fea8f7894c6cb63f6acc1792f8e9/`. The application ran six local LiteLLM calls to Qwen 2.5 1.5B. The saved response contents matched all six receipt hashes.

| Run | Automated observation |
| --- | --- |
| `e0f6f5cebce4422ca99b1dff3fe40ff1` | Rank 1 BM25 hit at 2.015802, exact source opened, no matches for an unrelated search |
| `d83df2a9f56c4554bd5ff258d663d26b` | Live synthesis returned one quoted claim. The browser opened the same passage and verified its ID, source, locator and surrounding text |
| `eefe4b4a393c4022a003d9baf7537981` | Rejection and exclusion invalidated the old draft. The new corpus contained only the control. The repeated query returned no matches |

**Adjudication withheld.** The graph returned two unsupported reciprocal “qualifies” links between rainfall and session retrieval. The browser exercised the draft path using scripted gate actions. No human reviewed or signed the result. Search abstention was observed at the retrieval step. No end-to-end sign-off was attempted.

All 174 intercepted application requests, two audited Python connections to the model server and 846 sampled sockets used loopback. These are observations of different activities and must not be summed. The independent OS, Python and browser controls all blocked their attempts. A local review of the six top-level traffic and summary files found none of the controlled passage strings, bearer-token prefix or hosted credential name. Raw text stays in the private `app/` directory.

### Earlier attempts

Run `9b309d6c90954763a605f57d5dac6163` in `.local/isolation-bd28343302794cafac8b389626450be4/` returned the expected metric from explicitly labelled controlled text. The browser opened the rank-one match and recorded a review note. All 61 application browser requests and two audited Python model connections used loopback. The 223 socket observations showed only loopback addresses. Both negative controls blocked as expected.

Earlier run `082d4547a2e94a2c99f3d94668951bc5` in `.local/isolation-268de898386f44fa91ad67b800c2b5ed/` returned an incorrect metric field for natural prose and timed out opening a search result during concurrent execution. The later rehearsal used labelled text and waited for a paused workflow. Successful extraction on that input leaves the earlier semantic error unresolved.

The extended rehearsals below all found the expected passage, abstained on the unrelated search and removed the rejected source from the newly admitted corpus. Each failed before the browser could verify a draft citation. Failures remain in the local revision history and are excluded from live acceptance.

| Draft attempt | Directory under `.local/` | Observed failure |
| --- | --- | --- |
| `17f88a09f50a452f874083e6892a2c1b` | `isolation-20366a39c5a248e48b7357641f1b41e6` | Duplicate graph ID on labelled Recall@5 example |
| `7b06599c1e4245fb86ee062146a8ed63` | `isolation-b5eac9ac59f24e75a90bfc6a7dea49b3` | Empty units in two proposed rules on a full-sentence question |
| `e954b446c9b24d3a9cf5740607cd7f3c` | `isolation-a0e9209bbaac406987adeecf324425a4` | Duplicate graph ID on a labelled precision example |
| `f18852c351b5414192e6a0fff64f737f` | `isolation-a88761902a744d21a58db940d5232425` | Revised graph grammar yielded a valid structure but two unsupported “qualifies” links between rainfall and retrieval. Synthesis repeated a claim ID. Raw outputs retained locally. |
