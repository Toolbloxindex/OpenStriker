#!/usr/bin/env bash
# Memory-safe, pure-kernel Lean 4 formalization gate.
#
# Usage:
#   bash gates/lean4/check_lean_project.sh <project_dir> [Audit.lean]
#
# Enforces:
# 1. Comment- and string-aware static source ban on `sorry`, `admit`,
#    `native_decide`, `decide +native`, `bv_decide`, `axiom`, `unsafe`, and
#    `implemented_by` across all .lean files outside `.lake/`.
# 2. Serialized `lake build`. Lake has no `-j` flag, so concurrency is limited
#    through LEAN_NUM_THREADS (override with LEAN_BUILD_JOBS, default 1). This
#    keeps parallel Mathlib elaboration from exhausting RAM on 16-32 GiB hosts.
# 3. Optional `lake env lean <Audit.lean>`: every `#print axioms` report must
#    stay within [propext, Classical.choice, Quot.sound].

set -euo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  echo "Usage: check_lean_project.sh <project_dir> [Audit.lean]"
  echo "  Audit.lean is resolved relative to <project_dir>."
  echo "  LEAN_BUILD_JOBS=N raises build concurrency (default 1)."
  exit 0
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="${1:?Usage: check_lean_project.sh <project_dir> [Audit.lean]}"
AUDIT_FILE="${2:-}"
export LEAN_NUM_THREADS="${LEAN_BUILD_JOBS:-1}"

command -v lake >/dev/null || { echo "[ERROR] lake not found on PATH (install elan: https://github.com/leanprover/elan)" >&2; exit 2; }
cd "$PROJECT_DIR"

echo "=== 1. Comment-aware static ban check (excluding .lake) ==="
python3 "${SCRIPT_DIR}/scan_lean_bans.py" .

echo "=== 2. Memory-bounded build (LEAN_NUM_THREADS=${LEAN_NUM_THREADS} lake build) ==="
lake build
echo "[PASS] lake build succeeded."

if [ -n "$AUDIT_FILE" ]; then
  echo "=== 3. Axiom audit (${AUDIT_FILE}) ==="
  if ! OUT="$(lake env lean "$AUDIT_FILE" 2>&1)"; then
    echo "$OUT"
    echo "[FAIL] ${AUDIT_FILE} did not compile." >&2
    exit 1
  fi
  echo "$OUT"
  printf '%s\n' "$OUT" | python3 "${SCRIPT_DIR}/check_axioms.py"
else
  echo "[NOTE] No Audit.lean given: the kernel axiom audit was not run."
fi
