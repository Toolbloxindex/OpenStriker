#!/usr/bin/env python3
"""Pull the final {"status": ..., "handoff": ...} object out of a model's reply.

Models often wrap the JSON in a code fence or add prose around it. This scans for
every JSON object in the text and prints the last one that has both fields, which
is what harness.py expects on stdout. Used by the example adapters.

Usage:
    python3 adapters/extract_report.py reply.txt
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def extract_report(text: str) -> dict:
    """Return the last JSON object in text with "status" and "handoff" fields."""
    decoder = json.JSONDecoder()
    report = None
    pos = text.find("{")
    while pos >= 0:
        try:
            obj, end = decoder.raw_decode(text, pos)
        except ValueError:
            end = pos + 1
        else:
            if "status" in obj and "handoff" in obj:
                report = {"status": obj["status"], "handoff": obj["handoff"]}
        pos = text.find("{", end)
    if report is None:
        raise ValueError('no JSON object with "status" and "handoff" found in the model reply')
    return report


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: extract_report.py <reply-file>", file=sys.stderr)
        return 2
    try:
        report = extract_report(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"Adapter error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
