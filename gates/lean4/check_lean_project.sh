#!/usr/bin/env bash
# Memory-safe, pure-kernel Lean 4 formalization gate.
#
# Usage:
#   bash gates/lean4/check_lean_project.sh <project_dir> [Audit.lean]
#
# Enforces:
# 1. Static source ban on `sorry`, `admit`, `native_decide`, `axiom `, `unsafe`,
#    and `@[implemented_by` across all .lean files outside `.lake/`.
# 2. OOM-safe `lake build -j 1` (prevents multi-core Mathlib elaboration from
#    exhausting RAM on 16-32 GiB Linux / WSL hosts).
# 3. Optional `lake env lean <Audit.lean>` check verifying zero `sorryAx` and
#    zero `Lean.ofReduceBool` / non-standard axioms.

set -euo pipefail

PROJECT_DIR="${1:?Usage: check_lean_project.sh <project_dir> [Audit.lean]}"
AUDIT_FILE="${2:-}"
JOBS="${LEAN_BUILD_JOBS:-1}"

cd "$PROJECT_DIR"

echo "=== 1. Static ban check (excluding .lake) ==="
BANNED_RE='\b(sorry|admit|native_decide|unsafe)\b|^\s*axiom\b|implemented_by'
if grep -rnE --include='*.lean' --exclude-dir='.lake' "$BANNED_RE" .; then
  echo "[FAIL] Forbidden Lean 4 escape hatch found above." >&2
  exit 1
fi
echo "[PASS] Zero sorry / admit / native_decide / custom axiom / unsafe / implemented_by."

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
