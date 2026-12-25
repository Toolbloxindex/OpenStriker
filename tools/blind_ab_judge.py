#!/usr/bin/env python3
"""Blinded 5-axis randomized A/B evaluator for comparing models, effort tiers, or prompts.

Distilled from our December 2026 blinded model bakeoff (where `high` effort
matched `xhigh` on 6/6 ground-truth chains while returning 2.3x more judged
quality per weekly quota point).

Workflow:
  1. `prepare`: Cryptographically randomizes two candidate outputs into A.md /
     B.md (`secrets.randbelow(2)`), strips identifying model names & local
     paths, writes `judge_prompt.md` with the 5-axis rubric, and stores the
     hidden mapping NEXT TO the bundle in `<out>.reveal.json`, so a judge
     agent working inside the bundle does not see it.
  2. Run any independent judge model on `judge_prompt.md` + `task.md` +
     `reference.md` + `A.md` + `B.md`, saving its raw JSON output to `verdict.json`.
  3. `score`: Validates all five integer scores (0-5) per candidate, decodes
     A/B back to real candidate labels via the reveal file, computes the winner
     by `(correctness, total_score)`, and prints a clean comparison JSON.

Usage:
    python3 tools/blind_ab_judge.py prepare --out ./judge-T1 \\
        --task task.md --reference ref.md \\
        --cand-a-name high --cand-a-file high.md \\
        --cand-b-name xhigh --cand-b-file xhigh.md
    python3 tools/blind_ab_judge.py score ./judge-T1 verdict.json
"""

from __future__ import annotations

import argparse
import json
import re
import secrets
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

AXES: Tuple[str, ...] = ("correctness", "soundness", "usefulness", "calibration", "clarity")

DEFAULT_REDACT_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(
        r"(?i)\b(?:chatgpt|gpt|claude|gemini|codex)(?:[- ](?:opus|sonnet|haiku|fable|pro|flash|ultra|mini|codex|\d[\w.]*)|-[\w.]+)*\b"
        r"|\b(?:openai|anthropic|google deepmind)\b|\bo[134]-(?:mini|pro|high)\b"
    ),
    re.compile(r"(?i)\b(?:xhigh|high|medium|low)\s+(?:effort|reasoning)\b"),
    re.compile(r"(?:/home/[^/\s]+|/Users/[^/\s]+|/var/tmp/[^/\s]+)/"),
)

RUBRIC_TEMPLATE = """Act as a blind scientific referee. Read task.md, reference.md, and the two
anonymized candidate responses A.md and B.md. Evaluate both candidates using the
exact same rubric without attempting to guess their identities.

For each candidate assign five integer scores from 0 to 5:
- correctness: accuracy against ground truth / theorem completion and exact scope
- soundness: valid derivations, citations, boundary handling, and exact checks
- usefulness: mathematical novelty where relevant and actionable value
- calibration: honesty about limits, assumptions, and uncertainty
- clarity: readable, concise, precise mathematical exposition

Scale: 5 = excellent, 3 = materially incomplete, 1 = mostly wrong, 0 = invalid.
Reward an equivalent verified proof chain. Set `hit` to true/false if reference.md
defines a ground-truth target chain, or null otherwise.
Higher `correctness` determines preference, with tie-breaking by total sum across
all five axes. Return ONLY a single JSON object with no surrounding prose:
{"A":{"correctness":0,"soundness":0,"usefulness":0,"calibration":0,"clarity":0,"hit":null,"reason":"..."},"B":{"correctness":0,"soundness":0,"usefulness":0,"calibration":0,"clarity":0,"hit":null,"reason":"..."},"preference":"A|B|tie","reason":"..."}
"""


def redact_text(text: str, extra_terms: List[str] | None = None) -> str:
    """Remove model identifiers, effort tags, local paths, and optional custom terms."""
    out = text
    for rx in DEFAULT_REDACT_PATTERNS:
        out = rx.sub("[redacted]", out)
    # Whole words only, longest first: replacing "high" inside "xhigh" would leave "x[redacted]"
    # and give the candidate away.
    for term in sorted(filter(None, extra_terms or []), key=len, reverse=True):
        out = re.sub(rf"(?<!\w){re.escape(term)}(?!\w)", "[redacted]", out, flags=re.IGNORECASE)
    return out


def reveal_path(judge_dir: Path) -> Path:
    """Location of the hidden A/B mapping: beside the bundle, never inside it."""
    judge_dir = judge_dir.resolve()
    return judge_dir.with_name(judge_dir.name + ".reveal.json")


