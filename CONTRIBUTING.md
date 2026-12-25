# Contributing

Useful contributions, roughly in order of value:

1. **Errors in published results or metrics.** Open an issue naming the claim, the file or DOI, and what you found. A counterexample or an earlier reference is enough.
2. **Gate bypasses.** An input that a gate accepts and should reject. Include the smallest file that shows it.
3. **Fixes, adapters, and documentation.**

## Ground rules

- **Standard library only.** The Python code must run on 3.9+ with no third-party packages.
- **Every gate change needs a test that fails without it.** For a bypass, add the bad input as a negative control.
- **Gates fail closed.** Missing, empty, or unreadable input is an error, never a pass.
- **Destructive or public actions need an explicit `--execute`.** The default is a dry run.
- **No em dashes (U+2014)** in code or prose. CI checks this.
- **Metrics have one source.** `data/december_2026_metrics.json` is authoritative. Update it first, then the text that quotes it. Tests compare the two.
- **Say what was AI-assisted** and what you checked yourself.

## Before opening a pull request

```sh
python3 -m unittest discover -s tests
python3 tools/preflight_release.py examples/worked_lp_dual_certificate
```

Never commit credentials, private correspondence, or personal contact details.
