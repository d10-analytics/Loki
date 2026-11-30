"""Behavioral checks for ci-review's run-history step classification, monthly portfolio,
wall-clock breakdown and failure labelling."""
import importlib.util
import sys
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "ci_history", Path(__file__).parents[1] / "skills/ci-review/scripts/ci_history.py"
)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def run(run_id, cls):
    return {"run_id": run_id, "event_class": cls}


def job(run_id, name, duration):
    return {"run_id": run_id, "name": name, "job_duration_s": duration}


def listed(created, event="push", branch="feature", status="completed", conclusion="success"):
    return {
        "createdAt": created, "event": event, "headBranch": branch,
        "status": status, "conclusion": conclusion,
    }


class StepKindTests(unittest.TestCase):
    def test_suite_step_naming_an_installed_artifact_is_work(self):
        # Nyx package jobs run their whole pytest suite in these steps.
        self.assertEqual(module.step_kind("Verify package and installed service"), "work")
        self.assertEqual(module.step_kind("Verify documented installation commands"), "work")
        self.assertEqual(module.step_kind("Build the documented desktop artifact"), "work")

    def test_leading_setup_verbs_are_setup(self):
        for name in (
            "Run actions/checkout@v4",
            "Run actions/setup-python@v5",
            "Set up Python",
            "Install dependencies",
            "Create isolated virtualenv",
            "Fetch only test fixture LFS objects",
            "Prepare pytest scratch on tmpfs",
        ):
            with self.subTest(name=name):
                self.assertEqual(module.step_kind(name), "setup")

    def test_runner_overhead_and_test_steps(self):
        self.assertEqual(module.step_kind("Set up job"), "overhead")
        self.assertEqual(module.step_kind("Post Run actions/checkout@v4"), "overhead")
        self.assertEqual(module.step_kind("Run pytest -q"), "work")
        self.assertEqual(module.step_kind("Install and run tests"), "work")
        self.assertEqual(module.step_kind("Install dependencies and run mypy"), "work")


class MonthlyPortfolioTests(unittest.TestCase):
    def test_frequency_counts_completed_runs_over_listed_window(self):
        runs = [
            listed("2026-10-11T00:00:00Z"),
            listed("2026-10-06T00:00:00Z", conclusion="skipped"),
            listed("2026-10-05T00:00:00Z", status="in_progress", conclusion=None),
            listed("2026-10-03T00:00:00Z", branch="main"),
            listed("2026-10-01T00:00:00Z", event="workflow_dispatch"),
        ]
        counts, window = module.event_frequency(runs, "main")
        self.assertEqual(counts, {"feature_push": 1, "main_push": 1, "dispatch": 1})
        self.assertAlmostEqual(window, 10.0)

    def test_single_run_has_no_window(self):
        counts, window = module.event_frequency([listed("2026-10-11T00:00:00Z")], "main")
        self.assertIsNone(window)
        self.assertEqual(module.monthly_portfolio(counts, window, [], []), ([], []))

    def test_machine_time_scales_by_frequency_and_job_share(self):
        # Feature push: 3 runs in 10 days -> 9 per 30 days. Job "desktop" ran in
        # one of the two sampled runs, so it carries half the event's frequency.
        runs = [run(1, "feature_push"), run(2, "feature_push"), run(3, "main_push")]
        jobs = [
            job(1, "suite", 600), job(1, "desktop", 1200),
            job(2, "suite", 600),
            job(3, "suite", 900), job(3, "never", ""),
        ]
        events, lanes = module.monthly_portfolio(
            {"feature_push": 3, "main_push": 1}, 10.0, runs, jobs
        )
        by_event = {e["event_class"]: e for e in events}
        self.assertAlmostEqual(by_event["feature_push"]["runs_per_30d"], 9.0)
        # Median of 1800 s and 600 s machine time per run.
        self.assertAlmostEqual(by_event["feature_push"]["machine_s_per_run"], 1200.0)
        self.assertAlmostEqual(by_event["feature_push"]["machine_h_per_30d"], 3.0)
        self.assertAlmostEqual(by_event["main_push"]["machine_h_per_30d"], 0.75)
        by_lane = {(lane["event_class"], lane["job"]): lane["machine_h_per_30d"] for lane in lanes}
        self.assertAlmostEqual(by_lane[("feature_push", "desktop")], 9.0 * 0.5 * 1200 / 3600)
        self.assertAlmostEqual(by_lane[("feature_push", "suite")], 9.0 * 600 / 3600)
        self.assertNotIn(("main_push", "never"), by_lane)

    def test_summary_ranks_events_by_monthly_machine_time(self):
        events = [
            {"event_class": "main_push", "runs_per_30d": 3, "machine_s_per_run": 1800,
             "machine_h_per_30d": 1.5},
            {"event_class": "feature_push", "runs_per_30d": 9, "machine_s_per_run": 1800,
             "machine_h_per_30d": 4.5},
        ]
        lanes = [{"event_class": "feature_push", "job": "desktop", "machine_h_per_30d": 3.0}]
        text = module._portfolio_summary(12, 10.0, events, lanes)
        rows = [line for line in text.splitlines() if line.startswith("| feature_push")
                or line.startswith("| main_push")]
        self.assertTrue(rows[0].startswith("| feature_push"))
        self.assertIn("| 75% |", rows[0])
        self.assertIn("| desktop | 3.0 | 50% |", text)


