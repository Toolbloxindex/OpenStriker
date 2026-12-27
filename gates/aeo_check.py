#!/usr/bin/env python3
"""Answer Engine Optimization (AEO) and catalog parity gate.

Verifies that a static build directory (or live base URL) publishes consistent,
machine-readable discovery endpoints:
  - /llms.txt (non-empty, zero em dashes, optional parity check with catalog size)
  - /research-catalog.json (valid JSON array, highlight cap <= max_highlights, zero em dashes)
  - /sitemap.xml (optional check when present)

Usage:
    python3 gates/aeo_check.py --dir ./dist
    python3 gates/aeo_check.py --base-url https://example.org
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Tuple


def _fetch_url(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "OpenStriker-AEO-Check/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status} for {url}")
        return resp.read().decode("utf-8", errors="replace")


def check_aeo_payloads(
    llms_txt: str,
    catalog_raw: str,
    sitemap_xml: str | None = None,
    *,
    max_highlights: int = 15,
    require_count_mention: bool = False,
) -> Tuple[Dict[str, Any], List[str]]:
    """Validate llms.txt, research-catalog.json, and optional sitemap.xml."""
    errors: List[str] = []
    if not llms_txt.strip():
        errors.append("llms.txt is empty")
    if "\u2014" in llms_txt:
        errors.append("llms.txt contains literal em dash (U+2014)")

    try:
        catalog = json.loads(catalog_raw)
    except json.JSONDecodeError as exc:
        errors.append(f"research-catalog.json is invalid JSON: {exc}")
        return {"entries": 0, "highlights": 0}, errors

    # json.dumps writes the em dash as an ASCII escape by default, so check the decoded text too.
    if "\u2014" in catalog_raw or "\u2014" in json.dumps(catalog, ensure_ascii=False):
        errors.append("research-catalog.json contains em dash (U+2014)")

    entries = catalog.get("entries", catalog.get("items")) if isinstance(catalog, dict) else catalog
    if not isinstance(entries, list):
        errors.append("research-catalog.json must decode to a list or object with 'entries'/'items'")
        return {"entries": 0, "highlights": 0}, errors

    highlights = [
        item for item in entries
        if isinstance(item, dict) and (item.get("selectedHighlight") or item.get("highlight"))
    ]
    if len(highlights) > max_highlights:
        errors.append(f"Selected highlights ({len(highlights)}) exceed hard cap ({max_highlights})")

    if require_count_mention and str(len(entries)) not in llms_txt:
        errors.append(f"llms.txt does not mention catalog entry count ({len(entries)})")

    if sitemap_xml is not None:
        if "<urlset" not in sitemap_xml and "<sitemapindex" not in sitemap_xml:
            errors.append("sitemap.xml missing <urlset> or <sitemapindex>")

    summary = {
        "entries": len(entries),
        "highlights": len(highlights),
        "llms_txt_bytes": len(llms_txt.encode("utf-8")),
        "sitemap_checked": sitemap_xml is not None,
    }
    return summary, errors


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify AEO endpoints (/llms.txt, /research-catalog.json, /sitemap.xml).")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--dir", type=Path, help="Local built web directory containing llms.txt and research-catalog.json")
    source.add_argument("--base-url", type=str, help="Live site base URL (e.g. https://example.org)")
    parser.add_argument("--max-highlights", type=int, default=15, help="Hard Selected Highlights cap (default 15)")
    parser.add_argument("--require-count-mention", action="store_true", help="Require total entry count to appear in llms.txt")
    args = parser.parse_args(argv)

    try:
        if args.dir is not None:
            llms_txt = (args.dir / "llms.txt").read_text(encoding="utf-8")
            catalog_raw = (args.dir / "research-catalog.json").read_text(encoding="utf-8")
            sm_path = args.dir / "sitemap.xml"
            sitemap_xml = sm_path.read_text(encoding="utf-8") if sm_path.exists() else None
        else:
            base = args.base_url.rstrip("/")
            llms_txt = _fetch_url(f"{base}/llms.txt")
            catalog_raw = _fetch_url(f"{base}/research-catalog.json")
            try:
                sitemap_xml = _fetch_url(f"{base}/sitemap.xml")
            except Exception:
                sitemap_xml = None
    except Exception as exc:
        print(f"[ERROR] Failed to load AEO endpoints: {exc}", file=sys.stderr)
        return 2

    summary, errors = check_aeo_payloads(
        llms_txt,
        catalog_raw,
        sitemap_xml,
        max_highlights=args.max_highlights,
        require_count_mention=args.require_count_mention,
    )
    print(
        f"AEO summary: entries={summary['entries']}, highlights={summary['highlights']}, "
        f"llms_txt={summary['llms_txt_bytes']}B, sitemap_checked={summary['sitemap_checked']}"
    )
    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1
    print("[PASS] AEO and catalog parity checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
