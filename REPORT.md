# December 2026 Empirical Data Report

> Full quantitative audit of the 29-day autonomous multi-agent STEM research sprint (2026-11-26 through 2026-12-24) that motivated and hardened **OpenStriker**.

All code and manuscript numbers below are directly reproducible against [`Toolbloxindex/solved-problems`](https://github.com/Toolbloxindex/solved-problems) using `python3 gates/corpus_scanner.py <research_dir>` and against the live catalog snapshot at [`tomdco.com/research-catalog.json`](https://www.tomdco.com/research-catalog.json). Machine-readable data lives in [`data/december_2026_metrics.json`](data/december_2026_metrics.json). All specialist outreach metrics are reported strictly as anonymized aggregates.

---

## 1. Executive Scorecard

| Dimension | Verified Metric | How It Was Measured |
|---|---|---|
| **Sprint Window** | **29 calendar days** (`2026-11-26` to `2026-12-24`) | Live `research-catalog.json` timestamps |
| **Total Published Results** | **857** (`847` with Zenodo DOI, `689` unique DOIs) | Live `research-catalog.json` |
| **Major Breakthroughs / Selected Highlights** | **68 Majors** / **15 Selected Highlights** (`10/15` Lean 4) | Hard-capped via `gates/catalog_hygiene.py` |
| **Total Verification Code** | **1,564,243 LOC** (`1.56M` lines) | `gates/corpus_scanner.py` across `362` dirs |
| **Pure-Kernel Lean 4 Corpus** | **742,487 LOC** (`1,098` files, `82` projects, `36,839` decls) | `gates/corpus_scanner.py` |
| **Lean 4 Escape Hatches (`sorry` / `native_decide`)** | **0** code violations across `742,487` LOC | `gates/lean4/scan_lean_bans.py` |
| **Python & C/C++ Verification Code** | **764,707 LOC** Python (`1,174` files) + **57,049 LOC** C/C++ (`245` files) | `gates/corpus_scanner.py` |
| **Compiled Manuscripts** | **411 PDFs**, **3,458 total pages** (`8.4` pp avg, `34` pp max, `113.2 MiB`) | `pdfinfo` via `gates/corpus_scanner.py` |
| **Human-Auditable Statement Cards** | **58** `STATEMENT_CHECK.md` files (`< 60` lines each) | `gates/corpus_scanner.py` |
| **Formal Adversarial Verdicts Logged** | **115** (`106` passed, `9` explicit withholds/prior-art holds) | Verdict ledger (`92.2%` pass, `7.8%` kill) |
| **External Citations, Reuse & Reach (25 Dec 2026)** | **53+** independent citing works (`38` author groups, `7` arXiv preprints, none peer-reviewed yet), **15+** Wolfram MathWorld entries (`19` cites), **44** Palomar Registry entries, **1** joint arXiv (`2612.27195`), **5** live journal submissions, merged PRs in `google-deepmind/formal-conjectures` & `tejstead/heilbronn-site`, **702** Zenodo works (**20,184** views / **34,344** downloads) | Live-verified Dec 25, 2026 across Zenodo API, OpenAlex, arXiv, MathWorld, and GitHub |
| **Orchestration & Storage Telemetry** | **274** subagents, **32,000** transcript events, **145** audits, **1,704.3 GiB (`1.83 TB`)** reclaimed via `fstrim` | Execution logs & 65 automated hygiene runs |

---

## 2. Six Surprising Findings From the Forensic Audit

Digging into 29 days of raw corpus, audit, and verdict telemetry exposed six sharp empirical lessons that directly shaped OpenStriker's design:

![How Each Harness Technique Improved Output Quality Over Time](assets/02_quality_evolution_by_technique.png)

![Problem Source Inversion: 857 Results Grouped by Source](assets/04_where_breakthroughs_came_from.png)

![Non-Math STEM Leverage: 14% of Results Yielded 50% of Majors](assets/05_breakthroughs_by_field.png)

### Finding 1: The Source Inversion (`49.9%` of Volume Produced `0.0%` of Majors)
MathOverflow questions supplied **`428 / 857` (`49.9%`)** of our total catalog, yet generated **`0 / 68` (`0.0%`)** of our Major Breakthroughs. Every single Major Breakthrough came from deep open-problem literature (**`66 / 68`, `97.1%`**) or frontier arXiv preprints (**`2 / 68`, `2.9%`**).
- **Takeaway:** Problem sourcing dominates model capability. Early MathOverflow/OEIS sweeps are great for stress-testing a formalization pipeline, but high-impact breakthroughs require targeting explicitly named open conjectures and active arXiv frontiers.

### Finding 2: Non-Math STEM Was `3.7x` Over-Represented in Major Breakthroughs
Across all 857 results, pure Mathematics accounted for `86.5%` (`741`) while Computer Science, Physics, and Biology combined accounted for `13.5%` (`116`). Inside the **68 Major Breakthroughs**, however, non-Math STEM jumped to exactly **`50.0%` (`34 / 68`)**: `20` CS, `9` Physics, and `5` Biology vs `34` Math.
- **Takeaway:** Structured quantitative domains (quantum channels, evolutionary graph theory, online algorithms, approximation barriers, chemical reaction networks) offer unusually high leverage for automated symbolic search + exact certificate verification.

### Finding 3: Literal Zero `sorry` and Zero `native_decide` Across `742,487` Lean 4 LOC (and Why `grep` Lied)
Running naive `grep -rnE '\b(sorry|native_decide)\b'` across our Lean 4 corpus initially reported 6 hits. Forensic inspection revealed **all 6 hits were inside `/- ... -/` block docstrings stating `"zero sorry"` or `"zero native_decide"`**. Writing a proper lexical stripper (`gates/lean4/scan_lean_bans.py`) that handles arbitrarily nested Lean block comments, line comments, and string literals confirmed **0 real escape hatches across `1,098` `.lean` files and `36,839` declarations**.
- **Takeaway:** We replaced raw `grep` in `gates/lean4/check_lean_project.sh` with `gates/lean4/scan_lean_bans.py` so OpenStriker never false-positives on clean documentation.

### Finding 4: The Verification Maturation Curve (`30.4%` Strict Zero-Float AST Pass)
Running `gates/zero_float_audit.py` across all `158` top-level `verify*.py` scripts in `solved-problems` yields **`48 / 158` (`30.4%`)** passing strict zero-float, zero-`ast.Div`, zero-`assert` AST checks. Earlier December scripts relied heavily on `scipy`, `numpy`, or floating-point checks alongside proofs; once we instituted zero-float exact replay plus dual `-I -B` / `-O` execution in mid-December, late-month quantitative breakthroughs shipped with byte-exact integer/rational certificates.

### Finding 5: Blinded 5-Axis Model Bakeoff (`2.3x` Efficiency Advantage for Routine Audits)
Before scaling multi-family auditing on Dec 6-7, we froze 6 benchmark tasks (`T1` through `T6`) into read-only `0444` SHA-256 bundles (now generalized as `tools/freeze_inputs.py`) and graded blind outputs across 5 axes (`correctness`, `soundness`, `usefulness`, `calibration`, `clarity`, max `75` pts):
- Maximum effort (`xhigh`) scored **`69 / 75`** vs standard high effort (`high`) at **`64 / 75`**, with **both achieving `6 / 6` ground-truth hits**.
- High effort returned **`16.0` quality points per displayed weekly quota point** vs **`6.9`** for `xhigh` (**`2.3x`** higher efficiency, or `12.8` under conservative quota attribution).
- **Takeaway:** Route routine prior-art and first-pass red-team audits to `high`, and reserve `xhigh` for deep second passes, Lean formalizations, and high-stakes moonshots.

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
| **Verification (`857`)** | Lean 4 Verified `547` (`63.8%`, incl. `70` standalone paper formalizations) · Cross-Family Checked `296` (`34.5%`) · Tri-Family Audited `14` (`1.6%`) |
| **Problem Source (`857`)** | MathOverflow `428` (`49.9%`) · Open-Problem Literature `283` (`33.0%`) · arXiv `122` (`14.2%`) · OEIS `13` (`1.5%`) · Other `6` (`0.7%`) · Erdos Problems `5` (`0.6%`) |
| **Majors by Domain (`68`)** | Mathematics `34` (`50.0%`) · Computer Science `20` (`29.4%`) · Physics `9` (`13.2%`) · Biology `5` (`7.4%`) |
| **Majors by Outcome (`68`)** | Partial Progress `53` (`77.9%`) · Full Resolution `12` (`17.6%`) · Disproof `3` (`4.4%`) |
| **Majors by Verification (`68`)** | Cross-Family `49` (`72.1%`) · Lean 4 `17` (`25.0%`) · Tri-Family `2` (`2.9%`) |

### Daily Publication Cadence (`2026-11-26` to `2026-12-24`)

Notice the structural shift from **Volume Harvest** (`Nov 26` to `Dec 11`: `731` results, `0` Majors) to **Adversarial Breakthroughs** (`Dec 12` to `Dec 24`: `126` results, **`68` Majors**, `54.0%` Major rate):

![Three Lab Leads, Four Restructures, and Where Breakthroughs Appeared](assets/12_lead_eras_and_paradigm_shifts.png)

---

## 4. Pure-Kernel Lean 4 & Manuscript Scale

Across `362` standalone research directories in `solved-problems/research/`:
- **Total verification code:** **`1,564,243` LOC** (`742,487` Lean 4 + `764,707` Python + `57,049` C/C++/headers).
- **Lean 4 scale:** `82` research directories contain `.lean` code (`1,098` files, `705,391` non-blank LOC, `36,839` declarations, **`~9,055` average Lean LOC per formalized project**).
- **Zero-escape purity:** `0` `sorry`, `0` `admit`, `0` `native_decide`, `0` custom `axiom`, `0` `unsafe`, `0` `implemented_by` in executable code.
- **Manuscripts:** `454` `.tex` files and `411` compiled PDFs totaling **`3,458` pages** (`113.2 MiB`), including `11` multi-version iterative research directories (up to `v4.1`). The two longest manuscripts tie at **34 pages** (`evo-moran-sharp-asymptotics` and `arbor-ehrhart-real-roots` v4.0), followed by two 32-page manuscripts (`reiner-saliola-welker-symmetrized-shuffling-commutativity` v2.0 and `odd-pretzel-slice-torus` v2.0).

### Top 15 Largest Pure-Kernel Lean 4 Formalizations

![1.56M Lines of Verification Code, Down to the Lean 4 Proofs](assets/06_verification_code_and_lean4.png)

| Rank | Research Directory (`solved-problems/research/`) | Lean 4 LOC | Files | Declarations |
|---:|---|---:|---:|---:|
| 1 | `reiner-saliola-welker-symmetrized-shuffling-commutativity` | **56,932** | 21 | 1,341 |
| 2 | `pfr-shear-polarization-bounded-torsion` | **45,384** | 17 | 1,445 |
| 3 | `poset-neighbors-above-0311` | **41,994** | 35 | **3,391** |
| 4 | `dolega-multivariate-qt-kostka` | **33,583** | 18 | 1,230 |
| 5 | `chromatic-zeros-below-367-cubic-594` | **29,329** | 37 | 1,770 |
| 6 | `behrend-fischer-gangl-gog-magog-pentagons` *(cited in arXiv:2612.28892)* | **21,069** | 13 | 572 |
| 7 | `alfran-simpson-tuffley-hypercube-edge-slide-connectivity` | **21,063** | 17 | 553 |
| 8 | `crampe-vinet-zaimi-askey-wilson-centralizer` | **19,194** | 12 | 630 |
| 9 | `transposition-diamond-norm-133-200` | **18,779** | 14 | 766 |
| 10 | `woodall-strict-quarter-bound` | **18,488** | 13 | 465 |
| 11 | `dairyko-hogben-lin-graph-entropies` | **16,139** | 15 | 351 |
| 12 | `dadderio-riccardi-siconolfi-dyck` | **14,150** | 10 | 475 |
| 13 | `sierksma-tverberg-4-2-planar` | **14,121** | 13 | 540 |
| 14 | `egz-below-4-product-codes` | **12,674** | 13 | 420 |
| 15 | `ppt2-ipt2-dim10-single-channel` *(most modular: 69 files)* | **12,325** | **69** | 824 |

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

![Nine Open Problems It Did Not Solve](assets/08_problems_it_did_not_solve.png)

![Five Production Failures and the Blocking Gates They Created](assets/07_crises_to_gates.png)

Every single catch below happened on a draft that *already passed* its primary discovery agent:
1. **Missing `* BASE` (`2^80`) scaling factor (`erdos-minimum-overlap-36`):** Hostile Striker caught `ceil(18 * error)` instead of `ceil(18 * BASE * error)` at `verify.py:143`; patched, verified across `18/18` primary + `10/10` blind clean-room mutation controls, and transparently disclosed.
2. **Subtle `j = 0` decay bug (`PROOF.md` Eq. 16):** Blind hostile audit caught `2^{|j-k|/4} |h_{i,0}|` failing at `j = 0` as `k -> inf`; repaired via exact two-part bounds `<= 82 < 2^{10}` in Lemma 6.1.
3. **Defensive verifier oversight in `transform(c)`:** Blind auditor noticed the certificate checked only `c[0]` instead of `max(abs(u) for u in c) * comb(8, j)` over all coefficients; patched and re-verified.
4. **False intermediate calculus step (Section 6.2) & `d = 18` high-row load repair:** Caught independently by Striker and Blind Referee, supplying exact 1-line calculus and 2-sentence load fixes before upload.
5. **Type-2 concentration prose slip across `3,548,556` mesh points:** Caught during clean-room replay and replaced with an exact 3-line pairwise sum repair.
6. **Typography, standalone packaging, & hygiene catches:** Caught and fixed a `--as=` LaTeX ligature rendering error (`-{-}as=`), a sibling-file import preventing standalone replay in `verify_min_latency.py`, and an internal model-name leak in an early v1.0 preprint (scrubbed in v2.0 `10.5281/zenodo.25261381`).

---

## 6. Orchestration, Infrastructure, and Anonymized Outreach Funnel

### Infrastructure Telemetry
- **Orchestration volume:** `32,000` recorded transcript events across the two-lead stack, `274` subagents dispatched, `126` coordinator status briefings (`404 KB`), and `145` saved audit reports (`Dec 7` through `Dec 24`).
- **Storage & WSL2 disk resilience:** `65` automated 6-hourly runs of our storage hygiene daemon (`2026-12-08` to `2026-12-24`, generalized as `tools/storage_hygiene.py`) safely pruned **`69` dead scratch directories (`156.41 GB`)** inside finished campaigns and reclaimed **`1,829,931,364,352 bytes` (`1,704.3 GiB` / `1.83 TB` decimal)** back to the host drive via `fstrim -v /`, with zero data loss and `100%` daily backup uptime.

### Anonymized Human Outreach & Academia Response Funnel

![Internal Verification and External Reception](assets/08_verification_and_external_reception.png)

![53 Independent Citing Works, 15 MathWorld Entries, Reuse and Zenodo Reach](assets/09_external_citations.png)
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
| Active peer-reviewed journal submissions (plus 2 scope/backlog desk-rejects, 0 math objections) | **5** |
| Fastest specialist reply confirming publishability | **25 min** |
| arXiv endorsement unlocked (`math.OC`) | **1** |
| Permanent [Palomar Registry](https://palomar-registry.org/?q=Correia) entries (`23` self-withdrawn) | **44** |
| Polite acknowledgments or deferred reading | **10** |
| Critical / negative reactions | **1** |

*The single most informative external technical interaction occurred when an independent specialist read our Erdos-Szekeres fourth-root preprint and replied with an explicit exponential lower-bound obstruction to one of our auxiliary sections, directly illustrating why public, verifiable preprints and candid scientific correspondence remain irreplaceable.*
