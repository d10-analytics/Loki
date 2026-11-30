"""File, move, resolve and index system-review entries.

A repository's review folder is
``<spec-root>/<Repository>/Under_Development/system_review/``. Every finding,
from first observation to closure, is one Markdown file whose header bullets
hold its fields. The file lives in exactly one place, chosen by its fields:

- ``inbox/`` while its status is ``new`` and its system is unknown;
- ``systems/<system>/open/`` while its status is open;
- ``systems/<system>/closed/`` once it is fixed, discarded or accepted.

``systems/_unassigned/`` holds triaged entries that no system owns (repository-
wide documents, specification packages, workspace tooling). Owner questions live
in ``questions/``. IDs are UUID4 values, so filing never needs a shared counter;
entries are cited by ``F-`` or ``Q-`` plus the first eight hex digits. Entries
migrated from the numbered registry keep their old number as ``Legacy ID`` and
resolve by it.

The review folder is named by ``--review-dir``, or else built from ``--repo``
under the specification root that ``SPEC_ROOT`` names. That root must be an
existing directory, and ``--repo`` is required unless ``--review-dir`` is given.
Without ``--repo`` the product name comes from the review folder's path. The
code root that holds product clones is ``CODE_ROOT``, else the current folder.

``index`` regenerates ``index.md`` from the files and reports every entry whose
fields and location disagree, so the folder never needs a hand-kept table. ``set``
regenerates it too; ``new`` does not, because many concurrent sessions file entries.
``index`` also lists every ``specced`` finding whose package has reached ``Done``. That
list is a prompt to re-check, not a problem: ``Done`` does not prove a merge.
"""

from __future__ import annotations

import argparse
import glob
import os
import re
import subprocess
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path

# Run from the command line the script's folder is already on the path; a test
# loading this file by path needs it for the locator import.
_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.append(_SCRIPTS_DIR)
import locations  # noqa: E402

UNASSIGNED = "_unassigned"
UNKNOWN = "unknown"
OPEN_STATUSES = ("new", "seeded", "confirmed", "question", "batched", "specced")
CLOSED_STATUSES = ("fixed", "discarded", "accepted")
QUESTION_STATUSES = ("open", "answered")
REQUIRED_FIELDS = ("ID", "Status", "Repo", "System")
# Raw observations may use any field names; triage normalizes them before leaving `new`.
TRIAGED_FIELDS = ("Kind",)
FIELD_ORDER = (
    "ID", "Status", "Repo", "Commit", "Location", "System", "Also affects", "Kind",
    "Severity", "Batch", "Spec", "Found while", "Possible duplicate of",
)
_FIELD = re.compile(r"^- ([A-Z][A-Za-z /-]*?): ?(.*)$")
# What `new` writes for a field or section the reporter has not filled in. A header value
# or a whole body line equal to one of these means the entry was filed unfinished.
PLACEHOLDER_FIELDS = {
    "Commit": "<full SHA>", "Location": "<path:line>", "Kind": "<kind>",
    "Severity": "<high | medium | low>", "Found while": "<what you were doing>",
}
OBSERVATION_PLACEHOLDER = "<What the code does, with a short verbatim excerpt.>"
CONSEQUENCE_PLACEHOLDER = "<Concrete failure scenario or consequence.>"
QUESTION_PLACEHOLDER = "<What users see, why it looks wrong, recommendation, one decision.>"
PLACEHOLDER_LINES = (OBSERVATION_PLACEHOLDER, CONSEQUENCE_PLACEHOLDER, QUESTION_PLACEHOLDER)
_SHORT = re.compile(r"^[FQ]-([0-9a-f]{8})$")
_SPEC_LINK = re.compile(r"^\[[^\]]*\]\(([^)]*)\)")


@dataclass
class Entry:
    path: Path
    title: str
    fields: dict[str, str]

    @property
    def id(self) -> str:
        return self.fields.get("ID", "")

    @property
    def short(self) -> str:
        return self.id[:8]

    @property
    def is_question(self) -> bool:
        return self.path.parent.name == "questions"

    @property
    def cite(self) -> str:
        return f"{'Q' if self.is_question else 'F'}-{self.short}"


def review_dir(repo: str | None, override: str | None) -> Path:
    """Return the review folder, from ``override`` or from the specification root.

    ``main`` requires the product folder whenever no override names the folder.
    """
    if override:
        return Path(override).expanduser().resolve()
    return locations.specification_root() / repo / "Under_Development" / "system_review"


def repository(root: Path) -> str:
    """Return the product name from a review folder's path."""
    return root.parent.parent.name


