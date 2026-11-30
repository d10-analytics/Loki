#!/usr/bin/env python3
"""Expand a GitHub Actions workflow into its concrete jobs.

Read-only. For every job: trigger conditions (`if:`), `needs:`, runner tier,
timeout, matrix expansion, install commands and pytest commands. Writes
job_graph.json and job_graph.md. Expressions are reported verbatim, not
evaluated; the reviewer decides which events start which jobs.

Usage:
  python3 -I job_graph.py <workflow.yml> [<workflow.yml> ...] --out <dir>
"""

from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from pathlib import Path

import yaml

INSTALL = re.compile(r"pip install|uv pip|uv sync|conda (install|env)|poetry install|npm (ci|install)")
PYTEST = re.compile(r"pytest")


def tier_of(runs_on) -> str:
    text = json.dumps(runs_on).lower()
    if "${{" in text and ("ci-heavy" in text and "ci-light" in text):
        return "matrix-dependent(light|heavy)"
    if "ci-heavy" in text:
        return "heavy"
    if "ci-light" in text:
        return "light"
    if "self-hosted" in text:
        return "self-hosted-other"
    if "windows" in text:
        return "hosted-windows"
    if "macos" in text:
        return "hosted-macos"
    if "${{" in text:
        return f"expression: {runs_on}"
    return "hosted-linux"


def expand_matrix(strategy: dict | None) -> list[dict]:
    if not strategy or "matrix" not in strategy:
        return [{}]
    matrix = strategy["matrix"]
    if isinstance(matrix, str):
        return [{"<dynamic matrix>": matrix}]
    axes = {k: v for k, v in matrix.items() if k not in ("include", "exclude")}
    combos: list[dict] = []
    if axes:
        if any(not isinstance(v, list) for v in axes.values()):
            return [{"<dynamic axis>": json.dumps(axes)}]
        keys = list(axes)
        combos = [dict(zip(keys, values)) for values in itertools.product(*(axes[k] for k in keys))]
    for exclude in matrix.get("exclude") or []:
        combos = [c for c in combos if not all(c.get(k) == v for k, v in exclude.items())]
    # An include extends every original axis combination it does not
    # contradict; otherwise it is a new combination of its own.
    originals = list(combos)
    added: list[dict] = []
    for include in matrix.get("include") or []:
        matched = False
        for combo in originals:
            if all(include[k] == combo[k] for k in axes if k in include):
                combo.update({k: v for k, v in include.items() if k not in axes})
                matched = True
        if not matched:
            added.append(dict(include))
    return (originals + added) or [{}]


def run_lines(steps: list[dict], pattern: re.Pattern) -> list[str]:
    found = []
    for step in steps or []:
        run = step.get("run")
        if not isinstance(run, str):
            continue
        for line in run.splitlines():
            if pattern.search(line):
                found.append(line.strip())
    return found


def describe(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    triggers = data.get("on", data.get(True))
    jobs = []
    for job_id, job in (data.get("jobs") or {}).items():
        combos = expand_matrix(job.get("strategy"))
        steps = job.get("steps") or []
        jobs.append({
            "id": job_id,
            "name": job.get("name", job_id),
            "if": job.get("if"),
            "needs": job.get("needs"),
            "runs_on": job.get("runs-on"),
            "tier": tier_of(job.get("runs-on")),
            "timeout_minutes": job.get("timeout-minutes"),
            "uses": job.get("uses"),
            "matrix_count": len(combos),
            "matrix": combos if combos != [{}] else [],
            "step_count": len(steps),
            "install_commands": run_lines(steps, INSTALL),
            "pytest_commands": run_lines(steps, PYTEST),
            "env": job.get("env"),
        })
    return {
        "workflow": str(path),
        "triggers": triggers,
        "concurrency": data.get("concurrency"),
        "job_definitions": len(jobs),
        "expanded_jobs": sum(j["matrix_count"] for j in jobs),
        "workflow_lines": len(path.read_text(encoding="utf-8").splitlines()),
        "jobs": jobs,
    }


def markdown(graphs: list[dict]) -> str:
    out = []
    for graph in graphs:
        out += [f"# Job graph: `{graph['workflow']}`", "",
                f"- Lines: {graph['workflow_lines']}; job definitions: {graph['job_definitions']}; "
                f"expanded jobs if every condition holds: {graph['expanded_jobs']}",
                f"- Triggers: `{json.dumps(graph['triggers'])}`",
                f"- Concurrency: `{json.dumps(graph['concurrency'])}`", "",
                "| job | tier | matrix | timeout | needs | if | installs | pytest |",
                "|---|---|---|---|---|---|---|---|"]
        for job in graph["jobs"]:
            cond = (job["if"] or "").replace("\n", " ").replace("|", "\\|")
            cond = re.sub(r"\s+", " ", cond)
            needs = job["needs"] if isinstance(job["needs"], str) else ", ".join(job["needs"] or [])
            out.append(
                f"| {job['id']} | {job['tier']} | {job['matrix_count']} | {job['timeout_minutes']} "
                f"| {needs} | `{cond[:120]}` | {len(job['install_commands'])} | {len(job['pytest_commands'])} |"
            )
        out.append("")
        for job in graph["jobs"]:
            if job["matrix"] or job["pytest_commands"]:
                out.append(f"## {job['id']}")
                for combo in job["matrix"]:
                    out.append(f"- matrix: `{json.dumps(combo)[:300]}`")
                for line in job["pytest_commands"]:
                    out.append(f"- pytest: `{line[:300]}`")
                out.append("")
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("workflows", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    graphs = [describe(path) for path in args.workflows]
    (args.out / "job_graph.json").write_text(json.dumps(graphs, indent=2, default=str), encoding="utf-8")
    (args.out / "job_graph.md").write_text(markdown(graphs), encoding="utf-8")
    for graph in graphs:
        print(f"{graph['workflow']}: {graph['job_definitions']} definitions, {graph['expanded_jobs']} expanded jobs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
