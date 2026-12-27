#!/usr/bin/env python3
"""Zero-float exact rational primal-dual LP certificate verifier.

Proves both lower bound (primal feasibility) and upper bound (weak LP duality)
in exact fractions.Fraction arithmetic with zero floats, zero `/` true division,
and zero `assert` statements.

Usage:
    python3 verify_dual.py [certificate.json]
"""

from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import re
import sys
from typing import List


RATIONAL = re.compile(r"-?[0-9]+(?:/0*[1-9][0-9]*)?")


def reject_inexact_token(token: str):
    raise ValueError(f"Not an exact number: {token}. Use an integer or a string p/q")


def reject_duplicate_keys(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return data


def parse_rational(item) -> Fraction:
    # type() instead of isinstance(): bool is a subclass of int.
    if type(item) is int or (type(item) is str and RATIONAL.fullmatch(item)):
        return Fraction(item)
    raise ValueError(f"Not an exact number: {item!r}. Use an integer or a string p/q")


def parse_vec(raw: List[str], label: str) -> List[Fraction]:
    if not isinstance(raw, list) or not raw:
        raise ValueError(f"{label} must be a non-empty list of rational strings")
    return [parse_rational(item) for item in raw]


def verify_certificate(cert_path: Path) -> Fraction:
    data = json.loads(
        cert_path.read_text(encoding="utf-8"),
        parse_float=reject_inexact_token,
        parse_constant=reject_inexact_token,
        object_pairs_hook=reject_duplicate_keys,
    )
    A_raw = data["A"]
    b = parse_vec(data["b"], "b")
    c = parse_vec(data["c"], "c")
    x = parse_vec(data["primal_x"], "primal_x")
    y = parse_vec(data["dual_y"], "dual_y")
    claimed = parse_rational(data["claimed_optimum"])

    m = len(b)
    n = len(c)
    if len(A_raw) != m or len(y) != m or len(x) != n:
        raise ValueError("Dimension mismatch between A, b, c, primal_x, and dual_y")

    A: List[List[Fraction]] = []
    for i, row in enumerate(A_raw):
        parsed_row = parse_vec(row, f"A[{i}]")
        if len(parsed_row) != n:
            raise ValueError(f"Row {i} length {len(parsed_row)} != {n}")
        A.append(parsed_row)

    # 1. Verify primal non-negativity (x >= 0) and feasibility (A x <= b)
    for j, xj in enumerate(x):
        if xj < 0:
            raise ValueError(f"Primal violation: x[{j}] = {xj} < 0")
    for i in range(m):
        lhs = sum((A[i][j] * x[j] for j in range(n)), Fraction(0))
        if lhs > b[i]:
            raise ValueError(f"Primal constraint {i} violated: {lhs} > {b[i]}")
    primal_val = sum((c[j] * x[j] for j in range(n)), Fraction(0))

    # 2. Verify dual non-negativity (y >= 0) and feasibility (A^T y >= c)
    for i, yi in enumerate(y):
        if yi < 0:
            raise ValueError(f"Dual violation: y[{i}] = {yi} < 0")
    for j in range(n):
        lhs = sum((A[i][j] * y[i] for i in range(m)), Fraction(0))
        if lhs < c[j]:
            raise ValueError(f"Dual constraint {j} violated: {lhs} < {c[j]}")
    dual_val = sum((b[i] * y[i] for i in range(m)), Fraction(0))

    # 3. Verify weak duality closure and exact match with claimed optimum
    if primal_val > dual_val:
        raise ValueError(f"Impossible duality inversion: {primal_val} > {dual_val}")
    if primal_val != claimed or dual_val != claimed:
        raise ValueError(
            f"Optimum mismatch: primal={primal_val}, dual={dual_val}, claimed={claimed}"
        )
    return claimed


def main() -> int:
    default_cert = Path(__file__).resolve().parent.joinpath("certificate.json")
    cert_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_cert
    try:
        opt = verify_certificate(cert_path)
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(f"VERIFIED EXACT OPTIMUM: {opt} (primal == dual == {opt}, gap = 0)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