def parse(path: Path) -> Entry:
    """Read the title and the header bullet block.

    A line of the header block that is not a field continues the previous field, whether or
    not it is indented; the block ends at the first blank line.
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    title = lines[0][2:].strip() if lines and lines[0].startswith("# ") else ""
    fields: dict[str, str] = {}
    key = None
    started = False
    for line in lines[1:]:
        match = _FIELD.match(line)
        if match:
            key = match.group(1)
            fields[key] = match.group(2).strip()
            started = True
        elif started and key and line.strip():
            fields[key] += "\n" + line.strip()
        elif started:
            break
    return Entry(path, title, fields)


def _header_block(lines: list[str]) -> tuple[int, int]:
    """Return the [start, end) line range of the header bullet block."""
    start = next((i for i, line in enumerate(lines) if _FIELD.match(line)), None)
    if start is None:
        return (min(2, len(lines)), min(2, len(lines)))
    end = start
    while end < len(lines) and lines[end].strip():
        end += 1
    return (start, end)


def set_field(text: str, key: str, value: str) -> str:
    """Replace a header field (with its continuation lines) or insert it in field order."""
    lines = text.splitlines()
    values = value.splitlines() or [""]
    rendered = [f"- {key}: {values[0]}"] + [f"  {extra}" for extra in values[1:]]
    start, end = _header_block(lines)
    rank = FIELD_ORDER.index(key) if key in FIELD_ORDER else len(FIELD_ORDER)
    position = end
    index = start
    while index < end:
        match = _FIELD.match(lines[index])
        stop = index + 1
        while stop < end and not _FIELD.match(lines[stop]):
            stop += 1
        if match and match.group(1) == key:
            lines[index:stop] = rendered
            return "\n".join(lines) + "\n"
        other = match.group(1) if match else ""
        if position == end and (FIELD_ORDER.index(other) if other in FIELD_ORDER
                                else len(FIELD_ORDER)) > rank:
            position = index
        index = stop
    lines[position:position] = rendered
    return "\n".join(lines) + "\n"


def slug(title: str) -> str:
    text = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return text[:60].rstrip("-") or "entry"


def entries(root: Path) -> list[Entry]:
    paths = list((root / "inbox").glob("*.md")) if (root / "inbox").is_dir() else []
    paths += list((root / "questions").glob("*.md")) if (root / "questions").is_dir() else []
    for system in sorted((root / "systems").glob("*")) if (root / "systems").is_dir() else []:
        for state in ("open", "closed"):
            paths += list((system / state).glob("*.md"))
    return [parse(path) for path in sorted(paths)]


def expected_dir(root: Path, entry: Entry) -> Path:
    if entry.is_question:
        return root / "questions"
    status = entry.fields.get("Status", "")
    system = entry.fields.get("System", UNKNOWN) or UNKNOWN
    if system == UNKNOWN:
        return root / ("inbox" if status == "new" else f"systems/{UNASSIGNED}/{_state(status)}")
    return root / "systems" / system / _state(status)


def _state(status: str) -> str:
    return "closed" if status in CLOSED_STATUSES else "open"


def resolve(root: Path, key: str) -> Entry:
    match = _SHORT.match(key)
    wanted = match.group(1) if match else key.lower()
    found = [
        entry for entry in entries(root)
        if entry.id == wanted or entry.short == wanted
        or entry.fields.get("Legacy ID", "") == key
    ]
    if len(found) != 1:
        raise SystemExit(f"{key}: {'no entry' if not found else 'ambiguous'} in {root}")
    return found[0]


def systems(root: Path) -> set[str]:
    base = root / "systems"
    return {path.name for path in base.iterdir() if path.is_dir()} if base.is_dir() else set()


def code_root() -> Path:
    """Return the folder that holds the product clones: ``CODE_ROOT`` or this folder."""
    return Path(os.environ.get("CODE_ROOT") or Path.cwd())


def checkout(repo: str) -> Path:
    """Return the product's clone under the code root."""
    return code_root() / repo


def declared_on_main(repo: str, system: str) -> bool:
    """Whether the repository's ``origin/main`` defines ``system``.

    A review folder gains a system's folder with its first entry, so the folder listing alone
    would refuse most real systems. The checkout may be on any branch; only committed main
    counts, so a typo or an unmerged definition is still refused.
    """
    result = subprocess.run(
        ["git", "-C", str(checkout(repo)), "cat-file", "-e",
         f"origin/main:docs/systems/{system}/system.toml"],
        capture_output=True, check=False,
    )
    return result.returncode == 0


