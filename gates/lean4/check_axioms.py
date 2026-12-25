#!/usr/bin/env python3
"""Allowlist check for Lean 4 `#print axioms` output.

Reads the output of `lake env lean Audit.lean` (stdin or a file) and fails if any
audited declaration depends on an axiom outside Lean's three standard ones:
  propext, Classical.choice, Quot.sound

An allowlist catches custom axioms, `sorryAx`, and every compiler-trust axiom
without having to know their names in advance. Output containing no
`#print axioms` report at all also fails, so an empty audit cannot pass.

Usage:
    lake env lean MyProject/Audit.lean | python3 gates/lean4/check_axioms.py
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List

STANDARD_AXIOMS = frozenset({"propext", "Classical.choice", "Quot.sound"})
# Lean wraps long axiom lists over several lines, so the bracket body may contain newlines.
DEPENDS_RE = re.compile(r"'([^\n]+)' depends on axioms:\s*\[([^\]]*)\]")
NO_AXIOMS_RE = re.compile(r"'([^\n]+)' does not depend on any axioms")


def parse_axiom_report(text: str) -> Dict[str, List[str]]:
    """Map each audited declaration to the axioms it depends on."""
    report: Dict[str, List[str]] = {m.group(1): [] for m in NO_AXIOMS_RE.finditer(text)}
    for match in DEPENDS_RE.finditer(text):
        report[match.group(1)] = [a.strip() for a in match.group(2).split(",") if a.strip()]
    return report


def check_axioms(text: str) -> List[str]:
    """Return a list of violations (empty means the audit passes)."""
    report = parse_axiom_report(text)
    if not report:
        return ["no `#print axioms` report found; the audit file checked nothing"]
    errors: List[str] = []
    for decl, axioms in sorted(report.items()):
        extra = sorted(set(axioms) - STANDARD_AXIOMS)
        if extra:
            errors.append(f"{decl} depends on non-standard axiom(s): {', '.join(extra)}")
    return errors


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fail if `#print axioms` output lists any non-standard Lean 4 axiom.")
    parser.add_argument("report", nargs="?", type=Path, help="Saved Lean output (default: stdin)")
    args = parser.parse_args(argv)
    text = args.report.read_text(encoding="utf-8") if args.report else sys.stdin.read()
    errors = check_axioms(text)
    for err in errors:
        print(f"[FAIL] {err}", file=sys.stderr)
    if errors:
        return 1
    print(f"[PASS] {len(parse_axiom_report(text))} audited declaration(s) use standard axioms only.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
