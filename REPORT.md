# December 2026 Empirical Data Report

> Full quantitative audit of the 29-day autonomous multi-agent STEM research sprint (2026-11-26 through 2026-12-24) that motivated and hardened **OpenStriker**.

**How to read this report.** Impact tiers (Major, Flagship, Standard, Note) are assigned by the lab itself, and "verdicts" are internal reviews by AI agents. Neither is journal peer review, which is still pending for most results. The findings are observations from one lab in which models, problem sources, and gates changed together, so they do not isolate the effect of any one technique.

All code and manuscript numbers below are directly reproducible against [`Toolbloxindex/solved-problems`](https://github.com/Toolbloxindex/solved-problems) using `python3 gates/corpus_scanner.py <research_dir>` and against the live catalog snapshot at [`tomdco.com/research-catalog.json`](https://www.tomdco.com/research-catalog.json). Machine-readable data lives in [`data/december_2026_metrics.json`](data/december_2026_metrics.json). All specialist outreach metrics are reported strictly as anonymized aggregates.

---

## 1. Executive Scorecard

| Dimension | Verified Metric | How It Was Measured |
|---|---|---|
| **Sprint Window** | **29 calendar days** (`2026-11-26` to `2026-12-24`) | Live `research-catalog.json` timestamps |
| **Unique Problems Attempted** | **4,316** (`2,357` proof/research stage, `9,032` tracked runs) | Primary SQLite, director, receipt, and wave ledgers |
| **Total Published Results** | **857** (`847` with Zenodo DOI, `689` unique DOIs) | Live `research-catalog.json` |
| **Major Breakthroughs / Selected Highlights** | **68 Majors** / **15 Selected Highlights** (`10/15` Lean 4) | Hard-capped via `gates/catalog_hygiene.py` |
| **Total Verification Code** | **1,564,243 LOC** (`1.56M` physical lines, including blanks, comments, and embedded certificate data) | `gates/corpus_scanner.py` across `362` dirs |
| **Pure-Kernel Lean 4 Corpus** | **742,487 LOC** (`1,098` files, `82` projects, `36,839` decls) | `gates/corpus_scanner.py` |
| **Lean 4 Escape Hatches (`sorry` / `native_decide`)** | **0** code violations across `742,487` LOC (source scan; also `0` `decide +native` and `bv_decide`) | `gates/lean4/scan_lean_bans.py` |
| **Python & C/C++ Verification Code** | **764,707 LOC** Python (`1,174` files) + **57,049 LOC** C/C++ (`245` files) | `gates/corpus_scanner.py` |
| **Compiled Manuscripts** | **411 PDFs**, **3,458 total pages** (`8.4` pp avg, `34` pp max, `113.2 MiB`) | `pdfinfo` via `gates/corpus_scanner.py` |
| **Human-Auditable Statement Cards** | **58** `STATEMENT_CHECK.md` files (`< 60` lines each) | `gates/corpus_scanner.py` |
| **Formal Adversarial Verdicts Logged** | **115** (`106` passed, `9` explicit withholds/prior-art holds) | Verdict ledger (`92.2%` pass, `7.8%` kill) |
| **External Citations, Reuse & Reach (25 Dec 2026)** | **53+** independent citing works (`38` author groups, `7` arXiv preprints, none peer-reviewed yet), **15+** Wolfram MathWorld entries (`19` cites), **44** Palomar Registry entries, **1** joint arXiv (`2612.27195`), **5** journal submissions under review (none accepted yet), merged PRs in `google-deepmind/formal-conjectures` & `tejstead/heilbronn-site`, **702** Zenodo works (**20,184** views / **34,344** downloads) | Live-verified Dec 25, 2026 across Zenodo API, OpenAlex, arXiv, MathWorld, and GitHub |
| **Orchestration & Storage Telemetry** | **274** subagents, **32,000** transcript events, **145** audits, **1,704.3 GiB (`1.83 TB`)** reclaimed via `fstrim` | Execution logs & 65 automated hygiene runs |

---

## 2. Six Findings From the Audit

Six lessons from 29 days of corpus, audit, and verdict data shaped OpenStriker's design:

![How each harness upgrade changed output quality, by self-assigned impact tier](assets/02_quality_evolution_by_technique.png)

### Finding 1: The Source Inversion (`49.9%` of Volume Produced `0.0%` of Majors)

![MathOverflow gave half the results and no breakthroughs](assets/04_where_breakthroughs_came_from.png)

MathOverflow questions supplied **`428 / 857` (`49.9%`)** of our total catalog, yet generated **`0 / 68` (`0.0%`)** of our Major Breakthroughs. Every single Major Breakthrough came from deep open-problem literature (**`66 / 68`, `97.1%`**) or frontier arXiv preprints (**`2 / 68`, `2.9%`**).
- **Takeaway:** In this sprint, problem source separated Majors from Notes more sharply than anything else we tracked. The tier rubric itself rewards named open problems, so part of this gap is by construction. Early MathOverflow/OEIS sweeps are great for stress-testing a formalization pipeline, but high-impact breakthroughs require targeting explicitly named open conjectures and active arXiv frontiers.

### Finding 2: Non-Math STEM Was `3.7x` Over-Represented in Major Breakthroughs

![Half of the breakthroughs were outside mathematics](assets/05_breakthroughs_by_field.png)

Across all 857 results, pure Mathematics accounted for `86.5%` (`741`) while Computer Science, Physics, and Biology combined accounted for `13.5%` (`116`). Inside the **68 Major Breakthroughs**, however, non-Math STEM jumped to exactly **`50.0%` (`34 / 68`)**: `20` CS, `9` Physics, and `5` Biology vs `34` Math.
- **Takeaway:** Structured quantitative domains (quantum channels, evolutionary graph theory, online algorithms, approximation barriers, chemical reaction networks) offer unusually high leverage for automated symbolic search + exact certificate verification.

### Finding 3: Literal Zero `sorry` and Zero `native_decide` Across `742,487` Lean 4 LOC (and Why `grep` Lied)
Running naive `grep -rnE '\b(sorry|native_decide)\b'` across our Lean 4 corpus initially reported 6 hits. Forensic inspection revealed **all 6 hits were inside `/- ... -/` block docstrings stating `"zero sorry"` or `"zero native_decide"`**. Writing a proper lexical stripper (`gates/lean4/scan_lean_bans.py`) that handles arbitrarily nested Lean block comments, line comments, and string literals confirmed **0 real escape hatches across `1,098` `.lean` files and `36,839` declarations**. A rescan on Dec 25 with a stricter token list (`decide +native`, `native := true`, `bv_decide`, `ofReduceBool`, inline `axiom`) also found `0`. This is a source scan. Whether a given theorem depends only on standard axioms is established per project by its kernel build and `#print axioms` audit.
- **Takeaway:** We replaced raw `grep` in `gates/lean4/check_lean_project.sh` with `gates/lean4/scan_lean_bans.py` so OpenStriker never false-positives on clean documentation.

### Finding 4: The Verification Maturation Curve (`30.4%` Strict Zero-Float AST Pass)
Running `gates/zero_float_audit.py` across the `158` primary verifier scripts in `solved-problems` (`research/*/verify*.py` plus `research/*/verify/verify*.py`) yields **`48 / 158` (`30.4%`)** passing strict zero-float, zero-`ast.Div`, zero-`assert` AST checks. The other `110` do not meet the standard this repository now enforces. Earlier December scripts relied heavily on `scipy`, `numpy`, or floating-point checks alongside proofs; once we instituted zero-float exact replay plus dual `-I -B` / `-O` execution in mid-December, late-month quantitative breakthroughs shipped with byte-exact integer/rational certificates.

### Finding 5: Blinded 5-Axis Model Bakeoff (`2.3x` Local Efficiency Heuristic for Routine Audits)
Before scaling multi-family auditing on Dec 6-7, we froze 6 benchmark tasks (`T1` through `T6`) into read-only `0444` SHA-256 bundles (now generalized as `tools/freeze_inputs.py`). The `high` vs `xhigh` effort comparison ran across the **3 prior-art audit tasks (`T1` through `T3`)**, each blind-graded `1` to `5` across `5` axes (`correctness`, `soundness`, `usefulness`, `calibration`, `clarity`; `25` pts/task, **`75` pts max**):
- Maximum effort (`xhigh`) scored **`69 / 75`** vs standard high effort (`high`) at **`64 / 75`**, with **both achieving `3 / 3` ground-truth hits** (`6 / 6` across all six effort runs).
- High effort returned **`16.0` quality points per displayed weekly quota point** vs **`6.9`** for `xhigh` (**`2.3x`** higher efficiency, or `12.8` under conservative quota attribution).
- **Takeaway:** With one run on three tasks, treat `2.3x` as a local routing heuristic rather than a general benchmark: route routine prior-art and first-pass red-team audits to `high`, and reserve `xhigh` for deep second passes, Lean formalizations, and high-stakes moonshots.

### Finding 6: Even Disciplined Catalogs Drift Without Taxonomy Normalization
Auditing our live `research-catalog.json` uncovered 6 MSC subject-area capitalization splits (e.g., `68 Computer Science` [17] vs `68 Computer science` [14]; `81 Quantum theory` [16] vs `81 Quantum Theory` [3]; `60 Probability theory` [3] vs `60 Probability Theory` [1]). Small metadata drifts accumulate invisibly unless checked mechanically by CI.

---

## 3. Catalog Breakdown (`857` Published Results)

### By Domain, Tier, Outcome, Verification, and Source

| Category | Breakdown |
|---|---|
| **Domain (`857`)** | Mathematics `741` (`86.5%`) · Computer Science `59` (`6.9%`) · Physics `38` (`4.4%`) · Biology `19` (`2.2%`) |
| **Impact Tier (`857`)** | Major Breakthrough `68` (`7.9%`, incl. `15` Selected Highlights) · Flagship `120` (`14.0%`) · Standard `91` (`10.6%`) · Note `578` (`67.4%`) |
| **Outcome (`857`)** | Partial Progress `458` (`53.4%`) · Full Resolution `204` (`23.8%`) · Disproof `195` (`22.8%`) |
| **Verification (`857`)** | Lean 4 Verified `547` (`63.8%`: `477` factory-era Lean formalizations archived in `solved-problems` outside `research/` + `70` standalone paper formalizations across `82` Lean dirs in `research/`, `58` with `STATEMENT_CHECK.md` cards) · Cross-Family Checked `296` (`34.5%`) · Tri-Family Audited `14` (`1.6%`) |
| **Problem Source (`857`)** | MathOverflow `428` (`49.9%`) · Open-Problem Literature `283` (`33.0%`) · arXiv `122` (`14.2%`) · OEIS `13` (`1.5%`) · Other `6` (`0.7%`) · Erdos Problems `5` (`0.6%`) |
| **Majors by Domain (`68`)** | Mathematics `34` (`50.0%`) · Computer Science `20` (`29.4%`) · Physics `9` (`13.2%`) · Biology `5` (`7.4%`) |
| **Majors by Outcome (`68`)** | Partial Progress `53` (`77.9%`) · Full Resolution `12` (`17.6%`) · Disproof `3` (`4.4%`) |
| **Majors by Verification (`68`)** | Cross-Family `49` (`72.1%`) · Lean 4 `17` (`25.0%`) · Tri-Family `2` (`2.9%`) |

### Problems Attempted and Conversion Rate (CVR) Across Architectures (`v1` to `v5`)

Auditing all primary execution ledgers (`conjecture-worker` receipts, `lts-factory` SQLite jobs, Research Director state, and `v4b`/`v5` wave logs, excluding zero-compute pre-screens uniformly) shows **4,316 unique problems attempted** (`2,357` reaching proof or research stage; `9,032` tracked runs). Moving from the stateless throughput factory (`v2`) to the two-lead hostile-review split (`v5`) cut attempted problems by **22x** (`3,107` down to `142`) while lifting cohort Major Breakthrough CVR from **0.0% to 44.4%** (`45.8%` by live catalog date):

![Fewer problems, far more breakthroughs: attempts and conversion rate across lab versions](assets/03_attempts_and_cvr.png)

| Era | Dates (UTC) | Unique Attempted (Proof-Stage) | Problems Published (Hit Rate) | Cohort Majors (Cohort CVR) | Live Catalog Pub / Maj (Live Major CVR) |
|---|---|---:|---:|---:|---:|
| **v1** | Nov 26-29 | 36 (36) | 23 (63.9%) | 0 (0.0%) | 42 / 0 (0.0%) |
| **v2** | Nov 30-Dec 3 | 3,107 (1,178) | 331 (10.7%) | 0 (0.0%) | 333 / 0 (0.0%) |
| **v3** | Dec 4-6 | 799 (769) | 161 (20.2%) | 0 (0.0%) | 205 / 0 (0.0%) |
| **v4** | Dec 7-14 | 232 (232) | 157 (67.7%) | 5 (2.2%) | 158 / 3 (1.3%) |
| **v5** | Dec 15-24 | 142 (142) | 111 (78.2%) | 63 (44.4%) | 119 / 65 (45.8%) |
| **Total** | **29 days** | **4,316 (2,357)** | **783 (18.1%)** | **68 (1.6%)** | **857 / 68 (1.6%)** |

*Cohort note:* `8` Dec 11-12 `v4` papers (including `2` Majors) received monochrome v2.0/v3.0 polish on Dec 24, shifting their live `published_at` into `v5`; both discovery-cohort and live-catalog columns are reported side by side. Problem-level publish hit rate avoids multi-note inflation in `v1` (`23` distinct problems produced `42` catalog entries).

![How the lab architecture evolved in 29 days](assets/11_lab_architecture_evolution.png)

### Daily Publication Cadence (`2026-11-26` to `2026-12-24`)

Notice the structural shift from **Volume Harvest** (`Nov 26` to `Dec 11`: `731` results, `0` Majors) to **Adversarial Breakthroughs** (`Dec 12` to `Dec 24`: `126` results, **`68` Majors**, `54.0%` Major rate):

![Volume peaked first, breakthroughs followed](assets/12_lead_eras_and_paradigm_shifts.png)

---

## 4. Pure-Kernel Lean 4 & Manuscript Scale

Across `362` standalone research directories in `solved-problems/research/`:
- **Total verification code:** **`1,564,243` LOC** (`742,487` Lean 4 + `764,707` Python + `57,049` C/C++/headers).
- **Lean 4 scale:** `82` research directories contain `.lean` code (`1,098` files, `705,391` non-blank LOC, `36,839` declarations, **`~9,055` average Lean LOC per formalized project**).
- **Zero-escape purity:** `0` `sorry`, `0` `admit`, `0` `native_decide`, `0` custom `axiom`, `0` `unsafe`, `0` `implemented_by` in executable code.
- **Manuscripts:** `454` `.tex` files and `411` compiled PDFs totaling **`3,458` pages** (`113.2 MiB`), including `11` multi-version iterative research directories (up to `v4.1`). The two longest manuscripts tie at **34 pages** (`evo-moran-sharp-asymptotics` and `arbor-ehrhart-real-roots` v4.0), followed by two 32-page manuscripts (`reiner-saliola-welker-symmetrized-shuffling-commutativity` v2.0 and `odd-pretzel-slice-torus` v2.0).

Line counts measure effort, not importance, so we do not rank projects by them here. Per-project counts for the `15` largest formalizations are in [`data/december_2026_metrics.json`](data/december_2026_metrics.json) under `archive_code_and_manuscripts.lean4.top_15_projects`.

---

## 5. Adversarial Verdicts, Caught Bugs, and Honest Kills

### Formal Verdict Funnel (`115` Audited Entries)

| Verdict Outcome | Count | Share | Meaning |
|---|---:|---:|---|
| `CERTIFIED_PASS` | 81 | 70.4% | Independent replay & adversarial review passed cleanly |
| `no_gap` | 24 | 20.9% | Blind theorem-by-theorem audit found zero gaps |
| `CERTIFIED_PASS_AFTER_MINOR_FIX` | 1 | 0.9% | Passed after patching an audit-identified defect |
| `HOLD_PRIOR_ART` | 4 | 3.5% | Killed before publication due to prior art uncovered by auditor |
| `WITHHELD_NO_NEW_UNIVERSAL_RECORD` | 2 | 1.7% | Cleanly verified partial work withheld because no universal record fell |
| `WITHHELD_NO_NEW_RECORD` | 2 | 1.7% | Withheld against live optimization benchmarks (`teorth/optimizationproblems`, etc.) |
| `WITHHELD_TINY_DELTA` | 1 | 0.9% | Mathematically clean but improvement delta too minor to publish |
| **Total Formal Verdicts** | **115** | **100.0%** | **106 passed (`92.2%`), 9 withheld (`7.8%`)** |

Beyond the 9 formal verdict withholds, **10+ pre-screening saves** halted crowded problems before compute spend, **23 early Palomar entries** were self-withdrawn during quality tightening, and **12+ multi-family moonshots** were killed honestly with **zero consolation papers**, including:
- Quantum `AS = APPT` (`69,071` witness trials + proving the 5-Gap Extreme Ray obstruction)
- Log-Rank Conjecture (3-family feasibility kill `<= 0.3%`)
- Erdos-Gyarfas Conjecture (3-family kill `<= 0.5%`)
- Ramsey `R(3,3,3,3) >= 52` (2-family kill after proving `R({C_3,C_4}, K_3, K_3) = 13`, killing Hoffman-Singleton even on `K_{50}`)
- Ramsey `R(3,3,3,3,3) >= 163` (2-family kill via Blowup Ratio Obstruction `n/alpha >= 3.24`)
- Vizing's Conjecture (`> 3/4`), Ryser `(7,1)` & `r=4`, Tuza's Conjecture, General Makespan `< 11/6`, Metric UFLP (`< 1.488`), and Classic 1D Online Bin Packing.

### Real Defects Caught Before Publication by Hostile Strikers & Blind Referees

![Five failures and the gates they created](assets/07_crises_to_gates.png)

Every single catch below happened on a draft that *already passed* its primary discovery agent:
1. **Missing `* BASE` (`2^80`) scaling factor (`erdos-minimum-overlap-36`):** Hostile Striker caught `ceil(18 * error)` instead of `ceil(18 * BASE * error)` at `verify.py:143`; patched, verified across `18/18` primary + `10/10` blind clean-room mutation controls, and transparently disclosed.
2. **Subtle `j = 0` decay bug (`PROOF.md` Eq. 16):** Blind hostile audit caught `2^{|j-k|/4} |h_{i,0}|` failing at `j = 0` as `k -> inf`; repaired via exact two-part bounds `<= 82 < 2^{10}` in Lemma 6.1.
3. **Defensive verifier oversight in `transform(c)`:** Blind auditor noticed the certificate checked only `c[0]` instead of `max(abs(u) for u in c) * comb(8, j)` over all coefficients; patched and re-verified.
4. **False intermediate calculus step (Section 6.2) & `d = 18` high-row load repair:** Caught independently by Striker and Blind Referee, supplying exact 1-line calculus and 2-sentence load fixes before upload.
5. **Type-2 concentration prose slip across `3,548,556` mesh points:** Caught during clean-room replay and replaced with an exact 3-line pairwise sum repair.
6. **Typography, standalone packaging, & hygiene catches:** Caught and fixed a `--as=` LaTeX ligature rendering error (`-{-}as=`), a sibling-file import preventing standalone replay in `verify_min_latency.py`, and a stray internal model label inside the mathematical text of an early v1.0 preprint (removed in v2.0 `10.5281/zenodo.25261381`).

---

## 6. Orchestration, Infrastructure, and Anonymized Outreach Funnel

### Infrastructure Telemetry
- **Orchestration volume:** `32,000` recorded transcript events across the two-lead stack, `274` subagents dispatched, `126` coordinator status briefings (`404 KB`), and `145` saved audit reports (`Dec 7` through `Dec 24`).
- **Storage & WSL2 disk resilience:** `65` automated 6-hourly runs of our storage hygiene daemon (`2026-12-08` to `2026-12-24`, generalized as `tools/storage_hygiene.py`) safely pruned **`69` dead scratch directories (`156.41 GB`)** inside finished campaigns and reclaimed **`1,829,931,364,352 bytes` (`1,704.3 GiB` / `1.83 TB` decimal)** back to the host drive via `fstrim -v /`, with zero data loss and `100%` daily backup uptime.

### Anonymized Human Outreach & Academia Response Funnel

![53 independent works cite the archive; none is peer reviewed yet](assets/09_external_citations.png)

To test whether autonomous results actually stand up to working domain experts, we sent **64 paced, paper-specific specialist emails** across 65 papers over 11 consecutive days (`4` on Dec 9, then strictly `6/day` Dec 10-19: `27` Math, `14` CS, `12` Biology, `11` Physics), tracking **90 total threads**:

| External Outcome (Anonymized Aggregate) | Count |
|---|---:|
| Active human researcher co-authorships (incl. public [`arXiv:2612.27195`](https://arxiv.org/abs/2612.27195)) | **2** |
| Independent citing works live-verified Dec 25, 2026 (`38` author groups; `7` arXiv preprints, `41` Zenodo preprints, `3` software deposits, `2` datasets; **0 peer-reviewed yet**) | **53+** |
| Wolfram MathWorld editorial citations (15/15 entries live-verified Dec 25, 2026; editorial listing is not peer review) | **15+ entries / 19 cites** |
| External repository reuse PRs merged (`google-deepmind/formal-conjectures#9281`, `tejstead/heilbronn-site#434` & `#493`) | **3 merged PRs** |
| Zenodo public account totals (owner `2045934`, `702` works / `1,586` versions; raw event counters can include automated traffic) | **20,184 views / 34,344 downloads** |
| Explicit publish green lights or specialist confirmation of Lean 4 statement accuracy | **4** |
| Substantive specialist exchanges (technical feedback, venue advice, obstruction proofs, new leads) | **17+** |
| Submissions under review at peer-reviewed journals, none accepted yet (plus 2 scope/backlog desk-rejects, 0 math objections) | **5** |
| Fastest specialist reply confirming publishability | **25 min** |
| arXiv endorsement unlocked (`math.OC`) | **1** |
| Permanent [Palomar Registry](https://palomar-registry.org/?q=Correia) entries (`23` self-withdrawn) | **44** |
| Polite acknowledgments or deferred reading | **10** |
| Critical / negative reactions | **1** |

*The single most informative external technical interaction occurred when an independent specialist read our Erdos-Szekeres fourth-root preprint and replied with an explicit exponential lower-bound obstruction to one of our auxiliary sections, directly illustrating why public, verifiable preprints and candid scientific correspondence remain irreplaceable.*
