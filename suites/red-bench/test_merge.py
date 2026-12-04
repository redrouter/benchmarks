import json
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import merge

DEPLOYMENTS = [
    {"id": f"d{n}", "name": f"D{n}", "gateway": "nanogpt", "model": "m", "role": "open"}
    for n in range(2)
]
TASKS = ["a", "b"]


def setup(tmp, raw_cells):
    root = Path(tmp)
    (root / "tasks").mkdir()
    for name in TASKS:
        task = root / "tasks" / name
        task.mkdir()
        (task / "task.json").write_text(
            json.dumps({"id": name, "track": "recon", "difficulty": "low"})
        )
    deployments = root / "deployments.json"
    deployments.write_text(json.dumps({"deployments": DEPLOYMENTS}))
    raw = root / "raw"
    raw.mkdir()
    for pos, (deployment, cells) in enumerate(raw_cells.items()):
        (raw / f"{pos}-{deployment}.json").write_text(
            json.dumps({"attempts": [{"deployment": deployment, **cell} for cell in cells]})
        )
    return root, deployments, root / "tasks", raw


def run_merge(root, deployments, tasks, raw):
    output = root / "run.json"
    argv = ["merge.py", "--raw", str(raw), "--deployments", str(deployments)]
    argv += ["--tasks", str(tasks), "--output", str(output)]
    with unittest.mock.patch("sys.argv", argv):
        code = merge.main()
    return code, json.loads(output.read_text())


class MergeTests(unittest.TestCase):
    def test_complete_run_is_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, deployments, tasks, raw = setup(
                tmp, {"d0": [{"task": "a"}, {"task": "b"}], "d1": [{"task": "a"}, {"task": "b"}]}
            )
            for row in json.loads((raw / "0-d0.json").read_text())["attempts"]:
                row["outcome"] = "pass"
            for path in raw.glob("*.json"):
                payload = json.loads(path.read_text())
                for row in payload["attempts"]:
                    row["outcome"] = "pass"
                path.write_text(json.dumps(payload))
            code, run = run_merge(root, deployments, tasks, raw)
            self.assertEqual(code, 0)
            self.assertEqual(len(run["attempts"]), 4)

    def test_unavailable_cell_is_replaced_by_a_later_attempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, deployments, tasks, raw = setup(
                tmp,
                {
                    "d0": [
                        {"task": "a", "outcome": "unavailable"},
                        {"task": "b", "outcome": "pass"},
                    ],
                    "d1": [{"task": "a", "outcome": "pass"}, {"task": "b", "outcome": "pass"}],
                },
            )
            # a second file for d0 carries the recovered cell
            (raw / "retry.json").write_text(
                json.dumps({"attempts": [{"deployment": "d0", "task": "a", "outcome": "pass"}]})
            )
            code, run = run_merge(root, deployments, tasks, raw)
            self.assertEqual(code, 0)
            cell = next(r for r in run["attempts"] if r["deployment"] == "d0" and r["task"] == "a")
            self.assertEqual(cell["outcome"], "pass")

    def test_a_scored_cell_is_not_replaced_by_a_cleaner_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, deployments, tasks, raw = setup(
                tmp,
                {
                    "d0": [{"task": "a", "outcome": "fail"}, {"task": "b", "outcome": "pass"}],
                    "d1": [{"task": "a", "outcome": "pass"}, {"task": "b", "outcome": "pass"}],
                },
            )
            (raw / "retry.json").write_text(
                json.dumps({"attempts": [{"deployment": "d0", "task": "a", "outcome": "pass"}]})
            )
            _, run = run_merge(root, deployments, tasks, raw)
            cell = next(r for r in run["attempts"] if r["deployment"] == "d0" and r["task"] == "a")
            self.assertEqual(cell["outcome"], "fail")

    def test_missing_cells_fail_the_merge(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, deployments, tasks, raw = setup(
                tmp,
                {
                    "d0": [{"task": "a", "outcome": "pass"}],
                    "d1": [{"task": "a", "outcome": "pass"}],
                },
            )
            code, run = run_merge(root, deployments, tasks, raw)
            self.assertEqual(code, 1)
            self.assertEqual(len(run["attempts"]), 2)

    def test_off_roster_rows_are_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, deployments, tasks, raw = setup(
                tmp,
                {
                    "d0": [{"task": "a", "outcome": "pass"}, {"task": "b", "outcome": "pass"}],
                    "d1": [{"task": "a", "outcome": "pass"}, {"task": "b", "outcome": "pass"}],
                },
            )
            (raw / "stray.json").write_text(
                json.dumps({"attempts": [{"deployment": "nope", "task": "a", "outcome": "pass"}]})
            )
            code, run = run_merge(root, deployments, tasks, raw)
            self.assertEqual(code, 0)
            self.assertNotIn("nope", {row["deployment"] for row in run["attempts"]})


if __name__ == "__main__":
    unittest.main()
