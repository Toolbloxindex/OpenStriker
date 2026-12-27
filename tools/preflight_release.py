#!/usr/bin/env python3
"""One-command multi-gate release preflight checker for a research paper folder.

Runs every applicable deterministic OpenStriker gate on a paper directory and
prints a unified PASS/FAIL scorecard:
  1. Manuscript lint (`gates/manuscript_lint.py`) on `paper.tex` (if present)
  2. Zero-float exact certificate audit (`gates/zero_float_audit.py --replay`)
     on all `verify*.py` scripts (if present)
  3. Comment-aware Lean 4 ban scan (`gates/lean4/scan_lean_bans.py`) +
     `STATEMENT_CHECK.md` presence & <= 60-line check (if `.lean` files exist)
  4. Rendered PDF text hygiene (`gates/visual_pdf_gate.py`) on `paper.pdf`
     (if present and Poppler `pdftotext` is installed)

The Lean step only scans source text. It does not build the project, so a pass here
does not mean the proofs compile: run `gates/lean4/check_lean_project.sh` for that.

Usage:
    python3 tools/preflight_release.py examples/worked_lp_dual_certificate
    python3 tools/preflight_release.py /path/to/paper-dir --no-house-style
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
GATES = REPO_ROOT / "gates"


def _run_cmd(cmd: List[str], cwd: Path | None = None) -> Tuple[int, str]:
    # zero_float_audit.py enforces its own 120 s limit on each of its up to three replays.
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=420)
    out = (proc.stdout + "\n" + proc.stderr).strip()
    return proc.returncode, out


def run_preflight(
    paper_dir: Path,
    *,
    no_house_style: bool = False,
    skip_replay: bool = False,
) -> Dict[str, object]:
    """Execute all applicable release gates on paper_dir and return structured report."""
    checks: List[Dict[str, object]] = []

    def _record(name: str, status: str, detail: str) -> None:
        checks.append({"gate": name, "status": status, "detail": detail})

    # 0. Reject untouched OpenStriker scaffold templates
    template_hits: List[str] = []
    candidate_files = sorted(
        set(list(paper_dir.glob("*.tex")) + list(paper_dir.glob("verify*.py")) + [paper_dir / "STATEMENT_CHECK.md"])
    )
    for cf in candidate_files:
        if cf.is_file() and "OPENSTRIKER_TEMPLATE" in cf.read_text(encoding="utf-8", errors="replace"):
            template_hits.append(cf.name)
    if template_hits:
        _record(
            "template_placeholder_check",
            "FAIL",
            f"Untouched scaffold markers (OPENSTRIKER_TEMPLATE) found in: {', '.join(template_hits)}. "
            "Replace placeholder checks and template prose before release.",
        )

    # 1. Manuscript LaTeX lint
    tex_candidates = sorted(paper_dir.glob("*.tex"))
    tex_file = paper_dir / "paper.tex" if (paper_dir / "paper.tex").is_file() else (tex_candidates[0] if tex_candidates else None)
    if tex_file is not None:
        cmd = [sys.executable, str(GATES / "manuscript_lint.py"), str(tex_file)]
        if no_house_style:
            cmd.append("--no-house-style")
        rc, out = _run_cmd(cmd)
        _record(f"manuscript_lint ({tex_file.name})", "PASS" if rc == 0 else "FAIL", out)
    else:
        _record("manuscript_lint", "SKIP", "No .tex file found")

    # 2. Zero-float verification scripts
    verifiers = sorted(p for p in paper_dir.glob("verify*.py") if p.is_file())
    if verifiers:
        for vf in verifiers:
            cmd = [sys.executable, str(GATES / "zero_float_audit.py")]
            if not skip_replay:
                cmd.append("--replay")
            cmd.append(str(vf))
            rc, out = _run_cmd(cmd, cwd=paper_dir)
            _record(f"zero_float_audit ({vf.name})", "PASS" if rc == 0 else "FAIL", out)
    else:
        _record("zero_float_audit", "SKIP", "No verify*.py scripts found")

    # 3. Lean 4 ban scan + STATEMENT_CHECK.md
    lean_files = [p for p in paper_dir.rglob("*.lean") if ".lake" not in p.parts and ".git" not in p.parts]
    if lean_files:
        rc, out = _run_cmd([sys.executable, str(GATES / "lean4" / "scan_lean_bans.py"), str(paper_dir)])
        _record("lean4_ban_scan", "PASS" if rc == 0 else "FAIL", out)
        _record("lean4_kernel_build", "SKIP", "Not run here. Use gates/lean4/check_lean_project.sh for the build and axiom audit")

        stmt = paper_dir / "STATEMENT_CHECK.md"
        if not stmt.is_file():
            _record("statement_check_card", "FAIL", "Missing STATEMENT_CHECK.md for Lean 4 project")
        else:
            n_lines = len(stmt.read_text(encoding="utf-8", errors="replace").splitlines())
            if n_lines > 60:
                _record("statement_check_card", "FAIL", f"STATEMENT_CHECK.md has {n_lines} lines (limit <= 60)")
            else:
                _record("statement_check_card", "PASS", f"STATEMENT_CHECK.md present ({n_lines} lines <= 60)")
    else:
        _record("lean4_ban_scan", "SKIP", "No .lean files found")

    # 4. Rendered PDF hygiene
    pdf_candidates = sorted(paper_dir.glob("*.pdf"))
    pdf_file = paper_dir / "paper.pdf" if (paper_dir / "paper.pdf").is_file() else (pdf_candidates[0] if pdf_candidates else None)
    if pdf_file is not None:
        if shutil.which("pdfinfo") and shutil.which("pdftotext"):
            rc, out = _run_cmd([sys.executable, str(GATES / "visual_pdf_gate.py"), str(pdf_file)])
            _record(f"visual_pdf_gate ({pdf_file.name})", "PASS" if rc == 0 else "FAIL", out)
        else:
            _record(f"visual_pdf_gate ({pdf_file.name})", "SKIP", "Poppler pdfinfo/pdftotext not installed")
    else:
        _record("visual_pdf_gate", "SKIP", "No compiled .pdf found")

    failed = [c for c in checks if c["status"] == "FAIL"]
    passed = [c for c in checks if c["status"] == "PASS"]
    return {
        "paper_dir": str(paper_dir),
        "passed": len(passed),
        "failed": len(failed),
        "checks": checks,
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run all applicable OpenStriker release gates on a paper directory.")
    parser.add_argument("paper_dir", type=Path, help="Directory containing paper.tex, verify*.py, Lean 4, and/or paper.pdf")
    parser.add_argument("--no-house-style", action="store_true", help="Relax monochrome amsart template requirement")
    parser.add_argument("--skip-replay", action="store_true", help="Run AST audit only without executing verify*.py")
    args = parser.parse_args(argv)

    if not args.paper_dir.is_dir():
        print(f"[ERROR] Not a directory: {args.paper_dir}", file=sys.stderr)
        return 2

    report = run_preflight(args.paper_dir.resolve(), no_house_style=args.no_house_style, skip_replay=args.skip_replay)
    print(f"=== OpenStriker Pre-Flight Release Audit: {report['paper_dir']} ===")
    for item in report["checks"]:
        first_line = str(item["detail"]).splitlines()[0] if item["detail"] else ""
        print(f"  [{item['status']:4s}] {item['gate']}: {first_line}")
        if item["status"] == "FAIL":
            for extra in str(item["detail"]).splitlines()[1:]:
                print(f"         {extra}")

    if int(report["failed"]) > 0:
        print(f"\nPRE-FLIGHT FAILED ({report['failed']} gate(s) failed, {report['passed']} passed).", file=sys.stderr)
        return 1
    if int(report["passed"]) == 0:
        print("\nPRE-FLIGHT WARNING: No applicable artifacts found to verify.", file=sys.stderr)
        return 1
    print(f"\nPRE-FLIGHT PASSED ({report['passed']} gate(s) passed, 0 failed).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
