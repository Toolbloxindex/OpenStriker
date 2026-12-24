#!/usr/bin/env python3
"""Deterministic zero-dependency pre-publish hygiene linter for LaTeX manuscripts.

Checks a .tex file (and optional sibling .log / .pdf) for:
1. Em dashes (Unicode U+2014 or prose '---' outside comments/tables/rules).
2. Internal lab/model vocabulary leaks (Stage N, Tier A/B/C/D, redteam, model names, etc.).
3. Macro/environment typos (e.g. missing spaces before \\begin{proof}).
4. Monochrome amsart house-style enforcement (no custom \\definecolor, titlesec, fancyhdr,
   \\sffamily, or inline \\textcolor/\\color; single muted link color blue!55!black).
5. Academic Acknowledgments convention (never thank uninvolved authors merely for posing
   a cited conjecture; credit them in the introduction and bibliography instead).
6. LaTeX .log errors (Overfull \\hbox, Undefined control sequence, undefined refs/citations).
7. Rendered PDF text em-dash scan (when pdftotext is installed and sibling .pdf exists).
8. Abstract hygiene (presence, length <= 260 words, no \\cite/\\ref, uppercase symbol check).

Exit status 0 if zero hard errors, 1 if any hard errors found, 2 on usage error.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

LEAK_PATTERNS = [
    (r"\bTier\s+[ABCD]\b", "internal legacy tier label"),
    (r"\bStage\s+\d+\b", "internal pipeline stage reference"),
    (r"\bredteam(?:er|ing|ed)?\b", "internal redteam jargon"),
    (r"\bcampaign\b", "internal campaign jargon"),
    (r"\bdirector\b", "internal director jargon"),
    (r"\b(?:Claude|Gemini|Codex|GPT-[456]|ChatGPT|Anthropic|OpenAI)\b", "internal AI provider/model name leak"),
]

FORBIDDEN_STYLE_PATTERNS = [
    (r"\\definecolor\b", "custom \\definecolor forbidden (use single muted link color blue!55!black only)"),
    (r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\btitlesec\b", "titlesec forbidden (use standard amsart section headings)"),
    (r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\bfancyhdr\b", "fancyhdr forbidden (use standard amsart running headers)"),
    (r"\\sffamily\b|\\textsf\{", "sans-serif headings/text forbidden (use pure Latin Modern serif)"),
    (r"\\textcolor\{|\\color\{", "inline colored text/headings forbidden (use pure black prose/headings)"),
]

MACRO_TYPOS = [
    (r"[A-Za-z0-9]\\begin\{(?:proof|theorem|lemma|proposition|corollary|remark)\}", "missing space/newline before \\begin{...}"),
]

LOG_ERROR_PATTERNS = [
    (r"Overfull \\hbox", "Overfull \\hbox warning"),
    (r"Undefined control sequence", "Undefined control sequence"),
    (r"LaTeX Warning: Reference .* undefined", "Undefined cross-reference"),
    (r"LaTeX Warning: Citation .* undefined", "Undefined citation"),
    (r"Emergency stop", "LaTeX emergency stop"),
]


def strip_tex_comments(text: str) -> list[tuple[int, str]]:
    lines = []
    for idx, raw in enumerate(text.splitlines(), 1):
        cleaned = re.sub(r"(?<!\\)%.*$", "", raw)
        lines.append((idx, cleaned))
    return lines


def lint_tex(
    tex_path: Path,
    *,
    enforce_house_style: bool = True,
    allow_model_names: bool = False,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    text = tex_path.read_text(encoding="utf-8", errors="replace")
    lines = strip_tex_comments(text)
    uncommented = "\n".join(line for _, line in lines)

    for lineno, line in lines:
        if "\u2014" in line:
            errors.append(f"{tex_path.name}:{lineno}: Unicode em dash found")
        if re.search(r"(?<!-)---(?!-)", line) and not re.search(r"\\hline|\\midrule|\\toprule", line):
            errors.append(f"{tex_path.name}:{lineno}: LaTeX em dash '---' found")
        for pat, desc in LEAK_PATTERNS:
            if allow_model_names and "model name" in desc:
                continue
            if re.search(pat, line, flags=re.IGNORECASE if "redteam" in pat else 0):
                errors.append(f"{tex_path.name}:{lineno}: {desc} -> {line.strip()[:80]}")
        for pat, desc in MACRO_TYPOS:
            if re.search(pat, line):
                errors.append(f"{tex_path.name}:{lineno}: {desc} -> {line.strip()[:80]}")
        if enforce_house_style:
            for pat, desc in FORBIDDEN_STYLE_PATTERNS:
                if re.search(pat, line):
                    errors.append(f"{tex_path.name}:{lineno}: STYLE: {desc} -> {line.strip()[:80]}")

    if enforce_house_style:
        if not re.search(r"\\documentclass\[[^\]]*10pt[^\]]*a4paper[^\]]*reqno[^\]]*\]\{amsart\}", uncommented):
            errors.append(f"{tex_path.name}: STYLE: must use \\documentclass[10pt,a4paper,reqno]{{amsart}}")
        if not re.search(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*amsaddr", uncommented):
            errors.append(f"{tex_path.name}: STYLE: missing \\usepackage{{amsaddr}}")
        if not re.search(r"\\subjclass", uncommented):
            errors.append(f"{tex_path.name}: STYLE: missing \\subjclass[2020]")
        if not re.search(r"linkcolor=blue!55!black", uncommented):
            errors.append(f"{tex_path.name}: STYLE: hyperref must use single link color blue!55!black")
        if not re.search(r"\\begin\{(?:theorem|proposition|lemma)\}", uncommented):
            errors.append(f"{tex_path.name}: STYLE: missing standard amsthm environment (theorem/proposition/lemma)")
        if not re.search(r"\\begin\{proof\}", uncommented):
            errors.append(f"{tex_path.name}: STYLE: missing \\begin{{proof}} environment")
        if not re.search(r"\\begin\{thebibliography\}|\\bibliography\{", uncommented):
            errors.append(f"{tex_path.name}: STYLE: missing standard numbered bibliography (\\begin{{thebibliography}})")

    m_abs = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", text, flags=re.DOTALL)
    if not m_abs:
        warnings.append(f"{tex_path.name}: no \\begin{{abstract}} block found")
    else:
        abs_text = m_abs.group(1)
        if len(abs_text.split()) > 260:
            warnings.append(f"{tex_path.name}: abstract is long ({len(abs_text.split())} words)")
        if re.search(r"\\(?:cite|ref|eqref)\{", abs_text):
            warnings.append(f"{tex_path.name}: abstract contains \\cite/\\ref/\\eqref (abstracts should be self-contained)")
        bare_syms = sorted(set(re.findall(r"(?:\$|\\\()\s*([A-Z](?:_[A-Za-z0-9]+)?)\s*(?:\$|\\\))", abs_text)))
        if bare_syms:
            warnings.append(
                f"{tex_path.name}: abstract contains uppercase math symbol(s) {bare_syms}; verify each is defined in the abstract"
            )

    # Academic Acknowledgments norm: never thank uninvolved authors merely for posing a cited conjecture
    m_ack = re.search(
        r"\\(?:sub)?section\*?\{[^}]*[Aa]cknowledg[^}]*\}(.*?)(?=\\(?:sub)?section|\\appendix|\\begin\{thebibliography\}|\\end\{document\})",
        text,
        flags=re.DOTALL,
    )
    if m_ack:
        ack_text = re.sub(r"\s+", " ", m_ack.group(1))
        if re.search(
            r"\b(?:thank|thanks|acknowledge|grateful)\b.{0,180}\bfor\s+(?:posing|formulating|introducing|developing|establishing|conjecturing|stating|highlighting)\b",
            ack_text,
            flags=re.IGNORECASE,
        ):
            errors.append(
                f"{tex_path.name}: Acknowledgments thanks uninvolved authors for posing/formulating a cited result "
                "(credit in text/bibliography only; reserve Acknowledgments for direct help)"
            )

    log_path = tex_path.with_suffix(".log")
    if log_path.exists():
        log_text = log_path.read_text(encoding="utf-8", errors="replace")
        for pat, desc in LOG_ERROR_PATTERNS:
            hits = re.findall(pat, log_text)
            if hits:
                errors.append(f"{log_path.name}: {len(hits)}x {desc}")

    pdf_path = tex_path.with_suffix(".pdf")
    if pdf_path.exists() and shutil.which("pdftotext"):
        proc = subprocess.run(
            ["pdftotext", str(pdf_path), "-"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0:
            em_count = proc.stdout.count("\u2014")
            if em_count:
                errors.append(f"{pdf_path.name}: {em_count} Unicode em dash(es) in rendered PDF text")

    return errors, warnings


def main(argv: list[str]) -> int:
    enforce_house_style = True
    allow_model_names = False
    files: list[str] = []
    for arg in argv:
        if arg == "--no-house-style":
            enforce_house_style = False
        elif arg == "--allow-model-names":
            allow_model_names = True
        else:
            files.append(arg)
    if not files:
        print(
            "Usage: manuscript_lint.py [--no-house-style] [--allow-model-names] <file1.tex> [file2.tex ...]",
            file=sys.stderr,
        )
        return 2
    total_errors = 0
    for arg in files:
        p = Path(arg)
        if p.is_dir():
            p = p / "paper.tex"
        if p.suffix.lower() == ".pdf":
            continue
        if not p.exists():
            print(f"[MISS] {p}")
            total_errors += 1
            continue
        errors, warnings = lint_tex(
            p,
            enforce_house_style=enforce_house_style,
            allow_model_names=allow_model_names,
        )
        status = "PASS" if not errors else "FAIL"
        print(f"[{status}] {p} (errors={len(errors)}, warnings={len(warnings)})")
        for e in errors:
            print(f"  ERROR: {e}")
        for w in warnings:
            print(f"  WARN:  {w}")
        total_errors += len(errors)
    return 0 if total_errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
