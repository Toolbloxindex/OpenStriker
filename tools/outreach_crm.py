#!/usr/bin/env python3
"""Markdown Research Outreach CRM, Paced Send Queue, and PII-Redacted Metrics Exporter.

Zero-dependency tool for tracking specialist correspondence, journal submissions,
follow-up reminders, and hard daily send caps (default <= 6 emails/day) in plain
Markdown files, while exporting strictly anonymized aggregate JSON metrics.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DEFAULT_DAILY_CAP = 6

VALID_STATUSES = {
    "queued",
    "sent",
    "replied",
    "coauthoring",
    "cited",
    "journal_submitted",
    "deferred",
    "closed",
}

EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
LOCAL_PATH_RE = re.compile(r"(?:file://)?(?:/mnt/[a-zA-Z]|/root|/srv|/var|/home|/Users)/[^\s),;\"']+")
SECRET_RE = re.compile(
    r"\b(?:bearer|password|passwd|secret|api[ _-]?key|token)\b"
    r"|\b(?:sk[-_]|gh[pousr]_|github_pat_|AKIA|eyJ)[\w.-]+",
    re.I,
)
DOI_RE = re.compile(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+")
ARXIV_RE = re.compile(r"\barXiv:\d{4}\.\d{4,5}(?:v\d+)?\b", re.I)

CRM_HEADER = """# Research Outreach CRM

> Plain-text tracker for paced academic correspondence (default cap: <= 6 emails/day).
> Keep this file private if it contains personal email addresses; use `export-metrics` for public summaries.

| id | domain | paper_slug | recipient | affiliation | email | status | sent_date | followup_date | notes |
|---|---|---|---|---|---|---|---|---|---|
"""

JOURNALS_HEADER = """# Peer-Reviewed Journal Submissions

