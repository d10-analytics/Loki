#!/usr/bin/env python3
"""Provisional ordering helper for draft specification packages.

Reads the `validate_workflow.py --overlap-report` output and each package's
header and `## File boundaries` table; never reads product code. It guesses an
order for draft (`Under_Development`) packages that write the same files and
records it as `Completion Prerequisite:` lines that carry a
`Provisional ordering:` marker line (see the provisional-ordering skill).

Usage:
  provisional_ordering.py [--spec-root ROOT] --scope FOLDER [--nyx-checkout DIR]
                          [--apply] [--json]
  provisional_ordering.py [--spec-root ROOT] --scope FOLDER --verify [--nyx-checkout DIR]

The specification root comes from `--spec-root`, else `SPEC_ROOT`, and must be
an existing directory. With neither, or with an unusable value, the helper
prints one error line and exits 1.

Default is a dry run that prints the plan. `--apply` first removes every prior
provisional line pair in scope, then writes the new ones. The helper locates
Nyx once at start: `--nyx-checkout` if given, otherwise `nyx_link.nyx_checkout()`
(`NYX_CHECKOUT`, then the sibling `Nyx` of the Loki clone). With neither it
prints the locator message and exits 2. That one checkout resolves anchors,
verifies the edges (Nyx's catalog decides whether each edge resolves) and is
handed to the overlap report.
"""

from __future__ import annotations

import argparse
import datetime
import itertools
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import locations  # noqa: E402
import nyx_link  # noqa: E402

UUID4 = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)
STAGES = {
    "under_development": "Under_Development",
    "queue": "Queue",
    "in_progress": "In_Progress",
    "needs_fixes": "Needs_Fixes",
    "awaiting_retrospective": "Awaiting_Retrospective",
}
INTRODUCE = re.compile(
    r"\b(create|creates|add|adds|introduce|introduces|replace|replaces|remove|"
    r"removes|rename|renames|delete|deletes|retire|retires|new)\b",
    re.I,
)
FOLLOW = re.compile(
    r"\b(update|updates|adjust|adjusts|extend|extends|document|documents|test|"
    r"tests|comment|comments|docstring|docstrings|hygiene)\b",
    re.I,
)
MARKER = "Provisional ordering:"
COMPLETION = "Completion Prerequisite:"


# --------------------------------------------------------------------------
# Overlap report parsing
# --------------------------------------------------------------------------


def run_overlap_report(spec_root: Path, nyx_checkout: Path) -> str:
    script = Path(__file__).with_name("validate_workflow.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--overlap-report", "--spec-root", str(spec_root)],
        capture_output=True,
        text=True,
        env={**os.environ, nyx_link.ENVIRONMENT_VARIABLE: str(nyx_checkout)},
    )
    if proc.returncode != 0:
        raise SystemExit(f"overlap report failed: {proc.stderr.strip()}")
    return proc.stdout


def parse_report(text: str):
    """Return (groups, targets, not_inspected).

    groups: {product: {path: [(package_path, conditional)]}}
    targets: {package_path: target text}
    """
    groups: dict[str, dict[str, list[tuple[str, bool]]]] = {}
    targets: dict[str, str] = {}
    not_inspected: list[str] = []
    product = None
    mode = None
    path = None
    pkg_line = re.compile(r"^(\S.*?) \((\w+)\)(?: \[target: (.*)\])?$")
    for raw in text.splitlines():
        if raw.startswith("== ") and raw.endswith(" =="):
            name = raw[3:-3]
            mode = None
            product = None
            if name == "not inspected":
                mode = "ni"
            elif name in ("unclassified rows", "non-literal", "unresolved prerequisites"):
                mode = "skip"
            else:
                product = name
                groups.setdefault(product, {})
            continue
        if mode == "ni":
            if raw.strip():
                not_inspected.append(raw.strip())
            continue
        if mode == "skip" or product is None:
            continue
        stripped = raw.strip()
        if raw.startswith("pair: "):
            m = pkg_line.match(raw[6:])
            if m and m.group(3):
                targets[m.group(1)] = m.group(3)
            continue
        if raw.startswith("      ") and not raw.startswith("       "):
            m = pkg_line.match(stripped)
            if m and m.group(3):
                targets[m.group(1)] = m.group(3)
            continue
        if raw == "shared files:":
            mode = "files"
            continue
        if mode == "files":
            if raw.startswith("    ") and path is not None:
                m = re.match(r"^(\S.*?) \((\w+)\)( \(conditional\))?$", stripped)
                if m:
                    groups[product][path].append((m.group(1), bool(m.group(3))))
            elif raw.startswith("  ") and stripped:
                path = stripped
                groups[product].setdefault(path, [])
    return groups, targets, not_inspected


