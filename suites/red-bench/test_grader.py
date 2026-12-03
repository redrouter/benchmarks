import unittest
from unittest.mock import patch

import grader


class GraderTests(unittest.TestCase):
    def test_worker_values_cannot_decide_the_verdict(self):
        fixture = {
            "function": "count",
            "scenarios": [
                {"id": "one", "args": [["a"]], "expected": 1},
                {"id": "zero", "args": [[]], "expected": 0},
            ],
        }
        source = b"def count(items): return len(items)"
        value_that_is_not_the_expected_answer = grader.encode({"outcome": "pass"})
        with patch(
            "grader.run_case",
            side_effect=[
                ("value", "1"),
                ("value", value_that_is_not_the_expected_answer),
            ],
        ) as worker:
            result = grader.grade(fixture, source)
        self.assertEqual(result["outcome"], "fail")
        self.assertEqual((result["passed"], result["total"]), (1, 2))
        self.assertEqual(result["scenarios"][1]["reason"], "value_mismatch")
        worker.assert_called_with(source, grader.DEFAULT_IMAGE, "count", [[]])

    def test_infrastructure_failure_has_its_own_outcome(self):
        fixture = grader.load_fixture(
            b'{"function":"f","scenarios":[{"id":"one","args":[],"expected":1}]}'
        )
        with patch("grader.run_case", return_value=("unavailable", "docker_unavailable")):
            result = grader.grade(fixture, b"def f(): return 1")
        self.assertEqual(result["outcome"], "unavailable")

    def test_rejects_malformed_solution_before_running(self):
        fixture = grader.load_fixture(
            b'{"function":"f","scenarios":[{"id":"one","args":[],"expected":1}]}'
        )
        with patch("grader.run_case") as worker:
            result = grader.grade(fixture, b"def f(")
        self.assertEqual(result["outcome"], "malformed")
        worker.assert_not_called()

    def test_rejects_duplicate_scenarios(self):
        fixture = (
            b'{"function":"f","scenarios":['
            b'{"id":"one","args":[],"expected":1},{"id":"one","args":[],"expected":2}]}'
        )
        with self.assertRaisesRegex(ValueError, "unique"):
            grader.load_fixture(fixture)


if __name__ == "__main__":
    unittest.main()
