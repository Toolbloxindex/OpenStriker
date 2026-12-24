# Provider-Neutral Adapters and Quota Floor Guards

`harness.py` and `supervisor.py` never import any LLM SDK. Instead, every model provider plugs in through one tiny Unix contract:

- **Input:** `harness.py` writes the plain-text round prompt (`assignment.txt`) to **stdin**, with `cwd` set to the research workspace.
- **Output:** Your adapter writes **exactly one JSON object** (`<= 32 KiB`) to **stdout**:
  ```json
  {"status": "continue", "handoff": "Exact outcome, artifact paths, failed routes, and next decisive test."}
  ```
  Allowed `status` values: `"continue"`, `"candidate"`, or `"blocked"`.
- **Diagnostics:** Send all streaming logs, CLI banners, and tracebacks to **stderr** (captured automatically in `.research/round-XXXXXXXX.stderr`).

## Why Multi-Family Separation Matters

Single-model loops suffer from correlated blind spots: a model that hallucinates an implicit assumption in Round 3 will frequently rationalize the same assumption when asked to audit itself in Round 4. In our lab, we separate roles across independent model families:

1. **Discovery / Proof Invention:** Provider A (e.g. Codex / GPT or Gemini high-reasoning) explores proof routes and builds exact computational verifiers.
2. **Hostile Striker & Cold-Start Blind Referee:** Provider B (a different model family, starting in a fresh directory with zero shared verifier code) reads ONLY `paper.tex`, re-implements the verification from scratch, and runs mutation controls.
3. **Pure-Kernel Lean 4 Formalization:** Any high-reasoning model paired with the deterministic Lean 4 kernel (`gates/lean4/check_lean_project.sh`), where kernel acceptance removes model trust entirely for the proof steps.

## Quota Floor Guard (`quota_guard.py`)

Unattended multi-hour runs will happily burn 100% of a weekly subscription quota overnight unless blocked mechanically. Wire `adapters/quota_guard.py` into `supervisor.py`'s `"admit"` hook:

```json
"admit": [
  "python3", "/abs/path/to/adapters/quota_guard.py",
  "--status-file", "/var/tmp/provider-quota.json",
  "--key", "remaining_pct",
  "--min-pct", "25.0",
  "--soft-pct", "30.0"
]
```

- Remaining `>= soft_pct`: exits `0` (supervisor launches the next round).
- Remaining between `min_pct` and `soft_pct`: exits `75` (`EX_TEMPFAIL`, supervisor sleeps `interval_seconds` and rechecks after quota refills).
- Remaining `< min_pct`: exits `1` (hard floor reached; supervisor stops cleanly without burning into reserve).

## Scratch Disk Discipline (`TMPDIR`)

On many Linux and WSL 2 desktops, `/tmp` is a RAM-backed `tmpfs` (often 8 to 16 GiB). Large SAT/ILP/branch-and-bound solver artifacts written to `/tmp` can silently consume RAM and trigger OOM kills across running Lean builds or agents. All example adapters export `TMPDIR=/var/tmp` so heavy temporary files stay on disk.