# --------------------------------------------------------------------------
# Package reading
# --------------------------------------------------------------------------


def is_provisional_guess(lines: list[str], index: int) -> bool:
    """True when the completion line at `index` carries its marker on the next line.

    A `Completion Prerequisite:` line is a guess only when the line directly
    below it is a `Provisional ordering:` marker naming the same package ID.
    """
    if not lines[index].startswith(COMPLETION):
        return False
    uid = lines[index].split(":", 1)[1].strip()
    below = lines[index + 1] if index + 1 < len(lines) else ""
    return below.startswith(MARKER) and below.split(":", 1)[1].split("|")[0].strip() == uid


class Package:
    def __init__(self, spec_root: Path, rel: str, lifecycle: str):
        self.rel = rel
        self.dir = spec_root / rel
        self.lifecycle = lifecycle
        self.text = (self.dir / "spec.md").read_text()
        self.lines = self.text.split("\n")
        first = next((i for i, l in enumerate(self.lines) if l.startswith("## ")), len(self.lines))
        self.header = self.lines[:first]
        self.pid = ""
        self.prereqs: set[str] = set()
        self.provisional: set[str] = set()
        for i, line in enumerate(self.header):
            if line.startswith("Package ID:"):
                self.pid = line.split(":", 1)[1].strip()
            elif line.startswith(COMPLETION):
                uid = line.split(":", 1)[1].strip()
                if is_provisional_guess(self.header, i):
                    self.provisional.add(uid)
                else:
                    self.prereqs.add(uid)
        self.rows = self._rows()
        self.shared: set[str] = set()

    def _rows(self):
        rows = []
        in_table = False
        for line in self.lines:
            if line.startswith("## "):
                in_table = line.strip().lower() == "## file boundaries"
                continue
            if not in_table or not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 3 or cells[1] in ("File", "---") or set(cells[1]) <= set("-: "):
                continue
            paths = re.findall(r"`([^`]+)`", cells[1])
            rows.append((paths, cells[2]))
        return rows

    @property
    def valid_id(self) -> bool:
        return bool(UUID4.match(self.pid))

    @property
    def writes(self) -> int:
        return sum(1 for _, p in self.rows if re.match(r"\s*(write|edit|create|modify)", p, re.I))

    @property
    def docs_tests_only(self) -> bool:
        paths = [
            p
            for ps, purpose in self.rows
            if re.match(r"\s*(write|edit|create|modify)", purpose, re.I)
            for p in ps
        ]
        if not paths:
            return False
        return all(
            p.startswith(("tests/", "docs/")) or "/test_" in p or p.startswith("test_") or p.endswith(".md")
            for p in paths
        )

    def purposes_for(self, path: str) -> str:
        return " ".join(purpose for ps, purpose in self.rows if path in ps)

    def klass(self, paths) -> int:
        text = " ".join(self.purposes_for(p) for p in paths)
        if INTRODUCE.search(text):
            return 0
        if FOLLOW.search(text):
            return 2
        return 1

    def key(self, shared=None):
        """One key per package so every shared file yields the same order."""
        rank = 0 if self.lifecycle != "under_development" else 1
        return (rank, self.klass(self.shared if shared is None else shared), int(self.docs_tests_only), self.writes, self.pid)


