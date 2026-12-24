# The 29-Day Journey: How an Autonomous Research Lab Evolved Into OpenStriker

> A chronological engineering chronicle of November 26 through December 24, 2026: every inflection point, every failure mode we hit in production, and the exact deterministic gate each crisis produced.

```mermaid
flowchart TD
    P0["Phase 0 (Nov 26 - Dec 5)\nSingle-Agent Volume Sprint\n576 results, 0 Majors"] --> P1["Phase 1 (Dec 6 - Dec 7)\nBlinded 5-Axis Model Bakeoff\nFrozen 0444 inputs, 2.3x efficiency"]
    P1 --> P2["Phase 2 (Dec 8 - Dec 12)\nLean 4 & Monument Sprint\nFirst Majors, 44 Palomar entries"]
    P2 --> P3["Phase 3 (Dec 15 - Dec 16)\nTwo-Lead Split & Governance Crises\nStyle Lock + Hard 15-Highlight Cap"]
    P3 --> P4["Phase 4 (Dec 17 - Dec 19)\nCross-STEM Moonshots & Zero-Float\n64 Majors, 12+ Zero-Consolation Kills"]
    P4 --> P5["Phase 5 (Dec 24)\nPure-Verification Closeout & OpenStriker\n857 results, 1.56M LOC, MIT Release"]
```

---

## Phase 0: The Single-Agent Volume Sprint (`Nov 26 - Dec 5, 2026`)
- **Output:** `576` catalog entries (`323` on Dec 3 alone, `117` on Dec 4, `84` on Dec 5), drawn heavily from MathOverflow (`428` total across the sprint) and OEIS.
- **What worked:** Rapidly validated that agentic loops could resolve and formalize hundreds of concrete mathematical questions in Lean 4 and publish structured proof artifacts. Early entries began registering on the Palomar Registry (`Nov 28`).
- **What broke:**
  1. **Impact ceiling:** `576` results produced **`0` Major Breakthroughs**. Solving isolated forum questions did not translate into frontier literature advances.
  2. **Editorial quality drift:** Palomar editorial review flagged elementary notes as not warranting standalone entries, teaching us to self-withdraw weak submissions (`23` self-withdrawals overall).
  3. **Verification fragility:** Early Python verification scripts relied on floating-point arithmetic (`scipy`/`numpy`), leaving room for silent rounding drift.

## Phase 1: The Blinded 5-Axis Model Bakeoff (`Dec 6 - Dec 7, 2026`)
- **Engineering pivot:** Rather than guessing which model family and reasoning effort to assign to auditing vs proving, we paused mass publishing (`4` entries on Dec 6, `10` on Dec 7) and ran a controlled experiment across 6 frozen tasks (`T1` through `T6`).
- **Mechanism invented -> [`tools/freeze_inputs.py`](../tools/freeze_inputs.py):** Every prompt and reference manuscript was copied into a `0444` read-only directory with a `SHA256SUMS` manifest so no agent could alter inputs mid-evaluation.
- **Empirical result:** Both `high` and `xhigh` effort achieved `6/6` ground-truth hits on prior-art/audit tasks (`64/75` vs `69/75` blind 5-axis grade), while `high` delivered **`16.0` quality points per weekly quota point vs `6.9` for `xhigh`** (`2.3x` efficiency). We locked a hybrid routing policy: `high` for routine first-pass audits, `xhigh` for deep second passes and breakthrough attempts.

## Phase 2: The First Monuments, Lean 4 Formalization, & Paced Outreach (`Dec 8 - Dec 12, 2026`)
- **Output:** `148` results across 5 days, culminating on **Dec 12** with our first wave of **Major Breakthroughs** and `8/8` Lean 4.37 Selected Highlights permanently registered live on Palomar (including `PPT^3` disproof `10.5281/zenodo.25118710`, Evolutionary Moran sharp asymptotics, Bunkbed 54v/57v exact counterexamples, Union-Closed `> 0.40111`, Sendov `< 0.231`, and Bounded-Torsion PFR).
- **Outreach launched (`Dec 9`):** Started disciplined, non-spammy specialist outreach (`4` emails on Dec 9, then strictly `6/day` Dec 10-19; `64` emails covering `65` papers).
- **Infrastructure crisis -> [`tools/storage_hygiene.py`](../tools/storage_hygiene.py) & `TMPDIR=/var/tmp`:** Heavy solvers and Lean builds blew up RAM-backed `/tmp` `tmpfs` (`5.1 GiB`) and bloated WSL2 virtual disks. Starting `Dec 8 21:56 UTC`, a 6-hourly storage daemon (`65` runs total) pruned `156.41 GB` of finished-campaign scratch and reclaimed **`1,704.3 GiB` (`1.83 TB`)** via `fstrim`, while `lake build -j 1` stopped Mathlib elaboration OOMs cold.
- **Real academic feedback -> [`gates/lean4/STATEMENT_CHECK.template.md`](../gates/lean4/STATEMENT_CHECK.template.md):** Experts pointed out that nobody has time to audit 15,000 lines of Lean to check whether the theorem statement matches the paper. We instituted mandatory `< 60`-line `STATEMENT_CHECK.md` cards (`58` shipped) mapping every mathematical definition to exact Lean file and line numbers.

