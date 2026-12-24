# Operational Utilities

Zero-dependency helper scripts distilled from running an unattended multi-agent research lab continuously over December 2026.

| Utility | Purpose | Safety Default |
|---|---|---|
| `freeze_inputs.py` | Copies prompts and reference papers into a read-only (`0444`) bundle with a `SHA256SUMS` manifest and verifies integrity before/after blind audits or model bakeoffs. | Non-destructive; aborts if a frozen file differs from source. |
| `file_mailbox.py` | Atomic `fcntl.flock`-locked Markdown mailbox (`send`, `unread`, `mark-read`) for durable asynchronous handoffs between a strategic Co-Lead and an unattended Research Coordinator. | `0o700` directory, `NamedTemporaryFile` + `fsync` + atomic replace. |
| `storage_hygiene.py` | Monitors `/tmp` vs `/var/tmp` free space and safely prunes disposable scratch folders (`.scratch`, `.work`, `work`, `scratch`, `tmp`) inside campaigns marked `status: done` or `status: stopped`. | `--dry-run` by default; never follows symlinks; supports `--protect <slug>` and optional `--execute --fstrim`. |

## Quick Usage

```sh
# 1. Freeze inputs before a blind audit or model comparison
python3 tools/freeze_inputs.py freeze --dest /tmp/frozen-task examples/question.txt examples/sample_paper.tex
python3 tools/freeze_inputs.py verify /tmp/frozen-task

# 2. Send and read an atomic mailbox note between leads
python3 tools/file_mailbox.py send /tmp/demo-mailbox "Prioritize Lean 4 formalization on candidate #3."
python3 tools/file_mailbox.py unread /tmp/demo-mailbox

# 3. Preview reclaimable scratch space across finished campaigns (read-only dry-run)
python3 tools/storage_hygiene.py --campaigns-dir /path/to/campaigns
```
