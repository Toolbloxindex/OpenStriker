#!/usr/bin/env python3
"""One-command STEM research problem workspace scaffolder.

Creates a structured, verification-ready directory for tackling an open STEM
problem with OpenStriker:
  - question.txt           Structured problem specification + kill triggers
  - PLAN.md                Hypothesis log, prior-art ledger, status field
  - paper.tex              Monochrome amsart skeleton matching gates/HOUSE_STYLE.tex
  - verify_certificate.py  Zero-float stdlib verifier skeleton (passes zero_float_audit.py)
  - STATEMENT_CHECK.md     < 60-line human-auditable statement card template
  - lane.json              Ready-to-edit supervisor.py configuration

Usage:
    python3 tools/init_problem.py ./work/my-conjecture --title "Upper Bound for X" --domain math
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import List

REPO_ROOT = Path(__file__).resolve().parent.parent


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "research-problem"


def scaffold_problem(
    dest: Path,
    *,
    title: str,
    domain: str = "math",
    author: str = "Author Name",
    source: str = "Exact primary citation (arXiv / DOI / Conjecture number)",
    baseline: str = "Exact current best external bound or open status",
    overwrite: bool = False,
) -> List[Path]:
    """Create a verification-ready research problem workspace at dest."""
    dest.mkdir(parents=True, exist_ok=True)
    slug = slugify(dest.name)
    created: List[Path] = []

    def _write(rel: str, content: str) -> None:
        target = dest / rel
        if target.exists() and not overwrite:
            raise FileExistsError(f"Refusing to overwrite existing file (pass --force): {target}")
        target.write_text(content, encoding="utf-8")
        created.append(target)

    _write(
        "question.txt",
        f"""Problem: {title}
Domain: {domain}
Primary source: {source}
Current external best record: {baseline}

Objective:
State the exact theorem, counterexample, or improved bound to establish.

Hard verification target:
- Pure-kernel Lean 4 (0 sorry, 0 native_decide, standard axioms only), OR
- Standalone zero-float exact rational/integer certificate passing
  `python3 gates/zero_float_audit.py --replay verify_certificate.py`.

Pre-registered kill triggers (no consolation papers):
1. Kill immediately if prior-art search finds an equal or stronger external result.
2. Kill if exact LP/SDP/spectral diagnostics expose a structural obstruction.
3. Kill if two consecutive deep rounds produce no new mathematical mechanism.
""",
    )

    _write(
        "PLAN.md",
        f"""status: active
slug: {slug}
domain: {domain}
title: {title}

## 1. Prior-Art & Freshness Audit
- Primary source: {source}
- Current best external baseline: {baseline}
- Checked arXiv (last 24m) / Zenodo / benchmark trackers: [ ] pending

## 2. Exact Conventions & Edge Cases
- List exact definitions, boundary values (n = 0, 1, 2), strict vs. weak inequalities.

## 3. Hypotheses & Route Ledger
- Route 1: ...

## 4. Adversarial Verification Checklist
- [ ] Primary zero-float replay passes (`gates/zero_float_audit.py --replay`) or Lean 4 passes (`check_lean_project.sh`)
- [ ] Hostile Striker audit from a different model family + >= 10 negative mutation controls
- [ ] Cold-Start Blind Referee clean-room replay from `paper.tex` alone
- [ ] `python3 tools/preflight_release.py .` exits 0
""",
    )

    _write(
        "verify_certificate.py",
        """#!/usr/bin/env python3
\"\"\"Standalone zero-float exact certificate verifier skeleton.

OPENSTRIKER_TEMPLATE: replace this placeholder check and remove this marker
before running tools/preflight_release.py.

Passes `python3 gates/zero_float_audit.py --replay verify_certificate.py`
out of the box. Replace the placeholder check with your exact integer or
fractions.Fraction verification logic (never use float, /, math, numpy, or
bare assert statements).
\"\"\"

from __future__ import annotations

from fractions import Fraction
import sys


def verify() -> None:
    lhs = Fraction(3, 4)
    rhs = Fraction(4, 5)
    if not (lhs < rhs):
        raise SystemExit(f"Verification failed: expected {lhs} < {rhs}")
    margin = rhs - lhs
    print(f"VERIFIED: lhs={lhs} < rhs={rhs} (exact margin={margin})")


if __name__ == "__main__":
    verify()
""",
    )

    _write(
        "paper.tex",
        f"""% OPENSTRIKER_TEMPLATE: replace template prose and remove this line before release.
\\documentclass[10pt,a4paper,reqno]{{amsart}}

\\usepackage[top=18.5mm,bottom=18.5mm,left=20mm,right=20mm]{{geometry}}
\\usepackage[T1]{{fontenc}}
\\usepackage[utf8]{{inputenc}}
\\usepackage{{lmodern}}
\\usepackage{{amsmath,amssymb,amsthm,mathtools}}
\\usepackage{{microtype}}
\\usepackage{{booktabs}}
\\usepackage{{array}}
\\usepackage{{enumitem}}
\\setlist{{itemsep=2pt,topsep=3pt,parsep=0pt}}
\\usepackage{{amsaddr}}
\\usepackage{{xcolor}}
\\usepackage[hyphens]{{url}}
\\def\\UrlBreaks{{\\do\\/\\do-\\do\\_}}
\\usepackage[colorlinks=true,linkcolor=blue!55!black,citecolor=blue!55!black,urlcolor=blue!55!black]{{hyperref}}

