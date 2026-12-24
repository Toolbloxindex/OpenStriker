# Template: Low-Friction Specialist Outreach Email

Distilled from our December 2026 outreach campaign (`64` paced emails -> `25`-minute fastest confirmation, explicit publish green lights, live arXiv citations, and two active human co-authorships).

## Rules Before Sending
1. **Plain text (`text/plain`), zero em dashes (`U+2014`), zero hype adjectives.**
2. **Open with THEIR work and THEIR open question** (never open with "I built an AI lab").
3. **Never ask for a phone call or coffee meeting** in a cold first email.
4. **Attach the exact MD5-matched PDF** from your live Zenodo record, and verify every link returns `HTTP 200` before sending.
5. **Pace strictly:** at most `6` emails/day, spaced `2` hours apart, with a `>= 14`-day cooldown per author.

---

```text
Subject: Note on <Conjecture / Open Problem X> in your <Year> paper

Dear Professor <Surname>,

My name is <Your Name>, and I am a <role/affiliation>. I am writing because
your paper "<Exact Paper Title>" (<arXiv ID or journal reference>) poses
<Conjecture / Open Problem X> in Section <N>, and I believe the attached
AI-assisted note may be of interest.

Computer-assisted claim: <One exact, modest sentence stating the theorem,
counterexample, or bound and its exact scope, tied directly to their
theorem/table/section number.>

Method and credit: <2-3 plain-English sentences explaining the key
mechanism and explicitly crediting the prior work it builds on, noting
that all prior authors are credited in the manuscript.>

Verification status: <State precisely what is mechanically checked, e.g.
"The main theorem is formalized end-to-end in pure-kernel Lean 4 (zero
sorry, zero native_decide; 45-line statement mapping in STATEMENT_CHECK.md)"
OR "Every bound is verified by a standalone zero-float rational Python
certificate independently re-implemented from the paper text". Explicitly
add: "No human specialist has peer-reviewed the proof yet.">

The note is attached (<N> pages). The permanent Zenodo record with the
complete verification code, data, and SHA-256 checksums is here:
https://doi.org/10.5281/zenodo.<RECORD_ID>
[Optional for Lean 4:] A short (< 60-line) statement-to-Lean alignment card
is here: <Direct GitHub URL to STATEMENT_CHECK.md>

There is no obligation to reply, and I completely understand if you are
busy. If you happen to spot a gap, a convention mismatch, or prior work
that already settles this case, I would be very grateful to hear. If you
already have an independent proof in progress, please let me know so I can
simply leave this archived with attribution and avoid interfering with your
work.

With many thanks,
<Your Name>
<Optional personal/lab URL>
```
