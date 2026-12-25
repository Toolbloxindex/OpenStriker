#!/usr/bin/env bash
# Example stdin/stdout adapter wrapping OpenAI Codex CLI for harness.py.
#
# Set CODEX_MODEL and CODEX_REASONING to choose a model. Needs no hardcoded keys
# (uses your logged-in Codex CLI session or OPENAI_API_KEY in the environment).
# Defaults TMPDIR to /var/tmp so heavy solver scratch stays off RAM-backed /tmp.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export TMPDIR="${TMPDIR:-/var/tmp}"
MODEL="${CODEX_MODEL:-gpt-5-codex}"
REASONING="${CODEX_REASONING:-high}"

PROMPT="$(cat)"
OUT_FILE="$(mktemp "${TMPDIR}/codex-last-XXXXXX")"
trap 'rm -f "$OUT_FILE"' EXIT

# Stream progress logs to stderr; capture only the final message in OUT_FILE.
codex exec \
  --model "$MODEL" \
  -c "model_reasoning_effort=\"${REASONING}\"" \
  --output-last-message "$OUT_FILE" \
  "$PROMPT" 1>&2

# Extract the final JSON object expected by harness.py
python3 "$HERE/extract_report.py" "$OUT_FILE"
