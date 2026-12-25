#!/usr/bin/env python3
"""Immutable read-only (0444) SHA-256 input freezer for blind audits and model bakeoffs.

Before comparing two models or launching a cold-start blind referee, freeze all
prompt and manuscript inputs into a read-only bundle with cryptographic receipts
so no agent can modify or drift its reference inputs mid-run.

Usage:
    python3 tools/freeze_inputs.py freeze --dest ./frozen-T1 prompt.md paper.tex
    python3 tools/freeze_inputs.py verify ./frozen-T1
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path
from typing import List, Tuple


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def freeze_bundle(dest: Path, inputs: List[Path]) -> Path:
    """Copy inputs into dest as 0444 read-only files and write SHA256SUMS."""
    dest.mkdir(parents=True, exist_ok=True)
    hashes: List[str] = []
    seen_names: set[str] = set()

    for src in inputs:
        if not src.is_file():
            raise FileNotFoundError(f"Input file not found: {src}")
        name = src.name
        if name == "SHA256SUMS":
            raise ValueError("SHA256SUMS is reserved for the bundle manifest")
        if name in seen_names:
            raise ValueError(f"Duplicate input filename in bundle: {name}")
        seen_names.add(name)

        target = dest / name
        if target.exists():
            if sha256_file(target) != sha256_file(src):
                raise RuntimeError(f"Existing frozen file differs from source: {target}")
        else:
            shutil.copyfile(src, target)
            target.chmod(0o444)
        hashes.append(f"{sha256_file(target)}  {name}")

    manifest = dest / "SHA256SUMS"
    if manifest.exists():
        manifest.chmod(0o644)
    manifest.write_text("\n".join(hashes) + "\n", encoding="utf-8")
    manifest.chmod(0o444)
    return manifest


def verify_bundle(dest: Path) -> Tuple[int, List[str]]:
    """Verify every file recorded in dest/SHA256SUMS matches its digest and mode."""
    manifest = dest / "SHA256SUMS"
    if not manifest.is_file():
        return 0, [f"Missing SHA256SUMS manifest in {dest}"]

    checked = 0
    errors: List[str] = []
    listed = {"SHA256SUMS"}
    for raw in manifest.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2:
            errors.append(f"Malformed manifest line: {line}")
            continue
        expected, name = parts
        listed.add(name)
        target = dest / name
        if not target.is_file():
            errors.append(f"Missing frozen file: {name}")
            continue
        actual = sha256_file(target)
        if actual != expected:
            errors.append(f"Digest mismatch for {name}: expected {expected}, got {actual}")
            continue
        if target.stat().st_mode & 0o222:
            errors.append(f"Frozen file is writable (expected mode 0444): {name}")
            continue
        checked += 1
    for extra in sorted(p.name for p in dest.iterdir() if p.name not in listed):
        errors.append(f"File not listed in SHA256SUMS: {extra}")
    if not checked and not errors:
        errors.append("SHA256SUMS lists no files")
    return checked, errors


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Freeze and verify read-only (0444) SHA-256 input bundles.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_freeze = sub.add_parser("freeze", help="Copy files into a read-only frozen bundle with SHA256SUMS")
    p_freeze.add_argument("--dest", type=Path, required=True, help="Destination bundle directory")
    p_freeze.add_argument("inputs", nargs="+", type=Path, help="Input files to freeze")

    p_verify = sub.add_parser("verify", help="Verify an existing frozen bundle against SHA256SUMS")
    p_verify.add_argument("dest", type=Path, help="Frozen bundle directory")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "freeze":
            manifest = freeze_bundle(args.dest, args.inputs)
            print(f"[PASS] Froze {len(args.inputs)} file(s) -> {manifest}")
            return 0
        checked, errors = verify_bundle(args.dest)
        if errors:
            for err in errors:
                print(f"[FAIL] {err}", file=sys.stderr)
            return 1
        print(f"[PASS] Verified {checked} frozen file(s) in {args.dest}")
        return 0
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
