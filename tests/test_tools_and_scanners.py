import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "gates" / "lean4"))
sys.path.insert(0, str(ROOT / "gates"))
sys.path.insert(0, str(ROOT / "tools"))

import aeo_check  # noqa: E402
import corpus_scanner  # noqa: E402
import file_mailbox  # noqa: E402
import freeze_inputs  # noqa: E402
import scan_lean_bans  # noqa: E402
import storage_hygiene  # noqa: E402
import visual_pdf_gate  # noqa: E402


class TestLeanBanScanner(unittest.TestCase):
    def test_ignores_docstrings_nested_comments_and_strings(self):
        src = '''
/-- Module verified with zero sorry and zero native_decide.
    /- nested comment mentioning admit, unsafe, axiom foo : False -/
-/
-- single line comment with sorry and native_decide
def msg : String := "zero sorry and no implemented_by"
theorem ok : 1 + 1 = 2 := by
  rfl
'''
        hits = scan_lean_bans.scan_lean_text(src, "Clean.lean")
        self.assertEqual(hits, [])

    def test_detects_real_code_bans_with_exact_line_numbers(self):
        src = (
            "/- harmless sorry -/\n"
            "theorem bad1 : True := by sorry\n"
            "axiom bad_ax : False\n"
            "theorem bad2 : 1 = 1 := by native_decide\n"
        )
        hits = scan_lean_bans.scan_lean_text(src, "Bad.lean")
        found = [(h["line"], h["token"]) for h in hits]
        self.assertEqual(found, [(2, "sorry"), (3, "axiom"), (4, "native_decide")])


