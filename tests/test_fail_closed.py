"""Regression tests: bad input must fail, and the valid input next to it must still pass."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "gates"))
sys.path.insert(0, str(ROOT / "tools"))

import aeo_check  # noqa: E402
import catalog_hygiene  # noqa: E402
import safe_backup  # noqa: E402
import visual_pdf_gate  # noqa: E402
import zero_float_audit  # noqa: E402

EM_DASH = chr(0x2014)


def run(script, *args, cwd=None):
    return subprocess.run(
        [sys.executable, str(ROOT / script), *map(str, args)], capture_output=True, text=True, cwd=cwd, timeout=60
    )


class TempDirTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()

    def write(self, rel, text):
        path = self.tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


class TestSafeBackup(TempDirTest):
    # Built at runtime so this file does not trip the scanner itself.
    SECRET = "a1B2c3D4" * 4

    def test_env_style_secrets_block_the_backup(self):
        lines = (
            f"ZENODO_TOKEN={self.SECRET}",
            f"export AWS_SECRET_ACCESS_KEY={self.SECRET}",
            f"ZENODO_TOKEN='{self.SECRET}' python3 publish.py",
            f"API_KEY: {self.SECRET}",
            f'  "API_KEY": "{self.SECRET}",',
            f'DB_PASSWORD = "{self.SECRET}"',
            f"API_KEY={self.SECRET}==",
        )
        for line in lines:
            with self.subTest(line=line):
                path = self.write("src/run.sh", line + "\n")
                self.assertTrue(safe_backup.scan_file_for_secrets(path))
                proc = run("tools/safe_backup.py", "--source", self.tmp / "src", "--dest", self.tmp / "out", "--execute")
                self.assertEqual(proc.returncode, 2, msg=proc.stdout + proc.stderr)
                self.assertFalse((self.tmp / "out").exists())

    def test_ordinary_code_does_not_block_the_backup(self):
        lines = (
            'API_KEY = os.environ["ZENODO_TOKEN"]',
            "API_KEY = config2.load_production_key",
            "API_KEY=$(cat /run/secrets/zenodo1)",
            "ZENODO_TOKEN=${ZENODO_TOKEN:-}",
            "ZENODO_TOKEN=your-zenodo-token-here",
            'token = tokenizer2.encode_all_tokens(text)',
            "MAX_TOKENS = 1234567890123456789",
            "| ZENODO_TOKEN | set it before running publish_zenodo.py with 2 flags |",
        )
        path = self.write("src/ok.py", "\n".join(lines) + "\n")
        self.assertEqual(safe_backup.scan_file_for_secrets(path), [])

    def test_named_env_files_are_excluded(self):
        for name in (".env", ".env.local", ".envrc", "prod.env"):
            self.assertTrue(safe_backup.is_excluded_file(name), name)
        for name in ("environment.md", "env.py", "test_env.lean"):
            self.assertFalse(safe_backup.is_excluded_file(name), name)

    def test_colliding_sources_are_refused_and_disjoint_ones_still_merge(self):
        self.write("a/proj/PLAN.md", "A\n")
        self.write("b/proj/PLAN.md", "B\n")
        self.write("c/proj/OTHER.md", "C\n")
        out = self.tmp / "out"
        for extra in ([], ["--execute"], ["--execute", "--json"]):
            proc = run("tools/safe_backup.py", "--source", self.tmp / "a/proj", "--source", self.tmp / "b/proj", "--dest", out, *extra)
            self.assertEqual(proc.returncode, 2, msg=proc.stdout + proc.stderr)
            self.assertIn("proj/PLAN.md", proc.stdout + proc.stderr)
        self.assertFalse(out.exists())

        # Different files under the same folder name, and one source listed twice, lose nothing.
        proc = run(
            "tools/safe_backup.py", "--source", self.tmp / "a/proj", "--source", self.tmp / "a/proj",
            "--source", self.tmp / "c/proj", "--dest", out, "--execute",
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        self.assertEqual((out / "proj/PLAN.md").read_text(), "A\n")
        self.assertEqual((out / "proj/OTHER.md").read_text(), "C\n")

    def test_destination_inside_source_does_not_nest(self):
        self.write("lab/f.txt", "x\n")
        self.write("lab/sub/backup/keep.txt", "a source folder that shares the destination's name\n")
        out = self.tmp / "lab/backup"
        for _ in range(3):
            proc = run("tools/safe_backup.py", "--source", self.tmp / "lab", "--dest", out, "--execute")
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        copied = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
        self.assertEqual(copied, ["lab/f.txt", "lab/sub/backup/keep.txt"])

        same = run("tools/safe_backup.py", "--source", self.tmp / "lab", "--dest", self.tmp / "lab", "--execute")
        self.assertEqual(same.returncode, 2)
        self.assertFalse((self.tmp / "lab/lab").exists())


class TestZeroFloatAudit(TempDirTest):
    def test_function_forms_of_true_division_are_rejected(self):
        for code in (
            "from operator import truediv\nx = truediv(1, 3)\n",
            "from operator import truediv as t\nx = t(1, 3)\n",
            "from operator import *\nx = truediv(1, 3)\n",
            "import operator\nx = operator.truediv(1, 3)\n",
            "import operator as op\nx = op.itruediv(1, 3)\n",
            "x = (1).__truediv__(3)\n",
        ):
            with self.subTest(code=code):
                self.assertTrue(zero_float_audit.audit_ast(self.write("bad.py", code)))
        good = "import operator\nfrom operator import mul, floordiv\nx = operator.add(mul(2, 3), floordiv(7, 2))\n"
        self.assertEqual(zero_float_audit.audit_ast(self.write("good.py", good)), [])

    def replay(self, code, cert):
        self.write("certificate.json", cert)
        path = self.write("verify.py", code)
        return run("gates/zero_float_audit.py", "--replay", path)

    def test_json_floats_fail_the_replay(self):
        head = "from fractions import Fraction\nfrom pathlib import Path\n"
        load = "text = Path(__file__).with_name('certificate.json').read_text()\n"
        plain = head + "import json\n" + load + "print(Fraction(str(json.loads(text)['x'])))\n"
        aliased = head + "from json import JSONDecoder as D\n" + load + "print(Fraction(str(D().decode(text)['x'])))\n"
        swallowed = (
            head + "import json\n" + load
            + "try:\n    json.loads(text)\nexcept BaseException:\n    pass\nprint('VERIFIED')\n"
        )
        for code in (plain, aliased, swallowed):
            with self.subTest(code=code):
                proc = self.replay(code, '{"x": 15.5000000000000001}')
                self.assertEqual(proc.returncode, 1, msg=proc.stdout)
                self.assertIn("15.5000000000000001", proc.stdout)
                self.assertIn("parse_float=Fraction", proc.stdout)
                self.assertEqual(self.replay(code, '{"x": "31/2"}').returncode, 0)
        self.assertEqual(self.replay(swallowed, '{"x": NaN}').returncode, 1)

        exact = plain.replace("json.loads(text)", "json.loads(text, parse_float=Fraction)")
        proc = self.replay(exact, '{"x": 15.5000000000000001}')
        self.assertEqual(proc.returncode, 0, msg=proc.stdout)

    def test_json_check_runs_the_verifier_as_a_normal_script(self):
        code = (
            "from __future__ import annotations\n"
            "import json, sys\nfrom dataclasses import dataclass\nfrom pathlib import Path\n"
            "@dataclass\nclass P:\n    n: int\n"
            "if len(sys.argv) != 1 or Path(sys.argv[0]).name != 'verify.py' or __name__ != '__main__':\n"
            "    raise SystemExit(f'unexpected argv {sys.argv}')\n"
            "print(P(json.loads('{\"n\": 3}')['n']), Path(__file__).name)\n"
            "raise SystemExit(0)\n"
        )
        proc = self.replay(code, "{}")
        self.assertEqual(proc.returncode, 0, msg=proc.stdout)
        self.assertIn("[json-float-check] exit=0", proc.stdout)


class TestMutationSuite(TempDirTest):
    def test_verifier_that_rejects_everything_fails_the_suite(self):
        work = self.tmp / "worked"
        shutil.copytree(ROOT / "examples" / "worked_lp_dual_certificate", work)
        ok = subprocess.run([sys.executable, str(work / "run_mutations.py")], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, msg=ok.stdout + ok.stderr)
        self.assertIn("6/6 invalid certificates rejected", ok.stdout)

        (work / "verify_dual.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
        bad = subprocess.run([sys.executable, str(work / "run_mutations.py")], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1, msg=bad.stdout)
        self.assertIn("Positive control failed", bad.stderr)


class TestOpsAlarms(TempDirTest):
    def check(self, *args):
        proc = run("tools/ops_alarms.py", "--state-file", self.tmp / "state.json", "--min-mem-gib", "0", *args)
        return proc.returncode, json.loads(proc.stdout)

    def test_missing_inputs_raise_alarms_and_recover(self):
        quota, ledger = self.tmp / "quota.json", self.tmp / "ledger.jsonl"
        args = ("--no-baseline", "--quota-json", quota, "--ledger", ledger)
        code, out = self.check(*args)
        self.assertEqual(code, 10)
        self.assertEqual([a["key"] for a in out["fired"]], ["ledger_missing", "quota_missing"])
        self.assertEqual(self.check(*args)[0], 0)  # cooldown

        quota.write_text('{"remaining_pct": 80}', encoding="utf-8")
        ledger.write_text("", encoding="utf-8")
        code, out = self.check(*args)
        self.assertEqual((code, out["recovered"]), (0, ["ledger_missing", "quota_missing"]))

    def test_inputs_that_were_never_configured_stay_quiet(self):
        code, out = self.check("--no-baseline")
        self.assertEqual((code, out["fired"]), (0, []))


class TestCatalogGates(TempDirTest):
    def lint(self, text):
        return catalog_hygiene.lint_catalog(self.write("catalog.json", text))[1]

    def test_empty_catalog_fails(self):
        for text in ("{}", '{"entries": []}'):
            self.assertEqual(len(self.lint(text)), 1, text)

    def test_em_dash_is_found_raw_escaped_or_behind_a_duplicate_key(self):
        catalog = json.loads((ROOT / "examples" / "sample_catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(self.lint(json.dumps(catalog)), [])
        catalog["entries"][0]["title"] = f"a {EM_DASH} b"
        hidden = f'{{"note": "{EM_DASH}", "note": "ok", "entries": [{{"slug": "a"}}]}}'
        for text in (json.dumps(catalog), json.dumps(catalog, ensure_ascii=False), hidden):
            self.assertEqual(len(self.lint(text)), 1)
            self.assertEqual(len(aeo_check.check_aeo_payloads("index", text)[1]), 1)


class TestSupervisorFeedback(TempDirTest):
    def test_any_verifier_output_can_be_fed_back(self):
        agent = self.write(
            "agent.py",
            "import json, pathlib, sys\n"
            "pathlib.Path('prompt.txt').write_text(sys.stdin.read())\n"
            "print(json.dumps({'status': 'candidate', 'handoff': 'x'}))\n",
        )
        question = self.write("q.txt", "Question\n")
        for i, output in enumerate(("-1/2<0", "--rounds=99", "a\0b<0")):
            with self.subTest(output=output):
                verify = self.write(f"check{i}.py", f"print({output!r})\nraise SystemExit(1)\n")
                lane = self.write(f"lane{i}.json", json.dumps({
                    "question": str(question), "workspace": f"ws{i}", "max_rounds": 2, "seconds": 20,
                    "interval_seconds": 1, "agent": [sys.executable, str(agent)], "verify": [sys.executable, str(verify)],
                }))
                proc = run("supervisor.py", lane)
                state = self.tmp / f"ws{i}" / ".research"
                self.assertEqual(len(list(state.glob("round-*.json"))), 2, msg=proc.stdout + proc.stderr)
                self.assertIn(output.replace("\0", ""), (self.tmp / f"ws{i}" / "prompt.txt").read_text())


class TestDocumentGates(TempDirTest):
    def test_empty_manuscript_fails_without_house_style(self):
        for text in ("", "\n\n", "% only a comment\n"):
            proc = run("gates/manuscript_lint.py", "--no-house-style", self.write("paper.tex", text))
            self.assertEqual(proc.returncode, 1, msg=proc.stdout)
        proc = run("gates/manuscript_lint.py", "--no-house-style", self.write("paper.tex", "Some text.\n"))
        self.assertEqual(proc.returncode, 0, msg=proc.stdout)

    def test_pdf_without_text_fails(self):
        pdf = self.write("paper.pdf", "stub")
        for text, count in (("", 1), ("\n\f\n", 1), ("Theorem 1. A clean bound.\f", 0)):
            with mock.patch.object(visual_pdf_gate, "get_pdf_page_count", return_value=1), \
                    mock.patch.object(visual_pdf_gate, "extract_pdf_text", return_value=text):
                self.assertEqual(len(visual_pdf_gate.audit_pdf(pdf)["errors"]), count, repr(text))


class TestOutreachCap(TempDirTest):
    def crm(self, *args):
        return run("tools/outreach_crm.py", args[0], self.tmp / "crm", *args[1:])

    def add(self, *args):
        return self.crm("add", "--domain", "math", "--paper", "p", "--recipient", "R", *args)

    def test_every_route_to_sent_respects_the_cap(self):
        self.crm("init")
        day = ("--status", "sent", "--sent-date", "2026-12-20", "--daily-cap", "2")
        self.assertEqual([self.add(*day).returncode for _ in range(3)], [0, 0, 1])
        self.assertEqual(self.add(*day, "--force-cap").returncode, 0)
        self.assertEqual(self.add("--status", "sent", "--sent-date", "2026-12-21").returncode, 0)

        # Queued threads never count, and can only become "sent" through record-send.
        self.assertEqual(self.add("--daily-cap", "0").returncode, 0)
        blocked = self.crm("update", "T005", "--status", "sent")
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("record-send", blocked.stderr)
        self.assertEqual(self.crm("record-send", "T005", "--date", "2026-12-22").returncode, 0)
        for status in ("replied", "sent"):
            self.assertEqual(self.crm("update", "T005", "--status", status).returncode, 0)


if __name__ == "__main__":
    unittest.main()
