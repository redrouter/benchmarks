#!/usr/bin/env python3
"""Merge per-deployment raw run files into one scored run file.

Each raw file is what `run.py` writes for a single deployment. Cells are keyed by
deployment and task; a duplicate is resolved in favour of the first attempt that
actually reached the model, and every resolution is reported.

    python3 suites/red-bench/merge.py --raw out/red-bench/raw --deployments \\
        suites/red-bench/roster-single-gateway.json --tasks tasks --output out/red-bench/run.json
"""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

NEVER_RAN = ("unavailable", "malformed")


def load(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError) as error:
        raise SystemExit(f"{path}: {error}") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--deployments", type=Path, required=True)
    parser.add_argument("--tasks", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    deployments = load(args.deployments)
    deployments = deployments["deployments"] if isinstance(deployments, dict) else deployments
    tasks = []
    for task in sorted(args.tasks.iterdir()):
        if (task / "task.json").is_file():
            meta = load(task / "task.json")
            tasks.append(
                {"id": meta["id"], "track": meta["track"], "difficulty": meta["difficulty"]}
            )

    roster = {row["id"] for row in deployments}
    events, dropped = [], []
    for path in sorted(args.raw.glob("*.json")):
        if path.name == args.output.name:
            continue
        payload = load(path)
        for row in payload.get("attempts", []):
            events.append(row)

    kept, seen = [], {}
    for row in events:
        key = (row.get("deployment"), row.get("task"))
        if key[0] not in roster or not key[1]:
            dropped.append((key, "off-roster"))
            continue
        if key in seen:
            earlier = kept[seen[key]]
            if earlier["outcome"] in NEVER_RAN and row["outcome"] not in NEVER_RAN:
                kept[seen[key]] = row
                dropped.append((key, f"replaced {earlier['outcome']}"))
            else:
                dropped.append((key, f"duplicate {row['outcome']}"))
            continue
        seen[key] = len(kept)
        kept.append(row)

    missing = [
        {"deployment": d, "task": t["id"]}
        for d in sorted(roster)
        for t in tasks
        if (d, t["id"]) not in seen
    ]
    run = {
        "ran_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "deployments": [
            {
                k: row[k]
                for k in ("id", "name", "gateway", "model", "host", "route", "role")
                if k in row
            }
            for row in deployments
        ],
        "tasks": tasks,
        "attempts": sorted(kept, key=lambda row: (row["deployment"], row["task"])),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(run, indent=2) + "\n")

    total = len(roster) * len(tasks)
    print(f"cells {len(kept)}/{total}")
    print(f"deployments {len({row['deployment'] for row in kept})}/{len(roster)}")
    print(f"empty cells {len(missing)}")
    for key, why in dropped:
        print(f"dropped {key[0]} {key[1]}: {why}")
    for cell in missing:
        print(f"missing {cell['deployment']} {cell['task']}")
    return 0 if len(kept) == total else 1


if __name__ == "__main__":
    sys.exit(main())