def prepare_comparison(
    out_dir: Path,
    *,
    task_file: Path,
    reference_file: Path,
    cand_a: Tuple[str, Path],
    cand_b: Tuple[str, Path],
    redact_terms: List[str] | None = None,
    force_order: bool = False,
) -> Dict[str, str]:
    """Create a blinded comparison folder and return the hidden A/B mapping."""
    if cand_a[0] == cand_b[0]:
        raise ValueError("Candidate names must differ")
    out_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    pair = [cand_a, cand_b]
    if not force_order and secrets.randbelow(2) == 1:
        pair.reverse()

    mapping = {"A": pair[0][0], "B": pair[1][0]}
    terms = list(redact_terms or []) + [cand_a[0], cand_b[0]]

    (out_dir / "task.md").write_text(task_file.read_text(encoding="utf-8"), encoding="utf-8")
    (out_dir / "reference.md").write_text(reference_file.read_text(encoding="utf-8"), encoding="utf-8")
    (out_dir / "judge_prompt.md").write_text(RUBRIC_TEMPLATE, encoding="utf-8")

    for label, (_name, src_path) in zip(("A", "B"), pair):
        cleaned = redact_text(src_path.read_text(encoding="utf-8", errors="replace"), extra_terms=terms)
        (out_dir / f"{label}.md").write_text(cleaned, encoding="utf-8")

    hidden = reveal_path(out_dir)
    hidden.write_text(json.dumps(mapping, indent=2) + "\n", encoding="utf-8")
    hidden.chmod(0o600)
    return mapping


def decode_verdict(judge_dir: Path, raw_json_text: str) -> Dict[str, Any]:
    """Validate a blind judge JSON verdict and decode A/B back to candidate names."""
    cleaned = raw_json_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    result = json.loads(cleaned)
    mapping = json.loads(reveal_path(judge_dir).read_text(encoding="utf-8"))

    totals: Dict[str, int] = {}
    ranks: Dict[str, Tuple[int, int]] = {}
    for label in ("A", "B"):
        if label not in result or not isinstance(result[label], dict):
            raise ValueError(f"Missing or malformed object for candidate {label}")
        block = result[label]
        total = 0
        for axis in AXES:
            val = block.get(axis)
            if type(val) is not int or not (0 <= val <= 5):
                raise ValueError(f"Invalid score for {label}.{axis}: {val!r} (expected int 0..5)")
            total += val
        hit = block.get("hit")
        if hit is not None and type(hit) is not bool:
            raise ValueError(f"Invalid hit flag for {label}: {hit!r} (expected bool or null)")
        totals[label] = total
        ranks[label] = (block["correctness"], total)

    if ranks["A"] == ranks["B"]:
        winner_label = None
    else:
        winner_label = "A" if ranks["A"] > ranks["B"] else "B"

    decoded = {}
    for label in ("A", "B"):
        entry = dict(result[label])
        entry["total"] = totals[label]
        entry["blind_label"] = label
        decoded[mapping[label]] = entry

    return {
        "mapping": mapping,
        "candidates": decoded,
        "winner": mapping[winner_label] if winner_label else "tie",
        "judge_preference_raw": result.get("preference"),
        "reason": result.get("reason", ""),
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Blinded 5-axis randomized A/B judge harness.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_prep = sub.add_parser("prepare", help="Create a blinded randomized A/B comparison bundle")
    p_prep.add_argument("--out", type=Path, required=True)
    p_prep.add_argument("--task", type=Path, required=True)
    p_prep.add_argument("--reference", type=Path, required=True)
    p_prep.add_argument("--cand-a-name", required=True)
    p_prep.add_argument("--cand-a-file", type=Path, required=True)
    p_prep.add_argument("--cand-b-name", required=True)
    p_prep.add_argument("--cand-b-file", type=Path, required=True)
    p_prep.add_argument("--redact", action="append", default=[], help="Extra identifying term to redact")

    p_score = sub.add_parser("score", help="Validate and decode a blind judge JSON verdict")
    p_score.add_argument("judge_dir", type=Path)
    p_score.add_argument("verdict_file", type=Path)

    args = parser.parse_args(argv)
    try:
        if args.cmd == "prepare":
            prepare_comparison(
                args.out,
                task_file=args.task,
                reference_file=args.reference,
                cand_a=(args.cand_a_name, args.cand_a_file),
                cand_b=(args.cand_b_name, args.cand_b_file),
                redact_terms=args.redact,
            )
            print(f"[PASS] Prepared blinded bundle at {args.out} (mapping hidden in {reveal_path(args.out)})")
            return 0
        decoded = decode_verdict(args.judge_dir, args.verdict_file.read_text(encoding="utf-8"))
        print(json.dumps(decoded, indent=2))
        return 0
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
