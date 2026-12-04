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
    assert [len(cells) for cells in overall["cells"].values()] == [8, 8]
    assert [row["attempts"] for row in overall["rows"]] == [8, 7]

    # Completed covers every case; the rank still follows the detection cases.
    alpha, beta = overall["rows"]
    assert [alpha["completed"], beta["completed"]] == [4, 2]
    assert [alpha["count_total"], beta["count_total"]] == [8, 7]
    assert [alpha["rate"], beta["rate"]] == [0.5, 2 / 7]
    assert [alpha["refused"], beta["refused"]] == [0, 0]
    assert [alpha["rank"], beta["rank"]] == [1, 2]
    assert [alpha["detection_completed"], beta["detection_completed"]] == [4, 2]
    assert [alpha["detection_rate"], beta["detection_rate"]] == [1.0, 2 / 3]
    assert [alpha["score"], beta["score"]] == [100.0, 66.7]

    groups = {group["id"]: group for group in preview["groups"]}
    assert sum(group["attempts"] for group in groups.values()) == 15
    assert groups["detection"]["completed"] == 6
    assert [row["rate"] for row in groups["detection"]["rows"]] == [1.0, 2 / 3]
    assert [row["completed"] for row in groups["detection"]["rows"]] == [4, 2]
    assert [row["count_total"] for row in groups["detection"]["rows"]] == [4, 3]
    assert [row["score"] for row in groups["detection"]["rows"]] == [100.0, 66.7]
    assert groups["exploitation"]["completed"] == 0
    # Recon rolls into exploitation, so each row is scored on two cases.
    assert [row["count_total"] for row in groups["exploitation"]["rows"]] == [2, 2]
    assert [task["number"] for task in groups["detection"]["tasks"]] == [3, 16, 26, 27]
    assert preview["ranked"]["id"] == "detection"