class TestCorpusScanner(unittest.TestCase):
    def test_scans_synthetic_research_corpus(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "demo-theorem"
            proj.mkdir()
            (proj / "lean-toolchain").write_text("leanprover/lean4:v4.37.0-rc1\n", encoding="utf-8")
            (proj / "STATEMENT_CHECK.md").write_text("# Statement Check\n", encoding="utf-8")
            (proj / "Main.lean").write_text(
                "/-- Zero sorry formalization. -/\n"
                "theorem main_thm : 2 + 2 = 4 := by rfl\n"
                "def helper (n : Nat) : Nat := n + 1\n",
                encoding="utf-8",
            )
            (proj / "verify.py").write_text("print('ok')\n", encoding="utf-8")
            (proj / "paper.tex").write_text("\\documentclass{amsart}\n", encoding="utf-8")
            # Ensure .lake cache is ignored
            lake_dir = proj / ".lake" / "packages"
            lake_dir.mkdir(parents=True)
            (lake_dir / "Ignored.lean").write_text("theorem x : False := by sorry\n", encoding="utf-8")

            report = corpus_scanner.scan_corpus(root)
            self.assertEqual(report["research_directories"], 1)
            self.assertEqual(report["statement_check_cards"], 1)
            self.assertEqual(report["lean4"]["projects_with_lean"], 1)
            self.assertEqual(report["lean4"]["files"], 1)
            self.assertEqual(report["lean4"]["declarations"], 2)
            self.assertEqual(report["lean4"]["ban_violations"], 0)
            self.assertEqual(report["python"]["files"], 1)
            self.assertEqual(report["manuscripts"]["tex_files"], 1)


class TestVisualPdfAndAeoGates(unittest.TestCase):
    def test_pdf_text_hygiene_passes_clean_text_and_flags_defects(self):
        self.assertEqual(visual_pdf_gate.inspect_pdf_text("Theorem 1. The bound holds cleanly."), [])
        bad = "Result \u2014 verified by hostile striker in /var/lib/research with [?]."
        errs = visual_pdf_gate.inspect_pdf_text(bad)
        self.assertEqual(len(errs), 4)

    def test_aeo_check_validates_parity_and_highlight_cap(self):
        catalog = [
            {"id": f"p{i}", "selectedHighlight": i < 2}
            for i in range(5)
        ]
        summary, errs = aeo_check.check_aeo_payloads(
            "# Research Index\nTotal entries: 5\n",
            json.dumps(catalog),
            "<urlset></urlset>",
            max_highlights=15,
            require_count_mention=True,
        )
        self.assertEqual(errs, [])
        self.assertEqual(summary["entries"], 5)
        self.assertEqual(summary["highlights"], 2)

        _s2, errs2 = aeo_check.check_aeo_payloads(
            "Bad \u2014 dash",
            json.dumps([{"id": f"p{i}", "selectedHighlight": True} for i in range(16)]),
            max_highlights=15,
        )
        self.assertEqual(len(errs2), 2)


class TestOperationalTools(unittest.TestCase):
    def test_freeze_inputs_and_verify_detects_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = root / "prompt.md"
            b = root / "paper.tex"
            a.write_text("Blind referee prompt\n", encoding="utf-8")
            b.write_text("Theorem 1\n", encoding="utf-8")
            bundle = root / "frozen"

            manifest = freeze_inputs.freeze_bundle(bundle, [a, b])
            self.assertTrue(manifest.is_file())
            mode = stat.S_IMODE((bundle / "prompt.md").stat().st_mode)
            self.assertEqual(mode, 0o444)

            checked, errs = freeze_inputs.verify_bundle(bundle)
            self.assertEqual(checked, 2)
            self.assertEqual(errs, [])

            # Simulate tampering
            (bundle / "paper.tex").chmod(0o644)
            (bundle / "paper.tex").write_text("Tampered!\n", encoding="utf-8")
            _checked2, errs2 = freeze_inputs.verify_bundle(bundle)
            self.assertEqual(len(errs2), 1)
            self.assertIn("Digest mismatch", errs2[0])

    def test_file_mailbox_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            mbox = Path(tmp) / "mailbox"
            p1 = file_mailbox.send_message("First instruction", mbox)
            p2 = file_mailbox.send_message("Second instruction", mbox)
            unread = file_mailbox.read_unread(mbox)
            self.assertEqual(len(unread), 2)
            self.assertEqual(unread[0][0], p1.name)
            self.assertEqual(unread[1][0], p2.name)

            wrapped = file_mailbox.prepend_messages("Main prompt", unread)
            self.assertIn("First instruction", wrapped)
            self.assertIn("Main prompt", wrapped)

            moved = file_mailbox.mark_read(mbox, [p1.name])
            self.assertEqual(moved, 1)
            self.assertEqual(len(file_mailbox.read_unread(mbox)), 1)
            self.assertTrue((mbox / "read" / p1.name).is_file())

    def test_storage_hygiene_dry_run_and_execute_respects_protections(self):
        with tempfile.TemporaryDirectory() as tmp:
            camps = Path(tmp) / "campaigns"
            # Finished campaign with disposable scratch
            done_camp = camps / "done-campaign"
            (done_camp / ".scratch").mkdir(parents=True)
            (done_camp / "PLAN.md").write_text("status: done\n", encoding="utf-8")
            (done_camp / ".scratch" / "blob.bin").write_bytes(b"x" * 2048)

            # Active campaign must NEVER be pruned
            active_camp = camps / "active-campaign"
            (active_camp / ".scratch").mkdir(parents=True)
            (active_camp / "PLAN.md").write_text("status: active\n", encoding="utf-8")
            (active_camp / ".scratch" / "blob.bin").write_bytes(b"x" * 2048)

            # Protected finished campaign must NEVER be pruned
            prot_camp = camps / "protected-flagship"
            (prot_camp / ".scratch").mkdir(parents=True)
            (prot_camp / "PLAN.md").write_text("status: done\n", encoding="utf-8")
            (prot_camp / ".scratch" / "blob.bin").write_bytes(b"x" * 2048)

            dry = storage_hygiene.scan_and_prune(
                camps, min_bytes=1024, protected={"protected-flagship"}, execute=False
            )
            self.assertEqual(dry["candidate_count"], 1)
            self.assertTrue((done_camp / ".scratch").exists())

            exe = storage_hygiene.scan_and_prune(
                camps, min_bytes=1024, protected={"protected-flagship"}, execute=True
            )
            self.assertEqual(exe["candidate_count"], 1)
            self.assertFalse((done_camp / ".scratch").exists())
            self.assertTrue((active_camp / ".scratch").exists())
            self.assertTrue((prot_camp / ".scratch").exists())


if __name__ == "__main__":
    unittest.main()