def place(root: Path, entry: Entry) -> Path:
    """Move an entry to the folder its fields require and return its new path."""
    target_dir = expected_dir(root, entry)
    repo = repository(root)
    system = entry.fields.get("System", UNKNOWN)
    if (not entry.is_question and system not in (UNKNOWN, UNASSIGNED)
            and system not in systems(root) and not declared_on_main(repo, system)):
        raise SystemExit(
            f"unknown system {system!r}: no folder here and no "
            f"docs/systems/{system}/system.toml on origin/main in {checkout(repo)}; "
            f"known folders: {', '.join(sorted(systems(root)))}"
        )
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / entry.path.name
    if target != entry.path:
        if target.exists():
            raise SystemExit(f"{target} already exists")
        entry.path.rename(target)
    return target


def command_new(args: argparse.Namespace) -> int:
    root = review_dir(args.repo, args.review_dir)
    product = root.parent.parent
    if not args.review_dir and not product.is_dir():
        raise SystemExit(
            f"no product folder at {product}; create it once or pass --review-dir"
        )
    taken = {entry.short for entry in entries(root)}
    identifier = str(uuid.uuid4())
    while identifier[:8] in taken:
        identifier = str(uuid.uuid4())
    body_file = Path(args.body_file).read_text(encoding="utf-8").strip() if args.body_file else None
    if body_file is not None and not body_file:
        raise SystemExit("--body-file is empty")
    if args.question:
        fields = {"ID": identifier, "Status": "open", "Findings": args.findings or ""}
        body = "\n" + (body_file or f"## Question\n\n{QUESTION_PLACEHOLDER}") + "\n"
    else:
        fields = {
            "ID": identifier, "Status": "new", "Repo": args.repo or repository(root),
            "Commit": args.commit or PLACEHOLDER_FIELDS["Commit"],
            "Location": "\n".join(args.location) if args.location else PLACEHOLDER_FIELDS["Location"],
            "System": args.system,
        }
        if args.also_affects:
            fields["Also affects"] = args.also_affects
        fields.update({
            "Kind": args.kind or PLACEHOLDER_FIELDS["Kind"],
            "Severity": args.severity or PLACEHOLDER_FIELDS["Severity"],
            "Found while": args.found_while or PLACEHOLDER_FIELDS["Found while"],
            "Possible duplicate of": args.duplicate or "none found",
        })
        body = "\n" + (body_file or (
            f"## Observation\n\n{OBSERVATION_PLACEHOLDER}\n"
            f"\n## Why it matters\n\n{CONSEQUENCE_PLACEHOLDER}")) + "\n"
    header = "\n".join(
        f"- {key}: " + value.replace("\n", "\n  ") for key, value in fields.items())
    directory = root / "questions" if args.question else None
    entry_path = (directory or root / "inbox") / f"{identifier[:8]}-{slug(args.title)}.md"
    entry_path.parent.mkdir(parents=True, exist_ok=True)
    entry_path.write_text(f"# {args.title}\n\n{header}\n{body}", encoding="utf-8")
    entry = parse(entry_path)
    try:
        path = place(root, entry)
    except SystemExit:
        entry_path.unlink()
        raise
    print(f"{entry.cite}\t{path}")
    return 0


def command_set(args: argparse.Namespace) -> int:
    root = review_dir(args.repo, args.review_dir)
    entry = resolve(root, args.id)
    allowed = QUESTION_STATUSES if entry.is_question else OPEN_STATUSES + CLOSED_STATUSES
    if args.status and args.status not in allowed:
        raise SystemExit(f"status must be one of {', '.join(allowed)}")
    original = entry.path.read_text(encoding="utf-8")
    text = original
    for key, value in (("Status", args.status), ("System", args.system),
                       ("Batch", args.batch), ("Spec", args.spec)):
        if value is not None:
            text = set_field(text, key, value)
    entry.path.write_text(text, encoding="utf-8")
    try:
        path = place(root, parse(entry.path))
    except SystemExit:
        entry.path.write_text(original, encoding="utf-8")
        raise
    write_index(root, entries(root))
    print(f"{entry.cite}\t{path}")
    return 0


def command_resolve(args: argparse.Namespace) -> int:
    entry = resolve(review_dir(args.repo, args.review_dir), args.id)
    print(f"{entry.cite}\t{entry.path}")
    return 0


def unfinished(entry: Entry) -> list[str]:
    """Report header values and body lines that are still the template's placeholder text."""
    found = [f"{key} is still the template placeholder {value!r}"
             for key, value in PLACEHOLDER_FIELDS.items()
             if entry.fields.get(key, "").strip() == value]
    body = entry.path.read_text(encoding="utf-8").splitlines()
    found += [f"body still has the template placeholder {line!r}" for line in PLACEHOLDER_LINES
              if any(text.strip() == line for text in body)]
    return found


