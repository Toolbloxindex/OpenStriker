# 08. From Verified Proof to Credible Science

Producing a verified proof in a local folder is only half the work. Getting real mathematicians, physicists, or computer scientists to trust, cite, collaborate on, or referee your result requires **disciplined tier calibration, transparent disclosures, and the right publication sequence**.

---

## 1. Objective Impact Tiers & Materiality Rubric

Never classify your own results by vibes or LLM adjectives ("groundbreaking", "revolutionary"). Use the same 4-tier impact scheme enforced by `gates/catalog_hygiene.py` and `playbooks/01-architecture.md`, default every new verified release to **`Flagship`**, and **when in doubt always pick the more modest tier**:

| Tier | Standard | Concrete Evidence Required |
|---|---|---|
| **Selected Highlight** *(Hard cap: `<= 15`)* | Curated showcase subset of Major Breakthroughs | Strictly smaller than `Majors` (`len(Highlights) < len(Majors)`), zero superseded predecessors, approved only by the human Principal / Main Co-Lead (never unilaterally by the discovery loop). |
| **Major Breakthrough** (`major`) | Non-superseded landmark advance | Settles a famous named conjecture or curated-list problem (Erdos, Kourovka, Open Problem Garden, IQOQI, etc.), breaks a multi-year open barrier, or closes a substantial share of a famous remaining gap in primary research literature. |
| **Flagship** (`flagship`, *default for new releases*) | Strong standalone verified research paper | Settles a numbered conjecture or open question in a research paper, improves a published external bound, solves an open family, or makes material partial progress on a Major problem. **Materiality rule:** For famous constants and landmark problems (Ramsey, kissing, Hadwiger-Nelson, Grothendieck, etc.), *any* genuine improvement over the best external record qualifies. For narrower literature bounds, require `>= 5%` numerical improvement, `>= 10%` range extension, a better asymptotic exponent/leading constant, or a qualitatively new proof method. |
| **Standard** (`standard`) | Narrower specialist contribution | Special cases of larger open problems, finite-range extensions, minor corrections, or narrower bounds that do not clear Flagship materiality. |
| **Note** (`note`) | Catalogue-level or supporting record | OEIS/MathOverflow notes, formalizations or new proofs of already-known theorems, degenerate edge cases, or superseded historical records. |

### Two Crucial Adjustment Rules
1. **Observed Resolution Rule:** If a problem is explicitly listed as OPEN by its source, and your verification is the *first* to prove it already follows directly from existing published theorems (with full attribution to those theorems), place it **one tier below** what an original proof would earn (`Major -> Flagship`, `Flagship -> Standard`). Never hide the prior theorems, and never pretend a deduction from known results is an original new method.
2. **Honest Precedence by Verifiable Timestamps:**
   - `First known`: No earlier public solution found after thorough prior-art audit.
   - `Independent`: An earlier or concurrent external solution existed and was discovered afterward (link it transparently!).
   - `Superseded`: A strictly earlier and stronger public result covers yours (demote out of `Selected Highlights` and `Major Breakthroughs` immediately, enforced by `gates/catalog_hygiene.py`).

---

## 2. The Four-Stage Credibility Ladder

Do not blast raw drafts straight to top journals or spam arXiv. Move your strongest results deliberately up a four-stage ladder:

```mermaid
flowchart LR
    S1["1. Permanent Archive\nGitHub + Zenodo DOI\n(Monochrome PDF + Verifier)"] --> S2["2. Formal Registry\nPalomar Registry\n(Pure-Kernel Lean 4)"]
    S2 --> S3["3. Specialist Outreach\nPaced Plain-Text Email\n(PDF + STATEMENT_CHECK.md)"]
    S3 --> S4["4. Public Preprint & Journal\narXiv (<= 2/mo) +\n$0 Peer-Reviewed Journal"]
```