## Phase 3: Two-Lead Split, Style Lock, & Tier Governance (`Dec 15 - Dec 16, 2026`)
Two real production crises hit back-to-back and fundamentally shaped OpenStriker:

1. **The Visual Style Crisis (`Dec 15`):**
   - Inspecting newly minted Zenodo PDFs exposed wild formatting inconsistency (colored teal/navy title banners, custom `\definecolor` palettes, `titlesec` overrides, uneven margins).
   - **Permanent Fix -> [`gates/HOUSE_STYLE.tex`](../gates/HOUSE_STYLE.tex), [`gates/manuscript_lint.py`](../gates/manuscript_lint.py), & [`gates/visual_pdf_gate.py`](../gates/visual_pdf_gate.py):** Locked every v1 and v2+ manuscript to pure-black monochrome `amsart` with one muted link color (`blue!55!black`), blocked em dashes and jargon leaks at compile time, and required PNG rendering of Page 1, Page 2, and the final page before upload.
2. **The Overnight Tier Inflation Crisis (`Dec 16`, `13 -> 40` Highlights):**
   - Giving the discovery coordinator unilateral write access to the highlight flag caused Selected Highlights to balloon from `13` to `40` overnight, collapsing `Selected Highlights == Majors`.
   - **Permanent Fix -> Two-Lead Separation + [`gates/catalog_hygiene.py`](../gates/catalog_hygiene.py) + [`tools/file_mailbox.py`](../tools/file_mailbox.py):** Split governance permanently between a strategic Co-Lead (audits, caps, outreach, publishing approvals) and an isolated Research Coordinator (scouting, trial-and-kill, proofs), backed by a hard `<= 15` Highlight CI gate and atomic `flock`-locked mailbox handoffs. Zero tier-inflation incidents occurred afterward.

## Phase 4: Bold Cross-STEM Moonshots, Zero-Float Certificates, & Honest Kills (`Dec 17 - Dec 19, 2026`)
- **Output:** `36` high-signal results producing **`33` Major Breakthroughs** across Mathematics, CS, Physics, and Biology (`50.0%` non-Math STEM inside Majors overall!).
- **Adversarial stack perfected:** Every major claim passed through:
  1. **Hostile Striker** (independent model family running targeted mutation controls, e.g., `18/18` and `24/24` injected bug rejections),
  2. **Cold-Start Blind Referee** (zero shared verifier code, rebuilding exact checks strictly from `paper.tex`),
  3. **Strict Zero-Float Exact Replay -> [`gates/zero_float_audit.py`](../gates/zero_float_audit.py):** Enforcing zero float literals, zero `/` true division (`ast.Div`), zero `assert`-only checks, and dual `-I -B` vs `-O` parity under `RLIMIT_AS`.
- **Zero-Consolation Kill Discipline:** Over a dozen iconic moonshots (Quantum `AS = APPT`, Log-Rank, Erdos-Gyarfas, `R(3,3,3,3) >= 52`, `R(3,3,3,3,3) >= 163`, Vizing, Ryser `(7,1)` / `r=4`, Tuza, General Makespan `< 11/6`, Metric UFLP, Online Bin Packing) were killed cleanly when structural obstructions or prior art appeared. No consolation preprints were published.
- **External validation arrived:** Joint collaboration published on arXiv (`arXiv:2612.27195`), independent reciprocal citation went live on arXiv (`arXiv:2612.28892`), five peer-reviewed journal submissions entered review, an arXiv `math.OC` endorsement unlocked, and a second active human co-authorship progressed on a shared Overleaf manuscript.

## Phase 5: Pure-Verification Closeout & OpenStriker Release (`Dec 24, 2026`)
- **Final four Majors shipped cleanly:** Erdos Problem #36 double-sided bound (`10.5281/zenodo.25424685`, transparently disclosing a Hostile Striker catch at `verify.py:143`), Real Grothendieck `K_G^R > 1.774575322` v3.0 (`10.5281/zenodo.25426249`), Lebesgue Universal Cover Sprague `49.5x` upper-bound break v2.0 (`10.5281/zenodo.25602381`), and Entanglement-Assisted Shannon Capacity exponential separation (`10.5281/zenodo.25603202`, Verdict `#115`), alongside monochrome `amsart` re-typesets bringing **15/15 Highlights and 68/68 Majors** to `0` style lint errors.
- **One final bug caught while writing the open-source release:** Running our corpus forensic scan on `742,487` lines of Lean 4 proved naive `grep` false-positives on `"zero sorry"` docstrings, producing [`gates/lean4/scan_lean_bans.py`](../gates/lean4/scan_lean_bans.py) and [`gates/corpus_scanner.py`](../gates/corpus_scanner.py) for everyone to reuse.
- **Open-source handoff:** All harness code, deterministic release gates, operational utilities, system prompts, playbooks, and empirical data were scrubbed, unit-tested, and released under the MIT license as **OpenStriker**.
