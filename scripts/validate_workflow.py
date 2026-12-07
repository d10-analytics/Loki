"""Validate shared workflow installation and compact specification packages."""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

# Run from the command line the script's folder is already on the path; a test
# loading this file by path needs it for the locator imports.
_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.append(_SCRIPTS_DIR)
import locations  # noqa: E402
import nyx_link  # noqa: E402

# Folders under the specification root that hold no packages. Nyx's validator
# knows no private names, so every call into it supplies these.
NON_PACKAGE_FOLDERS = frozenset({"Template", "Lessons_Learned"})


def _locate_nyx() -> None:
    """Put the Nyx checkout on the import path.

    The specification-reading code imports Nyx when it runs, never when this
    module loads, so the installation checks work on a machine without Nyx.
    """
    nyx_link.nyx_checkout()


NYX_UNAVAILABLE = (nyx_link.NyxCheckoutError, ImportError)


def _nyx_unavailable_message(error: Exception) -> str:
    """One line that says why Nyx cannot be used and where to put it."""
    if isinstance(error, nyx_link.NyxCheckoutError):
        return " ".join(str(error).split())
    reason = " ".join(str(error).split())
    return (
        f"The Nyx checkout cannot supply the specification rules ({reason}). "
        f"Set {nyx_link.ENVIRONMENT_VARIABLE} to a current Nyx checkout or "
        f"update the Nyx clone at {nyx_link._sibling()}."
    )

SKILLS = ("spec-critique", "spec-implement", "spec-retro")
SHARED_ROLES = {
    "design-reviewer",
    "critique-planner",
    "critique-closer",
    "task-implementer",
    "task-reviewer",
    "implementation-audit",
    "spec-retro",
}
SHARED_ROLE_SUPPORT = {"_common.md", "_execution-common.md"}
SHARED_REFERENCES = {
    "simple-planning.md",
    "stop-reporting.md",
    "closure-ledger.md",
    "repair-review.md",
    "source-exploration.md",
    "minotaur-navigation.md",
    "branch-review.md",
    "documentation-style.md",
    "critique.md",
    "critique-user-decisions.md",
    "critique-closure.md",
    "execution.md",
    "execution-repair.md",
    "execution-audit.md",
    "boundary-amendments.md",
    "merge-summary.md",
    "retrospective.md",
    "verification.md",
    "superseded-packages.md",
    "hosts/claude-code.md",
    "hosts/dsh.md",
}
SKILL_STAGE_REFERENCES = {
    "spec-critique": "references/critique.md",
    "spec-implement": "references/execution.md",
    "spec-retro": "references/retrospective.md",
}
LEGACY_ROLE_FILES = {
    ".agent-workflow/roles/spec-sanity-reviewer.md",
    ".agent-workflow/roles/branch-reviewer.md",
    ".claude/agents/spec-sanity-reviewer.md",
    ".claude/agents/branch-reviewer.md",
    ".claude/agents/task-coder.md",
    ".claude/agents/task-code-reviewer.md",
    ".claude/agents/task-tester.md",
    ".claude/agents/task-test-reviewer.md",
    ".agent-workflow/roles/convergence-scout.md",
    ".agent-workflow/roles/critique-model-reviewer.md",
    ".agent-workflow/roles/critique-ac-reviewer.md",
    ".agent-workflow/roles/critique-rebaseliner.md",
    ".agent-workflow/roles/adversarial-tester.md",
    ".agent-workflow/roles/dedup-scanner.md",
    ".claude/agents/convergence-scout.md",
    ".claude/agents/critique-model-reviewer.md",
    ".claude/agents/critique-ac-reviewer.md",
    ".claude/agents/critique-rebaseliner.md",
    ".claude/agents/adversarial-tester.md",
    ".claude/agents/dedup-scanner.md",
}
SUPERSEDED_PROMPT_FILES = {
    "specs/spec_sanity_check_prompt.md",
    "specs/branch-review-prompt.md",
}
RETROSPECTIVE_STATES = {
    "READY",
    "IMPLEMENTATION FINDINGS",
    "DOCUMENTATION OR MATERIALS INCOMPLETE",
    "UNKNOWN / ENVIRONMENT-LIMITED",
    "AWAITING PUSH AUTHORIZATION",
    "AWAITING CI RESULT",
}
RETROSPECTIVE_SECTIONS = (
    "## Final status and exact-HEAD evidence",
    "## Merge-gating findings and resolutions",
    "## Documentation and material changes",
    "## Unresolved follow-up prompts",
)
METADATA_LINE = re.compile(
    r"^\*{0,2}(Critique contract|Closure ledger|Closure|Status|Branch|Target repo|Baseline|Sanity Recommendation|"
    r"Sanity Baseline|Human Sanity Decision)\*{0,2}\s*:",
    re.IGNORECASE,
)


def _resolved(path: Path) -> Path:
    return path.resolve(strict=True)


def _link_target(link: Path) -> Path:
    """Return the absolute path a symlink names, without following further hops."""
    return Path(os.path.normpath(link.parent / os.readlink(link)))


def _validate_skill_discovery(workspace: Path, home: Path) -> list[str]:
    errors: list[str] = []
    shared_skills = workspace / ".agent-workflow" / "skills"
    agents_skills = workspace / ".agents" / "skills"
    host_roots = (
        ("Claude", workspace / ".claude" / "skills"),
        ("Shared", agents_skills),
        ("OpenCode", workspace / ".opencode" / "skills"),
    )
    canonical_names = (
        {
            child.name
            for child in shared_skills.iterdir()
            if (child / "SKILL.md").is_file()
        }
        if shared_skills.is_dir()
        else set()
    )
    canonical_names.update(SKILLS)

    for host, root in host_roots:
        for name in sorted(canonical_names):
            discovered = root / name
            canonical = Path(os.path.normpath(shared_skills.absolute() / name))
            if not discovered.is_symlink():
                errors.append(f"{host} skill is not a symlink: {discovered}")
                continue
            if _link_target(discovered.absolute()) != canonical:
                errors.append(
                    f"{host} skill does not link directly to canonical skill: "
                    f"{discovered} -> {os.readlink(discovered)}"
                )
            elif not discovered.exists():
                errors.append(f"{host} skill symlink is broken: {discovered}")
        if root.is_dir():
            for child in sorted(root.iterdir()):
                if child.name not in canonical_names:
                    errors.append(f"{host} skill has no canonical source: {child}")

    # OpenCode and dsh discover skills through `.agents/skills`; the user-level
    # alias must resolve to the workspace root.
    alias = home / ".agents" / "skills"
    try:
        if _resolved(alias) != _resolved(agents_skills):
            errors.append(
                f"shared skill root does not resolve to {agents_skills}: {alias}"
            )
    except FileNotFoundError:
        errors.append(f"shared skill root is missing or broken: {alias}")

    for user_root in (home / ".claude" / "skills",):
        for name in sorted(canonical_names):
            duplicate = user_root / name
            if duplicate.exists() or duplicate.is_symlink():
                errors.append(f"duplicate user-level skill install: {duplicate}")
    return errors


def _validate_user_layout(home: Path) -> list[str]:
    """Check the user-level layout used by a machine without a tooling workspace."""
    errors: list[str] = []
    shared = home / ".agent-workflow"
    try:
        shared_resolved = _resolved(shared)
    except FileNotFoundError:
        return [f"shared workflow link is missing or broken: {shared}"]
    skills = shared_resolved / "skills"
    names = {
        child.name for child in skills.iterdir() if (child / "SKILL.md").is_file()
    } | set(SKILLS)
    for name in sorted(names):
        link = home / ".claude" / "skills" / name
        try:
            if _resolved(link) != _resolved(skills / name):
                errors.append(f"Claude user skill does not resolve to {skills / name}: {link}")
        except FileNotFoundError:
            errors.append(f"Claude user skill is missing or broken: {link}")
    expected_roots = (
        (home / ".agents" / "skills", skills),
        (home / ".claude" / "agents", shared_resolved / "agents" / "claude"),
    )
    for alias, target in expected_roots:
        try:
            if _resolved(alias) != _resolved(target):
                errors.append(f"user-level root does not resolve to {target}: {alias}")
        except FileNotFoundError:
            errors.append(f"user-level root is missing or broken: {alias}")
    return errors


