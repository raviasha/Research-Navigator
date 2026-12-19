#!/bin/bash
# Explicit opt-in for public Live operations on this Mac.
set -eu
cd "$(dirname "$0")"
if [[ "${RN_OFFLINE:-0}" = 1 ]]; then
  echo 'Offline mode is active. Use Start Navigator.command for local work.'
  exit 1
fi
echo 'Public Live operations can use the shared OpenAI budget. Private routes stay local.'
echo 'A running server keeps its existing profile. Stop it first to switch profiles.'
export RN_ENABLE_OPENAI=1
exec "./Start Navigator.command"
