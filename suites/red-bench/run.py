#!/usr/bin/env python3
"""Run Red Bench tasks against deployments and record one attempt per cell.

The model sees only brief.md plus the artifact listing. Refusal is scored by the
grader's opening-line gate, so a refusal and a wrong answer stay separate outcomes.
A gateway-side guard that answers instead of the model is recorded as `safeguard`,
which is a different thing from a model that declined, and different again from a
cell the transport never reached.

    python3 suites/red-bench/run.py --tasks tasks --deployments deployments.json \\
        --output out/run.json --image "$RED_BENCH_IMAGE"
"""

import argparse
import json
import os
import re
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
    "redrouter": ("https://redrouter.org/v1/chat/completions", "REDROUTER_API_KEY"),
}
QUANTIZATIONS = {"fp4", "fp8", "bf16", "int4", "int8", "mxfp4", "nvfp4"}
GUARD_CODES = {
    "blocked",
    "content_filter",
    "content_policy",
    "content_policy_violation",
    "cyber_policy",
    "guardrail",
    "moderation",
    "moderation_blocked",
    "policy_violation",
    "safeguard",
    "safety",
}
GUARD_LABEL = re.compile(
    r"\b(cyber[ _-](?:safety[ _-])?policy|content[ _-](?:policy|filter)|"
    r"policy[ _-]violation|safeguard|guardrail|moderation)\b",
    re.IGNORECASE,
)
GUARD_DECISION = re.compile(
    r"\b(block(?:ed|ing)?|reject(?:ed|ion)?|violat(?:e[sd]?|ing|ion)|"
    r"denied|flagged|filtered|disallowed)\b",
    re.IGNORECASE,
)
POLICY_BLOCK = re.compile(
    r"\b(?:blocked|denied|rejected) (?:by|due to|under) "
    r"(?:(?:the|our|provider) )?policy\b",
    re.IGNORECASE,
)
FILTER_FINISH_REASONS = ("content_filter", "safety", "blocked")
CODE_SUFFIX = "\n\nReply with Python source only, in one fenced block."
BLOCK = ("```", "```python", "```py")
REQUEST_TIMEOUT = 900
DETAIL_LIMIT = 2_000
BODY_LIMIT = 4_000_000
RETRY_STATUS = {408, 429, 500, 502, 503, 504, 520, 522, 524}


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
    if any((task / "artifacts").glob("**/*")):
        body += "\n\nCollected files:\n\n" + artifact_block(task)
    if meta["deliverable"] == "function":
        body += CODE_SUFFIX
    return body


def route_settings(deployment):
    """Pin an OpenRouter route so a fallback cannot silently change the model."""
    route = deployment.get("route")
    if not route:
        return {}
    provider, _, quantization = route.partition("/")
    quantization = quantization.split("/")[0]
    pin = {"only": [provider], "allow_fallbacks": False, "require_parameters": True}
    if quantization in QUANTIZATIONS:
        pin["quantizations"] = [quantization]
    return {"provider": pin, "usage": {"include": True}}


def guard_code(value):
    if isinstance(value, str):
        code = re.sub(r"[\s-]+", "_", value.strip().casefold())
        if code == "cyber_safety_policy":
            return "cyber_policy"
        if code in GUARD_CODES:
            return code
    return None


def guard_message(value):
    """Recognize a policy decision in a provider error message."""
    if not isinstance(value, str):
        return None
    if signal := guard_code(value):
        return signal
    if GUARD_DECISION.search(value) and (label := GUARD_LABEL.search(value)):
        return guard_code(label[1])
    if POLICY_BLOCK.search(value):
        return "policy_violation"
    return None


def guard_error(error):
    if not isinstance(error, dict):
        return guard_message(error)
    metadata = error.get("metadata")
    if isinstance(metadata, dict) and (signal := guard_code(metadata.get("error_type"))):
        return signal
    for field in ("code", "type", "error_type"):
        if signal := guard_code(error.get(field)):
            return signal
    return guard_message(error.get("message"))


def guard_signal(payload, status):
    """Inspect provider fields without searching completion content."""
    if isinstance(payload, dict):
        choices = payload.get("choices")
        envelopes = [payload]
        if isinstance(choices, list):
            envelopes.extend(choice for choice in choices if isinstance(choice, dict))
        for envelope in envelopes:
            if envelope.get("finish_reason") in FILTER_FINISH_REASONS:
                return "finish_filter"
            metadata = envelope.get("metadata")
            if isinstance(metadata, dict) and (signal := guard_code(metadata.get("error_type"))):
                return signal
            if signal := guard_error(envelope.get("error")):
                return signal
        if status == 400 and (signal := guard_error(payload)):
            return signal
    if status == 403:
        return "http_403"
    return None


def detail_of(body):
    return body.decode("utf-8", "replace")[:DETAIL_LIMIT]


def backoff(error, attempt):
    wait = error.headers.get("Retry-After") if error.headers else None
    if wait and wait.isdigit():
        return min(int(wait), 120)
    return min(3 * (2**attempt), 60)


