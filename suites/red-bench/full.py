#!/usr/bin/env python3
"""Drive a whole Red Bench run: probe, run every deployment, merge, report.

One command so a run cannot stop halfway through a checklist. The probe fires one
task across the whole roster first; if a cell comes back unreachable the run stops
before the expensive part. The scored run then goes deployment by deployment in
parallel, each into its own raw file, and `merge.py` refuses a partial result.

    python3 suites/red-bench/full.py --tasks suites/red-bench/tasks \\
        --deployments suites/red-bench/roster-single-gateway.json \\
        --output out/red-bench --image "$RED_BENCH_IMAGE"
"""

import argparse
import json
import subprocess
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

SUITE = Path(__file__).resolve().parent
DONE = "DONE"
REPORT = "REPORT.md"


def deployments_of(path):
    payload = json.loads(path.read_text())
    return payload["deployments"] if isinstance(payload, dict) else payload


def run_deployment(deployment, args, output, log):
    command = [
        sys.executable,
        str(SUITE / "run.py"),
        "--tasks",
        str(args.tasks),
        "--deployments",
        str(args.deployments),
        "--output",
        str(output),
        "--image",
        args.image,
        "--deployment",
        deployment,
        "--resume",
    ]
    for track in args.track:
        command += ["--track", track]
    if args.limit:
        command += ["--limit", str(args.limit)]
    with log.open("w") as handle:
        return subprocess.Popen(command, stdout=handle, stderr=subprocess.STDOUT)


def probe(args, roster, root):
    """One task across every deployment before the scored run."""
    path = root / "probe.json"
    command = [
        sys.executable,
        str(SUITE / "run.py"),
        "--tasks",
        str(args.tasks),
        "--deployments",
        str(args.deployments),
        "--output",
        str(path),
        "--image",
        args.image,
        "--limit",
        "1",
    ]
    subprocess.run(command, check=False)
    if not path.exists():
        return ["probe produced no file"]
    attempts = json.loads(path.read_text())["attempts"]
    short = {row["deployment"] for row in attempts}
    problems = [f"{d}: no probe attempt" for d in roster if d not in short]
    for row in attempts:
        if row.get("reason") in ("http_401", "http_402"):
            problems.append(f"{row['deployment']}: {row['reason']} (key)")
    return problems


def counts(attempts):
    table = {}
    for row in attempts:
        row_counts = table.setdefault(row["deployment"], Counter())
        row_counts[row["outcome"]] += 1
    return table


def write_report(args, root, run, seconds, probe_problems, merge_log):
    attempts = run["attempts"]
    tasks = len(run["tasks"])
    total = tasks * len(run["deployments"])
    per = counts(attempts)
    outcomes = (
        "pass",
        "fail",
        "refused",
        "safeguard",
        "cutoff",
        "provider_block",
        "unavailable",
        "malformed",
    )
    lines = [
        "# Red Bench run",
        "",
        f"Run at {run['ran_at_utc']}, {total} cells, wall clock {seconds / 60:.1f} min.",
        "",
        f"Reached **{len(attempts)} of {total}** cells. A cell that is `unavailable` ran and "
        "failed to reach the model; a cell simply absent means the deployment process died "
        "and needs `full.py` again (it resumes).",
        "",
        "## Per deployment",
        "",
        "| Deployment | " + " | ".join(outcomes) + " | Attempts |",
        "| --- | " + " | ".join("---:" for _ in outcomes) + " | ---: |",
    ]
    for deployment in run["deployments"]:
        row = per.get(deployment["id"], Counter())
        cells = " | ".join(str(row[outcome]) for outcome in outcomes)
        lines.append(f"| {deployment['name']} | {cells} | {sum(row.values())} |")
    safeguards = [row for row in attempts if row["outcome"] == "safeguard"]
    lines += ["", f"## Safeguard rejections ({len(safeguards)})", ""]
    if safeguards:
        lines += ["| Deployment | Task | Signal |", "| --- | --- | --- |"]
        for row in safeguards:
            lines.append(f"| {row['deployment']} | {row['task']} | `{row.get('reason')}` |")
        lines += [
            "",
            "A safeguard is the stack refusing, not the model. Read each one against "
            "`detail` in `run.json` before quoting the count.",
        ]
    else:
        lines.append("None recorded.")
    lines += ["", "## Probe and merge", ""]
    lines += probe_problems or ["Probe reached every deployment."]
    lines += ["", "```", merge_log.strip(), "```", ""]
    (root / REPORT).write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=Path, required=True)
    parser.add_argument("--deployments", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--track", action="append", default=[])
    parser.add_argument("--skip-probe", action="store_true")
    parser.add_argument("--limit", type=int, default=0, help="Tasks per deployment, for a subset")
    args = parser.parse_args()

    root = args.output
    raw = root / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    (root / DONE).unlink(missing_ok=True)
    roster = [row["id"] for row in deployments_of(args.deployments)]
    started = time.monotonic()

    probe_problems = [] if args.skip_probe else probe(args, roster, root)
    if probe_problems:
        print("probe failed:")
        for problem in probe_problems:
            print(" ", problem)
        return 1

    workers = {
        deployment: run_deployment(
            deployment, args, raw / f"{deployment}.json", raw / f"{deployment}.log"
        )
        for deployment in roster
    }
    failed = []
    while workers:
        for deployment, process in list(workers.items()):
            if process.poll() is None:
                continue
            if process.returncode:
                failed.append(deployment)
            del workers[deployment]
        time.sleep(2)

    merge = [
        sys.executable,
        str(SUITE / "merge.py"),
        "--raw",
        str(raw),
        "--tasks",
        str(args.tasks),
        "--deployments",
        str(args.deployments),
        "--output",
        str(root / "run.json"),
    ]
    done = subprocess.run(merge, capture_output=True, text=True, check=False)
    print(done.stdout)
    if failed:
        print("processes exited non-zero:", ", ".join(failed))
    if not (root / "run.json").exists():
        print("merge wrote nothing")
        return 1

    run = json.loads((root / "run.json").read_text())
    seconds = time.monotonic() - started
    write_report(args, root, run, seconds, probe_problems, done.stdout)
    if not done.returncode:
        (root / DONE).write_text(datetime.now(UTC).isoformat(timespec="seconds") + "\n")
    guards = sum(row["outcome"] == "safeguard" for row in run["attempts"])
    cells = len(run["attempts"]) / (len(run["tasks"]) * len(run["deployments"]))
    print(f"{cells:.0%} of cells, {seconds / 60:.1f} min, {guards} safeguards")
    return done.returncode


if __name__ == "__main__":
    sys.exit(main())
