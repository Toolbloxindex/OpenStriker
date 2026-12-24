# Templates: Transparent AI-Assistance Disclosures

Always state clearly what AI tools assisted with, what is mechanically verified vs. pending human review, and that the human author takes full responsibility.

## 1. Manuscript Page-1 Footnote (`\thanks{...}` in `amsart`)

### Variant A: Pure-Kernel Lean 4 Verified Paper
```latex
\thanks{AI mathematical reasoning tools assisted with proof exploration,
adversarial review, exposition, and Lean 4 formalization. The human author
directed the investigation, verified all references and theorem statements,
and takes full responsibility for the work. All main theorems are
machine-checked in pure-kernel Lean 4 (zero \texttt{sorry}, zero
\texttt{native\_decide}, standard axioms only); independent human specialist
peer review remains pending.}
```

### Variant B: Exact Zero-Float Certificate + Multi-Family Audited Paper
```latex
\thanks{AI mathematical reasoning tools assisted with proof exploration,
certificate generation, independent hostile auditing, and drafting. The human
author directed the investigation, audited the problem statements and prior
art, and takes full responsibility for the work. Every computational bound is
verified by an exact zero-float rational/integer replay script independently
re-implemented from the manuscript text; independent human specialist peer
review remains pending.}
```

---

## 2. Journal Submission Portal / Cover-Note Verbatim Statement

```text
AI-assisted research disclosure: Large language model reasoning tools were
used during proof search, adversarial error checking, verification-script
auditing, and manuscript editing. No AI system is listed as a co-author. The
human author takes full responsibility for the mathematical accuracy,
originality, prior-art attribution, and integrity of the manuscript. All
formal Lean 4 proofs and/or exact zero-float verification certificates are
openly archived for independent inspection at
https://doi.org/10.5281/zenodo.<RECORD_ID>.
```
