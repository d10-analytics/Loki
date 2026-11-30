#!/usr/bin/env python3
"""Ratchet check of documentation style between a merge base and a head.

For every Markdown file that changed inside the given pathspecs, including a
file moved into them from outside, the script lints the file's content at the
merge base (for a rename, the old path's content) and at the head with the
vendored ``ste_lint.py`` and compares the hard-violation counts. A file whose
head count exceeds its base count is a regression.

Exit status: 0 no regression, 1 at least one regression, 2 an error (unknown
ref, no merge base, unmatched pathspec, non-UTF-8 Markdown, linter failure,
usage error).

The script reads Git objects and refs only. It never touches the index or the
work tree and writes no file.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

LINTER = Path(__file__).resolve().parent / "ste_lint.py"


def show(text):
    """Return text that prints on any stream, even for non-UTF-8 file names."""
    return os.fsencode(text).decode("utf-8", "backslashreplace")


class CheckError(Exception):
    """An error that maps to exit status 2."""


def git(repo, *args, check=True):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    proc = subprocess.run(
        ["git", "-C", repo, *args],
        capture_output=True,
        env=env,
    )
    if check and proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", "replace").strip()
        raise CheckError(f"git {' '.join(args[:2])} failed: {detail}")
    return proc


def require_commit(repo, ref, label):
    if ref.startswith("-") or git(
        repo, "cat-file", "-e", f"{ref}^{{commit}}", check=False
    ).returncode != 0:
        raise CheckError(f"unknown {label} ref: {show(ref)}")


def merge_base(repo, base, head):
    proc = git(repo, "merge-base", base, head, check=False)
    sha = proc.stdout.decode("ascii", "replace").strip()
    if proc.returncode != 0 or not sha:
        raise CheckError(f"no merge base between {show(base)} and {show(head)}")
    return sha


def has_exclude_magic(pathspec):
    if pathspec.startswith(":(") and ")" in pathspec:
        magic = pathspec[2 : pathspec.index(")")].split(",")
        return "exclude" in magic
    return pathspec[:2] in (":!", ":^")


def check_pathspec_matches(repo, pathspecs, commits):
    empty_tree = (
        git(repo, "hash-object", "-t", "tree", "/dev/null").stdout.decode().strip()
    )
    for spec in pathspecs:
        if has_exclude_magic(spec):
            continue
        matched = False
        for commit in commits:
            out = git(
                repo, "diff", "--name-only", empty_tree, commit, "--", spec
            ).stdout
            if out.strip():
                matched = True
                break
        if not matched:
            raise CheckError(f"pathspec matches no path at the merge base or head: {show(spec)}")


def parse_name_status(out):
    tokens = out.split(b"\0")
    if tokens and tokens[-1] == b"":
        tokens.pop()
    entries = []
    i = 0
    while i < len(tokens):
        status = tokens[i].decode("ascii", "replace")
        if status[:1] in ("R", "C"):
            entries.append((status[:1], os.fsdecode(tokens[i + 2]), os.fsdecode(tokens[i + 1])))
            i += 3
        else:
            entries.append((status[:1], os.fsdecode(tokens[i + 1]), None))
            i += 2
    return entries


def changed_files(repo, base_sha, head, pathspecs):
    # The pathspec-limited diff selects the in-scope entries, so Git applies
    # every pathspec rule and unrelated changes cannot exhaust its rename
    # budget. A whole-tree diff is consulted only for in-scope additions, to
    # find the original path of a file moved in from outside, and for in-scope
    # deletions, to drop files moved out of scope.
    entries = parse_name_status(
        git(
            repo, "diff", "-z", "--name-status", "-M", base_sha, head, "--", *pathspecs
        ).stdout
    )
    if not any(status in ("A", "D") for status, _, _ in entries):
        return entries
    whole = parse_name_status(
        git(repo, "diff", "-z", "--name-status", "-M", base_sha, head).stdout
    )
    in_scope = {path for _, path, _ in entries}
    moved_from = {
        path: old for status, path, old in whole if status == "R" and old is not None
    }
    moved_out = {
        old
        for status, path, old in whole
        if status == "R" and old is not None and path not in in_scope
    }
    result = []
    for status, path, old in entries:
        if status == "A" and path in moved_from:
            result.append(("R", path, moved_from[path]))
        elif status == "D" and path in moved_out:
            continue
        else:
            result.append((status, path, old))
    return result


def blob_text(repo, commit, path):
    proc = git(repo, "cat-file", "blob", f"{commit}:{path}", check=False)
    if proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", "replace").strip()
        raise CheckError(f"cannot read {show(path)} at {commit}: {detail}")
    try:
        proc.stdout.decode("utf-8")
    except UnicodeDecodeError:
        raise CheckError(f"{show(path)} at {commit} is not valid UTF-8") from None
    return proc.stdout


def hard_count(content, label):
    proc = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", str(LINTER), "--json"],
        input=content,
        capture_output=True,
    )
    if proc.returncode not in (0, 1):
        detail = proc.stderr.decode("utf-8", "replace").strip()
        raise CheckError(f"linter exited {proc.returncode} on {label}: {detail}")
    try:
        count = json.loads(proc.stdout.decode("utf-8"))["hard_count"]
    except (ValueError, KeyError, TypeError):
        raise CheckError(f"linter output for {label} has no hard_count") from None
    if isinstance(count, bool) or not isinstance(count, int):
        raise CheckError(f"linter output for {label} has no integer hard_count")
    return count


def run(repo, base, head, pathspecs):
    require_commit(repo, base, "--base")
    require_commit(repo, head, "--head")
    base_sha = merge_base(repo, base, head)
    check_pathspec_matches(repo, pathspecs, (base_sha, head))
    regressions = 0
    for status, path, old_path in changed_files(repo, base_sha, head, pathspecs):
        name = show(path)
        if not path.endswith(".md"):
            print(f"{name}: skipped (not Markdown)")
            continue
        if status == "D":
            print(f"{name}: deleted, skipped")
            continue
        head_count = hard_count(blob_text(repo, head, path), f"{name} at head")
        if status == "A":
            base_count = 0
        else:
            source = old_path if old_path is not None else path
            base_count = hard_count(
                blob_text(repo, base_sha, source), f"{show(source)} at merge base"
            )
        verdict = "regression" if head_count > base_count else "ok"
        print(f"{name}: base {base_count}, head {head_count} ({verdict})")
        if head_count > base_count:
            regressions += 1
    return 1 if regressions else 0


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: error: {message}\n")


def main(argv=None):
    parser = Parser(description="Ratchet check of documentation style.")
    parser.add_argument("--repo", required=True, help="repository path")
    parser.add_argument("--base", required=True, help="base ref")
    parser.add_argument("--head", default="HEAD", help="head ref (default HEAD)")
    parser.add_argument("pathspecs", nargs="+", help="Git pathspecs limiting the check")
    args = parser.parse_args(argv)
    try:
        status = run(args.repo, args.base, args.head, args.pathspecs)
        sys.stdout.flush()
        return status
    except CheckError as exc:
        return fail(str(exc))
    except Exception as exc:
        return fail(f"{type(exc).__name__}: {exc}")


def fail(message):
    """Report an error on stderr and return exit status 2, never raising."""
    try:
        print(f"error: {show(message)}", file=sys.stderr)
        sys.stderr.flush()
    except Exception:
        pass
    return 2


def entry():
    status = main()
    for stream, fd in ((sys.stdout, 1), (sys.stderr, 2)):
        try:
            stream.flush()
        except Exception:
            # Keep the interpreter's exit-time flush from replacing the status.
            try:
                os.dup2(os.open(os.devnull, os.O_WRONLY), fd)
            except OSError:
                pass
    return status


if __name__ == "__main__":
    sys.exit(entry())
