# 06. Problem Selection, Domain Leverage, and the 30-Minute Pre-Screen

The single biggest discovery in our December 2026 empirical audit ([`REPORT.md`](../REPORT.md)) was not about prompt engineering or model size. It was about **problem selection**:

- **Source Inversion:** MathOverflow supplied `49.9%` (`428 / 857`) of our catalog volume, yet produced **`0.0%` (`0 / 68`)** of our Major Breakthroughs. Literally **`100%` of all 68 Major Breakthroughs** came from deep open-problem literature (`66`) and frontier arXiv preprints (`2`).
- **Cross-STEM Leverage (`3.7x`):** Computer Science (`20`), Physics (`9`), and Biology (`5`) made up only `13.5%` of total entries, yet produced **`50.0%` (`34 / 68`)** of all Major Breakthroughs.

Choosing the right problem multiplies your expected impact by an order of magnitude before you spend a single API token.

---

## 1. The Five High-Leverage Archetypes (Where AI + Verification Excels)

Look for open questions in your field that fall into one of these five structural shapes:

| Archetype | Why AI + Exact Checking Wins | Concrete Examples From December 2026 |
|---|---|---|
| **1. Finite Witnesses & Explicit Counterexamples** | Numerical search (C/Python/SAT/local search) finds candidate structures fast; exact rational arithmetic or Lean 4 turns a single finite witness into an airtight disproof. | 54-vertex & 57-vertex planar uniform Bunkbed counterexamples; `d = 10` rational IPT quantum channel (`EB = 3`); CRNT planar Hopf/limit-cycle witnesses; Sendov finite-degree witnesses. |
| **2. Exact Primal-Dual / LP / Flag-Algebra / Interval BnB Barriers** | Agents can iterate rapidly on LP/SDP relaxations, flag algebras, or branch-and-bound splittings in C/Python, then export an exact rational dual certificate whose verification takes seconds and requires zero trust in the solver. | Erdos Problem #36 (`0.38068 < c < 0.38085`); Lebesgue universal cover Sprague `49.5x` break; Real Grothendieck `K_G^R > 1.77457`; Turan tetrahedron `< 0.557305`; Santa Claus `13/4` CLP gap; `1.913` randomized online makespan. |
| **3. Quantitative Threshold & Constant Sharpening** | Existing proofs often leave massive slack in combinatorial case splits, discharging rules, or analytic inequalities that human authors did not optimize exhaustively. | DP Borodin-Kostochka threshold cut `6,342,494x` (to `Delta >= 473`); Chromatic zeros `< 3.67(Delta - 1)`; Poset balance `> 311/1000`; Evolutionary Moran sharp fixation asymptotics. |
| **4. Structured Cross-STEM Mathematical Models** | Fields like quantum information, chemical reaction network theory (CRNT), evolutionary graph theory, coding theory, and online algorithms have crisp finite-dimensional definitions without multi-volume prerequisite towers. | `PPT^3` disproof & unbounded EB index; CRNT multistationarity & global stability dichotomies; deletion-channel symmetry; entanglement-assisted Shannon capacity exponential separation. |
| **5. Self-Contained Lean 4 Formalizations** | Problems whose definitions fit cleanly inside existing Mathlib libraries (`Finset`, `SimpleGraph`, `Matrix`, `Polynomial`, `ZMod`, basic probability/analysis) can reach zero-sorry pure-kernel proofs quickly. | `70` standalone Lean 4 papers (`742,487` LOC, `0 sorry`, `0 native_decide`), including `56,932`-LOC symmetrized shuffling commutativity and `45,384`-LOC bounded-torsion PFR. |

---

## 2. The Four Trap Zones (Avoid or Time-Box Ruthlessly)

Our 12+ honest zero-consolation moonshot kills taught us exactly where current autonomous loops stall:

1. **Deep Conceptual Paradigm Barriers:** Problems waiting for a fundamentally new mathematical theory rather than sharper analysis or finite constructions (e.g., Log-Rank Conjecture, Erdos-Gyarfas Conjecture, full Tuza's Conjecture, general deterministic Makespan `< 11/6`).
2. **Symmetry-Resistant Combinatorial Explosions:** Searches whose witness space grows super-exponentially with no algebraic symmetry reduction or tight LP pruning (e.g., Ramsey `R(3,3,3,3) >= 52`, `R(3,3,3,3,3) >= 163`, Ryser `(r, nu) = (7, 1)`).
3. **Unscreened Live Benchmark Leaderboards:** Active optimization constants can move weekly on public repos (such as `teorth/optimizationproblems`) or recent arXiv/Zenodo uploads. Always check live leaderboards *before* writing code.
4. **Mathlib Prerequisite Deserts:** Attempting a Lean 4 formalization of a theorem that requires formalizing 50,000 lines of missing algebraic geometry, manifolds, or specialized PDE theory first. Either prove the theorem analytically + with exact certificates first, or verify Mathlib coverage *before* committing to Lean 4.

---

## 3. The 30-Minute Pre-Screen Checklist (Run Before Round 1)

Before spawning an expensive multi-round campaign, run `prompts/problem-scout.md` and `prompts/prior-art-auditor.md` through these 6 checks:

1. **Exact Source Citation:** Locate the exact paper, arXiv ID, theorem/conjecture number, and page where the problem is stated as open. Never work from a paraphrased summary alone.
2. **Freshness & Leaderboard Ambush:** Search arXiv (last 24 months), Zenodo, Google Scholar, and domain trackers (`teorth/optimizationproblems`, Erdős Problems database, Open Problem Garden, Kourovka Notebook, IQOQI quantum open problems) for any newer bound, partial resolution, or PR.
3. **Observed-Resolution Check:** Ask explicitly: *"Does this open question already follow directly from a combination of two existing published theorems?"* (If yes, document it honestly as an observed resolution rather than claiming an original breakthrough.)
4. **Definition & Edge-Case Pinning:** Verify every convention (`0` included or excluded, strict vs. weak inequality, simple vs. multigraph, real vs. complex scalars, proper vs. full isometries, connected vs. disconnected).
5. **Target Verification Tier:** Decide upfront whether success will be certified by **Pure-Kernel Lean 4** or a **Zero-Float Exact Certificate** (`gates/zero_float_audit.py`). If you cannot articulate what an independent 100-line checker would verify, the problem is still under-specified.
6. **Pre-Registered Kill Triggers:** Write down your exact kill condition in `PLAN.md` before starting (e.g., *"Kill if a 2-hour primal-dual probe shows the relaxation gap stays above `1.57`"* or *"Kill if two rounds produce no new potential function"*). Pre-registered kill rules eliminate sunk-cost bias.

---

## 4. Curated Places to Source High-Value Open Problems

- **Mathematics:** Recent arXiv papers with explicit numbered `Conjecture` / `Open Problem` sections, Erdős Problems (`erdosproblems.com`), Kourovka Notebook (group theory), Open Problem Garden, `teorth/optimizationproblems` (check open PRs first!).
- **Quantum Information & Mathematical Physics:** IQOQI Vienna Open Quantum Problems list, recent `quant-ph` / `math-ph` papers with explicit finite-dimensional channel/entanglement conjectures.
- **Theoretical Computer Science:** Recent STOC/FOCS/SODA/ICALP/APPROX/ITCS papers listing exact factor-revealing LP gaps, online competitive ratios, or Boolean Fourier/complexity barriers.
- **Systems Biology & Applied Math:** Chemical Reaction Network Theory (CRNT) multistationarity/oscillation conjectures (e.g., *SIADS*, *Bull. Math. Biol.*), evolutionary graph theory fixation/amplification conjectures.