def problems(root: Path, found: list[Entry]) -> list[str]:
    issues = []
    known = systems(root)
    seen: dict[str, Path] = {}
    legacy: dict[str, Path] = {}
    for entry in found:
        where = entry.path.relative_to(root)
        required = ("ID", "Status") if entry.is_question else REQUIRED_FIELDS
        if not entry.is_question and entry.fields.get("Status") not in (None, "new"):
            required += TRIAGED_FIELDS
        missing = [key for key in required if not entry.fields.get(key)]
        if missing:
            issues.append(f"{where}: missing {', '.join(missing)}")
            continue
        try:
            if str(uuid.UUID(entry.id)) != entry.id:
                raise ValueError
        except ValueError:
            issues.append(f"{where}: ID is not a canonical UUID")
            continue
        if not entry.path.name.startswith(entry.short + "-"):
            issues.append(f"{where}: file name does not start with {entry.short}-")
        issues.extend(f"{where}: {text}" for text in unfinished(entry))
        status = entry.fields["Status"]
        allowed = QUESTION_STATUSES if entry.is_question else OPEN_STATUSES + CLOSED_STATUSES
        if status not in allowed:
            issues.append(f"{where}: status {status!r} is not one of {', '.join(allowed)}")
        system = entry.fields.get("System", UNKNOWN)
        if not entry.is_question and system not in (UNKNOWN, UNASSIGNED) and system not in known:
            issues.append(f"{where}: system {system!r} has no folder")
        if entry.path.parent != expected_dir(root, entry):
            issues.append(f"{where}: belongs in {expected_dir(root, entry).relative_to(root)}/")
        for table, key in ((seen, entry.short), (legacy, entry.fields.get("Legacy ID"))):
            if key and key in table:
                issues.append(f"{where}: duplicates {key} in {table[key].relative_to(root)}")
            elif key:
                table[key] = entry.path
    return issues


def review_state(root: Path, system: str) -> dict[str, str]:
    path = root / "systems" / system / "review.md"
    return parse(path).fields if path.is_file() else {}


def package_name(spec: str) -> str:
    """Return the package folder named by a **Spec** field, in any form entries have used.

    The forms are ``Repo/name (Package ID x)``, ``Repo/Stage/name``, a relative path to the
    package's ``spec.md``, and a Markdown link to that path.
    """
    lines = spec.splitlines()
    text = lines[0].strip() if lines else ""
    link = _SPEC_LINK.match(text)
    if link:
        text = link.group(1)
    token = text.split()[0].strip("`,") if text.split() else ""
    return token.removesuffix("/spec.md").rstrip("/").rsplit("/", 1)[-1]


def ready_to_recheck(root: Path, found: list[Entry]) -> list[tuple[Entry, str]]:
    """Return the specced findings whose package is in ``Done``, with the package name.

    Packages sit directly in ``Done`` or one level down, under a split parent's folder.
    """
    done = root.parent.parent / "Done"
    ready = []
    for entry in found:
        if entry.is_question or entry.fields.get("Status") != "specced":
            continue
        name = package_name(entry.fields.get("Spec", ""))
        if name and ((done / name).is_dir() or any(done.glob(f"*/{glob.escape(name)}"))):
            ready.append((entry, name))
    return ready


