/-!
Pure-kernel Lean 4 axiom audit template.

Replace `MyProject.Main` and the target theorem names below with your own
declarations, then verify with:

  bash gates/lean4/check_lean_project.sh <project_dir> MyProject/Audit.lean

PASS CRITERIA:
  Every audited theorem must depend ONLY on standard Lean axioms:
    [propext, Classical.choice, Quot.sound]
  (or a subset thereof, or no axioms at all).
  Zero `sorryAx`, zero `Lean.ofReduceBool` (`native_decide`), zero custom axioms.
-/

-- import MyProject.Main

-- #print axioms MyProject.main_theorem
-- #print axioms MyProject.corollary_one

-- Minimal self-check proving this template compiles standalone:
theorem template_smoke_check (n : Nat) : n + 0 = n := Nat.add_zero n
#print axioms template_smoke_check
