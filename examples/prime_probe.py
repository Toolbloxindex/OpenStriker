"""Offline short lane. Search for a factor and leave a replayable witness."""
import json
from math import isqrt
from pathlib import Path
import sys

sys.stdin.read()
for n in range(100):
    value = n * n + n + 41
    for divisor in range(2, isqrt(value) + 1):
        if value % divisor == 0:
            Path("witness.json").write_text(json.dumps({"n": n, "factor": divisor}) + "\n")
            print(json.dumps({"status": "candidate",
                              "handoff": f"At n={n}, {value} has factor {divisor}. Replay witness.json."}))
            sys.exit(0)
print(json.dumps({"status": "continue", "handoff": "No factor through n=99. Extend the search."}))
