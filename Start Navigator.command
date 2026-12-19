#!/bin/bash
# Run the prepared local workspace without installing anything.
set -eu
cd "$(dirname "$0")"
export PATH="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
mkdir -p .local
if [[ ! -f apps/web/dist/index.html || ! -x .venv/bin/python ]]; then
  printf '%s\n' 'Build the app first using ops/setup.md.'
  exit 1
fi
if curl -fsS --max-time 2 http://127.0.0.1:8765/api/health 2>/dev/null | grep -q '"status":"ready"'; then
  printf '%s\n' 'Already running at http://127.0.0.1:8765'
  if [[ "$(uname)" = Darwin ]]; then open "http://127.0.0.1:8765/#start"; fi
  exit 0
fi
if [[ -x .local/ollama/ollama && -d .local/weights ]] && ! curl -fsS --max-time 2 http://127.0.0.1:11439/api/tags >/dev/null 2>&1; then
  mkdir -p .local/ollama-home
  HOME="$PWD/.local/ollama-home" OLLAMA_NO_CLOUD=1 OLLAMA_MODELS="$PWD/.local/weights" \
    OLLAMA_CONTEXT_LENGTH=8192 OLLAMA_HOST=127.0.0.1:11439 \
    .local/ollama/ollama serve >>.local/ollama-log 2>&1 &
  local_model=$!
  trap 'kill "$local_model" 2>/dev/null || true' EXIT
fi
export RN_HOME="$PWD/.local" RN_ENABLE_OPENAI="${RN_ENABLE_OPENAI:-0}"
export NO_PROXY=127.0.0.1,localhost,::1
if [[ "${RN_OPEN_BROWSER:-1}" = 1 && "$(uname)" = Darwin ]]; then
  (for i in {1..30}; do
     if curl -fsS http://127.0.0.1:8765/api/health >/dev/null 2>&1; then
       open "http://127.0.0.1:8765/#start"
       break
     fi
     sleep 1
  done) &
fi
printf '%s\n' 'Research Navigator · http://127.0.0.1:8765 · Control-C to stop'
.venv/bin/python -m uvicorn research_navigator.main:app --app-dir services/api --host 127.0.0.1 --port 8765
