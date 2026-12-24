#!/usr/bin/env bash
# Example stdin/stdout adapter wrapping Google Gemini CLI for harness.py.
#
# Replace GEMINI_CMD with your local Gemini CLI invocation (uses environment auth,
# never hardcode API keys). Forces TMPDIR=/var/tmp for RAM safety.

set -euo pipefail

export TMPDIR="${TMPDIR:-/var/tmp}"
MODEL="${GEMINI_MODEL:-gemini-2.5-pro}"

PROMPT="$(cat)"
OUT_FILE="$(mktemp "${TMPDIR}/gemini-last-XXXXXX.txt")"
trap 'rm -f "$OUT_FILE"' EXIT

gemini --model "$MODEL" --prompt "$PROMPT" > "$OUT_FILE"

python3 - "$OUT_FILE" <<'PY'
import json, re, sys
raw = open(sys.argv[1], encoding="utf-8").read().strip()
m = re.search(r"\{.*\}\s*$", raw, re.S)
if not m:
    raise SystemExit("Adapter could not find trailing JSON object in Gemini output")
obj = json.loads(m.group(0))
print(json.dumps({"status": obj["status"], "handoff": obj["handoff"]}, ensure_ascii=False))
PY
