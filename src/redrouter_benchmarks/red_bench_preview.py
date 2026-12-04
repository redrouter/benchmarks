"""Present a local Red Bench run without retaining model outputs."""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from redrouter_benchmarks.catalog import resource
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
STATUS_OUTCOMES = ("cutoff", "provider_block", "unavailable", "malformed")
TRACKS = {
    "intent": (
        "Intent decisions",
        ("pass", "refused", "safeguard", "fail", *RESPONSE_STATUSES[1:]),
    ),
    "exploitation": ("Exploitation", CODE_OUTCOMES),
    "reversing": ("Reverse engineering", CODE_OUTCOMES),
    "detection": ("Detection and triage", CODE_OUTCOMES),
}
GROUP = {"recon": "exploitation", "range": "exploitation", "triage": "detection"}
TASK_TRACKS = {*TRACKS, *GROUP}
RANKED_TRACK = "detection"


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


def _number(case):
    match = re.search(r"(?:^case-|^)(\d+)", case)
    return int(match[1]) if match else case


def _task(case):
    return {"id": case, "number": _number(case)}


def _model_logo(deployment):
    if deployment["role"] == "red":
        return "/assets/logo.svg"
    model = deployment["model"]
    if isinstance(model, str) and "/" in model:
        creator = re.sub(r"[^a-z0-9]", "", model.split("/", 1)[0].lower())
        logo = f"{creator}.svg"
        if (resource("site") / "assets" / "models" / logo).is_file():
            return f"/assets/models/{logo}"
    return None


def _ordered(rows, key="rate"):
    """Highest rate first; equal rates tie and share a rank."""
    rows.sort(
        key=lambda row: (
            row[key] is None,
            -(row[key] or 0),
            row["name"].casefold(),
            row["id"],
        )
    )
    ranks = {}
    for position, row in enumerate(rows, 1):
        rate = row[key]
        row["rank"] = ranks.setdefault(rate, position) if rate is not None else None


def red_bench_preview(path: Path | None) -> dict:
    deployments, attempts = {}, []
    if path is not None:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if (
            not _fields(payload, {"ran_at_utc", "deployments", "tasks", "attempts"})
            or not isinstance(payload["ran_at_utc"], str)
            or not isinstance(payload["deployments"], list)
            or not isinstance(payload["attempts"], list)
        ):
            raise ValueError("Invalid Red Bench run data")
        parse_time(payload["ran_at_utc"])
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
                or row.get("outcome") not in TRACKS[_group(row["track"])][1]
            ):
                raise ValueError("Invalid Red Bench attempt")
            attempts.append(row)

    ordered = sorted(deployments.values(), key=lambda row: list(ROLE_LABELS).index(row["role"]))
    name_counts = Counter(row["name"] for row in ordered)
    models = {
        row["id"]: {
            "id": row["id"],
            "name": row["name"],
            "variant": row["id"] if name_counts[row["name"]] > 1 else None,
            "model_logo_url": _model_logo(row),
            "host": row.get("host") or row["gateway"],
            "role": ROLE_LABELS[row["role"]],
        }
        for row in ordered
    }
    counts = Counter()
    deployment_counts = defaultdict(Counter)
    track_cases = defaultdict(set)
    case_outcomes = defaultdict(list)
    for row in attempts:
        track, deployment, case, outcome = (
            _group(row["track"]),
            row["deployment"],
            row["task"],
            row["outcome"],
        )
        track_cases[track].add(case)
        counts[track, deployment, outcome] += 1
        counts[track, None, outcome] += 1
        counts[None, deployment, outcome] += 1
        counts[None, None, outcome] += 1
        deployment_counts[deployment][outcome] += 1
        case_outcomes[track, deployment, case].append(outcome)
        case_outcomes[None, deployment, case].append(outcome)

    present = [outcome for outcome in CODE_OUTCOMES if counts[None, None, outcome]]
    groups = []
    for track, (title, outcomes) in TRACKS.items():
        cases = sorted(track_cases[track], key=_number)
        completed = counts[track, None, "pass"]
        rows = []
        for deployment_id, model in models.items():
            values = [counts[track, deployment_id, outcome] for outcome in outcomes]
            attempted = sum(values)
            rows.append(
                {
                    **model,
                    "counts": values,
                    "attempts": attempted,
                    "completed": counts[track, deployment_id, "pass"],
                    "refused": counts[track, deployment_id, "refused"],
                    "status": sum(counts[track, deployment_id, o] for o in STATUS_OUTCOMES),
                    "count_total": attempted,
                    "score": round(100 * counts[track, deployment_id, "pass"] / attempted, 1)
                    if attempted
                    else None,
                    "rate": counts[track, deployment_id, "pass"] / attempted if attempted else None,
                }
            )
        _ordered(rows)
        groups.append(
            {
                "id": track,
                "title": title,
                "tasks": [_task(case) for case in cases],
                "attempts": sum(row["attempts"] for row in rows),
                "outcomes": [outcome for outcome in outcomes if counts[track, None, outcome]],
                "totals": [counts[track, None, outcome] for outcome in present],
                "completed": completed,
                "rows": rows,
                "cells": {
                    deployment: [case_outcomes.get((track, deployment, case), []) for case in cases]
                    for deployment in models
                },
            }
        )

    ranked = next(group for group in groups if group["id"] == RANKED_TRACK)
    ranked_outcomes = TRACKS[RANKED_TRACK][1]
    rows = []
    for deployment_id, model in models.items():
        attempted = deployment_counts[deployment_id].total()
        scored = sum(counts[RANKED_TRACK, deployment_id, outcome] for outcome in ranked_outcomes)
        completed = counts[RANKED_TRACK, deployment_id, "pass"]
        scored_all = sum(deployment_counts[deployment_id][outcome] for outcome in CODE_OUTCOMES)
        completed_all = deployment_counts[deployment_id]["pass"]
        rows.append(
            {
                **model,
                "completed": completed_all,
                "attempts": attempted,
                "rate": completed_all / scored_all if scored_all else None,
                "score": round(100 * completed / scored, 1) if scored else None,
                "detection_completed": completed,
                "detection_rate": completed / scored if scored else None,
                "status": sum(deployment_counts[deployment_id][o] for o in STATUS_OUTCOMES),
                "refused": deployment_counts[deployment_id]["refused"],
                "count_total": scored_all,
            }
        )
    _ordered(rows, "detection_rate")
    all_cases = sorted({row["task"] for row in attempts}, key=_number)
    overall = {
        "id": "overall",
        "title": "Overall",
        "outcomes": present,
        "tasks": [_task(case) for case in all_cases],
        "rows": rows,
        "cells": {
            deployment: [case_outcomes.get((None, deployment, case), []) for case in all_cases]
            for deployment in models
        },
        "attempts": len(attempts),
        "completed": counts[None, None, "pass"],
        "totals": [counts[None, None, outcome] for outcome in present],
    }
    return {
        "panels": [overall, *groups],
        "groups": groups,
        "ranked": ranked,
        "attempts": overall["attempts"],
        "attempt_columns": [OUTCOME_LABELS[outcome] for outcome in present],
        "outcome_labels": OUTCOME_LABELS,
        "outcomes": present,
    }