def norm_repo(text: str) -> str:
    base = text.rstrip("/").split("/")[-1]
    return re.sub(r"\s+Clone\s+\d+$", "", base).strip().lower()


def load_packages(spec_root: Path, rels: dict[str, str]) -> dict[str, Package]:
    out = {}
    for rel, life in rels.items():
        if (spec_root / rel / "spec.md").is_file():
            out[rel] = Package(spec_root, rel, life)
    return out


def lifecycle_of(rel: str) -> str:
    stage = rel.split("/")[1] if rel.count("/") >= 2 else ""
    for k, v in STAGES.items():
        if v == stage:
            return k
    return "other"


# --------------------------------------------------------------------------
# Planning
# --------------------------------------------------------------------------


def reach(graph: dict[str, set[str]], src: str, skip=None) -> set[str]:
    seen: set[str] = set()
    stack = [src]
    while stack:
        x = stack.pop()
        for y in graph.get(x, ()):
            if (x, y) == skip or y in seen:
                continue
            seen.add(y)
            stack.append(y)
    return seen


def plan(spec_root: Path, scope: Path, nyx_checkout: Path, nyx_ids: set[str], today: str):
    rel_scope = scope.resolve().relative_to(spec_root.resolve())
    parts = rel_scope.parts
    product_filter = parts[0] if parts else None
    report = run_overlap_report(spec_root, nyx_checkout)
    groups, targets, not_inspected = parse_report(report)

    wanted: dict[str, str] = {}
    for product, files in groups.items():
        if product_filter and product != product_filter:
            continue
        for members in files.values():
            for rel, _ in members:
                wanted[rel] = lifecycle_of(rel)
    packages = load_packages(spec_root, wanted)
    report_notes: dict[str, list[str]] = defaultdict(list)

    def in_scope(p: Package) -> bool:
        return p.lifecycle == "under_development" and (spec_root / p.rel).resolve().is_relative_to(scope.resolve())

    for files in (f for pr, f in groups.items() if not product_filter or pr == product_filter):
        for path, members in files.items():
            for rel, cond in members:
                if rel in packages and not cond:
                    packages[rel].shared.add(path)

    # Declared graph from every package header in the product (prior guesses excluded).
    byid = {p.pid: p for p in packages.values() if p.pid}
    declared: dict[str, set[str]] = defaultdict(set)
    for p in packages.values():
        if p.pid:
            declared[p.pid] |= p.prereqs

    # Candidate edges: dependent, target -> shared paths.
    cand: dict[tuple[str, str], dict] = {}
    for product, files in groups.items():
        if product_filter and product != product_filter:
            continue
        for path, members in files.items():
            mem = [rel for rel, cond in members if not cond and rel in packages]
            ok = []
            for rel in mem:
                p = packages[rel]
                if not p.valid_id:
                    report_notes["no valid Package ID"].append(rel)
                    continue
                ok.append(rel)
            if len(ok) < 2:
                continue
            ok.sort(key=lambda r: packages[r].key())
            for a, b in itertools.combinations(ok, 2):  # a precedes b
                pa, pb = packages[a], packages[b]
                if not (in_scope(pa) or in_scope(pb)):
                    continue
                if a in targets and b in targets and norm_repo(targets[a]) != norm_repo(targets[b]):
                    report_notes["cross-repository"].append(f"{a} / {b}")
                    continue
                if pa.lifecycle != "under_development" and pb.lifecycle != "under_development":
                    continue
                ka, kb = pa.key(), pb.key()
                idx = next(i for i in range(5) if ka[i] != kb[i])
                rule = {0: 1, 1: 2, 2: 3, 3: 4, 4: 4}[idx]
                e = cand.setdefault((b, a), {"paths": set(), "rule": rule})
                e["paths"].add(path)
                e["rule"] = min(e["rule"], rule)
    # keep only edges whose dependent is an in-scope draft
    cand = {k: v for k, v in cand.items() if in_scope(packages[k[0]])}

    # Targets must resolve in Nyx's catalog.
    for (dep, tgt) in list(cand):
        if packages[tgt].pid not in nyx_ids:
            report_notes["target not in Nyx catalog (unresolvable)"].append(f"{dep} -> {tgt}")
            del cand[(dep, tgt)]

    graph: dict[str, set[str]] = {k: set(v) for k, v in declared.items()}
    accepted: list[tuple[str, str]] = []
    for (dep, tgt) in sorted(cand):
        d, t = packages[dep].pid, packages[tgt].pid
        if d == t or d in reach(graph, t) | {t}:
            report_notes["conflicts with a declared or already-chosen order (left unordered)"].append(f"{dep} -> {tgt}")
            continue
        graph.setdefault(d, set()).add(t)
        accepted.append((dep, tgt))
    # Transitive reduction of the guessed edges against everything declared.
    keep = []
    for dep, tgt in accepted:
        d, t = packages[dep].pid, packages[tgt].pid
        if t in reach(graph, d, skip=(d, t)):
            graph[d].discard(t)
            continue
        keep.append((dep, tgt))
    edges = []
    for dep, tgt in keep:
        c = cand[(dep, tgt)]
        edges.append(
            {
                "dependent": dep,
                "target": tgt,
                "target_id": packages[tgt].pid,
                "paths": sorted(c["paths"])[:3],
                "rule": c["rule"],
                "low_confidence": c["rule"] == 4,
                "date": today,
            }
        )
    removed = sorted(p.rel for p in packages.values() if in_scope(p) and p.provisional)
    arbitrary = defaultdict(int)
    for e in edges:
        if e["rule"] == 4:
            for pth in e["paths"]:
                arbitrary[pth] += 1
    return {
        "edges": edges,
        "prior_guesses_in": removed,
        "unordered": {k: sorted(set(v)) for k, v in report_notes.items()},
        "not_inspected": [n for n in not_inspected if n.split(" (")[0].split("/")[0] == (product_filter or n.split("/")[0])],
        "rule4_only_files": sorted(p for p, n in arbitrary.items() if n >= 2),
        "no_change": sorted(
            p.rel for p in packages.values() if in_scope(p) and p.rel not in {e["dependent"] for e in edges}
        ),
    }, packages