def timed(name, start, end, run_id=1):
    return {
        "run_id": run_id, "name": name,
        "started_at": f"2026-11-01T00:{start:02d}:00Z", "completed_at": f"2026-11-01T00:{end:02d}:00Z",
        "job_duration_s": (end - start) * 60.0,
    }


def attempt(run_id, name, conclusion, run_attempt=1, sha="a", started="2026-11-01T00:00:00Z",
            step=""):
    return {
        "event_class": "main_push", "run_id": run_id, "run_attempt": run_attempt, "sha": sha,
        "job_id": f"{run_id}-{name}-{run_attempt}", "name": name, "conclusion": conclusion,
        "started_at": started, "completed_at": "2026-11-01T00:10:00Z",
        "failed_step": step, "failed_step_kind": module.step_kind(step) if step else "",
    }


class WallBreakdownTests(unittest.TestCase):
    CREATED = "2026-11-01T00:00:00Z"

    def test_short_jobs_run_one_after_another_are_serialized(self):
        jobs = [timed("a", 0, 5), timed("b", 5, 10), timed("c", 10, 15), timed("d", 15, 20)]
        split = module.wall_breakdown(self.CREATED, jobs)
        self.assertEqual(split["bound"], "serialized")
        self.assertAlmostEqual(split["wall_s"], 1200.0)
        self.assertAlmostEqual(split["parallelism"], 1.0)
        self.assertAlmostEqual(split["last_job_start_delay_s"], 900.0)

    def test_one_long_job_beside_short_ones_bounds_the_run(self):
        # A trailing gate job that only waits on the suite must not make the run look queued.
        jobs = [timed("suite", 0, 19), timed("lint", 0, 1), timed("gate", 19, 20)]
        split = module.wall_breakdown(self.CREATED, jobs)
        self.assertEqual(split["bound"], "longest-job")
        self.assertEqual(split["longest_job"], "suite")
        self.assertEqual(split["last_job"], "gate")
        self.assertEqual(split["jobs"], 3)

    def test_jobs_without_timings_give_no_breakdown(self):
        skipped = {"name": "x", "started_at": None, "completed_at": None, "job_duration_s": ""}
        self.assertIsNone(module.wall_breakdown(self.CREATED, [skipped]))


