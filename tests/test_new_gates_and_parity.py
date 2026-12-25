import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gates" / "lean4"))
sys.path.insert(0, str(ROOT / "adapters"))
sys.path.insert(0, str(ROOT / "tools"))

import check_axioms
import extract_report
import freeze_inputs
import scan_lean_bans

sys.path.insert(0, str(ROOT / "gates"))
import zero_float_audit


class TestNewGatesAndParity(unittest.TestCase):
    def test_check_axioms_allowlist_and_fail_closed(self) -> None:
        clean = (
            "'MyMod.thm1' depends on axioms: [propext, Classical.choice, Quot.sound]\n"
            "'MyMod.thm2' does not depend on any axioms\n"
            "'MyMod.thm3' depends on axioms: [propext,\n  Quot.sound]\n"
        )
        self.assertEqual(check_axioms.check_axioms(clean), [])
        self.assertTrue(check_axioms.check_axioms("no axiom lines at all"))
        bad_sorry = "'MyMod.bad' depends on axioms: [propext, sorryAx]\n"
        errs = check_axioms.check_axioms(bad_sorry)
        self.assertEqual(len(errs), 1)
        self.assertIn("sorryAx", errs[0])
        bad_custom = "'MyMod.bad2' depends on axioms: [MyCustomAxiom, propext]\n"
        self.assertIn("MyCustomAxiom", check_axioms.check_axioms(bad_custom)[0])

    def test_extract_report_handles_prose_and_code_fences(self) -> None:
        raw = (
            'Here is some scratch JSON: {"note": 1}\n'
            'Earlier status: {"status": "continue", "handoff": "old"}\n'
            "```json\n"
            '{"status": "candidate", "handoff": "verified exact bound"}\n'
            "```\n"
            "Done."
        )
        self.assertEqual(
            extract_report.extract_report(raw),
            {"status": "candidate", "handoff": "verified exact bound"},
        )
        with self.assertRaises(ValueError):
            extract_report.extract_report("no json here")

    def test_lean_ban_scanner_strict_tokens_and_lexer_edge_cases(self) -> None:
        tricky_clean = (
            "def quoteChar : Char := '\"'\n"
            'def rawDoc : String := r#"zero sorry and zero native_decide and bv_decide"#\n'
            "theorem ok : 1 + 1 = 2 := by decide\n"
        )
        self.assertEqual(scan_lean_bans.scan_lean_text(tricky_clean), [])

        tricky_bad = (
            "theorem b1 : True := by decide +native\n"
            "theorem b2 : True := by bv_decide\n"
            "set_option debug.skipKernelTC true\n"
        )
        hits = scan_lean_bans.scan_lean_text(tricky_bad)
        tokens = {h["token"] for h in hits}
        self.assertIn("+native", tokens)
        self.assertIn("bv_decide", tokens)
        self.assertIn("debug.skipKernelTC", tokens)

    def test_freeze_inputs_rejects_writable_and_unlisted_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src = tmp_path / "input.txt"
            src.write_text("exact data\n", encoding="utf-8")
            bundle = tmp_path / "frozen"
            freeze_inputs.freeze_bundle(bundle, [src])
            checked, errs = freeze_inputs.verify_bundle(bundle)
            self.assertEqual((checked, errs), (1, []))

            (bundle / "sneaky.txt").write_text("extra\n", encoding="utf-8")
            _, errs_extra = freeze_inputs.verify_bundle(bundle)
            self.assertTrue(any("not listed" in e for e in errs_extra))
            (bundle / "sneaky.txt").unlink()

            (bundle / "input.txt").chmod(0o644)
            _, errs_writable = freeze_inputs.verify_bundle(bundle)
            self.assertTrue(any("writable" in e for e in errs_writable))

    def test_metrics_json_matches_readme_and_report_headlines(self) -> None:
        metrics = json.loads((ROOT / "data" / "december_2026_metrics.json").read_text(encoding="utf-8"))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        report = (ROOT / "REPORT.md").read_text(encoding="utf-8")

        total_results = str(metrics["catalog"]["total_results"])
        majors = str(metrics["catalog"]["impact_tiers"]["major"])
        lean_loc = f"{metrics['archive_code_and_manuscripts']['lean4']['loc']:,}"
        outreach = metrics["outreach_and_impact_anonymized"]
        cites = f"{outreach['independent_citing_works_minimum_dec_25']}+"
        views = f"{outreach['zenodo_public_stats_dec_25_2026']['views']:,}"
        downloads = f"{outreach['zenodo_public_stats_dec_25_2026']['downloads']:,}"

        for token in (total_results, majors, lean_loc, cites, views, downloads):
            self.assertIn(token, readme, f"README.md missing headline metric {token}")
            self.assertIn(token, report, f"REPORT.md missing headline metric {token}")

        attempted = f"{metrics['attempts_and_cvr']['totals']['unique_attempted']:,}"
        self.assertIn(attempted, report, f"REPORT.md missing attempts total {attempted}")

    def test_zero_float_audit_blocks_alias_and_negative_exponents(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            cases = {
                "alias.py": 'f = float\nx = f("0.1")\n',
                "complex_alias.py": "c = complex\nz = c(1, 2)\n",
                "neg_pow_op.py": "x = 2 ** -1\n",
                "neg_pow_call.py": "x = pow(2, -1)\n",
            }
            for name, code in cases.items():
                fp = p / name
                fp.write_text(code, encoding="utf-8")
                errs = zero_float_audit.audit_ast(fp)
                self.assertTrue(errs, f"Expected zero_float_audit to reject {name}")

            good = p / "mod_inv.py"
            good.write_text("from fractions import Fraction\nx = pow(3, -1, 11)\ny = Fraction(1, 2 ** 3)\n", encoding="utf-8")
            self.assertEqual(zero_float_audit.audit_ast(good), [])


if __name__ == "__main__":
    unittest.main()
