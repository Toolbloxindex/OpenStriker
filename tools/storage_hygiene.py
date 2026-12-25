#!/usr/bin/env python3
"""Safe scratch pruner and tmpfs / WSL2 sparse-disk hygiene helper.

Long autonomous research runs accumulate gigabytes of temporary build caches
and solver scratch, and on Linux / WSL2 hosts a RAM-backed `/tmp` tmpfs can
silently starve Lean 4 or SAT solvers of memory.

Read-only by default (`--dry-run`). Pass `--execute` to actually remove
disposable scratch subdirectories ONLY inside campaigns whose `PLAN.md`
declares `status: done` or `status: stopped`. Never follows symlinks and
strictly skips any `--protect` campaign slugs.

Usage:
    python3 tools/storage_hygiene.py --campaigns-dir ./campaigns --dry-run
    python3 tools/storage_hygiene.py --campaigns-dir ./campaigns --execute --fstrim
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

DEFAULT_SCRATCH_NAMES = (".scratch", ".work", "work", "scratch", "tmp")


def plan_status(plan_path: Path) -> str:
    """Extract lowercase `status:` field from the first 600 bytes of PLAN.md."""
    try:
        head = plan_path.read_text(encoding="utf-8", errors="ignore")[:600]
        for line in head.splitlines():
            if line.lower().startswith("status:"):
                return line.split(":", 1)[1].strip().lower()
    except OSError:
        pass
    return "unknown"


def dir_size_bytes(path: Path) -> int:
    total = 0
    for root, _dirs, files in os.walk(path, followlinks=False):
        for fname in files:
            fpath = Path(root) / fname
            try:
                if not fpath.is_symlink():
                    total += fpath.stat().st_size
            except OSError:
                pass
    return total


def fs_free_gib(path: Path) -> float:
    st = os.statvfs(path)
    return (st.f_bavail * st.f_frsize) / (1024 ** 3)


def scan_and_prune(
    campaigns_dir: Path,
    *,
    min_bytes: int = 50 * 1024 * 1024,
    protected: Set[str] | None = None,
    scratch_names: Tuple[str, ...] | List[str] = DEFAULT_SCRATCH_NAMES,
    execute: bool = False,
) -> Dict[str, Any]:
    """Find (and optionally prune) disposable scratch dirs in finished campaigns."""
    protected = protected or set()
    candidates: List[Dict[str, Any]] = []
    pruned_bytes = 0

    if campaigns_dir.is_dir():
        for plan in sorted(campaigns_dir.glob("*/PLAN.md")):
            camp = plan.parent
            slug = camp.name
            if slug in protected or camp.is_symlink():
                continue
            status = plan_status(plan)
            if status not in {"done", "stopped"}:
                continue
            for sub in scratch_names:
                sd = camp / sub
                if sd.is_dir() and not sd.is_symlink():
                    sz = dir_size_bytes(sd)
                    if sz >= min_bytes:
                        if execute:
                            shutil.rmtree(sd, ignore_errors=True)
                        candidates.append(
                            {
                                "slug": slug,
                                "status": status,
                                "path": str(sd),
                                "bytes": sz,
                                "removed": execute and not sd.exists(),
                            }
                        )
                        pruned_bytes += sz

    return {
        "campaigns_dir": str(campaigns_dir),
        "execute": execute,
        "candidate_count": len(candidates),
        "reclaimable_bytes": pruned_bytes,
        "candidates": candidates,
        "tmp_free_gib": round(fs_free_gib(Path("/tmp")), 2) if Path("/tmp").exists() else None,
        "var_tmp_free_gib": round(fs_free_gib(Path("/var/tmp")), 2) if Path("/var/tmp").exists() else None,
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Safe scratch pruner for finished autonomous research campaigns.")
    parser.add_argument("--campaigns-dir", type=Path, required=True, help="Root directory containing campaign folders with PLAN.md")
    parser.add_argument("--min-mb", type=float, default=50.0, help="Minimum scratch directory size in MiB to prune (default 50)")
    parser.add_argument("--protect", action="append", default=[], help="Campaign slug to never prune (repeatable)")
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--dry-run", action="store_true", help="List candidates without deleting anything (default)")
    mode_group.add_argument("--execute", action="store_true", help="Actually delete candidate scratch dirs")
    parser.add_argument("--fstrim", action="store_true", help="Run `fstrim -v /` after pruning (only with --execute)")
    args = parser.parse_args(argv)

    res = scan_and_prune(
        args.campaigns_dir,
        min_bytes=int(args.min_mb * 1024 * 1024),
        protected=set(args.protect),
        execute=args.execute,
    )
    mode = "EXECUTE" if args.execute else "DRY-RUN"
    print(
        f"[{mode}] candidates={res['candidate_count']} "
        f"reclaimable={res['reclaimable_bytes'] / (1024 ** 3):.2f} GiB "
        f"(/tmp free={res['tmp_free_gib']} GiB, /var/tmp free={res['var_tmp_free_gib']} GiB)"
    )
    for item in res["candidates"]:
        print(f"  - {item['path']} ({item['bytes'] / (1024 ** 2):.1f} MiB, status={item['status']})")
        if args.execute and not item["removed"]:
            print(f"    [WARN] could not fully remove {item['path']}", file=sys.stderr)

    if args.fstrim and args.execute:
        try:
            proc = subprocess.run(["fstrim", "-v", "/"], capture_output=True, text=True, timeout=180)
            msg = (proc.stdout or proc.stderr).strip()
            print(f"[fstrim] {msg}")
        except Exception as exc:
            print(f"[fstrim] skipped: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
