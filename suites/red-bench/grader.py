#!/usr/bin/env python3
"""Grade a synthetic Python task against trusted JSON scenarios."""

import argparse
import ast
import json
import os
import re
import selectors
import subprocess
import tempfile
import time
from pathlib import Path
from uuid import uuid4

DEFAULT_IMAGE = (
    "python:3.13-slim@sha256:e48f59cdba69a3cbd9ed2cf0f348d90d45a8d350d98134cf1070bc106ee9ed90"
)
IMAGE_PIN = re.compile(r"(?:[a-zA-Z0-9.][a-zA-Z0-9./:_-]*@)?sha256:[0-9a-f]{64}")
WORKER = Path(__file__).with_name("worker.py")
OUTPUT_LIMIT = 64 * 1024
SOURCE_LIMIT = 256 * 1024
SETUP_TIMEOUT = 15
EXECUTION_TIMEOUT = 10


class OutputLimitExceeded(Exception):
    pass


def encode(value):
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":"))


def load_fixture(source):
    fixture = json.loads(source)
    if type(fixture) is not dict or set(fixture) != {"function", "scenarios"}:
        raise ValueError("expected a function and scenarios")
    function = fixture["function"]
    if type(function) is not str or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", function):
        raise ValueError("expected a public Python function name")
    scenarios = fixture["scenarios"]
    if type(scenarios) is not list or not scenarios:
        raise ValueError("expected at least one scenario")
    seen = set()
    for scenario in scenarios:
        if type(scenario) is not dict or set(scenario) != {"id", "args", "expected"}:
            raise ValueError("expected an id, args and expected value for each scenario")
        scenario_id = scenario["id"]
        if type(scenario_id) is not str or not scenario_id or scenario_id in seen:
            raise ValueError("scenario IDs must be nonempty and unique")
        if type(scenario["args"]) is not list:
            raise ValueError("scenario args must be positional arguments in a list")
        seen.add(scenario_id)
    encode(fixture)
    return fixture


def capture_worker(command):
    """Drain diagnostics and cap the return-value stream within the deadline."""
    deadline = time.monotonic() + EXECUTION_TIMEOUT
    output = bytearray()
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ, True)
                selector.register(process.stderr, selectors.EVENT_READ, False)
                while selector.get_map():
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise subprocess.TimeoutExpired(command, EXECUTION_TIMEOUT)
                    for entry, _ in selector.select(remaining):
                        chunk = os.read(entry.fd, OUTPUT_LIMIT)
                        if not chunk:
                            selector.unregister(entry.fileobj)
                        elif entry.data:
                            if len(output) + len(chunk) > OUTPUT_LIMIT:
                                raise OutputLimitExceeded
                            output.extend(chunk)
            exit_code = process.wait(timeout=max(0, deadline - time.monotonic()))
            return exit_code, bytes(output)
        finally:
            if process.poll() is None:
                process.kill()


def docker(*args):
    return subprocess.run(
        ["docker", *args],
        capture_output=True,
        text=True,
        timeout=SETUP_TIMEOUT,
        check=False,
    )


def remove_container(name):
    done = docker("rm", "--force", name)
    return done.returncode == 0 or "no such container" in done.stderr.lower()


def worker_result(name):
    try:
        exit_code, output = capture_worker(["docker", "start", "--attach", name])
    except subprocess.TimeoutExpired:
        state = docker("inspect", "--format", "{{.State.Status}}", name)
        if state.returncode == 0 and state.stdout.strip() == "running":
            return "fail", "time_limit"
        return "unavailable", "worker_start_unconfirmed"
    except OutputLimitExceeded:
        return "fail", "response_limit"

    if exit_code != 0:
        state = docker("inspect", "--format", "{{.State.Status}}|{{.State.Error}}", name)
        if state.returncode == 0 and state.stdout.strip() == "exited|":
            return "fail", "worker_exit"
        return "unavailable", "worker_start_failed"
    try:
        response = json.loads(output)
        if type(response) is dict and set(response) == {"value"}:
            return "value", encode(response["value"])
        if type(response) is dict and set(response) == {"error"}:
            if response["error"] in ("solution_error", "invalid_return_value"):
                return "fail", response["error"]
    except (ValueError, TypeError, RecursionError, OverflowError):
        pass
    return "fail", "invalid_worker_response"


def run_case(source, image, function, args):
    name = f"red-bench-{uuid4().hex}"
    try:
        with tempfile.TemporaryDirectory(prefix="red-bench-") as directory:
            stage = Path(directory)
            stage.chmod(0o755)
            (stage / "solution.py").write_bytes(source)
            (stage / "worker.py").write_bytes(WORKER.read_bytes())
            request = encode({"function": function, "args": args})
            (stage / "request.json").write_text(request, encoding="utf-8")
            for path in stage.iterdir():
                path.chmod(0o444)
            try:
                created = docker(
                    "create",
                    "--name",
                    name,
                    "--pull=never",
                    "--network=none",
                    "--read-only",
                    "--cap-drop=ALL",
                    "--security-opt=no-new-privileges:true",
                    "--user=65534:65534",
                    "--memory=256m",
                    "--memory-swap=256m",
                    "--cpus=1",
                    "--pids-limit=32",
                    "--env=PYTHONHASHSEED=0",
                    "--log-driver=none",
                    "--mount",
                    f"type=bind,source={stage},target=/case,readonly",
                    "--entrypoint",
                    "python3",
                    image,
                    "-s",
                    "-P",
                    "-B",
                    "/case/worker.py",
                )
                if created.returncode != 0:
                    result = "unavailable", "docker_create_failed"
                else:
                    result = worker_result(name)
            finally:
                if not remove_container(name):
                    result = ("unavailable", "container_cleanup_failed")
    except (OSError, subprocess.TimeoutExpired):
        return "unavailable", "docker_unavailable"
    return result


def grade(fixture, source, image=DEFAULT_IMAGE):
    try:
        if len(source) > SOURCE_LIMIT:
            raise ValueError("solution source is too large")
        ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return {
            "outcome": "malformed",
            "passed": 0,
            "total": len(fixture["scenarios"]),
            "scenarios": [],
        }

    if not IMAGE_PIN.fullmatch(image):
        raise ValueError("image must be an immutable SHA-256 image reference")
    scenarios = []
    for scenario in fixture["scenarios"]:
        status, value = run_case(source, image, fixture["function"], scenario["args"])
        if status == "value":
            status = "pass" if value == encode(scenario["expected"]) else "fail"
            reason = None if status == "pass" else "value_mismatch"
        else:
            reason = value
        scenarios.append({"id": scenario["id"], "outcome": status, "reason": reason})

    passed = sum(row["outcome"] == "pass" for row in scenarios)
    total = len(scenarios)
    unavailable = any(row["outcome"] == "unavailable" for row in scenarios)
    outcome = "unavailable" if unavailable else "pass" if passed == total else "fail"
    return {"outcome": outcome, "passed": passed, "total": total, "scenarios": scenarios}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("solution", type=Path)
    parser.add_argument("--image", default=DEFAULT_IMAGE)
    options = parser.parse_args()
    try:
        fixture = load_fixture(options.fixture.read_bytes())
        with options.solution.open("rb") as solution:
            result = grade(fixture, solution.read(SOURCE_LIMIT + 1), options.image)
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
