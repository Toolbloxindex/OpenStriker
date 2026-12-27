#!/usr/bin/env python3
"""Pre-release PDF text hygiene and visual-render gate.

Uses standard Poppler CLI utilities (`pdfinfo`, `pdftotext`, `pdftoppm`) when
installed to catch rendered-PDF defects that slip past LaTeX source linting:
  - Em dashes (`U+2014`) that crept in from BibTeX or macro expansion
  - Unresolved citations/references (`[?]`, `??`)
  - Internal model/pipeline jargon leaks
  - Optional PNG rendering of Page 1, Page 2, and the final page for visual QA

Usage:
    python3 gates/visual_pdf_gate.py paper.pdf [--render-dir /tmp/qa] [--min-pages 2]
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

FORBIDDEN_TEXT_PATTERNS: List[Tuple[str, str]] = [
    (r"\u2014", "Literal em dash (U+2014) rendered in PDF text"),
    (r"\[\?\]|\?\?", "Unresolved citation or reference marker ([?] or ??) in rendered PDF"),
    (r"(?i)\b(?:hostile\s+striker|codex\s+exec|claude\s+co-?lead|blind\s+referee\s+prompt)\b", "Internal harness jargon leaked into PDF"),
    (
        r"(?i)/var/lib/research|/etc/secrets|C:\\Users\\|(?<![\w./])/(?:home|Users|root|var/tmp|tmp)/[\w.-]+",
        "Local filesystem path leaked into PDF",
    ),
]


def inspect_pdf_text(text: str) -> List[str]:
    """Run deterministic hygiene checks on extracted PDF text."""
    errors: List[str] = []
    for pattern, label in FORBIDDEN_TEXT_PATTERNS:
        matches = list(re.finditer(pattern, text))
        if matches:
            snippet = text[max(0, matches[0].start() - 25) : min(len(text), matches[0].end() + 25)]
            snippet = " ".join(snippet.split())
            errors.append(f"{label} ({len(matches)} hit(s), e.g. '{snippet}')")
    return errors


def get_pdf_page_count(pdf_path: Path) -> int:
    if not shutil.which("pdfinfo"):
        raise RuntimeError("pdfinfo not found on PATH (install poppler-utils)")
    out = subprocess.check_output(["pdfinfo", str(pdf_path)], text=True, stderr=subprocess.PIPE, timeout=15)
    match = re.search(r"^Pages:\s+(\d+)", out, re.MULTILINE)
    if not match:
        raise RuntimeError(f"Could not parse page count from pdfinfo for {pdf_path}")
    return int(match.group(1))


def extract_pdf_text(pdf_path: Path) -> str:
    if not shutil.which("pdftotext"):
        raise RuntimeError("pdftotext not found on PATH (install poppler-utils)")
    return subprocess.check_output(["pdftotext", str(pdf_path), "-"], text=True, stderr=subprocess.PIPE, timeout=30)


def render_key_pages(pdf_path: Path, render_dir: Path, pages: int, dpi: int = 150) -> List[Path]:
    if not shutil.which("pdftoppm"):
        raise RuntimeError("pdftoppm not found on PATH (install poppler-utils)")
    render_dir.mkdir(parents=True, exist_ok=True)
    targets = sorted({1, min(2, pages), pages})
    rendered: List[Path] = []
    for page in targets:
        png = render_dir / f"{pdf_path.stem}-p{page}.png"
        subprocess.run(
            ["pdftoppm", "-png", "-r", str(dpi), "-f", str(page), "-l", str(page), "-singlefile", str(pdf_path), str(png)[: -len(".png")]],
            check=True,
            capture_output=True,
            timeout=30,
        )
        rendered.append(png)
    return rendered


def audit_pdf(
    pdf_path: Path,
    *,
    min_pages: int = 1,
    render_dir: Path | None = None,
    dpi: int = 150,
) -> Dict[str, object]:
    pages = get_pdf_page_count(pdf_path)
    text = extract_pdf_text(pdf_path)
    errors = inspect_pdf_text(text)
    if not text.strip():
        errors.append("PDF has no extractable text, so its text could not be checked")
    if pages < min_pages:
        errors.append(f"PDF has only {pages} page(s); expected at least {min_pages}")
    rendered: List[str] = []
    if render_dir is not None:
        rendered = [str(p) for p in render_key_pages(pdf_path, render_dir, pages, dpi=dpi)]
    return {
        "pdf": str(pdf_path),
        "pages": pages,
        "bytes": pdf_path.stat().st_size,
        "errors": errors,
        "rendered_pages": rendered,
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pre-release PDF text hygiene and key-page visual render gate.")
    parser.add_argument("pdf", type=Path, help="Compiled PDF file to verify")
    parser.add_argument("--min-pages", type=int, default=1, help="Minimum expected page count")
    parser.add_argument("--render-dir", type=Path, default=None, help="Directory to render Page 1, 2, and final page PNGs")
    parser.add_argument("--dpi", type=int, default=150, help="PNG render DPI (default 150)")
    args = parser.parse_args(argv)

    if not args.pdf.is_file():
        print(f"[ERROR] PDF not found: {args.pdf}", file=sys.stderr)
        return 2

    try:
        res = audit_pdf(args.pdf, min_pages=args.min_pages, render_dir=args.render_dir, dpi=args.dpi)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    print(f"PDF: {res['pdf']} ({res['pages']} pages, {int(res['bytes']) / 1024:.1f} KiB)")
    for png in res["rendered_pages"]:
        print(f"  Rendered: {png}")
    if res["errors"]:
        for err in res["errors"]:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1
    print("[PASS] Rendered PDF text hygiene passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
