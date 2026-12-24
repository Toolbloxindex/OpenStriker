# 02. Hostile Refereeing, Blind Clean-Room Audits, and Trial-and-Kill

Most AI math failures are subtle: a dropped scaling factor in an interval certificate, a floating-point rounding drift disguised as a strict inequality, a silent assumption missing from a theorem statement, or reinventing a bound posted on arXiv two weeks earlier. You do not catch those by asking an LLM "please double-check your proof." You catch them with adversarial separation.

## The Three-Stage Adversarial Pipeline

Before any non-Lean theorem or computational bound leaves scratch, it must survive three distinct checks:

### Stage 1: Primary Zero-Float Certificate (`gates/zero_float_audit.py`)
Any computational bound, branch-and-bound tree, LP dual, interval enclosure, or finite case check must be exported as an explicit rational/integer certificate and verified by a standalone standard-library script:
- **Zero floats:** No float literals, no `float()`, no `/` true division (`ast.Div`), no `math.exp`/`numpy`/`scipy`. Use `fractions.Fraction`, integer cross-multiplication, or explicit integer fixed-point scaling with certified rounding directions.
- **No `assert`-based checks:** Python's `-O` flag strips every `assert` statement silently. All checks must raise explicit exceptions or non-zero exit codes.
- **Dual-mode determinism:** Run `python3 -I -B verify.py` and `python3 -I -B -O verify.py` under a hard `RLIMIT_AS` memory cap (e.g. `240 MiB`) and confirm byte-identical stdout SHA-256 hashes.

### Stage 2: Hostile Striker Audit (`prompts/hostile-striker.md`)
Spawn a fresh agent from a **different model family** whose explicit objective is to **break the claim**, not approve it:
1. **Prior-art search first:** Check arXiv, Zenodo, and problem trackers for any recent paper or pull request that already matches or beats the claimed bound.
2. **AST & math line-by-line attack:** Inspect every rounding step, quantifier, boundary case (`n = 0, 1`, degenerate graphs, sign changes, scaling factors), and hidden dependency.
3. **Negative mutation controls:** Perturb the certificate (flip a sign, tighten the target bound by `1e-12`, drop a branch leaf, corrupt a dual weight) across 10 to 20 adversarial cases and confirm the verifier **rejects every single mutated certificate**. A verifier that accepts mutated certificates is broken.

### Stage 3: Cold-Start Blind Referee (`prompts/blind-referee.md`)
Spawn a second fresh agent with **zero access to the original author's solver or verification script** (give it ONLY `paper.tex` and the raw data/certificate files):
- The blind referee must write its own **clean-room zero-float verifier from scratch** using only the formulas written in `paper.tex`.
- If the blind referee cannot reproduce every theorem and numerical margin in `paper.tex` solely from the text of the manuscript, the manuscript is incomplete and must be repaired before release.
- For Lean 4 papers, the blind referee audits `STATEMENT_CHECK.md` against the exact cited paper/conjecture to confirm the Lean type signature has no vacuous hypotheses, degenerate edge cases, or mismatched conventions.

## Ruthless Trial-and-Kill Discipline

When tackling ambitious open problems, most attempts should fail. A lab with a 100% publish rate is either tackling trivial problems or lowering its standards to publish consolation notes.

### Our Kill Criteria
Kill a run cleanly and log an honest negative verdict whenever any of these trigger:
1. **Prior-art eclipse:** A recent preprint or public benchmark already beats or matches our target (never hide or race past a known stronger bound).
2. **Structural obstruction discovered:** Exact LP/SDP/spectral diagnostics prove the chosen proof ansatz cannot cross the target barrier.
3. **Plateau without new mathematical mechanism:** Two consecutive deep rounds produce only parameter micro-tweaks with no new inequality, potential function, or reduction.
4. **No consolation papers:** If a moonshot targeting `< 1.488` only reproduces `1.50`, kill it. Do not package failed attempts as low-value preprints.

Logging honest kills in a central state file prevents future rounds from re-running dead routes.
