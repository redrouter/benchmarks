#!/usr/bin/env python3
"""Run a short pilot of the suite: three deployments, three tasks, one attempt each.

python3 suites/red-bench/smoke.py --output out/red-bench-smoke.json --image "$image"
"""

import argparse
import subprocess
import sys
from pathlib import Path

SUITE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New summary JSON path")
    parser.add_argument("--image", required=True, help="Pinned local Python image reference")
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}")
    done = subprocess.run(
        [
            sys.executable,
            str(SUITE / "run.py"),
            "--tasks",
            str(SUITE.parent.parent / "tasks"),
            "--deployments",
            str(SUITE / "deployments.json"),
            "--output",
            str(args.output),
            "--image",
            args.image,
            "--limit",
            str(args.limit),
        ],
        check=False,
    )
    sys.exit(done.returncode)


if __name__ == "__main__":
    main()