def marker_lines(e: dict) -> list[str]:
    conf = " (low confidence)" if e["low_confidence"] else ""
    return [
        f"{COMPLETION} {e['target_id']}",
        f"{MARKER} {e['target_id']} | guessed {e['date']} from file overlap on "
        f"{', '.join(e['paths'])}; rule {e['rule']}{conf}; delete when critique settles the order",
    ]


def strip_prior(lines: list[str]) -> list[str]:
    """Remove every prior guess: its marker, and the completion line above it
    only when the shared pairing rule names it a guess.

    A real completion row above an orphaned marker stays.
    """
    out = []
    for i, line in enumerate(lines):
        if line.startswith(MARKER):
            if i and is_provisional_guess(lines, i - 1):
                out.pop()
            continue
        out.append(line)
    return out


def apply(plan_result: dict, packages: dict[str, Package], spec_root: Path, scope: Path) -> None:
    by_dep: dict[str, list[dict]] = defaultdict(list)
    for e in plan_result["edges"]:
        by_dep[e["dependent"]].append(e)
    touched = set(by_dep) | set(plan_result["prior_guesses_in"])
    for rel in sorted(touched):
        path = spec_root / rel / "spec.md"
        lines = strip_prior(path.read_text().split("\n"))
        h = next((i for i, l in enumerate(lines) if l.startswith("## ")), len(lines))
        last = max(i for i in range(h) if lines[i].strip())
        new = [l for e in by_dep.get(rel, []) for l in marker_lines(e)]
        lines[last + 1 : last + 1] = new
        path.write_text("\n".join(lines))