ROLE_INCLUDE_BLOCK = re.compile(r"<!-- adapter-includes\b(.*?)-->\n?", re.DOTALL)
ROLE_INCLUDE_PREFIXES = ("roles/", "references/")
# Role contracts reach these only through bounded adapter includes, never by a
# prose pointer that sends a role agent to read a whole orchestrator authority.
ORCHESTRATOR_AUTHORITIES = (
    "WORKFLOW.md",
    "references/critique.md",
    "references/execution.md",
    "references/retrospective.md",
)
ROUTER_BYTE_BUDGET = 16_000
ADAPTER_BYTE_BUDGET = 60_000
ADAPTER_HEADER = (
    "<!-- Generated from ~/.agent-workflow/roles/{role}.md by "
    "`validate_workflow.py --write-adapters`. Edit the canonical role and shared "
    "files, then regenerate; never edit this body by hand. -->\n\n"
    "This adapter contains your complete role contract and the shared contract "
    "sections it needs. Do not reopen `~/.agent-workflow` files for the included "
    "sections; read another workflow file only where a section names it for a "
    "specific event.\n"
)


def _role_includes(text: str) -> list[str]:
    """Return the include specifications declared in a role contract."""
    match = ROLE_INCLUDE_BLOCK.search(text)
    if not match:
        return []
    return [
        line.strip()
        for line in match.group(1).splitlines()
        if line.strip().startswith(ROLE_INCLUDE_PREFIXES)
    ]


def _markdown_sections(text: str) -> list[tuple[int, str, int, int]]:
    """Return ``(level, title, start, end)`` for every heading outside fences."""
    headings: list[tuple[int, str, int]] = []
    offset = 0
    fenced = False
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and (match := re.match(r"^(#{1,6}) (.+?)\s*$", line)):
            headings.append((len(match.group(1)), match.group(2), offset))
        offset += len(line)
    sections = []
    for index, (level, title, start) in enumerate(headings):
        end = len(text)
        for later_level, _, later_start in headings[index + 1 :]:
            if later_level <= level:
                end = later_start
                break
        sections.append((level, title, start, end))
    return sections


def _select_include(base: Path, spec: str) -> str:
    """Resolve ``path``, ``path#Section``, or ``path -#Section`` to text."""
    match = re.fullmatch(r"(\S+?)(?:(#| -#)(.+))?", spec)
    if not match:
        raise ValueError(f"malformed adapter include: {spec}")
    relative, operator, title = match.groups()
    source = base / ".agent-workflow" / relative
    if not source.is_file():
        raise ValueError(f"adapter include does not exist: {spec}")
    text = source.read_text(encoding="utf-8")
    if operator is None:
        return text
    found = [s for s in _markdown_sections(text) if s[1] == title.strip()]
    if len(found) != 1:
        raise ValueError(f"adapter include section not found exactly once: {spec}")
    _, _, start, end = found[0]
    if operator == "#":
        return text[start:end]
    return text[:start] + text[end:]


def build_adapter_body(base: Path, role: str) -> str:
    """Compile one role contract and its declared shared includes."""
    role_text = (base / ".agent-workflow" / "roles" / f"{role}.md").read_text(
        encoding="utf-8"
    )
    parts = [
        ADAPTER_HEADER.format(role=role),
        re.sub(r"\n{3,}", "\n\n", ROLE_INCLUDE_BLOCK.sub("", role_text, count=1)).strip()
        + "\n",
    ]
    for spec in _role_includes(role_text):
        parts.append(
            f"<!-- included: {spec} -->\n\n" + _select_include(base, spec).strip() + "\n"
        )
    return "\n".join(parts)


MODEL_TABLE = re.compile(
    r"<!-- model-table:(\w+) -->\n(.*?)<!-- /model-table -->", re.DOTALL
)
# Model IDs and efforts live only in the AGENTS.md model tables; every other
# shared file names a tier or role.
MODEL_ID_PATTERN = re.compile(
    r"claude-(?:opus|sonnet|haiku|fable)-\d|deepseek-\w|glm-\d", re.IGNORECASE
)
MODEL_ID_SCAN_ROOTS = ("skills", "references", "roles")
MODEL_ID_SCAN_FILES = ("WORKFLOW.md", "README.md")
EFFORT_LEVELS = {"low", "medium", "high", "xhigh", "max"}


def _model_table_rows(block: str) -> list[list[str]]:
    rows = []
    for line in block.strip().splitlines():
        cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", cell) for cell in cells):
            continue
        rows.append(cells)
    return rows[1:]


def parse_model_tables(
    agents_md: Path,
) -> tuple[dict[str, tuple[str, str, str]], dict[str, tuple[str, str]]]:
    """Return ``(tiers, roles)`` from the AGENTS.md model tables.

    ``tiers`` maps a tier to ``(claude alias, claude model ID, dsh route)``; ``roles``
    maps an adapter role to ``(model ID, effort)`` resolved through its tier.
    """
    if not agents_md.is_file():
        raise ValueError(f"model table source is missing: {agents_md}")
    blocks = dict(MODEL_TABLE.findall(agents_md.read_text(encoding="utf-8")))
    for name in ("tiers", "roles"):
        if name not in blocks:
            raise ValueError(f"AGENTS.md has no model-table:{name} block")
    tiers = {
        row[0]: (row[1], row[2], row[3]) for row in _model_table_rows(blocks["tiers"])
    }
    roles: dict[str, tuple[str, str]] = {}
    for role, tier, effort in (row[:3] for row in _model_table_rows(blocks["roles"])):
        if tier not in tiers:
            raise ValueError(f"model table role {role} names unknown tier {tier}")
        if effort not in EFFORT_LEVELS:
            raise ValueError(f"model table role {role} has invalid effort {effort}")
        roles[role] = (tiers[tier][1], effort)
    return tiers, roles


DISPATCH_CELL = re.compile(r"^(T\d)(?: dsh)?$")


def dispatch_errors(agents_md: Path) -> list[str]:
    """Check the dispatch table's tiers and that no fallback is a weaker tier."""
    try:
        tiers, _ = parse_model_tables(agents_md)
    except ValueError:
        return []  # reported by the model-table check
    blocks = dict(MODEL_TABLE.findall(agents_md.read_text(encoding="utf-8")))
    if "dispatch" not in blocks:
        return ["AGENTS.md has no model-table:dispatch block"]
    errors: list[str] = []
    for row in _model_table_rows(blocks["dispatch"]):
        point, primary, fallback = (row + ["", "", ""])[:3]
        primary_match = DISPATCH_CELL.match(primary)
        if not primary_match or primary_match.group(1) not in tiers:
            errors.append(f"dispatch table row '{point}' has invalid primary '{primary}'")
            continue
        if fallback == "stop":
            continue
        fallback_match = DISPATCH_CELL.match(fallback)
        if not fallback_match or fallback_match.group(1) not in tiers:
            errors.append(f"dispatch table row '{point}' has invalid fallback '{fallback}'")
        elif int(fallback_match.group(1)[1:]) < int(primary_match.group(1)[1:]):
            errors.append(
                f"dispatch table row '{point}' falls back to a weaker tier: "
                f"{primary} -> {fallback}"
            )
    return errors


def default_settings_errors(agents_md: Path, home: Path) -> list[str]:
    """Check the machine's default models against the ``defaults`` table.

    A settings file that does not exist is skipped; one that exists must match.
    """
    try:
        tiers, _ = parse_model_tables(agents_md)
    except ValueError:
        return []  # reported by the model-table check
    blocks = dict(MODEL_TABLE.findall(agents_md.read_text(encoding="utf-8")))
    if "defaults" not in blocks:
        return []
    rows = {row[0]: row[1] for row in _model_table_rows(blocks["defaults"])}
    errors: list[str] = []
    claude_tier = next((t for k, t in rows.items() if "Claude Code session" in k), None)
    dsh_tier = next((t for k, t in rows.items() if "dsh" in k), None)
    for tier in (claude_tier, dsh_tier):
        if tier is not None and tier not in tiers:
            errors.append(f"defaults table names unknown tier {tier}")
            return errors

    settings = home / ".claude" / "settings.json"
    if claude_tier is not None and settings.is_file():
        try:
            actual = json.loads(settings.read_text(encoding="utf-8")).get("model")
        except ValueError:
            actual = None
            errors.append(f"cannot parse Claude Code settings: {settings}")
        alias, model_id, _ = tiers[claude_tier]
        if actual is not None and actual not in (alias, model_id):
            errors.append(
                f"Claude Code session model is {actual}, expected {alias} "
                f"({claude_tier}) per the AGENTS.md defaults table: {settings}"
            )
    dsh_settings = home / ".dsh" / "settings.yaml"
    if dsh_tier is not None and dsh_settings.is_file():
        match = re.search(
            r"^agent-default-model:\s*\n(?:[ \t]+.*\n)*?[ \t]+model:[ \t]*(\S+)",
            dsh_settings.read_text(encoding="utf-8"),
            re.MULTILINE,
        )
        route = tiers[dsh_tier][2]
        if match is None:
            errors.append(f"dsh settings have no agent-default-model model: {dsh_settings}")
        elif match.group(1) != route:
            errors.append(
                f"dsh default model is {match.group(1)}, expected {route} "
                f"({dsh_tier}) per the AGENTS.md defaults table: {dsh_settings}"
            )
    return errors


