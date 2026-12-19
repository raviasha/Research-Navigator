#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
    echo 'Prepare the environment using ops/setup.md first.'
    exit 1
fi
umask 077
export PYTHONPATH="$PWD/services/api"
exec .venv/bin/python -m research_navigator.models.access
