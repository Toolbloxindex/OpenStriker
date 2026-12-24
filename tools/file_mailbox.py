#!/usr/bin/env python3
"""Atomic flock-locked Markdown mailbox for asynchronous two-lead handoffs.

Allows a strategic Principal / Co-Lead agent (or human operator) and an
unattended Research Coordinator to exchange durable Markdown notes without
race conditions, partial writes, or message loss.

Usage:
    python3 tools/file_mailbox.py send ./mailbox "Pause lane B; prioritize Lean 4."
    python3 tools/file_mailbox.py unread ./mailbox
    python3 tools/file_mailbox.py mark-read ./mailbox 20261224T140000000000Z-1.md
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import fcntl
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import List, Tuple

NAME_RE = re.compile(r"[0-9]{8}T[0-9]{12}Z-[1-9][0-9]*\.md")


def send_message(
    text: str,
    directory: Path,
    *,
    when: datetime | None = None,
    number: int | None = None,
) -> Path:
    """Atomically write a timestamped Markdown message under an exclusive flock."""
    if not text.strip():
        raise ValueError("message text is empty")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    stamp = (when or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%S%fZ")
    with (directory / ".lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        slot = number or 1
        path = directory / f"{stamp}-{slot}.md"
        if number is None:
            while path.exists() or (directory / "read" / path.name).exists():
                slot += 1
                path = directory / f"{stamp}-{slot}.md"
        if not path.exists():
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=directory, delete=False
            ) as handle:
                scratch = Path(handle.name)
                try:
                    handle.write(text.rstrip("\n") + "\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                    scratch.replace(path)
                finally:
                    scratch.unlink(missing_ok=True)
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return path


def read_unread(directory: Path) -> List[Tuple[str, str]]:
    """Return ordered `(filename, body)` tuples for all unread mailbox entries."""
    if not directory.exists():
        return []
    with (directory / ".lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_SH)
        entries = [
            p
            for p in directory.iterdir()
            if NAME_RE.fullmatch(p.name) and not p.is_symlink() and p.is_file()
        ]
        entries.sort(key=lambda p: (p.name.partition("-")[0], len(p.name), p.name))
        return [(p.name, p.read_text(encoding="utf-8")) for p in entries]


def prepend_messages(prompt_text: str, messages: List[Tuple[str, str]], sender_label: str = "Co-Lead") -> str:
    """Prepend unread mailbox messages cleanly above an agent prompt."""
    if not messages:
        return prompt_text
    section = "\n\n".join(
        f"### {name.removesuffix('.md')}\n\n{body.strip()}" for name, body in messages
    )
    return f"## Unread Messages from {sender_label}\n\n{section}\n\n---\n\n{prompt_text}"


def mark_read(directory: Path, names: List[str]) -> int:
    """Move processed mailbox messages atomically into `directory/read/`."""
    if not names:
        return 0
    archive = directory / "read"
    archive.mkdir(mode=0o700, exist_ok=True)
    moved = 0
    with (directory / ".lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for name in names:
            if not NAME_RE.fullmatch(name):
                raise ValueError(f"invalid mailbox filename: {name}")
            path = directory / name
            if path.exists():
                path.replace(archive / name)
                moved += 1
    return moved


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Atomic flock-locked Markdown mailbox for async agent handoffs.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_send = sub.add_parser("send", help="Queue a new Markdown message")
    p_send.add_argument("directory", type=Path)
    p_send.add_argument("text", nargs="?", help="Message text (or pass --file)")
    p_send.add_argument("-f", "--file", type=Path, default=None)

    p_unread = sub.add_parser("unread", help="List and print unread messages")
    p_unread.add_argument("directory", type=Path)

    p_mark = sub.add_parser("mark-read", help="Archive processed message filenames")
    p_mark.add_argument("directory", type=Path)
    p_mark.add_argument("names", nargs="+")

    args = parser.parse_args(argv)
    os.umask(0o077)
    try:
        if args.cmd == "send":
            text = args.file.read_text(encoding="utf-8") if args.file else (args.text or "")
            path = send_message(text, args.directory)
            print(path)
            return 0
        if args.cmd == "unread":
            msgs = read_unread(args.directory)
            for name, body in msgs:
                print(f"=== {name} ===\n{body.rstrip()}\n")
            print(f"Total unread: {len(msgs)}")
            return 0
        moved = mark_read(args.directory, args.names)
        print(f"Archived {moved} message(s).")
        return 0
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
