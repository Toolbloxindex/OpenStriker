#!/usr/bin/env python3
"""Zero-Token Baseline-Diffing Event Watcher for Unattended Research Lanes.

Polls local lane workspaces, mailbox directories, and optional health commands
without consuming a single LLM token while healthy. Saves a baseline snapshot on
first run so pre-existing issues never cause wake loops, and exits with code 10
(and a structured JSON alert) only when a NEW event occurs:
  - A harness.py / supervisor.py lane becomes candidate or blocked, or its candidate
    verification finishes (read from `<workspace>/.research/`; ordinary "continue"
    rounds stay quiet)
  - A lane that keeps its own `state.json` changes status
  - A new unread Markdown message arrives in a watched file_mailbox directory
  - An optional health-check command newly fails (non-zero exit)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

ALERT_EXIT_CODE = 10


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def harness_lane_state(workspace: Path) -> Optional[Dict[str, Any]]:
    """Read the latest checkpoint written by harness.py / supervisor.py, if any."""
    store = workspace / ".research"
    if not store.is_dir():
        return None
    rounds = sorted(store.glob("round-*.json"))
    if not rounds:
        return {"exists": True, "lane": "harness", "status": "awaiting_first_checkpoint", "round": 0}
    try:
        number = int(rounds[-1].stem.split("-")[1])
        lane: Dict[str, Any] = {
            "exists": True,
            "lane": "harness",
            "status": str(json.loads(rounds[-1].read_text(encoding="utf-8"))["status"]),
            "round": number,
        }
        receipt = store / "verification.json"
        if receipt.is_file():
            check = json.loads(receipt.read_text(encoding="utf-8"))
            if check["round"] == number and check["status"] != "check_started":
                lane["verification"] = check["status"]
        return lane
    except (OSError, ValueError, KeyError) as exc:
        return {"exists": True, "lane": "harness", "error": f"unreadable checkpoint: {exc!r}"}


def lane_changed(old: Dict[str, Any], new: Dict[str, Any]) -> bool:
    """True when a lane transition deserves a wake-up."""
    if new.get("lane") != "harness" or "error" in new:
        return new != old
    if new["status"] in ("continue", "awaiting_first_checkpoint"):
        return False
    keys = ("round", "status", "verification")
    return any(old.get(k) != new.get(k) for k in keys)


def snapshot_state(
    watch_dirs: List[Path],
    mailbox_dirs: List[Path],
    health_cmds: List[str],
    cmd_timeout: int = 30,
) -> Dict[str, Any]:
    lanes: Dict[str, Dict[str, Any]] = {}
    for wd in watch_dirs:
        if not wd.exists():
            lanes[str(wd)] = {"exists": False}
            continue
        state_file = wd / "state.json"
        if state_file.is_file():
            try:
                data = json.loads(state_file.read_text(encoding="utf-8"))
                lanes[str(wd)] = {
                    "exists": True,
                    "status": str(data.get("status", "")),
                    "round": data.get("round"),
                    "verified": data.get("verified"),
                }
            except Exception as exc:
                lanes[str(wd)] = {"exists": True, "error": f"invalid state.json: {exc}"}
        elif harness_lane_state(wd) is not None:
            lanes[str(wd)] = harness_lane_state(wd)
        else:
            # No known state format: watch the set of JSON files instead
            receipts = sorted(p.name for p in wd.glob("*.json"))
            lanes[str(wd)] = {"exists": True, "files": receipts}

    mailboxes: Dict[str, List[str]] = {}
    for mb in mailbox_dirs:
        if not mb.exists():
            mailboxes[str(mb)] = []
        else:
            unread = sorted(
                p.name for p in mb.iterdir()
                if p.is_file() and p.suffix == ".md" and not p.name.startswith(".")
            )
            mailboxes[str(mb)] = unread

    checks: Dict[str, Dict[str, Any]] = {}
    for idx, cmd in enumerate(health_cmds):
        key = f"cmd_{idx}:{cmd[:60]}"
        try:
            proc = subprocess.run(
                cmd,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=cmd_timeout,
            )
            checks[key] = {
                "ok": proc.returncode == 0,
                "returncode": proc.returncode,
                "tail": proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "",
            }
        except subprocess.TimeoutExpired:
            checks[key] = {"ok": False, "returncode": -1, "tail": f"timeout after {cmd_timeout}s"}

    return {"timestamp_utc": _utc_now(), "lanes": lanes, "mailboxes": mailboxes, "checks": checks}


def diff_snapshots(prev: Dict[str, Any], curr: Dict[str, Any]) -> List[Dict[str, Any]]:
    alerts: List[Dict[str, Any]] = []

    # 1. Lane state transitions (new failure, candidate, blocked, error, or new files)
    prev_lanes = prev.get("lanes", {})
    for k, v in curr.get("lanes", {}).items():
        old = prev_lanes.get(k)
        if old is None:
            continue
        if lane_changed(old, v):
            alerts.append({"kind": "lane_change", "target": k, "previous": old, "current": v})

    # 2. New unread mailbox messages
    prev_mb = prev.get("mailboxes", {})
    for k, files in curr.get("mailboxes", {}).items():
        old_set = set(prev_mb.get(k, []))
        new_msgs = [f for f in files if f not in old_set]
        if new_msgs:
            alerts.append({"kind": "mailbox_new", "target": k, "new_messages": new_msgs})

    # 3. Health-check transitions from ok -> failing (ignore already-known failures!)
    prev_checks = prev.get("checks", {})
    for k, v in curr.get("checks", {}).items():
        old = prev_checks.get(k, {"ok": True})
        if not v.get("ok") and old.get("ok", True):
            alerts.append({"kind": "health_failure", "target": k, "detail": v})

    return alerts


def load_state(path: Path) -> Optional[Dict[str, Any]]:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def save_state(path: Path, state: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Zero-token baseline-diffing lab watcher")
    p.add_argument("--watch-dir", action="append", default=[], help="Lane workspace dir to watch (repeatable)")
    p.add_argument("--mailbox", action="append", default=[], help="file_mailbox directory to watch (repeatable)")
    p.add_argument("--health-cmd", action="append", default=[], help="Shell health check command (repeatable)")
    p.add_argument("--state-file", required=True, help="JSON file storing last baseline snapshot")
    p.add_argument("--interval", type=int, default=60, help="Polling interval in seconds (ignored with --once)")
    p.add_argument("--once", action="store_true", help="Run a single poll/baseline pass and exit")
    p.add_argument("--timeout", type=int, default=30, help="Timeout per health command in seconds")
    args = p.parse_args(argv)

    watch_dirs = [Path(x) for x in args.watch_dir]
    mailbox_dirs = [Path(x) for x in args.mailbox]
    state_path = Path(args.state_file)

    while True:
        curr = snapshot_state(watch_dirs, mailbox_dirs, args.health_cmd, cmd_timeout=args.timeout)
        prev = load_state(state_path)
        if prev is None:
            save_state(state_path, curr)
            if args.once:
                print(json.dumps({"event": "baseline_initialized", "timestamp_utc": curr["timestamp_utc"]}))
                return 0
        else:
            alerts = diff_snapshots(prev, curr)
            save_state(state_path, curr)
            if alerts:
                print(
                    json.dumps(
                        {
                            "event": "LAB_WATCH_ALARM",
                            "timestamp_utc": curr["timestamp_utc"],
                            "alerts": alerts,
                        },
                        indent=2,
                    )
                )
                return ALERT_EXIT_CODE
            if args.once:
                print(json.dumps({"event": "healthy_no_changes", "timestamp_utc": curr["timestamp_utc"]}))
                return 0
        time.sleep(max(1, args.interval))


if __name__ == "__main__":
    raise SystemExit(main())
