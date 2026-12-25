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

    def test_supervisor_retries_rejected_candidate_with_feedback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "q.txt").write_text("Produce answer 42.\n", encoding="utf-8")
            agent = t / "agent.py"
            agent.write_text(
                "import json, pathlib, sys\n"
                "prompt = sys.stdin.read()\n"
                "ans = pathlib.Path('answer.txt')\n"
                "if 'WRONG_VALUE' in prompt:\n"
                "    ans.write_text('42\\n')\n"
                "    print(json.dumps({'status': 'candidate', 'handoff': 'Fixed to 42'}))\n"
                "else:\n"
                "    ans.write_text('41\\n')\n"
                "    print(json.dumps({'status': 'candidate', 'handoff': 'Initial guess 41'}))\n",
                encoding="utf-8",
            )
            checker = t / "check.py"
            checker.write_text(
                "import pathlib, sys\n"
                "val = pathlib.Path('answer.txt').read_text().strip()\n"
                "if val != '42':\n"
                "    print(f'WRONG_VALUE: got {val}, expected 42')\n"
                "    sys.exit(1)\n"
                "print('OK')\n",
                encoding="utf-8",
            )
            cfg = t / "lane.json"
            cfg.write_text(
                json.dumps(
                    {
                        "question": str(t / "q.txt"),
                        "workspace": str(t / "ws"),
                        "agent": [sys.executable, str(agent)],
                        "verify": [sys.executable, str(checker)],
                        "max_rounds": 3,
                        "seconds": 30,
                        "interval_seconds": 1,
                    }
                ),
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(ROOT / "supervisor.py"), str(cfg)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
            ver = json.loads((t / "ws" / ".research" / "verification.json").read_text())
            self.assertEqual(ver["status"], "passed")
            self.assertEqual(ver["round"], 2)


if __name__ == "__main__":
    unittest.main()