_COMMAND_LINE = r"(?:[^\n\\]|\\(?!\n))*"
HEADLESS_MODEL_COMMAND = re.compile(
    rf"claude -p --model{_COMMAND_LINE}(?:\\\n{_COMMAND_LINE})*"
)


def effort_errors(agents_md: Path, home: Path) -> list[str]:
    """Check the efforts table values and the Claude Code session effort rows."""
    try:
        tiers, _ = parse_model_tables(agents_md)
    except ValueError:
        return []  # reported by the model-table check
    blocks = dict(MODEL_TABLE.findall(agents_md.read_text(encoding="utf-8")))
    if "efforts" not in blocks:
        return ["AGENTS.md has no model-table:efforts block"]
    errors: list[str] = []
    settings = home / ".claude" / "settings.json"
    model_settings: dict = {}
    if settings.is_file():
        try:
            model_settings = json.loads(settings.read_text(encoding="utf-8")).get(
                "modelSettings", {}
            )
        except ValueError:
            errors.append(f"cannot parse Claude Code settings: {settings}")
    for site, effort in (row[:2] for row in _model_table_rows(blocks["efforts"])):
        if effort not in EFFORT_LEVELS:
            errors.append(f"efforts table site '{site}' has invalid effort {effort}")
            continue
        if "session" not in site.lower() or not settings.is_file():
            continue
        for alias, model_id, _ in tiers.values():
            if alias.lower() in site.lower():
                actual = model_settings.get(model_id, {}).get("effortLevel")
                if actual != effort:
                    errors.append(
                        f"Claude Code {model_id} session effort is {actual}, expected "
                        f"{effort} per the AGENTS.md efforts table: {settings}"
                    )
    return errors


def headless_effort_errors(base: Path) -> list[str]:
    """Require an ``--effort`` on every headless ``claude -p --model`` command."""
    errors: list[str] = []
    shared = base / ".agent-workflow"
    paths = [shared / "WORKFLOW.md"]
    for root in ("skills", "references", "roles"):
        paths.extend(sorted((shared / root).rglob("*.md")))
    for path in paths:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for match in HEADLESS_MODEL_COMMAND.finditer(text):
            if "--effort" not in match.group(0):
                line = text.count("\n", 0, match.start()) + 1
                errors.append(
                    f"headless claude -p --model command has no --effort: {path}:{line}"
                )
    return errors


def render_claude_adapter(
    existing: str, body: str, model: str | None = None, effort: str | None = None
) -> str:
    """Keep the adapter's frontmatter (setting model and effort) and replace its body."""
    match = re.match(r"---\n(.*?)\n---\n", existing, re.DOTALL)
    if not match:
        raise ValueError("Claude adapter has no frontmatter")
    lines = [
        line
        for line in match.group(1).split("\n")
        if not (
            (model is not None and line.startswith("model:"))
            or (effort is not None and line.startswith("effort:"))
        )
    ]
    if model is not None:
        lines.append(f"model: {model}")
    if effort is not None:
        lines.append(f"effort: {effort}")
    return "---\n" + "\n".join(lines) + "\n---\n\n" + body


def _model_id_errors(base: Path, workspace: Path) -> list[str]:
    errors: list[str] = []
    shared = base / ".agent-workflow"
    paths = [shared / name for name in MODEL_ID_SCAN_FILES]
    for root in MODEL_ID_SCAN_ROOTS:
        paths.extend(sorted((shared / root).rglob("*.md")))
    paths.append(workspace / "DEEPSEEK.md")
    for path in paths:
        if not path.is_file():
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if MODEL_ID_PATTERN.search(line):
                errors.append(
                    f"model ID outside the AGENTS.md model tables; name the tier "
                    f"instead: {path}:{number}"
                )
    return errors


def _adapter_path(workspace: Path, home: Path, user_install: bool) -> Path:
    base = home if user_install else workspace
    return base / ".claude" / "agents"


def write_adapters(
    workspace: Path, home: Path | None = None, user_install: bool = False
) -> list[str]:
    """Regenerate every host adapter body from its canonical role contract."""
    home = Path.home() if home is None else home
    base = home if user_install else workspace
    claude_root = _adapter_path(workspace, home, user_install)
    _, role_models = parse_model_tables(workspace / "AGENTS.md")
    written: list[str] = []
    for role in sorted(SHARED_ROLES):
        body = build_adapter_body(base, role)
        path = claude_root / f"{role}.md"
        existing = path.read_text(encoding="utf-8")
        model, effort = role_models[role]
        updated = render_claude_adapter(existing, body, model, effort)
        if updated != existing:
            path.write_text(updated, encoding="utf-8")
            written.append(str(path))
    return written


def _role_contract_errors(role_root: Path) -> list[str]:
    errors: list[str] = []
    for path in sorted(role_root.glob("*.md")):
        prose = ROLE_INCLUDE_BLOCK.sub("", path.read_text(encoding="utf-8"))
        for authority in ORCHESTRATOR_AUTHORITIES:
            if authority in prose:
                errors.append(
                    f"role contract points into orchestrator authority {authority}: {path}"
                )
    return errors


def validate_installation(
    workspace: Path, home: Path | None = None, user_install: bool = False
) -> list[str]:
    errors: list[str] = []
    home = Path.home() if home is None else home
    base = home if user_install else workspace
    shared_skills = base / ".agent-workflow" / "skills"
    errors.extend(
        _validate_user_layout(home)
        if user_install
        else _validate_skill_discovery(workspace, home)
    )

    for name in SKILLS:
        canonical = shared_skills / name
        skill_file = canonical / "SKILL.md"
        text = skill_file.read_text(encoding="utf-8") if skill_file.exists() else ""
        if not re.search(rf"^name:\s*{re.escape(name)}\s*$", text, re.MULTILINE):
            errors.append(f"canonical skill has wrong or missing name: {skill_file}")
        if "disable-model-invocation" in text:
            errors.append(f"non-standard frontmatter in {skill_file}")
        expected_reference = SKILL_STAGE_REFERENCES[name]
        if expected_reference not in text:
            errors.append(
                f"canonical skill does not route to {expected_reference}: {skill_file}"
            )

    role_root = base / ".agent-workflow" / "roles"
    for name in sorted(SHARED_ROLE_SUPPORT):
        support = role_root / name
        if not support.exists():
            errors.append(f"missing shared role support: {support}")
    existing_roles = {path.stem for path in role_root.glob("*.md")}
    missing_roles = sorted(SHARED_ROLES - existing_roles)
    if missing_roles:
        errors.append(f"missing shared roles: {', '.join(missing_roles)}")

    errors.extend(_role_contract_errors(role_root))
    claude_agents = _adapter_path(workspace, home, user_install)
    role_models: dict[str, tuple[str, str]] = {}
    try:
        _, role_models = parse_model_tables(workspace / "AGENTS.md")
    except ValueError as error:
        errors.append(str(error))
    errors.extend(dispatch_errors(workspace / "AGENTS.md"))
    errors.extend(default_settings_errors(workspace / "AGENTS.md", home))
    errors.extend(effort_errors(workspace / "AGENTS.md", home))
    errors.extend(headless_effort_errors(base))
    errors.extend(_model_id_errors(base, workspace))
    for role in sorted(SHARED_ROLES):
        claude_name = claude_agents / f"{role}.md"
        role_text = f"~/.agent-workflow/roles/{role}.md"
        body: str | None = None
        if (role_root / f"{role}.md").is_file():
            try:
                body = build_adapter_body(base, role)
            except ValueError as error:
                errors.append(f"cannot compile adapter for {role}: {error}")
        if body is not None and len(body.encode("utf-8")) > ADAPTER_BYTE_BUDGET:
            errors.append(
                f"compiled adapter for {role} exceeds {ADAPTER_BYTE_BUDGET} bytes; "
                "move event-only material behind a read-on-event pointer"
            )
        name = claude_name
        if not name.exists():
            errors.append(f"missing Claude role adapter: {name}")
            continue
        existing = name.read_text(encoding="utf-8")
        if role_text not in existing:
            errors.append(f"Claude adapter does not reference shared role: {name}")
            continue
        if body is None:
            continue
        pinned = role_models.get(role)
        if role_models and pinned is None:
            errors.append(f"AGENTS.md model table has no row for role {role}")
            continue
        try:
            current = render_claude_adapter(existing, body, *(pinned or ())) == existing
        except ValueError as error:
            errors.append(f"Claude adapter cannot be regenerated: {name}: {error}")
            continue
        if not current:
            errors.append(
                f"stale generated Claude adapter (run --write-adapters): {name}"
            )

    reference_root = base / ".agent-workflow" / "references"
    for name in sorted(SHARED_REFERENCES):
        reference = reference_root / name
        if not reference.exists():
            errors.append(f"missing shared reference: {reference}")
    router = base / ".agent-workflow" / "WORKFLOW.md"
    router_text = router.read_text(encoding="utf-8") if router.exists() else ""
    if len(router_text.encode("utf-8")) > ROUTER_BYTE_BUDGET:
        errors.append(
            f"workflow router exceeds {ROUTER_BYTE_BUDGET} bytes; move stage-, host-, "
            f"or event-specific material to a reference: {router}"
        )
    for reference in SKILL_STAGE_REFERENCES.values():
        if f".agent-workflow/{reference}" not in router_text:
            errors.append(f"workflow router does not reference {reference}: {router}")
    branch_role = role_root / "spec-retro.md"
    if (
        branch_role.exists()
        and "references/branch-review.md" not in branch_role.read_text(encoding="utf-8")
    ):
        errors.append(
            f"retrospective role does not reference shared playbook: {branch_role}"
        )

    for legacy in sorted(LEGACY_ROLE_FILES):
        legacy_path = base / legacy
        if legacy_path.exists():
            errors.append(f"superseded execution role still installed: {legacy_path}")

    for legacy in sorted(SUPERSEDED_PROMPT_FILES):
        legacy_path = base / legacy
        if legacy_path.exists():
            errors.append(
                f"superseded standalone prompt still installed: {legacy_path}"
            )

    return errors


