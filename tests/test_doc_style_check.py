import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "doc_style_check.py"

CLEAN = "Stop the engine. Then wait.\n"
ONE = "Stop the engine; then wait.\n"
TWO = "Stop the engine; then wait. Close the door; then leave.\n"
MULTI = (
    "Stop the engine; then wait.\n"
    "Close the door.\n"
    "Open the valve.\n"
    "Check the gauge.\n"
    "Turn the dial.\n"
)


class DocStyleCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="doc_style_"))
        cls.repo = cls.tmp / "repo"
        cls.outside = cls.tmp / "outside"
        cls.outside.mkdir()
        cls.env = dict(
            os.environ,
            GIT_CONFIG_GLOBAL=os.devnull,
            GIT_CONFIG_NOSYSTEM="1",
            GIT_AUTHOR_NAME="T",
            GIT_AUTHOR_EMAIL="t@example.invalid",
            GIT_COMMITTER_NAME="T",
            GIT_COMMITTER_EMAIL="t@example.invalid",
        )
        cls.repo.mkdir()
        cls.git("init", "-q", "-b", "main")
        cls.git("config", "diff.renames", "false")
        cls.write("docs/a.md", CLEAN)
        cls.write("docs/b.md", ONE)
        cls.write("docs/lower.md", TWO)
        cls.write("docs/keep.md", ONE)
        cls.write("docs/del.md", ONE)
        cls.write("docs/ren.md", ONE)
        cls.write("docs/skip.md", CLEAN)
        cls.write("docs/note.txt", "plain\n")
        cls.write("other/c.md", CLEAN)
        cls.write("other/moved.md", ONE)
        cls.write("docs/two.md", TWO)
        cls.write("docs/zero.md", CLEAN)
        cls.write("docs/multi.md", MULTI)
        cls.write("other/old.md", CLEAN)
        cls.commit("root")
        cls.git("branch", "base")

        cls.branch("semi", lambda: cls.write("docs/a.md", ONE))
        cls.branch(
            "lowers",
            lambda: (
                cls.write("docs/lower.md", ONE),
                cls.write("docs/b.md", ONE + "Wait here.\n"),
            ),
        )
        cls.branch("newfile", lambda: cls.write("docs/new.md", ONE))
        cls.branch("deleted", lambda: (cls.repo / "docs/del.md").unlink())
        cls.branch("renamed", lambda: cls.git("mv", "docs/ren.md", "docs/ren2.md"))
        cls.branch(
            "perfile",
            lambda: (
                cls.write("docs/two.md", CLEAN),
                cls.write("docs/zero.md", ONE),
            ),
        )
        cls.branch("movedin", lambda: cls.git("mv", "other/moved.md", "docs/moved.md"))
        cls.branch("txt", lambda: cls.write("docs/note.txt", "plain; text\n"))
        cls.branch("skipfile", lambda: cls.write("docs/skip.md", ONE))
        cls.branch("bad", lambda: cls.write_bytes("docs/bad.md", b"\xff\xfe"))
        cls.branch(
            "ratelimit",
            lambda: (
                cls.git("mv", "docs/multi.md", "docs/multi2.md"),
                cls.write("docs/multi2.md", MULTI + "Wait here.\n"),
                cls.git("mv", "other/old.md", "other/new.md"),
                cls.write("other/new.md", "Something else entirely.\n"),
            ),
        )
        cls.branch("oddname", lambda: cls.write_bytes(os.fsdecode(b"docs/caf\xe9.txt"), b"x\n"))
        cls.branch("trivial", lambda: cls.write("docs/a.md", CLEAN + "Wait here.\n"))

        cls.git("checkout", "-q", "main")
        cls.write("docs/keep.md", CLEAN)
        cls.commit("main fixes keep")

        tree = cls.git("rev-parse", "base^{tree}").strip()
        cls.parentless = cls.git("commit-tree", tree, "-m", "orphan").strip()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def git(cls, *args):
        proc = subprocess.run(
            ["git", "-C", str(cls.repo), *args],
            capture_output=True,
            text=True,
            env=cls.env,
            check=True,
        )
        return proc.stdout

    @classmethod
    def write(cls, rel, text):
        cls.write_bytes(rel, text.encode("utf-8"))

    @classmethod
    def write_bytes(cls, rel, data):
        path = cls.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    @classmethod
    def commit(cls, message):
        cls.git("add", "-A")
        cls.git("commit", "-q", "-m", message)

    @classmethod
    def branch(cls, name, edit):
        cls.git("checkout", "-q", "-b", name, "base")
        edit()
        cls.commit(name)

    def check(self, *args, base="base", head=None, repo=True):
        cmd = [sys.executable, str(SCRIPT)]
        if repo:
            cmd += ["--repo", str(self.repo)]
        if base is not None:
            cmd += ["--base", base]
        if head is not None:
            cmd += ["--head", head]
        cmd += list(args)
        return subprocess.run(
            cmd, capture_output=True, text=True, env=self.env, cwd=self.outside
        )

    def test_head_above_base_exits_1_with_counts(self):
        proc = self.check("docs", head="semi")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        line = [l for l in proc.stdout.splitlines() if "docs/a.md" in l]
        self.assertEqual(len(line), 1)
        self.assertIn("base 0", line[0])
        self.assertIn("head 1", line[0])

    def test_one_file_lower_and_one_equal_exits_0(self):
        proc = self.check("docs", head="lowers")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("base 2, head 1", proc.stdout)
        self.assertIn("base 1, head 1", proc.stdout)

    def test_new_file_with_violation_exits_1(self):
        proc = self.check("docs", head="newfile")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("base 0, head 1", proc.stdout)

    def test_deleted_file_is_skipped(self):
        proc = self.check("docs", head="deleted")
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_unchanged_rename_exits_0(self):
        proc = self.check("docs", head="renamed")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("docs/ren2.md", proc.stdout)
        self.assertIn("base 1, head 1", proc.stdout)

    def test_comparison_is_per_file_not_total(self):
        proc = self.check("docs", head="perfile")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertIn("docs/two.md: base 2, head 0 (ok)", proc.stdout)
        self.assertIn("docs/zero.md: base 0, head 1 (regression)", proc.stdout)

    def test_file_moved_into_scope_keeps_original_base(self):
        proc = self.check("docs", head="movedin")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("docs/moved.md: base 1, head 1 (ok)", proc.stdout)

    def test_edited_rename_survives_low_rename_limit(self):
        self.git("config", "diff.renameLimit", "1")
        self.addCleanup(self.git, "config", "--unset", "diff.renameLimit")
        proc = self.check("docs", head="ratelimit")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("docs/multi2.md: base 1, head 1 (ok)", proc.stdout)

    def test_non_utf8_filename_is_printed_without_traceback(self):
        proc = self.check("docs", head="oddname")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertIn("skipped (not Markdown)", proc.stdout)

    def test_base_is_merge_base_not_tip(self):
        proc = self.check("docs", base="main", head="trivial")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("keep.md", proc.stdout)

    def test_non_markdown_is_skipped_and_printed(self):
        proc = self.check("docs", head="txt")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("docs/note.txt", proc.stdout)
        self.assertIn("skipped (not Markdown)", proc.stdout)

    def test_exclude_magic_is_honored(self):
        excluded = self.check("docs", ":(exclude)docs/skip.md", head="skipfile")
        self.assertEqual(excluded.returncode, 0, excluded.stderr)
        plain = self.check("docs", head="skipfile")
        self.assertEqual(plain.returncode, 1, plain.stderr)

    def test_wildcard_and_glob_pathspecs_match(self):
        for spec in ("docs/*.md", ":(glob)docs/**/*.md"):
            with self.subTest(spec=spec):
                proc = self.check(spec, head="semi")
                self.assertEqual(proc.returncode, 1, proc.stderr)

    def test_exit_2_domain(self):
        cases = {
            "unknown ref": (self.check("docs", head="nosuchref"), "unknown --head ref"),
            "no merge base": (self.check("docs", head=self.parentless), "no merge base"),
            "unmatched pathspec": (
                self.check("nosuch/", head="semi"),
                "pathspec matches no path",
            ),
            "non-utf8": (self.check("docs", head="bad"), "not valid UTF-8"),
            "missing pathspec": (self.check(head="semi"), "pathspecs"),
        }
        for name, (proc, cause) in cases.items():
            with self.subTest(name):
                self.assertEqual(proc.returncode, 2, proc.stdout)
                self.assertIn(cause, proc.stderr)

    def test_dirty_tree_does_not_change_result_or_index(self):
        self.git("checkout", "-q", "semi")
        clean = self.check("docs", head="semi")
        self.assertEqual(clean.returncode, 1, clean.stderr)
        self.write("docs/a.md", CLEAN)
        self.write("docs/b.md", ONE + "Staged line.\n")
        self.git("add", "docs/b.md")
        os.utime(self.repo / "other/c.md", (978307200, 978307200))
        index = self.repo / ".git" / "index"
        before = (
            hashlib.sha256(index.read_bytes()).hexdigest(),
            (self.repo / "docs/a.md").read_bytes(),
            (self.repo / "docs/b.md").read_bytes(),
        )
        dirty = self.check("docs", head="semi")
        after = (
            hashlib.sha256(index.read_bytes()).hexdigest(),
            (self.repo / "docs/a.md").read_bytes(),
            (self.repo / "docs/b.md").read_bytes(),
        )
        self.assertEqual(dirty.returncode, clean.returncode)
        self.assertEqual(dirty.stdout, clean.stdout)
        self.assertEqual(before, after)

    def test_unexpected_failure_exits_2_without_traceback(self):
        empty = self.tmp / "empty_path"
        empty.mkdir(exist_ok=True)
        env = dict(self.env, PATH=str(empty))
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(self.repo),
             "--base", "main", "docs"],
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertTrue(proc.stderr.startswith("error:"), proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()
