# 04. Academic Etiquette, Transparency, and Outreach Hygiene

Publishing AI-assisted research at scale creates real friction with the human mathematical community if handled carelessly. Almost all negative reactions in academia come not from the math itself, but from **opacity, inbox spam, overstated claims, or ignoring established social norms**. These are the exact rules we converged on through direct feedback from working mathematicians.

## 1. Radical Transparency on Page 1

Every preprint, repository README, Zenodo record, and email must clearly disclose:
- That AI mathematical reasoning tools assisted with proof exploration, auditing, exposition, or formalization.
- Exactly what is **mechanically verified** (Lean 4 pure kernel, exact zero-float script) versus what is **not** (e.g., independent human specialist peer review remains pending).
- That the human author takes full responsibility for the published work.

Never hide AI involvement, and never leak internal marketing/model-name hype inside the mathematical prose (keep the disclosure factual in `\thanks{...}` on page 1).

## 2. The Acknowledgments Convention ("Jeff Steif Rule")

Early in our work, an agent thanked the authors of a cited paper in `\section*{Acknowledgments}` *"for posing Conjecture 1.4."* A senior mathematician kindly corrected us: in mathematics, **Acknowledgments are strictly for people who directly helped you** (discussions, comments, refereeing, funding). Thanking uninvolved authors in Acknowledgments implies they endorsed or participated in your paper.

- **Rule:** Credit prior authors accurately in the Introduction and Bibliography ONLY. Reserve `\section*{Acknowledgments}` exclusively for direct personal assistance.
- **Enforcement:** `gates/manuscript_lint.py` automatically blocks any `\section*{Acknowledgments}` that thanks uninvolved authors for posing, formulating, or introducing a cited result.

## 3. Respect Active Author Work (Hold Submission When Appropriate)

If you contact the authors of a recent conjecture and learn they already have an independent proof in preparation or about to hit arXiv:
- Congratulate them warmly, leave your preprint and Lean 4 formalization archived quietly on Zenodo/GitHub with exact timestamps, and **hold off on separate journal submission** so you do not scoop or disrupt their paper or a PhD student's thesis.
- Once their arXiv paper is live, add a reciprocal citation and link on your GitHub, website, and Zenodo metadata. Several of our warmest specialist exchanges and live arXiv citations came directly from following this norm.

## 4. Paced, Low-Friction Specialist Outreach

If you share a verified preprint with domain authors whose conjecture or bound you directly built upon:
- **Zero bursts:** Space outreach strictly (e.g., at most 6 emails/day, 2 hours apart) and enforce a `>= 14`-day cooldown before emailing the same author on a second paper.
- **Plain text, concise, zero pressure:** Send clean `text/plain` email, minimal math notation, zero em dashes, zero hype, NEVER suggest a phone call or coffee meeting in a cold first email, and explicitly state there is zero obligation to reply.
- **Attach byte-matched PDFs & `< 60`-line `STATEMENT_CHECK.md`:** Verify your attached PDF matches the live Zenodo DOI byte-for-byte (MD5), confirm every URL returns `HTTP 200`, and for Lean 4 papers link directly to a `< 60`-line `STATEMENT_CHECK.md` so an expert can audit the theorem statement in 90 seconds without reading 10,000 lines of Lean.
- **Accept polite declines gracefully:** Some mathematicians are overwhelmed by AI emails or prefer not to engage with AI-generated proofs. Respect "no" or "too busy" immediately with zero follow-up clutter.

## 5. Consistent House Typography & Machine-Readable Catalogs (AEO)

- **One uniform academic look:** Readers immediately judge rigor by visual consistency. Lock every v1.0 and v2.0 preprint to a single clean monochrome `amsart` template (`gates/HOUSE_STYLE.tex`) and visually inspect rendered PNGs of Page 1, Page 2, and the last page before uploading.
- **Publish machine-readable indexes:** Alongside human web pages, auto-generate static `/llms.txt`, `/research-catalog.json`, and `/sitemap.xml` directly from your single source-of-truth catalog so both humans and future research agents can inspect every claim, DOI, verification tier, and Lean repository cleanly.
