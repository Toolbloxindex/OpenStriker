#!/usr/bin/env bash
# Example stdin/stdout adapter wrapping Google Gemini CLI for harness.py.
#
# Set GEMINI_MODEL to choose a model (uses your CLI login or environment auth,
# never hardcode API keys). Defaults TMPDIR to /var/tmp for RAM safety.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export TMPDIR="${TMPDIR:-/var/tmp}"
MODEL="${GEMINI_MODEL:-gemini-2.5-pro}"

PROMPT="$(cat)"
OUT_FILE="$(mktemp "${TMPDIR}/gemini-last-XXXXXX")"
trap 'rm -f "$OUT_FILE"' EXIT

gemini --model "$MODEL" --prompt "$PROMPT" > "$OUT_FILE"

python3 "$HERE/extract_report.py" "$OUT_FILE"
