# 07. Exact-Certificate and Pure-Kernel Lean 4 Craft

When a scientist first runs `gates/zero_float_audit.py` or `gates/lean4/check_lean_project.sh`, the immediate practical question is:

> *"You banned IEEE-754 floats, `numpy`, `scipy`, `math.exp`, `/` division, and Lean `native_decide`. How do I actually prove real STEM theorems involving eigenvalues, exponentials, square roots, LPs, or continuous intervals?"*

This field manual collects the exact mathematical and engineering patterns we used across 68 Major Breakthroughs and `742,487` lines of zero-sorry Lean 4.

---

## 1. The Golden Rule: Search in Float, Certify in Exact

Never try to do numerical optimization in Python `fractions.Fraction`. It will be 10,000x too slow. Instead, split every computational proof into **two completely separate programs**:

1. **Untrusted Discovery Solver (any language, floats allowed):** Use C/C++, `scipy.optimize`, HiGHS, CVXPY, JAX, or simulated annealing to discover the witness, dual vector, branching tree, or test function.
2. **Trusted Zero-Float Verifier (pure stdlib Python or C integer arithmetic):** Round the discovered solution to explicit rational fractions (`p / q`) or scaled integers (`k / BASE`), save it to `certificate.json`, and verify the mathematical inequality strictly in exact arithmetic. Because **verification is exponentially cheaper than search**, a 4-hour float optimization often verifies in **2 seconds** of exact Python integers. *(Tip: inside Python scripts audited by `zero_float_audit.py`, use `Path.joinpath("file")` or `os.path.join(...)` rather than `path / "file"` so `ast.Div` stays strictly banned everywhere!)*

---

## 2. Five Battle-Tested Exact-Certificate Recipes

### Recipe A: Linear Programming & Weak Duality (Never Trust the Solver)
To prove an upper bound $\max \{c^\top x : A x \le b,\, x \ge 0\} \le U$:
- Solve the LP in floating point to obtain an approximate dual vector $\tilde{y} \ge 0$.
- Rationalize each entry $\tilde{y}_i$ to an exact `Fraction(p, q)` (via `Fraction(val).limit_denominator(10**6)` inside the *untrusted* exporter, adding a tiny safety slack if needed).
- In the **trusted verifier**, verify ONLY:
  1. Every $y_i \ge 0$,
  2. Every coordinate satisfies $(A^\top y)_j \ge c_j$ in exact `Fraction` (or cross-multiplied integer) arithmetic,
  3. $b^\top y \le U$ in exact arithmetic.
- By weak duality, those three exact checks constitute a **100% rigorous proof** of the bound. See the complete runnable example in [`examples/worked_lp_dual_certificate/`](../examples/worked_lp_dual_certificate/README.md).

### Recipe B: Positive Semidefiniteness & Eigenvalue Bounds Without Floats
Never call `numpy.linalg.eigvalsh` inside a proof verifier. To prove a symmetric rational matrix $M \succ 0$ (or $M - \lambda I \succeq 0$):
- **Exact Rational $L D L^\top$ Factorization:** Compute unit lower-triangular $L$ and diagonal $D$ in exact `Fraction` arithmetic (or export $L$ and $D$ in `certificate.json` and simply check $L D L^\top = M$ and every $D_{ii} > 0$!). Checking $L D L^\top = M$ requires only matrix multiplication and positivity of diagonal entries. For $M \succeq 0$, require every $D_{ii} \ge 0$ instead.
- **Exact Sylvester Principal Minors:** Compute leading principal minors using Bareiss fraction-free integer Gaussian elimination. All leading minors positive is equivalent to $M \succ 0$. Nonnegative leading minors do **not** prove $M \succeq 0$: $\mathrm{diag}(0, -1)$ has leading minors $0, 0$. For the semidefinite case check all principal minors, or use $L D L^\top$.
- **Rigorous Matrix Perturbation Envelope:** If an approximate Cholesky factor $\tilde{L}$ yields exact residual $E = M - \tilde{L}\tilde{L}^\top$, bound $\|E\|_2 \le \|E\|_F$ (or Gershgorin row sums $\max_i \sum_j |E_{ij}|$) in exact integer squares, proving $M \succeq (\lambda_{\min} - \|E\|_F) I$ with zero floating-point error. Here $\lambda_{\min}$ is the least eigenvalue of $\tilde{L}\tilde{L}^\top$ and needs its own exact lower bound. The bound $0$ always holds. To prove $M \succ 0$ this way, factor $M - \mu I$ for a rational $\mu > \|E\|_F$, with $E = M - \mu I - \tilde{L}\tilde{L}^\top$.

