#!/usr/bin/env python3
"""Production Operations, Quota, and Output-Collapse Alarm Engine.

Zero-dependency server-side alarm evaluator distilled from OpenStriker's
production incident stack (episode cooldown deduplication, watch.ack glob
suppression, host memory/disk/heartbeat checks, quota-floor episodes, and
output-drop / lane-waste / supply-exhausted production checks).

Exits with code 0 when healthy (or all active alarms are within cooldown or
acknowledged), and exits with code 10 with a structured JSON payload on stdout
whenever one or more new or repeat-due alarms fire.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import fnmatch
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

ALERT_EXIT_CODE = 10
HOUR = 3600.0
BUCKET_6H = 6.0 * HOUR
WINDOW_3D = 72.0 * HOUR
WINDOW_12H = 12.0 * HOUR
WINDOW_3H = 3.0 * HOUR


def _utc_iso(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).isoformat(timespec="seconds")


def parse_timestamp(value: Any) -> Optional[float]:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return float(text)
        except ValueError:
            pass
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            parsed = dt.datetime.fromisoformat(text)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=dt.timezone.utc)
            return parsed.timestamp()
        except ValueError:
            return None
    return None


def parse_meminfo_available_gib(meminfo_text: str) -> Optional[float]:
    for line in meminfo_text.splitlines():
        if line.startswith("MemAvailable:"):
            parts = line.split()
            if len(parts) >= 2:
                try:
                    kb = float(parts[1])
                    return kb / (1024.0 * 1024.0)
                except ValueError:
                    return None
    return None


def read_mem_available_gib(proc_meminfo: Path = Path("/proc/meminfo")) -> Optional[float]:
    if not proc_meminfo.is_file():
        return None
    try:
        return parse_meminfo_available_gib(proc_meminfo.read_text(encoding="utf-8", errors="ignore"))
    except OSError:
        return None


def load_acks(ack_path: Optional[Path]) -> List[str]:
    if not ack_path or not ack_path.is_file():
        return []
    out: List[str] = []
    for raw in ack_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def is_acked(alarm_key: str, acks: Sequence[str]) -> bool:
    for pattern in acks:
        if "*" in pattern or "?" in pattern or "[" in pattern:
            if fnmatch.fnmatchcase(alarm_key, pattern):
                return True
        elif alarm_key.startswith(pattern):
            return True
    return False


def check_heartbeats(paths: Sequence[Path], max_age_s: float, now: float) -> Dict[str, Dict[str, Any]]:
    found: Dict[str, Dict[str, Any]] = {}
    for hb in paths:
        label = hb.name or str(hb)
        if not hb.exists():
            found[f"heartbeat_missing:{label}"] = {
                "level": "error",
                "message": f"Heartbeat file missing: {hb}",
            }
            continue
        try:
            age = max(0.0, now - hb.stat().st_mtime)
        except OSError as exc:
            found[f"heartbeat_missing:{label}"] = {
                "level": "error",
                "message": f"Could not stat heartbeat {hb}: {exc}",
            }
            continue
        if age > max_age_s:
            found[f"heartbeat_stale:{label}"] = {
                "level": "error",
                "message": f"Heartbeat {label} is {age / 60.0:.1f} min old (limit {max_age_s / 60.0:.1f} min)",
            }
    return found


def check_disk(paths: Sequence[Path], min_disk_gib: float) -> Dict[str, Dict[str, Any]]:
    found: Dict[str, Dict[str, Any]] = {}
    for dp in paths:
        if not dp.exists():
            continue
        free_gib = shutil.disk_usage(dp).free / float(1024**3)
        if free_gib < min_disk_gib:
            found[f"disk_low:{dp}"] = {
                "level": "error",
                "message": f"{free_gib:.2f} GiB free on {dp} (below {min_disk_gib:.1f} GiB floor)",
            }
    return found


def check_memory(min_mem_gib: float, proc_meminfo: Path = Path("/proc/meminfo")) -> Dict[str, Dict[str, Any]]:
    if min_mem_gib <= 0:
        return {}
    avail = read_mem_available_gib(proc_meminfo)
    if avail is None:
        return {}
    if avail < min_mem_gib:
        return {
            "memory_low:host": {
                "level": "error",
                "message": f"Host MemAvailable is {avail:.2f} GiB (below {min_mem_gib:.1f} GiB floor)",
            }
        }
    return {}


def check_quota(quota_path: Optional[Path], floor_pct: float) -> Tuple[Dict[str, Dict[str, Any]], Optional[float]]:
    if not quota_path:
        return {}, None
    if not quota_path.is_file():
        return {
            "quota_missing": {
                "level": "warn",
                "message": f"Quota file missing: {quota_path}",
            }
        }, None
    try:
        data = json.loads(quota_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {
            "quota_unreadable": {
                "level": "warn",
                "message": f"Could not parse quota file {quota_path}: {exc}",
            }
        }, None

    if not isinstance(data, dict):
        data = {}
    levels: List[float] = []
    if isinstance(data.get("windows"), list):
        for w in data["windows"]:
            if isinstance(w, dict):
                rem = w.get("remaining")
                if isinstance(rem, (int, float)) and not isinstance(rem, bool) and 0 <= rem <= 100:
                    levels.append(float(rem))
    elif isinstance(data.get("remaining_pct"), (int, float)) and not isinstance(data.get("remaining_pct"), bool):
        levels.append(float(data["remaining_pct"]))

    if not levels:
        return {
            "quota_unreadable": {
                "level": "warn",
                "message": f"No usable remaining percentage in quota file {quota_path}",
            }
        }, None

    limiting = min(levels)
    if limiting <= floor_pct:
        return {
            "quota_low": {
                "level": "error",
                "message": f"Limiting quota window at {limiting:g}% (<= {floor_pct:g}% floor)",
            }
        }, limiting
    return {}, limiting


def check_systemd_units(globs: Sequence[str], scope: str = "system") -> Dict[str, Dict[str, Any]]:
    found: Dict[str, Dict[str, Any]] = {}
    for pattern in globs:
        try:
            proc = subprocess.run(
                ["systemctl", f"--{scope}", "list-units", "--failed", "--plain", "--no-legend", pattern],
                capture_output=True,
                text=True,
                timeout=15,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        for line in proc.stdout.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            unit = stripped.split()[0]
            found[f"unit_failed:{unit}"] = {
                "level": "error",
                "message": stripped[:180],
            }
    return found


def load_ledger(ledger_path: Optional[Path]) -> List[Dict[str, Any]]:
    if not ledger_path or not ledger_path.is_file():
        return []
    events: List[Dict[str, Any]] = []
    for line in ledger_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        ts = parse_timestamp(obj.get("at") or obj.get("timestamp"))
        if ts is None:
            continue
        item = dict(obj)
        item["_ts"] = ts
        events.append(item)
    events.sort(key=lambda x: x["_ts"])
    return events


def evaluate_production_ledger(
    events: Sequence[Dict[str, Any]],
    now: float,
    *,
    min_median_for_drop: float = 5.0,
    waste_hours_zero_win: float = 10.0,
    waste_ratio_multiplier: float = 3.0,
    idle_stall_minutes: float = 30.0,
    quota_above_floor: bool = True,
) -> Dict[str, Dict[str, Any]]:
    """Evaluate production-drop, lane-waste, supply, and idle alarms."""
    normalized: List[Dict[str, Any]] = []
    for raw in events:
        if "_ts" in raw and isinstance(raw["_ts"], (int, float)):
            normalized.append(raw)
        else:
            ts = parse_timestamp(raw.get("at") or raw.get("timestamp"))
            if ts is not None:
                item = dict(raw)
                item["_ts"] = ts
                normalized.append(item)
    if not normalized:
        return {}
    normalized.sort(key=lambda x: x["_ts"])
    events = normalized

    found: Dict[str, Dict[str, Any]] = {}

    # 1. Build 12 trailing 6h buckets covering [now - 72h, now]
    wins = [e for e in events if e.get("kind") == "win"]
    runs = [e for e in events if e.get("kind") == "run"]
    pools = [e for e in events if e.get("kind") == "pool"]

    bucket_counts: List[int] = [0] * 12
    for e in wins:
        age = now - e["_ts"]
        if 0.0 <= age < WINDOW_3D:
            idx = int(age // BUCKET_6H)  # 0 = most recent 6h, 1 = previous 6h
            if 0 <= idx < 12:
                bucket_counts[idx] += int(e.get("count", 1))

    # Trailing baseline uses buckets 2..11 (prior 60h before the last two 6h buckets)
    baseline_buckets = bucket_counts[2:]
    median_6h = float(statistics.median(baseline_buckets)) if baseline_buckets else 0.0
    latest_6h = bucket_counts[0]
    prev_6h = bucket_counts[1]

    # Active workers from latest pool snapshot (if present)
    latest_pool = pools[-1] if pools else None
    running_workers = int(latest_pool.get("running", 0)) if latest_pool else 0
    eligible_pool = latest_pool.get("eligible") if latest_pool else None

    # 1a. Output collapse (the median guard keeps low-volume labs from false alarms)
    wins_last_3h = sum(int(e.get("count", 1)) for e in wins if 0.0 <= now - e["_ts"] <= WINDOW_3H)
    if running_workers >= 4 and wins_last_3h == 0:
        found["production_drop:zero_in_3h"] = {
            "level": "error",
            "message": f"0 verified wins in last 3h while {running_workers} workers are active",
        }
    elif median_6h >= min_median_for_drop:
        if latest_6h < 0.30 * median_6h and prev_6h < 0.30 * median_6h:
            found["production_drop:below_30pct"] = {
                "level": "error",
                "message": (
                    f"Verified output collapsed: last two 6h buckets {prev_6h}, {latest_6h} "
                    f"(< 30% of trailing 6h median {median_6h:.1f})"
                ),
            }
        elif latest_6h < 0.50 * median_6h:
            found["production_low:below_50pct"] = {
                "level": "warn",
                "message": (
                    f"Verified output low: latest 6h bucket {latest_6h} "
                    f"(< 50% of trailing 6h median {median_6h:.1f})"
                ),
            }

    # 1b. Lane waste over last 12h vs trailing 3-day worker-hours per win
    lane_hours_12h: Dict[str, float] = {}
    lane_wins_12h: Dict[str, int] = {}
    lane_hours_3d: Dict[str, float] = {}
    lane_wins_3d: Dict[str, int] = {}

    for e in runs:
        lane = str(e.get("lane", "default"))
        hrs = float(e.get("worker_hours", 0.0))
        age = now - e["_ts"]
        if 0.0 <= age <= WINDOW_3D:
            lane_hours_3d[lane] = lane_hours_3d.get(lane, 0.0) + hrs
            if age <= WINDOW_12H:
                lane_hours_12h[lane] = lane_hours_12h.get(lane, 0.0) + hrs

    for e in wins:
        lane = str(e.get("lane", "default"))
        cnt = int(e.get("count", 1))
        age = now - e["_ts"]
        if 0.0 <= age <= WINDOW_3D:
            lane_wins_3d[lane] = lane_wins_3d.get(lane, 0) + cnt
            if age <= WINDOW_12H:
                lane_wins_12h[lane] = lane_wins_12h.get(lane, 0) + cnt

    for lane, hrs_12h in sorted(lane_hours_12h.items()):
        w_12h = lane_wins_12h.get(lane, 0)
        if w_12h == 0 and hrs_12h >= waste_hours_zero_win:
            found[f"lane_waste:{lane}"] = {
                "level": "error",
                "message": f"Lane '{lane}' spent {hrs_12h:.1f} worker-h in last 12h with 0 verified wins",
            }
        elif w_12h > 0:
            w_3d = lane_wins_3d.get(lane, 0)
            h_3d = lane_hours_3d.get(lane, 0.0)
            if w_3d >= 2 and h_3d > 0:
                avg_hpw = h_3d / float(w_3d)
                recent_hpw = hrs_12h / float(w_12h)
                if recent_hpw > waste_ratio_multiplier * avg_hpw:
                    found[f"lane_waste:{lane}"] = {
                        "level": "error",
                        "message": (
                            f"Lane '{lane}' cost {recent_hpw:.1f} worker-h/win in last 12h "
                            f"(> {waste_ratio_multiplier:g}x trailing average {avg_hpw:.1f})"
                        ),
                    }

    # 1c. Supply exhausted & idle stall
    if latest_pool is not None:
        if eligible_pool == 0 and running_workers == 0:
            found["supply_exhausted"] = {
                "level": "error",
                "message": "Problem pool reports 0 eligible targets and 0 running workers",
            }
        elif running_workers == 0 and quota_above_floor:
            activity = [e["_ts"] for e in events if e.get("kind") in ("win", "run")]
            if activity and (now - max(activity)) > idle_stall_minutes * 60.0:
                idle_m = (now - max(activity)) / 60.0
                found["idle_stall"] = {
                    "level": "warn",
                    "message": f"0 workers running and no lane activity for {idle_m:.0f} min while quota is healthy",
                }

    return found


def reconcile_episodes(
    state: Dict[str, Any],
    current_alarms: Dict[str, Dict[str, Any]],
    now: float,
    *,
    repeat_seconds: float,
    acks: Sequence[str] = (),
) -> Tuple[List[Dict[str, Any]], List[str], Dict[str, Any]]:
    """Apply watch.ack filtering, cooldown deduplication, and recovery clearing."""
    prev_episodes: Dict[str, float] = dict(state.get("episodes", {}))
    next_episodes: Dict[str, float] = {}
    fired: List[Dict[str, Any]] = []

    active_unacked = {k: v for k, v in current_alarms.items() if not is_acked(k, acks)}

    for key, info in sorted(active_unacked.items()):
        last_sent = prev_episodes.get(key)
        if last_sent is None or (now - last_sent) >= repeat_seconds:
            fired.append(
                {
                    "key": key,
                    "level": info.get("level", "error"),
                    "message": info.get("message", ""),
                    "repeat": last_sent is not None,
                }
            )
            next_episodes[key] = now
        else:
            next_episodes[key] = last_sent

    recovered = sorted(k for k in prev_episodes if k not in active_unacked)
    new_state = dict(state)
    new_state["updated_at"] = _utc_iso(now)
    new_state["episodes"] = next_episodes
    return fired, recovered, new_state


def deliver_notifications(
    payload: Dict[str, Any],
    *,
    webhook_url: Optional[str] = None,
    notify_cmd: Optional[str] = None,
    timeout: int = 15,
) -> List[str]:
    errors: List[str] = []
    summary = "\n".join(f"[{a.get('level')}] {a.get('key')}: {a.get('message')}" for a in payload.get("fired", []))
    # Slack reads "text" and Discord reads "content" (2,000 character limit).
    body = json.dumps({**payload, "text": summary, "content": summary[:1900]}, indent=2).encode("utf-8")

    if webhook_url:
        req = urllib.request.Request(
            webhook_url,
            data=body,
            headers={"Content-Type": "application/json", "User-Agent": "OpenStriker-Alarms/1.0"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout):
                pass
        except Exception as exc:
            errors.append(f"webhook failed: {exc}")

    if notify_cmd:
        try:
            proc = subprocess.run(
                notify_cmd,
                shell=True,
                input=body.decode("utf-8"),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=timeout,
            )
            if proc.returncode != 0:
                errors.append(f"notify-cmd exited {proc.returncode}: {proc.stderr.strip()[:160]}")
        except Exception as exc:
            errors.append(f"notify-cmd failed: {exc}")

    return errors


def run_check(args: argparse.Namespace, now: Optional[float] = None) -> int:
    ts = time.time() if now is None else now
    state_path = Path(args.state_file)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = state_path.with_suffix(state_path.suffix + ".lock")

    with lock_path.open("a", encoding="utf-8") as lock_fh:
        fcntl.flock(lock_fh, fcntl.LOCK_EX)
        if state_path.is_file():
            try:
                state = json.loads(state_path.read_text(encoding="utf-8"))
            except ValueError:
                state = {}
        else:
            state = {}

        acks = load_acks(Path(args.ack_file) if args.ack_file else None)
        current: Dict[str, Dict[str, Any]] = {}
        current.update(check_heartbeats([Path(p) for p in args.heartbeat], args.max_heartbeat_age, ts))
        current.update(check_disk([Path(p) for p in args.disk_path], args.min_disk_gib))
        current.update(check_memory(args.min_mem_gib, Path(args.proc_meminfo)))
        quota_alarms, limiting_quota = check_quota(
            Path(args.quota_json) if args.quota_json else None, args.quota_floor
        )
        current.update(quota_alarms)
        if args.systemd_glob:
            current.update(check_systemd_units(args.systemd_glob, args.systemd_scope))
        if args.ledger:
            if not Path(args.ledger).is_file():
                current["ledger_missing"] = {
                    "level": "warn",
                    "message": f"Production ledger missing: {args.ledger}",
                }
            events = load_ledger(Path(args.ledger))
            current.update(
                evaluate_production_ledger(
                    events,
                    ts,
                    min_median_for_drop=args.min_median,
                    waste_hours_zero_win=args.waste_hours,
                    idle_stall_minutes=args.idle_minutes,
                    quota_above_floor=(limiting_quota is None or limiting_quota > args.quota_floor),
                )
            )

        # Baseline initialization suppresses pre-existing issues on very first run unless --no-baseline
        if not state.get("initialized") and not args.no_baseline:
            init_episodes = {k: ts for k in current if not is_acked(k, acks)}
            new_state = {
                "initialized": True,
                "updated_at": _utc_iso(ts),
                "episodes": init_episodes,
            }
            tmp = state_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(new_state, indent=2) + "\n", encoding="utf-8")
            tmp.replace(state_path)
            print(
                json.dumps(
                    {
                        "event": "baseline_initialized",
                        "timestamp_utc": _utc_iso(ts),
                        "suppressed_active": sorted(init_episodes.keys()),
                    },
                    indent=2,
                )
            )
            return 0

        fired, recovered, new_state = reconcile_episodes(
            state,
            current,
            ts,
            repeat_seconds=args.repeat_hours * HOUR,
            acks=acks,
        )
        payload: Dict[str, Any] = {
            "event": "OPS_ALARM" if fired else "healthy",
            "timestamp_utc": _utc_iso(ts),
            "fired": fired,
            "recovered": recovered,
            "active_count": len(new_state["episodes"]),
        }

        if fired:
            delivery_errors = deliver_notifications(
                payload, webhook_url=args.webhook, notify_cmd=args.notify_cmd
            )
            if delivery_errors:
                payload["delivery_errors"] = delivery_errors
                # Undelivered alarms must not enter cooldown: retry them on the next run.
                previous = state.get("episodes", {})
                for alarm in fired:
                    if alarm["key"] in previous:
                        new_state["episodes"][alarm["key"]] = previous[alarm["key"]]
                    else:
                        del new_state["episodes"][alarm["key"]]

        new_state["initialized"] = True
        tmp = state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(new_state, indent=2) + "\n", encoding="utf-8")
        tmp.replace(state_path)
        print(json.dumps(payload, indent=2))
        return ALERT_EXIT_CODE if fired else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="OpenStriker production ops, quota, and output-collapse alarms")
    p.add_argument("--state-file", required=True, help="JSON state file for episode cooldown tracking")
    p.add_argument("--ack-file", default=None, help="Optional watch.ack file (one alarm prefix/glob per line)")
    p.add_argument("--heartbeat", action="append", default=[], help="Heartbeat file path to monitor (repeatable)")
    p.add_argument("--max-heartbeat-age", type=float, default=300.0, help="Max heartbeat age in seconds (default 300)")
    p.add_argument("--disk-path", action="append", default=[], help="Filesystem path for free-space check (repeatable)")
    p.add_argument("--min-disk-gib", type=float, default=5.0, help="Minimum free disk in GiB (default 5.0)")
    p.add_argument("--min-mem-gib", type=float, default=3.0, help="Minimum MemAvailable in GiB (0 disables; default 3.0)")
    p.add_argument("--proc-meminfo", default="/proc/meminfo", help="Override /proc/meminfo path (for tests)")
    p.add_argument("--quota-json", default=None, help="Optional quota snapshot JSON path")
    p.add_argument("--quota-floor", type=float, default=5.0, help="Quota alarm floor percent (default 5.0)")
    p.add_argument("--systemd-glob", action="append", default=[], help="Failed systemd unit glob to watch (repeatable)")
    p.add_argument(
        "--systemd-scope",
        choices=("system", "user"),
        default="system",
        help="Which systemd manager --systemd-glob queries (use 'user' for units installed with systemctl --user)",
    )
    p.add_argument("--ledger", default=None, help="Optional JSONL production ledger (win/run/pool events)")
    p.add_argument("--min-median", type=float, default=5.0, help="Min trailing 6h median before drop alerts (default 5)")
    p.add_argument("--waste-hours", type=float, default=10.0, help="Worker-hours with 0 wins in 12h before lane_waste")
    p.add_argument("--idle-minutes", type=float, default=30.0, help="Idle minutes with 0 running before idle_stall")
    p.add_argument("--repeat-hours", type=float, default=6.0, help="Cooldown hours before repeating active alarm (default 6)")
    p.add_argument("--no-baseline", action="store_true", help="Fire immediately on first run instead of baselining")
    p.add_argument("--webhook", default=None, help="Optional HTTP JSON webhook URL (ntfy, Discord, Slack, custom)")
    p.add_argument("--notify-cmd", default=None, help="Optional shell command receiving alert JSON on stdin")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return run_check(args)


if __name__ == "__main__":
    raise SystemExit(main())
