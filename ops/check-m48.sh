#!/bin/sh
# M48 / T59. Use installed dependencies only. No live tests or credentials.
set -eu
cd "$(dirname "$0")/.."
export RN_OFFLINE=1 RN_ENABLE_OPENAI=0 UV_OFFLINE=1 PYTHONPATH="$PWD/services/api"
unset OPENAI_API_KEY
python_bin="${PYTHON_BIN:-.venv/bin/python}"
"$python_bin" -m pytest -q tests/seismic/test_m48_contracts.py
"$python_bin" -m pytest -q tests/seismic/test_m48.py tests/seismic/test_catalogue.py \
  tests/seismic/test_guards.py tests/integration/test_workflow.py \
  tests/integration/test_policy.py tests/integration/test_audit_context.py tests/integration/test_signoff.py
