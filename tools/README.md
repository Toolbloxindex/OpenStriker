# Operational & Scientist Utilities

Zero-dependency helper scripts distilled from running an autonomous multi-agent STEM research lab continuously over December 2026.

| Utility | Purpose | Safety Default |
|---|---|---|
| `init_problem.py` | Scaffolds a verification-ready STEM problem folder (`question.txt`, `PLAN.md`, monochrome `paper.tex`, zero-float `verify_certificate.py`, `STATEMENT_CHECK.md`, `lane.json`). | Refuses to overwrite existing files unless `--force` is passed. |
| `preflight_release.py` | One-command multi-gate release checker running `manuscript_lint.py`, `zero_float_audit.py --replay`, `scan_lean_bans.py` + `STATEMENT_CHECK.md` (`<= 60` lines), and `visual_pdf_gate.py`. | Read-only; exits non-zero if any applicable gate fails. |
| `blind_ab_judge.py` | Randomized 5-axis blinded A/B evaluator (`prepare` / `score`) with automatic model-name/path redaction and `reveal.json` decoding for fair model or prompt bakeoffs. | `0o700` output directory; strict integer 0-5 schema validation. |
| `freeze_inputs.py` | Copies prompts and reference papers into a read-only (`0444`) bundle with a `SHA256SUMS` manifest and verifies integrity before/after blind audits or model bakeoffs. | Non-destructive; aborts if a frozen file differs from source. |
| `file_mailbox.py` | Atomic `fcntl.flock`-locked Markdown mailbox (`send`, `unread`, `mark-read`) for durable asynchronous handoffs between a strategic Co-Lead and an unattended Research Coordinator. | `0o700` directory, `NamedTemporaryFile` + `fsync` + atomic replace. |
| `storage_hygiene.py` | Monitors `/tmp` vs `/var/tmp` free space and safely prunes disposable scratch folders (`.scratch`, `.work`, `work`, `scratch`, `tmp`) inside campaigns marked `status: done` or `status: stopped`. | `--dry-run` by default; never follows symlinks; supports `--protect <slug>` and optional `--execute --fstrim`. |
| `outreach_crm.py` | Plain-Markdown Research Outreach CRM, paced daily send queue (`--daily-cap 6`), journal tracker, follow-up reminders, and strictly PII-redacted aggregate metrics exporter (`export-metrics`). | Hard daily send cap on `add` and `record-send` (`--force-cap` overrides); export aborts on any email/secret match. |
| `lab_watch.py` | Zero-token baseline-diffing event watcher across lane workspaces, `file_mailbox` directories, and health commands. Exits with code `10` + JSON alert only on *new* changes (0 LLM tokens while healthy). | Saves initial baseline so known issues never cause wake loops. |
| `safe_backup.py` | Private Git backup utility that strips `.lake`, `node_modules`, `.env*`, `*.env`, SQLite DBs, and large binaries (`> 5 MB`), backed by a mandatory pre-commit regex secret scanner. | `--dry-run` by default; exits with code `2` before copying if any token/key is detected, two sources would overwrite the same backup path, or `--dest` is also a source. |

## Quick Usage

```sh
# 1. Scaffold a new STEM problem workspace
python3 tools/init_problem.py /tmp/demo-problem --title "Upper Bound for Problem X" --domain math

# 2. Run the unified multi-gate release preflight on a paper directory
python3 tools/preflight_release.py examples/worked_lp_dual_certificate

# 3. Freeze inputs before a blind audit or model comparison
python3 tools/freeze_inputs.py freeze --dest /tmp/frozen-task examples/question.txt examples/sample_paper.tex
python3 tools/freeze_inputs.py verify /tmp/frozen-task

# 4. Run a blinded randomized 5-axis A/B evaluation between two models/prompts
python3 tools/blind_ab_judge.py --help

# 5. Send and read an atomic mailbox note between leads
python3 tools/file_mailbox.py send /tmp/demo-mailbox "Prioritize Lean 4 formalization on candidate #3."
python3 tools/file_mailbox.py unread /tmp/demo-mailbox

# 6. Preview reclaimable scratch space across finished campaigns (read-only dry-run)
python3 tools/storage_hygiene.py --campaigns-dir /path/to/campaigns

# 7. Track paced specialist outreach (<= 6 emails/day) and export PII-free metrics
python3 tools/outreach_crm.py init /tmp/demo-crm
python3 tools/outreach_crm.py queue /tmp/demo-crm --daily-cap 6
python3 tools/outreach_crm.py export-metrics /tmp/demo-crm

# 8. Watch lanes and mailbox with zero LLM token burn while healthy
python3 tools/lab_watch.py --watch-dir ./demo-work --mailbox /tmp/demo-mailbox --state-file /tmp/watch.json --once

# 9. Preview a secret-scanned backup (read-only dry-run by default)
python3 tools/safe_backup.py --source ./examples --dest /tmp/demo-backup
```
