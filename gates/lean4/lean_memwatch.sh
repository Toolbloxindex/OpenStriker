#!/usr/bin/env bash
# Lightweight Lean 4 / Lake RSS memory watchdog.
# Prevents a runaway Lean elaboration spike from triggering the Linux/WSL2 OOM killer.
# Safe by default: pass --execute to actually send SIGTERM/SIGKILL (default is dry-run).
#
# Usage:
#   bash gates/lean4/lean_memwatch.sh [--limit-gb 14] [--pattern "/bin/lean "] [--execute]

set -euo pipefail

LIMIT_GB="${LIMIT_GB:-14}"
PATTERN="${PATTERN:-/bin/lean }"
EXECUTE=0

while [ "$#" -gt 0 ]; do
  case "$1" in
    --limit-gb) LIMIT_GB="$2"; shift 2 ;;
    --pattern)  PATTERN="$2"; shift 2 ;;
    --execute)  EXECUTE=1; shift ;;
    --dry-run)  EXECUTE=0; shift ;;
    -h|--help)
      echo "Usage: $0 [--limit-gb 14] [--pattern '/bin/lean '] [--execute | --dry-run]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
done

LIMIT_KB=$(( LIMIT_GB * 1048576 ))
PIDS=$(pgrep -f "$PATTERN" 2>/dev/null || true)

if [ -z "$PIDS" ]; then
  echo "lean_memwatch: no matching processes (limit=${LIMIT_GB}GB, mode=$([ "$EXECUTE" -eq 1 ] && echo execute || echo dry-run))"
  exit 0
fi

for pid in $PIDS; do
  [ -r "/proc/$pid/status" ] || continue
  rss_kb=$(awk '/^VmRSS:/{print $2}' "/proc/$pid/status" 2>/dev/null || true)
  [ -n "$rss_kb" ] || continue
  if [ "$rss_kb" -gt "$LIMIT_KB" ]; then
    rss_gb=$(( rss_kb / 1048576 ))
    cmd=$(ps -o args= -p "$pid" 2>/dev/null | cut -c1-160 || echo "unknown")
    if [ "$EXECUTE" -eq 1 ]; then
      echo "lean_memwatch: KILL pid=$pid rss=${rss_gb}GB > ${LIMIT_GB}GB: $cmd"
      kill -TERM "$pid" 2>/dev/null || true
      sleep 3
      kill -0 "$pid" 2>/dev/null && kill -KILL "$pid" 2>/dev/null || true
    else
      echo "lean_memwatch: [DRY-RUN] would kill pid=$pid rss=${rss_gb}GB > ${LIMIT_GB}GB: $cmd"
    fi
  fi
done