def render_index(root: Path, found: list[Entry]) -> str:
    findings = [entry for entry in found if not entry.is_question]
    names = sorted(systems(root) - {UNASSIGNED}) + ([UNASSIGNED] if UNASSIGNED in systems(root) else [])
    out = [
        f"# {root.parent.parent.name} system review index",
        "",
        "Generated by `.agent-workflow/scripts/review_entry.py index`; do not edit by hand.",
        "The procedure is in [README.md](README.md).",
        "",
        f"Inbox (unsorted, status `new`): {sum(1 for e in findings if e.path.parent.name == 'inbox')}",
        "",
        "## Systems",
        "",
        "| System | Review | Lines | Reviewed | Checks | New | Seeded | Confirmed | Question | Batched | Specced | Closed |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name in names:
        mine = [e for e in findings if e.path.parent.parent.name == name and e.path.parent.parent.parent.name == "systems"]
        state = review_state(root, name)
        counts = [sum(1 for e in mine if e.fields.get("Status") == s) for s in OPEN_STATUSES]
        closed = sum(1 for e in mine if e.fields.get("Status") in CLOSED_STATUSES)
        out.append(
            f"| [{name}](systems/{name}/) | {state.get('Status', '')} | {state.get('Lines', '')} | "
            f"{state.get('Reviewed', '')} | {state.get('Checks', '')} | "
            + " | ".join(str(count) for count in counts) + f" | {closed} |"
        )
    out += [
        "",
        "## Ready to re-check",
        "",
        "Specced findings whose package reached `Done`. `Done` does not prove a merge: once the",
        "package is merged, re-check each finding against `main`, then `set --status fixed`.",
        "",
    ]
    ready = ready_to_recheck(root, found)
    out += [f"- {entry.cite} ({package}) {entry.title}" for entry, package in ready] or ["None."]
    out += ["", "## Open findings", ""]
    for name in names:
        mine = [e for e in findings if e.path.parent.parent.name == name
                and e.path.parent.name == "open"]
        others = [e for e in findings if e.path.parent.name == "open"
                  and name in [s.strip() for s in e.fields.get("Also affects", "").split(",")]]
        if not mine and not others:
            continue
        out += [f"### {name}", "", "| ID | Status | Kind | Severity | Title |", "|---|---|---|---|---|"]
        for entry in mine + others:
            label = entry.cite + (f" ({entry.fields['Legacy ID']})" if entry.fields.get("Legacy ID") else "")
            owner = "" if entry in mine else f" (owned by {entry.fields.get('System')})"
            link = entry.path.relative_to(root).as_posix()
            out.append(
                f"| [{label}]({link}) | {entry.fields.get('Status', '')} | {entry.fields.get('Kind', '')} | "
                f"{entry.fields.get('Severity', '')} | {entry.title}{owner} |"
            )
        out.append("")
    open_questions = [e for e in found if e.is_question and e.fields.get("Status") == "open"]
    out += ["## Open questions", ""]
    out += [f"- [{e.cite}](questions/{e.path.name}) {e.title}" for e in open_questions] or ["None."]
    return "\n".join(out) + "\n"


def write_index(root: Path, found: list[Entry]) -> None:
    """Replace ``index.md`` whole, so a concurrent reader never sees a partial file."""
    temporary = root / f".index-{uuid.uuid4().hex}.tmp"
    temporary.write_text(render_index(root, found), encoding="utf-8")
    temporary.replace(root / "index.md")


def command_index(args: argparse.Namespace) -> int:
    root = review_dir(args.repo, args.review_dir)
    found = entries(root)
    issues = problems(root, found)
    if not args.check:
        write_index(root, found)
    for entry, package in ready_to_recheck(root, found):
        print(f"{entry.cite}\t{package}\tspecced, package in Done: re-check once merged")
    for issue in issues:
        print(issue, file=sys.stderr)
    return 1 if issues else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo",
                        help="product folder under the spec root (required unless "
                        "--review-dir is given)")
    parser.add_argument("--review-dir", help="review folder path (overrides --repo lookup)")
    sub = parser.add_subparsers(dest="command", required=True)

    new = sub.add_parser("new", help="file an entry (or a question with --question)")
    new.add_argument("--title", required=True)
    new.add_argument("--system", default=UNKNOWN,
                     help="a system on the repository's origin/main docs/systems, or unknown")
    new.add_argument("--commit")
    new.add_argument("--location", action="append",
                     help="path:line; repeat for several locations")
    new.add_argument("--also-affects", help="comma-separated names of other affected systems")
    new.add_argument("--kind")
    new.add_argument("--severity")
    new.add_argument("--found-while")
    new.add_argument("--duplicate")
    new.add_argument("--body-file", help="file holding the whole body (Observation and Why it "
                     "matters, or the question text); replaces the template body")
    new.add_argument("--question", action="store_true")
    new.add_argument("--findings", help="question only: cited finding IDs")
    new.set_defaults(func=command_new)

    change = sub.add_parser("set", help="change fields and move the entry to match")
    change.add_argument("id", help="UUID, F-/Q-<8 hex>, or Legacy ID")
    change.add_argument("--status")
    change.add_argument("--system")
    change.add_argument("--batch")
    change.add_argument("--spec")
    change.set_defaults(func=command_set)

    find = sub.add_parser("resolve", help="print the path of an entry")
    find.add_argument("id")
    find.set_defaults(func=command_resolve)

    index = sub.add_parser("index", help="regenerate index.md and report misplaced entries")
    index.add_argument("--check", action="store_true", help="report only; do not write index.md")
    index.set_defaults(func=command_index)

    args = parser.parse_args(argv)
    if not args.repo and not args.review_dir:
        parser.error("--repo is required unless --review-dir is given")
    try:
        return args.func(args)
    except locations.SpecificationRootError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
