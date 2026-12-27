#!/usr/bin/env python3
"""Static AST and runtime zero-float auditor for Python mathematical certificate verifiers.

Enforces exact-arithmetic verification standards without third-party dependencies:
1. Static AST ban on:
   - float and complex literals (e.g. 0.5, 1e-6, 2j)
   - any use of `float` or `complex` names (including aliases like `f = float`)
   - true division '/' (ast.Div) and its function forms (`operator.truediv`, `__truediv__`);
     use fractions.Fraction, integer '//', or integer scaling
   - negative constant exponents (e.g. `2 ** -1` or two-argument `pow(2, -1)`); 3-argument modular `pow(a, -1, mod)` stays allowed
   - floating-point modules (math, cmath, numpy, scipy, mpmath, statistics, decimal unless allowed)
   - bare `assert` statements (which disappear under `python3 -O`; raise explicit errors instead)
2. Optional `--replay` mode:
   - Executes the verifier under BOTH `python3 -I -B` and `python3 -I -B -O`
   - Enforces a configurable POSIX RLIMIT_AS memory cap (default 240 MB)
   - Verifies both exit 0 and produce byte-identical stdout SHA-256 digests
   - If the verifier imports json, runs it once more and fails if JSON decoding yields a
     float. Pass `parse_float=Fraction` to json.load(s), or store numbers as "p/q" strings

A clean result means no forbidden float syntax was found and both replays agree. It is
not a proof that the verifier checks the right statement: that is what the mutation
controls and the blind re-implementation are for. Dynamic float production through
runtime-negative exponents (e.g. `2 ** k` for variable `k < 0`) or helpers imported
from another local file is not detected statically.

Exit status 0 if clean, 1 if any violation or replay failure occurs.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import resource
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_BANNED_MODULES = {
    "math",
    "cmath",
    "numpy",
    "scipy",
    "mpmath",
    "statistics",
}

TRUE_DIVISION_NAMES = {"truediv", "itruediv", "__truediv__", "__rtruediv__", "__itruediv__"}

# Runs a verifier as __main__ with json's default float parsing replaced by a hard exit, which
# the verifier cannot catch. An explicit parse_float / parse_constant argument is left alone.
JSON_FLOAT_EXIT = 97
JSON_FLOAT_GUARD = f"""
import json, os, runpy, sys
original_init = json.JSONDecoder.__init__
def reject(token):
    sys.stderr.write("JSON decoding produced a float from the number " + token[:60] + chr(10))
    sys.stderr.flush()
    os._exit({JSON_FLOAT_EXIT})
def guarded_init(self, **kwargs):
    for name in ("parse_float", "parse_constant"):
        if kwargs.get(name) is None:
            kwargs[name] = reject
    original_init(self, **kwargs)