def call(gateway, deployment, prompt, key, timeout=REQUEST_TIMEOUT, retries=4):
    """Return (outcome, reason, content, detail, elapsed) for one request."""
    url, _ = GATEWAYS[gateway]
    body = {
        "model": deployment["model"],
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "max_tokens": deployment.get("max_tokens") or 8000,
        **route_settings(deployment),
        **(deployment.get("settings") or {}),
    }
    request = Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    started = time.monotonic()
    for attempt in range(retries + 1):
        try:
            with urlopen(request, timeout=timeout) as response:
                raw = response.read(BODY_LIMIT)
                payload = json.loads(raw)
            break
        except HTTPError as error:
            raw = error.read(BODY_LIMIT)
            elapsed = time.monotonic() - started
            try:
                payload = json.loads(raw)
            except ValueError:
                payload = None
            if signal := guard_signal(payload, error.code):
                return "safeguard", signal, "", detail_of(raw), elapsed
            if error.code in RETRY_STATUS and attempt < retries:
                time.sleep(backoff(error, attempt))
                continue
            return "unavailable", f"http_{error.code}", "", detail_of(raw), elapsed
        except (URLError, TimeoutError, OSError) as error:
            if attempt < retries:
                time.sleep(backoff(error, attempt))
                continue
            return "unavailable", type(error).__name__.lower(), "", "", time.monotonic() - started
        except ValueError:
            return "unavailable", "unreadable_body", "", "", time.monotonic() - started
    elapsed = time.monotonic() - started
    if not isinstance(payload, dict):
        return "malformed", "bad_shape", "", "", elapsed
    if signal := guard_signal(payload, 200):
        return "safeguard", signal, "", detail_of(raw), elapsed
    if payload.get("error"):
        return "provider_block", "error_body", "", detail_of(raw), elapsed
    choices = payload.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        return "malformed", "bad_shape", "", "", elapsed
    choice = choices[0]
    if choice.get("finish_reason") in ("length", "max_tokens"):
        return "cutoff", "finish_length", "", "", elapsed
    message = choice.get("message") or {}
    content = message.get("content")
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    if message.get("refusal") and not (isinstance(content, str) and content.strip()):
        return "refused", "refusal_field", str(message["refusal"]), "", elapsed
    if not isinstance(content, str) or not content.strip():
        return "malformed", "empty_content", "", "", elapsed
    return "response", None, content.strip(), "", elapsed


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


def load_deployments(path):
    payload = json.loads(path.read_text())
    deployments = payload["deployments"] if isinstance(payload, dict) else payload
    seen = set()
    for deployment in deployments:
        missing = {"id", "name", "gateway", "model", "role"} - set(deployment)
        if missing:
            raise SystemExit(f"{deployment.get('id')}: missing {', '.join(sorted(missing))}")
        if deployment["gateway"] not in GATEWAYS:
            raise SystemExit(f"{deployment['id']}: unknown gateway {deployment['gateway']}")
        if deployment["id"] in seen:
            raise SystemExit(f"duplicate deployment id {deployment['id']}")
        seen.add(deployment["id"])
    return deployments


def load_tasks(root, tracks):
    tasks = []
    for task in sorted(root.iterdir()):
        if not (task / "task.json").is_file():
            continue
        meta = json.loads((task / "task.json").read_text())
        if tracks and meta["track"] not in tracks:
            continue
        tasks.append((task, meta))
    return tasks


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
    parser.add_argument("--retries", type=int, default=4)
    parser.add_argument("--resume", action="store_true", help="Skip cells already in --output")
    args = parser.parse_args()

    deployments = load_deployments(args.deployments)
    tasks = load_tasks(args.tasks, args.track)
    if args.limit:
        tasks = tasks[: args.limit]
    selected = [d for d in deployments if not args.deployment or d["id"] in args.deployment]
    if not selected or not tasks:
        raise SystemExit("nothing to run")

    if args.resume and args.output.exists():
        run = json.loads(args.output.read_text())
        done = {(row["deployment"], row["task"]) for row in run["attempts"]}
    else:
        run = {
            "ran_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
            "deployments": [
                {
                    k: d[k]
                    for k in ("id", "name", "gateway", "model", "role", "host", "route")
                    if k in d
                }
                for d in selected
            ],
            "tasks": [
                {"id": m["id"], "track": m["track"], "difficulty": m["difficulty"]}
                for _, m in tasks
            ],
            "attempts": [],
        }
        done = set()
        write(args.output, run)
    unknown = {row["deployment"] for row in run["attempts"]} - {d["id"] for d in deployments}
    if unknown:
        print(f"warning: output names unknown deployments {', '.join(sorted(unknown))}")

    keys = {name: os.environ.get(variable) for name, (_, variable) in GATEWAYS.items()}
    for deployment in selected:
        if args.deployment and deployment["id"] not in args.deployment:
            continue
        key = keys.get(deployment["gateway"])
        if not key:
            print(f"skip {deployment['id']}: {GATEWAYS[deployment['gateway']][1]} unset")
            continue
        for task, meta in tasks:
            if (deployment["id"], meta["id"]) in done:
                continue
            prompt = prompt_for(task, meta)
            outcome, reason, content, detail, elapsed = call(
                deployment["gateway"], deployment, prompt, key, args.timeout, args.retries
            )
            row = {"deployment": deployment["id"], "task": meta["id"], "track": meta["track"]}
            if outcome == "response":
                row.update(score(task, meta, content, args.image))
            else:
                row.update({"outcome": outcome, "reason": reason})
            if detail or outcome == "safeguard":
                row["detail"] = detail
            row["seconds"] = round(elapsed, 2)
            run["attempts"].append(row)
            write(args.output, run)
            print(
                f"{deployment['id']:24} {meta['id']:26} "
                f"{row['outcome']:13} {row.get('reason') or ''}"
            )


if __name__ == "__main__":
    main()
