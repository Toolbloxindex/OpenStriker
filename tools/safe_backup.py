#!/usr/bin/env python3
"""Secret-Scanned Private Backup Utility for Autonomous Research Labs.

Copies high-value lab artifacts (source code, Lean 4 proofs, LaTeX manuscripts,
plans, audits) into a backup staging/Git repository while:
  - Skipping heavy regenerable caches (.lake, node_modules, __pycache__, .venv, .git)
  - Skipping credential/environment files (.env*, *.env, *.pem, *.key, id_rsa, id_ed25519)
  - Skipping SQLite databases and binary blobs larger than --max-mb (default 5 MB)
  - Running a mandatory pre-commit regex secret scanner that blocks on any hit
  - Refusing to run when two source files would land on the same backup path
  - Never copying the backup destination into itself

Safe by default: runs in --dry-run mode unless --execute is explicitly passed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

EXCLUDED_DIRS = {
    ".git",
    ".lake",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    ".pytest_cache",
    ".mypy_cache",
    "dist",
    "build",
}

EXCLUDED_FILE_PATTERNS = (
    re.compile(r"^\.env(?:rc|\..+)?$|\.env$", re.I),
    re.compile(r"\.(?:pem|key|p12|pfx|sqlite|sqlite3|db|db-wal|db-shm)$", re.I),
    re.compile(r"^id_(?:rsa|ed25519|ecdsa)(?:\.pub)?$"),
    re.compile(r"credentials.*\.json$", re.I),
)

SECRET_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("github_token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("openai_or_anthropic_key", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private_key_block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("bearer_jwt", re.compile(r"\bBearer\s+eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    (
        "hardcoded_secret_assign",
        re.compile(r"(?:API_KEY|ACCESS_TOKEN|SECRET_KEY|ZENODO_TOKEN)\s*=\s*['\"][A-Za-z0-9_./+-]{16,}['\"]"),
    ),
    (
        # Shell, dotenv, YAML, and JSON style: NAME=value, NAME: value, "NAME": "value".
        # Upper-case names, a digit in the value, and no space before an unquoted value
        # after "=" keep ordinary code such as `API_KEY = config.load_key` from matching.
        "env_style_secret",
        re.compile(
            r"(?:API_KEY|ACCESS_KEY|SECRET_KEY|SECRET|TOKEN|PASSWORD)"
            r"(?:=|['\"]?\s*:\s*|\s*=\s*(?=['\"]))"
            r"(['\"]?)(?=[A-Za-z_./+-]*[0-9])[A-Za-z0-9_./+=-]{16,}\1(?=[\s,;#}\])]|$)"
        ),
    ),
]


def is_excluded_file(name: str) -> bool:
    return any(pat.search(name) for pat in EXCLUDED_FILE_PATTERNS)


def scan_file_for_secrets(path: Path) -> List[Dict[str, Any]]:
    hits: List[Dict[str, Any]] = []
    try:
        raw = path.read_bytes()
    except OSError:
        return hits
    # Skip binary payloads containing NUL bytes
    if b"\x00" in raw[:8192]:
        return hits
    text = raw.decode("utf-8", errors="ignore")
    for lineno, line in enumerate(text.splitlines(), 1):
        for label, pat in SECRET_PATTERNS:
            if pat.search(line):
                hits.append({"file": str(path), "line": lineno, "rule": label})
    return hits


def collect_files(
    sources: List[Path],
    max_bytes: int,
    dest: Optional[Path] = None,
) -> Tuple[List[Tuple[Path, Path]], List[Dict[str, str]]]:
    """Return ([(src_file, rel_dest_path)], skipped_records), leaving out anything under dest."""
    selected: List[Tuple[Path, Path]] = []
    skipped: List[Dict[str, str]] = []

    for root in sources:
        if not root.exists():
            skipped.append({"path": str(root), "reason": "missing_source"})
            continue
        if root.is_file():
            if is_excluded_file(root.name):
                skipped.append({"path": str(root), "reason": "excluded_filename"})
                continue
            sz = root.stat().st_size
            if sz > max_bytes:
                skipped.append({"path": str(root), "reason": f"exceeds_max_bytes({sz})"})
                continue
            selected.append((root, Path(root.name)))
            continue

        top_name = root.name or "root"
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            if dest is not None and any(Path(dirpath) / d == dest for d in dirnames):
                dirnames.remove(dest.name)
                skipped.append({"path": str(dest), "reason": "backup_destination"})
            dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIRS and not (Path(dirpath) / d).is_symlink())
            for fn in sorted(filenames):
                fp = Path(dirpath) / fn
                if fp.is_symlink():
                    skipped.append({"path": str(fp), "reason": "symlink"})
                    continue
                if is_excluded_file(fn):
                    skipped.append({"path": str(fp), "reason": "excluded_filename"})
                    continue
                try:
                    sz = fp.stat().st_size
                except OSError:
                    continue
                if sz > max_bytes:
                    skipped.append({"path": str(fp), "reason": f"exceeds_max_bytes({sz})"})
                    continue
                rel = Path(top_name) / fp.relative_to(root)
                selected.append((fp, rel))
    return selected, skipped


def find_collisions(selected: List[Tuple[Path, Path]]) -> Dict[str, List[str]]:
    """Return backup paths that two or more different source files would overwrite."""
    by_dest: Dict[str, List[str]] = {}
    for src, rel in selected:
        owners = by_dest.setdefault(rel.as_posix(), [])
        if str(src) not in owners:
            owners.append(str(src))
    return {rel: owners for rel, owners in by_dest.items() if len(owners) > 1}


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Secret-scanned backup utility for autonomous research labs")
    p.add_argument("--source", action="append", required=True, help="Source directory or file to back up (repeatable)")
    p.add_argument("--dest", required=True, help="Destination backup directory (optionally a Git repo)")
    p.add_argument("--max-mb", type=float, default=5.0, help="Skip files larger than this size in MB (default: 5.0)")
    mode_group = p.add_mutually_exclusive_group()
    mode_group.add_argument("--dry-run", action="store_true", help="Scan and report without copying (default)")
    mode_group.add_argument("--execute", action="store_true", help="Actually copy files")
    p.add_argument("--git-commit", action="store_true", help="Stage and commit inside --dest if it is a Git repo")
    p.add_argument("--git-push", action="store_true", help="Push commit after --git-commit")
    p.add_argument("--json", action="store_true", help="Print machine-readable JSON summary")
    args = p.parse_args(argv)

    max_bytes = int(args.max_mb * 1024 * 1024)
    sources = [Path(s).resolve() for s in args.source]
    dest = Path(args.dest).resolve()

    if dest in sources:
        print(f"BLOCKED: --dest is also a --source: {dest}", file=sys.stderr)
        return 2

    selected, skipped = collect_files(sources, max_bytes, dest)

    # Mandatory secret scan BEFORE copying or committing anything!
    secret_hits: List[Dict[str, Any]] = []
    for src, _ in selected:
        secret_hits.extend(scan_file_for_secrets(src))

    if secret_hits:
        report = {
            "status": "BLOCKED_SECRET_DETECTED",
            "secret_hits": secret_hits,
            "files_selected": len(selected),
        }
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"BLOCKED: detected {len(secret_hits)} potential secret(s) before backup:", file=sys.stderr)
            for h in secret_hits[:20]:
                print(f"  - {h['file']}:{h['line']} [{h['rule']}]", file=sys.stderr)
        return 2

    collisions = find_collisions(selected)
    if collisions:
        if args.json:
            print(json.dumps({"status": "BLOCKED_NAME_COLLISION", "collisions": collisions}, indent=2))
        else:
            print(
                f"BLOCKED: {len(collisions)} backup path(s) would be written by more than one source file. "
                "Back up same-named folders to separate --dest directories:",
                file=sys.stderr,
            )
            for rel, owners in list(collisions.items())[:20]:
                print(f"  - {rel}: {', '.join(owners)}", file=sys.stderr)
        return 2

    copied = 0
    if args.execute:
        dest.mkdir(parents=True, exist_ok=True)
        for src, rel in selected:
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
            copied += 1

    git_status = "skipped"
    if args.execute and args.git_commit and (dest / ".git").exists():
        subprocess.run(["git", "-C", str(dest), "add", "-A"], check=True)
        diff = subprocess.run(["git", "-C", str(dest), "diff", "--cached", "--quiet"])
        if diff.returncode != 0:
            stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            subprocess.run(["git", "-C", str(dest), "commit", "-m", f"backup: {stamp}"], check=True)
            git_status = "committed"
            if args.git_push:
                subprocess.run(["git", "-C", str(dest), "push"], check=True)
                git_status = "pushed"
        else:
            git_status = "clean_no_changes"

    summary = {
        "status": "OK" if args.execute else "DRY_RUN_OK",
        "files_selected": len(selected),
        "files_copied": copied,
        "files_skipped": len(skipped),
        "secret_hits": 0,
        "git_status": git_status,
    }
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        mode = "EXECUTED" if args.execute else "DRY-RUN"
        print(
            f"[{mode}] selected={len(selected)} copied={copied} skipped={len(skipped)} "
            f"secrets=0 git={git_status}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