json.JSONDecoder.__init__ = guarded_init
json._default_decoder = json.JSONDecoder()
runpy.run_path(sys.argv.pop(1), run_name="__main__")
"""

ALLOWED_MATH_EXACT = {"isqrt", "gcd", "lcm", "comb", "perm", "factorial", "prod"}


def _is_negative_constant(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value < 0
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        operand = node.operand
        return isinstance(operand, ast.Constant) and isinstance(operand.value, (int, float)) and not isinstance(operand.value, bool) and operand.value > 0
    return False


def audit_ast(
    path: Path,
    *,
    allow_decimal: bool = False,
    allow_asserts: bool = False,
) -> list[str]:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    errors: list[str] = []

    banned = set(DEFAULT_BANNED_MODULES)
    if not allow_decimal:
        banned.add("decimal")

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (float, complex)):
            errors.append(f"{path.name}:{node.lineno}: float literal forbidden ({node.value!r})")
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            errors.append(
                f"{path.name}:{node.lineno}: true division '/' (ast.Div) forbidden; "
                "use Fraction(a, b), integer '//', or exact integer cross-multiplication"
            )
        elif isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Div):
            errors.append(f"{path.name}:{node.lineno}: augmented true division '/=' forbidden")
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow) and _is_negative_constant(node.right):
            errors.append(
                f"{path.name}:{node.lineno}: negative exponent '**' produces float; use Fraction(1, base ** k)"
            )
        elif isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Pow) and _is_negative_constant(node.value):
            errors.append(f"{path.name}:{node.lineno}: negative augmented exponent '**=' produces float")
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "pow"
            and len(node.args) == 2
            and not node.keywords
            and _is_negative_constant(node.args[1])
        ):
            errors.append(
                f"{path.name}:{node.lineno}: two-argument pow() with negative exponent produces float; "
                "use Fraction(1, base ** k) or 3-argument modular pow(a, -1, mod)"
            )
        elif isinstance(node, ast.Name) and node.id in {"float", "complex"}:
            errors.append(f"{path.name}:{node.lineno}: reference to '{node.id}' forbidden in exact verifiers")
        elif isinstance(node, ast.Attribute) and node.attr in TRUE_DIVISION_NAMES:
            errors.append(f"{path.name}:{node.lineno}: true division through '{node.attr}' forbidden")
        elif isinstance(node, ast.Assert) and not allow_asserts:
            errors.append(
                f"{path.name}:{node.lineno}: bare `assert` forbidden (skipped under python3 -O); "
                "use explicit `if not cond: raise SystemExit(...)`"
            )
        elif isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in banned:
                    errors.append(f"{path.name}:{node.lineno}: banned floating-point import '{alias.name}'")
        elif isinstance(node, ast.ImportFrom) and node.module:
            root = node.module.split(".")[0]
            for alias in node.names:
                if alias.name in TRUE_DIVISION_NAMES or (root in {"operator", "_operator"} and alias.name == "*"):
                    errors.append(
                        f"{path.name}:{node.lineno}: 'from {node.module} import {alias.name}' forbidden "
                        "(gives access to true division)"
                    )
            if root == "math":
                for alias in node.names:
                    if alias.name not in ALLOWED_MATH_EXACT:
                        errors.append(
                            f"{path.name}:{node.lineno}: non-integer import 'from math import {alias.name}' forbidden "
                            f"(only exact integer helpers {sorted(ALLOWED_MATH_EXACT)} allowed)"
                        )
            elif root in banned:
                errors.append(f"{path.name}:{node.lineno}: banned floating-point import from '{node.module}'")

    return errors


def imports_json(path: Path) -> bool:
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
        if isinstance(node, ast.Import) and any(a.name.split(".")[0] == "json" for a in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "json":
            return True
    return False


def _set_mem_limit(limit_bytes: int):
    def _preexec():
        try:
            resource.setrlimit(resource.RLIMIT_AS, (limit_bytes, limit_bytes))
        except (ValueError, OSError):
            if sys.platform != "darwin":  # macOS does not support lowering RLIMIT_AS
                raise
    return _preexec


def replay_dual_mode(path: Path, *, mem_mb: int = 240, timeout: int = 120) -> tuple[bool, list[str]]:
    limit_bytes = mem_mb * 1024 * 1024
    notes: list[str] = []
    digests: list[str] = []
    if sys.platform == "darwin":
        notes.append("  NOTE: macOS does not enforce RLIMIT_AS; the memory cap was not applied")

    modes = [("normal", ["-I", "-B"]), ("optimized", ["-I", "-B", "-O"])]
    if imports_json(path):
        modes.append(("json-float-check", ["-I", "-B", "-c", JSON_FLOAT_GUARD]))

    for mode, flags in modes:
        t0 = time.monotonic()
        try:
            proc = subprocess.run(
                [sys.executable, *flags, str(path)],
                cwd=path.parent,
                capture_output=True,
                timeout=timeout,
                preexec_fn=_set_mem_limit(limit_bytes),
            )
        except subprocess.TimeoutExpired:
            notes.append(f"  ERROR: {mode} replay exceeded {timeout}s (raise --timeout if this is expected)")
            return False, notes
        elapsed = time.monotonic() - t0
        sha = hashlib.sha256(proc.stdout).hexdigest()
        notes.append(f"  [{mode}] exit={proc.returncode} time={elapsed:.2f}s stdout_sha256={sha[:16]}")
        if proc.returncode != 0:
            err_tail = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()[-5:]
            notes.append(f"  ERROR: {mode} replay failed: {' | '.join(err_tail)}")
            if mode == "json-float-check" and proc.returncode == JSON_FLOAT_EXIT:
                notes.append("  Pass parse_float=Fraction to json.load(s), or store the number as a \"p/q\" string.")
            return False, notes
        digests.append(sha)

    if digests[0] != digests[1]:
        notes.append(f"  ERROR: stdout mismatch between normal ({digests[0][:16]}) and -O ({digests[1][:16]})")
        return False, notes
    return True, notes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scripts", nargs="+", type=Path, help="Python verification script(s) to audit")
    ap.add_argument("--allow-decimal", action="store_true", help="Permit stdlib decimal module (use with explicit rounding only)")
    ap.add_argument("--allow-asserts", action="store_true", help="Permit bare assert statements")
    ap.add_argument("--replay", action="store_true", help="Execute under python3 -I -B and -O with RLIMIT_AS memory cap")
    ap.add_argument("--mem-mb", type=int, default=240, help="RLIMIT_AS cap in MiB for --replay (default: 240)")
    ap.add_argument("--timeout", type=int, default=120, help="Timeout per replay in seconds (default: 120)")
    args = ap.parse_args(argv)

    failed = 0
    for script in args.scripts:
        p = script.resolve()
        if not p.is_file():
            print(f"[MISS] {p}")
            failed += 1
            continue
        try:
            errors = audit_ast(p, allow_decimal=args.allow_decimal, allow_asserts=args.allow_asserts)
        except (SyntaxError, ValueError) as exc:
            errors = [f"{p.name}: cannot parse: {exc}"]
        if errors:
            print(f"[FAIL] {p} (ast_errors={len(errors)})")
            for e in errors:
                print(f"  ERROR: {e}")
            failed += 1
            continue

        if args.replay:
            ok, notes = replay_dual_mode(p, mem_mb=args.mem_mb, timeout=args.timeout)
            status = "PASS" if ok else "FAIL"
            print(f"[{status}] {p} (ast_errors=0, dual_replay={'ok' if ok else 'failed'})")
            for n in notes:
                print(n)
            if not ok:
                failed += 1
        else:
            print(f"[PASS] {p} (ast_errors=0)")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
