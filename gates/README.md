# Deterministic Release Gates

LLMs are excellent at generating plausible arguments and terrible at policing their own rigor, formatting, and prior-art boundaries. Every major quality failure we experienced in December 2026 (multi-color PDF drift, breakthrough tier inflation, floating-point rounding bugs, Lean `native_decide` shortcuts, and awkward Acknowledgments) disappeared only after we replaced prose reminders with deterministic, exit-code-blocking scripts.

## Gate Overview

| Gate | Script / Template | What It Blocks |
|---|---|---|
| **1. Zero-Float Certificate Audit** | `zero_float_audit.py` | Float literals, `/` true division (`ast.Div`, `operator.truediv`), floats decoded from JSON (`--replay`), floating-point libraries (`math`, `numpy`, `scipy`, `mpmath`), `assert`-dependent verification that vanishes under `python3 -O`, and memory blowups (`RLIMIT_AS`). |
| **2. Pure-Kernel Lean 4 Gate** | `lean4/check_lean_project.sh` + `lean4/scan_lean_bans.py` + `lean4/lean_memwatch.sh` + `lean4/Audit.lean` | Comment- and string-aware scan blocking real-code `sorry`, `admit`, `native_decide`, custom axioms outside `[propext, Classical.choice, Quot.sound]`, `unsafe`, and `implemented_by` (without false positives on `"zero sorry"` docstrings), plus OOM-safe `LEAN_NUM_THREADS=1 lake build` and RSS memory watchdog (`--limit-gb`). |
| **3. Manuscript Typography & Hygiene Gate** | `manuscript_lint.py` + `HOUSE_STYLE.tex` | Em dashes (`U+2014` or `---`), internal model/pipeline jargon leaks, multi-color custom `\definecolor` banners, `titlesec`/`fancyhdr` overrides, Overfull `\hbox` log errors, undefined references, and thanking uninvolved authors in Acknowledgments. |
| **4. Visual PDF Gate** | `visual_pdf_gate.py` | Rendered-PDF em dashes, unresolved `[?]` citations, PDFs with no extractable text, leaked internal paths/jargon via `pdftotext`, and renders Page 1, Page 2, and the final page to PNG (`pdftoppm`) for visual inspection. |
| **5. Catalog Anti-Inflation Gate** | `catalog_hygiene.py` | Highlight cap drift (`> 15`), `Selected Highlights == Majors` collapse, superseded predecessors left in top tiers, schema desync, empty catalogs, and em dashes in catalog metadata. |
| **6. AEO & Live Endpoint Parity Gate** | `aeo_check.py` | Missing or broken `/llms.txt`, `/research-catalog.json`, or `/sitemap.xml`, count mismatches, highlight cap breaches, and em dashes in machine-readable web indexes. |
| **7. Pre-Publish Zenodo Gate** | `publish_zenodo.py` | Publishing any PDF that fails `manuscript_lint.py` or leaks internal paths/tokens; builds deterministic reproducible source tarballs (`mtime=0`, `uid=0`, `gid=0`) and verifies MD5 checksums. |
| **8. Corpus Forensic Scanner** | `corpus_scanner.py` | Reproducible telemetry across an entire research archive (Lean 4 LOC/declarations/comment-aware ban count, Python & C/C++ LOC, `STATEMENT_CHECK.md` cards, LaTeX/PDF page totals). |

## Quick Usage

```sh
# 1. Audit and replay an exact rational/integer verification script
python3 gates/zero_float_audit.py --replay examples/sample_exact_verifier.py

# 2. Lint a LaTeX manuscript against the monochrome amsart house standard
python3 gates/manuscript_lint.py examples/sample_paper.tex

# 3. Comment-aware Lean 4 ban scan, OOM-safe build, and RSS memory watchdog
python3 gates/lean4/scan_lean_bans.py /path/to/lean4-project
bash gates/lean4/check_lean_project.sh /path/to/lean4-project MyProject/Audit.lean
bash gates/lean4/lean_memwatch.sh --limit-gb 14

# 4. Run full corpus forensic telemetry on a research archive
python3 gates/corpus_scanner.py /path/to/research-archive --top 15

# 5. Check rendered PDF text and export key pages to PNG
python3 gates/visual_pdf_gate.py paper.pdf --render-dir /tmp/pdf-qa

# 6. Verify AEO discovery endpoints (/llms.txt + /research-catalog.json)
python3 gates/aeo_check.py --dir ./dist
```