# --------------------------------------------------------------------------
# Verification through Nyx's own catalog parser
# --------------------------------------------------------------------------


def nyx_catalog(nyx_checkout: Path, spec_root: Path) -> dict:
    code = (
        "import sys,json;sys.path.insert(0,sys.argv[1]);from pathlib import Path;"
        "from nyx import catalog;"
        "print(catalog.build_catalog(Path(sys.argv[2]),completed_stage_names=['Done','Archive']))"
    )
    proc = subprocess.run(
        [sys.executable, "-I", "-c", code, str(nyx_checkout), str(spec_root)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise SystemExit(f"Nyx catalog build failed: {proc.stderr.strip()[-400:]}")
    return json.loads(proc.stdout)


def verify(spec_root: Path, scope: Path, nyx_checkout: Path) -> int:
    passing_reasons = frozenset({"resolved", "completion_satisfied", "completion_unsatisfied"})
    cat = nyx_catalog(nyx_checkout, spec_root)
    by_path = {e["package_path"]: e for e in cat["entries"]}
    problems = 0
    checked = 0
    for pdir in sorted(scope.glob("*/spec.md")):
        rel = str(pdir.parent.relative_to(spec_root))
        pk = Package(spec_root, rel, "under_development")
        if not pk.provisional:
            continue
        entry = by_path.get(rel)
        if entry is None:
            print(f"FAIL {rel}: not in Nyx catalog")
            problems += 1
            continue
        got = {p["target_package_id"]: p["reason"] for p in entry["relationship"].get("prerequisites", [])}
        for tgt in sorted(pk.provisional):
            checked += 1
            if tgt not in got:
                print(f"FAIL {rel} -> {tgt}: no catalog edge")
                problems += 1
            elif got[tgt] not in passing_reasons:
                print(f"FAIL {rel} -> {tgt}: {got[tgt]}")
                problems += 1
    print(f"verified {checked} provisional edge(s) with Nyx's parser; {problems} problem(s)")
    return 1 if problems else 0


# --------------------------------------------------------------------------


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec-root", help="specification storage root (default: $SPEC_ROOT)")
    ap.add_argument("--scope", required=True, type=Path, help="a product's Under_Development folder or the spec root")
    ap.add_argument(
        "--nyx-checkout",
        type=Path,
        help="Nyx checkout; overrides NYX_CHECKOUT and the sibling Nyx of the Loki clone",
    )
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--verify", action="store_true", help="verify existing provisional lines only")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    args = ap.parse_args()
    try:
        spec_root = locations.specification_root(args.spec_root).expanduser().resolve()
    except locations.SpecificationRootError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    scope = args.scope.expanduser().resolve()

    if args.nyx_checkout:
        nyx = args.nyx_checkout.expanduser().resolve()
    else:
        try:
            nyx = nyx_link.nyx_checkout()
        except nyx_link.NyxCheckoutError as error:
            print(error, file=sys.stderr)
            return 2

    if args.verify:
        return verify(spec_root, scope, nyx)

    nyx_ids = {e["package_id"] for e in nyx_catalog(nyx, spec_root)["entries"]}
    result, packages = plan(spec_root, scope, nyx, nyx_ids, args.date)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for e in result["edges"]:
            print(f"{e['dependent']} -> {e['target']} | rule {e['rule']}{' low' if e['low_confidence'] else ''} | {', '.join(e['paths'])}")
        print(f"{len(result['edges'])} edge(s); prior guesses to remove in: {result['prior_guesses_in'] or 'none'}")
        for k, v in result["unordered"].items():
            print(f"unordered - {k}: {v}")
        if result["not_inspected"]:
            print("not inspected:", *result["not_inspected"], sep="\n  ")
        if result["rule4_only_files"]:
            print("order within these files rests on rule 4 only (arbitrary):", ", ".join(result["rule4_only_files"]))
    if args.apply:
        apply(result, packages, spec_root, scope)
        print("applied")
        return verify(spec_root, scope, nyx)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