### Recipe C: Square Roots and Algebraic Numbers Without `math.sqrt`
Eliminate radicals by squaring on the verified non-negative side:
- To prove $\sqrt{a} < p / q$ (with $a, p, q > 0$): check $a q^2 < p^2$ in exact integers.
- To prove $u + \sqrt{a} \le v$: check $u \le v$ and $a \le (v - u)^2$.
- For higher algebraic numbers, isolate roots using exact rational Sturm sequences or exact sign changes of rational polynomials evaluated via Horner's method in `Fraction`.

### Recipe D: Transcendentals (`exp`, `log`, `sin`, `cos`, `pi`) via Exact Taylor Enclosures
To bracket $e^x$ for rational $x \in [0, 1]$ without `math.exp`:
- Truncate at order $N$: $S_N(x) = \sum_{k=0}^N \frac{x^k}{k!}$.
- For $0 \le x \le 1$, exact Lagrange remainder satisfies:
  $$S_N(x) \le e^x \le S_N(x) + \frac{3\, x^{N+1}}{(N+1)!}.$$
- For general rational $x$, bracket $e^u$ for $u = |x| / 2^m \le 1/4$ as above and raise both endpoints to the power $2^m$. At $N = 16$ the remainder term is below $10^{-24}$, but powering multiplies the relative error by about $2^m$, so check the final width. For $x < 0$, take reciprocals of the two endpoints and swap them.
- For $\ln(1 + t)$ with $|t| \le 1/4$, consecutive partial sums bracket the value only when $t > 0$, where the series alternates. For $t < 0$ every term is negative and every partial sum is too large. Bounding the tail by a geometric series covers both signs: $|R_N| \le \frac{|t|^{N+1}}{(N+1)(1-|t|)}$.

```python
def log1p_bounds(t, n):
    """Exact bracket of log(1 + t) for a Fraction t with |t| < 1, using n >= 1 terms."""
    if n < 1 or abs(t) >= 1:
        raise ValueError("need n >= 1 and |t| < 1")
    total = sum(Fraction(-((-t) ** j), j) for j in range(1, n + 1))
    tail = Fraction(abs(t) ** (n + 1), (n + 1) * (1 - abs(t)))
    return total - tail, total + tail
```

### Recipe E: Fixed-Point Integer Scaling & Outward Interval Rounding
When a branch-and-bound tree checks millions of boxes (too large for `Fraction`), scale all numbers by a fixed integer `BASE = 2**80` (or `10**18`):
- Maintain explicit integer brackets `[lo, hi]` representing `[lo / BASE, hi / BASE]`.
- Round **outward** on every operation:
  - Lower bounds use floor division, `p // BASE` (Python rounds toward $-\infty$). Upper bounds use exact ceiling division, `-((-p) // BASE)`.
  - Multiplication must look at all four endpoint products. `a_lo * b_lo` and `a_hi * b_hi` are the extremes only when both intervals are nonnegative. For $[-1, 1] \cdot [-1, 1]$ both equal $1$ and the value $-1$ is lost.

