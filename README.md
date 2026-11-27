# agentic-research-harness

A small, provider-neutral runner for multi-round research. Bring a question and an agent command. Each round gets the question and the last handoff, can inspect the workspace, and leaves a checkpoint for the next round. Python 3.9+ on Linux or macOS. No Python packages required.

## Try it offline

From the repository root, run:

```sh
python3 harness.py --question examples/question.txt --workspace ./demo-work \
  --rounds 2 --seconds 30 -- python3 "$PWD/examples/demo.py"
```

The demo needs no account or model. Round one saves ten squares. Round two checks their differences and reports a candidate. Read the evidence in `demo-work/squares.json` and the handoffs in `demo-work/.research/round-*.json`.

## Follow the research

Open `CURRENT.md` in the workspace for the question, latest completed round and research handoff. The runner refreshes it automatically after each checkpoint. Earlier handoffs remain in `.research/round-*.json`, and the next round receives just the latest handoff. A candidate still needs review. If the workspace already has a hand-written `CURRENT.md`, the generated view goes in `.research/CURRENT.md`.

## Run your own research

1. Write the exact question and any constraints in a text file. Give each question its own workspace.
2. Replace the demo command after `--` with your agent or adapter. It runs inside the workspace, reads a plain-text prompt from stdin, and writes **one JSON object** to stdout. Put diagnostics on stderr. For a CLI that streams events or prints banners, have the adapter extract the final response. Use absolute paths for scripts outside the workspace.
3. Set a round count and a per-round timeout in seconds. Rerun the same command to continue from the last completed checkpoint. A concurrent run on the same workspace is rejected. After an adapter error or timeout, inspect the round’s stderr file and any partial artifacts before retrying.

Example adapter output:

```json
{"status":"continue","handoff":"Boundary cases passed. See checks.txt. Next test the recurrence at the first interior index."}
```

Use `continue` for another experiment, `candidate` for a result ready to check, and `blocked` when outside help is essential. The last two stop the run, including on relaunch. To explore a follow-up, start a new workspace and copy in the evidence you need.

The runner trusts your adapter and runs it with your operating-system permissions. Configure its sandbox, network access and spending limits separately. For a claimed proof, independently replay the evidence and check the original statement and prior work before publication. This runner does not certify or publish results.

Released under the [MIT License](LICENSE).

## Unattended operation

Run `python3 supervisor.py examples/supervisor.json` from the checkout. The example runs offline, resumes completed rounds, and runs a separate checker on the final square table. Run the same command after a restart to resume. Only one supervisor can own a workspace. Use one entry point per workspace.

Copy the JSON to configure your own job. Question and workspace paths resolve relative to the configuration file. Agent, admission and verifier commands run inside the workspace. Use absolute executable or script paths when moving the example. Keep trusted checkers and configuration outside the agent’s writable environment and independently review what the checker covers.

- **Assignment and handoff** — The runner reads `assignment.txt` and inserts the question, round number and previous checkpoint. You can customize the research method there.
- **Budget and recovery** — `max_rounds` limits completed rounds across restarts. Failed rounds retry with backoff; three consecutive failures end that supervisor invocation. The per-round timeout applies to each attempt. An optional `admit` command can check quota before each attempt: exit 0 to run, 75 to wait and recheck, or another code to stop. Set spending limits on the provider account as well.
- **Verification and observation** — A candidate triggers the optional `verify` command. Its exit code becomes the supervisor’s exit code; its output is saved in `.research/verification.log`. Read that file and the round JSON or stderr files while work runs. Nothing is published automatically.
