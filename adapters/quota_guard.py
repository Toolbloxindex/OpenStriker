#!/usr/bin/env python3
"""Generic quota-floor admission guard for supervisor.py (`admit` hook).

Reads a JSON status file containing remaining quota percentage (e.g.
{"remaining_pct": 42.0}) and returns an exit code understood by supervisor.py:
  0  -> Proceed with the next round (remaining >= soft_pct).
  75 -> Defer / wait and recheck later (min_pct <= remaining < soft_pct).
  1  -> Hard stop (remaining < min_pct, or the status is missing, unreadable, or not a number).

With --max-active N and --process-pattern REGEX it also exits 75 while N or more
matching processes are already running.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path


def lookup_dotted(obj: dict, dotted_key: str):
    cur = obj
    for part in dotted_key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            raise KeyError(f"Missing key {dotted_key!r}")
        cur = cur[part]
    return cur


def count_processes(pattern: str) -> int:
    """Count processes whose command line matches pattern, excluding this guard."""
    out = subprocess.run(["pgrep", "-f", "--", pattern], capture_output=True, text=True, timeout=10)
    if out.returncode not in (0, 1):
        raise RuntimeError(f"pgrep failed: {out.stderr.strip()}")
    ours = {os.getpid(), os.getppid()}
    return sum(1 for pid in out.stdout.split() if int(pid) not in ours)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--status-file", required=True, type=Path, help="JSON file reporting provider quota")
    ap.add_argument("--key", default="remaining_pct", help="Dot-separated numeric percentage key")
    ap.add_argument("--min-pct", type=float, required=True, help="Hard floor percentage (exit 1 below this)")
    ap.add_argument("--soft-pct", type=float, default=None, help="Soft wait threshold (exit 75 between min and soft)")
    ap.add_argument("--max-active", type=int, default=0, help="Defer (exit 75) while this many matching processes run; needs --process-pattern")
    ap.add_argument("--process-pattern", default="", help="Optional pgrep -f pattern paired with --max-active")
    args = ap.parse_args(argv)

    soft = args.soft_pct if args.soft_pct is not None else args.min_pct
    if soft < args.min_pct:
        raise SystemExit("--soft-pct must be >= --min-pct")
    if (args.max_active > 0) != bool(args.process_pattern):
        raise SystemExit("--max-active and --process-pattern must be used together")

    if not args.status_file.is_file():
        print(f"Quota status file not found: {args.status_file}", file=sys.stderr)
        return 1

    try:
        data = json.loads(args.status_file.read_text(encoding="utf-8"))
        pct = float(lookup_dotted(data, args.key))
        if not math.isfinite(pct):  # NaN compares false with everything and would slip past the floor
            raise ValueError(f"{args.key} is not a finite number")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Invalid quota status: {exc}", file=sys.stderr)
        return 1

    if pct < args.min_pct:
        print(f"HARD FLOOR BLOCK: {pct:.1f}% < {args.min_pct:.1f}%", file=sys.stderr)
        return 1
    if pct < soft:
        print(f"SOFT WAIT: {pct:.1f}% < {soft:.1f}% (floor {args.min_pct:.1f}%)", file=sys.stderr)
        return 75

    if args.max_active > 0:
        active = count_processes(args.process_pattern)
        if active >= args.max_active:
            print(f"SOFT WAIT: {active} matching process(es) running (limit {args.max_active})", file=sys.stderr)
            return 75

    print(f"ADMITTED: {pct:.1f}% >= {soft:.1f}%", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
