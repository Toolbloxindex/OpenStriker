<p align="center">
  <img alt="OpenStriker: Adversarial, verification-first autonomous research harness for mathematics and science" src="assets/cover_light.png" width="100%">
</p>

# OpenStriker

> Adversarial, verification-first autonomous research harness for mathematics and science (hostile strikers, cold-start blind referees, zero-float exact replay, and pure-kernel Lean 4).

Built and refined over **29 days in November-December 2026** during an independent multi-agent research sprint that produced **857 published results**, **68 Major Breakthroughs** (`15` Selected Highlights), **1,564,243 lines of verification code** including **742,487 lines of pure-kernel Lean 4 (`0 sorry`, `0 native_decide`)**, **3,458 compiled PDF pages**, a joint arXiv paper ([arXiv:2612.27195](https://arxiv.org/abs/2612.27195)), **53+ independent citing works** across `38` author groups (`7` arXiv preprints, `41` Zenodo preprints, `3` software deposits, `2` datasets; none peer-reviewed yet), **15+ Wolfram MathWorld entries** (`19` editorial citations), merged reuse PRs in `google-deepmind/formal-conjectures` (`#9281`) and `tejstead/heilbronn-site` (`#434`, `#493`), five active peer-reviewed journal submissions, **44 entries** in the [Palomar Registry](https://palomar-registry.org/?q=Correia), and **20,184 views / 34,344 downloads** across `702` Zenodo works (`1,586` versions; raw event counters include automated traffic). *(Full catalog: [tomdco.com/research](https://www.tomdco.com/research) and [Toolbloxindex/solved-problems](https://github.com/Toolbloxindex/solved-problems). Independent human specialist peer review remains pending on most preprints.)*

Python 3.9+ on Linux or macOS. **Zero third-party Python packages required.** Released under the [MIT License](LICENSE).

- Empirical Data Audit: **[December 2026 Empirical Data Report (`REPORT.md`)](REPORT.md)** & **[`data/december_2026_metrics.json`](data/december_2026_metrics.json)**
- Engineering Chronicle: **[The 29-Day Journey (`docs/JOURNEY.md`)](docs/JOURNEY.md)**

---

## Choose Your Starting Path

Whether you are a working scientist tackling **one specific open problem** on your laptop or an engineer spinning up an **unattended multi-agent lab**, jump straight to your path:

| Who You Are | Start Here (First 5 Minutes) |
|---|---|
| **A scientist / PhD student tackling ONE STEM problem** | 1. Read [Problem Selection & Scoping](playbooks/06-problem-selection-and-scoping.md) and [Exact Certificates & Lean 4 Craft](playbooks/07-exact-certificates-and-lean4-craft.md).<br>2. Scaffold your workspace: `python3 tools/init_problem.py ./my-problem --title "..." --domain physics`.<br>3. Inspect the worked primal-dual example in [`examples/worked_lp_dual_certificate/`](examples/worked_lp_dual_certificate/README.md) and run `python3 tools/preflight_release.py examples/worked_lp_dual_certificate`. |
| **An auditor checking an existing AI-generated proof** | 1. Run `python3 prompts/prior-art-auditor.md` logic (or hand `prompts/prior-art-auditor.md` + `prompts/hostile-striker.md` + `prompts/blind-referee.md` to a *different* model family).<br>2. Freeze inputs with `tools/freeze_inputs.py`, check code with `gates/zero_float_audit.py --replay` or `gates/lean4/check_lean_project.sh`, and run `tools/preflight_release.py`. |
| **A researcher preparing Zenodo / Palomar / arXiv / Journal release** | 1. Read [From Verified Proof to Credible Science](playbooks/08-from-proof-to-publication.md) and [Academic Etiquette](playbooks/04-academic-etiquette.md).<br>2. Use ready-made templates in [`templates/`](templates/) (`expert_outreach_email.md`, `journal_cover_letter.md`, `ai_disclosure_statement.md`), track paced outreach (`<= 6/day`) with `tools/outreach_crm.py`, and publish reproducibly via `gates/publish_zenodo.py`. |
| **A lab builder running unattended multi-agent research lanes** | 1. Read [Architecture](playbooks/01-architecture.md), [Hostile Refereeing](playbooks/02-hostile-refereeing.md), and [Quota & Stability](playbooks/03-quota-and-stability.md).<br>2. Benchmark your models blindly first with `tools/freeze_inputs.py` + `tools/blind_ab_judge.py`.<br>3. Deploy `supervisor.py` + `deploy/research@.{service,timer}` + `adapters/quota_guard.py` + `tools/ops_alarms.py` (`deploy/lab-alarms.{service,timer}`) + `tools/lab_watch.py` + `tools/storage_hygiene.py` + `tools/safe_backup.py` + `gates/lean4/lean_memwatch.sh`. |

---

## Core Thesis

Language models are strong at proposing proof routes and terrible at policing their own rigor, prior art, typography, and tier inflation. Every quality failure we hit disappeared only when we moved trust out of prose prompts and into **mechanical separation and exit-code-blocking gates**:

1. **Two-lead separation:** Keep strategy, audits, highlight caps, and human communication isolated from the raw discovery/proving loop.
2. **Adversarial multi-family auditing:** Never trust a single model family to both invent and referee a proof. Pair discovery with an independent **Hostile Striker** (mutation testing) and a **Cold-Start Blind Referee** (zero shared verifier code, rebuilding checks strictly from `paper.tex`).
3. **Deterministic release gates:** Pure-kernel Lean 4 (comment-aware `0 sorry`, `0 native_decide`, standard axioms only), zero-float exact Python/C certificates (`-I -B` and `-O` byte-identical under `RLIMIT_AS`), monochrome `amsart` linting, rendered PDF QA, and hard-capped catalog hygiene.
4. **Ruthless trial-and-kill:** Kill dead routes early and never publish consolation papers.

![OpenStriker Two-Lead, Cross-Family Verification Architecture](assets/01_architecture.png)

---

## Why Mechanical Separation Works (Empirical Results)

Across 29 days (`857` published results), quality changed only when prose prompts were replaced by exit-code-blocking gates and independent cross-family auditing: Notes dropped from **`97.9%` to `0.0%`**, while Major Breakthroughs climbed from **`0.0%` to `91.7%`** in Phase 4 (peaking at `100%` on Dec 18-19).

![How Each Harness Technique Improved Output Quality Over Time](assets/02_quality_evolution_by_technique.png)

![How the Lab Evolved: Six Architectures in 29 Days](assets/11_lab_evolution_vertical.png)

![Three Lab Leads, Four Restructures, and Where Breakthroughs Appeared](assets/12_lead_eras_and_paradigm_shifts.png)

![Five Production Failures and the Blocking Gates They Created](assets/07_crises_to_gates.png)

---

## 60-Second Offline Quickstart (Zero API Keys)

Run the multi-round runner, dual-lane supervisor, worked exact-certificate example, negative mutation controls, unified preflight checker, and full unit test suite offline right now:

```sh
# 1. Run the multi-round bounded research runner offline
python3 harness.py --question examples/question.txt --workspace ./demo-work \
  --rounds 2 --seconds 30 -- python3 "$PWD/examples/demo.py"

# 2. Run deep + short unattended lanes with independent candidate verification
python3 supervisor.py examples/supervisor.json
python3 supervisor.py examples/short.json
python3 portfolio.py --deep examples/supervisor.json --short examples/short.json

# 3. Verify the worked LP primal-dual STEM example + 6/6 negative mutation controls
python3 tools/preflight_release.py examples/worked_lp_dual_certificate
python3 examples/worked_lp_dual_certificate/run_mutations.py

# 4. Run the full self-test suite
python3 -m unittest discover -s tests -v
```

---

## Repository Map

| Path | Purpose |
|---|---|
| `REPORT.md`, `docs/JOURNEY.md`, `data/december_2026_metrics.json` | Complete quantitative audit of the 29-day December 2026 sprint (`857` results, `1.56M` verification LOC, `742k` Lean 4 LOC, `115` formal verdicts, `1.83 TB` disk reclaimed), surprising empirical findings, and 6-phase engineering chronicle. |
| `playbooks/` (`01` through `08`) | Eight field-tested manuals covering [Architecture](playbooks/01-architecture.md), [Hostile Refereeing](playbooks/02-hostile-refereeing.md), [Quota & Stability](playbooks/03-quota-and-stability.md), [Academic Etiquette](playbooks/04-academic-etiquette.md), [Postmortems & Kills](playbooks/05-postmortems-and-kills.md), [Problem Selection](playbooks/06-problem-selection-and-scoping.md), [Exact Certificates & Lean 4 Craft](playbooks/07-exact-certificates-and-lean4-craft.md), and [From Proof to Publication](playbooks/08-from-proof-to-publication.md). |
| `prompts/` (7 role charters) | Copy-pasteable prompts for [Problem Scout](prompts/problem-scout.md), [Prior-Art Auditor](prompts/prior-art-auditor.md), [Research Coordinator](prompts/research-coordinator.md), [Hostile Striker](prompts/hostile-striker.md), [Cold-Start Blind Referee](prompts/blind-referee.md), [Lean 4 Formalizer](prompts/lean4-formalizer.md), and [Paper Packager](prompts/paper-packager.md). |
| `templates/` | Ready-to-use [Specialist Outreach Email](templates/expert_outreach_email.md), [Journal Cover Letter](templates/journal_cover_letter.md), and [AI-Assistance Disclosures](templates/ai_disclosure_statement.md). |
| `harness.py`, `supervisor.py`, `portfolio.py`, `current.py`, `assignment.txt`, `deploy/` | Zero-dependency bounded multi-round runner, flock-locked unattended supervisor with backoff + quota-admit + independent verifier receipts, atomic `CURRENT.md` handoff, multi-lane reporter, and `systemd` timer units. |
| `adapters/` | Provider-neutral stdin-prompt -> stdout-JSON CLI wrapper examples (Codex, Claude, Gemini) with `TMPDIR=/var/tmp` RAM-disk protection + generic `quota_guard.py` admission hook. |
| `gates/` | Blocking release gates: `zero_float_audit.py`, `lean4/` (`check_lean_project.sh`, comment-aware `scan_lean_bans.py`, `lean_memwatch.sh`, `Audit.lean`, `STATEMENT_CHECK.template.md`), `manuscript_lint.py` + `HOUSE_STYLE.tex`, `visual_pdf_gate.py`, `catalog_hygiene.py` (incl. case-normalized taxonomy checks), `aeo_check.py`, `corpus_scanner.py`, and `publish_zenodo.py`. |
| `tools/` | Scientist & operator utilities: `init_problem.py`, `preflight_release.py`, `blind_ab_judge.py`, `freeze_inputs.py`, `file_mailbox.py`, `storage_hygiene.py`, `outreach_crm.py`, `lab_watch.py`, `ops_alarms.py` (host/quota/output-collapse alarms with `watch.ack` + webhooks), and `safe_backup.py`. |
| `assets/` | Official Folded OS brand mark (`SVG`/PNG), light & dark launch covers, and unified empirical charts & architecture diagrams. |
| `examples/` & `tests/` | Worked LP primal-dual STEM certificate + 6/6 negative mutation suite (`examples/worked_lp_dual_certificate/`), offline runner demos, and `unittest` suite (`26` tests). |

---

## Highlights From `REPORT.md` & `playbooks/`

- **Source Inversion:** MathOverflow produced `49.9%` (`428/857`) of total volume yet **`0.0%` (`0/68`)** of Major Breakthroughs; `100%` of Majors came from open-problem literature (`66`) and frontier arXiv preprints (`2`).
- **Non-Math Leverage (`3.7x`):** Computer Science (`20`), Physics (`9`), and Biology (`5`) comprised `13.5%` of total entries yet delivered **`50.0%` (`34/68`)** of all Major Breakthroughs.
- **Zero-Escape Lean 4 Purity:** `742,487` LOC across `1,098` `.lean` files and `36,839` declarations with **literal `0` `sorry` and `0` `native_decide`** in code (verified by our comment-aware `scan_lean_bans.py`).
- **Real Verifier Catch:** Our Hostile Striker caught a missing `* BASE` (`2^80`) on line 143 of a passing zero-float verifier for Erdos Problem #36; patched, independently re-implemented clean-room by a blind referee, and disclosed transparently.
- **Zero-Consolation Kills:** `9` formal verdict withholds (`4` prior-art holds, `5` no-new-record/tiny-delta holds) plus `12+` killed moonshots (Quantum `AS = APPT`, Log-Rank, Erdos-Gyarfas, `R(3,3,3,3) >= 52`, `R(3,3,3,3,3) >= 163`, Vizing, Metric UFLP, General Makespan, Online Bin Packing).
- **Blinded Effort Economics:** In our Dec 6-7 frozen `0444` 5-axis bakeoff (`T1-T6`), `high` effort achieved `6/6` ground-truth hits at **`2.3x` more quality points per weekly quota point** (`16.0` vs `6.9` for `xhigh`).

![Problem Source Inversion: 857 Results Grouped by Source](assets/04_where_breakthroughs_came_from.png)

![Non-Math STEM Leverage: 14% of Results Yielded 50% of Majors](assets/05_breakthroughs_by_field.png)

![1.56M Lines of Verification Code, Down to the Lean 4 Proofs](assets/06_verification_code_and_lean4.png)

![Internal Verification and External Reception](assets/08_verification_and_external_reception.png)

![53 Independent Citing Works, 15 MathWorld Entries, Reuse and Zenodo Reach](assets/09_external_citations.png)

---

## Running Your Own Multi-Round Lanes

### Single workspace (`harness.py`)
1. Scaffold a problem directory with `python3 tools/init_problem.py ./work/my-problem --title "..."` or write a custom `question.txt`.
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
