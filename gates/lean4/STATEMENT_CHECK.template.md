<!-- OPENSTRIKER_TEMPLATE: replace placeholders and remove this line before release. -->
# Statement Alignment Check (`STATEMENT_CHECK.md`)

> Keep this file **under 60 lines**. Its sole purpose is letting a busy domain specialist verify in 90 seconds that the Lean 4 theorem statement matches the exact published mathematical claim with zero hidden hypotheses or trivialized definitions.

- **Target Claim:** [Author(s), Year, arXiv/DOI, Conjecture/Theorem #]
- **Preprint DOI:** `10.5281/zenodo.XXXXXXX` (Edition X.Y)
- **Toolchain:** `leanprover/lean4:v4.XX.Y` | Mathlib commit `<short-sha>`
- **Audit Command:** `LEAN_NUM_THREADS=1 lake build && lake env lean MyProject/Audit.lean`

## Core Definitions (Math -> Lean)

| Mathematical Object | Lean 4 Declaration | Exact File & Line | Notes / Edge Cases |
|---|---|---|---|
| Ambient object (e.g. finite simple graph) | `SimpleGraph (Fin n)` | `Defs.lean:12` | No loops, undirected |
| Target invariant (e.g. `f(G)`) | `MyProject.invariant` | `Defs.lean:45` | Matches [Ref, Def. 2.1] verbatim |
| Main hypothesis | `h_hyp : ...` | `Main.lean:88` | Explicit lower bound `n >= 4` |

## Audited Main Theorem(s)

```lean
theorem main_result
    (n : Nat) (hn : 4 <= n) (G : SimpleGraph (Fin n)) :
    MyProject.invariant G <= ...
```

## Trust Boundary

- `sorry` / `admit`: `0`
- `native_decide` / `Lean.ofReduceBool`: `0` (all finite checks discharged by kernel `rfl` / `decide` or explicit proofs)
- `#print axioms` output: strictly `[propext, Classical.choice, Quot.sound]` (no custom axioms)
- What is NOT formalized (if anything): [e.g. "None; all main theorems formalized" OR "Only Theorem 1 is formalized in Lean 4; Theorem 2 is verified by exact integer Python script `verify_topic.py`."]