### Stage 1: Reproducible Archive & Zenodo DOI (`gates/publish_zenodo.py`)
- Run `python3 tools/preflight_release.py <paper_dir>` to enforce every local gate in one command (`manuscript_lint.py`, `zero_float_audit.py --replay`, `scan_lean_bans.py`, `visual_pdf_gate.py`).
- Mint an immutable Zenodo DOI (`--version 1.0`, or `--new-version-of <id>` for polished `v2.0` editions) bundling `paper.pdf`, `paper.tex`, exact verifier code, certificate data, and `SHA256SUMS` inside a reproducible tarball (`mtime=0`).
- **Why Zenodo first:** It creates an instant, citable, timestamped public record with zero gatekeeping, allowing specialists to inspect exact files before you ever touch arXiv or a journal.

### Stage 2: Formal Proof Registries (Palomar Registry)
- If your result is formalized end-to-end in pure-kernel Lean 4 (`0 sorry`, `0 native_decide`, standard axioms only), isolate it on a clean git branch (`Challenge.lean` stating the open problem concisely + `Solution.lean` proving it) and submit to a public formal registry such as the [Palomar Registry](https://palomar-registry.org/).
- Self-withdraw cleanly if editorial review notes a submission is too elementary; keep your registry profile high-signal.

### Stage 3: Paced Specialist Feedback (`templates/expert_outreach_email.md`)
- Email the authors of the conjecture/bound *after* your Zenodo DOI, clean monochrome PDF, and `< 60`-line `STATEMENT_CHECK.md` are live, and *before* submitting to a journal.
- Pace outreach strictly (`<= 6/day`, 2 hours apart, `>= 14`-day cooldown per author).
- Give authors at least 1-2 weeks to reply. If they already have an independent paper in flight, congratulate them and **hold journal submission** so you do not scoop them.

### Stage 4: arXiv & Zero-Fee Peer-Reviewed Journals (`templates/journal_cover_letter.md`)
- **arXiv Endorsement:** First-time authors in a category need an endorsement from an established arXiv author (institutional emails sometimes grant automatic endorsement). Endorsement only affirms category fit, not peer review. Pace submissions modestly (e.g., at most 2 carefully read crown jewels per month) and **read every single line of your own paper** before clicking submit.
- **Zero-Fee Reputable Journals:** You do **not** need an arXiv endorsement to submit to a peer-reviewed journal, and you should **never** pay predatory APCs. Target reputable `$0` Diamond Open Access venues (e.g., *Electronic Journal of Combinatorics*, *Electronic Journal of Probability*, *Electronic Communications in Probability*, *Combinatorial Theory*, *Algebraic Combinatorics*, *SIGMA*) or established `$0` subscription journals (*Discrete & Computational Geometry*, *Mathematics of Computation*, *Experimental Mathematics*, *SIADS*, *J. Phys. A*, *Physical Review A/Letters*, *IEEE Trans. Info. Theory*).
- **Human Responsibility:** Register an ORCID iD, never list an AI model as co-author, include a factual AI-assistance disclosure (`templates/ai_disclosure_statement.md`), and be prepared to personally understand and answer referee reports.

---

## 3. Pre-Submission Human Owner Checklist

Before sending a paper to arXiv or a journal, confirm every box personally:
- [ ] `python3 tools/preflight_release.py <paper_dir>` exits `0` (`0` lint errors, `0` em dashes, `0` Lean ban hits, zero-float dual replay passes).
- [ ] Rendered PNGs of Page 1, Page 2, and the final page visually checked for clean margins and zero Overfull `\hbox` overflows.
- [ ] Prior-art audit (`prompts/prior-art-auditor.md`) confirmed no newer arXiv/Zenodo/leaderboard result eclipses the claim.
- [ ] Authors of the target conjecture emailed cleanly and given time to respond (no active scoop conflict).
- [ ] `\thanks{...}` discloses AI assistance accurately; `\section*{Acknowledgments}` thanks ONLY people who directly helped.
- [ ] You have personally read the manuscript end-to-end and can explain the main theorem, mechanism, and verification scope in plain English.