| id | paper_slug | journal | submitted_date | status | notes |
|---|---|---|---|---|---|
"""

CRM_COLS = [
    "id",
    "domain",
    "paper_slug",
    "recipient",
    "affiliation",
    "email",
    "status",
    "sent_date",
    "followup_date",
    "notes",
]

JOURNAL_COLS = ["id", "paper_slug", "journal", "submitted_date", "status", "notes"]


def _today_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def _clean_cell(val: str) -> str:
    return str(val or "").replace("|", "/").replace("\n", " ").strip()


def parse_md_table(path: Path, expected_cols: List[str]) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    rows: List[Dict[str, str]] = []
    lines = path.read_text(encoding="utf-8").splitlines()
    header: Optional[List[str]] = None
    for line in lines:
        s = line.strip()
        if not s.startswith("|") or not s.endswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if all(set(c) <= {"-", ":", " "} for c in cells):
            continue
        if len(cells) < len(expected_cols):
            cells.extend([""] * (len(expected_cols) - len(cells)))
        row = {col: cells[i] for i, col in enumerate(expected_cols)}
        rows.append(row)
    return rows


def write_md_table(path: Path, header_text: str, cols: List[str], rows: List[Dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    out_lines = [header_text.rstrip("\n")]
    for r in rows:
        vals = [_clean_cell(r.get(c, "")) for c in cols]
        out_lines.append("| " + " | ".join(vals) + " |")
    path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")


def redact_text(text: str) -> str:
    out = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    out = LOCAL_PATH_RE.sub("[REDACTED_PATH]", out)
    out = SECRET_RE.sub("[REDACTED_SECRET]", out)
    return out


def sends_on(rows: List[Dict[str, str]], day: str) -> int:
    return sum(1 for r in rows if r.get("sent_date") == day)


def cap_blocks(rows: List[Dict[str, str]], day: str, args: argparse.Namespace) -> bool:
    """Print a message and return True when another send on day would exceed the daily cap."""
    sent = sends_on(rows, day)
    if sent < args.daily_cap or args.force_cap:
        return False
    print(
        f"BLOCKED: daily pacing cap reached ({sent}/{args.daily_cap} sent on {day}). "
        "Wait until tomorrow to protect academic etiquette.",
        file=sys.stderr,
    )
    return True


def cmd_init(args: argparse.Namespace) -> int:
    root = Path(args.dir)
    root.mkdir(parents=True, exist_ok=True)
    crm = root / "CRM.md"
    journals = root / "JOURNALS.md"
    if not crm.exists() or args.force:
        crm.write_text(CRM_HEADER, encoding="utf-8")
    if not journals.exists() or args.force:
        journals.write_text(JOURNALS_HEADER, encoding="utf-8")
    print(f"Initialized outreach CRM workspace in {root}")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    status = args.status.lower()
    if status not in VALID_STATUSES:
        print(f"Error: status must be one of {sorted(VALID_STATUSES)}", file=sys.stderr)
        return 2
    crm = Path(args.dir) / "CRM.md"
    rows = parse_md_table(crm, CRM_COLS)
    next_id = f"T{len(rows) + 1:03d}"
    row = {
        "id": args.id or next_id,
        "domain": args.domain.lower(),
        "paper_slug": args.paper,
        "recipient": args.recipient,
        "affiliation": args.affiliation or "",
        "email": args.email or "",
        "status": status,
        "sent_date": args.sent_date or (_today_utc() if status == "sent" else ""),
        "followup_date": args.followup_date or "",
        "notes": args.notes or "",
    }
    if any(r["id"] == row["id"] for r in rows):
        print(f"Error: thread id {row['id']} already exists", file=sys.stderr)
        return 2
    if row["sent_date"] and cap_blocks(rows, row["sent_date"], args):
        return 1
    rows.append(row)
    write_md_table(crm, CRM_HEADER, CRM_COLS, rows)
    print(f"Added thread {row['id']} ({row['status']}) for paper {row['paper_slug']}")
    return 0


def cmd_add_journal(args: argparse.Namespace) -> int:
    journals = Path(args.dir) / "JOURNALS.md"
    rows = parse_md_table(journals, JOURNAL_COLS)
    next_id = f"J{len(rows) + 1:03d}"
    row = {
        "id": args.id or next_id,
        "paper_slug": args.paper,
        "journal": args.journal,
        "submitted_date": args.submitted_date or _today_utc(),
        "status": args.status,
        "notes": args.notes or "",
    }
    rows.append(row)
    write_md_table(journals, JOURNALS_HEADER, JOURNAL_COLS, rows)
    print(f"Added journal submission {row['id']} ({row['journal']})")
    return 0


def cmd_queue(args: argparse.Namespace) -> int:
    crm = Path(args.dir) / "CRM.md"
    rows = parse_md_table(crm, CRM_COLS)
    day = args.date or _today_utc()
    sent_today = [r for r in rows if r.get("sent_date") == day]
    remaining = max(0, args.daily_cap - len(sent_today))
    queued = [r for r in rows if r.get("status") == "queued"]
    eligible = queued[:remaining]
    payload = {
        "date": day,
        "daily_cap": args.daily_cap,
        "sent_today": len(sent_today),
        "remaining_slots": remaining,
        "total_queued": len(queued),
        "next_batch_ids": [r["id"] for r in eligible],
    }
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(
            f"Date: {day} | Sent today: {len(sent_today)}/{args.daily_cap} "
            f"| Remaining slots: {remaining} | Queued: {len(queued)}"
        )
        for r in eligible:
            print(f"  - {r['id']} [{r['domain']}] {r['paper_slug']} -> {r['recipient']} ({r['affiliation']})")
    return 0


def cmd_record_send(args: argparse.Namespace) -> int:
    crm = Path(args.dir) / "CRM.md"
    rows = parse_md_table(crm, CRM_COLS)
    day = args.date or _today_utc()
    if cap_blocks(rows, day, args):
        return 1
    found = False
    for r in rows:
        if r["id"] == args.id:
            r["status"] = "sent"
            r["sent_date"] = day
            if args.followup_days > 0:
                d0 = dt.date.fromisoformat(day)
                r["followup_date"] = (d0 + dt.timedelta(days=args.followup_days)).isoformat()
            found = True
            break
    if not found:
        print(f"Error: thread id {args.id} not found", file=sys.stderr)
        return 2
    write_md_table(crm, CRM_HEADER, CRM_COLS, rows)
    print(f"Recorded send for {args.id} on {day} ({sends_on(rows, day)}/{args.daily_cap} today)")
    return 0


def cmd_update(args: argparse.Namespace) -> int:
    status = args.status.lower()
    if status not in VALID_STATUSES:
        print(f"Error: status must be one of {sorted(VALID_STATUSES)}", file=sys.stderr)
        return 2
    crm = Path(args.dir) / "CRM.md"
    rows = parse_md_table(crm, CRM_COLS)
    for r in rows:
        if r["id"] == args.id:
            if status == "sent" and not r["sent_date"]:
                print(f"Error: use record-send to mark {args.id} as sent, so the daily cap applies", file=sys.stderr)
                return 2
            r["status"] = status
            if args.followup_date is not None:
                r["followup_date"] = args.followup_date
            if args.notes:
                r["notes"] = (r["notes"] + "; " + args.notes).strip("; ")
            write_md_table(crm, CRM_HEADER, CRM_COLS, rows)
            print(f"Updated {args.id} -> {status}")
            return 0
    print(f"Error: thread id {args.id} not found", file=sys.stderr)
    return 2


def cmd_reminders(args: argparse.Namespace) -> int:
    crm = Path(args.dir) / "CRM.md"
    rows = parse_md_table(crm, CRM_COLS)
    day = args.date or _today_utc()
    due: List[Dict[str, str]] = []
    for r in rows:
        fdate = r.get("followup_date", "").strip()
        if fdate and fdate <= day and r.get("status") not in {"closed", "deferred"}:
            due.append(r)
    if args.json:
        print(json.dumps({"date": day, "due_count": len(due), "due_ids": [r["id"] for r in due]}, indent=2))
    else:
        print(f"Due follow-ups as of {day}: {len(due)}")
        for r in due:
            print(f"  - {r['id']} (due {r['followup_date']}, status={r['status']}): {r['paper_slug']}")
    return 0


def cmd_export_metrics(args: argparse.Namespace) -> int:
    """Export strictly PII-free aggregate metrics safe for public reports."""
    root = Path(args.dir)
    rows = parse_md_table(root / "CRM.md", CRM_COLS)
    jrows = parse_md_table(root / "JOURNALS.md", JOURNAL_COLS)

    by_status: Dict[str, int] = {}
    by_domain: Dict[str, int] = {}
    by_date: Dict[str, int] = {}
    unique_papers = set()
    public_identifiers = set()

    for r in rows:
        st = r.get("status", "unknown").lower()
        dom = r.get("domain", "other").lower()
        by_status[st] = by_status.get(st, 0) + 1
        by_domain[dom] = by_domain.get(dom, 0) + 1
        if r.get("paper_slug"):
            unique_papers.add(r["paper_slug"])
        sd = r.get("sent_date", "").strip()
        if sd:
            by_date[sd] = by_date.get(sd, 0) + 1
        notes_clean = redact_text(r.get("notes", ""))
        for m in DOI_RE.findall(notes_clean):
            public_identifiers.add(m)
        for m in ARXIV_RE.findall(notes_clean):
            public_identifiers.add(m)

    sent_total = sum(1 for r in rows if r.get("sent_date", "").strip())
    max_per_day = max(by_date.values()) if by_date else 0

    j_by_status: Dict[str, int] = {}
    for jr in jrows:
        jst = jr.get("status", "unknown").lower()
        j_by_status[jst] = j_by_status.get(jst, 0) + 1

    payload = {
        "privacy_guarantee": "Strictly anonymized aggregate counts; zero names, emails, or local paths.",
        "total_threads": len(rows),
        "emails_sent": sent_total,
        "unique_papers_covered": len(unique_papers),
        "max_emails_sent_single_day": max_per_day,
        "by_status": dict(sorted(by_status.items())),
        "by_domain": dict(sorted(by_domain.items())),
        "journals": {
            "total_submissions": len(jrows),
            "by_status": dict(sorted(j_by_status.items())),
        },
        "public_identifiers_referenced": sorted(public_identifiers),
    }

    encoded = json.dumps(payload, indent=2)
    # Final defensive assertion: exported JSON must never contain an email address or secret
    if EMAIL_RE.search(encoded) or SECRET_RE.search(encoded):
        print("Error: PII/secret leak detected during export; aborting.", file=sys.stderr)
        return 2

    if args.out:
        Path(args.out).write_text(encoded + "\n", encoding="utf-8")
        print(f"Wrote anonymized outreach metrics to {args.out}")
    else:
        print(encoded)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Markdown Research Outreach CRM and Paced Send Queue")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Initialize a new CRM directory")
    p_init.add_argument("dir")
    p_init.add_argument("--force", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_add = sub.add_parser("add", help="Add a specialist thread to CRM.md")
    p_add.add_argument("dir")
    p_add.add_argument("--id", default="")
    p_add.add_argument("--domain", required=True)
    p_add.add_argument("--paper", required=True)
    p_add.add_argument("--recipient", required=True)
    p_add.add_argument("--affiliation", default="")
    p_add.add_argument("--email", default="")
    p_add.add_argument("--status", default="queued")
    p_add.add_argument("--sent-date", default="")
    p_add.add_argument("--followup-date", default="")
    p_add.add_argument("--notes", default="")
    p_add.add_argument("--daily-cap", type=int, default=DEFAULT_DAILY_CAP)
    p_add.add_argument("--force-cap", action="store_true", help="Record a send above the cap, e.g. when importing history")
    p_add.set_defaults(func=cmd_add)

    p_j = sub.add_parser("add-journal", help="Record a peer-reviewed journal submission")
    p_j.add_argument("dir")
    p_j.add_argument("--id", default="")
    p_j.add_argument("--paper", required=True)
    p_j.add_argument("--journal", required=True)
    p_j.add_argument("--submitted-date", default="")
    p_j.add_argument("--status", default="under_review")
    p_j.add_argument("--notes", default="")
    p_j.set_defaults(func=cmd_add_journal)

    p_q = sub.add_parser("queue", help="Show remaining daily send budget and eligible queued threads")
    p_q.add_argument("dir")
    p_q.add_argument("--daily-cap", type=int, default=DEFAULT_DAILY_CAP)
    p_q.add_argument("--date", default="")
    p_q.add_argument("--json", action="store_true")
    p_q.set_defaults(func=cmd_queue)

    p_rs = sub.add_parser("record-send", help="Mark a queued thread as sent (enforces daily pacing cap)")
    p_rs.add_argument("dir")
    p_rs.add_argument("id")
    p_rs.add_argument("--daily-cap", type=int, default=DEFAULT_DAILY_CAP)
    p_rs.add_argument("--date", default="")
    p_rs.add_argument("--followup-days", type=int, default=14)
    p_rs.add_argument("--force-cap", action="store_true")
    p_rs.set_defaults(func=cmd_record_send)

    p_up = sub.add_parser("update", help="Update thread status or notes")
    p_up.add_argument("dir")
    p_up.add_argument("id")
    p_up.add_argument("--status", required=True)
    p_up.add_argument("--followup-date", default=None)
    p_up.add_argument("--notes", default="")
    p_up.set_defaults(func=cmd_update)

    p_rem = sub.add_parser("reminders", help="List threads with due follow-up dates")
    p_rem.add_argument("dir")
    p_rem.add_argument("--date", default="")
    p_rem.add_argument("--json", action="store_true")
    p_rem.set_defaults(func=cmd_reminders)

    p_exp = sub.add_parser("export-metrics", help="Export strictly PII-redacted aggregate metrics JSON")
    p_exp.add_argument("dir")
    p_exp.add_argument("--out", default="")
    p_exp.set_defaults(func=cmd_export_metrics)

    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
