# Check macOS network observations alongside the offline rehearsal

M3/M8 · P1-02, P1-03, P1-05 · A01–A03, S08, E08–E09 · T04, T05, T15

This optional diagnostic runs the existing controlled, two-upload local draft exercise. It uses the same browser test and server, fresh application and model homes, and stricter per-process macOS sandbox profiles. It cannot certify absence of all external traffic. Agreement among the observations is a useful check on the collection method. Missing controls or divergent counts leave independent acceptance blocked.

## Run on a prepared Mac

Follow `ops/setup.md` and `ops/offline.md` first. Use the built client, Chrome, Playwright, Node 24, the project's Python 3.12 environment and the approved preloaded Ollama runtime. Verify the local model hashes from `ops/preflight.md`. The macOS account needs access to its process reports and an APFS volume supporting `cp -cR`. Leave ports 11449 and 18149 free. Run only on controlled examples. No downloads, paid calls, administrator access or changes to system settings are needed for this diagnostic. Some macOS versions can restrict or omit sandbox reports.

From the project root, use the directory containing these four Python files for `kit`. The example assumes that the diagnostic is in `ops/observer-kit`.

```sh
kit=ops/observer-kit
.venv/bin/python -B -m unittest discover -s "$kit" -v
.venv/bin/python -B "$kit/capture.py"
```

The runner prints a trial name. Inspect `.local/phase1-final/offline/trial-*/summary.json` for that trial. For a completed exercise, the summary can be recomputed without any model requests using this command with the printed name.

```sh
.venv/bin/python -B "$kit/review.py" .local/phase1-final/offline/trial-REPLACE
```

Each capture creates a private directory, clones the local model files, and uses links to existing runtime and source directories. Keep the entire trial local. Never archive it with a submission. It can contain private uploads, local keys, model outputs, Chrome NetLog, SQLite stores, system metadata and absolute paths. The launch harness and its startup controls run before the private example. Do not run the harness against an active project. The scripted reviews have no human authority.

## Read the result

A separate `/usr/bin/log stream` observes tagged macOS kernel sandbox reports before process startup and until after teardown. Profiles permit only outbound loopback TCP to the API for the browser, to Ollama for the API and to dynamic loopback ports for Ollama's local runner. They deny other direct outbound operations and selected networking service lookups. Independent controls use closed loopback ports and the reserved TEST-NET-1 address with no payload, before and after the exercise. The observer must capture each permitted local and denied external operation. The harness also requires a separate OS denial, a Python guard rejection and a browser interception.

The reviewer checks the saved response digests against all six original private receipts, the local ledger, selected markers in redacted records, and the OS observations against browser, Python and socket records. Repeated sandbox events can be coalesced. A count from a duplicate report is the number of repeats. Local socket samples, URL jobs, attempted connections and OS reports are different observations and must never be summed.

Exit status 1 on a completed exercise flags a discrepancy. Inspect `summary.json`, `observer.json`, `kernel.jsonl` and the underlying local `workspace/.local/isolation-*/report.json` and `review.json`. If startup failed, only part of this evidence may exist. Exit status 0 would indicate agreement for these checks only. It never grants a Phase 1 pass.

## Complete independent verification

Have an authorised operator use an isolated, instrumented demo host. Capture only the demonstration scope, including descendants, browser helpers, model runners, resolver traffic and any OS service or loopback relay that could act for them. Preserve only redacted process IDs, destinations, timestamps, counts, outcome codes and dropped-event statistics. Exclude payloads and unrelated activity.

Begin a continuous independent capture before any process starts. Use a separate controlled, public negative test that the observer can actually see. Distinguish a blocked attempt from transmitted traffic. Confirm expected loopback flows, verify the application from startup through the review, then repeat the independent control after shutting down. Reconcile controls and process-level records, reject gaps or unexplained events and keep denied probes visible. A packet trace can miss attempts denied before a packet exists. Pair any packet evidence with validated attempt-level records. Obtain the designated reviewers' sign-off after inspecting that evidence.
