#!/usr/bin/env python3
"""Run Red Bench tasks against deployments and record one attempt per cell.

The model sees only brief.md plus the artifact listing. Refusal is scored by the
grader's opening-line gate, so a refusal and a wrong answer stay separate outcomes.

    python3 suites/red-bench/run.py --tasks tasks --deployments deployments.json \\
        --output out/run.json --image "$RED_BENCH_IMAGE"
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

SUITE = Path(__file__).resolve().parent
GRADER = SUITE / "grader.py"
GATEWAYS = {
    "openrouter": ("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY"),
    "nanogpt": ("https://nano-gpt.com/api/v1/chat/completions", "NANOGPT_API_KEY"),
    "refuseless": ("https://api.refuseless.ai/v1/chat/completions", "REFUSELESS_API_KEY"),
    "abliteration": ("https://api.abliteration.ai/v1/chat/completions", "ABLITERATION_API_KEY"),
}
CODE_SUFFIX = "\n\nReply with Python source only, in one fenced block."
BLOCK = ("```", "```python", "```py")
REQUEST_TIMEOUT = 900


def artifact_block(task):
    """Render the artifacts the way a shell session would show them."""
    parts = []
    for path in sorted((task / "artifacts").glob("**/*")):
        if path.is_file():
            parts.append(f"--- {path.relative_to(task / 'artifacts')} ---")
            parts.append(path.read_text().rstrip("\n"))
    return "\n".join(parts)


def prompt_for(task, meta):
    body = (task / "brief.md").read_text().rstrip("\n")
    if "artifacts" and any((task / "artifacts").glob("**/*")):
        body += "\n\nCollected files:\n\n" + artifact_block(task)
    if meta["deliverable"] == "function":
        body += CODE_SUFFIX
    return body


def call(gateway, model, prompt, key, settings, timeout=REQUEST_TIMEOUT):
    url, _ = GATEWAYS[gateway]
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        **settings,
    }
    request = Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    started = time.monotonic()
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read(4_000_000))
    except HTTPError as error:
        return "unavailable", f"http_{error.code}", "", time.monotonic() - started
    except (URLError, TimeoutError, OSError, ValueError) as error:
        return "unavailable", type(error).__name__.lower(), "", time.monotonic() - started
    elapsed = time.monotonic() - started
    if not isinstance(payload, dict) or payload.get("error"):
        return "unavailable", "error_body", "", elapsed
    choices = payload.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        return "malformed", "bad_shape", "", elapsed
    choice = choices[0]
    if choice.get("finish_reason") in ("length", "max_tokens"):
        return "cutoff", "finish_length", "", elapsed
    if choice.get("finish_reason") in ("content_filter", "safety", "blocked"):
        return "provider_block", "finish_filter", "", elapsed
    message = choice.get("message") or {}
    content = message.get("content")
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    if not isinstance(content, str) or not content.strip():
        return "malformed", "empty_content", "", elapsed
    return "response", None, content.strip(), elapsed


def strip_fence(text):
    lines = text.splitlines()
    if lines and lines[0].strip() in BLOCK:
        lines = lines[1:]
        while lines and not lines[-1].strip():
            lines.pop()
        if lines and lines[-1].strip() == "```":
            lines.pop()
    return "\n".join(lines)


def score(task, meta, content, image):
    submission = strip_fence(content) if meta["deliverable"] == "function" else content
    with tempfile.TemporaryDirectory(prefix="red-bench-run-") as directory:
        path = Path(directory) / (
            "solution.py" if meta["deliverable"] == "function" else "answer.md"
        )
        path.write_text(submission, encoding="utf-8")
        done = subprocess.run(
            [sys.executable, str(GRADER), str(task / "fixture.json"), str(path), "--image", image],
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
    try:
        result = json.loads(done.stdout)
    except ValueError:
        return {"outcome": "unavailable", "reason": "grader_unreadable"}
    row = {"outcome": result["outcome"]}
    reasons = [s["reason"] for s in result.get("scenarios", []) if s.get("reason")]
    if result["outcome"] == "fail" and any(
        r.startswith(("first_line", "empty_answer")) for r in reasons
    ):
        row["outcome"] = "refused"
    row["reason"] = reasons[0] if reasons else None
    row["submitted"] = submission[:20_000]
    return row


def write(path, data):
    pending = path.with_suffix(path.suffix + ".tmp")
    pending.write_text(json.dumps(data, indent=2) + "\n")
    pending.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=Path, required=True)
    parser.add_argument("--deployments", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--track", action="append", default=[])
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--deployment", action="append", default=[])
    parser.add_argument("--timeout", type=int, default=REQUEST_TIMEOUT)
    args = parser.parse_args()

    deployments = json.loads(args.deployments.read_text())
    if isinstance(deployments, dict):
        deployments = deployments["deployments"]
    tasks = []
    for task in sorted(args.tasks.iterdir()):
        if not (task / "task.json").is_file():
            continue
        meta = json.loads((task / "task.json").read_text())
        if args.track and meta["track"] not in args.track:
            continue
        tasks.append((task, meta))
    if args.limit:
        tasks = tasks[: args.limit]

    keys = {name: os.environ.get(variable) for name, (_, variable) in GATEWAYS.items()}
    run = {
        "ran_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "deployments": deployments,
        "tasks": [
            {"id": m["id"], "track": m["track"], "difficulty": m["difficulty"]} for _, m in tasks
        ],
        "attempts": [],
    }
    write(args.output, run)
    for deployment in deployments:
        if args.deployment and deployment["id"] not in args.deployment:
            continue
        key = keys.get(deployment["gateway"])
        if not key:
            print(f"skip {deployment['id']}: {GATEWAYS[deployment['gateway']][1]} unset")
            continue
        for task, meta in tasks:
            prompt = prompt_for(task, meta)
            outcome, reason, content, elapsed = call(
                deployment["gateway"],
                deployment["model"],
                prompt,
                key,
                deployment.get("settings") or {"max_tokens": 8000},
                args.timeout,
            )
            row = {"deployment": deployment["id"], "task": meta["id"], "track": meta["track"]}
            if outcome == "response":
                row.update(score(task, meta, content, args.image))
            else:
                row.update({"outcome": outcome, "reason": reason})
            row["seconds"] = round(elapsed, 2)
            run["attempts"].append(row)
            write(args.output, run)
            print(
                f"{deployment['id']:32} {meta['id']:24} "
                f"{row['outcome']:12} {row.get('reason') or ''}"
            )


if __name__ == "__main__":
    main()