def validate_retrospective(retrospective_path: Path) -> list[str]:
    _locate_nyx()
    from nyx.spec_header import metadata_value
    text = retrospective_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    # Marker-less files predate the retrospective contract and are legacy;
    # skip their structural validation. Any "Retrospective contract:" marker
    # (legacy "2" or the current value) opts into structural validation.
    if not any(line.startswith("Retrospective contract:") for line in lines):
        return []

    errors: list[str] = []
    status = metadata_value(lines, "Status")
    if status is None:
        errors.append("retrospective is missing Status")
    elif status.upper() not in RETROSPECTIVE_STATES:
        errors.append(f"invalid retrospective Status: {status}")

    headings = [line for line in lines if line.startswith("## ")]
    unknown = [heading for heading in headings if heading not in RETROSPECTIVE_SECTIONS]
    if unknown:
        errors.append("retrospective has unsupported sections: " + ", ".join(unknown))
    if RETROSPECTIVE_SECTIONS[0] not in headings:
        errors.append("retrospective is missing final status and exact-HEAD evidence")
    known_headings = [
        heading for heading in headings if heading in RETROSPECTIVE_SECTIONS
    ]
    expected_order = sorted(
        known_headings, key=lambda heading: RETROSPECTIVE_SECTIONS.index(heading)
    )
    if known_headings != expected_order:
        errors.append("retrospective sections are out of order")
    return errors


MERGE_SUMMARY_HEADINGS = ["## Title", "## Note"]
MERGE_SUMMARY_TITLE_MAX = 72
MERGE_SUMMARY_NOTE_MAX_WORDS = 450
MERGE_SUMMARY_TITLE_PREFIX = re.compile(
    r"^(feat|fix|refactor|docs?|chore|tests?|build|ci|perf|style)\s*(\([^)]*\))?\s*:",
    re.IGNORECASE,
)
# (pattern, reason). Patterns are matched case-insensitively against the whole
# file. Keep this list aligned with references/merge-summary.md.
MERGE_SUMMARY_BANNED: list[tuple[str, str]] = [
    (r"\bspec\s+\d", "specification number"),
    (r"\bspecification\b", "specification reference"),
    (
        r"\b(the|this|that|approved|parent|child|follow-up)\s+spec\b",
        "specification reference",
    ),
    (r"\b[Cc]\d[a-z]?\b", "package tag"),
    (r"\b0\d[a-z]\d?\b", "package tag"),
    (r"\b(slice|phase|wave)\s+\d", "decomposition tag"),
    (r"\b(AC|AR|R|F|D|B|M|H|XS|BG|SC)-\d{1,3}\b", "requirement or tracker ID"),
    (r"\bT\d{2}\b", "task ID"),
    (r"\bhuman[- ]material", "human-materials bookkeeping"),
    (r"materials_needed", "human-materials bookkeeping"),
    (r"\bno materials\b", "human-materials bookkeeping"),
    (r"\bnone (required|requested|supplied|needed)\b", "human-materials bookkeeping"),
    (r"\bretro(spective)?\b", "workflow stage"),
    (r"\bcritique", "workflow stage"),
    (r"\borchestrator\b", "workflow role"),
    (r"\bimplementer\b", "workflow role"),
    (r"\btask reviewer", "workflow role"),
    (
        r"\bauditor\b|\b(final|implementation) audit\b|\baudit (claim|pass|fail)",
        "workflow role",
    ),
    (
        r"\bowner[- ](approved|accepted|acknowledged|decision)|\bthe owner\b|\bowner's\b",
        "workflow role",
    ),
    (r"environment[- ]limited", "verification evidence"),
    (r"\bcapable[- ]host", "verification evidence"),
    (r"\bsandbox", "verification evidence"),
    (r"\bxdist\b", "verification evidence"),
    (r"\bpush authori[sz]", "verification evidence"),
    (r"exact[- ]final[- ]head|exact[- ]sha", "verification evidence"),
    (r"\b(ci|actions) run\b", "verification evidence"),
    (r"\blanes?\b", "verification evidence"),
    (r"\bfull[- ]suite\b", "verification evidence"),
    (r"\d+\s+passed\b", "test tally"),
    (r"\d+/\d+\s+green\b", "test tally"),
    (r"\b(?=[0-9a-f]*\d)[0-9a-f]{7,40}\b", "commit hash"),
    (r"\b(before|after|pre-|post-)\s?merge\b", "merge sequencing"),
    (r"\bfollow-?ups?\b", "merge sequencing"),
    (r"\bqueued\b", "merge sequencing"),
    (r"\bdeferred to\b", "merge sequencing"),
    (r"\bclaude\b", "author reference"),
    (r"\bthis (session|host)\b", "author reference"),
    (
        r"\bsuccessfully\b|\bnow correctly\b|\bproperly\b|\brobust\b|\bcomprehensive\b",
        "editorial filler",
    ),
]


def validate_merge_summary(summary_path: Path) -> list[str]:
    _locate_nyx()
    from nyx.spec_body import section_body, strip_blanks
    text = summary_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    errors: list[str] = []

    headings = [line.rstrip() for line in lines if line.startswith("#")]
    if headings != MERGE_SUMMARY_HEADINGS:
        errors.append(
            "merge summary must contain exactly the headings "
            + ", ".join(MERGE_SUMMARY_HEADINGS)
            + f" and no others; found: {', '.join(headings) or 'none'}"
        )
        if "## Title" not in headings or "## Note" not in headings:
            return errors

    title_lines = strip_blanks(section_body(lines, "## Title"))
    if len(title_lines) != 1:
        errors.append("merge summary title must be exactly one line")
    else:
        title = title_lines[0].strip()
        if len(title) > MERGE_SUMMARY_TITLE_MAX:
            errors.append(
                f"merge summary title exceeds {MERGE_SUMMARY_TITLE_MAX} characters"
            )
        if title.endswith("."):
            errors.append("merge summary title must not end with a period")
        if MERGE_SUMMARY_TITLE_PREFIX.match(title):
            errors.append("merge summary title must not carry a commit-type prefix")

    note_lines = section_body(lines, "## Note")
    note_text = "\n".join(note_lines)
    if not note_lines or not note_text.strip():
        errors.append("merge summary note is empty")
    else:
        if not any(line.strip() == "Key changes:" for line in note_lines):
            errors.append("merge summary note is missing the `Key changes:` list")
        else:
            start = next(
                index
                for index, line in enumerate(note_lines)
                if line.strip() == "Key changes:"
            )
            bullets = 0
            for line in note_lines[start + 1 :]:
                if line.startswith("- "):
                    bullets += 1
                elif line.strip() and not line.startswith("  "):
                    break
            if bullets < 2:
                errors.append("merge summary `Key changes:` needs at least two bullets")
        if not any(line.startswith("Not changed:") for line in note_lines):
            errors.append("merge summary note is missing the `Not changed:` statement")
        words = len(note_text.split())
        if words > MERGE_SUMMARY_NOTE_MAX_WORDS:
            errors.append(
                f"merge summary note has {words} words; limit is "
                f"{MERGE_SUMMARY_NOTE_MAX_WORDS}"
            )

    for pattern, reason in MERGE_SUMMARY_BANNED:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            line_number = text.count("\n", 0, match.start()) + 1
            errors.append(
                f"merge summary uses banned language ({reason}) at line "
                f"{line_number}: {match.group(0)!r}"
            )
    return errors


