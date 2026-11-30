"""Fail when a home path or an email address enters a tracked file.

The scan lists the repository's tracked files and checks each file's text
against every class below. It runs over the real tree, so a stray path or
address fails the suite until the text changes.
"""
import os
import re
import subprocess
import tempfile
import unittest
from collections import namedtuple
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
TEST_FILE = Path(__file__).resolve()
OWN_PATH = TEST_FILE.relative_to(REPOSITORY_ROOT).as_posix()

Hit = namedtuple("Hit", "path name line")

HOME_PATH = "home-path"
EMAIL_ADDRESS = "email-address"

_EMAIL_PATTERN = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"

# The paths and addresses below are split or joined at run time, so this file's
# own text cannot match a pattern it defines.
def _home_path_pattern():
    return "|".join(
        (
            "/" + "home" + "/" + r"[^/" + r"\s]+/",
            "/" + "Users/",
            "C:" + "\\\\" + "Users" + "\\\\",
        )
    )


CLASS_PATTERNS = (
    (HOME_PATH, re.compile(_home_path_pattern())),
    (EMAIL_ADDRESS, re.compile(_EMAIL_PATTERN)),
)


def _line_number(text, offset):
    return text.count("\n", 0, offset) + 1


def _email_is_allowed(address):
    domain = address.rsplit("@", 1)[1]
    return domain.endswith(".invalid") or address == "git" + "@" + "github.com"


def scan_tree(files, patterns):
    """Return the sorted hits of one tracked tree.

    Each of ``files`` is a ``(path, text)`` pair and ``patterns`` holds
    ``(class name, compiled pattern)`` pairs.
    """
    hits = []
    for path, text in files:
        for name, pattern in patterns:
            for match in pattern.finditer(text):
                if name == EMAIL_ADDRESS and _email_is_allowed(match.group(0)):
                    continue
                hits.append(Hit(path, name, _line_number(text, match.start())))
    return sorted(hits)


def tracked_names(root=REPOSITORY_ROOT, environment=None):
    """Return the tracked paths of ``root``, or raise instead of skipping."""
    if not root.is_dir():
        raise RuntimeError(f"no checkout at {root}")
    try:
        completed = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=root,
            capture_output=True,
            env=environment,
            check=False,
        )
    except OSError as error:
        raise RuntimeError(f"git is not available: {error}") from error
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"git ls-files failed in {root}: {detail}")
    names = [os.fsdecode(name) for name in completed.stdout.split(b"\0") if name]
    if not names:
        raise RuntimeError(f"git ls-files listed no file under {root}")
    return names


def read_text(path):
    """Return the text of ``path``, or raise for a file that is not UTF-8."""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise RuntimeError(f"{path} is not valid UTF-8") from error
    except OSError as error:
        raise RuntimeError(f"cannot read {path}: {error}") from error


def read_tracked_files(root=REPOSITORY_ROOT, environment=None):
    """Return every tracked ``(path, text)`` pair under ``root``."""
    return [
        (name, read_text(root / name)) for name in tracked_names(root, environment)
    ]


class TrackedTreeTests(unittest.TestCase):
    def test_the_tracked_tree_carries_no_home_path_or_address(self):
        files = read_tracked_files()
        names = [path for path, _ in files]
        self.assertIn(OWN_PATH, names)
        self.assertIn("agents/claude/task-implementer.md", names)
        self.assertEqual([], scan_tree(files, CLASS_PATTERNS))


class ScannerTests(unittest.TestCase):
    @staticmethod
    def scan(text):
        return scan_tree([("notes.txt", text)], CLASS_PATTERNS)

    def test_home_directory_paths_of_each_platform_are_hits(self):
        user = "alice"
        cases = {
            "unix": "/" + "home" + "/" + user + "/notes.md",
            "macos": "/" + "Users" + "/" + user + "/notes.md",
            "windows": "C:" + "\\" + "Users" + "\\" + user + "\\" + "notes.md",
        }
        for label, text in cases.items():
            with self.subTest(label):
                hits = self.scan("see " + text + " here\n")
                self.assertEqual([Hit("notes.txt", HOME_PATH, 1)], hits)

    def test_a_user_name_outside_a_path_is_not_a_hit(self):
        self.assertEqual([], self.scan("the alice login\n"))

    def test_addresses_at_a_reserved_or_source_host_are_not_hits(self):
        cases = (
            "t" + "@" + "example.invalid",
            "git" + "@" + "github.com",
            "actions/checkout@v4",
            "t" + "@" + "t",
        )
        for address in cases:
            with self.subTest(address):
                self.assertEqual([], self.scan("mail " + address + "\n"))

    def test_address_at_a_real_domain_is_a_hit(self):
        address = "t" + "@" + "example.com"
        hits = self.scan("mail " + address + "\n")
        self.assertEqual([Hit("notes.txt", EMAIL_ADDRESS, 1)], hits)

    def test_this_file_has_no_hit(self):
        files = [(OWN_PATH, read_text(TEST_FILE))]
        self.assertEqual([], scan_tree(files, CLASS_PATTERNS))


