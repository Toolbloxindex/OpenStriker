"""Offline example of the stdin/stdout adapter protocol."""
import json
import sys
from pathlib import Path

sys.stdin.read()
path = Path("squares.json")
if not path.exists():
    path.write_text(json.dumps([n * n for n in range(10)]))
    report = ("continue", "Saved the squares in squares.json. Check adjacent differences next.")
else:
    squares = json.loads(path.read_text())
    gaps = [b - a for a, b in zip(squares, squares[1:])]
    assert gaps == list(range(1, 18, 2))
    report = ("candidate", "The nine adjacent differences are the first nine positive odd integers. Evidence in squares.json. Finite check only.")
print(json.dumps(dict(zip(("status", "handoff"), report))))