class FailureLabelTests(unittest.TestCase):
    def labels(self, jobs):
        return {(f["run_id"], f["name"], f["run_attempt"]): f["label"]
                for f in module.classify_failures(jobs)}

    def test_failure_that_passes_in_a_later_attempt_is_passed_on_rerun(self):
        jobs = [
            attempt(1, "unit", "failure"), attempt(1, "lint", "success"),
            attempt(1, "unit", "success", run_attempt=2, started="2026-11-01T01:00:00Z"),
            # GitHub copies the job it did not rerun into the new attempt.
            attempt(1, "lint", "success", run_attempt=2),
        ]
        self.assertEqual(self.labels(jobs), {(1, "unit", 1): "passed_on_rerun"})

    def test_failure_that_passes_in_another_run_of_the_commit_is_passed_at_same_sha(self):
        jobs = [attempt(1, "unit", "failure", sha="a"), attempt(2, "unit", "success", sha="a"),
                attempt(3, "unit", "failure", sha="b"), attempt(4, "unit", "success", sha="c")]
        self.assertEqual(
            self.labels(jobs),
            {(1, "unit", 1): "passed_at_same_sha", (3, "unit", 1): "unconfirmed"},
        )

    def test_attempt_where_half_the_jobs_fail_is_common_cause_even_if_rerun_passes(self):
        names = ["a", "b", "c", "d"]
        jobs = [attempt(1, n, "failure") for n in names[:3]] + [attempt(1, "d", "success")]
        jobs += [attempt(1, n, "success", run_attempt=2, started="2026-11-01T01:00:00Z")
                 for n in names[:3]]
        self.assertEqual(set(self.labels(jobs).values()), {"common_cause"})

    def test_two_failures_among_many_jobs_are_not_common_cause(self):
        jobs = [attempt(1, "a", "failure"), attempt(1, "b", "failure")]
        jobs += [attempt(1, f"ok{i}", "success") for i in range(2)]
        self.assertEqual(set(self.labels(jobs).values()), {"unconfirmed"})

    def test_cancelled_and_skipped_jobs_are_not_failures(self):
        jobs = [attempt(1, "a", "cancelled"), attempt(1, "b", "skipped"), attempt(1, "c", "success")]
        self.assertEqual(module.classify_failures(jobs), [])

    def test_tables_count_flake_runs_first_failure_and_failed_steps(self):
        jobs = [
            attempt(1, "unit", "failure", step="Run unit tests"),
            attempt(1, "unit", "success", run_attempt=2, started="2026-11-01T01:00:00Z"),
            attempt(2, "unit", "failure", sha="b", step="Install dependencies"),
            attempt(3, "unit", "success", sha="c"),
        ]
        runs = [
            {"event_class": "main_push", "run_id": 1, "attempt": 2, "conclusion": "success",
             "created_at": "2026-11-01T00:00:00Z"},
            {"event_class": "main_push", "run_id": 2, "attempt": 1, "conclusion": "failure",
             "created_at": "2026-11-01T00:04:00Z"},
            {"event_class": "main_push", "run_id": 3, "attempt": 1, "conclusion": "success",
             "created_at": "2026-11-01T00:00:00Z"},
        ]
        events, per_job = module.reliability_tables(runs, jobs, module.classify_failures(jobs))
        event = events[0]
        self.assertEqual((event["runs"], event["ended_failed"], event["reran"]), (3, 1, 1))
        self.assertEqual(event["flake_signal_runs"], 1)
        self.assertEqual((event["passed_on_rerun"], event["unconfirmed"]), (1, 1))
        # Run 1 went red after 600 s and run 2 after 360 s.
        self.assertAlmostEqual(event["first_failure_s"], 480.0)
        row = per_job[0]
        self.assertEqual((row["job"], row["ran"]), ("unit", 4))
        self.assertEqual(dict(row["steps"]),
                         {"Run unit tests (work)": 1, "Install dependencies (setup)": 1})


class FailedTestLogTests(unittest.TestCase):
    def test_reads_summary_and_verbose_lines_once_each(self):
        log = "\n".join([
            "2026-11-13T20:32:54Z tests/test_a.py::test_one FAILED [ 34%]",
            "2026-11-13T20:32:55Z tests/test_a.py::test_two PASSED [ 35%]",
            "2026-11-13T20:36:00Z FAILED tests/test_a.py::test_one - AssertionError: boom",
            "2026-11-13T20:36:00Z ERROR tests/sub/test_b.py::TestC::test_three[case-1] - OSError",
            "2026-11-13T20:36:01Z E   ServiceError: StartService FAILED 1053:",
            "2026-11-13T20:36:02Z ##[error]Process completed with exit code 1.",
        ])
        self.assertEqual(
            module.failed_tests_from_log(log),
            ["tests/test_a.py::test_one", "tests/sub/test_b.py::TestC::test_three[case-1]"],
        )


class StepKindProofTests(unittest.TestCase):
    def test_suite_shard_and_proof_steps_are_work(self):
        self.assertEqual(module.step_kind("Run the source suite shard"), "work")
        self.assertEqual(
            module.step_kind("Prove the leased program installed as a system service"), "work")


if __name__ == "__main__":
    unittest.main()
