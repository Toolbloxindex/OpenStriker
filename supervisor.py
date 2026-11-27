"""Schedule one bounded research workspace from a trusted JSON configuration."""
import argparse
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


def supervise(config, base):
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
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        failures = 0
        while True:
            rounds = sorted(state.glob("round-*.json"))
            if rounds:
                report = json.loads(rounds[-1].read_text())
                number = int(rounds[-1].stem.split("-")[1])
                write_current(workspace, (state / "question.txt").read_text(), number, report)
                if report["status"] == "candidate" and "verify" in config:
                    # Recheck on restart: artifacts may have changed since the last run.
                    with (state / "verification.log").open("w") as log:
                        result = subprocess.run(command(config, "verify"), cwd=workspace,
                                                stdout=log, stderr=subprocess.STDOUT, timeout=seconds)
                    print(f"Candidate verifier exit {result.returncode}. See verification.log.")
                    return result.returncode
                if report["status"] != "continue":
                    return 0
            if len(rounds) >= limit:
                print("Workspace round limit reached.")
                return 0
            if "admit" in config:
                decision = subprocess.run(command(config, "admit"), cwd=workspace, timeout=30)
                if decision.returncode == 75:
                    time.sleep(interval)
                    continue
                decision.check_returncode()
            result = subprocess.run([sys.executable, str(ROOT / "harness.py"), "--question",
                                     str(question), "--workspace", str(workspace), "--seconds",
                                     str(seconds), "--", *agent], cwd=base)
            failures = failures + 1 if result.returncode else 0
            if failures >= 3:
                print("Three consecutive failed attempts. Inspect round stderr.", file=sys.stderr)
                return 1
            if result.returncode or len(rounds) + 1 < limit:
                time.sleep(min(3600, interval * 2 ** failures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    path = parser.parse_args().config.resolve()
    sys.exit(supervise(json.loads(path.read_text()), path.parent))
