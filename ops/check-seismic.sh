#!/bin/sh
# T23–T26. Installed, locked tools only. No paid or real project operations.
set -eu
cd "$(dirname "$0")/.."
export RN_OFFLINE=1 RN_ENABLE_OPENAI=0 UV_OFFLINE=1
.venv/bin/python -m pytest -q --runxfail tests/seismic tests/integration/test_audit_context.py
node_modules/.bin/vitest run --dir apps/web/src
node_modules/.bin/tsc --noEmit
node_modules/.bin/vite build apps/web
node_modules/.bin/playwright test tests/e2e/canvas.spec.ts tests/e2e/evidence.spec.ts
