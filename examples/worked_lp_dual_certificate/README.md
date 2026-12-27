# Worked STEM Example: Exact Rational LP Primal-Dual Certificate + Mutation Controls

This self-contained folder demonstrates the full **OpenStriker** verification pattern on a concrete combinatorial optimization problem: proving the exact weighted fractional matching number $\nu_f(C_5, c) = 31/2$ on the 5-cycle $C_5$ with edge weights $c = (7, 5, 6, 5, 8)$.

## Why This Pattern Matters Across STEM
Every quantitative LP, SDP, flag-algebra, or branch-and-bound proof can be decoupled into:
1. An **untrusted numerical solver** (float C/Python/Gurobi) that finds a candidate solution, and
2. A **tiny trusted zero-float verifier** (`verify_dual.py`) that checks exact rational feasibility of the primal witness $x$ and dual certificate $y$ with zero floating-point arithmetic, zero `ast.Div` (`/`), and zero `assert` statements.

## Certificate Format
Write every number as a JSON integer or a string `p` or `p/q`, which is what `str(Fraction)` produces. The verifier rejects floats and duplicate keys anywhere in the file, including fields it does not use, so keep solver metadata such as `"solver_time": 0.25` in a separate file or store it as a string.

## Run All Checks Locally (Zero Dependencies)

```sh
# 1. Static AST audit + dual-mode (-I -B and -O) RLIMIT_AS replay
python3 ../../gates/zero_float_audit.py --replay verify_dual.py

# 2. Run the positive control, then 6/6 adversarial negative mutation controls (must reject 100% of broken certs)
python3 run_mutations.py

# 3. Run the unified multi-gate release preflight on this entire paper folder
python3 ../../tools/preflight_release.py .
```
