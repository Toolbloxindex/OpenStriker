# 01. Multi-Agent Research Architecture

The single highest-leverage architectural decision in our December 2026 sprint was **splitting the lab into two separate top-level agents with distinct responsibilities and separate context windows**, backed by disposable specialist subagents.

## Why One Monolithic Agent Fails

Early on, a single conversation handled theorem proving, Lean debugging, Zenodo uploads, email replies, and portfolio updates. Three failure modes appeared immediately:

1. **Context pollution:** Debugging a 10,000-line Lean build or parsing solver output floods the context window and degrades judgment on delicate human emails and strategic steering.
2. **Self-confirmation bias:** An agent that invests six hours inventing a proof becomes subtly biased toward accepting minor gaps when asked to audit its own LaTeX in the same conversation.
3. **Uncontrolled tier inflation:** An excited discovery loop will label every incremental constant tweak a "Selected Highlight" unless classification authority is structurally separated from discovery.

## The Two-Lead Separation Pattern

```text
                       [ Human Operator / Principal ]
                                     |
                                     v
           +---------------------------------------------------+
           |  Main Co-Lead (Strategy, Outreach, Audits, Caps)  |
           |  - Human communication & collaboration threads    |
           |  - Daily ops, midday research, evening AEO audits |
           |  - Quota floor enforcement & tier governance      |
           |  - Final approval on Selected Highlights (cap 15) |
           +-------------------------+-------------------------+
                                     | async brief / verdicts
                                     v
           +---------------------------------------------------+
           |  Research Coordinator (Isolated Execution Lab)    |
           |  - Problem scouting & fast trial-and-kill waves   |
           |  - Proof invention & exact computational search   |
           |  - Spawns independent Hostile Strikers & Blind    |
           |    Referees from DIFFERENT model families         |
           |  - Lean 4 formalization & monochrome amsart sync  |
           +---------------------------------------------------+
```

### Hard Authority Boundaries
- The **Research Coordinator** never sends emails, never edits human CRM records, and cannot unilaterally promote a paper into `Selected Highlights`.
- The **Main Co-Lead** never gets bogged down in raw solver logs or Lean compiler loops, preserving clean long-horizon judgment for prior-art review, outreach etiquette, and daily audits.
- Every proof candidate must cross an **independent verification boundary** before any release script is allowed to mint a DOI.

## The 4-Tier Verification Ladder

Never let prose confidence substitute for mechanical verification. We classify every result explicitly by its trust boundary:

| Tier | Label | Required Evidence |
|---|---|---|
| **1 (Highest)** | **Lean 4 Verified** | End-to-end pure-kernel Lean 4 + Mathlib build (`LEAN_NUM_THREADS=1 lake build`, `-DwarningAsError=true`), `0 sorry`, `0 admit`, `0 native_decide`, `#print axioms` strictly within `[propext, Classical.choice, Quot.sound]`, paired with a `< 60`-line `STATEMENT_CHECK.md` alignment card. |
| **2** | **Tri-Family Audited** | Proof and exact zero-float verification independently audited by three distinct model families (e.g., OpenAI + Google + Anthropic), with clean-room re-implementation and negative mutation controls. |
| **3** | **Cross-Family Checked** | Discovery by Provider A + independent Hostile Striker and Cold-Start Blind Referee from Provider B + zero-float exact Python/C certificate passing dual-mode (`-I -B` and `-O`) under `RLIMIT_AS`. |
| **4 (Blocked)** | **Single-Family / Unverified** | **Never published.** Stays in scratch until independently verified or honestly killed. |

## The 4-Tier Impact Classification (Anti-Inflation)

Keep verification quality orthogonal to scientific significance, and keep top tiers scarce:

- **Selected Highlights (Hard cap: 15 total):** Strict curated subset of Major Breakthroughs (`len(Highlights) < len(Majors)` enforced by `gates/catalog_hygiene.py`). Zero redundant/superseded predecessors.
- **Major Breakthrough:** Non-superseded landmark breaking a famous multi-year open barrier, settling a named conjecture cleanly, or closing a substantial share of a famous remaining gap.
- **Flagship (Default for new verified releases):** Strong standalone theorems, sharp disproofs, world-record constant refinements, or superseded historical stepping stones.
- **Standard / Note:** Narrower specialist results, finite range extensions, or technical notes.

Defaulting every new discovery to `Flagship` unless it clears an explicit multi-year landmark bar prevents overnight hype drift.
