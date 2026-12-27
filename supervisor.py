"""Schedule one bounded research workspace from a trusted JSON configuration."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import subprocess
import sys
import time

from current import write_current

ROOT = Path(__file__).resolve().parent


def command(config, key):
    value = config[key]
    if not isinstance(value, list) or not value or not all(isinstance(x, str) and x for x in value):
        raise ValueError(f"{key} needs an array of command arguments")
    return value


def record_verification(state, number, status, exit_code=None):
    receipt = {"round": number, "status": status, "exit_code": exit_code,
               "at": datetime.now(timezone.utc).isoformat()}
    pending = state / "verification.tmp"
    pending.write_text(json.dumps(receipt) + "\n")
    pending.replace(state / "verification.json")


def supervise(config, base):
    missing = sorted({"question", "workspace", "agent", "max_rounds"} - set(config))
    if missing:
        raise ValueError(f"Configuration is missing: {', '.join(missing)}")
    workspace = (base / config["workspace"]).resolve()
    question = (base / config["question"]).resolve()
    state = workspace / ".research"
    state.mkdir(parents=True, exist_ok=True)
    limit = config["max_rounds"]
    seconds = config.get("seconds", 300)
    interval = config.get("interval_seconds", 60)
    if any(type(x) is not int or x < 1 for x in (limit, seconds, interval)):
        raise ValueError("Round, timeout and interval limits must be positive integers")
    agent = command(config, "agent")
    with (state / "supervisor.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError(f"Another supervisor already holds {state / 'supervisor.lock'}") from None
        failures = 0
        retry_feedback = ""
        while True:
            rounds = sorted(state.glob("round-*.json"))
            if rounds:
                report = json.loads(rounds[-1].read_text())
                number = int(rounds[-1].stem.split("-")[1])
                write_current(workspace, (state / "question.txt").read_text(), number, report)
                if report["status"] == "candidate" and "verify" in config:
                    # Recheck on restart: artifacts may have changed since the last run.
                    checker = command(config, "verify")
                    record_verification(state, number, "check_started")
                    try:
                        with (state / "verification.log").open("w") as log:
                            result = subprocess.run(checker, cwd=workspace,
                                                    stdout=log, stderr=subprocess.STDOUT, timeout=seconds)
                    except (OSError, subprocess.TimeoutExpired):
                        record_verification(state, number, "check_error")
                        raise
                    record_verification(state, number, "passed" if result.returncode == 0 else "failed",
                                        result.returncode)
                    print(f"Candidate verifier exit {result.returncode}. See verification.log.")
                    if result.returncode == 0 or len(rounds) >= limit:
                        return result.returncode
                    tail_lines = (state / "verification.log").read_text(encoding="utf-8", errors="replace").splitlines()[-10:]
                    # A NUL byte cannot be passed as a command argument.
                    retry_feedback = ("\n".join(tail_lines).replace("\0", "")[-600:]
                                      or f"Verifier exited with code {result.returncode}.")
                elif report["status"] != "continue":
                    return 0
            if len(rounds) >= limit:
                print("Workspace round limit reached.")
                return 0
            if "admit" in config:
                decision = subprocess.run(command(config, "admit"), cwd=workspace, timeout=30)
                if decision.returncode == 75:
                    time.sleep(interval)
                    continue
                if decision.returncode:
                    print(f"Admission guard exit {decision.returncode}. Not starting another round.", file=sys.stderr)
                    return 1
            harness_cmd = [sys.executable, str(ROOT / "harness.py"), "--question",
                           str(question), "--workspace", str(workspace), "--seconds", str(seconds)]
            if retry_feedback:
                # One argument with "=": feedback starting with "-" would be read as an option.
                harness_cmd.append(f"--retry-feedback={retry_feedback}")
                retry_feedback = ""
            harness_cmd.extend(["--", *agent])
            result = subprocess.run(harness_cmd, cwd=base)
            failures = failures + 1 if result.returncode else 0
            if failures >= 3:
                print("Three consecutive failed attempts. Inspect round stderr.", file=sys.stderr)
                return 1
            if result.returncode or len(rounds) + 1 < limit:
                time.sleep(min(3600, interval * 2 ** failures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="JSON lane configuration (see examples/supervisor.json)")
    path = parser.parse_args().config.resolve()
    try:
        sys.exit(supervise(json.loads(path.read_text()), path.parent))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"{path.name}: {exc}")
