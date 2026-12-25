import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import ops_alarms  # noqa: E402


class TestOpsAlarms(unittest.TestCase):
    def test_episode_cooldown_dedup_recovery_and_watch_ack(self):
        t0 = 1_700_000_000.0
        state = {"initialized": True, "episodes": {}}
        active = {
            "disk_low:/": {"level": "error", "message": "2.1 GiB free"},
            "heartbeat_stale:deep": {"level": "error", "message": "15m old"},
        }

        # Ack suppresses heartbeat_stale:*, disk_low fires immediately
        fired1, rec1, state1 = ops_alarms.reconcile_episodes(
            state, active, t0, repeat_seconds=6 * 3600, acks=["heartbeat_stale:*"]
        )
        self.assertEqual([a["key"] for a in fired1], ["disk_low:/"])
        self.assertFalse(fired1[0]["repeat"])
        self.assertEqual(rec1, [])

        # 1 hour later: suppressed inside 6h cooldown
        fired2, rec2, state2 = ops_alarms.reconcile_episodes(
            state1, active, t0 + 3600, repeat_seconds=6 * 3600, acks=["heartbeat_stale:*"]
        )
        self.assertEqual(fired2, [])
        self.assertEqual(rec2, [])

        # 6h + 1s later: repeats cleanly
        fired3, rec3, state3 = ops_alarms.reconcile_episodes(
            state2, active, t0 + 6 * 3600 + 1, repeat_seconds=6 * 3600, acks=["heartbeat_stale:*"]
        )
        self.assertEqual([a["key"] for a in fired3], ["disk_low:/"])
        self.assertTrue(fired3[0]["repeat"])

        # Recovery clears episode so a future outage fires immediately
        fired4, rec4, state4 = ops_alarms.reconcile_episodes(
            state3, {}, t0 + 7 * 3600, repeat_seconds=6 * 3600
        )
        self.assertEqual(fired4, [])
        self.assertEqual(rec4, ["disk_low:/"])

        fired5, _, _ = ops_alarms.reconcile_episodes(
            state4, {"disk_low:/": {"level": "error", "message": "back low"}}, t0 + 7 * 3600 + 60, repeat_seconds=6 * 3600
        )
        self.assertEqual([a["key"] for a in fired5], ["disk_low:/"])
        self.assertFalse(fired5[0]["repeat"])

    def test_s175_production_collapse_replay_and_s189_low_median_guard(self):
        now = 1_764_800_000.0
        # Healthy trailing 60h (buckets 2..11): 30 verified wins per 6h bucket; last two buckets collapse to 0
        events = []
        for b in range(2, 12):
            ts = now - (b * 6 + 1) * 3600
            events.append({"at": ts, "kind": "win", "lane": "deep", "count": 30})
            events.append({"at": ts, "kind": "run", "lane": "deep", "worker_hours": 15.0})
        # Last 12h: deep burns 12 worker-hours with 0 wins; pool exhausted
        events.append({"at": now - 2 * 3600, "kind": "run", "lane": "deep", "worker_hours": 12.0})
        events.append({"at": now - 600, "kind": "pool", "eligible": 0, "running": 0})

        alarms = ops_alarms.evaluate_production_ledger(events, now)
        self.assertIn("production_drop:below_30pct", alarms)
        self.assertIn("lane_waste:deep", alarms)
        self.assertIn("supply_exhausted", alarms)

        # S189 guard: when trailing median is tiny (< 5), 0 output does NOT false-alarm production_drop
        quiet_events = [
            {"at": now - (b * 6 + 1) * 3600, "kind": "win", "lane": "sprint", "count": 2}
            for b in range(2, 12)
        ]
        quiet_alarms = ops_alarms.evaluate_production_ledger(quiet_events, now, min_median_for_drop=5.0)
        self.assertNotIn("production_drop:below_30pct", quiet_alarms)
        self.assertNotIn("production_low:below_50pct", quiet_alarms)

    def test_cli_memory_quota_heartbeat_and_notify_cmd(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            state_file = root / "alarms.state.json"
            meminfo = root / "meminfo"
            meminfo.write_text("MemTotal:       16384000 kB\nMemAvailable:    1500000 kB\n", encoding="utf-8")
            quota = root / "quota.json"
            quota.write_text(json.dumps({"windows": [{"remaining": 3.5}, {"remaining": 40.0}]}), encoding="utf-8")
            hb = root / "heartbeat"
            hb.write_text("ok", encoding="utf-8")
            os.utime(hb, (1_000_000.0, 1_000_000.0))  # very stale
            sink_out = root / "notified.json"

            cmd = [
                sys.executable,
                str(ROOT / "tools" / "ops_alarms.py"),
                "--state-file", str(state_file),
                "--heartbeat", str(hb),
                "--max-heartbeat-age", "300",
                "--proc-meminfo", str(meminfo),
                "--min-mem-gib", "3.0",
                "--quota-json", str(quota),
                "--quota-floor", "5.0",
                "--no-baseline",
                "--notify-cmd", f"cat > {sink_out}",
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(proc.returncode, ops_alarms.ALERT_EXIT_CODE, proc.stderr)
            payload = json.loads(proc.stdout)
            keys = {a["key"] for a in payload["fired"]}
            self.assertIn("heartbeat_stale:heartbeat", keys)
            self.assertIn("memory_low:host", keys)
            self.assertIn("quota_low", keys)
            self.assertTrue(sink_out.is_file())
            self.assertEqual(json.loads(sink_out.read_text(encoding="utf-8"))["event"], "OPS_ALARM")

            # Immediate re-run is deduplicated within 6h cooldown -> exit 0
            proc2 = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(proc2.returncode, 0, proc2.stdout)
            self.assertEqual(json.loads(proc2.stdout)["fired"], [])


if __name__ == "__main__":
    unittest.main()
