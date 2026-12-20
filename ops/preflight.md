# Preflight and external access

M0, M3 and M8 · T01, T04 and T05

Start with [setup](setup.md). The local launch target is one trusted Mac, one Uvicorn process, one loopback Ollama endpoint and two browser profiles. Local POSIX shell examples run at the repository root. Windows and multi-host deployment have not been verified.

## Profiles

| Profile | Configuration | Boundaries |
| --- | --- | --- |
| Preview | `./Start\ Navigator.command` | Controlled generation and audits, no hosted inference. Public registry checks and the separately authorised Node pilot are real actions even in Preview |
| Private or disconnected | `RN_OFFLINE=1 RN_ENABLE_OPENAI=0 ./Start\ Navigator.command` | Select Local on every model node. External routes fail before transmission. Follow [offline](offline.md) for OS isolation and capture |
| Public live | Run `./Start\ Navigator\ with\ OpenAI.command` after setup | Select Live for public permitted material. Check the shared budget and the actual model in each receipt |

### OpenAI setup on the prepared Mac

1. Stop an existing server with Control-C in its Terminal window when switching profiles. The ordinary launcher leaves hosted calls disabled by default.
2. For a new or replacement [project key](https://platform.openai.com/api-keys), double-click [Configure OpenAI.command](../Configure%20OpenAI.command). Paste the key only at the hidden Terminal prompt. Press Return. The setup script checks model-list access without generating text and replaces the saved key only on success. Keep the key out of chat, browser forms, shell history and the repository.
3. Double-click [Start Navigator with OpenAI.command](../Start%20Navigator%20with%20OpenAI.command). This enables hosted routes for public Live work. The launcher refuses an offline session. Using a hosted route consumes part of the approved budget. Opening the browser alone makes no model call.

The saved key is an owner-readable file at `~/.config/research-navigator/openai-key` with mode 0600. It takes precedence over the server's `OPENAI_API_KEY` environment variable. An unsafe saved file blocks access. When no file exists the process may supply that variable. Shell settings take precedence over the repository's ignored .env settings. The application skips credentials in offline mode. Keep any secret outside the checkout.

For HTTP 401, reconfigure the project key. The gateway stops repeated use of a rejected key in that process. For HTTP 403, check project permissions for the requested model. Authentication and model availability are separate checks. Both routes below produced live receipts under the configured account. An earlier specialist choice returned HTTP 403. There is no automatic model substitution.

Preserve `.local/cost.sqlite3` across restarts. Use a single workspace and ledger for all hosted activity. The gateway defaults to US$5. After a documented change in owner authorisation, the operator can set the cumulative limit in the ignored ledger directory using `approved-total-usd` and restart the server. This workspace has a US$30 authorised total. The maximum accepted setting is 30. Existing charges and open reservations both count. A configuration change alone grants no permission for new calls. It cannot account for external use of the account or activity in a copied workspace. Never reset or replace the ledger to retry a request.

| Route | Model | Intended use |
| --- | --- | --- |
| Frontier | [gpt-5.4](https://developers.openai.com/api/docs/models/gpt-5.4) · observed gpt-5.4-2026-03-05 | Public section synthesis and matched baseline |
| Specialist | [gpt-4.1](https://developers.openai.com/api/docs/models/gpt-4.1) · observed gpt-4.1-2025-04-14 | Public matrix, graph, rule proposals and three separately prompted audits |
| Local | qwen2.5:1.5b on 127.0.0.1 port 11439 | Private extraction, local generation and independent local calls |

The three judges use separate instructions and calls on the same selected audit route. They can share model biases. All routes pass through the in-process LiteLLM SDK. Model identifiers, endpoint allowlist and reservations are in [gateway.py](../services/api/research_navigator/models/gateway.py). The standard per-million input/output rates used for the two hosted snapshots are US$2.50/15.00 and US$2.00/8.00. Recheck rates and model access before further paid work. Calls have no provider fallback or automatic retry. An uncertain charge remains reserved.

## Prepare public evidence

Run `uv run python ops/import_papers.py --download` while online to download missing PDFs from the two public URLs in the [manifest](../fixtures/corpus/manifest.json). Alternatively place permitted copies at `.local/papers/wu.pdf` and `.local/papers/hu.pdf`. Verify both with `uv run python ops/import_papers.py`. A digest mismatch stops import and leaves the file unchanged.

In a public project choose **Add a paper** and **Import prepared PDFs**. In the example project this excludes the exercise summaries. Inspect Wu Tables 4 and 9 and Hu PDF p. 13 against the originals. Compare the public Hu DOI using Crossref. Where no DOI is available, Sam can record a reasoned local identity decision tied to the document version. An author or DOI match cannot demonstrate support for a particular claim.

## Prepare the local model

The prepared Mac already has these files. For a new permitted installation, obtain the Darwin runtime from the [Ollama v0.40.23 release](https://github.com/ollama/ollama/releases/tag/v0.40.23) and verify the archive. The tested standalone archive SHA-256 is `db9a87f4340ab65a2231d728f15a44cb63532c6882994dc3bdb16469e53093ed`. Keep the executable and companion libraries together in `.local/ollama`. Use the local environment below only for the Ollama commands.

```sh
mkdir -p .local/ollama-home .local/weights
(
  export HOME="$PWD/.local/ollama-home" OLLAMA_NO_CLOUD=1
  export OLLAMA_MODELS="$PWD/.local/weights" OLLAMA_HOST=127.0.0.1:11439
  export OLLAMA_CONTEXT_LENGTH=8192
  .local/ollama/ollama serve
)
```

In another terminal while connected, use `HOME="$PWD/.local/ollama-home" OLLAMA_HOST=127.0.0.1:11439 .local/ollama/ollama pull qwen2.5:1.5b` only if the weights are missing and download is authorised. The runtime and model downloads on this Mac totalled about 1.18 GB. Check the model manifest against `f2b0a490f661d58f20c4b98e5797ecf55e6e96293a88b71e96e7cc389f658f7e` and the model layer against `183715c435899236895da3869489cc30ac241476b4971a20285b1a462818a5b4`. Stop on changed weights and record the new version before repeating any evaluation. No model weights ship in the source archive.

## Verify services

Opt-in runs write separate records under `.local/assurance-rerun/`. Use the same checkout and ledger for every live call. The hosted commands below incur charges. Only use them with the project owner's approval. D1 and D2 use public exercise summaries for a development check. They never replace the separately reviewed held-out comparison.

```sh
uv run --frozen pytest tests/live/test_preflight.py -q
RN_LIVE_REGISTRY=1 uv run --frozen pytest tests/live/test_registry.py -q
RN_OFFLINE=1 RN_TEST_LOCAL=1 RN_LIVE_LOCAL=1 uv run --frozen pytest tests/live/test_preflight.py tests/live/test_routes.py tests/live/test_auditors.py -q
RN_ENABLE_OPENAI=1 RN_OFFLINE=0 RN_TEST_FRONTIER=1 RN_TEST_SPECIALIST=1 uv run --frozen pytest tests/live/test_preflight.py -q
RN_ENABLE_OPENAI=1 RN_TEST_REASSIGN=1 uv run --frozen pytest tests/live/test_reassignment.py -qs
RN_ENABLE_OPENAI=1 RN_TEST_PUBLIC_RULES=1 uv run --frozen pytest tests/live/test_public_rules.py -qs
RN_ENABLE_OPENAI=1 RN_TEST_PUBLIC_AUDIT=1 RN_TEST_PUBLIC_THEORY=1 uv run --frozen pytest tests/live/test_auditors.py -qs
RN_ENABLE_OPENAI=1 RN_TEST_DEV_PAIRS=1 uv run --frozen pytest tests/live/test_development_pair.py -qs
```

A schema-valid judge response may be incorrect. Inspect the actual rationale, source, verdict and repair. Keep the [six check register](../docs/verification/checks.json) separate from the current project's release decisions.
