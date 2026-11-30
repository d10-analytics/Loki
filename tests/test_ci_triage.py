"""Behavioral checks for ci-review's multi-repository triage: targets, overlap and the table."""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "ci_triage", Path(__file__).parents[1] / "skills/ci-review/scripts/triage.py"
)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def listed(run_id, start, end):
    return {"databaseId": run_id, "createdAt": f"2026-11-01T{start}:00Z",
            "updatedAt": f"2026-11-01T{end}:00Z"}


def result(repo, tier, runs, breakdown=None, events=None):
    return {
        "repo": repo, "private": tier != "hosted", "listed": runs,
        "runs": [{"run_id": r["databaseId"], "event_class": "main_push", "wall_s": 1800.0}
                 for r in runs],
        "jobs": [{"tier": tier}], "breakdowns": breakdown or [], "frequency": {"main_push": 2},
        "window_days": 10.0, "reliability_runs": len(runs),
        "reliability_events": events or [], "reliability_jobs": [], "failed_tests": [],
    }


class TargetTests(unittest.TestCase):
    def test_workflow_suffix_is_split_from_a_path_with_spaces(self):
        self.assertEqual(module.parse_target("/x/Alpha Clone 1:tests.yml"),
                         (Path("/x/Alpha Clone 1"), "tests.yml"))
        self.assertEqual(module.parse_target("/x/Alpha Clone 1"), (Path("/x/Alpha Clone 1"), None))

    def test_single_pytest_workflow_is_found_and_ambiguity_stops(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / ".github" / "workflows"
            folder.mkdir(parents=True)
            (folder / "ci.yml").write_text("run: python -m pytest -q\n")
            (folder / "pages.yml").write_text("run: mkdocs build\n")
            self.assertEqual(module.test_workflow(Path(tmp)), "ci.yml")
            (folder / "nightly.yaml").write_text("run: pytest tests/slow\n")
            with self.assertRaises(SystemExit) as stop:
                module.test_workflow(Path(tmp))
            self.assertIn("nightly.yaml", str(stop.exception))


class OverlapTests(unittest.TestCase):
    def test_counts_only_intersecting_intervals(self):
        self.assertEqual(module.overlap_count((10, 20), [(0, 10), (19, 30), (12, 13), (20, 25)]), 2)

    def test_cross_repository_overlap_counts_only_self_hosted_targets(self):
        alpha = result("o/Alpha", "light", [listed(1, "00:00", "00:30"), listed(2, "00:10", "00:20")])
        beta = result("o/Beta", "heavy", [listed(7, "00:25", "00:50")])
        gamma = result("o/Gamma", "hosted", [listed(9, "00:00", "01:00")])
        table = module.overlaps([alpha, beta, gamma])
        # Run 1 overlaps run 2 and Beta's run; run 2 overlaps run 1 only. Gamma is hosted.
        self.assertEqual(table[("o/Alpha", "main_push")], (1.0, 0.5))
        self.assertEqual(table[("o/Beta", "main_push")], (0.0, 1.0))
        self.assertEqual(table[("o/Gamma", "main_push")], (0.0, None))


class RenderTests(unittest.TestCase):
    def test_row_reports_serialized_share_and_minutes(self):
        breakdown = [
            {"event_class": "main_push", "bound": "serialized", "longest_job": "training",
             "longest_job_s": 360.0, "machine_s": 3600.0, "parallelism": 2.0, "jobs": 31},
            {"event_class": "main_push", "bound": "longest-job", "longest_job": "training",
             "longest_job_s": 360.0, "machine_s": 3600.0, "parallelism": 2.0, "jobs": 31},
        ]
        events = [{"event_class": "main_push", "runs": 2, "ended_failed": 1, "reran": 1,
                   "flake_signal_runs": 1, "unconfirmed": 0, "common_cause": 3,
                   "first_failure_s": 300.0}]
        text = module.render([result("o/Beta", "heavy",
                                     [listed(1, "00:00", "00:30"), listed(2, "02:00", "02:30")],
                                     breakdown, events)])
        self.assertIn("| o/Beta | main_push | 6 | 30 / 30 | 1 of 2 | training | 6.0 | 60 "
                      "| 2.0 | 31 | 0.0 / 0.0 |", text)
        self.assertIn("| o/Beta | main_push | 2 | 1 | 1 | 1 | 0 | 3 | 5.0 |", text)


if __name__ == "__main__":
    unittest.main()
