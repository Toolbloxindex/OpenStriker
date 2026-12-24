#!/usr/bin/env python3
"""Comment- and string-aware Lean 4 forbidden-token scanner.

Plain `grep -E '\\b(sorry|native_decide)\\b'` produces false positives whenever
a Lean 4 docstring or block comment states "zero sorry" or "zero native_decide".
This scanner strips nested `/- ... -/` block comments, `-- ...` line comments,
and double-quoted string literals while preserving exact 1-based line numbers.

Usage:
    python3 gates/lean4/scan_lean_bans.py <file_or_dir> [--json]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

TOKEN_RE = re.compile(r"\b(sorry|admit|native_decide|unsafe)\b|implemented_by")
AXIOM_RE = re.compile(r"^\s*(?:private\s+|protected\s+)?axiom\b")


def strip_lean_comments_and_strings(source: str) -> str:
    """Return Lean 4 source with comments and string literals replaced by spaces.

    Newlines are preserved so line numbers match the original file exactly.
    Handles arbitrarily nested `/- ... -/` block comments, `--` line comments,
    and escaped double-quoted string literals.
    """
    out: List[str] = []
    n = len(source)
    i = 0
    block_depth = 0
    in_line_comment = False
    in_string = False

    while i < n:
        ch = source[i]
        nxt = source[i + 1] if i + 1 < n else ""

        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
                out.append("\n")
            else:
                out.append(" ")
            i += 1
            continue

        if block_depth > 0:
            if ch == "/" and nxt == "-":
                block_depth += 1
                out.append("  ")
                i += 2
            elif ch == "-" and nxt == "/":
                block_depth -= 1
                out.append("  ")
                i += 2
            elif ch == "\n":
                out.append("\n")
                i += 1
            else:
                out.append(" ")
                i += 1
            continue

        if in_string:
            if ch == "\\" and i + 1 < n:
                out.append(" " if nxt != "\n" else " \n")
                i += 2
            elif ch == '"':
                in_string = False
                out.append(" ")
                i += 1
            elif ch == "\n":
                out.append("\n")
                i += 1
            else:
                out.append(" ")
                i += 1
            continue

        # Normal code state
        if ch == "/" and nxt == "-":
            block_depth = 1
            out.append("  ")
            i += 2
        elif ch == "-" and nxt == "-":
            in_line_comment = True
            out.append("  ")
            i += 2
        elif ch == '"':
            in_string = True
            out.append(" ")
            i += 1
        else:
            out.append(ch)
            i += 1

    return "".join(out)


def scan_lean_text(source: str, rel_path: str = "<memory>") -> List[Dict[str, object]]:
    """Scan a Lean 4 source string and return all real code violations."""
    cleaned = strip_lean_comments_and_strings(source)
    orig_lines = source.splitlines()
    hits: List[Dict[str, object]] = []

    for lineno, line in enumerate(cleaned.splitlines(), start=1):
        matched_tokens: List[str] = []
        for match in TOKEN_RE.finditer(line):
            matched_tokens.append(match.group(0))
        if AXIOM_RE.search(line):
            matched_tokens.append("axiom")
        for token in matched_tokens:
            hits.append(
                {
                    "file": rel_path,
                    "line": lineno,
                    "token": token,
                    "text": orig_lines[lineno - 1].strip() if lineno <= len(orig_lines) else "",
                }
            )
    return hits


def iter_lean_files(target: Path) -> List[Path]:
    """Return sorted `.lean` files under target, skipping `.lake/` build caches."""
    if target.is_file():
        return [target]
    files: List[Path] = []
    for path in sorted(target.rglob("*.lean")):
        if ".lake" in path.parts or ".git" in path.parts:
            continue
        if path.is_file():
            files.append(path)
    return files


def scan_path(target: Path) -> Tuple[int, List[Dict[str, object]]]:
    """Scan a Lean file or project tree and return (files_scanned, hits)."""
    files = iter_lean_files(target)
    base = target.parent if target.is_file() else target
    all_hits: List[Dict[str, object]] = []
    for path in files:
        rel = path.relative_to(base).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        all_hits.extend(scan_lean_text(text, rel_path=rel))
    return len(files), all_hits


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Comment- and string-aware Lean 4 ban scanner (sorry, admit, native_decide, axiom, unsafe, implemented_by)."
    )
    parser.add_argument("target", type=Path, help="Lean 4 file or project directory")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"[ERROR] Path does not exist: {args.target}", file=sys.stderr)
        return 2

    files_scanned, hits = scan_path(args.target)
    if args.json:
        print(
            json.dumps(
                {
                    "target": str(args.target),
                    "files_scanned": files_scanned,
                    "violation_count": len(hits),
                    "violations": hits,
                },
                indent=2,
            )
        )
    else:
        for h in hits:
            print(f"{h['file']}:{h['line']}: [{h['token']}] {h['text']}")
        if hits:
            print(
                f"[FAIL] {len(hits)} forbidden Lean 4 escape hatch(es) across {files_scanned} file(s).",
                file=sys.stderr,
            )
        else:
            print(
                f"[PASS] Zero sorry / admit / native_decide / custom axiom / unsafe / implemented_by across {files_scanned} file(s)."
            )
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
