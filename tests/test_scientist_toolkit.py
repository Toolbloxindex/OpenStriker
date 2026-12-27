import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "gates"))
sys.path.insert(0, str(ROOT / "tools"))

import blind_ab_judge  # noqa: E402
import catalog_hygiene  # noqa: E402
import init_problem  # noqa: E402
import preflight_release  # noqa: E402


class TestScientistToolkit(unittest.TestCase):
    def test_init_problem_scaffolds_and_requires_editing_before_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "test-conjecture"
            created = init_problem.scaffold_problem(
                dest,
                title="Exact Bound for Demo Conjecture",
                domain="physics",
                author="Test Scientist",
            )
            self.assertGreaterEqual(len(created), 6)
            untouched = preflight_release.run_preflight(dest)
            self.assertGreaterEqual(untouched["failed"], 1, msg=untouched)
            self.assertTrue(
                any(c["gate"] == "template_placeholder_check" and c["status"] == "FAIL" for c in untouched["checks"]),
                msg=untouched,
            )

            for fname in ("paper.tex", "verify_certificate.py", "STATEMENT_CHECK.md"):
                p = dest / fname
                p.write_text(
                    "\n".join(line for line in p.read_text(encoding="utf-8").splitlines() if "OPENSTRIKER_TEMPLATE" not in line) + "\n",
                    encoding="utf-8",
                )
            cleaned = preflight_release.run_preflight(dest)
            self.assertEqual(cleaned["failed"], 0, msg=cleaned)
            self.assertGreaterEqual(cleaned["passed"], 2)

    def test_blind_ab_judge_prepare_redact_and_decode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            task = root / "task.md"
            ref = root / "ref.md"
            a = root / "high.md"
            b = root / "xhigh.md"
            task.write_text("Check prior art on Lemma 1.\n", encoding="utf-8")
            ref.write_text("Decisive citation: Smith 2024.\n", encoding="utf-8")
            a.write_text("Solved by gpt-6.2-pro at /home/alice/work/run1 using high effort.\n", encoding="utf-8")
            b.write_text("Solved by claude-opus-4 at /Users/bob/lab/run2 using xhigh effort.\n", encoding="utf-8")

            judge_dir = root / "judge-T1"
            mapping = blind_ab_judge.prepare_comparison(
                judge_dir,
                task_file=task,
                reference_file=ref,
                cand_a=("model-high", a),
                cand_b=("model-xhigh", b),
                force_order=True,
            )
            self.assertEqual(mapping, {"A": "model-high", "B": "model-xhigh"})
            a_text = (judge_dir / "A.md").read_text(encoding="utf-8")
            self.assertNotIn("gpt-6.2-pro", a_text)
            self.assertNotIn("/home/alice/", a_text)
            self.assertNotIn("high effort", a_text)

            verdict = json.dumps(
                {
                    "A": {"correctness": 5, "soundness": 4, "usefulness": 4, "calibration": 5, "clarity": 5, "hit": True, "reason": "Clean."},
                    "B": {"correctness": 5, "soundness": 5, "usefulness": 5, "calibration": 5, "clarity": 4, "hit": True, "reason": "Slightly deeper."},
                    "preference": "B",
                    "reason": "B wins on total score tie-breaker.",
                }
            )
            decoded = blind_ab_judge.decode_verdict(judge_dir, verdict)
            self.assertEqual(decoded["winner"], "model-xhigh")
            self.assertEqual(decoded["candidates"]["model-high"]["total"], 23)
            self.assertEqual(decoded["candidates"]["model-xhigh"]["total"], 24)

            bad_verdict = json.dumps(
                {
                    "A": {"correctness": 7, "soundness": 4, "usefulness": 4, "calibration": 5, "clarity": 5, "hit": True},
                    "B": {"correctness": 5, "soundness": 5, "usefulness": 5, "calibration": 5, "clarity": 4, "hit": True},
                    "preference": "A",
                }
            )
            with self.assertRaises(ValueError):
                blind_ab_judge.decode_verdict(judge_dir, bad_verdict)

    def test_lp_verifier_accepts_only_exact_unambiguous_json(self):
        worked = ROOT / "examples" / "worked_lp_dual_certificate"
        source = (worked / "certificate.json").read_text(encoding="utf-8")
        inexact = "Not an exact number"
        cases = [
            ('"31/2"', '"31/2"', None),
            ('"7"', "7", None),
            ('"7"', '"14/2"', None),
            ('"31/2"', "15.5000000000000001", inexact),
            ('"7"', "7.0000000000000001", inexact),
            ('"1/2"', "0.50000000000000001", inexact),
            ('"7"', "7e0", inexact),
            ('"0"', "-0.0", inexact),
            ('"31/2"', "NaN", inexact),
            ('"1"', "true", inexact),
            ('"1/2"', '" 1/2"', inexact),
            ('"7"', '"7e0"', inexact),
            ('"1/2"', '"1/0"', inexact),
            ('"c":', '"c": ["9"], "c":', "Duplicate JSON key"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "certificate.json"
            for before, after, error in cases:
                with self.subTest(replacement=after):
                    self.assertIn(before, source)
                    path.write_text(source.replace(before, after, 1), encoding="utf-8")
                    proc = subprocess.run(
                        [sys.executable, "-I", "-B", str(worked / "verify_dual.py"), str(path)],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(proc.returncode, 0 if error is None else 1, msg=proc.stdout + proc.stderr)
                    self.assertIn(error or "VERIFIED EXACT OPTIMUM: 31/2", proc.stdout + proc.stderr)

    def test_worked_lp_dual_certificate_passes_preflight_and_mutations(self):
        worked = ROOT / "examples" / "worked_lp_dual_certificate"
        report = preflight_release.run_preflight(worked)
        self.assertEqual(report["failed"], 0, msg=report)
        self.assertGreaterEqual(report["passed"], 2)

        mut_proc = subprocess.run(
            [sys.executable, str(worked / "run_mutations.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(mut_proc.returncode, 0, msg=mut_proc.stdout + mut_proc.stderr)
        self.assertIn("6/6 invalid certificates rejected", mut_proc.stdout)

    def test_preflight_catches_missing_statement_card_and_lean_sorry(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_dir = Path(tmp) / "bad-lean"
            bad_dir.mkdir()
            (bad_dir / "Main.lean").write_text("theorem bad : False := by sorry\n", encoding="utf-8")
            report = preflight_release.run_preflight(bad_dir)
            self.assertEqual(report["failed"], 2)

    def test_catalog_hygiene_catches_case_inconsistent_taxonomy(self):
        with tempfile.TemporaryDirectory() as tmp:
            cat = Path(tmp) / "cat.json"
            cat.write_text(
                json.dumps(
                    {
                        "max_highlights": 15,
                        "selected_highlights": ["a"],
                        "majors": ["a", "b"],
                        "flagships": [],
                        "superseded": [],
                        "entries": [
                            {"slug": "a", "impact": "major", "selectedHighlight": True, "subject_area": "68 Computer Science"},
                            {"slug": "b", "impact": "major", "selectedHighlight": False, "subject_area": "68 Computer science"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            _summary, errors = catalog_hygiene.lint_catalog(cat)
            self.assertTrue(any("Case-inconsistent subject_area" in e for e in errors), msg=errors)


if __name__ == "__main__":
    unittest.main()
