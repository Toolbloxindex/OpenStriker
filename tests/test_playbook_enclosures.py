import re
import shlex
import subprocess
import unittest
from fractions import Fraction
from itertools import combinations_with_replacement, product
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAYBOOK = ROOT / "playbooks" / "07-exact-certificates-and-lean4-craft.md"


def playbook_function(name):
    """Run the snippet readers copy, so the text and the test cannot drift apart."""
    for block in re.findall(r"```python\n(.*?)```", PLAYBOOK.read_text(encoding="utf-8"), re.S):
        if f"def {name}(" in block:
            scope = {"Fraction": Fraction}
            exec(block, scope)
            return scope[name]
    raise AssertionError(f"{PLAYBOOK.name} has no snippet defining {name}")


class TestPlaybookEnclosures(unittest.TestCase):
    def test_signed_interval_products_are_enclosed(self):
        mul = playbook_function("mul_outward")
        intervals = list(combinations_with_replacement(range(-4, 5), 2))
        same_endpoint_misses = 0
        for base in (1, 3, 16):
            for (a, b), (c, d) in product(intervals, repeat=2):
                values = [p * q for p in range(a, b + 1) for q in range(c, d + 1)]
                lo, hi = mul(a, b, c, d, base)
                self.assertTrue(lo * base <= min(values) and max(values) <= hi * base, (a, b, c, d, base))
                self.assertTrue(min(values) < (lo + 1) * base and (hi - 1) * base < max(values))
                same_endpoint_misses += a * c // base * base > min(values)
        # The grid must be able to expose the two-product shortcut.
        self.assertGreater(same_endpoint_misses, 0)
        with self.assertRaises(ValueError):
            mul(0, 1, 0, 1, -16)

    def test_log_bounds_hold_for_both_signs(self):
        bounds = playbook_function("log1p_bounds")
        for k in range(-16, 17):
            t = Fraction(k, 64)
            # Independent reference: log(1 + t) = 2 atanh(z), z = t / (2 + t).
            z = Fraction(t, 2 + t)
            ref = 2 * sum(Fraction(z ** (2 * j + 1), 2 * j + 1) for j in range(20))
            err = 2 * Fraction(abs(z) ** 41, 41 * (1 - z * z))
            for n in range(1, 13):
                lo, hi = bounds(t, n)
                self.assertTrue(lo <= ref - err and ref + err <= hi, (t, n))

    def test_documented_memwatch_command_runs(self):
        readme = (ROOT / "gates" / "README.md").read_text(encoding="utf-8")
        commands = re.findall(r"^bash gates/lean4/lean_memwatch\.sh.*$", readme, re.M)
        self.assertTrue(commands)
        for command in commands:
            self.assertNotIn("--execute", command)
            proc = subprocess.run(shlex.split(command), cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)


if __name__ == "__main__":
    unittest.main()
