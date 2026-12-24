# OpenStriker

> Adversarial, verification-first autonomous research harness for mathematics and science (hostile strikers, cold-start blind referees, zero-float exact replay, and pure-kernel Lean 4).

Built and refined over December 2026 during an independent multi-agent research sprint at Delft University of Technology (TU Delft) that produced **856 published results**, **67 Major Breakthroughs**, **70 end-to-end pure-kernel Lean 4 formalizations**, a joint arXiv paper ([arXiv:2612.27195](https://arxiv.org/abs/2612.27195)), live peer-reviewed journal submissions, and 44 entries in the [Palomar Registry](https://palomar-registry.org/?q=Correia). *(Full catalog: [tomdco.com/research](https://www.tomdco.com/research) and [Toolbloxindex/solved-problems](https://github.com/Toolbloxindex/solved-problems). Independent human specialist peer review remains pending on most preprints.)*

Python 3.9+ on Linux or macOS. **Zero third-party Python packages required.** Released under the [MIT License](LICENSE).

---

## Core Thesis

Language models are strong at proposing proof routes and terrible at policing their own rigor, prior art, typography, and tier inflation. Every quality failure we hit disappeared only when we moved trust out of prose prompts and into **mechanical separation and exit-code-blocking gates**:

1. **Two-lead separation:** Keep strategy, audits, highlight caps, and human communication isolated from the raw discovery/proving loop.
2. **Adversarial multi-family auditing:** Never trust a single model family to both invent and referee a proof. Pair discovery with an independent **Hostile Striker** (mutation testing) and a **Cold-Start Blind Referee** (zero shared verifier code, rebuilding checks strictly from `paper.tex`).
3. **Deterministic release gates:** Pure-kernel Lean 4 (`0 sorry`, `0 native_decide`, standard axioms only), zero-float exact Python/C certificates (`-I -B` and `-O` byte-identical under `RLIMIT_AS`), monochrome `amsart` linting, and hard-capped catalog hygiene.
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
| `harness.py`, `supervisor.py`, `portfolio.py`, `current.py`, `assignment.txt` | Zero-dependency bounded multi-round runner, flock-locked unattended supervisor with backoff + quota-admit + independent verifier receipts, atomic `CURRENT.md` handoff view, and multi-lane status reporter. |
| `deploy/` | `systemd` user service & timer templates (`research@.service`, `research@.timer`) for unattended deep/short lanes. |
| `adapters/` | Provider-neutral stdin-prompt -> stdout-JSON CLI wrapper examples (Codex, Claude, Gemini) with `TMPDIR=/var/tmp` RAM-disk protection + generic `quota_guard.py` admission hook. |
| `gates/zero_float_audit.py` | Static AST + dual-mode (`-I -B` and `-O`) `RLIMIT_AS` verifier enforcing zero float literals, zero `/` true division, zero banned float libraries, and zero bare `assert`s. |
| `gates/lean4/` | Pure-kernel Lean 4 gate (`check_lean_project.sh` with OOM-safe `lake build -j 1`), `Audit.lean` standard-axiom template, and the `< 60`-line `STATEMENT_CHECK.template.md` human-auditable alignment card. |
| `gates/manuscript_lint.py` + `gates/HOUSE_STYLE.tex` | Monochrome `amsart` LaTeX template + blocking linter checking typography, em dashes, internal jargon leaks, LaTeX `.log` Overfull/undefined warnings, PDF text, and the academic Acknowledgments convention. |
| `gates/catalog_hygiene.py` | Anti-inflation catalog linter enforcing a hard Selected Highlights cap (`<= 15`), strict subset of Majors, zero superseded predecessors in top tiers, and exact schema parity. |
| `gates/publish_zenodo.py` | Zero-dependency Zenodo REST API publisher (`--dry-run` default, `--execute` with `ZENODO_TOKEN`) enforcing `manuscript_lint.py`, reproducible tarballs (`mtime=0`), and MD5 receipts. |
| `playbooks/` | Five field-tested operational manuals covering [Architecture](playbooks/01-architecture.md), [Hostile Refereeing](playbooks/02-hostile-refereeing.md), [Quota & Stability](playbooks/03-quota-and-stability.md), [Academic Etiquette](playbooks/04-academic-etiquette.md), and [Postmortems & Kills](playbooks/05-postmortems-and-kills.md). |
| `prompts/` | Copy-pasteable system prompts for [Research Coordinator](prompts/research-coordinator.md), [Hostile Striker](prompts/hostile-striker.md), [Cold-Start Blind Referee](prompts/blind-referee.md), [Lean 4 Formalizer](prompts/lean4-formalizer.md), and [Paper Packager](prompts/paper-packager.md). |
| `examples/` & `tests/` | Offline runnable demos, clean example manuscript/verifier/catalog, and `unittest` suite. |

---

## Real Lessons Included in `playbooks/05-postmortems-and-kills.md`

We documented the exact mistakes and catches that shaped every script in this repo:
- **Subtle verifier scaling bug caught by Striker:** Missing `* BASE` (`2^80`) on one line of a passing zero-float verifier for Erdos Problem #36; caught during hostile AST audit, patched, re-verified clean-room by a blind referee, and disclosed transparently.
- **Prior-art kills that saved us:** Killing Metric UFLP (`< 1.488`) upon finding `arXiv:2611.35229` (`1.463`), killing Vizing (`> 3/4`) on an exact LP obstruction, and withholding Online Bin Packing against public optimization leaderboards (`1.5692`).
- **Breakthrough tier inflation (`13 -> 40` overnight):** Solved permanently by `gates/catalog_hygiene.py` and separating discovery authority from highlight curation.
- **Academic norms:** Why `gates/manuscript_lint.py` enforces never thanking uninvolved conjecture authors in `\section*{Acknowledgments}`, why `< 60`-line `STATEMENT_CHECK.md` cards unlock real mathematician feedback, and why we hold journal submission when original authors already have an independent paper in flight.
- **Desktop stability:** Why `TMPDIR=/var/tmp` (escaping RAM-backed `tmpfs` `/tmp`) and `lake build -j 1` prevent silent OOM kills during long runs.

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
