# OpenStriker

> Adversarial, verification-first autonomous research harness for mathematics and science (hostile strikers, cold-start blind referees, zero-float exact replay, and pure-kernel Lean 4).

Built and refined over **29 days in November-December 2026** during an independent multi-agent research sprint at Delft University of Technology (TU Delft) that produced **857 published results**, **68 Major Breakthroughs** (`15` Selected Highlights), **1,564,243 lines of verification code** including **742,487 lines of pure-kernel Lean 4 (`0 sorry`, `0 native_decide`)**, **3,458 compiled PDF pages**, a joint arXiv paper ([arXiv:2612.27195](https://arxiv.org/abs/2612.27195)), independent citations ([arXiv:2612.28892](https://arxiv.org/abs/2612.28892)+), live peer-reviewed journal submissions, and **44 entries** in the [Palomar Registry](https://palomar-registry.org/?q=Correia). *(Full catalog: [tomdco.com/research](https://www.tomdco.com/research) and [Toolbloxindex/solved-problems](https://github.com/Toolbloxindex/solved-problems). Independent human specialist peer review remains pending on most preprints.)*

Python 3.9+ on Linux or macOS. **Zero third-party Python packages required.** Released under the [MIT License](LICENSE).

- Read the full quantitative deep dive: **[December 2026 Empirical Data Report (`REPORT.md`)](REPORT.md)** and **[`data/december_2026_metrics.json`](data/december_2026_metrics.json)**
- Read the 29-day engineering chronicle: **[How the Lab Evolved Into OpenStriker (`docs/JOURNEY.md`)](docs/JOURNEY.md)**

---

## Core Thesis

Language models are strong at proposing proof routes and terrible at policing their own rigor, prior art, typography, and tier inflation. Every quality failure we hit disappeared only when we moved trust out of prose prompts and into **mechanical separation and exit-code-blocking gates**:

1. **Two-lead separation:** Keep strategy, audits, highlight caps, and human communication isolated from the raw discovery/proving loop.
2. **Adversarial multi-family auditing:** Never trust a single model family to both invent and referee a proof. Pair discovery with an independent **Hostile Striker** (mutation testing) and a **Cold-Start Blind Referee** (zero shared verifier code, rebuilding checks strictly from `paper.tex`).
3. **Deterministic release gates:** Pure-kernel Lean 4 (comment-aware `0 sorry`, `0 native_decide`, standard axioms only), zero-float exact Python/C certificates (`-I -B` and `-O` byte-identical under `RLIMIT_AS`), monochrome `amsart` linting, rendered PDF QA, and hard-capped catalog hygiene.
4. **Ruthless trial-and-kill:** Kill dead routes early and never publish consolation papers.

```mermaid
flowchart LR
    P["Human Principal / Co-Lead\n(Strategy, Caps, Audits, Outreach)"] --> C["Research Coordinator\n(Scouting, Trial-and-Kill)"]
    C --> D["Multi-Round Runner\n(harness.py / supervisor.py)"]
    D --> S["Hostile Striker\n(Different Model Family,\nMutation Controls)"]
    S --> B["Cold-Start Blind Referee\n(Zero Shared Code,\nClean-Room Replay)"]
    B --> G["Blocking Gates\n(Lean 4 / Zero-Float /\nManuscript Lint / Catalog)"]
    G --> R["Release\n(Zenodo DOI, GitHub,\nAEO llms.txt)"]
```

---

## 60-Second Offline Quickstart (Zero API Keys)

Run the multi-round runner, dual-lane supervisor, portfolio tracker, all deterministic gates, and the unit test suite offline right now:

```sh
# 1. Run the multi-round bounded research runner offline
python3 harness.py --question examples/question.txt --workspace ./demo-work \
  --rounds 2 --seconds 30 -- python3 "$PWD/examples/demo.py"

# 2. Run deep + short unattended lanes with independent candidate verification
python3 supervisor.py examples/supervisor.json
python3 supervisor.py examples/short.json
python3 portfolio.py --deep examples/supervisor.json --short examples/short.json

# 3. Run the deterministic release gates on bundled examples
python3 gates/zero_float_audit.py --replay examples/sample_exact_verifier.py
python3 gates/manuscript_lint.py examples/sample_paper.tex
python3 gates/catalog_hygiene.py examples/sample_catalog.json

# 4. Run the full self-test suite
python3 -m unittest discover -s tests -v
```

---

## Repository Map

| Path | Purpose |
|---|---|
| `REPORT.md`, `docs/JOURNEY.md`, `data/december_2026_metrics.json` | Complete quantitative audit of the 29-day December 2026 sprint (`857` results, `1.56M` verification LOC, `742k` Lean 4 LOC, `115` formal verdicts, `1.83 TB` disk reclaimed), surprising empirical findings, and 6-phase engineering chronicle. |
| `harness.py`, `supervisor.py`, `portfolio.py`, `current.py`, `assignment.txt` | Zero-dependency bounded multi-round runner, flock-locked unattended supervisor with backoff + quota-admit + independent verifier receipts, atomic `CURRENT.md` handoff view, and multi-lane status reporter. |
| `deploy/` | `systemd` user service & timer templates (`research@.service`, `research@.timer`) for unattended deep/short lanes. |
| `adapters/` | Provider-neutral stdin-prompt -> stdout-JSON CLI wrapper examples (Codex, Claude, Gemini) with `TMPDIR=/var/tmp` RAM-disk protection + generic `quota_guard.py` admission hook. |
| `gates/zero_float_audit.py` | Static AST + dual-mode (`-I -B` and `-O`) `RLIMIT_AS` verifier enforcing zero float literals, zero `/` true division, zero banned float libraries, and zero bare `assert`s. |
| `gates/lean4/` | Pure-kernel Lean 4 gate (`check_lean_project.sh` with OOM-safe `lake build -j 1`), comment-aware `scan_lean_bans.py`, `Audit.lean` standard-axiom template, and `< 60`-line `STATEMENT_CHECK.template.md`. |
| `gates/manuscript_lint.py`, `gates/HOUSE_STYLE.tex`, `gates/visual_pdf_gate.py` | Monochrome `amsart` LaTeX template, blocking LaTeX/log linter, and Poppler-based rendered-PDF text hygiene + key-page PNG renderer. |
| `gates/catalog_hygiene.py`, `gates/aeo_check.py`, `gates/corpus_scanner.py`, `gates/publish_zenodo.py` | Anti-inflation catalog linter (`<= 15` Highlights), `/llms.txt` + `/research-catalog.json` AEO parity checker, reproducible archive forensic scanner, and Zenodo REST publisher (`--dry-run` default). |
| `tools/` | Distilled operational utilities: `freeze_inputs.py` (`0444` SHA-256 input freezer for blind audits), `file_mailbox.py` (atomic `flock`-locked Markdown mailbox), and `storage_hygiene.py` (safe finished-campaign scratch pruner & `fstrim` helper). |
| `playbooks/` | Five field-tested operational manuals covering [Architecture](playbooks/01-architecture.md), [Hostile Refereeing](playbooks/02-hostile-refereeing.md), [Quota & Stability](playbooks/03-quota-and-stability.md), [Academic Etiquette](playbooks/04-academic-etiquette.md), and [Postmortems & Kills](playbooks/05-postmortems-and-kills.md). |
| `prompts/` | Copy-pasteable system prompts for [Research Coordinator](prompts/research-coordinator.md), [Hostile Striker](prompts/hostile-striker.md), [Cold-Start Blind Referee](prompts/blind-referee.md), [Lean 4 Formalizer](prompts/lean4-formalizer.md), and [Paper Packager](prompts/paper-packager.md). |
| `examples/` & `tests/` | Offline runnable demos, clean example manuscript/verifier/catalog, and comprehensive `unittest` suite. |

---

## Highlights From `REPORT.md` & `playbooks/05-postmortems-and-kills.md`

- **Source Inversion:** MathOverflow produced `49.9%` (`428/857`) of total volume yet **`0.0%` (`0/68`)** of Major Breakthroughs; `100%` of Majors came from open-problem literature (`66`) and frontier arXiv preprints (`2`).
- **Non-Math Leverage (`3.7x`):** Computer Science (`20`), Physics (`9`), and Biology (`5`) comprised `13.5%` of total entries yet delivered **`50.0%` (`34/68`)** of all Major Breakthroughs.
- **Zero-Escape Lean 4 Purity:** `742,487` LOC across `1,098` `.lean` files and `36,839` declarations with **literal `0` `sorry` and `0` `native_decide`** in code (verified by our comment-aware `scan_lean_bans.py`).
- **Real Verifier Catch:** Our Hostile Striker caught a missing `* BASE` (`2^80`) on line 143 of a passing zero-float verifier for Erdos Problem #36; patched, independently re-implemented clean-room by a blind referee, and disclosed transparently.
- **Zero-Consolation Kills:** `9` formal verdict withholds (`4` prior-art holds, `5` no-new-record/tiny-delta holds) plus `12+` killed moonshots (Quantum `AS = APPT`, Log-Rank, Erdos-Gyarfas, `R(3,3,3,3) >= 52`, `R(3,3,3,3,3) >= 163`, Vizing, Metric UFLP, General Makespan, Online Bin Packing).
- **Blinded Effort Economics:** In our Dec 6-7 frozen `0444` 5-axis bakeoff (`T1-T6`), `high` effort achieved `6/6` ground-truth hits at **`2.3x` more quality points per weekly quota point** (`16.0` vs `6.9` for `xhigh`).

---

## Running Your Own Multi-Round Lanes

### Single workspace (`harness.py`)
1. Put your exact problem statement and constraints in a text file. Give each problem its own workspace.
2. Point `--` at any executable adapter (see `adapters/`) that reads the plain-text prompt from stdin and prints **one JSON object** to stdout:
   ```json
   {"status": "continue", "handoff": "Boundary cases passed. See checks.txt. Next test the interior recurrence."}
   ```
   Use `continue` for another round, `candidate` when ready for independent checking, and `blocked` when outside help is essential.
3. Inspect `CURRENT.md` in the workspace for the live human-readable handoff. Rerun the same command to resume from the last committed checkpoint.

### Unattended deep & short lanes (`supervisor.py` + `deploy/`)
Copy `examples/supervisor.json` and configure `question`, `workspace`, `agent`, optional `admit` (`adapters/quota_guard.py`), and `verify` (your independent checker):

```sh
mkdir -p ~/.config/systemd/user
cp deploy/research@.service deploy/research@.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now research@deep.timer research@short.timer
```

Check all lanes at any time with `portfolio.py`:

```sh
python3 portfolio.py --deep examples/supervisor.json --short examples/short.json
```

### Security & Trust Boundary
OpenStriker (`harness.py` and `supervisor.py`) executes your configured adapters with your OS permissions. Configure sandboxing, network policies, and provider spending caps separately. Keep trusted verifiers and config files outside the agent's writable workspace, never commit credentials or API tokens, and independently verify statements and prior art before publishing any result.
