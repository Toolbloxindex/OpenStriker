# 03. Quota Floors, Memory Safety, and Long-Run Stability

Running autonomous multi-agent research on a single desktop (such as a 24-32 GiB Linux or WSL 2 machine) breaks in predictable operational ways long before it runs out of math ideas. These are the exact guards that kept our lab stable across hundreds of runs.

## 1. Hard Multi-Provider Quota Floors

Never rely on prompt instructions like "be careful with quota." Enforce mechanical hard floors in your wrapper or `supervisor.py` `"admit"` hook (`adapters/quota_guard.py`):

- **Separate reserve floors per provider:** For example, keep a hard floor of `15%` to `25%` on primary reasoning providers so you always retain headroom for urgent bug fixes, audits, or unrelated projects.
- **Step down concurrency near the floor:** Drop from 2 concurrent discovery slots to 1 when remaining quota approaches within `3-5` percentage points of your floor, and block launches `1-2` percentage points above the floor so an in-flight run never pushes you underneath it.
- **Never probe a locked provider:** Once a subscription hits its floor, do not run periodic health-check prompts against it (probes consume quota too). Wait strictly until the documented reset timestamp.
- **Respect rate/burn pacing:** Track trailing 3-hour burn rate (`pts/h`) against your target window (e.g. `48h`) so a busy night does not exhaust a weekly budget in 6 hours.

## 2. The `/tmp` RAM-Disk Trap (`tmpfs`)

On WSL 2 and many Linux distributions, `/tmp` is mounted as an in-memory `tmpfs` (e.g., 50% of physical RAM). When a branch-and-bound search, SAT solver, or Python certificate generator writes 4 to 8 GiB of scratch files into `/tmp`, it silently eats physical RAM, starving concurrent Lean builds and triggering sudden Linux OOM kills.

**Fix:**
- Always export `TMPDIR=/var/tmp` in every agent adapter and solver launch script (`/var/tmp` is disk-backed).
- Purge dead solver directories immediately after a run finishes or is killed.
- Monitor `df -h / /tmp` and `free -h` in periodic health checks; treat `/tmp` usage above `35%` as an immediate cleanup alert.

## 3. Lean 4 OOM Prevention (`LEAN_NUM_THREADS=1 lake build`)

Mathlib elaboration is extraordinarily memory-hungry. Running default parallel `lake build` on a 16-32 GiB machine alongside active agents or browser automation will reliably spike RAM above 24 GiB and trigger the kernel OOM killer, corrupting `.olean` caches or freezing the host.

**Fix:**
- Hard-enforce `LEAN_NUM_THREADS=1 lake build` (or `LEAN_NUM_THREADS=2` only when the host is completely idle) inside `gates/lean4/check_lean_project.sh`.
- Never run two concurrent Lean 4 builds on the same host.
- Run `lake env lean Audit.lean` as a fast standalone axiom check after compilation succeeds.

## 4. Process-Group Cleanup & `RLIMIT_AS`

- Always spawn agent subprocesses with `start_new_session=True` (as `harness.py` does) and terminate timeouts with `os.killpg(child.pid, signal.SIGKILL)` so orphaned child Python/C solvers cannot linger in the background consuming CPU and RAM.
- Cap every standalone certificate verifier with `resource.setrlimit(resource.RLIMIT_AS, ...)` (e.g. `240 MiB` via `gates/zero_float_audit.py --replay`) so external readers can reproduce your certificates cleanly on modest laptops.

## 5. Storage Hygiene & Automated Backups

- On WSL 2, virtual disk images (`ext4.vhdx`) grow when large build artifacts churn and do not shrink automatically. Run periodic scratch pruning plus `fstrim` (e.g., every 6 hours via a systemd timer).
- Mirror your scripts, audits, prompts, and Lean sources daily to a private backup repository so a disk failure never wipes lab state.
- If you host a static Next.js / Turbopack research directory, never symlink `node_modules` from outside the project root (Turbopack rejects out-of-root symlinks); move or install `node_modules` inside the build directory with an `EXIT` trap.

## 6. Server-Side Production Alarms & Output-Collapse Detection

Health checks alone (is the process alive?) miss silent failures where workers keep running while verified output collapses to zero. OpenStriker ships two complementary zero-token alarm layers:

1. **Event-driven baseline watcher (`tools/lab_watch.py`):** Diffs lane `state.json`, `file_mailbox` unread queues, and shell health checks without consuming LLM tokens while healthy. Suppresses pre-existing conditions on startup so known issues never cause wake loops.
2. **Server-side operations and output-collapse engine (`tools/ops_alarms.py` + `deploy/lab-alarms.{service,timer}`):** Runs every 10 minutes via `systemd` with `flock` serialization, episode cooldown deduplication (`--repeat-hours 6`), automatic recovery clearing, and prefix/glob suppression via `watch.ack`:
   - **Host & quota alarms:** `heartbeat_missing` / `heartbeat_stale`, `disk_low` (`< 5 GiB`), `memory_low` (`/proc/meminfo` `MemAvailable < 3 GiB`), `unit_failed` (`systemctl --failed`), `quota_low` (once per low-allowance episode), and `quota_missing` / `ledger_missing` when a configured input file is absent.
   - **Production collapse & waste alarms:** `production_drop` (last two 6h buckets `< 30%` of trailing 3-day median when median `>= 5`, or `0` verified wins in 3h with `>= 4` active workers), `production_low` (`< 50%` median), `lane_waste` (`>= 10` worker-hours in 12h with `0` wins or `> 3x` trailing hours/win), `supply_exhausted`, and `idle_stall`.
   - **Delivery:** Structured JSON on stdout + exit code `10`, optional HTTP JSON `--webhook` (ntfy, Discord, Slack, or custom endpoint), or `--notify-cmd` stdin hook.
