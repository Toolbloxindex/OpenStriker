<p align="center">
  <img alt="OpenStriker: autonomous multi-agent harness for verified STEM research" src="assets/cover_light.png" width="100%">
</p>

# OpenStriker

[![CI](https://github.com/Toolbloxindex/OpenStriker/actions/workflows/ci.yml/badge.svg)](https://github.com/Toolbloxindex/OpenStriker/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

OpenStriker runs AI agents on open research problems and refuses to trust them. `harness.py`, `supervisor.py`, and the blocking scripts in `gates/` automate bounded search loops, exact-arithmetic checks, Lean 4 verification, and release preflight; the bundled role prompts in `prompts/` organize cross-family Hostile Striker attacks and Cold-Start Blind Referee rebuilds around those gates.

It is plain Python 3.9+ with **zero third-party packages**. You bring the model through a small stdin/stdout adapter. The quickstart runs offline without an API key.

## Quickstart

```sh
git clone https://github.com/Toolbloxindex/OpenStriker.git
cd OpenStriker

# 1. Run a bounded two-round research loop with a scripted demo agent
python3 harness.py --question examples/question.txt --workspace ./demo-work \
  --rounds 2 --seconds 30 -- python3 "$PWD/examples/demo.py"

# 2. Run a deep and a short lane, each with an independent verifier
python3 supervisor.py examples/supervisor.json
python3 supervisor.py examples/short.json
python3 portfolio.py --deep examples/supervisor.json --short examples/short.json

# 3. Check a real exact certificate, then confirm six corrupted copies are rejected
python3 tools/preflight_release.py examples/worked_lp_dual_certificate
python3 examples/worked_lp_dual_certificate/run_mutations.py

# 4. Run the test suite
python3 -m unittest discover -s tests
```

CI runs these steps on Linux with Python 3.9 and 3.12. macOS should work, except that it does not enforce the replay memory cap. The Lean gate also needs [elan](https://github.com/leanprover/elan), and the PDF gate needs Poppler.

## How It Works

![Two-lead, cross-family verification architecture](assets/01_architecture.png)

1. **Two leads.** Strategy, publishing approval, and human contact stay separate from the discovery loop, so the agent that finds a result cannot promote it.
2. **Cross-family attack.** A **Hostile Striker** from another model family tries to break the proof and feeds the verifier corrupted certificates. A **Blind Referee** sees only `paper.tex` and writes its own checker.
3. **Blocking gates.** Computational claims need exact integer or rational replay with no floats. Lean claims need a kernel build with no `sorry`, no `native_decide`, and standard axioms only.
4. **Kill rules.** Stopping conditions are written down before the run starts. Failed attempts are logged, not published.

Each gate exists because something went wrong:

![Five failures and the gates they created](assets/07_crises_to_gates.png)

## Choose Your Path

| You want to | Start here |
|---|---|
| **Work on one open problem** | Read [Problem Selection](playbooks/06-problem-selection-and-scoping.md) and [Exact Certificates & Lean 4](playbooks/07-exact-certificates-and-lean4-craft.md). Then run `python3 tools/init_problem.py ./my-problem --title "..." --domain physics` and copy the pattern in the [worked LP example](examples/worked_lp_dual_certificate/README.md). |
| **Audit an AI-generated proof** | Give [`prior-art-auditor.md`](prompts/prior-art-auditor.md), [`hostile-striker.md`](prompts/hostile-striker.md), and [`blind-referee.md`](prompts/blind-referee.md) to a *different* model family. Freeze inputs with `tools/freeze_inputs.py`, then run `gates/zero_float_audit.py --replay` or `gates/lean4/check_lean_project.sh`. |
| **Release a result** | Read [From Proof to Publication](playbooks/08-from-proof-to-publication.md) and [Academic Etiquette](playbooks/04-academic-etiquette.md). Use the [`templates/`](templates/) for disclosures, outreach, and cover letters, and `gates/publish_zenodo.py` (dry run by default). |
| **Run unattended lanes** | Read [Architecture](playbooks/01-architecture.md), [Hostile Refereeing](playbooks/02-hostile-refereeing.md), and [Quota & Stability](playbooks/03-quota-and-stability.md), then follow [Running Your Own Lanes](#running-your-own-lanes). |

## What It Has Produced

The harness came out of an independent 29-day sprint (26 November to 24 December 2026) with one human principal directing several AI models. The outputs are public in [`solved-problems`](https://github.com/Toolbloxindex/solved-problems) and at [tomdco.com/research](https://www.tomdco.com/research).

| Measure | Value | Read it as |
|---|---|---|
| Unique problems attempted | `4,316` (`2,357` proof-stage) | Cut `22x` from `v2` (`3,107`) to `v5` (`142`), while cohort Major CVR rose from `0.0%` to `44.4%` (`45.8%` live). |
| Catalog entries | `857` | `578` are short Notes. `68` are rated Major Breakthroughs. **The lab assigns these tiers itself.** |
| Lean 4 | `742,487` lines, `0` `sorry`, `0` `native_decide` | Source scan of `1,098` files, reproducible with `gates/corpus_scanner.py`. Physical lines, including blanks and comments. |
| Formal verdicts | `106` passed, `9` withheld | Internal reviews by AI agents, not journal peer review. |
| Independent citing works | `53+` from `38` author groups | `7` arXiv and `41` Zenodo preprints, `3` software and `2` dataset deposits. **None is peer reviewed yet.** |
| Editorial and code reuse | `15+` MathWorld entries, `3` merged pull requests | Includes `google-deepmind/formal-conjectures#9281`. An editorial listing is not peer review. |
| Journals and arXiv | `5` submissions under review, `1` joint paper ([arXiv:2612.27195](https://arxiv.org/abs/2612.27195)) | No journal acceptance yet. |
| Zenodo reach | `702` works, `20,184` views, `34,344` downloads | Raw counters that include automated traffic. |

![Fewer problems, far more breakthroughs: attempts and conversion rate across lab versions](assets/03_attempts_and_cvr.png)

![How the lab architecture evolved in 29 days](assets/11_lab_architecture_evolution.png)

![53 independent works cite the archive; none is peer reviewed yet](assets/09_external_citations.png)

**Most results still await independent specialist review.** If you find an error, please open an issue.

Three findings from the [full data report](REPORT.md):

- **Where the problem came from mattered.** MathOverflow supplied `49.9%` of entries (`428/857`) and none of the `68` Majors. Open-problem literature supplied `66`, and arXiv preprints supplied `2`.
- **Half the Majors were outside mathematics.** Computer science, physics, and biology made up `13.5%` of entries and `50.0%` of Majors.
- **Hostile review caught real bugs.** One passing verifier for Erdos Problem #36 was missing a `* BASE` factor (`2^80`). The Striker found it, the certificate survived the fix, and the paper discloses it.

These are observations from one lab. Models, problem sources, and gates all changed together, so they do not isolate the effect of any single technique.

More detail: [data report](REPORT.md) · [29-day chronicle](docs/JOURNEY.md) · [citation audit](docs/CITATIONS_DEC_2026.md) · [raw metrics](data/december_2026_metrics.json)

## Running Your Own Lanes

### One workspace

1. Scaffold a problem with `tools/init_problem.py`, or write a `question.txt`.
2. Point `--` at an executable adapter. It reads the prompt on stdin and prints one JSON object on stdout:
   ```json
   {"status": "continue", "handoff": "Boundary cases passed. See checks.txt. Next test the interior recurrence."}
   ```
   Use `continue` for another round, `candidate` when ready for independent checking, and `blocked` when outside help is essential. Example adapters for Codex, Claude, and Gemini are in [`adapters/`](adapters/README.md).
3. Read `CURRENT.md` in the workspace for the live handoff. Rerun the same command to resume from the last checkpoint.

### Unattended lanes with systemd

The units expect the repository at `~/OpenStriker` and one config per lane at `~/.config/openstriker/<lane>.json`. Start from `examples/supervisor.json` and change every path to an **absolute** path. Set `agent` to your adapter, `verify` to your independent checker, and optionally `admit` to `adapters/quota_guard.py`.

```sh
mkdir -p ~/.config/openstriker ~/.config/systemd/user
cp examples/supervisor.json ~/.config/openstriker/deep.json    # then edit the paths
cp deploy/research@.* deploy/lab-alarms.* ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now research@deep.timer lab-alarms.timer
```

`lab-alarms` checks disk, memory, and failed lanes every 10 minutes. Add `--webhook` or `--notify-cmd` in `lab-alarms.service` to be notified.

### Trust boundary

- Adapters run **with your user permissions**. Configure sandboxing, network policy, and provider spending limits yourself.
- Keep verifiers and config files outside the agent's writable workspace.
- A passing gate shows that a check ran and succeeded. It does not show that the theorem statement matches the open problem, or that the result is new. Check both yourself before publishing.

## Repository Map

| Path | Contents |
|---|---|
| `harness.py`, `supervisor.py`, `portfolio.py`, `current.py` | Bounded round runner, unattended supervisor, lane status, and live handoff file |
| [`gates/`](gates/README.md) | Release gates: exact arithmetic, Lean 4, LaTeX, PDF, catalog, and Zenodo |
| [`tools/`](tools/README.md) | Scaffolding, preflight, blind A/B judging, input freezing, alarms, backup, and outreach pacing |
| [`adapters/`](adapters/README.md) | Model CLI wrappers and the quota guard |
| [`playbooks/`](playbooks/) | Eight field manuals, including [postmortems and kills](playbooks/05-postmortems-and-kills.md) |
| [`prompts/`](prompts/) | Seven role prompts, from problem scout to paper packager |
| `templates/`, `deploy/`, `examples/`, `tests/` | Document templates, systemd units, offline demos, and unit tests |

## Contributing and Citing

See [CONTRIBUTING.md](CONTRIBUTING.md). Corrections to results or metrics are as welcome as code. To cite the software, use [CITATION.cff](CITATION.cff) or GitHub's "Cite this repository" button. Released under the [MIT License](LICENSE).
