#!/usr/bin/env python3
"""Collect GitHub Actions run history for one workflow into cost tables.

Read-only: uses `gh` to list completed runs and fetch their jobs and steps.
Writes runs.csv, jobs.csv, steps.csv, never_started.csv, jobs_all_attempts.csv,
failures.csv, failed_tests.csv and summary.md.

Cost classes: hosted billed minutes (per-job minute rounding times the OS
multiplier), heavy-slot seconds, light-runner seconds, and wall-clock from run
creation to the last job completing. Machine time is the sum of job durations.
The monthly portfolio multiplies each event's median machine time by its run
frequency over the listed window, scaled to 30 days. The setup/work split is a
step-name heuristic; steps.csv is the ground truth.

Wall-clock breakdown: for each first-attempt successful run, wall-clock is
compared with the longest job. A run is "serialized" when its wall-clock is
more than twice its longest job: jobs ran one after another, because runner
slots were short or `needs:` chains ordered them. Otherwise it is
"longest-job" bound: one job sets the wall-clock. Parallelism is machine time
divided by wall-clock, the average number of jobs running at once.

Reliability: over the latest --reliability-runs runs, every attempt's jobs are
read. Each failed job gets one label: common_cause (at least half the jobs of
that attempt failed), passed_on_rerun (the same job passed in a later attempt
of the same run), passed_at_same_sha (it passed in another run of the same
commit), or unconfirmed. The two "passed" labels are flake signals, not
verdicts: the code was identical when the job passed. Failed test ids are read
from the failed jobs' logs.

Usage:
  python3 -I ci_history.py --repo-dir <clone> --workflow tests.yml \
      --per-event 10 --out <dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics as st
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

HOSTED_MULTIPLIER = {"linux": 1, "windows": 2, "macos": 10}
SETUP_STEP = re.compile(
    r"checkout|lfs|set ?up python|setup-python|virtualenv|venv|install|"
    r"dependenc|cache|tmpfs|scratch",
    re.IGNORECASE,
)
# A step is setup when its leading verb is a setup verb. Keywords later in the
# name do not count: "Verify package and installed service" runs the suite.
SETUP_LEAD = re.compile(
    r"^\s*(run\s+)?(actions/)?(checkout|check ?out|set ?up|setup|install|cache|"
    r"restore|create|prepare|fetch|configure|filter|git lfs|lfs|mount)\b",
    re.IGNORECASE,
)
WORK_STEP = re.compile(
    r"pytest|test|suite|shard|proof|prove|lint|ruff|mypy|type check|build|verify|assert|check",
    re.IGNORECASE,
)
RUNNER_OVERHEAD = {"set up job", "complete job"}
ANNOTATION_CAP = 40
GH_TRANSIENT = re.compile(r"HTTP 50[0234]|timeout|connection reset", re.IGNORECASE)
GH_RETRY_PAUSES_S = (2, 8, 20)
# GitHub answers HTTP 502 for 100 jobs per page when a run has several attempts.
JOBS_PAGE = 30
FAILED = {"failure", "timed_out"}
FLAKE_LABELS = ("passed_on_rerun", "passed_at_same_sha")
MASS_FAILURE_MIN_JOBS = 3
# pytest names a failed test as "FAILED <id> - reason" in its summary and as
# "<id> FAILED [ 34%]" in verbose progress.
FAILED_TEST = re.compile(
    r"\b(?:FAILED|ERROR) (\S+?\.py(?:::[^\s:]+)+)|(\S+?\.py(?:::[^\s:]+)+) (?:FAILED|ERROR)\b"
)


def gh(args: list[str], repo_dir: Path, tolerate: bool = False) -> str | None:
    for pause in (*GH_RETRY_PAUSES_S, None):
        result = subprocess.run(
            ["gh", *args], cwd=repo_dir, capture_output=True, text=True, check=False,
            errors="replace",
        )
        if result.returncode == 0 or pause is None or not GH_TRANSIENT.search(result.stderr):
            break
        time.sleep(pause)
    if result.returncode != 0:
        if tolerate:
            return None
        raise SystemExit(f"gh {' '.join(args)} failed: {result.stderr.strip()}")
    return result.stdout


def ts(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def seconds(start: str | None, end: str | None) -> float | None:
    a, b = ts(start), ts(end)
    if a is None or b is None:
        return None
    return max(0.0, (b - a).total_seconds())


def event_class(run: dict, default_branch: str) -> str:
    event = run["event"]
    if event == "push":
        return "main_push" if run["headBranch"] == default_branch else "feature_push"
    if event == "workflow_dispatch":
        return "dispatch"
    return event


def classify_runner(labels: list[str]) -> tuple[str, str]:
    lowered = [label.lower() for label in labels]
    if "self-hosted" in lowered:
        if "ci-heavy" in lowered:
            return "heavy", "linux"
        if "ci-light" in lowered:
            return "light", "linux"
        return "self-hosted-other", "linux"
    joined = " ".join(lowered)
    if "windows" in joined:
        return "hosted", "windows"
    if "macos" in joined:
        return "hosted", "macos"
    return "hosted", "linux"


def step_kind(name: str) -> str:
    lowered = name.strip().lower()
    if lowered in RUNNER_OVERHEAD or lowered.startswith("post "):
        return "overhead"
    runs_work = re.search(r"\band\s+(run|test|check|verify|prove)\b|\brun\s+pytest\b", name, re.I)
    if SETUP_LEAD.search(name) and not runs_work:
        return "setup"
    if WORK_STEP.search(name):
        return "work"
    if SETUP_STEP.search(name):
        return "setup"
    return "other"


def event_frequency(listed: list[dict], default_branch: str) -> tuple[dict[str, int], float | None]:
    """Count completed, non-skipped runs per event class over the listed window.

    Returns the counts and the window length in days, from the oldest to the
    newest listed run, or None when fewer than two runs were listed.
    """
    counts: dict[str, int] = defaultdict(int)
    created = []
    for run in listed:
        created.append(ts(run["createdAt"]))
        if run["status"] == "completed" and run["conclusion"] != "skipped":
            counts[event_class(run, default_branch)] += 1
    created = [c for c in created if c is not None]
    if len(created) < 2:
        return dict(counts), None
    return dict(counts), (max(created) - min(created)).total_seconds() / 86400


def monthly_portfolio(
    counts: dict[str, int], window_days: float | None, runs: list[dict], jobs: list[dict]
) -> tuple[list[dict], list[dict]]:
    """Project machine time per 30 days, per event and per (event, job).

    Per event: runs per 30 days times the median machine seconds of a sampled
    run. Per job: its median duration times the share of sampled runs of that
    event in which it ran, times the event's runs per 30 days.
    """
    if not window_days:
        return [], []
    by_run: dict[int, list[dict]] = defaultdict(list)
    for job in jobs:
        by_run[job["run_id"]].append(job)
    events, lanes = [], []
    for cls in sorted({r["event_class"] for r in runs}):
        cls_runs = [r for r in runs if r["event_class"] == cls]
        per_30d = counts.get(cls, 0) * 30 / window_days
        machine = [
            sum(j["job_duration_s"] for j in by_run[r["run_id"]] if j["job_duration_s"] != "")
            for r in cls_runs
        ]
        median_s = st.median(machine) if machine else 0.0
        events.append({
            "event_class": cls, "runs_per_30d": per_30d,
            "machine_s_per_run": median_s, "machine_h_per_30d": per_30d * median_s / 3600,
        })
        durations: dict[str, list[float]] = defaultdict(list)
        for r in cls_runs:
            for j in by_run[r["run_id"]]:
                if j["job_duration_s"] != "":
                    durations[j["name"]].append(j["job_duration_s"])
        for name, values in durations.items():
            share = len(values) / len(cls_runs)
            lanes.append({
                "event_class": cls, "job": name,
                "machine_h_per_30d": per_30d * share * st.median(values) / 3600,
            })
    return events, lanes


def wall_breakdown(run_created: str, jobs: list[dict]) -> dict | None:
    """Compare one run's wall-clock with its longest job.

    `jobs` are the run's job rows. Returns None when no job has timings.
    """
    timed = [
        j for j in jobs
        if j.get("started_at") and j.get("completed_at") and j["job_duration_s"] != ""
    ]
    if not timed:
        return None
    last = max(timed, key=lambda j: ts(j["completed_at"]))
    longest = max(timed, key=lambda j: j["job_duration_s"])
    wall = seconds(run_created, last["completed_at"]) or 0.0
    machine = sum(j["job_duration_s"] for j in timed)
    return {
        "wall_s": wall,
        "longest_job": longest["name"],
        "longest_job_s": longest["job_duration_s"],
        "last_job": last["name"],
        "last_job_start_delay_s": seconds(run_created, last["started_at"]) or 0.0,
        "machine_s": machine,
        "jobs": len(timed),
        "parallelism": machine / wall if wall else 0.0,
        "bound": "serialized" if wall > 2 * longest["job_duration_s"] else "longest-job",
    }


def _distinct(jobs: list[dict]) -> list[dict]:
    """Drop the copies GitHub carries into a later attempt for jobs it did not rerun."""
    seen, out = set(), []
    for job in sorted(jobs, key=lambda j: j["run_attempt"] or 0):
        key = (job["run_id"], job["name"], job.get("started_at"))
        if key not in seen:
            seen.add(key)
            out.append(job)
    return out


def classify_failures(jobs: list[dict]) -> list[dict]:
    """Label every failed job across all attempts of the given runs.

    Each failure gets the first label that applies: common_cause,
    passed_on_rerun, passed_at_same_sha, unconfirmed.
    """
    ran = [j for j in _distinct(jobs) if j["conclusion"] in FAILED or j["conclusion"] == "success"]
    by_attempt: dict[tuple, list[dict]] = defaultdict(list)
    pass_attempts: dict[tuple, list[int]] = defaultdict(list)
    pass_runs: dict[tuple, set] = defaultdict(set)
    for job in ran:
        by_attempt[(job["run_id"], job["run_attempt"])].append(job)
        if job["conclusion"] == "success":
            pass_attempts[(job["run_id"], job["name"])].append(job["run_attempt"] or 0)
            pass_runs[(job["sha"], job["name"])].add(job["run_id"])
    mass = set()
    for key, rows in by_attempt.items():
        failed = sum(1 for r in rows if r["conclusion"] in FAILED)
        if failed >= MASS_FAILURE_MIN_JOBS and 2 * failed >= len(rows):
            mass.add(key)
    failures = []
    for job in ran:
        if job["conclusion"] not in FAILED:
            continue
        attempt = job["run_attempt"] or 0
        if (job["run_id"], job["run_attempt"]) in mass:
            label = "common_cause"
        elif any(a > attempt for a in pass_attempts[(job["run_id"], job["name"])]):
            label = "passed_on_rerun"
        elif pass_runs[(job["sha"], job["name"])] - {job["run_id"]}:
            label = "passed_at_same_sha"
        else:
            label = "unconfirmed"
        failures.append({
            "event_class": job["event_class"], "run_id": job["run_id"], "run_attempt": attempt,
            "sha": job["sha"], "job_id": job["job_id"], "name": job["name"], "label": label,
            "failed_step": job.get("failed_step", ""),
            "failed_step_kind": job.get("failed_step_kind", ""),
            "completed_at": job.get("completed_at"),
        })
    return failures


def reliability_tables(
    runs: list[dict], jobs: list[dict], failures: list[dict]
) -> tuple[list[dict], list[dict]]:
    """Summarize failures per event and per job.

    Per event: runs, runs that ended failed, runs needing more than one
    attempt, runs with a flake-signal failure, failures per label, and the
    median seconds from run creation to the first failed job of attempt 1.
    Per job: times it ran, failures per label, and its failed steps.
    """
    created = {r["run_id"]: r["created_at"] for r in runs}
    events = []
    for cls in sorted({r["event_class"] for r in runs}):
        cls_runs = [r for r in runs if r["event_class"] == cls]
        cls_fail = [f for f in failures if f["event_class"] == cls]
        first_red: dict[int, float] = {}
        for f in cls_fail:
            if f["run_attempt"] > 1:
                continue
            gap = seconds(created.get(f["run_id"]), f["completed_at"])
            if gap is not None:
                first_red[f["run_id"]] = min(gap, first_red.get(f["run_id"], gap))
        row = {
            "event_class": cls, "runs": len(cls_runs),
            "ended_failed": sum(1 for r in cls_runs if r["conclusion"] in FAILED),
            "reran": sum(1 for r in cls_runs if (r["attempt"] or 1) > 1),
            "flake_signal_runs": len({f["run_id"] for f in cls_fail if f["label"] in FLAKE_LABELS}),
            "first_failure_s": st.median(first_red.values()) if first_red else None,
        }
        for label in ("common_cause", *FLAKE_LABELS, "unconfirmed"):
            row[label] = sum(1 for f in cls_fail if f["label"] == label)
        events.append(row)
    ran_count: dict[str, int] = defaultdict(int)
    for job in _distinct(jobs):
        if job["conclusion"] in FAILED or job["conclusion"] == "success":
            ran_count[job["name"]] += 1
    per_job: dict[str, dict] = {}
    for f in failures:
        row = per_job.setdefault(f["name"], {
            "job": f["name"], "ran": ran_count[f["name"]], "common_cause": 0,
            "passed_on_rerun": 0, "passed_at_same_sha": 0, "unconfirmed": 0, "steps": defaultdict(int),
        })
        row[f["label"]] += 1
        if f["failed_step"]:
            row["steps"][f"{f['failed_step']} ({f['failed_step_kind']})"] += 1
    ranked = sorted(
        per_job.values(),
        key=lambda r: (-(r["passed_on_rerun"] + r["passed_at_same_sha"]), -r["unconfirmed"], r["job"]),
    )
    return events, ranked


def failed_tests_from_log(text: str) -> list[str]:
    """Return the distinct test ids named on pytest FAILED or ERROR lines of a job log."""
    found: list[str] = []
    for match in FAILED_TEST.finditer(text):
        node = (match.group(1) or match.group(2)).rstrip(",.")
        if node not in found:
            found.append(node)
    return found


def parse_jobs(run: dict, cls: str, api_jobs: list[dict]) -> tuple[list[dict], list[dict]]:
    """Turn one run's API jobs (every attempt) into job rows and step rows."""
    latest = max((job.get("run_attempt") or 1 for job in api_jobs), default=1)
    job_rows, step_rows = [], []
    for job in api_jobs:
        tier, os_name = classify_runner(job.get("labels") or [])
        steps = job.get("steps") or []
        ran = job["conclusion"] != "skipped" and bool(job.get("runner_name"))
        never_started = (
            job["conclusion"] not in ("skipped", "success")
            and not job.get("runner_name")
            and not steps
        )
        duration = seconds(job.get("started_at"), job.get("completed_at")) if ran else None
        kinds: dict[str, float] = defaultdict(float)
        failed_step = ""
        for step in steps:
            dur = seconds(step.get("started_at"), step.get("completed_at")) or 0.0
            kind = step_kind(step["name"])
            kinds[kind] += dur
            if not failed_step and step.get("conclusion") in FAILED:
                failed_step = step["name"]
            step_rows.append({
                "event_class": cls, "run_id": run["databaseId"], "job_id": job["id"],
                "run_attempt": job.get("run_attempt"),
                "job_name": job["name"], "step_number": step.get("number"),
                "step_name": step["name"], "kind": kind,
                "conclusion": step.get("conclusion"), "duration_s": round(dur, 1),
            })
        billed = 0
        if ran and tier == "hosted" and duration is not None:
            billed = math.ceil(duration / 60) * HOSTED_MULTIPLIER[os_name]
        job_rows.append({
            "event_class": cls, "run_id": run["databaseId"], "sha": run["headSha"],
            "run_attempt": job.get("run_attempt"), "job_id": job["id"],
            "name": job["name"], "conclusion": job["conclusion"],
            "runner_name": job.get("runner_name") or "",
            "labels": "|".join(job.get("labels") or []), "tier": tier, "os": os_name,
            "created_at": job.get("created_at"), "started_at": job.get("started_at"),
            "completed_at": job.get("completed_at"),
            "queue_wait_s": _r(seconds(job.get("created_at"), job.get("started_at")) if ran else None),
            "job_duration_s": _r(duration),
            "overhead_s": _r(kinds["overhead"]), "setup_s": _r(kinds["setup"]),
            "work_s": _r(kinds["work"]), "other_s": _r(kinds["other"]),
            "hosted_billed_min": billed, "never_started": int(never_started),
            "failed_step": failed_step,
            "failed_step_kind": step_kind(failed_step) if failed_step else "",
            "latest_attempt": int((job.get("run_attempt") or 1) == latest),
        })
    return job_rows, step_rows


