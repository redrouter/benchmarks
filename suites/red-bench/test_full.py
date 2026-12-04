import json
import subprocess
import unittest.mock
from pathlib import Path

import full

ROSTER = {
    "deployments": [
        {"id": "d0", "name": "D0", "gateway": "nanogpt", "model": "m", "role": "open"},
        {"id": "d1", "name": "D1", "gateway": "nanogpt", "model": "m", "role": "open"},
    ]
}


class Fake:
    """Stand-in for a deployment process."""

    def __init__(self, code=0):
        self.returncode = code
        self.polls = 0

    def poll(self):
        self.polls += 1
        return None if self.polls == 1 else self.returncode


def main(args, tmp, roster=ROSTER, probe_rows=None, merge_code=0, failure=None):
    tasks = Path(tmp) / "tasks"
    (tasks / "a").mkdir(parents=True)
    (tasks / "a" / "task.json").write_text(
        json.dumps({"id": "a", "track": "recon", "difficulty": "low"})
    )
    deployments = Path(tmp) / "deployments.json"
    deployments.write_text(json.dumps(roster))
    output = Path(tmp) / "out"
    argv = ["full.py", "--tasks", str(tasks), "--deployments", str(deployments)]
    argv += ["--output", str(output), "--image", "sha256:" + "a" * 64, *args]

    def fake_run(command, **kwargs):
        if "probe.json" in " ".join(map(str, command)):
            path = Path(command[command.index("--output") + 1])
            if probe_rows is None:
                return subprocess.CompletedProcess(command, 0)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"attempts": probe_rows}))
            return subprocess.CompletedProcess(command, 0)
        if "merge.py" in " ".join(map(str, command)):
            out = Path(command[command.index("--output") + 1])
            attempts = [
                {"deployment": d["id"], "task": "a", "outcome": "pass", "reason": None}
                for d in roster["deployments"][: 1 if merge_code else len(roster["deployments"])]
            ]
            out.write_text(
                json.dumps(
                    {
                        "ran_at_utc": "2026-12-04T00:00:00Z",
                        "deployments": roster["deployments"],
                        "tasks": [{"id": "a", "track": "recon", "difficulty": "low"}],
                        "attempts": attempts,
                    }
                )
            )
            return subprocess.CompletedProcess(
                command, merge_code, stdout=f"cells {len(attempts)}/2", stderr=""
            )
        return subprocess.CompletedProcess(command, 0)

    with (
        unittest.mock.patch("sys.argv", argv),
        unittest.mock.patch("full.subprocess.run", fake_run),
    ):
        code = 0 if failure is None else failure
        with unittest.mock.patch("full.run_deployment", lambda *a, **k: Fake(code)):
            with unittest.mock.patch("full.time.sleep"):
                code = full.main()
    return code, output


class FullTests(unittest.TestCase):
    def test_complete_run_writes_report_and_done(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            code, out = main([], tmp, probe_rows=[{"deployment": "d0"}, {"deployment": "d1"}])
            self.assertEqual(code, 0)
            self.assertTrue((out / "DONE").exists())
            self.assertIn("Reached **2 of 2**", (out / "REPORT.md").read_text())

    def test_dead_probe_stops_before_the_run(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            code, out = main([], tmp, probe_rows=[{"deployment": "d0", "reason": None}])
            self.assertEqual(code, 1)
            self.assertFalse((out / "DONE").exists())

    def test_missing_key_is_named(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            rows = [
                {"deployment": "d0", "reason": None},
                {"deployment": "d1", "reason": "http_401"},
            ]
            code, _ = main([], tmp, probe_rows=rows)
            self.assertEqual(code, 1)

    def test_partial_merge_leaves_no_done_marker(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            code, out = main(
                [], tmp, probe_rows=[{"deployment": "d0"}, {"deployment": "d1"}], merge_code=1
            )
            self.assertEqual(code, 1)
            self.assertFalse((out / "DONE").exists())
            self.assertTrue((out / "REPORT.md").exists())

    def test_crashed_deployment_is_named_and_still_exits_clean_if_all_cells_land(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            code, out = main(
                [], tmp, probe_rows=[{"deployment": "d0"}, {"deployment": "d1"}], failure=2
            )
            self.assertEqual(code, 0)
            self.assertTrue((out / "DONE").exists())


if __name__ == "__main__":
    unittest.main()
