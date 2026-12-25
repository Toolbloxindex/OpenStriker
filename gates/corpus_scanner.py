#!/usr/bin/env python3
"""Reproducible corpus forensic scanner for autonomous research archives.

Walks a research root directory (where each subdirectory is a problem or paper)
and computes verified, deterministic counts:
  - Lean 4 projects, .lean files, total & non-blank LOC, declarations,
    toolchain versions, and comment-aware ban audit (sorry/native_decide/etc.)
  - Python and C/C++ file counts and LOC
  - STATEMENT_CHECK.md alignment cards
  - LaTeX .tex files, compiled PDFs, total PDF pages (when `pdfinfo` is present)

LOC means physical lines: blank lines, comments, and embedded certificate data are
all counted. Every .py and C/C++ file counts, whatever its role.

Usage:
    python3 gates/corpus_scanner.py <research_dir> [--top 15] [--json]
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR / "lean4"))
from scan_lean_bans import scan_lean_text  # noqa: E402

DECL_RE = re.compile(
    r"^\s*(?:private\s+|protected\s+|noncomputable\s+|nonrec\s+)*"
    r"(?:theorem|lemma|def|structure|inductive|instance|class|abbrev)\s+",
    re.MULTILINE,
)
SKIP_DIRS = {".lake", ".git", "__pycache__", "node_modules", ".venv", "venv"}


def _is_skipped(path: Path, root: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.relative_to(root).parts)


def _pdf_pages(pdf_path: Path, has_pdfinfo: bool) -> int:
    if not has_pdfinfo:
        return 0
    try:
        out = subprocess.check_output(
            ["pdfinfo", str(pdf_path)],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=10,
        )
        match = re.search(r"^Pages:\s+(\d+)", out, re.MULTILINE)
        return int(match.group(1)) if match else 0
    except Exception:
        return 0


def scan_corpus(root: Path, top_n: int = 15) -> Dict[str, Any]:
    """Scan a research corpus directory and return structured metrics."""
    has_pdfinfo = shutil.which("pdfinfo") is not None

    subdirs = [d for d in sorted(root.iterdir()) if d.is_dir() and not d.name.startswith(".")]
    lean_projects: List[Dict[str, Any]] = []
    toolchains: collections.Counter[str] = collections.Counter()

    lean_files_total = 0
    lean_loc_total = 0
    lean_nonblank_total = 0
    lean_decls_total = 0
    lean_violations: List[Dict[str, Any]] = []

    py_files = 0
    py_loc = 0
    c_files = 0
    c_loc = 0
    tex_files = 0
    pdf_files = 0
    pdf_pages = 0
    pdf_bytes = 0
    statement_checks = 0

    for d in subdirs:
        dir_lean_files = 0
        dir_lean_loc = 0
        dir_lean_decls = 0

        for tc in d.rglob("lean-toolchain"):
            if _is_skipped(tc, root):
                continue
            toolchains[tc.read_text(encoding="utf-8", errors="replace").strip()] += 1

        for path in d.rglob("*"):
            if _is_skipped(path, root) or not path.is_file():
                continue
            name = path.name
            suf = path.suffix.lower()

            if name == "STATEMENT_CHECK.md":
                statement_checks += 1

            if suf == ".lean":
                text = path.read_text(encoding="utf-8", errors="replace")
                lines = text.splitlines()
                dir_lean_files += 1
                dir_lean_loc += len(lines)
                lean_nonblank_total += sum(1 for ln in lines if ln.strip())
                decls = len(DECL_RE.findall(text))
                dir_lean_decls += decls
                rel = path.relative_to(root).as_posix()
                lean_violations.extend(scan_lean_text(text, rel_path=rel))
            elif suf == ".py":
                py_files += 1
                py_loc += len(path.read_text(encoding="utf-8", errors="replace").splitlines())
            elif suf in {".c", ".cc", ".cpp", ".cxx", ".h", ".hpp"}:
                c_files += 1
                c_loc += len(path.read_text(encoding="utf-8", errors="replace").splitlines())
            elif suf == ".tex":
                tex_files += 1
            elif suf == ".pdf":
                pdf_files += 1
                pdf_bytes += path.stat().st_size
                pdf_pages += _pdf_pages(path, has_pdfinfo)

        if dir_lean_files > 0:
            lean_files_total += dir_lean_files
            lean_loc_total += dir_lean_loc
            lean_decls_total += dir_lean_decls
            lean_projects.append(
                {
                    "slug": d.name,
                    "lean_loc": dir_lean_loc,
                    "lean_files": dir_lean_files,
                    "declarations": dir_lean_decls,
                }
            )

    lean_projects.sort(key=lambda r: r["lean_loc"], reverse=True)
    return {
        "root": str(root),
        "research_directories": len(subdirs),
        "statement_check_cards": statement_checks,
        "verification_code_loc_total": lean_loc_total + py_loc + c_loc,
        "lean4": {
            "projects_with_lean": len(lean_projects),
            "files": lean_files_total,
            "loc": lean_loc_total,
            "nonblank_loc": lean_nonblank_total,
            "declarations": lean_decls_total,
            "ban_violations": len(lean_violations),
            "toolchains": dict(toolchains.most_common()),
            "top_projects": lean_projects[:top_n],
        },
        "python": {"files": py_files, "loc": py_loc},
        "c_cpp": {"files": c_files, "loc": c_loc},
        "manuscripts": {
            "tex_files": tex_files,
            "pdf_files": pdf_files,
            "pdf_pages": pdf_pages,
            "pdf_bytes": pdf_bytes,
            "pdfinfo_available": has_pdfinfo,
        },
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan a research corpus for verified Lean 4, verifier, and PDF telemetry.")
    parser.add_argument("research_dir", type=Path, help="Directory containing per-paper subdirectories")
    parser.add_argument("--top", type=int, default=15, help="Number of largest Lean 4 projects to display")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    if not args.research_dir.is_dir():
        print(f"[ERROR] Not a directory: {args.research_dir}", file=sys.stderr)
        return 2

    report = scan_corpus(args.research_dir, top_n=args.top)
    if args.json:
        print(json.dumps(report, indent=2))
        return 0

    l4 = report["lean4"]
    ms = report["manuscripts"]
    print(f"Corpus: {report['root']}")
    print(f"  Research directories:      {report['research_directories']:,}")
    print(f"  Total verification LOC:    {report['verification_code_loc_total']:,}")
    print(f"  Lean 4 projects / files:   {l4['projects_with_lean']:,} / {l4['files']:,}")
    print(f"  Lean 4 LOC (non-blank):    {l4['loc']:,} ({l4['nonblank_loc']:,})")
    print(f"  Lean 4 declarations:       {l4['declarations']:,}")
    print(f"  Lean 4 ban violations:     {l4['ban_violations']:,}")
    print(f"  STATEMENT_CHECK.md cards:  {report['statement_check_cards']:,}")
    print(f"  Python files / LOC:        {report['python']['files']:,} / {report['python']['loc']:,}")
    print(f"  C/C++ files / LOC:         {report['c_cpp']['files']:,} / {report['c_cpp']['loc']:,}")
    print(f"  LaTeX / PDF files:         {ms['tex_files']:,} / {ms['pdf_files']:,}")
    if ms["pdfinfo_available"]:
        print(f"  Total PDF pages / size:    {ms['pdf_pages']:,} pp ({ms['pdf_bytes'] / (1024 * 1024):.1f} MiB)")
    if l4["top_projects"]:
        print("  Top Lean 4 formalizations:")
        for idx, item in enumerate(l4["top_projects"], start=1):
            print(f"    {idx:2d}. {item['slug']}: {item['lean_loc']:,} LOC ({item['lean_files']} files, {item['declarations']:,} decls)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
