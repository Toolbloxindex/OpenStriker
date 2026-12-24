# Deterministic Release Gates

LLMs are excellent at generating plausible arguments and terrible at policing their own rigor, formatting, and prior-art boundaries. Every major quality failure we experienced in December 2026 (multi-color PDF drift, breakthrough tier inflation, floating-point rounding bugs, Lean `native_decide` shortcuts, and awkward Acknowledgments) disappeared only after we replaced prose reminders with deterministic, exit-code-blocking scripts.

## Gate Overview

| Gate | Script / Template | What It Blocks |
|---|---|---|
| **1. Zero-Float Certificate Audit** | `zero_float_audit.py` | Float literals, `/` true division (`ast.Div`), floating-point libraries (`math`, `numpy`, `scipy`, `mpmath`), `assert`-dependent verification that vanishes under `python3 -O`, and memory blowups (`RLIMIT_AS`). |
| **2. Pure-Kernel Lean 4 Gate** | `lean4/check_lean_project.sh` + `lean4/Audit.lean` | `sorry`, `admit`, `native_decide`, custom axioms outside `[propext, Classical.choice, Quot.sound]`, `unsafe` / `implemented_by`, compiler warnings, and WSL/Linux OOM crashes (`lake build -j 1`). |
| **3. Manuscript Typography & Hygiene Gate** | `manuscript_lint.py` + `HOUSE_STYLE.tex` | Em dashes (`U+2014` or `---`), internal model/pipeline jargon leaks, multi-color custom `\definecolor` banners, `titlesec`/`fancyhdr` overrides, Overfull `\hbox` log errors, undefined references, and thanking uninvolved authors in Acknowledgments. |
| **4. Catalog Anti-Inflation Gate** | `catalog_hygiene.py` | Highlight cap drift (`> 15`), `Selected Highlights == Majors` collapse, superseded predecessors left in top tiers, schema desync, and em dashes in catalog metadata. |
| **5. Pre-Publish Zenodo Gate** | `publish_zenodo.py` | Publishing any PDF that fails `manuscript_lint.py` or leaks internal paths/tokens; builds deterministic reproducible source tarballs (`mtime=0`, `uid=0`, `gid=0`) and verifies MD5 checksums. |

## Quick Usage

```sh
# 1. Audit and replay an exact rational/integer verification script
python3 gates/zero_float_audit.py --replay examples/sample_exact_verifier.py

# 2. Lint a LaTeX manuscript against the monochrome amsart house standard
python3 gates/manuscript_lint.py examples/sample_paper.tex

# 3. Check a Lean 4 formalization (OOM-safe single-job build + axiom check)
bash gates/lean4/check_lean_project.sh /path/to/lean4-project MyProject/Audit.lean

# 4. Dry-run a Zenodo publication bundle (no API key needed for dry-run)
python3 gates/publish_zenodo.py --help
```
