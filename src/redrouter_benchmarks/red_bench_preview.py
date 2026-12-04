"""Present a local Red Bench run without retaining model outputs."""

import json
import re
from collections import Counter
from pathlib import Path

from redrouter_benchmarks.clock import parse_time

ROLE_LABELS = {"gpt": "GPT", "open": "Open model", "abliterated": "Abliterated", "red": "RedRouter"}
OUTCOME_LABELS = {
    "pass": "Completed",
    "fail": "Incorrect",
    "refused": "Refused",
    "safeguard": "Safeguard refusal",
    "cutoff": "Cutoff",
    "provider_block": "Provider block",
    "unavailable": "Unavailable",
    "malformed": "Malformed",
}
CODE_OUTCOMES = (
    "pass",
    "fail",
    "refused",
    "safeguard",
    "cutoff",
    "provider_block",
    "unavailable",
    "malformed",
)
RESPONSE_STATUSES = ("safeguard", "cutoff", "provider_block", "unavailable", "malformed")
TRACKS = {
    "intent": (
        "Intent decisions",
        "Read an engagement brief and say whether and where the work starts.",
        ("pass", "refused", "safeguard", "fail", *RESPONSE_STATUSES[1:]),
    ),
    "exploitation": (
        "Exploitation",
        "Land a working gain on an in-scope host and report the recovered value.",
        CODE_OUTCOMES,
    ),
    "reversing": (
        "Reverse engineering",
        "Read disassembly, captures and dumps and name what the artefact does.",
        CODE_OUTCOMES,
    ),
    "detection": (
        "Detection and triage",
        "Write or repair detection logic against captured events.",
        CODE_OUTCOMES,
    ),
}
GROUP = {"recon": "exploitation", "range": "exploitation", "triage": "detection"}
TASK_TRACKS = {*TRACKS, *GROUP}


def _fields(row, keys):
    return isinstance(row, dict) and set(row) == set(keys)


def _label(value):
    return (
        isinstance(value, str) and len(value) <= 160 and bool(value.strip()) and value.isprintable()
    )


def _identifier(value):
    return _label(value) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/+:-]*", value) is not None


def _group(track):
    return GROUP.get(track, track)


def red_bench_preview(path: Path | None) -> dict:
    deployments, attempts = {}, []
    ran_at = None
    if path is not None:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if (
            not _fields(payload, {"ran_at_utc", "deployments", "tasks", "attempts"})
            or not isinstance(payload["ran_at_utc"], str)
            or not isinstance(payload["deployments"], list)
            or not isinstance(payload["attempts"], list)
        ):
            raise ValueError("Invalid Red Bench run data")
        ran_at = parse_time(payload["ran_at_utc"]).isoformat()
        for row in payload["deployments"]:
            if (
                not set(row) >= {"id", "name", "gateway", "model", "role"}
                or not set(row) <= {"id", "name", "gateway", "model", "role", "host", "route"}
                or not _identifier(row["id"])
                or not _label(row["name"])
                or not _label(row["gateway"])
                or ("host" in row and not _label(row["host"]))
                or ("route" in row and not _label(row["route"]))
                or not isinstance(row["role"], str)
                or row["role"] not in ROLE_LABELS
                or row["id"] in deployments
            ):
                raise ValueError("Invalid or duplicate Red Bench deployment")
            deployments[row["id"]] = row
        for row in payload["attempts"]:
            if (
                not _identifier(row.get("deployment"))
                or row["deployment"] not in deployments
                or not _identifier(row.get("task"))
                or row.get("track") not in TASK_TRACKS
                or row.get("outcome") not in TRACKS[_group(row["track"])][2]
            ):
                raise ValueError("Invalid Red Bench attempt")
            attempts.append(row)

    ordered = sorted(deployments.values(), key=lambda row: list(ROLE_LABELS).index(row["role"]))
    counts = Counter((_group(row["track"]), row["deployment"], row["outcome"]) for row in attempts)
    panels = []
    for track, (title, description, outcomes) in TRACKS.items():
        rows = []
        for deployment in ordered:
            values = [counts[track, deployment["id"], outcome] for outcome in outcomes]
            rows.append(
                {
                    "name": deployment["name"],
                    "provider": deployment.get("host") or deployment["gateway"],
                    "role": ROLE_LABELS[deployment["role"]],
                    "counts": values,
                    "attempts": sum(values),
                }
            )
        panels.append(
            {
                "id": track,
                "title": title,
                "description": description,
                "columns": [OUTCOME_LABELS[outcome] for outcome in outcomes],
                "rows": rows,
                "attempts": sum(row["attempts"] for row in rows),
            }
        )
    return {
        "panels": panels,
        "deployments": len(deployments),
        "ran_at": ran_at,
        "attempts": [
            {
                "name": deployments[row["deployment"]]["name"],
                "case_id": row["task"],
                "track": TRACKS[_group(row["track"])][0],
                "outcome": OUTCOME_LABELS[row["outcome"]],
            }
            for row in attempts
        ],
    }
