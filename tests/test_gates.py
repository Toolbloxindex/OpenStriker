"""Unit tests for all deterministic release gates and quota_guard.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestReleaseGates(unittest.TestCase):
    def test_manuscript_lint_clean_and_violations(self) -> None:
        clean = subprocess.run(
            [sys.executable, str(ROOT / "gates" / "manuscript_lint.py"), str(ROOT / "examples" / "sample_paper.tex")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(clean.returncode, 0, msg=clean.stdout + clean.stderr)

        base = (ROOT / "examples" / "sample_paper.tex").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.tex"
            bad_tex = base.replace(
                "Expanding the binomial square",
                "Expanding the binomial square with an em dash \u2014 and Gemini",
            ).replace(
                "\\begin{thebibliography}{99}",
                "\\definecolor{navy}{HTML}{1B4F72}\n"
                "\\section*{Acknowledgments}\nWe thank Smith for posing Conjecture 1.\n"
                "\\begin{thebibliography}{99}",
            )
            bad.write_text(bad_tex, encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "gates" / "manuscript_lint.py"), str(bad)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("Unicode em dash", proc.stdout)
            self.assertIn("definecolor", proc.stdout)
            self.assertIn("Acknowledgments", proc.stdout)

    def test_zero_float_audit_clean_and_violations(self) -> None:
        clean = subprocess.run(
            [
                sys.executable,
                str(ROOT / "gates" / "zero_float_audit.py"),
                "--replay",
                str(ROOT / "examples" / "sample_exact_verifier.py"),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(clean.returncode, 0, msg=clean.stdout + clean.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad_verify.py"
            bad.write_text("import math\nx = 1 / 2\ny = 0.25\nassert x + y > 0\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "gates" / "zero_float_audit.py"), str(bad)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("float literal", proc.stdout)
            self.assertIn("true division", proc.stdout)
            self.assertIn("banned floating-point import", proc.stdout)
            self.assertIn("bare `assert`", proc.stdout)

    def test_catalog_hygiene_clean_and_inflation_catch(self) -> None:
        clean = subprocess.run(
            [sys.executable, str(ROOT / "gates" / "catalog_hygiene.py"), str(ROOT / "examples" / "sample_catalog.json")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(clean.returncode, 0, msg=clean.stdout + clean.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad_catalog.json"
            bad.write_text(
                json.dumps(
                    {
                        "max_highlights": 1,
                        "selected_highlights": ["a", "b"],
                        "majors": ["a", "b"],
                        "flagships": ["b"],
                        "superseded": ["a"],
                        "entries": [{"slug": "a", "impact": "flagship", "selectedHighlight": False}],
                    }
                ),
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(ROOT / "gates" / "catalog_hygiene.py"), str(bad)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertIn("cap exceeded", proc.stdout)
            self.assertIn("strict subset", proc.stdout)
            self.assertIn("Superseded predecessors", proc.stdout)

    def test_quota_guard_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sf = Path(tmp) / "quota.json"
            for val, expected in ((50.0, 0), (27.0, 75), (20.0, 1)):
                sf.write_text(json.dumps({"provider": {"remaining_pct": val}}), encoding="utf-8")
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(ROOT / "adapters" / "quota_guard.py"),
                        "--status-file",
                        str(sf),
                        "--key",
                        "provider.remaining_pct",
                        "--min-pct",
                        "25.0",
                        "--soft-pct",
                        "30.0",
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, expected, msg=f"val={val}: {proc.stderr}")


if __name__ == "__main__":
    unittest.main()
