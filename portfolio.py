"""Print a portable status report from the deep and short supervisors' checkpoints."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys


def lane_status(config_path):
    config = json.loads(config_path.read_text())
    workspace = (config_path.parent / config["workspace"]).resolve()
    state = workspace / ".research"
    rounds = sorted(state.glob("round-*.json"))
    if not rounds:
        return workspace, {"round": 0, "status": "awaiting_first_checkpoint"}
    latest = rounds[-1]
    number = int(latest.stem.split("-")[1])
    status = json.loads(latest.read_text())["status"]
    result = {"round": number, "status": status}
    if status == "candidate":
        result["verification"] = "awaiting_check" if "verify" in config else "unconfigured"
        receipt = state / "verification.json"
        if receipt.is_file():
            check = json.loads(receipt.read_text())
            if check["round"] == number:
                result["verification"] = check["status"]
    return workspace, result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deep", required=True, type=Path, help="Deep supervisor configuration")
    parser.add_argument("--short", required=True, type=Path, help="Short supervisor configuration")
    args = parser.parse_args()
    try:
        deep_workspace, deep = lane_status(args.deep.resolve())
        short_workspace, short = lane_status(args.short.resolve())
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(f"Could not read lane state: {exc!r}")
    if deep_workspace == short_workspace:
        parser.error("Deep and short need separate workspaces")
    print(json.dumps({"sampled_at": datetime.now(timezone.utc).isoformat(),
                      "deep": deep, "short": short}, indent=2))