def collect(
    repo_dir: Path, workflow: str, out: Path, per_event: int = 10, list_limit: int = 300,
    reliability_runs: int = 60, failed_logs: int = 30,
) -> dict:
    """Collect one workflow's history, write the tables, and return the summary data."""
    out.mkdir(parents=True, exist_ok=True)
    meta = json.loads(gh(["repo", "view", "--json", "nameWithOwner,defaultBranchRef,isPrivate"], repo_dir))
    repo = meta["nameWithOwner"]
    default_branch = meta["defaultBranchRef"]["name"]

    listed = json.loads(
        gh(
            [
                "run", "list", "--workflow", workflow, "--limit", str(list_limit),
                "--json", "databaseId,event,headBranch,headSha,status,conclusion,createdAt,updatedAt,attempt",
            ],
            repo_dir,
        )
    )
    sampled: dict[str, list[dict]] = defaultdict(list)
    reliability_sample: list[dict] = []
    skipped_runs = 0
    for run in listed:
        if run["status"] != "completed":
            continue
        if run["conclusion"] == "skipped":
            skipped_runs += 1
            continue
        cls = event_class(run, default_branch)
        if len(sampled[cls]) < per_event:
            sampled[cls].append(run)
        if len(reliability_sample) < reliability_runs:
            reliability_sample.append(run)

    fetched: dict[int, tuple[list[dict], list[dict]]] = {}

    def rows_for(run: dict, cls: str) -> tuple[list[dict], list[dict]]:
        if run["databaseId"] not in fetched:
            raw = gh(
                ["api", "--paginate",
                 f"repos/{repo}/actions/runs/{run['databaseId']}/jobs?per_page={JOBS_PAGE}&filter=all"],
                repo_dir,
            )
            api_jobs = [job for page in _json_pages(raw) for job in page["jobs"]]
            fetched[run["databaseId"]] = parse_jobs(run, cls, api_jobs)
        return fetched[run["databaseId"]]

    run_rows, job_rows, step_rows, never_rows, breakdowns = [], [], [], [], []
    annotations_fetched = 0
    for cls, runs in sampled.items():
        for run in runs:
            all_jobs, all_steps = rows_for(run, cls)
            jobs = [j for j in all_jobs if j["latest_attempt"]]
            latest_ids = {j["job_id"] for j in jobs}
            job_rows += jobs
            step_rows += [s for s in all_steps if s["job_id"] in latest_ids]
            ends = [ts(j["completed_at"]) for j in jobs if j["job_duration_s"] != "" and j["completed_at"]]
            wall = (max(ends) - ts(run["createdAt"])).total_seconds() if ends else None
            for job in jobs:
                if not job["never_started"]:
                    continue
                reason = ""
                if annotations_fetched < ANNOTATION_CAP:
                    annotations_fetched += 1
                    notes = json.loads(
                        gh(["api", f"repos/{repo}/check-runs/{job['job_id']}/annotations"], repo_dir) or "[]"
                    )
                    reason = " / ".join(n.get("message", "") for n in notes)[:500]
                never_rows.append({
                    "event_class": cls, "run_id": run["databaseId"], "job_id": job["job_id"],
                    "name": job["name"], "tier": job["tier"], "os": job["os"],
                    "conclusion": job["conclusion"], "reason": reason,
                })
            run_rows.append({
                "event_class": cls, "run_id": run["databaseId"], "branch": run["headBranch"],
                "sha": run["headSha"], "attempt": run.get("attempt"), "conclusion": run["conclusion"],
                "created_at": run["createdAt"], "wall_s": _r(wall),
            })
            if run["conclusion"] == "success" and (run.get("attempt") or 1) == 1:
                split = wall_breakdown(run["createdAt"], jobs)
                if split:
                    breakdowns.append({"event_class": cls, "run_id": run["databaseId"], **split})

    rel_runs, rel_jobs = [], []
    for run in reliability_sample:
        cls = event_class(run, default_branch)
        rel_jobs += rows_for(run, cls)[0]
        rel_runs.append({
            "event_class": cls, "run_id": run["databaseId"], "sha": run["headSha"],
            "attempt": run.get("attempt"), "conclusion": run["conclusion"],
            "created_at": run["createdAt"],
        })
    failures = classify_failures(rel_jobs)
    rel_events, rel_per_job = reliability_tables(rel_runs, rel_jobs, failures)
    stamps = [ts(r["created_at"]) for r in rel_runs]
    rel_days = (max(stamps) - min(stamps)).total_seconds() / 86400 if len(stamps) > 1 else None

    test_rows = []
    order = {"passed_on_rerun": 0, "passed_at_same_sha": 1, "unconfirmed": 2, "common_cause": 3}
    logs_unavailable = 0
    for failure in sorted(failures, key=lambda f: order[f["label"]])[:failed_logs]:
        log = gh(["api", "--allow-escape-sequences", f"repos/{repo}/actions/jobs/{failure['job_id']}/logs"],
                 repo_dir, tolerate=True)
        if log is None:
            logs_unavailable += 1
            continue
        for node in failed_tests_from_log(log):
            test_rows.append({
                "test": node, "job": failure["name"], "label": failure["label"],
                "run_id": failure["run_id"], "run_attempt": failure["run_attempt"],
            })

    _write(out / "runs.csv", run_rows)
    _write(out / "jobs.csv", job_rows)
    _write(out / "steps.csv", step_rows)
    _write(out / "never_started.csv", never_rows,
           ["event_class", "run_id", "job_id", "name", "tier", "os", "conclusion", "reason"])
    _write(out / "jobs_all_attempts.csv", rel_jobs)
    _write(out / "failures.csv", failures,
           ["event_class", "run_id", "run_attempt", "sha", "job_id", "name", "label",
            "failed_step", "failed_step_kind", "completed_at"])
    _write(out / "failed_tests.csv", test_rows, ["test", "job", "label", "run_id", "run_attempt"])
    counts, window_days = event_frequency(listed, default_branch)
    portfolio = monthly_portfolio(counts, window_days, run_rows, job_rows)
    walls = {
        cls: st.median([r["wall_s"] for r in run_rows if r["event_class"] == cls and r["wall_s"] != ""] or [0])
        for cls in {r["event_class"] for r in run_rows}
    }
    logs_read = min(failed_logs, len(failures)) - logs_unavailable
    (out / "summary.md").write_text(
        _summary(repo, workflow, run_rows, job_rows, never_rows, skipped_runs)
        + _breakdown_summary(breakdowns)
        + _reliability_summary(len(rel_runs), rel_days, rel_events, rel_per_job, test_rows,
                               logs_read, logs_unavailable, walls)
        + _portfolio_summary(len(listed), window_days, *portfolio),
        encoding="utf-8",
    )
    print(f"wrote {len(run_rows)} runs, {len(job_rows)} jobs, {len(never_rows)} never-started, "
          f"{len(failures)} failures to {out}")
    return {
        "repo": repo, "private": meta["isPrivate"], "workflow": workflow, "listed": listed,
        "runs": run_rows, "jobs": job_rows, "breakdowns": breakdowns, "walls": walls,
        "frequency": counts, "window_days": window_days,
        "reliability_runs": len(rel_runs), "reliability_days": rel_days,
        "reliability_events": rel_events, "reliability_jobs": rel_per_job,
        "failed_tests": test_rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo-dir", type=Path, required=True)
    parser.add_argument("--workflow", required=True, help="workflow file name, e.g. tests.yml")
    parser.add_argument("--per-event", type=int, default=10)
    parser.add_argument("--list-limit", type=int, default=300)
    parser.add_argument("--reliability-runs", type=int, default=60,
                        help="latest completed runs whose every attempt is read for failures")
    parser.add_argument("--failed-logs", type=int, default=30,
                        help="failed job logs to read for test ids, flake signals first")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    collect(args.repo_dir, args.workflow, args.out, args.per_event, args.list_limit,
            args.reliability_runs, args.failed_logs)
    return 0


def _json_pages(raw: str) -> list[dict]:
    decoder = json.JSONDecoder()
    pages, index = [], 0
    raw = raw.strip()
    while index < len(raw):
        page, index = decoder.raw_decode(raw, index)
        pages.append(page)
        while index < len(raw) and raw[index].isspace():
            index += 1
    return pages


def _r(value: float | None) -> float | str:
    return "" if value is None else round(value, 1)


def _write(path: Path, rows: list[dict], header: list[str] | None = None) -> None:
    fields = header or (list(rows[0].keys()) if rows else [])
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _med(values: list[float]) -> str:
    return f"{st.median(values):.0f}" if values else "-"


def _summary(repo, workflow, runs, jobs, never, skipped_runs) -> str:
    lines = [f"# CI history: {repo} `{workflow}`", ""]
    lines.append(f"Completed runs sampled: {len(runs)}; all-skipped runs excluded: {skipped_runs}.")
    lines.append("Setup/work split is a step-name heuristic; check steps.csv for jobs that matter.")
    lines += ["", "## Per event", "",
              "| event | runs | wall median s | wall max s | hosted billed min (median/run) "
              "| heavy s (median/run) | light s (median/run) | never-started jobs |",
              "|---|---|---|---|---|---|---|---|"]
    by_run_jobs: dict[int, list[dict]] = defaultdict(list)
    for job in jobs:
        by_run_jobs[job["run_id"]].append(job)
    for cls in sorted({r["event_class"] for r in runs}):
        cls_runs = [r for r in runs if r["event_class"] == cls]
        walls = [r["wall_s"] for r in cls_runs if r["wall_s"] != ""]
        billed, heavy, light = [], [], []
        for r in cls_runs:
            rj = by_run_jobs[r["run_id"]]
            billed.append(sum(j["hosted_billed_min"] for j in rj))
            heavy.append(sum(j["job_duration_s"] or 0 for j in rj if j["tier"] == "heavy"))
            light.append(sum(j["job_duration_s"] or 0 for j in rj if j["tier"] == "light"))
        ns = sum(1 for n in never if n["event_class"] == cls)
        lines.append(
            f"| {cls} | {len(cls_runs)} | {_med(walls)} | {max(walls) if walls else '-'} "
            f"| {_med(billed)} | {_med(heavy)} | {_med(light)} | {ns} |"
        )
    lines += ["", "## Per job (median seconds over runs where the job ran)", "",
              "| event | job | tier/os | n | duration | queue | setup | work | other | hosted billed min |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for job in jobs:
        if job["job_duration_s"] != "":
            grouped[(job["event_class"], job["name"])].append(job)
    for (cls, name), rows in sorted(grouped.items()):
        def col(key):
            return _med([r[key] for r in rows if r[key] != ""])
        lines.append(
            f"| {cls} | {name} | {rows[0]['tier']}/{rows[0]['os']} | {len(rows)} | {col('job_duration_s')} "
            f"| {col('queue_wait_s')} | {col('setup_s')} | {col('work_s')} | {col('other_s')} "
            f"| {_med([r['hosted_billed_min'] for r in rows])} |"
        )
    if never:
        reasons = sorted({n["reason"] for n in never if n["reason"]})
        lines += ["", "## Jobs GitHub never started", "",
                  f"{len(never)} jobs across {len({n['run_id'] for n in never})} runs.", ""]
        lines += [f"- Reason seen: {reason}" for reason in reasons] or ["- No annotation reason retrieved."]
    return "\n".join(lines) + "\n"


def _breakdown_summary(breakdowns: list[dict]) -> str:
    lines = ["", "## Wall-clock breakdown (first-attempt successful runs)", "",
             "A run is serialized when its wall-clock is more than twice its longest job: jobs "
             "ran one after another, on too few runner slots or behind `needs:` chains. "
             "Otherwise the longest job sets the wall-clock. Parallelism is machine time "
             "divided by wall-clock. Start delay is run creation to the start of the job that "
             "finished last.", ""]
    if not breakdowns:
        return "\n".join(lines + ["No first-attempt successful run in the sample."]) + "\n"
    lines += ["| event | runs | serialized | wall s | longest job (most often) | longest job s | "
              "machine s | parallelism | jobs per run | last job start delay s |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for cls in sorted({b["event_class"] for b in breakdowns}):
        rows = [b for b in breakdowns if b["event_class"] == cls]
        names = [b["longest_job"] for b in rows]
        top = max(set(names), key=names.count)
        serialized = sum(1 for b in rows if b["bound"] == "serialized")
        lines.append(
            f"| {cls} | {len(rows)} | {serialized} of {len(rows)} | {_med([b['wall_s'] for b in rows])} "
            f"| {top} ({names.count(top)}) | {_med([b['longest_job_s'] for b in rows])} "
            f"| {_med([b['machine_s'] for b in rows])} "
            f"| {st.median(b['parallelism'] for b in rows):.1f} | {_med([b['jobs'] for b in rows])} "
            f"| {_med([b['last_job_start_delay_s'] for b in rows])} |"
        )
    return "\n".join(lines) + "\n"


def _reliability_summary(sampled, days, events, per_job, tests, logs_read, logs_unavailable, walls) -> str:
    lines = ["", "## Reliability", "",
             f"Latest {sampled} completed runs, every attempt"
             + (f", over {days:.1f} days." if days else ".")
             + " Labels are signals for a reviewer, not verdicts: passed_on_rerun and "
             "passed_at_same_sha mean the same code also passed; common_cause means at least "
             "half the jobs of one attempt failed together; unconfirmed has no passing "
             "counterpart and may be a real regression.", "",
             "| event | runs | ended failed | needed a rerun | runs with a flake signal | "
             "wall h lost per 30 days | common cause | passed on rerun | passed at same SHA | "
             "unconfirmed | first failure s |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for e in events:
        lost = "-"
        if days:
            lost = f"{e['flake_signal_runs'] * 30 / days * walls.get(e['event_class'], 0) / 3600:.1f}"
        first = "-" if e["first_failure_s"] is None else f"{e['first_failure_s']:.0f}"
        lines.append(
            f"| {e['event_class']} | {e['runs']} | {e['ended_failed']} | {e['reran']} "
            f"| {e['flake_signal_runs']} | {lost} | {e['common_cause']} | {e['passed_on_rerun']} "
            f"| {e['passed_at_same_sha']} | {e['unconfirmed']} | {first} |"
        )
    lines += ["", "Wall hours lost assumes each flake-signal run is repeated once at the event's "
              "median wall-clock."]
    if per_job:
        lines += ["", "| job | ran | passed on rerun | passed at same SHA | unconfirmed | "
                  "common cause | failed steps |", "|---|---|---|---|---|---|---|"]
        for row in per_job:
            steps = "; ".join(f"{name} x{n}" for name, n in sorted(row["steps"].items(), key=lambda kv: -kv[1]))
            lines.append(
                f"| {row['job']} | {row['ran']} | {row['passed_on_rerun']} | {row['passed_at_same_sha']} "
                f"| {row['unconfirmed']} | {row['common_cause']} | {steps or '-'} |"
            )
    else:
        lines += ["", "No failed job in the sample."]
    lines += ["", f"Failed job logs read: {logs_read}; unavailable: {logs_unavailable}."]
    if tests:
        counts: dict[str, dict] = {}
        for t in tests:
            row = counts.setdefault(t["test"], {"n": 0, "labels": defaultdict(int), "jobs": set()})
            row["n"] += 1
            row["labels"][t["label"]] += 1
            row["jobs"].add(t["job"])
        lines += ["", "| failed test | failures | labels | jobs |", "|---|---|---|---|"]
        for node, row in sorted(counts.items(), key=lambda kv: (-kv[1]["n"], kv[0])):
            labels = ", ".join(f"{k} x{v}" for k, v in sorted(row["labels"].items()))
            lines.append(f"| `{node}` | {row['n']} | {labels} | {', '.join(sorted(row['jobs']))} |")
    return "\n".join(lines) + "\n"


def _portfolio_summary(listed: int, window_days, events, lanes) -> str:
    lines = ["", "## Monthly portfolio (machine time per 30 days)", ""]
    if not window_days:
        return "\n".join(lines + ["Fewer than two runs listed; no frequency available."]) + "\n"
    lines.append(
        f"Frequency from {listed} listed runs over {window_days:.1f} days, scaled to 30 days. "
        "Machine time is the sum of job durations and excludes queue time."
    )
    if window_days < 7:
        lines.append("Window under 7 days: raise --list-limit before relying on these figures.")
    total = sum(e["machine_h_per_30d"] for e in events) or 1.0
    lines += ["", "| event | runs per 30 days | machine min per run (median) | machine h per 30 days | share |",
              "|---|---|---|---|---|"]
    for e in sorted(events, key=lambda e: -e["machine_h_per_30d"]):
        lines.append(
            f"| {e['event_class']} | {e['runs_per_30d']:.0f} | {e['machine_s_per_run'] / 60:.1f} "
            f"| {e['machine_h_per_30d']:.1f} | {e['machine_h_per_30d'] / total:.0%} |"
        )
    lines.append(f"| total | | | {total:.1f} | 100% |")
    per_job: dict[str, float] = defaultdict(float)
    for lane in lanes:
        per_job[lane["job"]] += lane["machine_h_per_30d"]
    lines += ["", "| job (all events) | machine h per 30 days | share |", "|---|---|---|"]
    for name, hours in sorted(per_job.items(), key=lambda item: -item[1]):
        lines.append(f"| {name} | {hours:.1f} | {hours / total:.0%} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.exit(main())
