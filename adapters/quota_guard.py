#!/usr/bin/env python3
"""Generic quota-floor admission guard for supervisor.py (`admit` hook).

Reads a JSON status file containing remaining quota percentage (e.g.
{"remaining_pct": 42.0}) and returns an exit code understood by supervisor.py:
  0  -> Proceed with the next round (remaining >= soft_pct).
  75 -> Defer / wait and recheck later (min_pct <= remaining < soft_pct).
  1  -> Hard stop (remaining < min_pct or unreadable status file).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def lookup_dotted(obj: dict, dotted_key: str):
    cur = obj
    for part in dotted_key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            raise KeyError(f"Missing key {dotted_key!r}")
        cur = cur[part]
    return cur


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--status-file", required=True, type=Path, help="JSON file reporting provider quota")
    ap.add_argument("--key", default="remaining_pct", help="Dot-separated numeric percentage key")
    ap.add_argument("--min-pct", type=float, required=True, help="Hard floor percentage (exit 1 below this)")
    ap.add_argument("--soft-pct", type=float, default=None, help="Soft wait threshold (exit 75 between min and soft)")
    ap.add_argument("--max-active", type=int, default=0, help="Optional max concurrent process count check")
    ap.add_argument("--process-pattern", default="", help="Optional pgrep -f pattern paired with --max-active")
    args = ap.parse_args(argv)

    soft = args.soft_pct if args.soft_pct is not None else args.min_pct
    if soft < args.min_pct:
        raise SystemExit("--soft-pct must be >= --min-pct")

    if not args.status_file.is_file():
        print(f"Quota status file not found: {args.status_file}", file=sys.stderr)
        return 1

    try:
        data = json.loads(args.status_file.read_text(encoding="utf-8"))
        pct = float(lookup_dotted(data, args.key))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Invalid quota status: {exc}", file=sys.stderr)
        return 1

    if pct < args.min_pct:
        print(f"HARD FLOOR BLOCK: {pct:.1f}% < {args.min_pct:.1f}%", file=sys.stderr)
        return 1
    if pct < soft:
        print(f"SOFT WAIT: {pct:.1f}% < {soft:.1f}% (floor {args.min_pct:.1f}%)", file=sys.stderr)
        return 75

    print(f"ADMITTED: {pct:.1f}% >= {soft:.1f}%", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