```python
def mul_outward(a_lo, a_hi, b_lo, b_hi, base):
    """Outward-rounded product of two independent base-scaled intervals."""
    if base <= 0 or a_lo > a_hi or b_lo > b_hi:
        raise ValueError("need base > 0 and ordered endpoints")
    corners = (a_lo * b_lo, a_lo * b_hi, a_hi * b_lo, a_hi * b_hi)
    return min(corners) // base, -((-max(corners)) // base)
```

- **CRITICAL UNIT-CONSISTENCY WARNING (Erdos #36 Catch):** Every additive error term added to a `BASE`-scaled integer bound MUST itself be multiplied by `BASE`! In December 2026, our Hostile Striker caught `ceil(18 * error)` instead of `ceil(18 * BASE * error)` on line 143 of an otherwise clean zero-float script. Always document units (`raw` vs `BASE`-scaled) in variable names (`margin_scaled`, `err_scaled`).

---

## 3. Designing Negative Mutation Controls That Actually Catch Bugs

Passing a verifier on the true certificate proves almost nothing if the verifier has a vacuous loop, flipped inequality, or missing constraint check. Every Hostile Striker audit MUST run **10 to 20 negative mutation controls** verifying that invalid inputs fail with non-zero exit status:

| Mutation Category | What It Catches |
|---|---|
| **Tighten target bound by `1e-12` (or `1 / BASE`)** | Loose margin bugs, rounding in the wrong direction, off-by-one strict vs. weak inequalities. |
| **Flip sign / make a dual variable slightly negative** | Missing non-negativity checks (`y_i >= 0`). |
| **Perturb one constraint or weight above the slack** | Skipped rows/columns (`range(n - 1)` off-by-one bugs). |
| **Delete one leaf from a branch-and-bound cover** | Missing domain-coverage / partition completeness checks. |
| **Swap two indices or violate a symmetry condition** | Unchecked symmetry assumptions in the certificate loader. |
| **Run under `python3 -I -B -O`** | Checks hidden inside Python `assert` statements (which `-O` silently deletes!). |

---

## 4. Pure-Kernel Lean 4 Craft (Zero `sorry`, Zero `native_decide`, Zero OOM)

Formalizing real research theorems in Lean 4 + Mathlib fails in predictable ways unless you structure the project from day one:

1. **Write `STATEMENT_CHECK.md` BEFORE Writing Proofs:** Draft the exact target theorem signatures in `Challenge.lean` (or `Main.lean`) and map every mathematical definition to `paper.tex` in `< 60` lines (`gates/lean4/STATEMENT_CHECK.template.md`). Have a separate agent audit the statement for vacuous hypotheses (e.g., an unintended `n = 0` or empty-set hypothesis) *before* spending 10 hours proving the wrong statement.
2. **Shard Large Certificates Into Small Modules:** Never dump a 10,000-row rational table into one `.lean` file. Split certificates into `Cert/Shard01.lean` through `Cert/ShardK.lean` (200 to 500 lines each). Each shard compiles quickly in bounded RAM using kernel `norm_num`, `decide`, or `rfl`, keeping `0 native_decide` without hitting heartbeat limits.
3. **Lock Compiler Hygiene in `lakefile.toml`:** Enable `autoImplicit = false` and `-DwarningAsError=true` so misspelled variable names cannot silently become universally quantified free variables!
4. **Always Build Single-Threaded (`LEAN_NUM_THREADS=1 lake build`):** Parallel Mathlib elaboration spikes RAM violently on 16-32 GiB laptops/WSL hosts. Use `gates/lean4/check_lean_project.sh <dir> <Audit.lean>`, which runs our comment-aware `scan_lean_bans.py`, builds with `LEAN_NUM_THREADS=1`, and inspects `#print axioms` strictly against `[propext, Classical.choice, Quot.sound]`.
5. **Keep Proofs Modular (`<= 500` LOC per file):** Smaller files give faster incremental rebuilds, cleaner agent context windows, and easier human inspection. (Our largest pure-kernel formalizations reached `45k-57k` LOC across `17-69` cleanly separated `.lean` files.)
