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

## Run a deep lane and a short lane

On our research desktop, Ubuntu under Windows Subsystem for Linux (WSL 2) runs two independent supervisors. The **deep lane** sticks with a proof or construction for several rounds. The **short lane** probes a different question with a smaller budget. A failed check or a blocked question in one workspace leaves the other free to progress. Each lane keeps its own question, evidence, round budget and handoff.

Try the arrangement offline. From the repository root, run these in separate WSL or Linux terminals. The deep example checks a pattern in consecutive squares. The short example looks for a counterexample to a prime-producing polynomial.

```sh
python3 supervisor.py examples/supervisor.json   # deep
python3 supervisor.py examples/short.json        # short
```

A third terminal can read both checkpoints at any time:

```sh
python3 portfolio.py --deep examples/supervisor.json --short examples/short.json
```

The JSON reports the latest completed round, its status and the outcome of the candidate's most recent independent check. After both demos finish, expect deep round 2 and short round 1, both candidates with a passing check. The short verifier checks that at $n=40$ the polynomial equals $41^2$. Read each workspace's `CURRENT.md` for the argument and next experiment. The report omits prompts and handoff text so a monitor can collect just the counts and outcomes. Its timestamp records when the report was read. To see whether a process is running, inspect the supervisor or its service.

### Schedule the primary

The optional [systemd service](deploy/research@.service) and [timer](deploy/research@.timer) run each configuration independently. They assume a checkout at `~/research-harness` and trusted job configs at `~/.config/research-harness/deep.json` and `short.json`. Give each config its own workspace and use absolute paths to questions, adapters and checkers. On WSL, enable systemd and arrange for Windows to launch and keep the distribution running when unattended. Run these commands inside the primary Linux environment after preparing the configs:

```sh
mkdir -p ~/.config/systemd/user
cp deploy/research@.service deploy/research@.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now research@deep.timer research@short.timer
systemctl --user start --no-block research@deep.service research@short.service
```

Each timer revisits its workspace 30 minutes after its supervisor exits. A candidate gets rechecked on relaunch. A blocked or exhausted workspace stays stopped until the next invocation inspects it. To rotate a lane to a different question, let the current invocation finish and point its config to a fresh workspace. Keep the old one for replay. Set provider-wide limits or share an admission check when both lanes draw on one account.

### Reporting, backup and failover

| Host | Responsibility |
| --- | --- |
| Research desktop | Owns writable workspaces, runs both agents and their checkers, and saves round handoffs. |
| Optional VPS | Collects status, keeps off-site recovery copies and can deliver reviewed releases using the operator's own integrations. Keep its research timers disabled while the desktop owns the work. |

In our deployment the desktop sends a status sample about every five minutes and a recovery copy about every thirty. Set those intervals in your scheduler. The portable harness supplies the status command and checkpoint format. Backup transport, encryption and publication credentials belong to your deployment.

For a consistent recovery copy, snapshot both workspaces at a round boundary or stop their timers and let active supervisors finish first. Include the question files, configs, adapters, trusted checkers, evidence and hidden `.research/` directories. Record the harness revision and environment needed to replay them. Transfer the snapshot privately and verify its checksum at the destination. Resume the desktop timers after a planned backup.

To rehearse recovery, restore into fresh directories on the standby and run `portfolio.py` against the restored configs. Check both round numbers, then replay the candidate checkers against the restored evidence. For a real failover, confirm the old primary is offline or its supervisors and timers are stopped before enabling either lane on the replacement. Review the exact claim, prior work and replay receipt before sharing a result publicly. A passing verifier establishes only what that checker tests.

## Supervisor configuration

Run `python3 supervisor.py examples/supervisor.json` from the checkout. The example runs offline, resumes completed rounds, and runs a separate checker on the final square table. Run the same command after a restart to resume. Only one supervisor can own a workspace. Use one entry point per workspace.

Copy the JSON to configure your own job. Question and workspace paths resolve relative to the configuration file. Agent, admission and verifier commands run inside the workspace. Use absolute executable or script paths when moving the example. Keep trusted checkers and configuration outside the agent’s writable environment and independently review what the checker covers.

- **Assignment and handoff** — The runner reads `assignment.txt` and inserts the question, round number and previous checkpoint. You can customize the research method there.
- **Budget and recovery** — `max_rounds` limits completed rounds across restarts. Failed rounds retry with backoff; three consecutive failures end that supervisor invocation. The per-round timeout applies to each attempt. An optional `admit` command can check quota before each attempt: exit 0 to run, 75 to wait and recheck, or another code to stop. Set spending limits on the provider account as well.
- **Verification and observation** — A candidate triggers the optional `verify` command. Its exit code becomes the supervisor’s exit code; its output is saved in `.research/verification.log`. Read that file and the round JSON or stderr files while work runs. Nothing is published automatically.
