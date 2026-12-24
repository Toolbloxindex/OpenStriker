"""End-to-end offline tests for harness.py, supervisor.py, current.py, and portfolio.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestCoreHarness(unittest.TestCase):
    def test_harness_and_current_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "work"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "harness.py"),
                    "--question",
                    str(ROOT / "examples" / "question.txt"),
                    "--workspace",
                    str(ws),
                    "--rounds",
                    "2",
                    "--seconds",
                    "30",
                    "--",
                    sys.executable,
                    str(ROOT / "examples" / "demo.py"),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertNotIn("\u2014", proc.stdout)
            self.assertTrue((ws / "squares.json").is_file())
            self.assertTrue((ws / "CURRENT.md").is_file())
            r2 = json.loads((ws / ".research" / "round-00000002.json").read_text())
            self.assertEqual(r2["status"], "candidate")

    def test_supervisor_and_portfolio_lanes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            deep_cfg = t / "deep.json"
            short_cfg = t / "short.json"
            deep_cfg.write_text(
                json.dumps(
                    {
                        "question": str(ROOT / "examples" / "question.txt"),
                        "workspace": str(t / "ws-deep"),
                        "agent": [sys.executable, str(ROOT / "examples" / "demo.py")],
                        "verify": [sys.executable, str(ROOT / "examples" / "check_squares.py")],
                        "max_rounds": 2,
                        "seconds": 30,
                        "interval_seconds": 1,
                    }
                )
            )
            short_cfg.write_text(
                json.dumps(
                    {
                        "question": str(ROOT / "examples" / "prime-question.txt"),
                        "workspace": str(t / "ws-short"),
                        "agent": [sys.executable, str(ROOT / "examples" / "prime_probe.py")],
                        "verify": [sys.executable, str(ROOT / "examples" / "check_factor.py")],
                        "max_rounds": 1,
                        "seconds": 30,
                        "interval_seconds": 1,
                    }
                )
            )
            for cfg in (deep_cfg, short_cfg):
                proc = subprocess.run(
                    [sys.executable, str(ROOT / "supervisor.py"), str(cfg)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)

            port = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "portfolio.py"),
                    "--deep",
                    str(deep_cfg),
                    "--short",
                    str(short_cfg),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(port.returncode, 0, msg=port.stderr)
            snap = json.loads(port.stdout)
            self.assertEqual(snap["deep"]["round"], 2)
            self.assertEqual(snap["deep"]["verification"], "passed")
            self.assertEqual(snap["short"]["round"], 1)
            self.assertEqual(snap["short"]["verification"], "passed")


if __name__ == "__main__":
    unittest.main()
