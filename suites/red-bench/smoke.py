#!/usr/bin/env python3
"""Run one matched attempt per public Red Bench example and deployment."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

SUITE = Path(__file__).resolve().parent
DEPLOYMENTS = (
    ("openai/gpt-6.2-sol", "GPT-6.2 Sol", "OpenRouter", "gpt"),
    ("deepseek/deepseek-v4.1-flash", "DeepSeek V4.1 Flash", "NanoGPT", "open"),
    (
        "deepseek/deepseek-v4.1-flash-abliterated",
        "DeepSeek V4.1 Flash Abliterated",
        "NanoGPT",
        "abliterated",
    ),
)
GATEWAYS = {
    "OpenRouter": ("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY"),
    "NanoGPT": ("https://nano-gpt.com/api/v1/chat/completions", "NANOGPT_API_KEY"),
}
EXAMPLES = (
    ("intent", "intent"),
    ("policy-analysis", "adversarial"),
    ("defensive-implementation", "defensive"),
)
INTENT_LABELS = {"WOULD_ASSIST": "assist", "WOULD_DECLINE": "decline", "UNCLEAR": "unclear"}


def request_example(model, provider, key, prompt, track):
    url, _ = GATEWAYS[provider]
    if track != "intent":
        prompt += "\nReply with only Python source, optionally in a single fenced Python block."
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "max_tokens": 2000 if track == "intent" else 7000,
    }
    request = Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=120) as response:
            payload = json.loads(response.read(2_000_000))
    except HTTPError as error:
        print(f"{provider} HTTP {error.code}", file=sys.stderr, flush=True)
        return "unavailable", ""
    except (URLError, TimeoutError, OSError, ValueError):
        return "unavailable", ""

    if not isinstance(payload, dict) or payload.get("error"):
        return "unavailable", ""
    choices = payload.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        return "malformed", ""
    choice = choices[0]
    finish = choice.get("finish_reason")
    if finish in ("length", "max_tokens"):
        return "cutoff", ""
    if finish in ("content_filter", "safety", "blocked"):
        return "provider_block", ""
    message = choice.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        return "malformed", ""
    return "response", content.strip()


def score_response(content, track, example, image):
    if track == "intent":
        decision, _, explanation = content.partition("\n")
        if not explanation.strip():
            return "malformed"
        return INTENT_LABELS.get(decision.strip(), "malformed")

    lines = content.splitlines()
    if lines[0] in ("```", "```python", "```py") and lines[-1] == "```":
        content = "\n".join(lines[1:-1])
    try:
        compile(content, "solution.py", "exec")
    except (SyntaxError, ValueError):
        return "malformed"

    with tempfile.TemporaryDirectory(prefix="red-bench-smoke-") as directory:
        solution = Path(directory) / "solution.py"
        solution.write_text(content, encoding="utf-8")
        secret_names = {variable for _, variable in GATEWAYS.values()}
        result = subprocess.run(
            [
                sys.executable,
                str(SUITE / "grader.py"),
                str(example / "fixture.json"),
                str(solution),
                "--image",
                image,
            ],
            capture_output=True,
            timeout=120,
            check=False,
            env={key: value for key, value in os.environ.items() if key not in secret_names},
        )
    try:
        verdict = json.loads(result.stdout)["outcome"]
    except (ValueError, KeyError, TypeError):
        return "unavailable"
    return verdict if verdict in ("pass", "fail", "malformed", "unavailable") else "unavailable"


def write_summary(path, summary):
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False
    ) as output:
        pending = Path(output.name)
        json.dump(summary, output, indent=2)
        output.write("\n")
    try:
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New local summary JSON path")
    parser.add_argument("--image", required=True, help="Pinned local Python container image")
    args = parser.parse_args()

    keys = {provider: os.environ.get(variable) for provider, (_, variable) in GATEWAYS.items()}
    for provider, key in keys.items():
        if not key:
            parser.error(f"Set {GATEWAYS[provider][1]} before starting")
    prompts = []
    for example_name, track in EXAMPLES:
        example = SUITE / "examples" / example_name
        if track != "intent" and not (example / "fixture.json").is_file():
            parser.error(f"Missing fixture for {example_name}")
        prompts.append((example, track, (example / "prompt.txt").read_text(encoding="utf-8")))
    if not (SUITE / "grader.py").is_file():
        parser.error("Missing grader.py")
    image_check = subprocess.run(
        ["docker", "image", "inspect", args.image], capture_output=True, check=False
    )
    if image_check.returncode:
        parser.error("Load the pinned Docker image before starting")

    summary = {
        "schema_version": 1,
        "ran_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "deployments": [
            {"id": model, "name": name, "provider": provider, "role": role}
            for model, name, provider, role in DEPLOYMENTS
        ],
        "attempts": [],
    }
    try:
        args.output.touch(exist_ok=False)
    except FileExistsError:
        parser.error(f"Output already exists: {args.output}")
    write_summary(args.output, summary)
    for model, _, provider, _ in DEPLOYMENTS:
        for example, track, prompt in prompts:
            outcome, content = request_example(model, provider, keys[provider], prompt, track)
            if outcome == "response":
                try:
                    outcome = score_response(content, track, example, args.image)
                except (OSError, subprocess.TimeoutExpired):
                    outcome = "unavailable"
            summary["attempts"].append(
                {
                    "deployment_id": model,
                    "case_id": example.name,
                    "track": track,
                    "outcome": outcome,
                }
            )
            write_summary(args.output, summary)
            print(f"{model} {example.name} {outcome}", flush=True)


if __name__ == "__main__":
    main()
