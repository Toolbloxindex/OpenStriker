#!/usr/bin/env bash
# Memory-safe, pure-kernel Lean 4 formalization gate.
#
# Usage:
#   bash gates/lean4/check_lean_project.sh <project_dir> [Audit.lean]
#
# Enforces:
# 1. Comment- and string-aware static source ban on `sorry`, `admit`,
#    `native_decide`, `axiom `, `unsafe`, and `implemented_by` across all
#    .lean files outside `.lake/` (via scan_lean_bans.py, avoiding false
#    positives on docstrings that say "zero sorry" or "zero native_decide").
# 2. OOM-safe `lake build -j 1` (prevents multi-core Mathlib elaboration from
#    exhausting RAM on 16-32 GiB Linux / WSL hosts).
# 3. Optional `lake env lean <Audit.lean>` check verifying zero `sorryAx` and
#    zero `Lean.ofReduceBool` / non-standard axioms.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="${1:?Usage: check_lean_project.sh <project_dir> [Audit.lean]}"
AUDIT_FILE="${2:-}"
JOBS="${LEAN_BUILD_JOBS:-1}"

cd "$PROJECT_DIR"

echo "=== 1. Comment-aware static ban check (excluding .lake) ==="
python3 "${SCRIPT_DIR}/scan_lean_bans.py" .

echo "=== 2. OOM-safe build (lake build -j ${JOBS}) ==="
lake build -j "$JOBS"
echo "[PASS] lake build succeeded."

if [ -n "$AUDIT_FILE" ]; then
  echo "=== 3. Axiom audit (${AUDIT_FILE}) ==="
  OUT="$(lake env lean "$AUDIT_FILE" 2>&1)"
  echo "$OUT"
  if echo "$OUT" | grep -qE 'sorryAx|ofReduceBool|trustCompiler'; then
    echo "[FAIL] Non-standard or unsound axiom detected in ${AUDIT_FILE}." >&2
    exit 1
  fi
  echo "[PASS] Pure-kernel axiom audit passed."
fi