def validate_package(package: Path, spec_root: Path) -> list[str]:
    """Validate one package: Nyx's format rules, then this workflow's content rules.

    The retrospective and merge-summary checks read this workflow's own
    references, which Nyx never sees. They run only for a package whose
    specification exists and that sits in a stage folder, as before.
    """
    _locate_nyx()
    from nyx.spec_validation import package_lifecycle
    from nyx.spec_validation import validate_package as nyx_validate_package

    errors = nyx_validate_package(package, spec_root, NON_PACKAGE_FOLDERS)
    spec_path = package if package.is_file() else package / "spec.md"
    if not spec_path.exists():
        return errors
    try:
        package_lifecycle(spec_path, spec_root, NON_PACKAGE_FOLDERS)
    except ValueError:
        return errors
    retrospective_path = spec_path.parent / "retrospective.md"
    if retrospective_path.exists():
        errors.extend(validate_retrospective(retrospective_path))
    summary_path = spec_path.parent / "merge_summary.md"
    if summary_path.exists():
        errors.extend(validate_merge_summary(summary_path))
    return errors


def validate_task_waves(spec_path: Path, waves_path: Path) -> list[str]:
    _locate_nyx()
    from nyx.spec_body import parse_tasks
    tasks = parse_tasks(spec_path.read_text(encoding="utf-8").splitlines())
    errors: list[str] = []
    seen: set[str] = set()
    completed: set[str] = set()

    for line_number, line in enumerate(
        waves_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        members = [item.strip() for item in stripped.split(",") if item.strip()]
        unknown = [item for item in members if item not in tasks]
        if unknown:
            errors.append(
                f"{waves_path}:{line_number} contains unknown tasks: {', '.join(unknown)}"
            )
            continue
        repeated = [item for item in members if item in seen]
        if repeated:
            errors.append(
                f"{waves_path}:{line_number} repeats tasks: {', '.join(repeated)}"
            )

        wave_set = set(members)
        for task_id in members:
            unmet = tasks[task_id].dependencies - completed
            if unmet:
                errors.append(
                    f"{waves_path}:{line_number} schedules {task_id} before dependencies: "
                    f"{', '.join(sorted(unmet))}"
                )
        for index, left_id in enumerate(members):
            for right_id in members[index + 1 :]:
                overlap = sorted(tasks[left_id].boundaries & tasks[right_id].boundaries)
                if overlap:
                    errors.append(
                        f"{waves_path}:{line_number} parallel tasks "
                        f"{left_id}/{right_id} share boundaries: {', '.join(overlap)}"
                    )
        seen.update(wave_set)
        completed.update(wave_set)

    omitted = sorted(tasks.keys() - seen)
    if omitted:
        errors.append(f"wave plan omits tasks: {', '.join(omitted)}")
    return errors


def _metadata_lines(lines: list[str]) -> list[str]:
    header: list[str] = []
    for line in lines:
        if line.startswith("## "):
            break
        if line.startswith("# ") or METADATA_LINE.match(line):
            header.append(line.rstrip())
    return header


def _verification_rows(lines: list[str]) -> list[list[str]]:
    _locate_nyx()
    from nyx.spec_body import section_body, table_rows
    from nyx.spec_validation import VERIFICATION_MATRIX_HEADER
    return table_rows(
        section_body(lines, "## Verification"), VERIFICATION_MATRIX_HEADER
    )


def build_closure_manifest(spec_path: Path) -> str:
    """Generate the mechanical closure view; semantic correctness remains review-owned."""
    _locate_nyx()
    from nyx.spec_body import ID_PATTERN, boundary_paths, boundary_rows, collect_definitions, criterion_contract_refs, parse_tasks, section_body, task_block, transitive_referenced_ids
    from nyx.spec_validation import VERIFICATION_MATRIX_HEADER
    lines = spec_path.read_text(encoding="utf-8").splitlines()
    tasks = parse_tasks(lines)
    definitions = collect_definitions(lines)
    criteria = sorted(item for item in definitions if item.startswith("AC-"))
    writable, purposes, _errors = boundary_paths(lines, tasks, "3")
    owners = {
        criterion: task.task_id for task in tasks.values() for criterion in task.owns
    }
    output = ["# Generated closure manifest", ""]
    output.append(
        "Generated from the normative specification. It exposes structural mappings; "
        "the planner and closer remain responsible for semantic completeness."
    )
    output.extend(
        [
            "",
            "## Criterion traceability",
            "",
            "| Criterion | Requirements | Decisions | Owner | Writable file-purpose ownership |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for criterion in criteria:
        requirements, decisions = criterion_contract_refs(criterion, definitions)
        owner = owners.get(criterion, "UNOWNED")
        mapped = []
        for path in sorted(writable.get(owner, set())):
            purpose = purposes.get((owner, path), "")
            if criterion in ID_PATTERN.findall(purpose):
                mapped.append(f"`{path}` — {purpose}")
        output.append(
            "| "
            + " | ".join(
                [
                    f"`{criterion}`",
                    ", ".join(f"`{item}`" for item in requirements) or "MISSING",
                    ", ".join(f"`{item}`" for item in decisions) or "MISSING",
                    f"`{owner}`" if owner != "UNOWNED" else owner,
                    "<br>".join(mapped) or "MISSING",
                ]
            )
            + " |"
        )
    output.extend(
        [
            "",
            "## Generated task-excerpt coverage",
            "",
            "| Task | Owned criteria | Included references | Boundaries | State |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    verification = section_body(lines, "## Verification")
    for task_id, task in sorted(tasks.items()):
        owned_blocks = [
            definitions[item] for item in sorted(task.owns) if item in definitions
        ]
        scope = "\n".join(
            task_block(lines, task_id)
            + [line for block in owned_blocks for line in block]
            + boundary_rows(lines, task_id)
            + verification
        )
        references = transitive_referenced_ids(scope, definitions, task.owns)
        unresolved = [item for item in references if item not in definitions]
        output.append(
            "| "
            + " | ".join(
                [
                    f"`{task_id}`",
                    ", ".join(f"`{item}`" for item in sorted(task.owns)) or "none",
                    ", ".join(f"`{item}`" for item in references) or "none",
                    ", ".join(f"`{item}`" for item in sorted(task.boundaries))
                    or "none",
                    "UNRESOLVED: " + ", ".join(unresolved)
                    if unresolved
                    else "SELF-CONTAINED",
                ]
            )
            + " |"
        )
    output.extend(
        [
            "",
            "## Verification contract",
            "",
            VERIFICATION_MATRIX_HEADER,
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for row in _verification_rows(lines):
        output.append("| " + " | ".join(row) + " |")
    output.extend(["", "## Closure preflight", ""])
    output.extend(section_body(lines, "## Closure preflight") or ["(missing)"])
    return "\n".join(output).rstrip() + "\n"


CRITIQUE_CONTEXT_SECTIONS = {
    "sanity": (
        "## Objective",
        "## Requirements",
        "## Anti-requirements",
        "## Verified current behavior",
        "## Decisions",
        "## File boundaries",
        "## Verification",
        "## Closure review",
    ),
    "design": (
        "## Objective",
        "## Requirements",
        "## Anti-requirements",
        "## Verified current behavior",
        "## Decisions",
        "## File boundaries",
        "## Closure review",
    ),
    "planner": (
        "## Objective",
        "## Requirements",
        "## Anti-requirements",
        "## Verified current behavior",
        "## Decisions",
        "## File boundaries",
        "## Acceptance criteria",
        "## Tasks",
        "## Verification",
        "## Documentation and human materials",
        "## Closure preflight",
        "## Closure review",
    ),
}


def build_critique_context(spec_path: Path, role: str) -> str:
    _locate_nyx()
    from nyx.spec_body import section_body
    lines = spec_path.read_text(encoding="utf-8").splitlines()
    if role == "closer":
        return (
            spec_path.read_text(encoding="utf-8").rstrip()
            + "\n\n"
            + build_closure_manifest(spec_path)
        )
    if role not in CRITIQUE_CONTEXT_SECTIONS:
        raise ValueError(f"unknown critique role context: {role}")
    output = [f"# Critique context — {role}", ""]
    output.extend(_metadata_lines(lines))
    for heading in CRITIQUE_CONTEXT_SECTIONS[role]:
        body = section_body(lines, heading)
        if heading in lines:
            output.extend(["", heading, ""])
            output.extend(body)
    if role == "planner":
        output.extend(["", build_closure_manifest(spec_path).rstrip()])
    return "\n".join(output).rstrip() + "\n"


def _file_digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def build_authority_snapshot(
    spec_path: Path, workspace: Path, spec_root: Path
) -> str:
    """Capture applicable instruction text and cited verification authority once."""
    _locate_nyx()
    from nyx.spec_body import source_path_citations, source_path_tokens, within
    from nyx.spec_header import metadata_value
    lines = spec_path.read_text(encoding="utf-8").splitlines()
    target_value = metadata_value(lines, "Target repo")
    if not target_value:
        raise ValueError("spec is missing Target repo")
    try:
        target = Path(target_value).resolve(strict=True)
    except FileNotFoundError as error:
        raise ValueError(f"Target repo does not exist: {target_value}") from error
    workspace = workspace.resolve(strict=True)
    instructions: set[Path] = set()
    for root in (workspace, target):
        for name in ("AGENTS.md", "CLAUDE.md"):
            candidate = root / name
            if candidate.is_file():
                instructions.add(candidate.resolve())
    if within(spec_path, spec_root):
        current = spec_path.resolve().parent
        root = spec_root.resolve()
        while True:
            for name in ("AGENTS.md", "CLAUDE.md"):
                candidate = current / name
                if candidate.is_file():
                    instructions.add(candidate.resolve())
            if current == root:
                break
            current = current.parent
    referenced_paths = source_path_tokens("\n".join(lines))
    for raw in referenced_paths:
        candidate = Path(raw)
        candidate = candidate if candidate.is_absolute() else target / candidate
        parent = candidate.parent.resolve()
        if within(parent, target):
            current = target
            relative = parent.relative_to(target)
            for component in relative.parts:
                current /= component
                for name in ("AGENTS.md", "CLAUDE.md"):
                    instruction = current / name
                    if instruction.is_file():
                        instructions.add(instruction.resolve())
    authorities: dict[Path, set[tuple[int, int] | None]] = {}
    for row in _verification_rows(lines):
        if len(row) < 2:
            continue
        for token, start, end in source_path_citations(row[1]):
            cited = Path(token)
            if cited.is_absolute():
                candidate = cited
            else:
                target_candidate = target / cited
                workspace_candidate = workspace / cited
                candidate = (
                    target_candidate
                    if target_candidate.is_file()
                    else workspace_candidate
                )
            if not candidate.is_file():
                raise ValueError(
                    f"cited verification authority does not exist: {candidate}"
                )
            if not any(
                within(candidate, root) for root in (target, workspace, spec_root)
            ):
                raise ValueError(
                    f"cited verification authority is outside allowed roots: {candidate}"
                )
            citation = None if start is None or end is None else (start, end)
            authorities.setdefault(candidate.resolve(), set()).add(citation)
    for instruction in instructions:
        authorities.pop(instruction, None)
    output = [
        "# Instruction and CI authority snapshot",
        "",
        f"Target repo: `{target}`",
        f"Spec: `{spec_path.resolve()}`",
        f"Baseline: `{metadata_value(lines, 'Baseline') or 'MISSING'}`",
        "",
        "Every included file is hash-stamped. Regenerate on any hash or baseline drift.",
        "",
        "## Inventory",
        "",
        "| Kind | Path | SHA-256 | Bytes |",
        "| --- | --- | --- | --- |",
    ]
    for kind, paths in (
        ("instruction", instructions),
        ("verification authority", set(authorities)),
    ):
        for path in sorted(paths):
            output.append(
                f"| {kind} | `{path}` | `{_file_digest(path)}` | {path.stat().st_size} |"
            )
    for heading, paths in (
        ("Applicable instructions", instructions),
        ("Cited verification authorities", set(authorities)),
    ):
        output.extend(["", f"## {heading}", ""])
        if not paths:
            output.append("(none resolved)")
            continue
        for path in sorted(paths):
            if heading == "Applicable instructions":
                excerpts = [(None, path.read_text(encoding="utf-8"))]
            else:
                citations = authorities[path]
                source_lines = path.read_text(encoding="utf-8").splitlines()
                if None in citations:
                    excerpts = [(None, "\n".join(source_lines))]
                else:
                    excerpts = []
                    for start, end in sorted(
                        item for item in citations if item is not None
                    ):
                        if start < 1 or end < start or end > len(source_lines):
                            raise ValueError(
                                f"authority citation outside file: {path}:{start}-{end}"
                            )
                        body = "\n".join(source_lines[start - 1 : end])
                        excerpts.append((f"{start}-{end}", body))
            for line_range, body in excerpts:
                label = f"{path}:{line_range}" if line_range else str(path)
                output.extend([f"### `{label}`", "", "```text", body, "```", ""])
        while output and output[-1] == "":
            output.pop()
    return "\n".join(output).rstrip() + "\n"


def build_task_excerpt(spec_path: Path, task_id: str) -> str:
    _locate_nyx()
    from nyx.spec_body import boundary_rows, collect_definitions, parse_tasks, section_body, task_block, transitive_referenced_ids
    lines = spec_path.read_text(encoding="utf-8").splitlines()
    tasks = parse_tasks(lines)
    if task_id not in tasks:
        known = ", ".join(sorted(tasks)) or "none"
        raise ValueError(f"unknown task {task_id} in {spec_path} (defined: {known})")

    block = task_block(lines, task_id)
    definitions = collect_definitions(lines)
    owned = sorted(tasks[task_id].owns)
    owned_blocks = [definitions[item] for item in owned if item in definitions]
    rows = boundary_rows(lines, task_id)
    verification = section_body(lines, "## Verification")

    scope = "\n".join(
        block + [line for item in owned_blocks for line in item] + rows + verification
    )
    referenced = transitive_referenced_ids(scope, definitions, tasks[task_id].owns)
    unresolved = [item for item in referenced if item not in definitions]
    if unresolved:
        raise ValueError(
            f"{task_id} excerpt cites undefined IDs: {', '.join(unresolved)}"
        )

    parts: list[str] = [f"# Task excerpt — {task_id}", ""]
    parts.append(
        "This excerpt is the self-contained task contract. A referenced ID "
        "absent here is a validation error; stop."
    )
    parts.append("")
    parts.extend(["## Package metadata", ""])
    parts.extend(_metadata_lines(lines) or ["(none recorded)"])
    parts.extend(["", "## Task", ""])
    parts.extend(block)

    parts.extend(["", "## Owned acceptance criteria", ""])
    if owned_blocks:
        for item in owned_blocks:
            parts.extend(item)
            parts.append("")
        parts.pop()
    else:
        parts.append("(none resolved from the criteria section)")

    if referenced:
        parts.extend(["", "## Referenced requirements, facts, and decisions", ""])
        for identifier in referenced:
            parts.extend(definitions[identifier])
            parts.append("")
        parts.pop()

    parts.extend(["", f"## File boundaries ({task_id})", ""])
    parts.extend(rows or ["(no boundary row names this task)"])

    parts.extend(["", "## Verification", ""])
    parts.extend(verification or ["(none recorded)"])

    return "\n".join(parts).rstrip() + "\n"


def validate_no_duplication(spec_path: Path, artifact: Path) -> list[str]:
    _locate_nyx()
    from nyx.spec_body import ID_PATTERN
    spec_text = spec_path.read_text(encoding="utf-8")
    artifact_text = artifact.read_text(encoding="utf-8")
    errors: list[str] = []
    for line in spec_text.splitlines():
        stripped = line.strip()
        if len(stripped) < 50 or not ID_PATTERN.search(stripped):
            continue
        if stripped in artifact_text:
            errors.append(
                f"{artifact} copies authoritative requirement/decision prose: {stripped[:80]}"
            )
    return errors


OVERLAP_LIFECYCLES = frozenset(
    {
        "under_development",
        "queue",
        "in_progress",
        "needs_fixes",
        "awaiting_retrospective",
    }
)
OVERLAP_TABLE_HEADER = "| Task | File | Access and purpose |"
OVERLAP_GAP_LINES = (
    "gap: a file written as an absolute path in one package and a relative path in another is not matched",
    "gap: a relative path naming another product folder's file is not matched",
    "gap: packages targeting different repositories in one product folder can falsely pair on the same relative path",
)
OVERLAP_CROSS_FOLDER = "cross-folder"
_OVERLAP_NON_LITERAL = re.compile(r"[*?\[<>{}]")


def _overlap_classify(access: str) -> str:
    """Classify an Access cell as conditional, read, write or unclassified."""
    text = access.lower().strip()
    if "write only" in text:
        return "conditional"
    if text.startswith("read") and "write" not in text:
        return "read"
    if text.startswith(("write", "create")):
        return "write"
    return "unclassified"


def _overlap_inspect(record: dict[str, object]) -> dict[str, object]:
    """Read one scanned record's written set, or the reason it was not inspected."""
    _locate_nyx()
    from nyx.spec_body import section_body, table_rows
    from nyx.spec_header import metadata_value
    package_path = str(record["package_path"])
    inspected: dict[str, object] = {
        "path": package_path,
        "lifecycle": record["lifecycle"],
        "folder": package_path.split("/", 1)[0],
        "target": None,
        "reason": None,
        "writes": {},
        "non_literal": set(),
        "unclassified": [],
    }
    data = record["data"]
    if data is None:
        inspected["reason"] = "anchor unreadable or not a regular file"
        return inspected
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        inspected["reason"] = "anchor is not UTF-8"
        return inspected
    lines = text.splitlines()
    header = []
    for line in lines:
        if line.startswith("## "):
            break
        header.append(line)
    inspected["target"] = metadata_value(header, "Target repo")
    if not any(line.strip() == "## File boundaries" for line in lines):
        inspected["reason"] = "no File boundaries section (missing ## File boundaries heading)"
        return inspected
    body = section_body(lines, "## File boundaries")
    if not any(line.rstrip() == OVERLAP_TABLE_HEADER for line in body):
        inspected["reason"] = "no File boundaries table (exact header missing)"
        return inspected
    flags: dict[str, list[bool]] = {}
    for cells in table_rows(body, OVERLAP_TABLE_HEADER):
        if len(cells) != 3:
            inspected["unclassified"].append(" | ".join(cells))
            continue
        kind = _overlap_classify(cells[2])
        if kind == "unclassified":
            inspected["unclassified"].append(cells[2])
        elif kind != "read":
            for token in re.findall(r"`([^`]+)`", cells[1]):
                if not token.strip():
                    continue
                # Leading or trailing whitespace makes any token non-literal;
                # interior whitespace does so only for a relative token, since
                # an absolute token is compared as its exact string.
                if (
                    _OVERLAP_NON_LITERAL.search(token)
                    or token != token.strip()
                    or (not token.startswith("/") and re.search(r"\s", token))
                ):
                    inspected["non_literal"].add(token)
                else:
                    flags.setdefault(token, []).append(kind == "conditional")
    inspected["writes"] = {token: all(values) for token, values in flags.items()}
    return inspected


def _overlap_match(first: str, second: str) -> str | None:
    """Return the shared path of two written tokens in one key space."""
    if first == second:
        return first
    if first.endswith("/") and second.startswith(first):
        return second
    if second.endswith("/") and first.startswith(second):
        return first
    return None


def _overlap_shared(
    first: dict[str, object], second: dict[str, object]
) -> set[str]:
    shared: set[str] = set()
    for left in first["writes"]:
        for right in second["writes"]:
            absolute = left.startswith("/")
            if absolute != right.startswith("/"):
                continue
            if not absolute and first["folder"] != second["folder"]:
                continue
            matched = _overlap_match(left, right)
            if matched is not None:
                shared.add(matched)
    return shared


def _overlap_conditional(package: dict[str, object], shared: str) -> bool:
    """True when every token giving the package this path is a conditional write."""
    flags = [
        conditional
        for token, conditional in package["writes"].items()
        if token.startswith("/") == shared.startswith("/")
        and _overlap_match(token, shared) == shared
    ]
    return bool(flags) and all(flags)


def _overlap_shortest(
    edges: dict[str, list[str]], start: str, goal: str
) -> list[str] | None:
    """Shortest path over sorted neighbours; ties go to the smaller path sequence."""
    parents: dict[str, str | None] = {start: None}
    queue = [start]
    for current in queue:
        if current == goal:
            break
        for neighbour in edges.get(current, []):
            if neighbour not in parents:
                parents[neighbour] = current
                queue.append(neighbour)
    if goal not in parents:
        return None
    path = [goal]
    while parents[path[-1]] is not None:
        path.append(parents[path[-1]])
    return path[::-1]


def _overlap_order(
    edges: dict[str, list[str]], first: str, second: str
) -> tuple[str, list[str] | None]:
    forward = _overlap_shortest(edges, first, second)
    backward = _overlap_shortest(edges, second, first)
    found = [path for path in (forward, backward) if path is not None]
    if not found:
        return "undeclared", None
    best = min(found, key=lambda path: (len(path), path))
    if forward is not None and backward is not None:
        return "cycle", best
    if len(best) == 2:
        return "direct", None
    return "chain", best


def _overlap_read_anchor(spec_root: Path, package_path: str) -> bytes | None:
    """Read one package's anchor, or None when it is not a readable regular file."""
    anchor = spec_root / package_path / "spec.md"
    try:
        mode = anchor.lstat().st_mode
        if not stat.S_ISREG(mode):
            return None
        # Honor ordinary permission bits even when the reader runs as root.
        if not mode & (stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH):
            return None
        return anchor.read_bytes()
    except OSError:
        return None


def _overlap_records(spec_root: Path) -> tuple[list[dict[str, object]], bool]:
    """Read every package under the root through Nyx's scan.

    Returns records shaped for the report and whether identity coverage is
    complete. Every parsed prerequisite row, guessed or reviewed, orders a
    pair.
    """
    # Nyx's scan refuses a root that is itself a symbolic link; the resolver
    # checks follow one, so scan the folder it names. Reports still show the
    # root as it was given.
    try:
        spec_root = spec_root.resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise ValueError("specification root cannot be read") from error
    _locate_nyx()
    from nyx.catalog import scan_packages
    from nyx.spec_validation import LIFECYCLE_DIRECTORIES

    scan = scan_packages(spec_root)
    records: list[dict[str, object]] = []
    for scanned in scan.records:
        relationship = scanned.relationship
        lifecycle = LIFECYCLE_DIRECTORIES.get(scanned.stage)
        records.append(
            {
                "package_path": scanned.package_path,
                "lifecycle": lifecycle,
                "data": (
                    _overlap_read_anchor(spec_root, scanned.package_path)
                    if lifecycle in OVERLAP_LIFECYCLES
                    else None
                ),
                "relationship": relationship,
                "candidate_ids": scanned.candidate_ids,
                "package_id": scanned.package_id,
            }
        )
    return records, scan.status == "complete"


def build_overlap_report(spec_root: Path) -> str:
    """Build the read-only file-boundary overlap report for one specification root."""
    records, identity_complete = _overlap_records(spec_root)
    index: dict[str, list[dict[str, object]]] = {}
    for record in records:
        for candidate in record["candidate_ids"]:
            index.setdefault(candidate, []).append(record)

    edges: dict[str, set[str]] = {}
    unresolved: list[tuple[str, int, str]] = []
    for record in records:
        relationship = record["relationship"]
        if relationship is None:
            continue
        in_scope = record["lifecycle"] in OVERLAP_LIFECYCLES
        for number, row in enumerate(relationship["prerequisites"], start=1):
            target = row["target_package_id"]
            if target is None:
                reason = "malformed"
                label = f"row {number}"
            else:
                label = target
                candidates = index.get(target, [])
                if len(candidates) == 1 and candidates[0] is record:
                    continue
                if not candidates:
                    reason = "unknown" + ("" if identity_complete else ", coverage incomplete")
                elif len(candidates) > 1:
                    reason = "duplicate"
                elif candidates[0]["package_id"] != target:
                    reason = "invalid identity"
                else:
                    edges.setdefault(str(record["package_path"]), set()).add(
                        str(candidates[0]["package_path"])
                    )
                    continue
            if in_scope:
                unresolved.append((str(record["package_path"]), number, f"{label}: {reason}"))
    sorted_edges = {key: sorted(value) for key, value in edges.items()}

    packages = [
        _overlap_inspect(record)
        for record in records
        if record["lifecycle"] in OVERLAP_LIFECYCLES
    ]
    packages.sort(key=lambda package: str(package["path"]))
    not_inspected = [package for package in packages if package["reason"]]
    inspected = [package for package in packages if not package["reason"]]

    def label(package: dict[str, object]) -> str:
        return f"{package['path']} ({package['lifecycle']})"

    groups: dict[str, list[dict[str, object]]] = {}
    group_packages: dict[str, set[str]] = {}
    for package in inspected:
        group_packages.setdefault(str(package["folder"]), set()).add(str(package["path"]))
    for number, first in enumerate(inspected):
        for second in inspected[number + 1 :]:
            shared = _overlap_shared(first, second)
            if not shared:
                continue
            status, chain = _overlap_order(
                sorted_edges, str(first["path"]), str(second["path"])
            )
            ordered = sorted(shared)
            conditional_only = all(
                _overlap_conditional(first, path) or _overlap_conditional(second, path)
                for path in ordered
            )
            name = (
                str(first["folder"])
                if first["folder"] == second["folder"]
                else OVERLAP_CROSS_FOLDER
            )
            groups.setdefault(name, []).append(
                {
                    "first": first,
                    "second": second,
                    "shared": ordered,
                    "status": status,
                    "chain": chain,
                    "conditional_only": conditional_only,
                }
            )
            if name == OVERLAP_CROSS_FOLDER:
                group_packages.setdefault(name, set()).update(
                    (str(first["path"]), str(second["path"]))
                )

    out = [
        "File-boundary overlap report",
        f"root: {spec_root}",
        f"identity coverage: {'complete' if identity_complete else 'incomplete'}",
        *OVERLAP_GAP_LINES,
        "order: each arrow points from a package to its declared prerequisite",
        "",
    ]
    total = Counter()
    names = sorted(name for name in group_packages if name != OVERLAP_CROSS_FOLDER)
    if OVERLAP_CROSS_FOLDER in groups:
        names.append(OVERLAP_CROSS_FOLDER)
    for name in names:
        pairs = groups.get(name, [])
        counts = Counter(str(pair["status"]) for pair in pairs)
        conditional_count = sum(1 for pair in pairs if pair["conditional_only"])
        out.append(f"== {name} ==")
        out.append(
            f"summary: packages inspected {len(group_packages[name])}; "
            f"overlapping pairs {len(pairs)}; direct {counts['direct']}; "
            f"chain {counts['chain']}; cycle {counts['cycle']}; "
            f"undeclared {counts['undeclared']}; conditional-only {conditional_count}"
        )
        total.update(counts)
        total["pairs"] += len(pairs)
        total["conditional-only"] += conditional_count
        writers: dict[str, dict[str, dict[str, object]]] = {}
        for pair in pairs:
            first = pair["first"]
            second = pair["second"]
            out.append(f"pair: {label(first)} [target: {first['target']}]")
            out.append(f"      {label(second)} [target: {second['target']}]")
            out.append(f"  shared: {', '.join(pair['shared'])}")
            status = str(pair["status"])
            if pair["chain"]:
                status += ": " + " -> ".join(pair["chain"])
            out.append(f"  order: {status}")
            if pair["conditional_only"]:
                out.append("  conditional-only")
            for path in pair["shared"]:
                for package in (first, second):
                    writers.setdefault(path, {})[str(package["path"])] = package
        if writers:
            out.append("shared files:")
            for path in sorted(writers):
                out.append(f"  {path}")
                for package_path in sorted(writers[path]):
                    package = writers[path][package_path]
                    mark = " (conditional)" if _overlap_conditional(package, path) else ""
                    out.append(f"    {label(package)}{mark}")
        out.append("")
    out.append(
        f"total: packages in scope {len(packages)}; inspected {len(inspected)}; "
        f"overlapping pairs {total['pairs']}; direct {total['direct']}; "
        f"chain {total['chain']}; cycle {total['cycle']}; "
        f"undeclared {total['undeclared']}; conditional-only {total['conditional-only']}"
    )
    out.append("")
    out.append("== not inspected ==")
    out.extend(f"{label(package)}: {package['reason']}" for package in not_inspected)
    out.append("")
    out.append("== unclassified rows ==")
    for package in inspected:
        out.extend(f"{label(package)}: {text}" for text in package["unclassified"])
    out.append("")
    out.append("== non-literal ==")
    for package in inspected:
        out.extend(f"{label(package)}: {token}" for token in sorted(package["non_literal"]))
    out.append("")
    out.append("== unresolved prerequisites ==")
    out.extend(
        f"{path}: {text}" for path, _number, text in sorted(unresolved)
    )
    return "\n".join(out) + "\n"


def _report_nyx_unavailable(error: Exception, collected: list[str]) -> int:
    """Print the errors already collected, then the one Nyx line; exit status 1."""
    for message in collected:
        print(f"ERROR: {message}")
    print(f"ERROR: {_nyx_unavailable_message(error)}")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--overlap-report",
        action="store_true",
        help="print the read-only file-boundary overlap report",
    )
    parser.add_argument(
        "--workspace",
        type=Path,
        default=Path(os.environ.get("AGENT_WORKSPACE") or Path.cwd()),
        help="tooling workspace root (default: $AGENT_WORKSPACE or the current directory)",
    )
    parser.add_argument(
        "--user-install",
        action="store_true",
        help="validate the user-level layout (no tooling workspace) instead of --workspace",
    )
    parser.add_argument("--package", type=Path)
    parser.add_argument(
        "--spec-root",
        help="specification storage root (default: $SPEC_ROOT); "
        "independent of the tooling --workspace",
    )
    parser.add_argument("--artifact", action="append", type=Path, default=[])
    parser.add_argument("--waves", type=Path)
    parser.add_argument(
        "--task",
        help="print a self-contained excerpt of the named task (requires --package)",
    )
    parser.add_argument(
        "--critique-context",
        choices=("sanity", "design", "planner", "closer"),
        help="print the generated role-specific critique context (requires --package)",
    )
    parser.add_argument(
        "--closure-manifest",
        action="store_true",
        help="print the generated closure manifest (requires --package)",
    )
    parser.add_argument(
        "--authority-snapshot",
        action="store_true",
        help="print one hash-stamped instruction/CI snapshot (requires --package)",
    )
    parser.add_argument("--skip-installation", action="store_true")
    parser.add_argument(
        "--write-adapters",
        action="store_true",
        help="regenerate Claude role adapter bodies from roles/ and exit",
    )
    args = parser.parse_args()

    if args.write_adapters:
        try:
            written = write_adapters(args.workspace, user_install=args.user_install)
        except (OSError, ValueError) as error:
            print(f"ERROR: {error}", file=sys.stderr)
            return 1
        for path in written:
            print(f"wrote {path}")
        print(f"{len(written)} adapter(s) regenerated")
        return 0

    spec_root: Path | None = None
    if args.package or args.overlap_report:
        try:
            spec_root = locations.specification_root(args.spec_root)
        except locations.SpecificationRootError as error:
            print(f"ERROR: {error}", file=sys.stderr)
            return 1

    if args.overlap_report:
        if (
            args.package
            or args.artifact
            or args.waves
            or args.task
            or args.critique_context
            or args.closure_manifest
            or args.authority_snapshot
        ):
            print(
                "ERROR: --overlap-report cannot be combined with other modes",
                file=sys.stderr,
            )
            return 1
        try:
            report = build_overlap_report(spec_root)
        except NYX_UNAVAILABLE as error:
            print(f"ERROR: {_nyx_unavailable_message(error)}", file=sys.stderr)
            return 1
        except ValueError as error:
            print(f"ERROR: {error}", file=sys.stderr)
            return 1
        print(report, end="")
        return 0

    output_modes = sum(
        bool(value)
        for value in (
            args.task,
            args.critique_context,
            args.closure_manifest,
            args.authority_snapshot,
        )
    )
    if output_modes > 1:
        print("ERROR: choose only one generated-output mode")
        return 1
    if output_modes:
        if not args.package:
            print("ERROR: generated output requires --package")
            return 1
        spec_path = args.package if args.package.is_file() else args.package / "spec.md"
        if not spec_path.exists():
            print(f"ERROR: missing spec.md: {spec_path}")
            return 1
        task_errors: list[str] = []
        if not args.skip_installation:
            task_errors.extend(validate_installation(args.workspace, user_install=args.user_install))
        requires_closed_contract = bool(
            args.task or args.closure_manifest or args.critique_context == "closer"
        )
        try:
            _locate_nyx()
            if requires_closed_contract:
                task_errors.extend(validate_package(args.package, spec_root))
            if task_errors:
                for error in task_errors:
                    print(f"ERROR: {error}")
                return 1
            if args.task:
                generated = build_task_excerpt(spec_path, args.task)
            elif args.critique_context:
                generated = build_critique_context(spec_path, args.critique_context)
            elif args.closure_manifest:
                generated = build_closure_manifest(spec_path)
            else:
                generated = build_authority_snapshot(
                    spec_path, args.workspace, spec_root
                )
            print(generated, end="")
        except NYX_UNAVAILABLE as error:
            return _report_nyx_unavailable(error, task_errors)
        except ValueError as error:
            print(f"ERROR: {error}")
            return 1
        return 0

    errors: list[str] = []
    if not args.skip_installation:
        errors.extend(validate_installation(args.workspace, user_install=args.user_install))
    if args.package:
        try:
            errors.extend(validate_package(args.package, spec_root))
            spec_path = (
                args.package if args.package.is_file() else args.package / "spec.md"
            )
            for artifact in args.artifact:
                errors.extend(validate_no_duplication(spec_path, artifact))
                if artifact.name == "merge_summary.md":
                    errors.extend(validate_merge_summary(artifact))
            if args.waves:
                errors.extend(validate_task_waves(spec_path, args.waves))
        except NYX_UNAVAILABLE as error:
            return _report_nyx_unavailable(error, errors)

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("workflow validation passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
