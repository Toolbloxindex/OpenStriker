"""Run bounded research rounds through an external command. Python 3.9+, POSIX."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile


def run_round(command, workspace, prompt, seconds, errors):
    with tempfile.TemporaryFile() as output, errors.open("ab") as log:
        child = subprocess.Popen(command, cwd=workspace, stdin=subprocess.PIPE,
                                 stdout=output, stderr=log, start_new_session=True)
        try:
            child.communicate(prompt.encode(), timeout=seconds)
        finally:
            if child.poll() is None:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                child.wait()
        if child.returncode:
            raise ValueError(f"Agent exited {child.returncode}. See {errors}")
        output.seek(0)
        raw = output.read(32769)
    if len(raw) > 32768:
        raise ValueError("Agent response exceeded 32 KiB")
    report = json.loads(raw)
    if not isinstance(report, dict) or report.get("status") not in ("continue", "candidate", "blocked"):
        raise ValueError("Expected status continue, candidate or blocked")
    note = report.get("handoff")
    if not isinstance(note, str) or not 0 < len(note.strip()) <= 4000:
        raise ValueError("Expected a nonempty handoff of at most 4000 characters")
    return {"status": report["status"], "handoff": note.strip()}


def run(args):
    workspace = args.workspace.resolve()
    question = args.question.read_text().strip()
    if not question or args.rounds < 1 or args.seconds < 1 or not args.agent:
        raise ValueError("Supply a question, positive limits and an agent command")
    store = workspace / ".research"
    store.mkdir(parents=True, exist_ok=True)
    with (store / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        target = store / "question.txt"
        if target.exists() and target.read_text() != question:
            raise ValueError("Use a separate workspace for a different question")
        if not target.exists():
            target.write_text(question)
        history = sorted(store.glob("round-*.json"))
        previous = json.loads(history[-1].read_text()) if history else {}
        sequence = int(history[-1].stem.split("-")[1]) if history else 0
        if previous.get("status") in ("candidate", "blocked"):
            print(previous["status"], previous["handoff"])
            return
        for number in range(sequence + 1, sequence + args.rounds + 1):
            prompt = f"""Research question: {question}
Round {number}. Previous handoff: {previous.get('handoff', 'First round.')}
Check prior solutions before pursuing a new route. Cite what you actually checked.
Inspect existing artifacts before repeating work, including after a failed round.
Run one decisive proof or falsification experiment. Preserve evidence in this workspace.
Distinguish computations, intermediate lemmas and complete proofs. Record limitations.
Return only one JSON object with status (continue, candidate, blocked) and handoff
(up to 4000 characters: outcome, evidence paths, failed routes, next decisive test).
Candidate means ready for independent checking. Blocked means outside help is essential."""
            previous = run_round(args.agent, workspace, prompt, args.seconds,
                                 store / f"round-{number:08d}.stderr")
            pending = store / "pending.tmp"
            pending.write_text(json.dumps(previous, ensure_ascii=False) + "\n")
            pending.replace(store / f"round-{number:08d}.json")
            print(f"Round {number}: {previous['status']} — {previous['handoff']}", flush=True)
            if previous["status"] != "continue":
                break


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--question", type=Path, required=True)
    cli.add_argument("--workspace", type=Path, required=True)
    cli.add_argument("--rounds", type=int, default=1)
    cli.add_argument("--seconds", type=int, default=300)
    cli.add_argument("agent", nargs=argparse.REMAINDER)
    args = cli.parse_args()
    if args.agent[:1] == ["--"]:
        args.agent = args.agent[1:]
    try:
        run(args)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        sys.exit(str(exc))
