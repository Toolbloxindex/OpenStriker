#!/usr/bin/env bash
# Example stdin/stdout adapter wrapping Anthropic Claude CLI for harness.py.
#
# Uses your logged-in `claude` CLI session (never hardcode API keys).
# Defaults TMPDIR to /var/tmp so temporary artifacts stay off RAM-backed /tmp.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export TMPDIR="${TMPDIR:-/var/tmp}"
MODEL="${CLAUDE_MODEL:-opus}"

PROMPT="$(cat)"
OUT_FILE="$(mktemp "${TMPDIR}/claude-last-XXXXXX")"
trap 'rm -f "$OUT_FILE"' EXIT

claude --print --model "$MODEL" "$PROMPT" > "$OUT_FILE"

python3 "$HERE/extract_report.py" "$OUT_FILE"
