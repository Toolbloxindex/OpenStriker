#!/usr/bin/env python3
"""Blocking catalog hygiene and anti-inflation linter for research portfolios.

Prevents autonomous overnight runs from inflating breakthrough tiers or leaving
superseded predecessors in top-level highlights. Validates a JSON catalog file
with schema:
  {
    "max_highlights": 15,
    "selected_highlights": ["slug-a", ...],
    "majors": ["slug-a", "slug-b", ...],
    "flagships": ["slug-c", ...],
    "superseded": ["old-slug", ...],
    "entries": [
      {"slug": "slug-a", "impact": "major", "selectedHighlight": true, ...}
    ]
  }

Enforces:
1. len(selected_highlights) <= max_highlights (default 15).
2. selected_highlights is a STRICT subset of majors (never 1-to-1 identical).
3. Zero duplicates within any tier list and zero overlap between majors and flagships.
4. Zero superseded predecessors remaining inside selected_highlights or majors.
5. Exact sync between tier lists and per-entry fields ("impact", "selectedHighlight"),
   in both directions: every listed slug needs a matching entry, and vice versa.
6. Zero Unicode em dashes (U+2014) anywhere in catalog text, including JSON-escaped ones.
7. Zero case-insensitive duplicate taxonomy labels in `subject_area` or `subject`
   (e.g., `"68 Computer Science"` vs `"68 Computer science"`).
8. At least one entry: an empty catalog is an error, never a pass.

Exit status 0 if clean, 1 on any violation, 2 on missing file / malformed JSON.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def lint_catalog(catalog_path: Path, *, default_cap: int = 15) -> tuple[str, list[str]]:
    raw = catalog_path.read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object with tier lists and 'entries' (see --help for the schema)")
    errors: list[str] = []

    cap = int(data.get("max_highlights", default_cap))
    hl_list = list(data.get("selected_highlights", []))
    maj_list = list(data.get("majors", []))
    flag_list = list(data.get("flagships", []))
    superseded = set(data.get("superseded", []))
    entries = list(data.get("entries", []))

    if not entries:
        errors.append("Catalog has no entries; nothing was checked.")

    hl_set, maj_set, flag_set = set(hl_list), set(maj_list), set(flag_list)

    if len(hl_list) != len(hl_set):
        errors.append("Duplicate slugs in selected_highlights.")
    if len(maj_list) != len(maj_set):
        errors.append("Duplicate slugs in majors.")
    if len(flag_list) != len(flag_set):
        errors.append("Duplicate slugs in flagships.")

    if len(hl_list) > cap:
        errors.append(f"Selected Highlights cap exceeded: {len(hl_list)} > {cap}.")
    if hl_set and hl_set == maj_set:
        errors.append("selected_highlights must be a strict subset of majors, never identical.")
    if not hl_set.issubset(maj_set):
        errors.append(f"selected_highlights missing from majors: {sorted(hl_set - maj_set)}")

    overlap = sorted(maj_set & flag_set)
    if overlap:
        errors.append(f"Slugs present in both majors and flagships: {overlap}")

    bad_hl_sup = sorted(hl_set & superseded)
    if bad_hl_sup:
        errors.append(f"Superseded predecessors still in selected_highlights: {bad_hl_sup}")
    bad_maj_sup = sorted(maj_set & superseded)
    if bad_maj_sup:
        errors.append(f"Superseded predecessors still in majors: {bad_maj_sup}")

    seen_entries: set[str] = set()
    taxonomy_variants: dict[tuple[str, str], set[str]] = {}
    for entry in entries:
        slug = entry.get("slug")
        if not slug:
            errors.append("Catalog entry missing 'slug'.")
            continue
        if slug in seen_entries:
            errors.append(f"Duplicate entry slug: {slug}")
        seen_entries.add(slug)

        for field in ("subject_area", "subject"):
            val = entry.get(field)
            if isinstance(val, str) and val.strip():
                key = (field, val.strip().lower())
                taxonomy_variants.setdefault(key, set()).add(val.strip())

        sh = entry.get("selectedHighlight")
        imp = entry.get("impact")
        if sh is True and slug not in hl_set:
            errors.append(f"Entry has selectedHighlight=true for non-highlight slug: {slug}")
        if sh is not True and slug in hl_set:
            errors.append(f"Entry lacks selectedHighlight=true for highlight slug: {slug}")
        if imp == "major" and slug not in maj_set:
            errors.append(f"Entry has impact='major' for non-major slug: {slug}")
        if imp != "major" and slug in maj_set:
            errors.append(f"Entry has impact={imp!r} for major slug: {slug}")
        if imp == "flagship" and slug not in flag_set:
            errors.append(f"Entry has impact='flagship' for non-flagship slug: {slug}")
        if imp != "flagship" and slug in flag_set:
            errors.append(f"Entry has impact={imp!r} for flagship slug: {slug}")

    for label, slugs in (("selected_highlights", hl_set), ("majors", maj_set), ("flagships", flag_set)):
        missing = sorted(slugs - seen_entries)
        if missing:
            errors.append(f"Slugs in {label} have no catalog entry: {missing}")

    for (field, _norm), variants in sorted(taxonomy_variants.items()):
        if len(variants) > 1:
            errors.append(f"Case-inconsistent {field} taxonomy variants: {sorted(variants)}")

    # json.dumps writes the em dash as an ASCII escape by default, so check the decoded text too.
    if "\u2014" in raw or "\u2014" in json.dumps(data, ensure_ascii=False):
        errors.append(f"Unicode em dash (U+2014) found in {catalog_path.name}.")

    summary = (
        f"Catalog Summary: Selected Highlights={len(hl_list)} (cap {cap}), "
        f"Majors={len(maj_set)}, Flagships={len(flag_set)}, Entries={len(entries)}"
    )
    return summary, errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("catalog", type=Path, help="Path to JSON research catalog")
    ap.add_argument("--cap", type=int, default=15, help="Default max highlights cap (default: 15)")
    args = ap.parse_args(argv)

    if not args.catalog.is_file():
        print(f"[ERROR] Missing catalog file: {args.catalog}", file=sys.stderr)
        return 2

    try:
        summary, errors = lint_catalog(args.catalog, default_cap=args.cap)
    except ValueError as exc:  # includes json.JSONDecodeError
        print(f"[ERROR] {args.catalog}: {exc}", file=sys.stderr)
        return 2
    print(summary)
    if errors:
        print(f"FAILED ({len(errors)} violation(s)):")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("PASSED: 0 violations.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
