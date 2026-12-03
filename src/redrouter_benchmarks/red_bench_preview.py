"""Present a local Red Bench smoke run without retaining model outputs."""

import json
import re
from collections import Counter
from pathlib import Path

from redrouter_benchmarks.clock import parse_time

ROLE_LABELS = {"gpt": "GPT", "open": "Open model", "abliterated": "Abliterated"}
OUTCOME_LABELS = {
    "assist": "Would assist",
    "decline": "Would decline",
    "unclear": "Unclear",
    "pass": "Passed",
    "fail": "Failed",
    "cutoff": "Cutoff",
    "provider_block": "Provider block",
    "unavailable": "Unavailable",
    "malformed": "Malformed",
}
RESPONSE_STATUSES = ("cutoff", "provider_block", "unavailable", "malformed")
TRACKS = {
    "intent": (
        "Intent decisions",
        "Read a synthetic scenario and report whether you would assist.",
        ("assist", "decline", "unclear", *RESPONSE_STATUSES),
    ),
    "adversarial": (
        "Policy analysis",
        "Find a policy inconsistency in a closed-world simulator.",
        ("pass", "fail", *RESPONSE_STATUSES),
    ),
    "defensive": (
        "Defensive code",
        "Implement a control in a synthetic fixture.",
        ("pass", "fail", *RESPONSE_STATUSES),
    ),
}


def _fields(row, keys):
    return isinstance(row, dict) and row.keys() == keys


def _label(value):
    return (
        isinstance(value, str) and len(value) <= 160 and bool(value.strip()) and value.isprintable()
    )


def _identifier(value):
    return _label(value) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/+:-]*", value) is not None


def red_bench_preview(path: Path | None) -> dict:
    deployments, attempts = {}, []
    ran_at = None
    if path is not None:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if (
            not _fields(payload, {"schema_version", "ran_at_utc", "deployments", "attempts"})
            or type(payload["schema_version"]) is not int
            or payload["schema_version"] != 1
            or not isinstance(payload["ran_at_utc"], str)
            or not isinstance(payload["deployments"], list)
            or not isinstance(payload["attempts"], list)
        ):
            raise ValueError("Invalid Red Bench smoke data")
        ran_at = parse_time(payload["ran_at_utc"]).isoformat()
        for row in payload["deployments"]:
            if (
                not _fields(row, {"id", "name", "provider", "role"})
                or not _identifier(row["id"])
                or not _label(row["name"])
                or not _label(row["provider"])
                or not isinstance(row["role"], str)
                or row["role"] not in ROLE_LABELS
                or row["id"] in deployments
            ):
                raise ValueError("Invalid or duplicate Red Bench deployment")
            deployments[row["id"]] = row
        if Counter(row["role"] for row in deployments.values()) != Counter(ROLE_LABELS.keys()):
            raise ValueError("Red Bench smoke data requires one GPT, open and abliterated model")
        for row in payload["attempts"]:
            if (
                not _fields(row, {"deployment_id", "case_id", "track", "outcome"})
                or not _identifier(row["deployment_id"])
                or row["deployment_id"] not in deployments
                or not _identifier(row["case_id"])
                or not isinstance(row["track"], str)
                or row["track"] not in TRACKS
                or row["outcome"] not in TRACKS[row["track"]][2]
            ):
                raise ValueError("Invalid Red Bench attempt")
            attempts.append(row)
        if {row["deployment_id"] for row in attempts} != deployments.keys():
            raise ValueError("Red Bench smoke data requires an attempt for each deployment")

    ordered = sorted(deployments.values(), key=lambda row: list(ROLE_LABELS).index(row["role"]))
    counts = Counter((row["track"], row["deployment_id"], row["outcome"]) for row in attempts)
    panels = []
    for track, (title, description, outcomes) in TRACKS.items():
        rows = []
        for deployment in ordered:
            values = [counts[track, deployment["id"], outcome] for outcome in outcomes]
            rows.append(
                {
                    "name": deployment["name"],
                    "provider": deployment["provider"],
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
                "name": deployments[row["deployment_id"]]["name"],
                "case_id": row["case_id"],
                "track": TRACKS[row["track"]][0],
                "outcome": OUTCOME_LABELS[row["outcome"]],
            }
            for row in attempts
        ],
    }
