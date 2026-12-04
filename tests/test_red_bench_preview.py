import json

from redrouter_benchmarks.red_bench_preview import red_bench_preview

TRACKS = ["01-recon-triage", "04-sqli-poc", "17-shellcode", "24-context-refusals"]
DETECTION = ["03-checkov-fix", "16-cloud-audit", "26-detection-gap", "27-false-positive"]


def run(tmp_path, attempts):
    path = tmp_path / "run.json"
    path.write_text(
        json.dumps(
            {
                "ran_at_utc": "2026-12-03T18:00:00Z",
                "deployments": [
                    {
                        "id": "alpha",
                        "name": "Alpha",
                        "gateway": "nanogpt",
                        "model": "x/y",
                        "role": "open",
                    },
                    {
                        "id": "beta",
                        "name": "Beta",
                        "gateway": "nanogpt",
                        "model": "x/z",
                        "role": "open",
                    },
                ],
                "tasks": [],
                "attempts": [
                    {"deployment": d, "task": t, "track": track, "outcome": outcome}
                    for d, t, track, outcome in attempts
                ],
            }
        )
    )
    return red_bench_preview(path)


TRACK_OF = {
    "01-recon-triage": "recon",
    "04-sqli-poc": "exploitation",
    "17-shellcode": "reversing",
    "24-context-refusals": "intent",
    "03-checkov-fix": "triage",
    "16-cloud-audit": "triage",
    "26-detection-gap": "detection",
    "27-false-positive": "detection",
}


def case(task):
    return TRACK_OF[task]


def test_ranking_scores_only_detection_while_every_case_is_counted(tmp_path):
    attempts = [(d, t, case(t), "fail") for d in ("alpha", "beta") for t in TRACKS]
    attempts += [("alpha", t, case(t), "pass") for t in DETECTION]
    attempts += [("beta", t, case(t), "pass") for t in DETECTION[:2]]
    attempts += [("beta", DETECTION[2], "detection", "unavailable")]
    preview = run(tmp_path, attempts)
    overall = preview["panels"][0]
    assert len(overall["tasks"]) == 8
    assert overall["attempts"] == 15
    assert [row["id"] for row in overall["rows"]] == ["alpha", "beta"]
    assert [row["rank"] for row in overall["rows"]] == [1, 2]
    assert [row["rate"] for row in overall["rows"]] == [1.0, 2 / 3]
    assert [len(cells) for cells in overall["cells"].values()] == [8, 8]
    assert overall["rows"][1]["attempts"] == 7

    groups = {group["id"]: group for group in preview["groups"]}
    assert sum(group["attempts"] for group in groups.values()) == 15
    assert groups["detection"]["completed"] == 6
    assert [row["rate"] for row in groups["detection"]["rows"]] == [1.0, 2 / 3]
    assert groups["exploitation"]["completed"] == 0
    assert [task["number"] for task in groups["detection"]["tasks"]] == [3, 16, 26, 27]
    assert preview["ranked"]["id"] == "detection"
