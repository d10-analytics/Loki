#!/usr/bin/env python3
"""Triage several repositories' GitHub Actions CI in one table.

Read-only. Runs ci_history's collection for each target and writes
`<out>/<repository>/` (the per-repository tables) plus `<out>/triage.md`:
per event, the wall-clock, whether runs are serialized or bound by their
longest job, the failure signals, and how many other runs overlapped.
It names measurements only. Which review to run next is decided from
`references/method.md` (Triage).

Overlap counts the listed runs whose creation-to-last-update interval
intersects a run's own: runs of the same workflow, and runs of the other
targets that use self-hosted runners. A rerun stretches a run's interval, so
treat overlap as a lead on contention, not a measurement of it.

Usage:
  python3 -I triage.py --target <clone>[:<workflow file>] [--target ...] --out <dir>

Without a workflow file, the target must have exactly one workflow that runs
pytest.
"""

from __future__ import annotations

import argparse
import importlib.util
import statistics as st
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location("ci_history", Path(__file__).with_name("ci_history.py"))
ci_history = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = ci_history
_spec.loader.exec_module(ci_history)


def parse_target(value: str) -> tuple[Path, str | None]:
    head, sep, tail = value.rpartition(":")
    if sep and tail.endswith((".yml", ".yaml")):
        return Path(head), tail
    return Path(value), None


def test_workflow(repo_dir: Path) -> str:
    folder = repo_dir / ".github" / "workflows"
    found = sorted(
        path.name for path in [*folder.glob("*.yml"), *folder.glob("*.yaml")]
        if "pytest" in path.read_text(encoding="utf-8", errors="replace")
    )
    if len(found) != 1:
        raise SystemExit(
            f"{repo_dir}: expected one workflow that runs pytest, found {found or 'none'}; "
            "name it as <clone>:<workflow file>"
        )
    return found[0]


def interval(run: dict) -> tuple[float, float] | None:
    start, end = ci_history.ts(run.get("createdAt")), ci_history.ts(run.get("updatedAt"))
    if start is None or end is None:
        return None
    return start.timestamp(), end.timestamp()


def overlap_count(span: tuple[float, float], others: list[tuple[float, float]]) -> int:
    """Count the intervals that intersect `span`."""
    return sum(1 for start, end in others if start < span[1] and end > span[0])


def uses_self_hosted(result: dict) -> bool:
    return any(job["tier"] != "hosted" for job in result["jobs"])


def overlaps(results: list[dict]) -> dict[tuple[str, str], tuple[float, float | None]]:
    """Median overlapping runs per (repository, event): same workflow, other self-hosted targets."""
    spans = {
        r["repo"]: {run["databaseId"]: interval(run) for run in r["listed"] if interval(run)}
        for r in results
    }
    table = {}
    for r in results:
        own = spans[r["repo"]]
        shared = [
            span for other in results
            if other["repo"] != r["repo"] and uses_self_hosted(other)
            for span in spans[other["repo"]].values()
        ]
        for cls in {run["event_class"] for run in r["runs"]}:
            same, cross = [], []
            for run in r["runs"]:
                span = own.get(run["run_id"])
                if run["event_class"] != cls or span is None:
                    continue
                same.append(overlap_count(span, [s for rid, s in own.items() if rid != run["run_id"]]))
                cross.append(overlap_count(span, shared))
            if same:
                table[(r["repo"], cls)] = (
                    st.median(same), st.median(cross) if uses_self_hosted(r) else None
                )
    return table


