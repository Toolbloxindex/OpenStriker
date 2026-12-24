#!/usr/bin/env bash
# Example stdin/stdout adapter wrapping Anthropic Claude CLI for harness.py.
#
# Uses your logged-in `claude` CLI session (never hardcode API keys).
# Forces TMPDIR=/var/tmp so temporary artifacts stay off RAM-backed /tmp.

set -euo pipefail

export TMPDIR="${TMPDIR:-/var/tmp}"
MODEL="${CLAUDE_MODEL:-opus}"

PROMPT="$(cat)"
OUT_FILE="$(mktemp "${TMPDIR}/claude-last-XXXXXX.txt")"
trap 'rm -f "$OUT_FILE"' EXIT

claude --print --model "$MODEL" "$PROMPT" > "$OUT_FILE"

python3 - "$OUT_FILE" <<'PY'
import json, re, sys
raw = open(sys.argv[1], encoding="utf-8").read().strip()
m = re.search(r"\{.*\}\s*$", raw, re.S)
if not m:
    raise SystemExit("Adapter could not find trailing JSON object in Claude output")
obj = json.loads(m.group(0))
print(json.dumps({"status": obj["status"], "handoff": obj["handoff"]}, ensure_ascii=False))
PY
