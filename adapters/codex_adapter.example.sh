#!/usr/bin/env bash
# Example stdin/stdout adapter wrapping OpenAI Codex CLI for harness.py.
#
# Customize MODEL and CODEX_BIN for your environment. Requires no hardcoded keys
# (uses your logged-in Codex CLI session or OPENAI_API_KEY in the environment).
# Forces TMPDIR=/var/tmp so heavy solver scratch stays off RAM-backed /tmp.

set -euo pipefail

export TMPDIR="${TMPDIR:-/var/tmp}"
MODEL="${CODEX_MODEL:-gpt-5-codex}"
REASONING="${CODEX_REASONING:-high}"

PROMPT="$(cat)"
OUT_FILE="$(mktemp "${TMPDIR}/codex-last-XXXXXX.txt")"
trap 'rm -f "$OUT_FILE"' EXIT

# Stream progress logs to stderr; capture only the final message in OUT_FILE.
codex exec \
  --model "$MODEL" \
  -c "model_reasoning_effort=\"${REASONING}\"" \
  --output-last-message "$OUT_FILE" \
  "$PROMPT" 1>&2

# Extract the final JSON object expected by harness.py
python3 - "$OUT_FILE" <<'PY'
import json, re, sys
raw = open(sys.argv[1], encoding="utf-8").read().strip()
m = re.search(r"\{.*\}\s*$", raw, re.S)
if not m:
    raise SystemExit("Adapter could not find trailing JSON object in model output")
obj = json.loads(m.group(0))
print(json.dumps({"status": obj["status"], "handoff": obj["handoff"]}, ensure_ascii=False))
PY