class RealScanFailureTests(unittest.TestCase):
    def test_a_missing_git_fails_the_listing(self):
        with tempfile.TemporaryDirectory() as empty:
            with self.assertRaises(RuntimeError) as caught:
                tracked_names(REPOSITORY_ROOT, {"PATH": empty})
        self.assertIn("git is not available", str(caught.exception))

    def test_a_missing_checkout_fails_the_listing(self):
        with tempfile.TemporaryDirectory() as parent:
            with self.assertRaises(RuntimeError) as caught:
                tracked_names(Path(parent) / "absent")
        self.assertIn("no checkout", str(caught.exception))

    def test_a_listed_file_that_is_not_utf8_fails_the_scan(self):
        environment = {
            "PATH": os.environ.get("PATH", ""),
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
        }
        with tempfile.TemporaryDirectory() as parent:
            root = Path(parent)
            subprocess.run(
                ["git", "init", "-q", str(root)],
                check=True,
                capture_output=True,
                env=environment,
            )
            (root / "binary.bin").write_bytes(b"\xff\xfe notes\n")
            subprocess.run(
                ["git", "-C", str(root), "add", "-f", "binary.bin"],
                check=True,
                capture_output=True,
                env=environment,
            )
            with self.assertRaises(RuntimeError) as caught:
                read_tracked_files(root)
        self.assertIn("not valid UTF-8", str(caught.exception))


def _isolated_git_environment():
    return {
        "PATH": os.environ.get("PATH", ""),
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
    }


class ListingFailureTests(unittest.TestCase):
    """A listing that is not a real, populated checkout fails instead of passing."""

    def test_a_folder_that_is_not_a_checkout_fails_the_listing(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(RuntimeError) as caught:
                tracked_names(Path(folder), _isolated_git_environment())
        self.assertIn("git ls-files failed", str(caught.exception))

    def test_a_checkout_that_tracks_no_file_fails_the_listing(self):
        environment = _isolated_git_environment()
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(
                ["git", "init", "-q", folder],
                check=True,
                capture_output=True,
                env=environment,
            )
            with self.assertRaises(RuntimeError) as caught:
                tracked_names(Path(folder), environment)
        self.assertIn("listed no file", str(caught.exception))

    def test_names_with_spaces_newlines_and_non_ascii_letters_are_read(self):
        environment = _isolated_git_environment()
        wanted = ["plain.txt", "with space.txt", "line\nbreak.txt", "café.txt"]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run(
                ["git", "init", "-q", folder],
                check=True,
                capture_output=True,
                env=environment,
            )
            for name in wanted:
                (root / name).write_text("text of " + name, encoding="utf-8")
            subprocess.run(
                ["git", "-C", folder, "add", "--", *wanted],
                check=True,
                capture_output=True,
                env=environment,
            )
            listed = read_tracked_files(root, environment)
        self.assertEqual(
            sorted((name, "text of " + name) for name in wanted), sorted(listed)
        )


class MatchingBoundaryTests(unittest.TestCase):
    """The classes match exactly what they define, no more and no less."""

    @staticmethod
    def scan(text):
        return scan_tree([("notes.txt", text)], CLASS_PATTERNS)

    def test_a_home_path_of_any_user_name_is_a_hit(self):
        for user in ("alice", "build-agent", "u_1"):
            with self.subTest(user):
                hits = self.scan("/" + "home" + "/" + user + "/x\n")
                self.assertEqual([HOME_PATH], [hit.name for hit in hits])

    def test_addresses_next_to_punctuation_or_a_longer_host_are_judged_whole(self):
        local = "t"
        at = "@"
        cases = (
            (local + at + "example.com.", [EMAIL_ADDRESS]),
            (local + at + "mail.example.com", [EMAIL_ADDRESS]),
            (local + at + "sub.example.invalid", []),
            (local + at + "example.invalid.com", [EMAIL_ADDRESS]),
            ("x" + "git" + at + "github.com", [EMAIL_ADDRESS]),
            ("git" + at + "github.com.example.org", [EMAIL_ADDRESS]),
            ("git" + at + "github.com.", []),
        )
        for text, expected in cases:
            with self.subTest(text):
                hits = self.scan("mail " + text + "\n")
                self.assertEqual(expected, [hit.name for hit in hits])

    def test_a_hit_reports_no_matched_text(self):
        user = "alice"
        text = "/" + "home" + "/" + user + "/x " + "t" + "@" + "example.com\n"
        shown = repr(self.scan(text))
        for secret in (user, "example.com"):
            self.assertNotIn(secret, shown)


if __name__ == "__main__":
    unittest.main()
