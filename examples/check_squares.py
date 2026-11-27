"""Independently check the finite square table in the demo workspace."""
import json
from pathlib import Path

expected = [i ** 2 for i in range(10)]
if json.loads(Path("squares.json").read_text()) != expected:
    raise SystemExit("Square table mismatch")
print("All ten squares match.")
