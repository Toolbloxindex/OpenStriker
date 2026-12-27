#!/usr/bin/env python3
"""Adversarial negative mutation control suite for verify_dual.py.

Demonstrates the Hostile Striker requirement: construct corrupted certificates
across distinct failure modes and confirm the verifier rejects 100% of them. The
unmodified certificate must pass first: a verifier that rejects everything proves nothing.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CERT_PATH = HERE / "certificate.json"
VERIFIER = HERE / "verify_dual.py"


def build_mutations(base: dict) -> list[tuple[str, dict]]:
    muts: list[tuple[str, dict]] = []

    # 1. Tighten claimed optimum slightly below true value
    m1 = copy.deepcopy(base)
    m1["claimed_optimum"] = "30999/2000"
    muts.append(("tighten_claimed_optimum", m1))

    # 2. Negative dual weight
    m2 = copy.deepcopy(base)
    m2["dual_y"][1] = "-1/2"
    muts.append(("negative_dual_weight", m2))

    # 3. Perturb one dual entry below feasibility (A^T y >= c fails)
    m3 = copy.deepcopy(base)
    m3["dual_y"][0] = "10/2"
    muts.append(("dual_infeasible_row", m3))

    # 4. Infeasible primal entry (A x <= b fails)
    m4 = copy.deepcopy(base)
    m4["primal_x"][0] = "2/3"
    muts.append(("primal_infeasible_row", m4))

    # 5. Negative primal entry
    m5 = copy.deepcopy(base)
    m5["primal_x"][4] = "-1/2"
    muts.append(("negative_primal_weight", m5))

    # 6. Dropped constraint row (dimension mismatch)
    m6 = copy.deepcopy(base)
    m6["A"].pop()
    muts.append(("dropped_constraint_row", m6))

    return muts


def run_verifier(directory: str, name: str, cert: dict) -> subprocess.CompletedProcess:
    path = Path(directory) / f"{name}.json"
    path.write_text(json.dumps(cert), encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-I", "-B", "-O", str(VERIFIER), str(path)],
        capture_output=True,
        text=True,
    )


def main() -> int:
    base = json.loads(CERT_PATH.read_text(encoding="utf-8"))
    mutations = build_mutations(base)
    rejected = 0

    with tempfile.TemporaryDirectory() as tmp:
        control = run_verifier(tmp, "unmodified_certificate", base)
        if control.returncode != 0:
            print(
                f"Positive control failed: the verifier rejected the valid certificate: {control.stderr.strip()}",
                file=sys.stderr,
            )
            return 1
        print("  [ACCEPTED] unmodified_certificate (positive control)")

        for name, mutated in mutations:
            proc = run_verifier(tmp, name, mutated)
            if proc.returncode != 0:
                rejected += 1
                print(f"  [CAUGHT] {name}: {proc.stderr.strip()}")
            else:
                print(f"  [MISSED] {name}: verifier wrongly accepted corrupted certificate!", file=sys.stderr)

    print(f"\nMutation summary: {rejected}/{len(mutations)} invalid certificates rejected.")
    return 0 if rejected == len(mutations) else 1


if __name__ == "__main__":
    raise SystemExit(main())