\\setlength{{\\emergencystretch}}{{2em}}
\\raggedbottom

\\newtheorem{{theorem}}{{Theorem}}
\\newtheorem{{corollary}}{{Corollary}}[theorem]
\\newtheorem{{lemma}}{{Lemma}}[section]
\\newtheorem{{proposition}}[lemma]{{Proposition}}
\\theoremstyle{{definition}}
\\newtheorem{{definition}}[lemma]{{Definition}}
\\theoremstyle{{remark}}
\\newtheorem{{remark}}[lemma]{{Remark}}

\\numberwithin{{equation}}{{section}}

\\title[{title}]{{{title}}}
\\author{{{author}}}
\\address{{Affiliation or Independent Researcher}}
\\email{{author@example.org}}
\\date{{\\today}}

\\subjclass[2020]{{Primary 05C15; Secondary 05C31}}
\\keywords{{exact verification, computer-assisted proof}}

\\thanks{{\\textit{{AI-assistance and verification disclosure:}} AI mathematical reasoning tools assisted with proof exploration, adversarial review, and verification. The human author directed the investigation, verified all references and theorem statements, and takes full responsibility for the work. Independent human specialist peer review remains pending.}}

\\begin{{document}}

\\begin{{abstract}}
State the exact problem, the prior external baseline ({baseline}), the main theorem or counterexample, and the exact verification method (pure-kernel Lean 4 or zero-float exact certificate).
\\end{{abstract}}

\\maketitle

\\section{{Introduction and main results}}\\label{{sec:intro}}
Introduce the exact problem from {source} and clearly isolate the new conceptual mechanism before presenting numerical bounds or tables.

\\begin{{theorem}}\\label{{thm:main}}
State the exact proved claim with all hypotheses and edge-case conventions explicit.
\\end{{theorem}}

\\begin{{proof}}
Present a complete, self-contained proof. Document the exact replay command, checksums, and independent verification receipts so a cold-start referee can reproduce every bound from this manuscript alone.
\\end{{proof}}

\\begin{{thebibliography}}{{99}}
\\bibitem{{ref1}}
A.~Author, \\emph{{Original Paper Title}}, Journal or arXiv reference (Year).
\\end{{thebibliography}}

\\end{{document}}
""",
    )

    stmt_tpl = REPO_ROOT / "gates" / "lean4" / "STATEMENT_CHECK.template.md"
    if stmt_tpl.is_file():
        _write("STATEMENT_CHECK.md", stmt_tpl.read_text(encoding="utf-8"))
    else:
        _write("STATEMENT_CHECK.md", f"<!-- OPENSTRIKER_TEMPLATE: fill in real declarations and remove this line before release. -->\n# Statement Check: {title}\n")

    # The agent and verifier run inside ./runs, so the trusted verifier sits one level up,
    # outside the agent's writable workspace.
    lane_cfg = {
        "question": "question.txt",
        "workspace": "./runs",
        "max_rounds": 4,
        "seconds": 900,
        "interval_seconds": 60,
        "agent": ["python3", str(REPO_ROOT / "examples" / "demo.py")],
        "verify": ["python3", "../verify_certificate.py"],
    }
    _write("lane.json", json.dumps(lane_cfg, indent=2) + "\n")
    return created


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scaffold a verification-ready STEM research problem workspace.")
    parser.add_argument("dest", type=Path, help="Target directory for the new problem workspace")
    parser.add_argument("--title", required=True, help="Working manuscript / problem title")
    parser.add_argument("--domain", default="math", choices=["math", "cs", "physics", "biology", "other"])
    parser.add_argument("--author", default="Author Name", help="Human author name for paper.tex")
    parser.add_argument("--source", default="Exact primary citation (arXiv / DOI / Conjecture number)", help="Citation where the problem is stated as open")
    parser.add_argument("--baseline", default="Exact current best external bound or open status", help="Best known external result")
    parser.add_argument("--force", action="store_true", help="Overwrite existing files in dest")
    args = parser.parse_args(argv)

    try:
        created = scaffold_problem(
            args.dest,
            title=args.title,
            domain=args.domain,
            author=args.author,
            source=args.source,
            baseline=args.baseline,
            overwrite=args.force,
        )
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    print(f"[PASS] Scaffolded {len(created)} files in {args.dest}:")
    for p in created:
        print(f"  - {p.name}")
    print("\nNext steps:")
    print(f"  1. Edit {args.dest / 'question.txt'} and {args.dest / 'PLAN.md'} with exact citations & kill triggers.")
    print(f"  2. Replace the placeholder check in {args.dest / 'verify_certificate.py'}, then run")
    print(f"     python3 tools/preflight_release.py {args.dest}")
    print(f"  3. Point \"agent\" in {args.dest / 'lane.json'} at your adapter (it runs an offline demo until you do), then run")
    print(f"     python3 supervisor.py {args.dest / 'lane.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
