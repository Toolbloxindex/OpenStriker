"""Independently check the proposed counterexample using integer division."""
import json
from pathlib import Path

witness = json.loads(Path("witness.json").read_text())
n, factor = witness["n"], witness["factor"]
if type(n) != int or type(factor) != int or n < 0:
    raise SystemExit("Invalid witness")
value = n**2 + n + 41
if not (1 < factor < value and value % factor == 0):
    raise SystemExit("Witness does not establish compositeness")
print(f"Checked n={n}: {value} = {factor} x {value // factor}")
