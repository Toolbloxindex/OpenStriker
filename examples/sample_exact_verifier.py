#!/usr/bin/env python3
"""Minimal zero-float exact verifier passing gates/zero_float_audit.py --replay."""

from fractions import Fraction


def verify() -> None:
    checked = 0
    for n in range(1000):
        lhs = (n + 1) * (n + 1) - n * n
        rhs = 2 * n + 1
        if lhs != rhs:
            raise SystemExit(f"Identity failed at n={n}: {lhs} != {rhs}")
        checked += 1

    # Demonstrate exact rational check using Fraction (zero float, zero '/')
    harmonic_4 = Fraction(1, 1) + Fraction(1, 2) + Fraction(1, 3) + Fraction(1, 4)
    if harmonic_4 != Fraction(25, 12):
        raise SystemExit(f"Exact Fraction check failed: {harmonic_4}")

    print(f"PASS: verified {checked} integer identities and exact Fraction check ({harmonic_4}).")


if __name__ == "__main__":
    verify()