def render(results: list[dict]) -> str:
    over = overlaps(results)
    lines = [
        "# CI triage", "",
        "Measurements only; see each repository's `summary.md` for definitions. Wall-clock is "
        "run creation to the last job. A run is serialized when its wall-clock is more than "
        "twice its longest job. Parallelism is machine time divided by wall-clock. Flake "
        "signals are failed jobs that also passed on the same code.", "",
        "| repository | event | runs per 30 days | wall min (median / max) | serialized | "
        "longest job | longest job min | machine min | parallelism | jobs per run | "
        "overlapping runs (same workflow / other self-hosted) |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        days = r["window_days"]
        for cls in sorted({run["event_class"] for run in r["runs"]}):
            walls = [x["wall_s"] for x in r["runs"] if x["event_class"] == cls and x["wall_s"] != ""]
            rows = [b for b in r["breakdowns"] if b["event_class"] == cls]
            per_30d = f"{r['frequency'].get(cls, 0) * 30 / days:.0f}" if days else "-"
            wall = f"{st.median(walls) / 60:.0f} / {max(walls) / 60:.0f}" if walls else "-"
            same, cross = over.get((r["repo"], cls), ("-", None))
            cross = "hosted" if cross is None else cross
            if rows:
                names = [b["longest_job"] for b in rows]
                top = max(set(names), key=names.count)
                detail = (
                    f"{sum(1 for b in rows if b['bound'] == 'serialized')} of {len(rows)} | {top} "
                    f"| {st.median(b['longest_job_s'] for b in rows) / 60:.1f} "
                    f"| {st.median(b['machine_s'] for b in rows) / 60:.0f} "
                    f"| {st.median(b['parallelism'] for b in rows):.1f} "
                    f"| {st.median(b['jobs'] for b in rows):.0f}"
                )
            else:
                detail = "- | - | - | - | - | -"
            lines.append(f"| {r['repo']} | {cls} | {per_30d} | {wall} | {detail} | {same} / {cross} |")
    lines += [
        "", "## Reliability", "",
        "| repository | event | runs | ended failed | needed a rerun | runs with a flake signal | "
        "unconfirmed failures | common-cause failures | first failure min |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        for e in r["reliability_events"]:
            first = "-" if e["first_failure_s"] is None else f"{e['first_failure_s'] / 60:.1f}"
            lines.append(
                f"| {r['repo']} | {e['event_class']} | {e['runs']} | {e['ended_failed']} | {e['reran']} "
                f"| {e['flake_signal_runs']} | {e['unconfirmed']} | {e['common_cause']} | {first} |"
            )
    lines += ["", "## Least reliable jobs and tests", ""]
    for r in results:
        jobs = [j for j in r["reliability_jobs"]
                if j["passed_on_rerun"] + j["passed_at_same_sha"] + j["unconfirmed"]][:5]
        lines.append(f"**{r['repo']}** ({'private' if r['private'] else 'public'}, "
                     f"{r['reliability_runs']} runs)")
        if not jobs:
            lines += ["", "No failure outside common-cause attempts.", ""]
            continue
        lines.append("")
        for j in jobs:
            lines.append(
                f"- {j['job']}: {j['passed_on_rerun'] + j['passed_at_same_sha']} flake-signal and "
                f"{j['unconfirmed']} unconfirmed failures in {j['ran']} runs"
            )
        counts: dict[str, int] = {}
        for t in r["failed_tests"]:
            if t["label"] != "common_cause":
                counts[t["test"]] = counts.get(t["test"], 0) + 1
        for node, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:5]:
            lines.append(f"- test `{node}`: named in {n} failed job logs")
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--target", action="append", required=True,
                        help="<clone>[:<workflow file>]; repeat for each repository")
    parser.add_argument("--per-event", type=int, default=10)
    parser.add_argument("--list-limit", type=int, default=300)
    parser.add_argument("--reliability-runs", type=int, default=60)
    parser.add_argument("--failed-logs", type=int, default=30)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    results = []
    for value in args.target:
        repo_dir, workflow = parse_target(value)
        workflow = workflow or test_workflow(repo_dir)
        results.append(ci_history.collect(
            repo_dir, workflow, args.out / repo_dir.name.replace(" ", "_"), args.per_event,
            args.list_limit, args.reliability_runs, args.failed_logs,
        ))
    (args.out / "triage.md").write_text(render(results), encoding="utf-8")
    print(f"wrote {args.out / 'triage.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
