"""Behavioral checks for system-review entry filing, movement and indexing."""
import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "review_entry", Path(__file__).parents[1] / "scripts/review_entry.py"
)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


class ReviewEntryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "Alpha" / "Under_Development" / "system_review"
        for system in ("server-runtime", "client-shell"):
            (self.root / "systems" / system).mkdir(parents=True)
        self.environment = dict(os.environ)
        self.cwd = Path.cwd()
        self.code_root = Path(self.tmp.name) / "code"
        os.environ["CODE_ROOT"] = str(self.code_root)

    def tearDown(self):
        os.chdir(self.cwd)
        os.environ.clear()
        os.environ.update(self.environment)
        self.tmp.cleanup()

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = module.main(["--review-dir", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def run_main(self, *argv):
        """Run `main` with exactly these arguments and capture its output.

        The status is the one a standalone run gives: a `SystemExit` message is
        status 1 and joins stderr.
        """
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                status = module.main(list(argv))
            except SystemExit as stop:
                status = 1 if isinstance(stop.code, str) else stop.code
                if isinstance(stop.code, str):
                    print(stop.code, file=sys.stderr)
        return status, out.getvalue(), err.getvalue()

    def body_file(self, text="## Observation\n\nIgnores it.\n\n## Why it matters\n\nStale.\n"):
        path = Path(self.tmp.name) / "body.md"
        path.write_text(text)
        return str(path)

    def file(self, title="Startup ignores policy", system="server-runtime", *extra):
        code, out, _ = self.run_cli("new", "--title", title, "--system", system,
                                    "--kind", "bug", "--severity", "low",
                                    "--commit", "a" * 40, "--location", "x.py:1",
                                    "--found-while", "testing",
                                    "--body-file", self.body_file(), *extra)
        self.assertEqual(code, 0)
        cite, path = out.strip().split("\t")
        return cite, Path(path)

    def test_known_system_files_into_its_open_folder_with_uuid_name(self):
        cite, path = self.file()
        self.assertEqual(path.parent, self.root / "systems/server-runtime/open")
        entry = module.parse(path)
        self.assertEqual(cite, f"F-{entry.id[:8]}")
        self.assertTrue(path.name.startswith(entry.id[:8] + "-startup-ignores-policy"))
        self.assertEqual(entry.fields["Status"], "new")

    def test_unknown_system_files_into_inbox(self):
        _, path = self.file(system="unknown")
        self.assertEqual(path.parent, self.root / "inbox")

    def test_unknown_system_name_is_refused_and_leaves_no_file(self):
        with self.assertRaises(SystemExit):
            self.file(system="no-such-system")
        self.assertEqual(list(self.root.rglob("*.md")), [])

    def test_closing_status_moves_entry_to_closed_and_back(self):
        cite, path = self.file()
        code, out, _ = self.run_cli("set", cite, "--status", "fixed")
        self.assertEqual(code, 0)
        moved = Path(out.strip().split("\t")[1])
        self.assertEqual(moved.parent, self.root / "systems/server-runtime/closed")
        self.assertFalse(path.exists())
        self.assertEqual(module.parse(moved).fields["Status"], "fixed")
        _, out, _ = self.run_cli("set", cite, "--status", "confirmed")
        self.assertEqual(Path(out.strip().split("\t")[1]).parent,
                         self.root / "systems/server-runtime/open")

    def test_triage_rehomes_inbox_entry_and_inserts_batch_in_header(self):
        cite, _ = self.file(system="unknown")
        _, out, _ = self.run_cli("set", cite, "--system", "client-shell",
                                 "--status", "batched", "--batch", "B-07")
        moved = Path(out.strip().split("\t")[1])
        self.assertEqual(moved.parent, self.root / "systems/client-shell/open")
        entry = module.parse(moved)
        self.assertEqual(entry.fields["Batch"], "B-07")
        self.assertIn("## Observation", moved.read_text())

    def test_confirmed_entry_without_system_goes_to_unassigned(self):
        cite, _ = self.file(system="unknown")
        _, out, _ = self.run_cli("set", cite, "--status", "confirmed")
        self.assertEqual(Path(out.strip().split("\t")[1]).parent,
                         self.root / "systems/_unassigned/open")

    def test_multiline_field_is_replaced_whole(self):
        text = "# T\n\n- ID: x\n- Status: new\n- Location: a.py:1\n  b.py:2\n- Kind: bug\n\nBody\n"
        updated = module.set_field(text, "Location", "c.py:3")
        self.assertIn("- Location: c.py:3\n- Kind: bug", updated)
        self.assertNotIn("b.py:2", updated)
        self.assertTrue(updated.endswith("Body\n"))

    def test_resolve_by_legacy_id(self):
        _, path = self.file()
        path.write_text(module.set_field(path.read_text(), "Legacy ID", "F-07"))
        code, out, _ = self.run_cli("resolve", "F-07")
        self.assertEqual(code, 0)
        self.assertEqual(Path(out.strip().split("\t")[1]), path)

    def test_index_reports_misplaced_entry_and_passes_when_fixed(self):
        _, path = self.file()
        wrong = self.root / "systems/server-runtime/closed" / path.name
        wrong.parent.mkdir(parents=True)
        path.rename(wrong)
        code, _, err = self.run_cli("index")
        self.assertEqual(code, 1)
        self.assertIn("belongs in systems/server-runtime/open/", err)
        wrong.rename(path)
        code, _, err = self.run_cli("index")
        self.assertEqual((code, err), (0, ""))
        index = (self.root / "index.md").read_text()
        self.assertIn("| [server-runtime](systems/server-runtime/) |", index)
        self.assertIn("Startup ignores policy", index)

    def test_kind_is_required_only_after_triage(self):
        cite, path = self.file()
        path.write_text(path.read_text().replace("- Kind: bug\n", ""))
        self.assertEqual(self.run_cli("index", "--check")[0], 0)
        self.run_cli("set", cite, "--status", "confirmed")
        code, _, err = self.run_cli("index", "--check")
        self.assertEqual(code, 1)
        self.assertIn("missing Kind", err)

    def test_index_reports_duplicate_short_id(self):
        _, path = self.file()
        copy = path.parent.parent.parent / "client-shell" / "open" / path.name
        copy.parent.mkdir(parents=True)
        copy.write_text(path.read_text().replace("server-runtime", "client-shell"))
        code, _, err = self.run_cli("index", "--check")
        self.assertEqual(code, 1)
        self.assertIn("duplicates", err)

    def test_index_lists_entry_under_also_affected_system(self):
        _, path = self.file()
        path.write_text(module.set_field(path.read_text(), "Also affects", "client-shell"))
        self.run_cli("index")
        index = (self.root / "index.md").read_text()
        section = index.split("### client-shell", 1)[1]
        self.assertIn("(owned by server-runtime)", section)

    def test_repeated_location_keeps_every_value_and_survives_a_system_move(self):
        cite, path = self.file(
            "Two places", "unknown", "--location", "y.py:2", "--also-affects", "client-shell")
        self.assertEqual(module.parse(path).fields["Location"], "x.py:1\ny.py:2")
        self.assertEqual(module.parse(path).fields["Also affects"], "client-shell")
        _, out, _ = self.run_cli("set", cite, "--system", "server-runtime")
        moved = module.parse(Path(out.strip().split("\t")[1]))
        self.assertEqual(moved.fields["Location"], "x.py:1\ny.py:2")
        self.assertEqual(moved.fields["System"], "server-runtime")
        self.assertEqual(moved.fields["Also affects"], "client-shell")

    def test_unindented_continuation_line_stays_in_its_field(self):
        _, path = self.file("Loose", "unknown")
        path.write_text(path.read_text().replace(
            "- Location: x.py:1\n", "- Location: x.py:1\ny.py:2\n"))
        self.assertEqual(module.parse(path).fields["Location"], "x.py:1\ny.py:2")
        self.assertEqual(module.parse(path).fields["System"], "unknown")
        updated = module.set_field(path.read_text(), "System", "client-shell")
        path.write_text(updated)
        self.assertEqual(module.parse(path).fields["Location"], "x.py:1\ny.py:2")
        self.assertEqual(module.parse(path).fields["System"], "client-shell")
        self.assertEqual(module.parse(path).fields["Kind"], "bug")

    def test_body_file_replaces_template_body(self):
        _, path = self.file()
        text = path.read_text()
        self.assertIn("Ignores it.", text)
        self.assertNotIn("<What the code does", text)

    def test_question_body_file(self):
        code, out, _ = self.run_cli("new", "--question", "--title", "Q?", "--findings", "F-1",
                                    "--body-file", self.body_file("## Question\n\nShould it?\n"))
        self.assertEqual(code, 0)
        self.assertIn("Should it?", Path(out.strip().split("\t")[1]).read_text())
        self.assertEqual(self.run_cli("index", "--check")[0], 0)

    def test_index_flags_template_placeholders_left_in_header_and_body(self):
        code, out, _ = self.run_cli("new", "--title", "Unfinished", "--system", "server-runtime")
        self.assertEqual(code, 0)
        code, _, err = self.run_cli("index", "--check")
        self.assertEqual(code, 1)
        for text in ("Commit is still the template placeholder", "Location is still",
                     "Kind is still", "Severity is still", "Found while is still",
                     "<What the code does", "<Concrete failure scenario"):
            self.assertIn(text, err)

    def test_index_accepts_quoted_placeholder_text_inside_a_sentence(self):
        _, path = self.file()
        path.write_text(path.read_text() + "\nThe template leaves `<path:line>` and "
                        "<Concrete failure scenario or consequence.> in a sentence.\n")
        self.assertEqual(self.run_cli("index", "--check")[0], 0)

    def git_commit(self, clone):
        """Create `clone` as a Git repository whose first commit holds what it has."""
        for command in (
            ["init", "-q"],
            ["add", "."],
            ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"],
        ):
            subprocess.run(["git", "-C", str(clone), *command], check=True)

    def declare_in(self, clone, system, branch_only=False):
        """Commit `docs/systems/<system>/system.toml` and point origin/main at it."""
        (clone / "docs/systems" / system).mkdir(parents=True)
        (clone / "docs/systems" / system / "system.toml").write_text("name = 'x'\n")
        self.git_commit(clone)
        if not branch_only:
            subprocess.run(["git", "-C", str(clone), "update-ref",
                            "refs/remotes/origin/main", "HEAD"], check=True)

    def declare_on_main(self, system, branch_only=False):
        """Declare `system` on the origin/main of the clone under the code root."""
        self.declare_in(self.code_root / "Alpha", system, branch_only)

    def test_new_accepts_a_system_declared_on_the_repository_main(self):
        self.declare_on_main("translation")
        _, path = self.file(system="translation")
        self.assertEqual(path.parent, self.root / "systems/translation/open")
        self.assertEqual(self.run_cli("index", "--check")[0], 0)

    def test_set_rehomes_an_inbox_entry_to_a_system_declared_on_main(self):
        self.declare_on_main("translation")
        cite, _ = self.file(system="unknown")
        _, out, _ = self.run_cli("set", cite, "--system", "translation")
        self.assertEqual(Path(out.strip().split("\t")[1]).parent,
                         self.root / "systems/translation/open")

    def test_system_only_on_a_branch_is_still_refused(self):
        self.declare_on_main("translation", branch_only=True)
        with self.assertRaises(SystemExit):
            self.file(system="translation")
        self.assertFalse((self.root / "systems/translation").exists())

    def test_refused_set_leaves_the_entry_unchanged(self):
        cite, path = self.file()
        before = path.read_text()
        with self.assertRaises(SystemExit):
            self.run_cli("set", cite, "--system", "no-such-system", "--status", "confirmed")
        self.assertEqual(path.read_text(), before)

    def test_system_name_cannot_escape_the_declaration_folder(self):
        self.declare_on_main("translation")
        with self.assertRaises(SystemExit):
            self.file(system="../systems/translation")

    def test_set_refreshes_the_index_without_changing_its_output(self):
        cite, path = self.file()
        self.run_cli("index")
        self.assertIn(f"systems/server-runtime/open/{path.name}",
                      (self.root / "index.md").read_text())
        code, out, _ = self.run_cli("set", cite, "--status", "fixed")
        self.assertEqual(code, 0)
        self.assertEqual(len(out.strip().splitlines()), 1)
        index = (self.root / "index.md").read_text()
        self.assertNotIn(path.name, index)
        self.assertEqual([p.name for p in self.root.iterdir() if p.is_file()], ["index.md"])

    def test_new_leaves_the_shared_index_alone(self):
        self.file()
        self.assertFalse((self.root / "index.md").exists())

    def test_package_name_reads_every_recorded_spec_form(self):
        for value, expected in (
            ("Alpha/some_pkg (Package ID 44d62a10)", "some_pkg"),
            ("Beta/some_pkg", "some_pkg"),
            ("Alpha/Queue/some_pkg", "some_pkg"),
            ("../../../../some_pkg/spec.md", "some_pkg"),
            ("[A title](../../../../../Awaiting_Retrospective/some_pkg/spec.md)", "some_pkg"),
            ("`Alpha/some_pkg` (`44d62a10`)", "some_pkg"),
            ("", ""),
        ):
            with self.subTest(value=value):
                self.assertEqual(module.package_name(value), expected)

    def specced(self, spec):
        cite, _ = self.file()
        self.run_cli("set", cite, "--status", "specced", "--spec", spec)
        return cite

    def test_index_lists_a_specced_finding_once_its_package_reaches_done(self):
        cite = self.specced("Alpha/some_pkg (Package ID 44d62a10)")
        repository = self.root.parent.parent
        (repository / "Under_Development/some_pkg").mkdir()
        code, out, _ = self.run_cli("index")
        self.assertEqual(code, 0)
        self.assertNotIn(cite, out)
        self.assertNotIn(cite, (self.root / "index.md").read_text().split("## Open findings")[0])

        (repository / "Done").mkdir()
        (repository / "Under_Development/some_pkg").rename(repository / "Done/some_pkg")
        code, out, err = self.run_cli("index")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"{cite}\tsome_pkg", out)
        ready = (self.root / "index.md").read_text().split("## Open findings")[0]
        self.assertIn(cite, ready)
        self.assertIn("some_pkg", ready)
        self.assertEqual(self.run_cli("index", "--check")[0], 0)

        self.run_cli("set", cite, "--status", "fixed")
        code, out, _ = self.run_cli("index")
        self.assertNotIn(cite, out)

    def test_index_finds_a_package_nested_one_level_inside_done(self):
        cite = self.specced("Alpha/child_pkg")
        (self.root.parent.parent / "Done/parent_pkg/child_pkg").mkdir(parents=True)
        self.assertIn(cite, self.run_cli("index")[1])

    def test_only_specced_findings_are_listed_as_ready(self):
        cite, _ = self.file()
        self.run_cli("set", cite, "--status", "confirmed", "--spec", "Alpha/some_pkg")
        (self.root.parent.parent / "Done/some_pkg").mkdir(parents=True)
        self.assertNotIn(cite, self.run_cli("index")[1])

    def test_new_requires_repo_unless_the_review_folder_is_given(self):
        code, out, err = self.run_main("new", "--title", "T")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("usage:", err)
        self.assertIn("--repo", err)
        self.assertIn("--review-dir", err)
        self.assertNotIn("ERROR:", err)

    def test_new_files_under_the_spec_root_named_by_the_environment(self):
        spec_root = Path(self.tmp.name) / "spec"
        (spec_root / "X").mkdir(parents=True)
        os.environ["SPEC_ROOT"] = str(spec_root)
        os.environ.pop("CODE_ROOT", None)
        code, out, err = self.run_main("--repo", "X", "new", "--title", "T")
        self.assertEqual((code, err), (0, ""))
        path = Path(out.strip().split("\t")[1])
        self.assertEqual(path.parent, spec_root / "X/Under_Development/system_review/inbox")
        self.assertEqual(module.parse(path).fields["Repo"], "X")

    def test_new_reports_an_unset_spec_root_as_one_error_line(self):
        os.environ.pop("SPEC_ROOT", None)
        code, out, err = self.run_main("--repo", "X", "new", "--title", "T")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(len(err.splitlines()), 1)
        self.assertTrue(err.startswith("ERROR: "))
        self.assertIn("SPEC_ROOT", err)
        self.assertIn("--spec-root", err)
        self.assertFalse((Path(self.tmp.name) / "X").exists())

    def test_new_reports_an_empty_spec_root_as_one_error_line(self):
        os.environ["SPEC_ROOT"] = ""
        code, out, err = self.run_main("--repo", "X", "new", "--title", "T")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(len(err.splitlines()), 1)
        self.assertTrue(err.startswith("ERROR: "))
        self.assertIn("SPEC_ROOT=''", err)
        self.assertIn("--spec-root", err)
        self.assertFalse((Path(self.tmp.name) / "X").exists())

    def test_new_refuses_a_product_folder_that_does_not_exist(self):
        spec_root = Path(self.tmp.name) / "spec"
        spec_root.mkdir()
        os.environ["SPEC_ROOT"] = str(spec_root)
        code, out, err = self.run_main("--repo", "X", "new", "--title", "T")
        self.assertEqual((code, out), (1, ""))
        self.assertIn(str(spec_root / "X"), err)
        self.assertEqual(list(spec_root.iterdir()), [])

    def test_new_takes_the_repo_from_a_review_folder_given_by_path(self):
        root = Path(self.tmp.name) / "d/Y/Under_Development/system_review"
        root.mkdir(parents=True)
        os.environ.pop("SPEC_ROOT", None)
        os.environ.pop("CODE_ROOT", None)
        code, out, err = self.run_main("--review-dir", str(root), "new", "--title", "T")
        self.assertEqual((code, err), (0, ""))
        path = Path(out.strip().split("\t")[1])
        self.assertEqual(path.parent, root / "inbox")
        self.assertEqual(module.parse(path).fields["Repo"], "Y")

    def test_new_takes_the_repo_from_a_relative_review_folder(self):
        product = Path(self.tmp.name).resolve() / "d/Y"
        root = product / "Under_Development/system_review"
        root.mkdir(parents=True)
        os.environ.pop("SPEC_ROOT", None)
        os.environ.pop("CODE_ROOT", None)
        for folder, given in ((root, "."), (product, "Under_Development/system_review")):
            os.chdir(folder)
            code, out, err = self.run_main("--review-dir", given, "new", "--title", "T")
            self.assertEqual((code, err), (0, ""))
            path = Path(out.strip().split("\t")[1])
            self.assertEqual(path.parent, root / "inbox")
            self.assertEqual(module.parse(path).fields["Repo"], "Y")
            code, out, err = self.run_main("--review-dir", given, "index", "--check")
            self.assertNotIn("missing Repo", out + err)

    def test_unknown_system_message_names_the_clone_under_the_current_folder(self):
        repository = Path(self.tmp.name).resolve() / "X"
        self.declare_in(repository, "translation")
        root = repository / "Under_Development/system_review"
        root.mkdir(parents=True)
        os.environ.pop("SPEC_ROOT", None)
        os.environ.pop("CODE_ROOT", None)
        os.chdir(repository.parent)
        code, out, err = self.run_main("--review-dir", str(root), "new", "--title", "T",
                                       "--system", "translation")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(Path(out.strip().split("\t")[1]).parent,
                         root / "systems/translation/open")
        code, out, err = self.run_main("--review-dir", str(root), "new", "--title", "T",
                                       "--system", "not-declared")
        self.assertEqual((code, out), (1, ""))
        self.assertIn(str(repository), err)
        self.assertIn("docs/systems/not-declared/system.toml", err)
        self.assertFalse((root / "systems/not-declared").exists())


if __name__ == "__main__":
    unittest.main()
