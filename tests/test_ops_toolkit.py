import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestOpsToolkit(unittest.TestCase):
    def test_outreach_crm_pacing_and_pii_redaction(self):
        with tempfile.TemporaryDirectory() as td:
            crm_dir = Path(td) / "crm"
            r = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "outreach_crm.py"), "init", str(crm_dir)],
                capture_output=True, text=True, check=True,
            )
            self.assertIn("Initialized", r.stdout)

            # Add 3 queued threads
            for i in range(1, 4):
                subprocess.run(
                    [
                        sys.executable, str(ROOT / "tools" / "outreach_crm.py"), "add", str(crm_dir),
                        "--domain", "math" if i < 3 else "physics",
                        "--paper", f"problem-{i}",
                        "--recipient", f"Prof. Person {i}",
                        "--affiliation", "Test Univ",
                        "--email", f"person{i}@example.edu",
                        "--notes", "Ref 10.5281/zenodo.25424685 and arXiv:2612.27195",
                    ],
                    capture_output=True, text=True, check=True,
                )

            # Record 2 sends with daily-cap=2 -> third send must be blocked!
            for tid in ("T001", "T002"):
                subprocess.run(
                    [
                        sys.executable, str(ROOT / "tools" / "outreach_crm.py"), "record-send",
                        str(crm_dir), tid, "--daily-cap", "2", "--date", "2026-12-20",
                    ],
                    capture_output=True, text=True, check=True,
                )
            blocked = subprocess.run(
                [
                    sys.executable, str(ROOT / "tools" / "outreach_crm.py"), "record-send",
                    str(crm_dir), "T003", "--daily-cap", "2", "--date", "2026-12-20",
                ],
                capture_output=True, text=True,
            )
            self.assertNotEqual(blocked.returncode, 0)
            self.assertIn("BLOCKED", blocked.stderr)

            # Add journal entry & export PII-free metrics
            subprocess.run(
                [
                    sys.executable, str(ROOT / "tools" / "outreach_crm.py"), "add-journal",
                    str(crm_dir), "--paper", "problem-1", "--journal", "Discrete Math",
                ],
                capture_output=True, text=True, check=True,
            )
            exp = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "outreach_crm.py"), "export-metrics", str(crm_dir)],
                capture_output=True, text=True, check=True,
            )
            self.assertNotIn("example.edu", exp.stdout)
            self.assertNotIn("Prof. Person", exp.stdout)
            data = json.loads(exp.stdout)
            self.assertEqual(data["emails_sent"], 2)
            self.assertEqual(data["total_threads"], 3)
            self.assertEqual(data["journals"]["total_submissions"], 1)
            self.assertIn("arXiv:2612.27195", data["public_identifiers_referenced"])

    def test_lab_watch_baseline_and_alarm(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            lane = td_p / "lane1"
            mb = td_p / "mailbox"
            state = td_p / "watch.json"
            lane.mkdir()
            mb.mkdir()
            (lane / "state.json").write_text(json.dumps({"status": "running", "round": 1}), encoding="utf-8")

            # First run establishes baseline -> exit 0
            r1 = subprocess.run(
                [
                    sys.executable, str(ROOT / "tools" / "lab_watch.py"),
                    "--watch-dir", str(lane), "--mailbox", str(mb),
                    "--state-file", str(state), "--once",
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r1.returncode, 0)
            self.assertIn("baseline_initialized", r1.stdout)

            # Second run with no change -> exit 0 (zero-token quiet pass)
            r2 = subprocess.run(
                [
                    sys.executable, str(ROOT / "tools" / "lab_watch.py"),
                    "--watch-dir", str(lane), "--mailbox", str(mb),
                    "--state-file", str(state), "--once",
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r2.returncode, 0)
            self.assertIn("healthy_no_changes", r2.stdout)

            # Now drop a new unread mailbox note & transition lane -> exit 10 alarm!
            (mb / "20261224T120000000000Z-1.md").write_text("Audit needed\n", encoding="utf-8")
            (lane / "state.json").write_text(json.dumps({"status": "candidate", "round": 2}), encoding="utf-8")
            r3 = subprocess.run(
                [
                    sys.executable, str(ROOT / "tools" / "lab_watch.py"),
                    "--watch-dir", str(lane), "--mailbox", str(mb),
                    "--state-file", str(state), "--once",
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r3.returncode, 10)
            payload = json.loads(r3.stdout)
            self.assertEqual(payload["event"], "LAB_WATCH_ALARM")
            self.assertEqual(len(payload["alerts"]), 2)

    def test_safe_backup_exclusions_and_secret_block(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            src = td_p / "lab"
            dest = td_p / "backup"
            (src / ".lake" / "build").mkdir(parents=True)
            (src / ".lake" / "build" / "huge.olean").write_text("cache", encoding="utf-8")
            (src / ".env").write_text("SECRET=12345", encoding="utf-8")
            (src / "proof.lean").write_text("theorem ok : True := trivial\n", encoding="utf-8")

            # Clean execute copies proof.lean, excludes .lake and .env
            r1 = subprocess.run(
                [
                    sys.executable, str(ROOT / "tools" / "safe_backup.py"),
                    "--source", str(src), "--dest", str(dest), "--execute", "--json",
                ],
                capture_output=True, text=True, check=True,
            )
            info = json.loads(r1.stdout)
            self.assertEqual(info["files_copied"], 1)
            self.assertTrue((dest / "lab" / "proof.lean").is_file())
            self.assertFalse((dest / "lab" / ".env").exists())
            self.assertFalse((dest / "lab" / ".lake").exists())

            # Inject a leaked token in a tracked .py file -> MUST BLOCK (exit 2)
            fake_tok = "ghp_" + "A1B2C3D4E5F6G7H8I9J0K1L2"
            (src / "leak.py").write_text(f'TOKEN = "{fake_tok}"\n', encoding="utf-8")
            r2 = subprocess.run(
                [
                    sys.executable, str(ROOT / "tools" / "safe_backup.py"),
                    "--source", str(src), "--dest", str(dest), "--execute", "--json",
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r2.returncode, 2)
            self.assertIn("BLOCKED_SECRET_DETECTED", r2.stdout)

    def test_lean_memwatch_dry_run_exits_cleanly(self):
        r = subprocess.run(
            ["bash", str(ROOT / "gates" / "lean4" / "lean_memwatch.sh"), "--dry-run", "--limit-gb", "999"],
            capture_output=True, text=True, check=True,
        )
        self.assertIn("lean_memwatch", r.stdout)


if __name__ == "__main__":
    unittest.main()
