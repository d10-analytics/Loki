"""Nyx lookup of the provisional ordering helper, run as a subprocess on a
small fixture root against the real Nyx checkout or a stub catalog."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).parents[1] / "scripts"
HELPER = SCRIPTS / "provisional_ordering.py"
UNIQUE = {
    "q1": "11111111-1111-4111-8111-111111111111",
    "q2a": "22222222-2222-4222-8222-222222222221",
    "q2": "22222222-2222-4222-8222-222222222222",
    "d1": "33333333-3333-4333-8333-333333333333",
    "gone": "44444444-4444-4444-8444-444444444444",
}


def real_nyx() -> Path:
    """The Nyx checkout the locator finds; a failure here fails the test."""
    spec = importlib.util.spec_from_file_location("nyx_link_real", SCRIPTS / "nyx_link.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    saved = list(sys.path)
    try:
        return module.nyx_checkout()
    finally:
        sys.path[:] = saved


def package(ids, files, access, extra=""):
    header = "\n".join(f"Package ID: {i}" for i in ids)
    rows = "\n".join(f"| T01 | `{f}` | {access} |" for f in files)
    return (
        "# Fixture\n\nStatus: designing\nBranch: spec/fixture\n"
        "Target repo: /work/alpha\n" + header + "\n" + extra + "\n"
        "## File boundaries\n\n| Task | File | Access and purpose |\n"
        "| --- | --- | --- |\n" + rows + "\n"
    )


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel / "spec.md"
    path.parent.mkdir(parents=True)
    path.write_text(text)


def stub_nyx(directory: Path, package_path: str, reasons: dict[str, str]) -> Path:
    """A Nyx checkout whose one catalog entry serves exactly these reasons."""
    (directory / "nyx").mkdir(parents=True)
    (directory / "nyx" / "__init__.py").write_text("")
    catalog = {
        "entries": [
            {
                "package_path": package_path,
                "relationship": {
                    "prerequisites": [
                        {"target_package_id": target, "reason": reason}
                        for target, reason in reasons.items()
                    ]
                },
            }
        ]
    }
    text = json.dumps(catalog)
    (directory / "nyx" / "catalog.py").write_text(
        "import json\n\n"
        f"CATALOG = json.loads({json.dumps(text)})\n\n"
        "def build_catalog(spec_root, completed_stage_names=None):\n"
        "    return json.dumps(CATALOG)\n"
    )
    return directory


class HelperTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "root"
        write(self.root, "Alpha/Queue/q1", package([UNIQUE["q1"]], ["src/a.py"], "Write: create the module"))
        write(
            self.root,
            "Alpha/Queue/q2",
            package([UNIQUE["q2a"], UNIQUE["q2"]], ["src/b.py"], "Write: create the module"),
        )
        write(
            self.root,
            "Alpha/Under_Development/d1",
            package([UNIQUE["d1"]], ["src/a.py", "src/b.py"], "Write: update the module"),
        )
        self.scope = self.root / "Alpha" / "Under_Development"
        self.nyx = real_nyx()
        self.empty = Path(tmp.name) / "empty"
        self.empty.mkdir()

    def run_helper(
        self,
        *args: str,
        nyx: str | None = None,
        root_flag: bool = True,
        spec_root: str | None = None,
        root_env: str | None = None,
    ):
        """Run the helper with `SPEC_ROOT` and `NYX_CHECKOUT` under our control.

        `nyx` is the `NYX_CHECKOUT` value (default: the located checkout).
        `root_flag` adds `--spec-root`, whose value is `spec_root` (default:
        the fixture root). `root_env` sets `SPEC_ROOT`; `None` removes it.
        """
        environment = {k: v for k, v in os.environ.items() if k not in ("NYX_CHECKOUT", "SPEC_ROOT")}
        environment["NYX_CHECKOUT"] = nyx if nyx is not None else str(self.nyx)
        if root_env is not None:
            environment["SPEC_ROOT"] = root_env
        argv = [sys.executable, str(HELPER)]
        if root_flag:
            argv += ["--spec-root", str(self.root) if spec_root is None else spec_root]
        return subprocess.run(
            [*argv, "--scope", str(self.scope), "--date", "2026-01-01", *args],
            capture_output=True, text=True, env=environment,
        )

    def test_dry_run_uses_the_located_checkout_for_resolvability(self) -> None:
        proc = self.run_helper()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Alpha/Under_Development/d1 -> Alpha/Queue/q1", proc.stdout)
        self.assertNotIn("unchecked", proc.stdout)
        self.assertIn(
            "unordered - target not in Nyx catalog (unresolvable): "
            "['Alpha/Under_Development/d1 -> Alpha/Queue/q2']",
            proc.stdout,
        )
        self.assertNotIn("d1 -> Alpha/Queue/q2 |", proc.stdout)

    def test_flag_wins_over_an_empty_environment_checkout(self) -> None:
        proc = self.run_helper("--nyx-checkout", str(self.nyx), nyx=str(self.empty))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Alpha/Under_Development/d1 -> Alpha/Queue/q1", proc.stdout)

    def test_no_checkout_prints_the_locator_message_and_exits_2_first(self) -> None:
        proc = self.run_helper(nyx=str(self.empty))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("NYX_CHECKOUT", proc.stderr)
        self.assertIn("clone Nyx", proc.stderr)
        self.assertNotIn("edge(s)", proc.stdout + proc.stderr)
        self.assertEqual(proc.stdout, "")

    def test_environment_root_reaches_the_overlap_subprocess(self) -> None:
        proc = self.run_helper(root_flag=False, root_env=str(self.root))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Alpha/Under_Development/d1 -> Alpha/Queue/q1", proc.stdout)

    def test_flag_root_wins_over_an_empty_folder_in_the_environment(self) -> None:
        proc = self.run_helper(root_env=str(self.empty))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Alpha/Under_Development/d1 -> Alpha/Queue/q1", proc.stdout)

    def test_empty_flag_root_falls_through_to_the_environment(self) -> None:
        proc = self.run_helper(spec_root="", root_env=str(self.root))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Alpha/Under_Development/d1 -> Alpha/Queue/q1", proc.stdout)

    def test_no_root_prints_one_error_line_and_starts_nothing(self) -> None:
        proc = self.run_helper(root_flag=False)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stdout, "")
        lines = proc.stderr.strip().splitlines()
        self.assertEqual(len(lines), 1, proc.stderr)
        self.assertTrue(lines[0].startswith("ERROR: "), lines[0])
        self.assertIn("--spec-root", lines[0])
        self.assertIn("SPEC_ROOT", lines[0])

    def test_verify_fails_on_an_edge_to_a_missing_package_id(self) -> None:
        marker = (
            f"Completion Prerequisite: {UNIQUE['gone']}\n"
            f"Provisional ordering: {UNIQUE['gone']} | guessed 2026-01-01 from file overlap on x; rule 1\n"
        )
        write(self.root, "Alpha/Under_Development/d2", package([UNIQUE["gone"][:-1] + "5"], [], "Read: x", marker))
        proc = self.run_helper("--verify")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        lines = [
            line
            for line in proc.stdout.splitlines()
            if line.startswith("FAIL Alpha/Under_Development/d2 -> " + UNIQUE["gone"] + ": ")
        ]
        self.assertEqual(len(lines), 1, proc.stdout)
        reason = lines[0].rsplit(": ", 1)[-1]
        self.assertIn(reason, ("missing_target", "unresolved"), lines[0])
        self.assertNotIn("no catalog edge", lines[0])

    def test_verify_passes_only_the_listed_reasons(self) -> None:
        def target(index: int) -> str:
            return f"00000000-0000-4000-8000-{index:012x}"

        passing = {
            target(1): "resolved",
            target(2): "completion_satisfied",
            target(3): "completion_unsatisfied",
        }
        failing = {
            target(4): "unresolved",
            target(5): "invalid_prerequisite",
            target(6): "missing_target",
            target(7): "identity_coverage_incomplete",
            target(8): "duplicate_target",
            target(9): "target_unreadable",
            target(10): "target_changed_during_read",
            target(11): "target_invalid_identity",
            target(12): "self_edge",
            target(13): "completion_policy_needed",
            target(14): "completion_policy_invalid",
            target(15): "resolved_stale",
        }
        absent = target(16)
        rel = "Alpha/Under_Development/edge"
        pairs = "".join(
            f"Completion Prerequisite: {t}\n"
            f"Provisional ordering: {t} | guessed 2026-01-01 from file overlap on x; rule 1\n"
            for t in (*passing, *failing, absent)
        )
        write(self.root, rel, package([target(0)], ["src/a.py"], "Write: update the module", pairs))
        stub = stub_nyx(self.root.parent / "stub-nyx", rel, {**passing, **failing})
        proc = self.run_helper("--verify", "--nyx-checkout", str(stub))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        fails = [line for line in proc.stdout.splitlines() if line.startswith("FAIL ")]
        self.assertEqual(
            fails,
            [f"FAIL {rel} -> {t}: {reason}" for t, reason in sorted(failing.items())]
            + [f"FAIL {rel} -> {absent}: no catalog edge"],
        )
        for t in passing:
            self.assertNotIn(t, "\n".join(fails))
        self.assertEqual(
            proc.stdout.splitlines()[-1],
            "verified 16 provisional edge(s) with Nyx's parser; 13 problem(s)",
        )
        self.assertNotIn("not resolved", proc.stdout + proc.stderr)
        self.assertNotIn("not resolved", HELPER.read_text())

    def test_apply_prints_the_verified_line_from_the_located_checkout(self) -> None:
        proc = self.run_helper("--apply")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("applied", proc.stdout)
        self.assertIn("verified 1 provisional edge(s) with Nyx's parser; 0 problem(s)", proc.stdout)
        self.assertIn(
            f"Completion Prerequisite: {UNIQUE['q1']}",
            (self.scope / "d1" / "spec.md").read_text(),
        )

    def test_apply_keeps_a_real_row_above_an_orphaned_marker(self) -> None:
        q3 = "55555555-5555-4555-8555-555555555555"
        d3 = "66666666-6666-4666-8666-666666666666"
        done = "77777777-7777-4777-8777-777777777777"
        orphan = "88888888-8888-4888-8888-888888888888"
        prior = (
            f"Completion Prerequisite: {done}\n"
            f"Provisional ordering: {orphan} | guessed 2025-12-01 from file overlap on "
            "src/a.py; rule 1\n"
            f"Completion Prerequisite: {UNIQUE['q1']}\n"
            f"Provisional ordering: {UNIQUE['q1']} | guessed 2025-12-01 from file overlap "
            "on src/a.py; rule 1\n"
        )
        (self.root / "Alpha/Under_Development/d1/spec.md").write_text(
            package([UNIQUE["d1"]], ["src/a.py"], "Write: update the module", prior)
        )
        write(
            self.root,
            "Alpha/Done/x1",
            package([done], ["src/old.py"], "Write: create the module"),
        )
        write(
            self.root,
            "Alpha/Queue/q3",
            package(
                [q3],
                ["src/c.py"],
                "Write: create the module",
                f"Completion Prerequisite: {d3}",
            ),
        )
        later = "Alpha/Under_Development/d3"
        write(self.root, later, package([d3], ["src/c.py"], "Write: update the module"))
        untouched = (self.root / later / "spec.md").read_bytes()

        proc = self.run_helper("--apply")

        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("Alpha/Under_Development/d1 -> Alpha/Queue/q1 |", proc.stdout)
        self.assertIn(
            "verified 1 provisional edge(s) with Nyx's parser; 0 problem(s)", proc.stdout
        )
        self.assertIn(
            "unordered - conflicts with a declared or already-chosen order (left unordered): "
            "['Alpha/Under_Development/d3 -> Alpha/Queue/q3']",
            proc.stdout,
        )
        self.assertNotIn("d3 -> Alpha/Queue/q3 |", proc.stdout)
        self.assertEqual((self.root / later / "spec.md").read_bytes(), untouched)

        lines = (self.scope / "d1" / "spec.md").read_text().split("\n")
        header = lines[: next(i for i, line in enumerate(lines) if line.startswith("## "))]
        self.assertEqual(header.count(f"Completion Prerequisite: {done}"), 1)
        self.assertEqual(
            [line for line in header if line.startswith(f"Provisional ordering: {orphan}")],
            [],
        )
        self.assertEqual(header.count(f"Completion Prerequisite: {UNIQUE['q1']}"), 1)
        at = header.index(f"Completion Prerequisite: {UNIQUE['q1']}")
        self.assertTrue(
            header[at + 1].startswith(f"Provisional ordering: {UNIQUE['q1']} |"),
            header[at + 1],
        )
        self.assertIn("2026-01-01", header[at + 1])

    def test_overlap_report_subprocess_gets_the_checkout_over_an_empty_variable(self) -> None:
        spec = importlib.util.spec_from_file_location("provisional_ordering_case", HELPER)
        module = importlib.util.module_from_spec(spec)
        saved = list(sys.path)
        try:
            spec.loader.exec_module(module)
        finally:
            sys.path[:] = saved
        completed = subprocess.CompletedProcess([], 0, stdout="", stderr="")
        with mock.patch.dict(os.environ, {"NYX_CHECKOUT": ""}), mock.patch.object(
            module.subprocess, "run", return_value=completed
        ) as run:
            module.run_overlap_report(self.root, self.nyx)
        self.assertEqual(run.call_args.kwargs["env"]["NYX_CHECKOUT"], str(self.nyx))

    def test_script_keeps_no_unchecked_branches(self) -> None:
        text = HELPER.read_text()
        self.assertNotIn("NOT RUN", text)
        self.assertNotIn("unchecked", text)


if __name__ == "__main__":
    unittest.main()
