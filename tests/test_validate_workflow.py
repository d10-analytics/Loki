from __future__ import annotations

import copy
import contextlib
import io
import os
import re
import shutil
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).parents[1] / "scripts" / "validate_workflow.py"
SPEC = importlib.util.spec_from_file_location("validate_workflow", MODULE_PATH)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VALIDATOR
SPEC.loader.exec_module(VALIDATOR)


def without_spec_root(**overrides: str) -> dict[str, str]:
    """The current environment except SPEC_ROOT, so an owner value cannot reach a case."""
    environment = {
        key: value for key, value in os.environ.items() if key != "SPEC_ROOT"
    }
    environment.update(overrides)
    return environment


VALID_SPEC = """# Example

Critique contract: 2
Status: approved
Branch: spec/example
Target repo: /tmp/repo
Baseline: abc123
Sanity Recommendation: IMPLEMENT
Sanity Baseline: abc123
Human Sanity Decision: AFFIRMED
Closure: approved

## Objective
Example.
## Requirements
- `R-01` — Do the thing.
## Anti-requirements
- `AR-01` — Do not do another thing.
## Verified current behavior
- `F-01` — Current fact at `src/a.py:1`.
## Decisions
- `D-01` — Use the existing owner.
## File boundaries
| Task | File | Access and purpose |
| --- | --- | --- |
| T01 | `src/a.py` | Write: existing behavior owner for `AC-01` |
| T01 | `tests/test_a.py` | Write: natural trigger proof for `AC-01` |
## Acceptance criteria
- [ ] `AC-01` — The thing is observable through the real trigger and returns the exact result.
## Tasks
### T01 — Do the thing
- Objective: Do the thing.
- Owns: `AC-01`.
- Depends on: none.
- Boundaries: `src/a.py`, `tests/test_a.py`.
- Risk: standard.
- Implementation: Extend the existing owner.
- Behavioral proof: Assert the exact result.
## Closure matrix
| Criterion | Requirements and decisions | Task | Exact writable file-purpose ownership |
| --- | --- | --- | --- |
| `AC-01` | `R-01`, `D-01` | `T01` | `src/a.py`: `ExistingOwner.apply` implementation; `tests/test_a.py`: natural trigger proof |
| Invariant class | Scope reconciled | Authority or evidence | Result |
| --- | --- | --- | --- |
| Stable-ID expansion and generated excerpt | T01 and its excerpt | Explicit IDs and generated output | RECONCILED |
| Verification fidelity | Full suite lane | `AGENTS.md` | RECONCILED |
| Behavioral proof discrimination | AC-01 trigger and owner | AC-01 assertion | RECONCILED |
| Contract-domain coverage | Applicable positive and negative cases | R-01 and AR-01 | RECONCILED |
| Commit order | Production-first and test-first | T01 decomposition | RECONCILED |
## Verification
| Lane | Authority | Command | Required stage | Runner | Sandbox policy | CI-only | Push required |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Full suite | `AGENTS.md` | `pytest` | pre-queue | capable-host local | skip known-incompatible sandbox | no | no |
- Focused checks: test A.
## Documentation and human materials
- Documentation impact: none.
"""

_V2_CLOSURE_START = VALID_SPEC.index("## Closure matrix")
_V2_CLOSURE_END = VALID_SPEC.index("## Verification")
VALID_SPEC_V3 = (
    (
        VALID_SPEC[:_V2_CLOSURE_START]
        + """## Closure preflight
| Invariant class | Evidence references | Status |
| --- | --- | --- |
| Stable-ID expansion and generated excerpt | `T01`, `AC-01` | RECONCILED |
| Verification fidelity | verification row and `AGENTS.md` | RECONCILED |
| Behavioral proof discrimination | `AC-01`, `T01` proof | RECONCILED |
| Contract-domain coverage | `R-01`, `AR-01`, `AC-01` | RECONCILED |
| Commit order | `T01` dependency and boundaries | RECONCILED |
"""
        + VALID_SPEC[_V2_CLOSURE_END:]
    )
    .replace("Critique contract: 2", "Critique contract: 3")
    .replace(
        "- [ ] `AC-01` — The thing is observable through the real trigger and returns the exact result.",
        "- [ ] `AC-01` — Under `R-01` and `D-01`, the thing is observable through the real trigger and returns the exact result.",
    )
)


CLEAN_LEDGER = {
    "attempts": [
        {
            "id": 1,
            "mode": "BROAD_REVIEW",
            "round": 0,
            "baseline": "abc123",
            "spec_identity": "sha256:reviewed-input",
            "author": "planner-1",
            "reviewer": "closer-1",
            "result": "PASS",
            "findings": [],
            "evidence": "Complete manifest reviewed; no findings.",
        }
    ],
    "findings": [],
    "resumptions": [],
}


def with_ledger(content: str, ledger: dict) -> str:
    return content.replace(
        "Closure: approved", "Closure ledger: 1\nClosure: approved"
    ) + ("\n## Closure review\n\n```json\n" + json.dumps(ledger, indent=2) + "\n```\n")


VALID_SPEC_V3 = with_ledger(VALID_SPEC_V3, CLEAN_LEDGER)


EXCERPT_SPEC = """# Example

Status: approved
Branch: spec/example
Target repo: /tmp/repo
Baseline: abc123
Sanity Recommendation: IMPLEMENT
Sanity Baseline: abc123
Human Sanity Decision: AFFIRMED

## Objective
Example.
## Requirements
- `R-01` — Do the thing.
- `R-02` — Do the unrelated thing.
## Anti-requirements
- `AR-01` — Do not do another thing.
## Verified current behavior
- `F-01` — Current fact at `src/a.py:1`.
- `F-02` — Unrelated fact at `src/b.py:1`.
## Decisions
- `D-01` — Use the existing owner.
- `D-02` — Unrelated decision.
## File boundaries
| Path | Action | Owning task |
| --- | --- | --- |
| `src/a.py` | modify | `T01` |
| `src/b.py` | modify | `T02` |
## Acceptance criteria
- [ ] `AC-01` — The thing is observable through the real trigger, honoring `AR-01`.
- [ ] `AC-02` — The unrelated thing is observable under `D-02`.
## Tasks
### T01 — Do the thing
- Objective: Do the thing.
- Owns: `AC-01`.
- Depends on: none.
- Boundaries: `src/a.py`, `tests/test_a.py`.
- Risk: standard.
- Implementation: Extend the existing owner per `D-01` and `F-01`.
- Behavioral proof: Assert the exact result.
### T02 — Do the unrelated thing
- Objective: Do the unrelated thing.
- Owns: `AC-02`.
- Depends on: none.
- Boundaries: `src/b.py`, `tests/test_b.py`.
- Risk: standard.
- Implementation: Follow `R-02` and `F-02`.
- Behavioral proof: Assert the exact result.
## Verification
| Lane | Authority | Command | Required stage | Runner | Sandbox policy | CI-only | Push required |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Full suite | Repository instructions | `pytest` | final audit | capable-host local | skip known-incompatible sandbox | no | no |
- Focused checks: test A.
## Documentation and human materials
- Documentation impact: none.
"""

VALID_MERGE_SUMMARY = """## Title

Merge repeated calendar imports instead of duplicating events

## Note

Importing the same calendar twice previously added a second copy of every
event, so each repeat import cluttered the schedule. Both import paths now
match events by their identifier and update the stored copy.

Key changes:

- New `event_matching.py` matches an incoming event to a stored one by its
  identifier and start time.
- A matched event keeps the reminders that the user added.

Not changed: recurrence rules, time zone handling, and the UI.
"""


class ClosureLedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "AGENTS.md").write_text("Run pytest.\n")
        self.empty = self.root / "empty"
        self.empty.mkdir()
        self.base = (
            VALID_SPEC_V3.split("## Closure review")[0]
            .replace("Closure ledger: 1\n", "")
            .replace("/tmp/repo", str(self.root))
        )

    def check(self, ledger: dict, *, approved: bool = True) -> list[str]:
        path = self.root / "spec.md"
        text = with_ledger(self.base, ledger)
        if not approved:
            text = text.replace("Closure: approved", "Closure: pending")
        path.write_text(text)
        return VALIDATOR.validate_package(path, self.empty)

    def repaired(self) -> dict:
        ledger = copy.deepcopy(CLEAN_LEDGER)
        ledger["attempts"][0].update(result="FAIL", findings=["CL-01"])
        repair = copy.deepcopy(ledger["attempts"][0])
        repair.update(
            id=2,
            mode="REPAIR_VERIFICATION",
            round=1,
            spec_identity="sha256:repaired-input",
            reviewer="closer-2",
            result="PASS",
        )
        ledger["attempts"].append(repair)
        ledger["findings"].append(
            {
                "id": "CL-01",
                "origin_attempt": 1,
                "material": True,
                "disposition": "ACCEPT",
                "rationale": "Unchanged consumer bypasses required owner.",
                "status": "RESOLVED",
                "verification_attempt": 2,
                "evidence": "Caller X reaches fallback Y without admission; D-01 violated.",
                "repair_evidence": "Before/after owner and caller excerpts at reviewed identities.",
                "verification_evidence": "Independent closer replayed counterexample; natural-trigger assertion excludes bypass.",
            }
        )
        return ledger


    def test_closer_generation_rejects_false_approval_but_early_context_still_loads(
        self,
    ) -> None:
        ledger = self.repaired()
        ledger["findings"][0]["status"] = "OPEN"
        p = self.root / "spec.md"
        p.write_text(with_ledger(self.base, ledger))
        for role, expected in (("closer", 1), ("planner", 0)):
            result = subprocess.run(
                [
                    sys.executable,
                    str(MODULE_PATH),
                    "--skip-installation",
                    "--spec-root",
                    str(self.empty),
                    "--package",
                    str(p),
                    "--critique-context",
                    role,
                ],
                check=False,
                capture_output=True,
                text=True,
                env=without_spec_root(),
            )
            self.assertEqual(expected, result.returncode, result.stdout + result.stderr)
            self.assertIn(
                "Closure ledger: 1",
                result.stdout if role == "planner" else p.read_text(),
            )


class MergeSummaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.empty = self.root / "empty"
        self.empty.mkdir()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def check(self, content: str) -> list[str]:
        path = self.root / "merge_summary.md"
        path.write_text(content, encoding="utf-8")
        return VALIDATOR.validate_merge_summary(path)

    def test_template_conforming_summary_passes(self) -> None:
        self.assertEqual(self.check(VALID_MERGE_SUMMARY), [])

    def test_extra_headings_fail(self) -> None:
        errors = self.check("# Merge Summary\n\n" + VALID_MERGE_SUMMARY)
        self.assertTrue(any("exactly the headings" in e for e in errors))
        errors = self.check(VALID_MERGE_SUMMARY + "\n### Human materials\n\nNone.\n")
        self.assertTrue(any("exactly the headings" in e for e in errors))

    def test_title_rules(self) -> None:
        prefixed = VALID_MERGE_SUMMARY.replace(
            "Merge repeated", "Feat: merge repeated"
        )
        self.assertTrue(any("commit-type prefix" in e for e in self.check(prefixed)))
        dotted = VALID_MERGE_SUMMARY.replace("duplicating events", "duplicating events.")
        self.assertTrue(any("end with a period" in e for e in self.check(dotted)))
        long = VALID_MERGE_SUMMARY.replace(
            "duplicating events", "duplicating events " + "x" * 60
        )
        self.assertTrue(any("exceeds 72" in e for e in self.check(long)))

    def test_note_structure_rules(self) -> None:
        no_keys = VALID_MERGE_SUMMARY.replace("Key changes:", "Changes:")
        self.assertTrue(any("`Key changes:`" in e for e in self.check(no_keys)))
        one_bullet = VALID_MERGE_SUMMARY.replace(
            "- A matched event keeps the reminders that the user added.\n",
            "",
        )
        self.assertTrue(
            any("at least two bullets" in e for e in self.check(one_bullet))
        )
        no_unchanged = VALID_MERGE_SUMMARY.replace("Not changed:", "Untouched:")
        self.assertTrue(any("`Not changed:`" in e for e in self.check(no_unchanged)))

    def test_banned_language_is_reported_with_reason(self) -> None:
        cases = {
            "spec 3 removes the lock": "specification number",
            "introduced by C3a on the server": "package tag",
            "honors AR-03 and AC-14": "requirement or tracker ID",
            "Human materials: none required.": "human-materials bookkeeping",
            "verified at 7d601a6 with 125 passed": "commit hash",
            "full pytest is environment-limited here": "verification evidence",
            "deleted before merge as a follow-up": "merge sequencing",
            "on this Claude host": "author reference",
            "now correctly resolves": "editorial filler",
            "the exact-SHA CI run passed": "verification evidence",
        }
        for sentence, reason in cases.items():
            with self.subTest(sentence=sentence):
                errors = self.check(
                    VALID_MERGE_SUMMARY.replace(
                        "and the UI.", "and the UI. " + sentence
                    )
                )
                self.assertTrue(
                    any(reason in e for e in errors), f"{sentence!r} -> {errors}"
                )

    def test_code_meanings_are_not_flagged(self) -> None:
        allowed = (
            "`Example_Client.spec` and `spec_utils` feed `report_pipeline.py`; "
            "the audit log gains `write_entry`; execution graphs are version 2 "
            "documents; PEP 695 scopes and UTF-8 sources are handled."
        )
        errors = self.check(
            VALID_MERGE_SUMMARY.replace("and the UI.", "and the UI. " + allowed)
        )
        self.assertEqual(errors, [])

    def test_done_package_validates_merge_summary(self) -> None:
        package = self.root / "done" / "feature"
        package.mkdir(parents=True)
        (package / "spec.md").write_text(VALID_SPEC, encoding="utf-8")
        (package / "merge_summary.md").write_text(
            VALID_MERGE_SUMMARY.replace(
                "and the UI.", "and the UI. Human materials: none."
            ),
            encoding="utf-8",
        )
        errors = VALIDATOR.validate_package(package, self.empty)
        self.assertTrue(any("banned language" in e for e in errors))


class ValidateWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        (self.repo / "AGENTS.md").write_text("test authority\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def write(self, name: str, content: str) -> Path:
        path = self.root / name
        path.write_text(
            content.replace("Target repo: /tmp/repo", f"Target repo: {self.repo}"),
            encoding="utf-8",
        )
        return path

    def test_shared_role_set_uses_consolidated_design_and_retrospective(self) -> None:
        self.assertEqual(
            {
                "design-reviewer",
                "critique-planner",
                "critique-closer",
                "task-implementer",
                "task-reviewer",
                "implementation-audit",
                "spec-retro",
            },
            VALIDATOR.SHARED_ROLES,
        )

    def install_skills(self, names: tuple[str, ...]) -> Path:
        home = self.root / "home"
        shared = self.root / ".agent-workflow" / "skills"
        for name in names:
            (shared / name).mkdir(parents=True)
            (shared / name / "SKILL.md").write_text(
                f"---\nname: {name}\n---\n", encoding="utf-8"
            )
            for root, prefix in (
                (self.root / ".claude" / "skills", "../../"),
                (self.root / ".agents" / "skills", "../../"),
                (self.root / ".opencode" / "skills", "../../"),
            ):
                root.mkdir(parents=True, exist_ok=True)
                (root / name).symlink_to(f"{prefix}.agent-workflow/skills/{name}")
        (home / ".agents").mkdir(parents=True)
        (home / ".agents" / "skills").symlink_to(self.root / ".agents" / "skills")
        return home

    def discovery_errors(self, home: Path) -> list[str]:
        return VALIDATOR._validate_skill_discovery(self.root, home)

    def test_every_canonical_skill_installed_directly_passes(self) -> None:
        home = self.install_skills(VALIDATOR.SKILLS + ("review-document",))
        self.assertEqual([], self.discovery_errors(home))

    def test_non_stage_skill_missing_from_one_host_is_reported(self) -> None:
        home = self.install_skills(VALIDATOR.SKILLS + ("review-document",))
        missing = self.root / ".agents" / "skills" / "review-document"
        missing.unlink()
        self.assertIn(
            f"Shared skill is not a symlink: {missing}", self.discovery_errors(home)
        )

    def test_host_only_skill_copy_is_reported(self) -> None:
        home = self.install_skills(VALIDATOR.SKILLS)
        legacy = self.root / ".claude" / "skills" / "review-doc"
        legacy.mkdir()
        (legacy / "SKILL.md").write_text("---\nname: review-doc\n---\n", encoding="utf-8")
        self.assertIn(
            f"Claude skill has no canonical source: {legacy}",
            self.discovery_errors(home),
        )

    def test_skill_linked_through_user_install_is_reported(self) -> None:
        home = self.install_skills(VALIDATOR.SKILLS + ("repo-git-cleanup",))
        hop = home / ".claude" / "skills" / "repo-git-cleanup"
        hop.parent.mkdir(parents=True)
        hop.symlink_to(self.root / ".agent-workflow" / "skills" / "repo-git-cleanup")
        link = self.root / ".claude" / "skills" / "repo-git-cleanup"
        link.unlink()
        link.symlink_to(hop)
        errors = self.discovery_errors(home)
        self.assertIn(
            f"Claude skill does not link directly to canonical skill: {link} -> {hop}",
            errors,
        )
        self.assertIn(f"duplicate user-level skill install: {hop}", errors)

    def test_missing_shared_agents_skill_root_is_reported(self) -> None:
        home = self.install_skills(VALIDATOR.SKILLS)
        alias = home / ".agents" / "skills"
        alias.unlink()
        self.assertIn(
            f"shared skill root is missing or broken: {alias}",
            self.discovery_errors(home),
        )

    def install_user_layout(self) -> Path:
        home = self.root / "userhome"
        shared = self.root / "shared"
        for name in VALIDATOR.SKILLS:
            (shared / "skills" / name).mkdir(parents=True)
            (shared / "skills" / name / "SKILL.md").write_text(
                f"---\nname: {name}\n---\n", encoding="utf-8"
            )
            (home / ".claude" / "skills").mkdir(parents=True, exist_ok=True)
            (home / ".claude" / "skills" / name).symlink_to(shared / "skills" / name)
        (shared / "agents" / "claude").mkdir(parents=True)
        (home / ".agents").mkdir(parents=True, exist_ok=True)
        (home / ".agents" / "skills").symlink_to(shared / "skills")
        (home / ".claude" / "agents").symlink_to(shared / "agents" / "claude")
        (home / ".agent-workflow").symlink_to(shared)
        return home

    def test_user_layout_passes_and_allows_user_level_skills(self) -> None:
        home = self.install_user_layout()
        self.assertEqual([], VALIDATOR._validate_user_layout(home))

    def test_user_layout_reports_unlinked_skill_and_broken_agent_root(self) -> None:
        home = self.install_user_layout()
        skill = home / ".claude" / "skills" / "spec-retro"
        skill.unlink()
        (home / ".claude" / "agents").unlink()
        errors = VALIDATOR._validate_user_layout(home)
        self.assertIn(f"Claude user skill is missing or broken: {skill}", errors)
        self.assertIn(
            f"user-level root is missing or broken: {home / '.claude' / 'agents'}",
            errors,
        )

    def test_user_layout_without_shared_link_is_reported(self) -> None:
        home = self.install_user_layout()
        (home / ".agent-workflow").unlink()
        self.assertEqual(
            [
                "shared workflow link is missing or broken: "
                f"{home / '.agent-workflow'}"
            ],
            VALIDATOR._validate_user_layout(home),
        )

    def test_adapter_must_name_home_relative_role_path(self) -> None:
        role = "task-reviewer"
        adapter = self.root / ".claude" / "agents" / f"{role}.md"
        adapter.parent.mkdir(parents=True)
        expected = f"Claude adapter does not reference shared role: {adapter}"
        adapter.write_text(f"Read {self.root}/.agent-workflow/roles/{role}.md", encoding="utf-8")
        self.assertIn(expected, VALIDATOR.validate_installation(self.root))
        adapter.write_text(f"Read ~/.agent-workflow/roles/{role}.md", encoding="utf-8")
        self.assertNotIn(expected, VALIDATOR.validate_installation(self.root))

    def install_role_fixture(self, role_text: str) -> None:
        """Write every shared role, two shared references, and stale adapters."""
        workflow = self.root / ".agent-workflow"
        (workflow / "roles").mkdir(parents=True)
        (workflow / "references").mkdir(parents=True)
        (workflow / "references" / "shared.md").write_text(
            "# Shared\n\nShared preamble.\n\n## Keep\n\nKeep body.\n\n"
            "### Keep detail\n\nNested keep body.\n\n## Other\n\nOther body.\n",
            encoding="utf-8",
        )
        (workflow / "references" / "orchestrator.md").write_text(
            "# Orchestrator\n\nRole-facing text.\n\n## Relay\n\nOrchestrator-only text.\n",
            encoding="utf-8",
        )
        (self.root / ".claude" / "agents").mkdir(parents=True)
        self.write_model_tables(effort="high")
        for role in VALIDATOR.SHARED_ROLES:
            text = role_text if role == "task-reviewer" else f"# {role}\n\nBody.\n"
            (workflow / "roles" / f"{role}.md").write_text(text, encoding="utf-8")
            (self.root / ".claude" / "agents" / f"{role}.md").write_text(
                f"---\nname: {role}\nmodel: claude-opus-5-5\n---\n\n"
                f"Read `~/.agent-workflow/roles/{role}.md`.\n",
                encoding="utf-8",
            )

    def write_model_tables(self, effort: str = "high", tier: str = "T3") -> None:
        rows = "".join(
            f"| `{role}` | {tier if role == 'task-reviewer' else 'T2'} | {effort} |\n"
            for role in sorted(VALIDATOR.SHARED_ROLES)
        )
        (self.root / "AGENTS.md").write_text(
            "<!-- model-table:tiers -->\n"
            "| Tier | Claude Code alias | Claude Code model | `dsh` route |\n"
            "|---|---|---|---|\n"
            "| T1 | `haiku` | `claude-haiku-5-5` | `flash-route` |\n"
            "| T2 | `sonnet` | `claude-sonnet-5-5` | none |\n"
            "| T3 | `opus` | `claude-opus-5-5` | none |\n"
            "<!-- /model-table -->\n\n"
            "<!-- model-table:roles -->\n"
            "| Role adapter | Tier | Effort |\n|---|---|---|\n" + rows +
            "<!-- /model-table -->\n\n"
            "<!-- model-table:dispatch -->\n"
            "| Dispatch point | Primary | Fallback |\n|---|---|---|\n"
            "| Implementation | T2 dsh | T3 |\n"
            "| Audit | T3 | stop |\n"
            "<!-- /model-table -->\n\n"
            "<!-- model-table:efforts -->\n"
            "| Site | Effort |\n|---|---|\n"
            "| Ad-hoc `opus` Agent calls | medium |\n"
            "| Claude Code Opus session (`modelSettings`) | medium |\n"
            "<!-- /model-table -->\n\n"
            "<!-- model-table:defaults -->\n"
            "| Host setting | Tier |\n|---|---|\n"
            "| Claude Code session model | T2 |\n"
            "| `dsh` default model | T1 |\n"
            "<!-- /model-table -->\n",
            encoding="utf-8",
        )

    ROLE_WITH_INCLUDES = (
        "# Task reviewer\n\n"
        "<!-- adapter-includes: generated adapters inline these.\n"
        "references/shared.md#Keep\n"
        "references/orchestrator.md -#Relay\n"
        "-->\n\n"
        "Review the task.\n"
    )

    def test_adapter_body_inlines_only_declared_sections(self) -> None:
        self.install_role_fixture(self.ROLE_WITH_INCLUDES)
        body = VALIDATOR.build_adapter_body(self.root, "task-reviewer")
        self.assertIn("~/.agent-workflow/roles/task-reviewer.md", body)
        self.assertIn("Review the task.", body)
        self.assertNotIn("adapter-includes", body)
        self.assertIn("Keep body.", body)
        self.assertIn("Nested keep body.", body)
        self.assertNotIn("Shared preamble.", body)
        self.assertNotIn("Other body.", body)
        self.assertIn("Role-facing text.", body)
        self.assertNotIn("Orchestrator-only text.", body)

    def test_stale_adapters_are_reported_until_regenerated(self) -> None:
        self.install_role_fixture(self.ROLE_WITH_INCLUDES)
        claude = self.root / ".claude" / "agents" / "task-reviewer.md"
        errors = VALIDATOR.validate_installation(self.root)
        self.assertIn(
            f"stale generated Claude adapter (run --write-adapters): {claude}", errors
        )

        VALIDATOR.write_adapters(self.root, home=self.root / "home")

        errors = VALIDATOR.validate_installation(self.root)
        self.assertFalse([e for e in errors if "stale generated" in e], errors)
        body = VALIDATOR.build_adapter_body(self.root, "task-reviewer")
        self.assertTrue(
            claude.read_text(encoding="utf-8").startswith(
                "---\nname: task-reviewer\nmodel: claude-opus-5-5\neffort: high\n---\n"
            )
        )
        self.assertTrue(claude.read_text(encoding="utf-8").endswith(body))

    def test_adapter_model_and_effort_follow_the_agents_md_table(self) -> None:
        self.install_role_fixture(self.ROLE_WITH_INCLUDES)
        VALIDATOR.write_adapters(self.root, home=self.root / "home")
        adapter = self.root / ".claude" / "agents" / "task-implementer.md"
        text = adapter.read_text(encoding="utf-8")
        self.assertIn("model: claude-sonnet-5-5\neffort: high\n", text)
        stale = [e for e in VALIDATOR.validate_installation(self.root) if "stale" in e]
        self.assertEqual([], stale)

        self.write_model_tables(effort="medium")
        errors = VALIDATOR.validate_installation(self.root)
        self.assertIn(
            f"stale generated Claude adapter (run --write-adapters): {adapter}", errors
        )
        adapter.write_text(text.replace("model: claude-sonnet-5-5", "model: claude-opus-5-5"))
        VALIDATOR.write_adapters(self.root, home=self.root / "home")
        self.assertIn("model: claude-sonnet-5-5\neffort: medium\n", adapter.read_text())

    def test_invalid_model_table_is_reported(self) -> None:
        self.install_role_fixture(self.ROLE_WITH_INCLUDES)
        (self.root / "AGENTS.md").write_text(
            (self.root / "AGENTS.md").read_text().replace("| T2 | high |", "| T9 | high |")
        )
        errors = VALIDATOR.validate_installation(self.root)
        self.assertTrue([e for e in errors if "unknown tier T9" in e], errors)
        self.write_model_tables(effort="ultra")
        errors = VALIDATOR.validate_installation(self.root)
        self.assertTrue([e for e in errors if "invalid effort ultra" in e], errors)

    def test_machine_default_models_must_match_the_defaults_table(self) -> None:
        self.install_role_fixture(self.ROLE_WITH_INCLUDES)
        agents = self.root / "AGENTS.md"
        home = self.root / "home"
        (home / ".claude").mkdir(parents=True)
        (home / ".dsh").mkdir()
        claude = home / ".claude" / "settings.json"
        dsh = home / ".dsh" / "settings.yaml"
        dsh.write_text(
            "ui-theme:\n  preference: dark\n"
            "agent-default-model:\n  provider: p\n  model: flash-route\n"
            "llm-pi-ai:\n  model: other\n",
            encoding="utf-8",
        )
        claude.write_text('{"model": "sonnet"}', encoding="utf-8")
        self.assertEqual([], VALIDATOR.default_settings_errors(agents, home))
        claude.write_text('{"model": "claude-sonnet-5-5"}', encoding="utf-8")
        self.assertEqual([], VALIDATOR.default_settings_errors(agents, home))

        claude.write_text('{"model": "opus"}', encoding="utf-8")
        dsh.write_text(dsh.read_text().replace("model: flash-route", "model: glm-x"))
        errors = VALIDATOR.default_settings_errors(agents, home)
        self.assertEqual(2, len(errors), errors)
        self.assertIn("Claude Code session model is opus, expected sonnet (T2)", errors[0])
        self.assertIn("dsh default model is glm-x, expected flash-route (T1)", errors[1])

        installed = VALIDATOR.validate_installation(self.root, home=home)
        for error in errors:
            self.assertIn(error, installed)

        claude.unlink()
        dsh.unlink()
        self.assertEqual([], VALIDATOR.default_settings_errors(agents, home))

    def test_effort_table_values_and_session_settings_are_checked(self) -> None:
        self.install_role_fixture(self.ROLE_WITH_INCLUDES)
        agents = self.root / "AGENTS.md"
        home = self.root / "home"
        (home / ".claude").mkdir(parents=True)
        settings = home / ".claude" / "settings.json"
        settings.write_text(
            '{"modelSettings": {"claude-opus-5-5": {"effortLevel": "medium"}}}',
            encoding="utf-8",
        )
        self.assertEqual([], VALIDATOR.effort_errors(agents, home))

        settings.write_text(
            '{"modelSettings": {"claude-opus-5-5": {"effortLevel": "high"}}}',
            encoding="utf-8",
        )
        errors = VALIDATOR.effort_errors(agents, home)
        self.assertEqual(1, len(errors), errors)
        self.assertIn("claude-opus-5-5 session effort is high, expected medium", errors[0])

        agents.write_text(agents.read_text().replace("opus` Agent calls | medium", "opus` Agent calls | ultra"))
        self.assertIn(
            "efforts table site 'Ad-hoc `opus` Agent calls' has invalid effort ultra",
            VALIDATOR.effort_errors(agents, home),
        )

    def test_headless_model_command_requires_effort(self) -> None:
        skill = self.root / ".agent-workflow" / "skills" / "demo" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text(
            "```bash\nclaude -p --model <id> \\\n  --max-turns 5 \"task\"\n```\n",
            encoding="utf-8",
        )
        errors = VALIDATOR.headless_effort_errors(self.root)
        self.assertEqual(1, len(errors), errors)
        self.assertEqual(
            f"headless claude -p --model command has no --effort: {skill}:2", errors[0]
        )
        skill.write_text(
            "```bash\nclaude -p --model <id> \\\n  --effort high \"task\"\n```\n",
            encoding="utf-8",
        )
        self.assertEqual([], VALIDATOR.headless_effort_errors(self.root))

    def test_dispatch_table_rejects_weaker_and_unknown_fallbacks(self) -> None:
        self.install_role_fixture(self.ROLE_WITH_INCLUDES)
        agents = self.root / "AGENTS.md"
        valid = agents.read_text()
        self.assertEqual([], VALIDATOR.dispatch_errors(agents))
        agents.write_text(valid.replace("| T2 dsh | T3 |", "| T3 | T2 |"))
        self.assertEqual(
            ["dispatch table row 'Implementation' falls back to a weaker tier: T3 -> T2"],
            VALIDATOR.dispatch_errors(agents),
        )
        agents.write_text(valid.replace("| T2 dsh | T3 |", "| T2 dsh | T9 |"))
        self.assertEqual(
            ["dispatch table row 'Implementation' has invalid fallback 'T9'"],
            VALIDATOR.dispatch_errors(agents),
        )
        agents.write_text(valid.replace("| Audit | T3 | stop |", "| Audit | flash | stop |"))
        self.assertEqual(
            ["dispatch table row 'Audit' has invalid primary 'flash'"],
            VALIDATOR.dispatch_errors(agents),
        )
        agents.write_text(valid.replace("model-table:dispatch", "model-table:other"))
        self.assertEqual(
            ["AGENTS.md has no model-table:dispatch block"],
            VALIDATOR.dispatch_errors(agents),
        )

    def test_model_id_outside_the_table_is_reported(self) -> None:
        self.install_role_fixture(self.ROLE_WITH_INCLUDES)
        skill = self.root / ".agent-workflow" / "skills" / "demo" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("Run on claude-opus-5-5.\nOr deepseek-flash.\n", encoding="utf-8")
        errors = VALIDATOR.validate_installation(self.root)
        message = "model ID outside the AGENTS.md model tables; name the tier instead: "
        self.assertIn(f"{message}{skill}:1", errors)
        self.assertIn(f"{message}{skill}:2", errors)
        skill.write_text("Run at T3.\n", encoding="utf-8")
        self.assertFalse(
            [e for e in VALIDATOR.validate_installation(self.root) if message in e]
        )

    def test_missing_include_section_blocks_adapter_compilation(self) -> None:
        self.install_role_fixture(
            self.ROLE_WITH_INCLUDES.replace("shared.md#Keep", "shared.md#Absent")
        )
        errors = VALIDATOR.validate_installation(self.root)
        self.assertIn(
            "cannot compile adapter for task-reviewer: adapter include section not "
            "found exactly once: references/shared.md#Absent",
            errors,
        )

    def test_role_prose_pointing_into_orchestrator_authority_is_reported(self) -> None:
        self.install_role_fixture(
            self.ROLE_WITH_INCLUDES
            + "Follow `references/execution.md` for amendments.\n"
        )
        role = self.root / ".agent-workflow" / "roles" / "task-reviewer.md"
        expected = (
            "role contract points into orchestrator authority "
            f"references/execution.md: {role}"
        )
        self.assertIn(expected, VALIDATOR.validate_installation(self.root))
        role.write_text(
            self.ROLE_WITH_INCLUDES.replace(
                "-->", "references/execution.md#Intake\n-->"
            ),
            encoding="utf-8",
        )
        self.assertNotIn(expected, VALIDATOR.validate_installation(self.root))

    def test_router_over_byte_budget_is_reported(self) -> None:
        router = self.root / ".agent-workflow" / "WORKFLOW.md"
        router.parent.mkdir(parents=True)
        router.write_text("x" * VALIDATOR.ROUTER_BYTE_BUDGET, encoding="utf-8")
        message = "workflow router exceeds"
        self.assertFalse(
            [e for e in VALIDATOR.validate_installation(self.root) if message in e]
        )
        router.write_text("x" * (VALIDATOR.ROUTER_BYTE_BUDGET + 1), encoding="utf-8")
        self.assertTrue(
            [e for e in VALIDATOR.validate_installation(self.root) if message in e]
        )

    def test_consolidated_away_role_file_is_reported(self) -> None:
        stale = self.root / ".agent-workflow" / "roles" / "adversarial-tester.md"
        stale.parent.mkdir(parents=True)
        stale.write_text("stale", encoding="utf-8")
        errors = VALIDATOR.validate_installation(self.root)
        self.assertIn(
            f"superseded execution role still installed: {stale}",
            errors,
        )

    def test_superseded_standalone_prompt_is_reported(self) -> None:
        stale = self.root / "specs" / "branch-review-prompt.md"
        stale.parent.mkdir(parents=True)
        stale.write_text("stale", encoding="utf-8")
        errors = VALIDATOR.validate_installation(self.root)
        self.assertIn(
            f"superseded standalone prompt still installed: {stale}",
            errors,
        )

    def test_missing_shared_branch_review_reference_is_reported(self) -> None:
        expected = self.root / ".agent-workflow" / "references" / "branch-review.md"
        errors = VALIDATOR.validate_installation(self.root)
        self.assertIn(f"missing shared reference: {expected}", errors)

    def test_simple_planning_reference_required_by_installation(self) -> None:
        reference = self.root / ".agent-workflow/references/simple-planning.md"
        error = f"missing shared reference: {reference}"
        self.assertIn(error, VALIDATOR.validate_installation(self.root))
        reference.parent.mkdir(parents=True)
        reference.write_text("# Planning guidance\n", encoding="utf-8")
        self.assertNotIn(error, VALIDATOR.validate_installation(self.root))

    def test_retired_review_roles_are_rejected_in_each_host(self) -> None:
        for relative in (
            ".agent-workflow/roles/spec-sanity-reviewer.md",
            ".agent-workflow/roles/branch-reviewer.md",
            ".claude/agents/spec-sanity-reviewer.md",
            ".claude/agents/branch-reviewer.md",
        ):
            with self.subTest(path=relative):
                stale = self.root / relative
                stale.parent.mkdir(parents=True, exist_ok=True)
                stale.write_text("retired adapter", encoding="utf-8")
                self.assertIn(
                    f"superseded execution role still installed: {stale}",
                    VALIDATOR.validate_installation(self.root),
                )
                stale.unlink()

    def test_retrospective_must_retain_cold_review_playbook(self) -> None:
        role = self.root / ".agent-workflow/roles/spec-retro.md"
        role.parent.mkdir(parents=True)
        role.write_text("Reconcile audit conclusions only.", encoding="utf-8")
        error = f"retrospective role does not reference shared playbook: {role}"
        self.assertIn(error, VALIDATOR.validate_installation(self.root))
        role.write_text("Read references/branch-review.md first.", encoding="utf-8")
        self.assertNotIn(error, VALIDATOR.validate_installation(self.root))

    def test_skill_missing_stage_authority_route_is_reported(self) -> None:
        skill = self.root / ".agent-workflow" / "skills" / "critique-spec" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("---\nname: critique-spec\n---\n", encoding="utf-8")
        errors = VALIDATOR.validate_installation(self.root)
        self.assertTrue(
            any("does not route to references/critique.md" in error for error in errors)
        )

    def test_router_missing_stage_authority_is_reported(self) -> None:
        router = self.root / ".agent-workflow" / "WORKFLOW.md"
        router.parent.mkdir(parents=True)
        router.write_text("# Router\n", encoding="utf-8")
        errors = VALIDATOR.validate_installation(self.root)
        self.assertTrue(
            any(
                "workflow router does not reference references/execution.md" in error
                for error in errors
            )
        )


    def test_parallel_wave_overlap_fails(self) -> None:
        content = VALID_SPEC.replace(
            "## Verification",
            """### T02 — Independent change
- Objective: Change another behavior.
- Owns: `AC-02`.
- Depends on: none.
- Boundaries: `src/a.py`, `tests/test_b.py`.
- Risk: standard.
- Implementation: Add the behavior.
- Behavioral proof: Assert the exact result.
## Verification""",
        ).replace(
            "## Tasks",
            "## Tasks\n\n- [ ] `AC-02` — Another observable behavior.\n",
        )
        spec = self.write("spec.md", content)
        waves = self.write("waves.txt", "T01,T02\n")
        errors = VALIDATOR.validate_task_waves(spec, waves)
        self.assertTrue(any("share boundaries: src/a.py" in error for error in errors))

    def test_copied_authoritative_prose_fails(self) -> None:
        spec = self.write("spec.md", VALID_SPEC)
        artifact = self.write(
            "run.md",
            "- [ ] `AC-01` — The thing is observable through the real trigger and returns the exact result.\n",
        )
        self.assertTrue(VALIDATOR.validate_no_duplication(spec, artifact))

    def test_retrospective_accepts_only_compact_sections(self) -> None:
        retrospective = self.write(
            "retrospective.md",
            """# Retrospective

Retrospective contract: current
Status: READY

## Final status and exact-HEAD evidence

Exact HEAD passed.

## Documentation and material changes

One branch-caused guide correction.
""",
        )
        self.assertEqual([], VALIDATOR.validate_retrospective(retrospective))

    def test_retrospective_rejects_unsupported_sections(self) -> None:
        retrospective = self.write(
            "retrospective.md",
            """# Retrospective

Retrospective contract: current
Status: READY

## Final status and exact-HEAD evidence

Exact HEAD passed.

## Decomposition lessons

The tasks were well calibrated.
""",
        )
        errors = VALIDATOR.validate_retrospective(retrospective)
        self.assertTrue(any("unsupported sections" in error for error in errors))


class SpecificationStorageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.spec_root = self.root / "spec root with spaces"
        self.workspace = self.root / "Code"
        self.repo = self.workspace / "Alpha-parallel"
        self.repo.mkdir(parents=True)
        (self.repo / "AGENTS.md").write_text("code instructions\n")

    def package(self, stage: str, owner: str = "Alpha") -> Path:
        package = self.spec_root / owner / stage / "group" / "feature"
        package.mkdir(parents=True, exist_ok=True)
        (package / "spec.md").write_text(
            VALID_SPEC_V3.replace("Target repo: /tmp/repo", f"Target repo: {self.repo}")
        )
        return package

    def reports(self, package: Path, status: str | None = None) -> None:
        (package / "review_report.md").write_text(
            "Audit PASS with recorded evidence.\n"
        )
        (package / "merge_summary.md").write_text(VALID_MERGE_SUMMARY)
        if status:
            (package / "retrospective.md").write_text(
                "# Retrospective\n\nRetrospective contract: current\n"
                f"Status: {status}\n\n## Final status and exact-HEAD evidence\n\n"
                "Recorded terminal evidence at the reviewed HEAD.\n"
            )

    def check(self, package: Path) -> list[str]:
        return VALIDATOR.validate_package(package, self.spec_root)


    def attach(self, package: Path, manifest: str, *files: str) -> None:
        for name in files:
            target = package / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("attachment")
        spec = package / "spec.md"
        spec.write_text(
            spec.read_text() + "\n## Package attachments\n" + manifest + "\n"
        )


    def test_snapshot_includes_storage_ancestors_but_not_sibling_packages(self) -> None:
        package = self.package("Under_Development")
        instructions = [
            self.spec_root,
            package.parent.parent.parent,
            package.parent,
            package,
        ]
        for index, directory in enumerate(instructions):
            (directory / "AGENTS.md").write_text(f"storage instruction {index}\n")
        unrelated = self.spec_root / "Beta" / "AGENTS.md"
        unrelated.parent.mkdir()
        unrelated.write_text("unrelated owner instructions\n")
        snapshot = VALIDATOR.build_authority_snapshot(
            package / "spec.md", self.workspace, self.spec_root
        )
        for index in range(len(instructions)):
            self.assertIn(f"storage instruction {index}", snapshot)
        self.assertIn("code instructions", snapshot)
        self.assertNotIn("unrelated owner instructions", snapshot)
        (package / "AGENTS.md").write_text("changed package instruction\n")
        self.assertNotEqual(
            snapshot,
            VALIDATOR.build_authority_snapshot(
                package / "spec.md", self.workspace, self.spec_root
            ),
        )

    def test_storage_authority_with_spaces_is_read_and_hash_stamped(self) -> None:
        package = self.package("Under_Development")
        authority = self.spec_root / "Alpha" / "Reference" / "check commands.md"
        authority.parent.mkdir()
        authority.write_text("storage verification command\n")
        spec = package / "spec.md"
        spec.write_text(
            spec.read_text().replace(
                "| `AGENTS.md` | `pytest` |", f"| `{authority}` | `pytest` |"
            )
        )
        snapshot = VALIDATOR.build_authority_snapshot(
            spec, self.workspace, self.spec_root
        )
        self.assertIn("storage verification command", snapshot)
        self.assertIn(VALIDATOR._file_digest(authority), snapshot)
        outside = self.root / "unrelated.md"
        outside.write_text("not an allowed verification authority")
        spec.write_text(spec.read_text().replace(str(authority), str(outside)))
        with self.assertRaisesRegex(ValueError, "outside allowed roots"):
            VALIDATOR.build_authority_snapshot(spec, self.workspace, self.spec_root)

    def test_cli_honors_separate_spec_root_before_generating_task(self) -> None:
        package = self.package("Queue")
        command = [
            sys.executable,
            str(MODULE_PATH),
            "--skip-installation",
            "--spec-root",
            str(self.spec_root),
            "--workspace",
            str(self.workspace),
            "--package",
            str(package),
            "--task",
            "T01",
        ]
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("# Task excerpt", result.stdout)
        spec = package / "spec.md"
        spec.write_text(
            spec.read_text().replace("Closure: approved", "Closure: pending")
        )
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(1, result.returncode)
        self.assertIn("queue package requires Closure: approved", result.stdout)
        self.assertNotIn("# Task excerpt", result.stdout)

    BRANCH_LINE = "Branch: spec/example\n"

    def set_branch_header(self, package: Path, header: str) -> None:
        """Replace the valid fixture's Branch line with exact header text."""
        spec = package / "spec.md"
        head, separator, body = spec.read_text().partition("\n## ")
        head = re.sub(
            r"(?im)^\s*\*{0,2}(?:proposed )?branch\*{0,2}\s*:.*\n", "", head
        )
        head = head.replace("Target repo:", header + "Target repo:", 1)
        spec.write_text(head + separator + body)

    def branch_errors(self, package: Path) -> list[str]:
        return [
            error
            for error in self.check(package)
            if "Branch:" in error or "Proposed branch" in error
        ]

    def stage_package(self, stage: str) -> Path:
        package = self.package(stage)
        if stage == "Awaiting_Retrospective":
            self.reports(package)
        return package


    def cli(self, package: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(MODULE_PATH),
                "--skip-installation",
                "--spec-root",
                str(self.spec_root),
                "--workspace",
                str(self.workspace),
                "--package",
                str(package),
                *arguments,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_cli_entry_points_reject_missing_branch_header(self) -> None:
        package = self.package("Queue")
        self.assertEqual(0, self.cli(package).returncode)
        self.set_branch_header(package, "")
        result = self.cli(package)
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertIn("ERROR: queue package requires one Branch: header", result.stdout)
        result = self.cli(package, "--task", "T01")
        self.assertEqual(1, result.returncode)
        self.assertNotIn("# Task excerpt", result.stdout)
        self.assertEqual(1, self.cli(package, "--critique-context", "closer").returncode)
        design = self.cli(package, "--critique-context", "design")
        self.assertEqual(0, design.returncode, design.stdout + design.stderr)
        self.assertTrue(design.stdout.strip())

    def test_catalog_options_are_refused_as_unknown_arguments(self) -> None:
        for option in (["--catalog-json"], ["--catalog-version", "2"]):
            with self.subTest(option=option[0]):
                result = subprocess.run(
                    [sys.executable, str(MODULE_PATH), *option],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(2, result.returncode)
                self.assertEqual("", result.stdout)
                self.assertIn(f"unrecognized arguments: {option[0]}", result.stderr)


class TaskExcerptTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.empty = self.root / "empty"
        self.empty.mkdir()
        self.spec = self.root / "spec.md"
        self.spec.write_text(EXCERPT_SPEC, encoding="utf-8")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def excerpt(self, task_id: str = "T01") -> str:
        return VALIDATOR.build_task_excerpt(self.spec, task_id)

    def test_excerpt_carries_metadata_header(self) -> None:
        excerpt = self.excerpt()
        for line in (
            "Status: approved",
            "Branch: spec/example",
            "Target repo: /tmp/repo",
            "Baseline: abc123",
            "Sanity Recommendation: IMPLEMENT",
            "Sanity Baseline: abc123",
            "Human Sanity Decision: AFFIRMED",
        ):
            self.assertIn(line, excerpt)

    def test_excerpt_does_not_expose_source_spec_path(self) -> None:
        excerpt = self.excerpt()
        self.assertNotIn("Source:", excerpt)
        self.assertNotIn(str(self.spec), excerpt)

    def test_task_cli_validates_package_before_generating_excerpt(self) -> None:
        package = self.root / "specs" / "under_development" / "feature"
        package.mkdir(parents=True)
        (package / "spec.md").write_text(EXCERPT_SPEC, encoding="utf-8")
        result = subprocess.run(
            [
                sys.executable,
                str(MODULE_PATH),
                "--skip-installation",
                "--spec-root",
                str(self.empty),
                "--package",
                str(package),
                "--task",
                "T01",
            ],
            capture_output=True,
            check=False,
            text=True,
            env=without_spec_root(),
        )
        self.assertEqual(1, result.returncode)
        self.assertIn("missing required section: ## Closure preflight", result.stdout)
        self.assertNotIn("# Task excerpt", result.stdout)

    def test_excerpt_contains_only_the_named_task_block(self) -> None:
        excerpt = self.excerpt()
        self.assertIn("### T01 — Do the thing", excerpt)
        self.assertIn("- Behavioral proof: Assert the exact result.", excerpt)
        self.assertNotIn("### T02", excerpt)
        self.assertNotIn("Do the unrelated thing", excerpt)

    def test_excerpt_contains_only_owned_criteria(self) -> None:
        excerpt = self.excerpt()
        self.assertIn("The thing is observable through the real trigger", excerpt)
        self.assertNotIn("`AC-02`", excerpt)

    def test_excerpt_resolves_referenced_ids_from_task_and_criteria(self) -> None:
        excerpt = self.excerpt()
        self.assertIn("`D-01` — Use the existing owner.", excerpt)
        self.assertIn("`F-01` — Current fact at `src/a.py:1`.", excerpt)
        self.assertIn("`AR-01` — Do not do another thing.", excerpt)

    def test_excerpt_omits_unreferenced_ids(self) -> None:
        excerpt = self.excerpt()
        self.assertNotIn("`D-02`", excerpt)
        self.assertNotIn("`F-02`", excerpt)
        self.assertNotIn("`R-02`", excerpt)

    def test_excerpt_selects_owned_boundary_rows_with_header(self) -> None:
        excerpt = self.excerpt()
        self.assertIn("| Path | Action | Owning task |", excerpt)
        self.assertIn("| `src/a.py` | modify | `T01` |", excerpt)
        self.assertNotIn("| `src/b.py` | modify | `T02` |", excerpt)

    def test_excerpt_includes_verification_section(self) -> None:
        self.assertIn("- Focused checks: test A.", self.excerpt())

    def test_excerpt_includes_verification_only_authority_definitions(self) -> None:
        self.spec.write_text(
            EXCERPT_SPEC.replace(
                "| Full suite | Repository instructions |",
                "| Full suite | `F-02` |",
            ),
            encoding="utf-8",
        )
        self.assertIn("`F-02` — Unrelated fact at `src/b.py:1`.", self.excerpt())

    def test_excerpt_expands_ranged_stable_id_references(self) -> None:
        content = EXCERPT_SPEC.replace(
            "- `R-02` — Do the unrelated thing.",
            "- `R-02` — Do the middle thing.\n- `R-03` — Do the last thing.",
        ).replace(
            "honoring `AR-01`.",
            "honoring `R-01`–`R-03` and `AR-01`.",
        )
        self.spec.write_text(content, encoding="utf-8")
        excerpt = self.excerpt()
        self.assertIn("`R-01` — Do the thing.", excerpt)
        self.assertIn("`R-02` — Do the middle thing.", excerpt)
        self.assertIn("`R-03` — Do the last thing.", excerpt)

    def _sections(self, excerpt: str) -> tuple[str, str]:
        owned = excerpt.split("## Owned acceptance criteria", 1)[1]
        owned, referenced = owned.split("## Referenced requirements, facts, and decisions", 1)
        return owned, referenced.split("## File boundaries", 1)[0]

    def test_excerpt_keeps_criterion_wrapped_onto_a_line_starting_with_an_id(self) -> None:
        self.spec.write_text(
            EXCERPT_SPEC.replace(
                "- [ ] `AC-01` — The thing is observable through the real trigger, honoring `AR-01`.",
                "- [ ] `AC-01` — The thing is observable through the real trigger, honoring `AR-01` and\n"
                "  `D-01`: the second wrapped line carries the exact result.",
            ),
            encoding="utf-8",
        )
        owned, referenced = self._sections(self.excerpt())
        self.assertIn("  `D-01`: the second wrapped line carries the exact result.", owned)
        self.assertIn("`D-01` — Use the existing owner.", referenced)
        self.assertNotIn("second wrapped line", referenced)

    def test_excerpt_keeps_table_inside_a_referenced_definition(self) -> None:
        self.spec.write_text(
            EXCERPT_SPEC.replace(
                "- `D-01` — Use the existing owner.",
                "- `D-01` — Use the existing owner listed here.\n\n"
                "  | Path | Owner |\n  | --- | --- |\n  | `src/a.py` | existing owner |\n\n"
                "  Rows outside the table do not apply.",
            ),
            encoding="utf-8",
        )
        _owned, referenced = self._sections(self.excerpt())
        for line in (
            "  | Path | Owner |",
            "  | `src/a.py` | existing owner |",
            "  Rows outside the table do not apply.",
        ):
            self.assertIn(line, referenced)
        self.assertNotIn("Unrelated decision", referenced)

    def test_excerpt_rejects_undefined_verification_authority_id(self) -> None:
        self.spec.write_text(
            EXCERPT_SPEC.replace(
                "| Full suite | Repository instructions |",
                "| Full suite | `F-99` |",
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "F-99"):
            self.excerpt()

    def test_excerpt_supports_alternate_boundary_table_orientation(self) -> None:
        content = EXCERPT_SPEC.replace(
            "| Path | Action | Owning task |\n| --- | --- | --- |\n"
            "| `src/a.py` | modify | `T01` |\n| `src/b.py` | modify | `T02` |",
            "| Task | Files |\n| --- | --- |\n"
            "| T01 | `src/a.py`; `tests/test_a.py` |\n| T02 | `src/b.py` |",
        )
        self.spec.write_text(content, encoding="utf-8")
        excerpt = self.excerpt()
        self.assertIn("| Task | Files |", excerpt)
        self.assertIn("| T01 | `src/a.py`; `tests/test_a.py` |", excerpt)
        self.assertNotIn("| T02 | `src/b.py` |", excerpt)

    def test_unknown_task_raises(self) -> None:
        with self.assertRaises(ValueError):
            self.excerpt("T99")


class CritiqueGeneratedViewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.empty = self.root / "empty"
        self.empty.mkdir()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        (self.repo / "AGENTS.md").write_text("test authority\n", encoding="utf-8")
        self.spec = self.root / "spec.md"
        self.spec.write_text(
            VALID_SPEC_V3.replace(
                "Target repo: /tmp/repo", f"Target repo: {self.repo}"
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_manifest_derives_traceability_and_preflight(self) -> None:
        manifest = VALIDATOR.build_closure_manifest(self.spec)
        self.assertIn("`AC-01` | `R-01` | `D-01` | `T01`", manifest)
        self.assertIn(
            "`src/a.py` — Write: existing behavior owner for `AC-01`", manifest
        )
        self.assertIn("| `T01` | `AC-01` |", manifest)
        self.assertIn("SELF-CONTAINED", manifest)
        self.assertIn("## Verification contract", manifest)
        self.assertIn("## Closure preflight", manifest)

    def test_role_contexts_progressively_disclose_only_needed_sections(self) -> None:
        sanity = VALIDATOR.build_critique_context(self.spec, "sanity")
        design = VALIDATOR.build_critique_context(self.spec, "design")
        planner = VALIDATOR.build_critique_context(self.spec, "planner")
        closer = VALIDATOR.build_critique_context(self.spec, "closer")
        self.assertIn("## Verification", sanity)
        self.assertNotIn("## Tasks", sanity)
        self.assertNotIn("## Verification", design)
        self.assertNotIn("## Tasks", design)
        self.assertIn("## Tasks", planner)
        self.assertIn("## Closure preflight", planner)
        self.assertIn("# Generated closure manifest", planner)
        self.assertIn("# Generated closure manifest", closer)
        self.assertEqual(1, closer.count("## Tasks"))

    def test_resumed_contexts_preserve_decision_interactions_and_closure_history(
        self,
    ) -> None:
        composition = (
            "\nShared resource: file A; writer transfers ownership while an unchanged "
            "reader is admitted. D-01 requires the same admission gate for both.\n"
            "Proof: admit the reader first, request transfer, and assert transfer "
            "waits until the reader releases the gate.\n"
        )
        history = (
            "## Closure review\n\n### Attempts\n"
            "| Package attempt | Method | Baseline | Result | Finding IDs |\n"
            "| --- | --- | --- | --- | --- |\n"
            "| 2 | original | abc123 | FAIL | CL-01 |\n\n"
            "### Findings\n"
            "CL-01: reader precedes transfer; D-01; repair open; proof UNKNOWN.\n\n"
            "### Method changes\n"
            "No authorized intervention; two failures require a pause.\n"
        )
        self.spec.write_text(
            self.spec.read_text(encoding="utf-8")
            .split("## Closure review")[0]
            .replace("Closure ledger: 1\n", "")
            .replace("Closure: approved", "Closure: pending")
            .replace("## File boundaries", composition + "\n## File boundaries")
            + "\n"
            + history,
            encoding="utf-8",
        )
        for role in ("sanity", "design", "planner", "closer"):
            with self.subTest(role=role):
                result = subprocess.run(
                    [
                        sys.executable,
                        str(MODULE_PATH),
                        "--skip-installation",
                        "--spec-root",
                        str(self.empty),
                        "--package",
                        str(self.spec),
                        "--critique-context",
                        role,
                    ],
                    check=False,
                    capture_output=True,
                    text=True,
                    env=without_spec_root(),
                )
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                self.assertIn(composition.strip(), result.stdout)
                self.assertIn(history.strip(), result.stdout)
                self.assertEqual(1, result.stdout.count("## Closure review"))

    def test_generated_output_cli_validates_then_prints_manifest(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(MODULE_PATH),
                "--skip-installation",
                "--spec-root",
                str(self.empty),
                "--package",
                str(self.spec),
                "--closure-manifest",
            ],
            check=False,
            capture_output=True,
            text=True,
            env=without_spec_root(),
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(result.stdout.startswith("# Generated closure manifest"))
        self.assertNotIn("workflow validation passed", result.stdout)

    def test_early_context_and_snapshot_cli_allow_open_preflight(self) -> None:
        self.spec.write_text(
            self.spec.read_text(encoding="utf-8").replace("RECONCILED", "OPEN"),
            encoding="utf-8",
        )
        for option in ("--critique-context", "--authority-snapshot"):
            command = [
                sys.executable,
                str(MODULE_PATH),
                "--skip-installation",
                "--spec-root",
                str(self.empty),
                "--package",
                str(self.spec),
                option,
            ]
            if option == "--critique-context":
                command.append("sanity")
            result = subprocess.run(
                command,
                check=False,
                capture_output=True,
                text=True,
                env=without_spec_root(),
            )
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_authority_snapshot_is_hash_stamped_and_excludes_uncited_ci(self) -> None:
        workspace = self.root / "workspace"
        repo = workspace / "repo"
        workflow = repo / ".github" / "workflows" / "ci.yml"
        unrelated = repo / ".github" / "workflows" / "release.yml"
        workflow.parent.mkdir(parents=True)
        (workspace / "AGENTS.md").write_text(
            "workspace instructions\n", encoding="utf-8"
        )
        (repo / "AGENTS.md").write_text("repo instructions\n", encoding="utf-8")
        workflow.write_text(
            "name: CI\njobs: {test: {}}\ntrailing: omitted\n", encoding="utf-8"
        )
        unrelated.write_text("jobs: {release: {}}\n", encoding="utf-8")
        content = VALID_SPEC_V3.replace(
            "Target repo: /tmp/repo", f"Target repo: {repo}"
        )
        content = content.replace(
            "| Full suite | `AGENTS.md` |",
            "| Full suite | `.github/workflows/ci.yml:2-2` |",
        )
        self.spec.write_text(content, encoding="utf-8")
        snapshot = VALIDATOR.build_authority_snapshot(self.spec, workspace, self.empty)
        self.assertIn("workspace instructions", snapshot)
        self.assertIn("repo instructions", snapshot)
        self.assertIn("jobs: {test: {}}", snapshot)
        self.assertNotIn("name: CI", snapshot)
        self.assertNotIn("trailing: omitted", snapshot)
        self.assertIn(VALIDATOR._file_digest(workflow), snapshot)
        self.assertNotIn("release.yml", snapshot)
        self.assertNotIn("jobs: {release: {}}", snapshot)

    def test_authority_snapshot_ignores_backticked_shell_commands(self) -> None:
        workspace = self.root / "workspace"
        repo = workspace / "repo"
        source = repo / "src" / "package" / "module.py"
        source.parent.mkdir(parents=True)
        (workspace / "AGENTS.md").write_text(
            "workspace instructions\n", encoding="utf-8"
        )
        (repo / "AGENTS.md").write_text("repo instructions\n", encoding="utf-8")
        source.write_text("value = 1\n", encoding="utf-8")
        content = VALID_SPEC_V3.replace(
            "Target repo: /tmp/repo", f"Target repo: {repo}"
        )
        content = content.replace(
            "- `F-01` — Current fact at `src/a.py:1`.",
            "- `F-01` — Current fact at `src/package/module.py:1`.",
        )
        content = content.replace(
            "| Full suite | `AGENTS.md` | `pytest` |",
            "| Full suite | `AGENTS.md` | "
            "`commits=$(git rev-list baseline..HEAD); git diff --name-only "
            "baseline...HEAD -- tests/package/test_module.py` |",
        )
        self.spec.write_text(content, encoding="utf-8")

        snapshot = VALIDATOR.build_authority_snapshot(self.spec, workspace, self.empty)

        self.assertIn("workspace instructions", snapshot)
        self.assertNotIn("commits=$(git rev-list", snapshot)

    def test_authority_snapshot_resolves_workspace_relative_authority(self) -> None:
        workspace = self.root / "workspace"
        repo = workspace / "repo"
        authority = workspace / ".agent-workflow" / "scripts" / "tool.py"
        repo.mkdir(parents=True)
        authority.parent.mkdir(parents=True)
        authority.write_text("shared workflow authority\n", encoding="utf-8")
        content = VALID_SPEC_V3.replace(
            "Target repo: /tmp/repo", f"Target repo: {repo}"
        )
        content = content.replace(
            "| Full suite | `AGENTS.md` |",
            "| Full suite | `.agent-workflow/scripts/tool.py:1-1` |",
        )
        self.spec.write_text(content, encoding="utf-8")

        snapshot = VALIDATOR.build_authority_snapshot(self.spec, workspace, self.empty)

        self.assertIn("shared workflow authority", snapshot)
        self.assertIn(str(authority), snapshot)

    def test_authority_snapshot_rejects_out_of_file_line_range(self) -> None:
        workspace = self.root / "workspace"
        repo = workspace / "repo"
        authority = repo / "ci.yml"
        authority.parent.mkdir(parents=True)
        authority.write_text("one line\n", encoding="utf-8")
        content = VALID_SPEC_V3.replace(
            "Target repo: /tmp/repo", f"Target repo: {repo}"
        )
        content = content.replace(
            "| Full suite | `AGENTS.md` |", "| Full suite | `ci.yml:2-3` |"
        )
        self.spec.write_text(content, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "outside file"):
            VALIDATOR.build_authority_snapshot(self.spec, workspace, self.empty)

    def test_early_authority_snapshot_rejects_missing_cited_file(self) -> None:
        self.spec.write_text(
            self.spec.read_text(encoding="utf-8").replace(
                "`AGENTS.md`", "`ci/missing.yml`"
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "does not exist"):
            VALIDATOR.build_authority_snapshot(self.spec, self.root, self.empty)

    def test_authority_snapshot_is_bound_to_recorded_baseline(self) -> None:
        first = VALIDATOR.build_authority_snapshot(self.spec, self.root, self.empty)
        self.spec.write_text(
            self.spec.read_text(encoding="utf-8")
            .replace("Baseline: abc123", "Baseline: def456")
            .replace("Sanity Baseline: abc123", "Sanity Baseline: def456"),
            encoding="utf-8",
        )
        second = VALIDATOR.build_authority_snapshot(self.spec, self.root, self.empty)
        self.assertNotEqual(first, second)
        self.assertIn("Baseline: `abc123`", first)
        self.assertIn("Baseline: `def456`", second)


class NyxLinkedValidatorTests(unittest.TestCase):
    """The validator takes the specification rules from Nyx when a mode needs them."""

    LOKI = MODULE_PATH.parents[1]
    SIBLING_NYX = MODULE_PATH.resolve().parents[2] / "Nyx"
    SPEC_MODES = {
        "package": ["--package", "{package}"],
        "artifact": ["--package", "{package}", "--artifact", "{artifact}"],
        "waves": ["--package", "{package}", "--waves", "{waves}"],
        "task": ["--package", "{package}", "--task", "T01"],
        "critique sanity": ["--package", "{package}", "--critique-context", "sanity"],
        "critique design": ["--package", "{package}", "--critique-context", "design"],
        "critique planner": ["--package", "{package}", "--critique-context", "planner"],
        "critique closer": ["--package", "{package}", "--critique-context", "closer"],
        "closure manifest": ["--package", "{package}", "--closure-manifest"],
        "authority snapshot": ["--package", "{package}", "--authority-snapshot"],
    }

    @classmethod
    def setUpClass(cls) -> None:
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.empty = cls.root / "empty"
        cls.empty.mkdir()
        cls.stub = cls.root / "stub"
        (cls.stub / "nyx").mkdir(parents=True)
        (cls.stub / "nyx" / "spec_validation.py").write_text("PRESENT = True\n")
        repo = cls.root / "repo"
        repo.mkdir()
        (repo / "AGENTS.md").write_text("code instructions\n")
        cls.spec_root = cls.root / "specs"
        cls.package = cls.spec_root / "Alpha" / "Queue" / "feature"
        cls.package.mkdir(parents=True)
        (cls.package / "spec.md").write_text(
            VALID_SPEC_V3.replace("Target repo: /tmp/repo", f"Target repo: {repo}")
        )
        cls.artifact = cls.root / "artifact.md"
        cls.artifact.write_text("Nothing copied.\n")
        cls.waves = cls.root / "waves.md"
        cls.waves.write_text("# Waves\n")
        cls.build_installation()

    @classmethod
    def build_installation(cls) -> None:
        """A workspace and a user home that pass the installation checks.

        The workflow's own roles, references and skills are linked in, so the
        fixture stays valid while the repository is.
        """
        cls.workspace = cls.root / "workspace"
        cls.home = cls.root / "home"
        cls.user_home = cls.root / "user-home"
        cls.user_workspace = cls.root / "user-workspace"
        skills = sorted(p.name for p in (cls.LOKI / "skills").iterdir() if p.is_dir())
        shared = cls.root / "shared"
        shared.mkdir()
        for entry in ("WORKFLOW.md", "roles", "references", "skills", "scripts"):
            if (cls.LOKI / entry).exists():
                (shared / entry).symlink_to(cls.LOKI / entry)
        (shared / "agents" / "claude").mkdir(parents=True)
        for base in (cls.workspace, cls.user_workspace):
            base.mkdir()
            ValidateWorkflowTests.write_model_tables(
                type("Fixture", (), {"root": base})(), effort="high"
            )
        (cls.workspace / ".agent-workflow").symlink_to(cls.LOKI)
        (cls.workspace / ".claude" / "agents").mkdir(parents=True)
        for host in (".claude", ".agents", ".opencode"):
            (cls.workspace / host / "skills").mkdir(parents=True, exist_ok=True)
            for name in skills:
                (cls.workspace / host / "skills" / name).symlink_to(
                    f"../../.agent-workflow/skills/{name}"
                )
        (cls.home / ".agents").mkdir(parents=True)
        (cls.home / ".agents" / "skills").symlink_to(cls.workspace / ".agents" / "skills")
        (cls.user_home / ".agents").mkdir(parents=True)
        (cls.user_home / ".agents" / "skills").symlink_to(shared / "skills")
        (cls.user_home / ".agent-workflow").symlink_to(shared)
        (cls.user_home / ".claude" / "skills").mkdir(parents=True)
        (cls.user_home / ".claude" / "agents").symlink_to(shared / "agents" / "claude")
        for name in skills:
            (cls.user_home / ".claude" / "skills" / name).symlink_to(
                shared / "skills" / name
            )
        for adapters in (cls.workspace / ".claude" / "agents", shared / "agents" / "claude"):
            for role in VALIDATOR.SHARED_ROLES:
                (adapters / f"{role}.md").write_text(
                    f"---\nname: {role}\nmodel: claude-opus-5-5\n---\n\n"
                    f"Read `~/.agent-workflow/roles/{role}.md`.\n"
                )
        VALIDATOR.write_adapters(cls.workspace, home=cls.home)
        VALIDATOR.write_adapters(
            cls.user_workspace, home=cls.user_home, user_install=True
        )

    def run_validator(
        self,
        arguments: list[str],
        nyx: Path | None,
        home: Path | None = None,
        **environment: str,
    ) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "HOME": str(home or self.home), **environment}
        if nyx is not None:
            env["NYX_CHECKOUT"] = str(nyx)
        return subprocess.run(
            [sys.executable, str(MODULE_PATH), *arguments],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )

    def assert_one_nyx_line(
        self, result: subprocess.CompletedProcess[str]
    ) -> list[str]:
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stderr)
        self.assertNotIn("Traceback", result.stdout)
        nyx = [line for line in result.stdout.splitlines() if "NYX_CHECKOUT" in line]
        self.assertEqual(1, len(nyx), result.stdout)
        self.assertTrue(nyx[0].startswith("ERROR: "), nyx[0])
        self.assertIn(str(self.SIBLING_NYX), nyx[0])
        self.assertEqual(nyx[0], result.stdout.splitlines()[-1])
        return result.stdout.splitlines()

    def test_installation_modes_need_no_nyx_checkout(self) -> None:
        for name, arguments, home in (
            ("workspace", ["--workspace", str(self.workspace)], self.home),
            (
                "user install",
                ["--user-install", "--workspace", str(self.user_workspace)],
                self.user_home,
            ),
            (
                "write adapters",
                ["--write-adapters", "--workspace", str(self.workspace)],
                self.home,
            ),
        ):
            with self.subTest(name):
                result = self.run_validator(arguments, self.empty, home)
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                self.assertNotIn("NYX_CHECKOUT", result.stdout + result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_installation_modes_need_no_specification_root(self) -> None:
        for name, arguments in (
            ("workspace", ["--workspace", str(self.workspace)]),
            (
                "write adapters",
                ["--write-adapters", "--workspace", str(self.workspace)],
            ),
        ):
            with self.subTest(name):
                result = subprocess.run(
                    [sys.executable, str(MODULE_PATH), *arguments],
                    capture_output=True,
                    text=True,
                    check=False,
                    env=without_spec_root(HOME=str(self.home)),
                )
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                self.assertNotIn("SPEC_ROOT", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_each_spec_reading_mode_reports_a_missing_checkout_on_one_line(self) -> None:
        values = {
            "package": str(self.package),
            "artifact": str(self.artifact),
            "waves": str(self.waves),
        }
        for name, template in self.SPEC_MODES.items():
            with self.subTest(name):
                arguments = [part.format(**values) for part in template]
                result = self.run_validator(
                    ["--skip-installation", "--spec-root", str(self.spec_root), *arguments],
                    self.empty,
                )
                lines = self.assert_one_nyx_line(result)
                self.assertEqual(1, len(lines), lines)

    def test_installation_errors_print_before_the_one_checkout_line(self) -> None:
        bare = self.root / "bare-workspace"
        bare.mkdir(exist_ok=True)
        result = self.run_validator(
            ["--workspace", str(bare), "--spec-root", str(self.spec_root),
             "--package", str(self.package)],
            self.empty,
        )
        lines = self.assert_one_nyx_line(result)
        self.assertGreater(len(lines), 1)
        self.assertTrue(all(line.startswith("ERROR: ") for line in lines), lines)
        self.assertIn(
            f"ERROR: model table source is missing: {bare / 'AGENTS.md'}", lines[:-1]
        )

    def test_checkout_without_the_package_validator_reports_one_line(self) -> None:
        result = self.run_validator(
            ["--skip-installation", "--spec-root", str(self.spec_root),
             "--package", str(self.package)],
            self.stub,
        )
        lines = self.assert_one_nyx_line(result)
        self.assertEqual(1, len(lines), lines)

    def test_overlap_report_writes_the_checkout_line_to_stderr(self) -> None:
        result = self.run_validator(
            ["--overlap-report", "--spec-root", str(self.spec_root)], self.empty
        )
        self.assertEqual(1, result.returncode)
        self.assertEqual("", result.stdout)
        lines = result.stderr.splitlines()
        self.assertEqual(1, len(lines), result.stderr)
        self.assertTrue(lines[0].startswith("ERROR: "))
        self.assertIn("NYX_CHECKOUT", lines[0])
        self.assertIn(str(self.SIBLING_NYX), lines[0])
        self.assertNotIn("Traceback", result.stderr)

    def test_moved_rules_are_not_defined_in_the_validator(self) -> None:
        moved = (
            "ID_PATTERN STABLE_ID_RANGE TASK_HEADING REFERENCE_TOKEN DEFINITION_LINE "
            "TABLE_SEPARATOR TASK_DEPENDS TASK_OWNS TASK_BOUNDARIES Task "
            "LIFECYCLE_DIRECTORIES PERMANENT_FILES ATTACHMENTS_DIR ATTACHMENTS_HEADING "
            "ATTACHMENT_ENTRY SANITY_RECOMMENDATIONS HUMAN_SANITY_DECISIONS "
            "VERIFICATION_MATRIX_HEADER SUPPORTED_CRITIQUE_CONTRACTS CLOSURE_TRACE_HEADER "
            "CLOSURE_RECONCILIATION_HEADER CLOSURE_PREFLIGHT_HEADER CLOSURE_INVARIANT_CLASSES "
            "BRANCH_GATED_LIFECYCLES BRANCH_FORBIDDEN_CHARACTERS BRANCH_NOT_APPLICABLE "
            "parse_tasks package_lifecycle validate_spec validate_package_attachments "
            "collect_definitions"
        ).split() + [
            "_parse_csv_ids", "_parse_boundaries", "_metadata_values", "_metadata_value",
            "_branch_value_is_valid", "_validate_branch_header", "_validate_sanity_contract",
            "_find_cycle", "_validate_closure_ledger", "_validate_spec_lines",
            "_strip_blanks", "_section_body", "_task_block", "_referenced_ids",
            "_transitive_referenced_ids", "_table_rows", "_explicit_authority_path",
            "_source_path_tokens", "_source_path_citations", "_validate_verification_authorities",
            "_boundary_paths", "_validate_closure_matrix", "_validate_task_excerpt_closure",
            "_validate_critique_contract_two", "_validate_closure_preflight",
            "_criterion_contract_refs", "_validate_generated_traceability",
            "_validate_critique_contract_three", "_within", "_boundary_rows",
        ]
        self.assertEqual([], [name for name in moved if hasattr(VALIDATOR, name)])

    def private_root(self) -> Path:
        root = self.root / f"private-{self.id().rsplit('.', 1)[1]}"
        repo = root / "repo"
        repo.mkdir(parents=True)
        (repo / "AGENTS.md").write_text("code instructions\n")
        text = VALID_SPEC_V3.replace("Target repo: /tmp/repo", f"Target repo: {repo}")
        for folder in ("Template", "Lessons_Learned"):
            (root / folder / "any" / "thing").mkdir(parents=True)
            (root / folder / "any" / "thing" / "spec.md").write_text(text)
        (root / "Template" / "any" / "thing" / "retrospective.md").write_text(
            "# Retrospective\n\nRetrospective contract: current\nStatus: nonsense\n"
        )
        return root

    NOT_A_PACKAGE = ["package must be under <spec-root>/<repository>/<stage>/<feature>/"]

    def test_wrapper_supplies_the_private_folder_names_to_nyx(self) -> None:
        root = self.private_root()
        VALIDATOR._locate_nyx()
        from nyx.spec_validation import validate_package as nyx_validate_package

        for folder in ("Template", "Lessons_Learned"):
            package = root / folder / "any" / "thing"
            with self.subTest(folder):
                self.assertEqual(
                    self.NOT_A_PACKAGE, VALIDATOR.validate_package(package, root)
                )
                self.assertEqual(
                    ["unknown package stage directory: any"],
                    nyx_validate_package(package, root),
                )

    def test_content_validators_run_only_where_the_package_is_in_a_stage(self) -> None:
        root = self.private_root()
        template = root / "Template" / "any" / "thing"
        self.assertTrue(VALIDATOR.validate_retrospective(template / "retrospective.md"))
        self.assertEqual(self.NOT_A_PACKAGE, VALIDATOR.validate_package(template, root))

        unknown = root / "Alpha" / "Nowhere" / "feature"
        shutil.copytree(root / "Template" / "any" / "thing", unknown)
        self.assertEqual(
            ["unknown package stage directory: Nowhere"],
            VALIDATOR.validate_package(unknown, root),
        )

        staged = root / "Alpha" / "Queue" / "feature"
        shutil.copytree(unknown, staged)
        errors = VALIDATOR.validate_package(staged, root)
        self.assertEqual(
            VALIDATOR.validate_retrospective(staged / "retrospective.md"), errors
        )
        self.assertTrue(errors)

        missing = root / "Alpha" / "Queue" / "empty"
        missing.mkdir()
        (missing / "retrospective.md").write_text(
            (template / "retrospective.md").read_text()
        )
        self.assertEqual(
            [f"missing spec.md: {missing / 'spec.md'}"],
            VALIDATOR.validate_package(missing, root),
        )

    def test_content_validators_skip_a_private_folder_shaped_like_a_stage(self) -> None:
        root = self.private_root()
        shaped = root / "Template" / "Queue" / "feature"
        shutil.copytree(root / "Template" / "any" / "thing", shaped)
        self.assertTrue(VALIDATOR.validate_retrospective(shaped / "retrospective.md"))
        self.assertEqual(self.NOT_A_PACKAGE, VALIDATOR.validate_package(shaped, root))

    def test_spec_root_comes_from_the_environment_without_a_flag(self) -> None:
        root = self.private_root()
        package = str(root / "Template" / "any" / "thing")
        explicit = self.run_validator(
            ["--skip-installation", "--spec-root", str(root), "--package", package],
            None,
        )
        implicit = self.run_validator(
            ["--skip-installation", "--package", package], None, SPEC_ROOT=str(root)
        )
        for result in (explicit, implicit):
            self.assertEqual(1, result.returncode, result.stdout + result.stderr)
            self.assertEqual(
                [f"ERROR: {self.NOT_A_PACKAGE[0]}"], result.stdout.splitlines()
            )


OVERLAP_UUID_TEMPLATE = "{:08x}-0000-4000-8000-000000000000"
OVERLAP_SECTION = re.compile(r"== (.+) ==")
OVERLAP_PACKAGE = re.compile(r"(.+) \((\w+)\) \[target: (.*)\]")


def overlap_uid(number: int) -> str:
    return OVERLAP_UUID_TEMPLATE.format(number)


def nyx_build_catalog(root: Path) -> str:
    """Nyx's catalog JSON for one root; the Nyx checkout must be locatable."""
    VALIDATOR._locate_nyx()
    from nyx.catalog import build_catalog

    return build_catalog(root)


class OverlapPair:
    def __init__(self, section, first, second, shared, order, conditional_only):
        self.section = section
        self.first, self.first_target = first
        self.second, self.second_target = second
        self.shared = shared
        self.order = order
        self.conditional_only = conditional_only

    @property
    def key(self):
        return frozenset((self.first, self.second))


class OverlapReport:
    """The parsed lines of one report: header, sections, pairs and writers."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.lines = text.splitlines()
        self.preamble: list[str] = []
        self.sections: dict[str, list[str]] = {}
        current = None
        for line in self.lines:
            match = OVERLAP_SECTION.fullmatch(line)
            if match:
                current = match.group(1)
                self.sections[current] = []
            elif current is None:
                self.preamble.append(line)
            else:
                self.sections[current].append(line)
        self.pairs: list[OverlapPair] = []
        self.writers: dict[str, dict[str, list[str]]] = {}
        for name, lines in self.sections.items():
            self.writers[name] = {}
            for number, line in enumerate(lines):
                if line.startswith("pair: "):
                    first = OVERLAP_PACKAGE.fullmatch(line[len("pair: "):])
                    second = OVERLAP_PACKAGE.fullmatch(lines[number + 1].strip())
                    assert first and second, line
                    shared = lines[number + 2]
                    order = lines[number + 3]
                    assert shared.startswith("  shared: "), shared
                    assert order.startswith("  order: "), order
                    self.pairs.append(
                        OverlapPair(
                            name,
                            (first.group(1), first.group(3)),
                            (second.group(1), second.group(3)),
                            shared[len("  shared: "):].split(", "),
                            order[len("  order: "):],
                            lines[number + 4] == "  conditional-only",
                        )
                    )
            if "shared files:" in lines:
                path = None
                for line in lines[lines.index("shared files:") + 1 :]:
                    if not line:
                        break
                    if line.startswith("    "):
                        self.writers[name][path].append(line.strip())
                    elif line.startswith("  "):
                        path = line.strip()
                        self.writers[name][path] = []

    def pair(self, first: str, second: str) -> OverlapPair | None:
        found = [pair for pair in self.pairs if pair.key == {first, second}]
        assert len(found) <= 1, (first, second)
        return found[0] if found else None

    def keys(self) -> set[frozenset]:
        return {pair.key for pair in self.pairs}

    def writer_lines(self, section: str, path: str) -> list[str]:
        return self.writers[section][path]


class OverlapReportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.base = Path(self.temp_dir.name)
        self.root = self.base / "Repository Code Specifications"
        self.root.mkdir()
        self.workspace = self.base / "workspace"
        self.workspace.mkdir()

    def spec_text(
        self,
        rows=(),
        *,
        target: str = "/tmp/repo",
        header: str = "",
        table_header: str = "| Task | File | Access and purpose |",
        table: bool = True,
    ) -> str:
        lines = ["# Fixture", f"Target repo: {target}", *([header] if header else [])]
        lines += ["", "## Objective", "Fixture.", ""]
        if table:
            lines += ["## File boundaries", "", table_header, "| --- | --- | --- |"]
            for files, access in rows:
                if isinstance(files, str) and access is None:
                    lines.append(files)
                    continue
                cell = (
                    ", ".join(f"`{path}`" for path in files)
                    if isinstance(files, (list, tuple))
                    else files
                )
                lines.append(f"| T01 | {cell} | {access} |")
            lines.append("")
        return "\n".join(lines) + "\n"

    def package(self, relative: str, rows=(), **options) -> Path:
        package = self.root / relative
        package.mkdir(parents=True)
        package.joinpath("spec.md").write_text(
            self.spec_text(rows, **options), encoding="utf-8"
        )
        return package

    def run_main(self, *arguments) -> tuple[int, str, str]:
        output = io.StringIO()
        errors = io.StringIO()
        with patch.object(
            sys, "argv", [str(MODULE_PATH), *(str(item) for item in arguments)]
        ), contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = VALIDATOR.main()
        return code, output.getvalue(), errors.getvalue()

    def patched_environment(self, spec_root: str | None = None):
        """The real environment without SPEC_ROOT, optionally setting it again."""
        environment = {
            key: value for key, value in os.environ.items() if key != "SPEC_ROOT"
        }
        if spec_root is not None:
            environment["SPEC_ROOT"] = spec_root
        return patch.dict(os.environ, environment, clear=True)

    def report(self, *extra) -> OverlapReport:
        code, output, errors = self.run_main(
            "--overlap-report", "--spec-root", self.root, *extra
        )
        self.assertEqual(0, code, errors)
        self.assertEqual("", errors)
        return OverlapReport(output)

    def snapshot(self) -> dict[str, object]:
        state: dict[str, object] = {}
        for directory, names, files in os.walk(self.root):
            for name in names + files:
                path = Path(directory) / name
                key = str(path.relative_to(self.root))
                if path.is_symlink():
                    state[key] = ("link", os.readlink(path))
                elif path.is_dir():
                    state[key] = ("dir",)
                else:
                    state[key] = ("file", path.read_bytes())
        return state

    def test_overlap_pairs_labels_buckets_and_ordering_of_the_report(self) -> None:
        write = "Write: edit"
        specs = {
            "Alpha/Queue/a1": [(["src/one.py", "src/two.py"], write)],
            "Alpha/Queue/a2": [(["src/two.py"], write)],
            "Alpha/Queue/a3": [(["src/one.py", "src/two.py"], "Read: context only")],
            "Alpha/Queue/c1": [(["cond/shared.md"], "Read; Write only if the schema changes")],
            "Alpha/Queue/c2": [(["cond/shared.md"], "Write only if the table needs a row")],
            "Alpha/Queue/c3": [(["cond/mixed.md"], write)],
            "Alpha/Queue/c4": [(["cond/mixed.md"], "Write only where the row exists")],
            "Alpha/Queue/c5": [(["cond/x.md"], "Write only if needed"), (["both/y.md"], write)],
            "Alpha/Queue/c6": [(["cond/x.md"], "Write only if needed"), (["both/y.md"], write)],
            "Alpha/Queue/u1": [
                (["u/tool.py"], "Tools under <TOOLDIR> may be run"),
                ("| T01 | `u/four.py` | Write: four | extra |", None),
            ],
            "Alpha/Queue/u2": [(["u/tool.py", "u/four.py"], write)],
            "Alpha/Queue/cr1": [(["cr/new.md"], "Create: new file")],
            "Alpha/Queue/cr2": [(["cr/new.md"], "Create the file")],
            "Alpha/Queue/n1": [
                (["docs/*.md", "measurements/<YYYY-MM-DD>/jobs.json", "gen/{one,two}.md"], write)
            ],
            "Alpha/Queue/n2": [
                (["docs/*.md", "measurements/<YYYY-MM-DD>/jobs.json", "gen/{one,two}.md"], write)
            ],
            "Alpha/Queue/ts1": [("`/abs/trail.md `", write)],
            "Alpha/Queue/ts2": [(["/abs/trail.md"], write)],
            "Alpha/Queue/pd1": [("` pad.md `", write)],
            "Alpha/Queue/pd2": [(["pad.md"], write)],
            "Alpha/Queue/r1": [(["README.md", "solo.md"], write)],
            "Alpha/Queue/r3": [(["README.md"], write)],
            "Alpha/Queue/t1": [(["t/shared.py"], write)],
            "Alpha/Queue/t2": [(["t/shared.py"], write)],
            "Alpha/Queue/d1": [(["tests/"], write)],
            "Alpha/Queue/d2": [(["tests/test_x.py"], write)],
            "Alpha/Queue/d3": [(["testsuite/x.py"], write)],
            "Alpha/Queue/s1": [(["s/z.md", "s/a.md"], write)],
            "Alpha/Queue/s2": [(["s/a.md", "s/z.md"], write)],
            "Alpha/Queue/x1": [(["/abs/ledger.md"], write)],
            "Beta/Queue/x2": [(["/abs/ledger.md"], write)],
            "Beta/Queue/r2": [(["README.md", "solo.md"], write)],
            "Beta/Queue/d4": [(["tests/test_y.py"], write)],
            "Alpha/Queue/w1": [(["/abs/Shared Docs/ledger.md"], write)],
            "Beta/Queue/w2": [(["/abs/Shared Docs/ledger.md"], write)],
            "Alpha/Queue/g1": [(["/abs/Shared Docs/*.md"], write)],
            "Beta/Queue/g2": [(["/abs/Shared Docs/*.md"], write)],
            "Alpha/Queue/m1": [(["notes/my file.md"], write)],
            "Alpha/Queue/m2": [(["notes/my file.md"], write)],
            "Alpha/Queue/l1": [("` /abs/Shared Docs/lead.md`", write)],
            "Alpha/Queue/l2": [("` /abs/Shared Docs/lead.md`", write)],
        }
        targets = {"Alpha/Queue/t1": "/repo/one", "Alpha/Queue/t2": "/repo/two"}
        for relative in sorted(specs, reverse=True):
            self.package(relative, specs[relative], target=targets.get(relative, "/tmp/repo"))
        code, first_output, errors = self.run_main(
            "--overlap-report", "--spec-root", self.root
        )
        self.assertEqual((0, ""), (code, errors))
        _code, second_output, _errors = self.run_main(
            "--overlap-report", "--spec-root", self.root
        )
        report = OverlapReport(first_output)

        with self.subTest(case="deterministic stdout"):
            self.assertEqual(first_output, second_output)

        with self.subTest(case="gap lines verbatim"):
            for gap in (
                "gap: a file written as an absolute path in one package and a relative path in another is not matched",
                "gap: a relative path naming another product folder's file is not matched",
                "gap: packages targeting different repositories in one product folder can falsely pair on the same relative path",
            ):
                self.assertIn(gap, report.preamble)

        with self.subTest(case="exact pair set and sections"):
            def key(first: str, second: str) -> frozenset:
                return frozenset((first, second))

            self.assertEqual(
                {
                    key("Alpha/Queue/a1", "Alpha/Queue/a2"),
                    key("Alpha/Queue/c1", "Alpha/Queue/c2"),
                    key("Alpha/Queue/c3", "Alpha/Queue/c4"),
                    key("Alpha/Queue/c5", "Alpha/Queue/c6"),
                    key("Alpha/Queue/cr1", "Alpha/Queue/cr2"),
                    key("Alpha/Queue/d1", "Alpha/Queue/d2"),
                    key("Alpha/Queue/r1", "Alpha/Queue/r3"),
                    key("Alpha/Queue/s1", "Alpha/Queue/s2"),
                    key("Alpha/Queue/t1", "Alpha/Queue/t2"),
                    key("Alpha/Queue/x1", "Beta/Queue/x2"),
                    key("Alpha/Queue/w1", "Beta/Queue/w2"),
                },
                report.keys(),
            )
            self.assertEqual(
                {"Alpha": 9, "Beta": 0, "cross-folder": 2},
                {
                    name: sum(1 for pair in report.pairs if pair.section == name)
                    for name in ("Alpha", "Beta", "cross-folder")
                },
            )
            alpha_packages = sum(1 for name in specs if name.startswith("Alpha/"))
            self.assertIn(
                f"summary: packages inspected {alpha_packages}; overlapping pairs 9; "
                "direct 0; chain 0; cycle 0; undeclared 9; conditional-only 2",
                report.sections["Alpha"],
            )

        with self.subTest(case="row naming two paths pairs with a second-path writer"):
            pair = report.pair("Alpha/Queue/a1", "Alpha/Queue/a2")
            self.assertEqual(["src/two.py"], pair.shared)
            self.assertEqual("undeclared", pair.order)

        with self.subTest(case="read row adds no writer and no pair"):
            self.assertNotIn("src/one.py", report.writers["Alpha"])
            for other in ("Alpha/Queue/a1", "Alpha/Queue/a2"):
                self.assertIsNone(report.pair("Alpha/Queue/a3", other))
            self.assertFalse(
                any("Alpha/Queue/a3" in line for line in report.writers["Alpha"].get("src/two.py", []))
            )

        with self.subTest(case="conditional-only with both writers marked"):
            pair = report.pair("Alpha/Queue/c1", "Alpha/Queue/c2")
            self.assertTrue(pair.conditional_only)
            self.assertEqual(
                [
                    "Alpha/Queue/c1 (queue) (conditional)",
                    "Alpha/Queue/c2 (queue) (conditional)",
                ],
                report.writer_lines("Alpha", "cond/shared.md"),
            )

        with self.subTest(case="write row against write-only-if row is conditional-only"):
            pair = report.pair("Alpha/Queue/c3", "Alpha/Queue/c4")
            self.assertTrue(pair.conditional_only)
            self.assertEqual(
                ["Alpha/Queue/c3 (queue)", "Alpha/Queue/c4 (queue) (conditional)"],
                report.writer_lines("Alpha", "cond/mixed.md"),
            )

        with self.subTest(case="a shared unconditional path removes the label"):
            pair = report.pair("Alpha/Queue/c5", "Alpha/Queue/c6")
            self.assertFalse(pair.conditional_only)
            self.assertEqual(["both/y.md", "cond/x.md"], pair.shared)
            self.assertEqual(
                [
                    "Alpha/Queue/c5 (queue) (conditional)",
                    "Alpha/Queue/c6 (queue) (conditional)",
                ],
                report.writer_lines("Alpha", "cond/x.md"),
            )
            self.assertEqual(
                ["Alpha/Queue/c5 (queue)", "Alpha/Queue/c6 (queue)"],
                report.writer_lines("Alpha", "both/y.md"),
            )

        with self.subTest(case="unclassified rows are listed and add no path"):
            self.assertIn(
                "Alpha/Queue/u1 (queue): Tools under <TOOLDIR> may be run",
                report.sections["unclassified rows"],
            )
            self.assertIn(
                "Alpha/Queue/u1 (queue): T01 | `u/four.py` | Write: four | extra",
                report.sections["unclassified rows"],
            )
            self.assertEqual(
                [
                    "Alpha/Queue/u1 (queue): Tools under <TOOLDIR> may be run",
                    "Alpha/Queue/u1 (queue): T01 | `u/four.py` | Write: four | extra",
                ],
                [line for line in report.sections["unclassified rows"] if line],
            )
            self.assertIsNone(report.pair("Alpha/Queue/u1", "Alpha/Queue/u2"))
            self.assertNotIn("u/tool.py", report.writers["Alpha"])
            self.assertNotIn("u/four.py", report.writers["Alpha"])

        with self.subTest(case="create rows are writes"):
            pair = report.pair("Alpha/Queue/cr1", "Alpha/Queue/cr2")
            self.assertEqual(["cr/new.md"], pair.shared)

        with self.subTest(case="trailing whitespace makes an absolute token non-literal"):
            self.assertIn("Alpha/Queue/ts1 (queue): /abs/trail.md ", report.sections["non-literal"])
            self.assertIsNone(report.pair("Alpha/Queue/ts1", "Alpha/Queue/ts2"))
            for section in ("Alpha", "Beta", "cross-folder"):
                self.assertNotIn("/abs/trail.md", report.writers[section])

        with self.subTest(case="wildcards, placeholders and braces are non-literal and never pair"):
            for package in ("Alpha/Queue/n1", "Alpha/Queue/n2"):
                for token in (
                    "docs/*.md",
                    "measurements/<YYYY-MM-DD>/jobs.json",
                    "gen/{one,two}.md",
                ):
                    self.assertIn(f"{package} (queue): {token}", report.sections["non-literal"])
            self.assertIsNone(report.pair("Alpha/Queue/n1", "Alpha/Queue/n2"))

        with self.subTest(case="padded token is non-literal and never pairs with the bare path"):
            self.assertIn("Alpha/Queue/pd1 (queue):  pad.md ", report.sections["non-literal"])
            self.assertNotIn("Alpha/Queue/pd2 (queue): pad.md", report.sections["non-literal"])
            self.assertIsNone(report.pair("Alpha/Queue/pd1", "Alpha/Queue/pd2"))
            self.assertNotIn("pad.md", report.writers["Alpha"])

        with self.subTest(case="absolute path forms one cross-folder pair"):
            pair = report.pair("Alpha/Queue/x1", "Beta/Queue/x2")
            self.assertIsNotNone(pair)
            self.assertEqual(
                ("cross-folder", ["/abs/ledger.md"], "Alpha/Queue/x1", "Beta/Queue/x2"),
                (pair.section, pair.shared, pair.first, pair.second),
            )

        with self.subTest(case="whitespace is literal only in an absolute token"):
            non_literal = report.sections["non-literal"]
            pair = report.pair("Alpha/Queue/w1", "Beta/Queue/w2")
            self.assertIsNotNone(pair, "absolute token with a space forms no pair")
            self.assertEqual(
                ("cross-folder", ["/abs/Shared Docs/ledger.md"], "Alpha/Queue/w1", "Beta/Queue/w2"),
                (pair.section, pair.shared, pair.first, pair.second),
            )
            self.assertEqual(
                ["Alpha/Queue/w1 (queue)", "Beta/Queue/w2 (queue)"],
                report.writer_lines("cross-folder", "/abs/Shared Docs/ledger.md"),
            )
            for package in ("Alpha/Queue/w1", "Beta/Queue/w2"):
                self.assertNotIn(
                    f"{package} (queue): /abs/Shared Docs/ledger.md", non_literal
                )
            cases = {
                ("Alpha/Queue/g1", "Beta/Queue/g2"): "/abs/Shared Docs/*.md",
                ("Alpha/Queue/m1", "Alpha/Queue/m2"): "notes/my file.md",
                ("Alpha/Queue/l1", "Alpha/Queue/l2"): " /abs/Shared Docs/lead.md",
            }
            for (first, second), token in cases.items():
                for package in (first, second):
                    self.assertIn(f"{package} (queue): {token}", non_literal)
                self.assertIsNone(report.pair(first, second))
                for section in ("Alpha", "Beta", "cross-folder"):
                    self.assertNotIn(token, report.writers[section])

        with self.subTest(case="relative path pairs only inside one product folder"):
            pair = report.pair("Alpha/Queue/r1", "Alpha/Queue/r3")
            self.assertEqual(("Alpha", ["README.md"]), (pair.section, pair.shared))
            for other in ("Alpha/Queue/r1", "Alpha/Queue/r3"):
                self.assertIsNone(report.pair(other, "Beta/Queue/r2"))
            self.assertNotIn("solo.md", report.writers["Alpha"])

        with self.subTest(case="pair line shows both target repo values"):
            pair = report.pair("Alpha/Queue/t1", "Alpha/Queue/t2")
            self.assertEqual(
                ("/repo/one", "/repo/two", ["t/shared.py"]),
                (pair.first_target, pair.second_target, pair.shared),
            )
            self.assertIn(
                "pair: Alpha/Queue/t1 (queue) [target: /repo/one]", report.sections["Alpha"]
            )
            self.assertIn(
                "      Alpha/Queue/t2 (queue) [target: /repo/two]", report.sections["Alpha"]
            )

        with self.subTest(case="directory claim matches inside its product folder only"):
            pair = report.pair("Alpha/Queue/d1", "Alpha/Queue/d2")
            self.assertEqual(["tests/test_x.py"], pair.shared)
            self.assertEqual(
                ["Alpha/Queue/d1 (queue)", "Alpha/Queue/d2 (queue)"],
                report.writer_lines("Alpha", "tests/test_x.py"),
            )
            self.assertNotIn("tests/", report.writers["Alpha"])
            for other in ("Alpha/Queue/d1", "Alpha/Queue/d2"):
                self.assertIsNone(report.pair(other, "Alpha/Queue/d3"))
                self.assertIsNone(report.pair(other, "Beta/Queue/d4"))

        with self.subTest(case="pairs and writers are sorted"):
            alpha = [(pair.first, pair.second) for pair in report.pairs if pair.section == "Alpha"]
            self.assertEqual(sorted(alpha), alpha)
            self.assertTrue(all(first < second for first, second in alpha))
            self.assertEqual(sorted(report.writers["Alpha"]), list(report.writers["Alpha"]))
            for path, lines in report.writers["Alpha"].items():
                self.assertEqual(sorted(lines), lines, path)
            self.assertEqual(
                ["s/a.md", "s/z.md"],
                report.pair("Alpha/Queue/s1", "Alpha/Queue/s2").shared,
            )

    def test_overlap_report_orders_pairs_through_declared_prerequisites(self) -> None:
        def rows(name: str):
            return [([f"p/{name}.md"], "Write: edit")]

        def declare(number: int, *prerequisites: str) -> str:
            lines = [f"Package ID: {overlap_uid(number)}"]
            lines += [f"Completion Prerequisite: {target}" for target in prerequisites]
            return "\n".join(lines)

        packages = [
            # direct edge
            ("Alpha/Under_Development/ud1", 1, [], rows("direct")),
            ("Alpha/Queue/q1", 2, [overlap_uid(1)], rows("direct")),
            # chain through a Done package that writes the same path
            ("Alpha/Queue/q3", 5, [overlap_uid(6)], rows("chain")),
            ("Alpha/Done/d1", 6, [overlap_uid(7)], rows("chain")),
            ("Alpha/Queue/q4", 7, [], rows("chain")),
            # chain whose intermediate sits in another product folder
            ("Alpha/Queue/x5", 8, [overlap_uid(9)], rows("xfolder")),
            ("Beta/Done/mid", 9, [overlap_uid(10)], []),
            ("Alpha/Queue/x6", 10, [], rows("xfolder")),
            # two equal chains (declared larger-first) and one longer chain
            ("Alpha/Queue/tie-p", 11, [overlap_uid(13), overlap_uid(12), overlap_uid(14)], rows("tie")),
            ("Alpha/Done/m1", 12, [overlap_uid(15)], []),
            ("Alpha/Done/m2", 13, [overlap_uid(15)], []),
            ("Alpha/Done/along1", 14, [overlap_uid(16)], []),
            ("Alpha/Queue/tie-q", 15, [], rows("tie")),
            ("Alpha/Done/along2", 16, [overlap_uid(15)], []),
            # mutual reachability through chains
            ("Alpha/Queue/cy1", 17, [overlap_uid(19)], rows("cycle")),
            ("Alpha/Queue/cy2", 18, [overlap_uid(20)], rows("cycle")),
            ("Alpha/Done/cx1", 19, [overlap_uid(18)], []),
            ("Alpha/Done/cx2", 20, [overlap_uid(17)], []),
            # a cycle that also has a direct edge
            ("Alpha/Queue/kd1", 21, [overlap_uid(22)], rows("kd")),
            ("Alpha/Queue/kd2", 22, [overlap_uid(23)], rows("kd")),
            ("Alpha/Done/kx", 23, [overlap_uid(21)], []),
            # rows targeting each other directly
            ("Alpha/Queue/e1", 24, [overlap_uid(25)], rows("mutual")),
            ("Alpha/Queue/e2", 25, [overlap_uid(24)], rows("mutual")),
            # no path at all
            ("Alpha/Queue/n1", 26, [], rows("undecl")),
            ("Alpha/Queue/n2", 27, [], rows("undecl")),
            # unresolved targets: malformed, unknown, duplicate, invalid identity
            ("Alpha/Queue/g1", 28, ["not-a-uuid"], rows("mal")),
            ("Alpha/Queue/g2", 29, [], rows("mal")),
            ("Alpha/Queue/h1", 30, [overlap_uid(99)], rows("unk")),
            ("Alpha/Queue/h2", 31, [], rows("unk")),
            ("Alpha/Queue/i1", 32, [overlap_uid(33)], rows("dup")),
            ("Alpha/Queue/i2", 33, [], rows("dup")),
            ("Alpha/Under_Development/i3", 33, [], rows("dup-other")),
            ("Alpha/Queue/j1", 34, [overlap_uid(35)], rows("inv")),
            # a self-targeting row whose ID a second package also carries is a duplicate
            ("Alpha/Queue/z1", 37, [overlap_uid(37)], rows("self")),
            ("Alpha/Done/z-other", 37, [], []),
            ("Alpha/Queue/y1", 38, [], rows("self")),
            # a self-targeting row of the sole holder is neither listed nor ordering
            ("Alpha/Queue/sh1", 39, [overlap_uid(39)], rows("solo")),
            ("Alpha/Queue/sh2", 40, [], rows("solo")),
            # a package outside the scanned stages with unresolved rows is not listed
            ("Alpha/Done/dm", 41, ["not-a-uuid", overlap_uid(98)], []),
        ]
        for relative, number, prerequisites, package_rows in packages:
            self.package(
                relative,
                package_rows,
                header=declare(number, *prerequisites),
            )
        # two Package ID lines make the carried ID an invalid identity
        self.package(
            "Alpha/Queue/j2",
            rows("inv"),
            header=(
                f"Package ID: {overlap_uid(35)}\nPackage ID: {overlap_uid(36)}\n"
                f"Completion Prerequisite: {overlap_uid(36)}"
            ),
        )
        report = self.report()

        def queue(name: str) -> str:
            return f"Alpha/Queue/{name}"

        with self.subTest(case="identity coverage is complete"):
            self.assertIn("identity coverage: complete", report.preamble)

        with self.subTest(case="exact orders of every overlapping pair"):
            expected = {
                frozenset((queue("q1"), "Alpha/Under_Development/ud1")): "direct",
                frozenset((queue("q3"), queue("q4"))): (
                    "chain: Alpha/Queue/q3 -> Alpha/Done/d1 -> Alpha/Queue/q4"
                ),
                frozenset((queue("x5"), queue("x6"))): (
                    "chain: Alpha/Queue/x5 -> Beta/Done/mid -> Alpha/Queue/x6"
                ),
                frozenset((queue("tie-p"), queue("tie-q"))): (
                    "chain: Alpha/Queue/tie-p -> Alpha/Done/m1 -> Alpha/Queue/tie-q"
                ),
                frozenset((queue("cy1"), queue("cy2"))): (
                    "cycle: Alpha/Queue/cy1 -> Alpha/Done/cx1 -> Alpha/Queue/cy2"
                ),
                frozenset((queue("kd1"), queue("kd2"))): (
                    "cycle: Alpha/Queue/kd1 -> Alpha/Queue/kd2"
                ),
                frozenset((queue("e1"), queue("e2"))): (
                    "cycle: Alpha/Queue/e1 -> Alpha/Queue/e2"
                ),
                frozenset((queue("n1"), queue("n2"))): "undeclared",
                frozenset((queue("g1"), queue("g2"))): "undeclared",
                frozenset((queue("h1"), queue("h2"))): "undeclared",
                frozenset((queue("i1"), queue("i2"))): "undeclared",
                frozenset((queue("j1"), queue("j2"))): "undeclared",
                frozenset((queue("z1"), queue("y1"))): "undeclared",
                frozenset((queue("sh1"), queue("sh2"))): "undeclared",
            }
            self.assertEqual(expected, {pair.key: pair.order for pair in report.pairs})

        with self.subTest(case="a Done intermediate is named but is not a pair member"):
            members = {name for pair in report.pairs for name in (pair.first, pair.second)}
            self.assertNotIn("Alpha/Done/d1", members)
            self.assertNotIn("Alpha/Done/m1", members)
            self.assertIn(
                "  order: chain: Alpha/Queue/q3 -> Alpha/Done/d1 -> Alpha/Queue/q4",
                report.sections["Alpha"],
            )

        with self.subTest(case="unresolved rows are listed under the declaring package"):
            self.assertEqual(
                sorted(
                    [
                        "Alpha/Queue/g1: row 1: malformed",
                        f"Alpha/Queue/h1: {overlap_uid(99)}: unknown",
                        f"Alpha/Queue/i1: {overlap_uid(33)}: duplicate",
                        f"Alpha/Queue/j1: {overlap_uid(35)}: invalid identity",
                        f"Alpha/Queue/z1: {overlap_uid(37)}: duplicate",
                    ]
                ),
                report.sections["unresolved prerequisites"],
            )

        with self.subTest(case="sole-holder self row is silently skipped"):
            self.assertFalse(
                any("sh1" in line for line in report.sections["unresolved prerequisites"])
            )
            self.assertEqual("undeclared", report.pair(queue("sh1"), queue("sh2")).order)

    def test_overlap_report_adopts_nyx_package_definition(self) -> None:
        write = "Write: edit"
        self.package("Alpha/Queue/outer", [(["n/x.md"], write)])
        self.package("Alpha/Queue/outer/inner", [(["n/x.md"], write)])
        self.package("Alpha/Queue/other", [(["n/x.md"], write)])
        # A package in a folder that is not a lifecycle stage still resolves a
        # Completion Prerequisite that names its ID.
        self.package(
            "Alpha/Backlog/target",
            [(["n/t.md"], write)],
            header=f"Package ID: {overlap_uid(7)}",
        )
        self.package(
            "Alpha/Queue/waiting",
            [(["n/w.md"], write)],
            header=f"Completion Prerequisite: {overlap_uid(7)}",
        )
        code, output, errors = self.run_main(
            "--overlap-report", "--spec-root", self.root
        )
        self.assertEqual((0, ""), (code, errors))
        report = OverlapReport(output)
        with self.subTest(case="a package nested in another package is not reported"):
            self.assertNotIn("inner", output)
            self.assertEqual(
                {frozenset(("Alpha/Queue/outer", "Alpha/Queue/other"))}, report.keys()
            )
        with self.subTest(case="a package in an unknown stage folder resolves an ID"):
            self.assertEqual(
                [],
                [
                    line
                    for line in report.sections.get("unresolved prerequisites", [])
                    if "waiting" in line
                ],
            )
            self.assertNotIn("Backlog", output)

    def test_overlap_report_orders_by_every_completion_prerequisite_row(self) -> None:
        write = "Write: edit"
        # An unmarked row states a reviewed order.
        self.package(
            "Alpha/Queue/first",
            [(["n/x.md"], write)],
            header=(
                f"Package ID: {overlap_uid(1)}\n"
                f"Completion Prerequisite: {overlap_uid(2)}"
            ),
        )
        self.package(
            "Alpha/Queue/second",
            [(["n/x.md"], write)],
            header=f"Package ID: {overlap_uid(2)}",
        )
        # A row with its matching marker states a guess, and a guess counts too.
        self.package(
            "Alpha/Queue/third",
            [(["n/y.md"], write)],
            header=(
                f"Package ID: {overlap_uid(3)}\n"
                f"Completion Prerequisite: {overlap_uid(4)}\n"
                f"Provisional ordering: {overlap_uid(4)} | guessed 2026-01-01 from "
                "file overlap on n/y.md; rule 1; delete when critique settles the order"
            ),
        )
        self.package(
            "Alpha/Queue/fourth",
            [(["n/y.md"], write)],
            header=f"Package ID: {overlap_uid(4)}",
        )
        report = self.report()
        self.assertEqual(
            {
                frozenset(("Alpha/Queue/first", "Alpha/Queue/second")): "direct",
                frozenset(("Alpha/Queue/third", "Alpha/Queue/fourth")): "direct",
            },
            {pair.key: pair.order for pair in report.pairs},
        )
        self.assertEqual([], report.sections["unresolved prerequisites"])

    def test_overlap_report_accepts_a_symbolic_link_root_and_prints_it_as_given(self) -> None:
        write = "Write: edit"
        self.package("Alpha/Queue/a1", [(["n/x.md"], write)])
        self.package("Alpha/Queue/a2", [(["n/x.md"], write)])
        link = self.base / "root link"
        link.symlink_to(self.root, target_is_directory=True)
        direct = self.report()
        code, output, errors = self.run_main("--overlap-report", "--spec-root", link)
        self.assertEqual((0, ""), (code, errors))
        self.assertIsNotNone(
            OverlapReport(output).pair("Alpha/Queue/a1", "Alpha/Queue/a2")
        )
        self.assertIn(f"root: {link}", output.splitlines())
        self.assertEqual(
            direct.text.replace(f"root: {self.root}", f"root: {link}"), output
        )

    def test_overlap_report_scans_exactly_the_five_active_stages(self) -> None:
        write = "Write: edit"
        self.package(
            "Alpha/Queue/hub",
            [(["life/dev.md", "life/ip.md", "life/nf.md", "life/ar.md", "life/done.md"], write)],
        )
        self.package("Alpha/Under_Development/dev", [(["life/dev.md"], write)])
        self.package("Alpha/In_Progress/ip", [(["life/ip.md"], write)])
        self.package("Alpha/Needs_Fixes/nf", [(["life/nf.md"], write)])
        self.package("Alpha/Awaiting_Retrospective/ar", [(["life/ar.md"], write)])
        self.package("Alpha/Done/done", [(["life/done.md"], write)])
        report = self.report()
        hub = "Alpha/Queue/hub"
        self.assertEqual(
            {
                frozenset((hub, "Alpha/Under_Development/dev")): ["life/dev.md"],
                frozenset((hub, "Alpha/In_Progress/ip")): ["life/ip.md"],
                frozenset((hub, "Alpha/Needs_Fixes/nf")): ["life/nf.md"],
                frozenset((hub, "Alpha/Awaiting_Retrospective/ar")): ["life/ar.md"],
            },
            {pair.key: pair.shared for pair in report.pairs},
        )
        self.assertEqual(
            {
                "life/dev.md": [
                    "Alpha/Queue/hub (queue)",
                    "Alpha/Under_Development/dev (under_development)",
                ],
                "life/ip.md": ["Alpha/In_Progress/ip (in_progress)", "Alpha/Queue/hub (queue)"],
                "life/nf.md": ["Alpha/Needs_Fixes/nf (needs_fixes)", "Alpha/Queue/hub (queue)"],
                "life/ar.md": [
                    "Alpha/Awaiting_Retrospective/ar (awaiting_retrospective)",
                    "Alpha/Queue/hub (queue)",
                ],
            },
            report.writers["Alpha"],
        )

    def test_overlap_report_rejects_mode_mixes_and_unusable_roots(self) -> None:
        self.package("Alpha/Queue/a1", [(["a.md"], "Write: edit")])
        sink = self.base / "sink.md"
        sink.write_text("x\n", encoding="utf-8")
        mixes = [
            ["--package", self.root / "Alpha/Queue/a1"],
            ["--artifact", sink],
            ["--waves", sink],
            ["--task", "T01"],
            ["--critique-context", "planner"],
            ["--closure-manifest"],
            ["--authority-snapshot"],
        ]
        for mix in mixes:
            with self.subTest(case=f"combined with {mix[0]}"):
                code, output, errors = self.run_main(
                    "--overlap-report", "--spec-root", self.root, *mix
                )
                self.assertEqual(1, code)
                self.assertEqual("", output)
                self.assertTrue(errors.startswith("ERROR:"), errors)
        with self.subTest(case="missing root"):
            code, output, errors = self.run_main(
                "--overlap-report", "--spec-root", self.base / "missing"
            )
            self.assertEqual((1, ""), (code, output))
            self.assertTrue(errors.startswith("ERROR:"), errors)
        with self.subTest(case="file root"):
            code, output, errors = self.run_main("--overlap-report", "--spec-root", sink)
            self.assertEqual((1, ""), (code, output))
            self.assertTrue(errors.startswith("ERROR:"), errors)
        with self.subTest(case="scan OSError"):
            with patch.object(
                VALIDATOR.os, "scandir", side_effect=PermissionError("scan blocked")
            ):
                code, output, errors = self.run_main(
                    "--overlap-report", "--spec-root", self.root
                )
            self.assertEqual((1, ""), (code, output))
            self.assertTrue(errors.startswith("ERROR:"), errors)

    def test_both_modes_report_each_unusable_root_on_one_line(self) -> None:
        package = self.package("Alpha/Queue/a1", [(["a.md"], "Write: edit")])
        sink = self.base / "sink.md"
        sink.write_text("x\n", encoding="utf-8")
        missing = self.base / "missing"
        too_long = self.base / ("x" * 256)
        roots = {
            "name too long": (too_long, "ERROR: specification root cannot be read\n"),
            "missing": (missing, f"ERROR: specification root does not exist: {missing}\n"),
            "file": (sink, f"ERROR: specification root is not a directory: {sink}\n"),
        }
        modes = {
            "package": ("--package", package),
            "overlap report": ("--overlap-report",),
        }
        for case, (root, line) in roots.items():
            for mode, arguments in modes.items():
                with self.subTest(root=case, mode=mode):
                    self.assertEqual(
                        (1, "", line),
                        self.run_main(
                            "--skip-installation", *arguments, "--spec-root", root
                        ),
                    )

    def test_overlap_report_never_changes_outcomes_and_lists_unreadable_packages(self) -> None:
        shared = [(["shared/x.md"], "Write: edit")]
        self.package(
            "Alpha/Queue/over1",
            shared,
            header=(
                f"Package ID: {overlap_uid(1)}\n"
                f"Completion Prerequisite: {overlap_uid(99)}"
            ),
        )
        self.package("Alpha/Queue/over2", shared)
        self.package("Alpha/Queue/xa", [(["/abs/x.md"], "Write: edit")])
        self.package("Beta/Queue/xb", [(["/abs/x.md"], "Write: edit")])
        self.package("Alpha/Done/finished", [(["/abs/x.md"], "Write: edit")])
        self.package("Alpha/Queue/nosec", table=False)
        self.package(
            "Alpha/Queue/badhdr", shared, table_header="| Task | File | Purpose |"
        )
        linked = self.root / "Alpha/Queue/lnk"
        linked.mkdir()
        outside = self.base / "outside.md"
        outside.write_text(self.spec_text(shared), encoding="utf-8")
        linked.joinpath("spec.md").symlink_to(outside)
        binary = self.root / "Alpha/Queue/bin"
        binary.mkdir()
        binary.joinpath("spec.md").write_bytes(b"\xff\xfe# not utf-8\n")
        ghost = self.base / "outside_stage" / "ghost"
        ghost.mkdir(parents=True)
        ghost.joinpath("spec.md").write_text(self.spec_text(shared), encoding="utf-8")
        (self.root / "Alpha" / "In_Progress").symlink_to(ghost.parent)
        copy = self.spec_text(shared)
        for hidden in ("Alpha/.pipeline/over1copy", "Alpha/Queue/.pipeline/over1copy"):
            (self.root / hidden).mkdir(parents=True)
            (self.root / hidden / "spec.md").write_text(copy, encoding="utf-8")

        names = ("over1", "over2", "nosec", "badhdr")
        before_files = self.snapshot()
        before_catalog = nyx_build_catalog(self.root)
        before_validation = {
            name: VALIDATOR.validate_package(self.root / "Alpha/Queue" / name, self.root)
            for name in names
        }
        self.assertTrue(before_validation["over1"])

        code, output, errors = self.run_main(
            "--overlap-report", "--spec-root", self.root, "--workspace", self.workspace
        )
        report = OverlapReport(output)

        with self.subTest(case="package errors never change the exit status"):
            self.assertEqual(0, code)
            self.assertEqual("", errors)
            self.assertFalse([line for line in report.lines if line.startswith("ERROR:")])
            self.assertIsNotNone(report.pair("Alpha/Queue/over1", "Alpha/Queue/over2"))

        with self.subTest(case="uninspectable packages are listed with reasons"):
            listed = report.sections["not inspected"]
            self.assertIn(
                "Alpha/Queue/nosec (queue): no File boundaries section "
                "(missing ## File boundaries heading)",
                listed,
            )
            self.assertIn(
                "Alpha/Queue/badhdr (queue): no File boundaries table (exact header missing)",
                listed,
            )
            self.assertIn(
                "Alpha/Queue/lnk (queue): anchor unreadable or not a regular file", listed
            )
            self.assertIn("Alpha/Queue/bin (queue): anchor is not UTF-8", listed)

        with self.subTest(case="incomplete coverage state and unknown row suffix"):
            self.assertIn("identity coverage: incomplete", report.preamble)
            self.assertEqual(
                [f"Alpha/Queue/over1: {overlap_uid(99)}: unknown, coverage incomplete"],
                report.sections["unresolved prerequisites"],
            )

        with self.subTest(case="symlinked stages and pipeline copies are not scanned"):
            for hidden in ("ghost", ".pipeline", "over1copy", "In_Progress"):
                self.assertNotIn(hidden, output)
            self.assertEqual(
                {
                    frozenset(("Alpha/Queue/over1", "Alpha/Queue/over2")),
                    frozenset(("Alpha/Queue/xa", "Beta/Queue/xb")),
                },
                report.keys(),
            )

        with self.subTest(case="summary lines count scope, inspected packages and cross-folder members"):
            self.assertIn(
                "order: each arrow points from a package to its declared prerequisite",
                report.preamble,
            )
            self.assertIn(
                "total: packages in scope 8; inspected 4; overlapping pairs 2; "
                "direct 0; chain 0; cycle 0; undeclared 2; conditional-only 0",
                report.lines,
            )
            self.assertIn(
                "summary: packages inspected 2; overlapping pairs 1; "
                "direct 0; chain 0; cycle 0; undeclared 1; conditional-only 0",
                report.sections["cross-folder"],
            )
            self.assertIn(
                "summary: packages inspected 3; overlapping pairs 1; "
                "direct 0; chain 0; cycle 0; undeclared 1; conditional-only 0",
                report.sections["Alpha"],
            )

        with self.subTest(case="read-only on files, catalog and validation"):
            self.assertEqual(before_files, self.snapshot())
            self.assertEqual(before_catalog, nyx_build_catalog(self.root))
            self.assertEqual(
                before_validation,
                {
                    name: VALIDATOR.validate_package(self.root / "Alpha/Queue" / name, self.root)
                    for name in names
                },
            )

    def test_both_root_reading_modes_require_a_specification_root(self) -> None:
        package = self.package("Alpha/Queue/a1", [(["a.md"], "Write: edit")])
        modes = {
            "package": ("--package", package),
            "overlap report": ("--overlap-report",),
        }
        with self.patched_environment():
            for mode, arguments in modes.items():
                with self.subTest(mode=mode):
                    code, output, errors = self.run_main(
                        "--skip-installation", *arguments
                    )
                    self.assertEqual((1, ""), (code, output))
                    lines = errors.splitlines()
                    self.assertEqual(1, len(lines), errors)
                    self.assertTrue(lines[0].startswith("ERROR: "), lines[0])
                    self.assertIn("--spec-root", lines[0])
                    self.assertIn("SPEC_ROOT", lines[0])

    def test_an_empty_variable_counts_as_unset(self) -> None:
        package = self.package("Alpha/Queue/a1", [(["a.md"], "Write: edit")])
        modes = {
            "package": ("--package", package),
            "overlap report": ("--overlap-report",),
        }
        with self.patched_environment(""):
            for mode, arguments in modes.items():
                with self.subTest(mode=mode):
                    code, output, errors = self.run_main(
                        "--skip-installation", *arguments
                    )
                    self.assertEqual((1, ""), (code, output))
                    lines = errors.splitlines()
                    self.assertEqual(1, len(lines), errors)
                    self.assertTrue(lines[0].startswith("ERROR: "), lines[0])
                    self.assertIn("SPEC_ROOT=''", lines[0])
                    self.assertIn("--spec-root", lines[0])

    def test_an_empty_flag_value_falls_through_to_the_environment(self) -> None:
        spec = self.root / "spec.md"
        spec.write_text(self.spec_text(), encoding="utf-8")
        with self.patched_environment(str(self.root)):
            code, output, errors = self.run_main(
                "--skip-installation", "--package", spec, "--spec-root", ""
            )
            self.assertEqual((1, ""), (code, errors))
            self.assertIn("package must be under <spec-root>", output)
            code, output, errors = self.run_main(
                "--overlap-report", "--spec-root", ""
            )
            self.assertEqual((0, ""), (code, errors))
            self.assertIn(f"root: {self.root}", output.splitlines())

    def test_the_environment_root_is_used_without_a_flag(self) -> None:
        spec = self.root / "spec.md"
        spec.write_text(self.spec_text(), encoding="utf-8")
        self.package("Alpha/Queue/a1", [(["shared.md"], "Write: edit")])
        self.package("Alpha/Queue/a2", [(["shared.md"], "Write: edit")])
        with self.patched_environment(str(self.root)):
            code, output, errors = self.run_main(
                "--skip-installation", "--package", spec
            )
            self.assertEqual((1, ""), (code, errors))
            self.assertIn("package must be under <spec-root>", output)
            code, output, errors = self.run_main("--overlap-report")
            self.assertEqual((0, ""), (code, errors))
            self.assertIsNotNone(
                OverlapReport(output).pair("Alpha/Queue/a1", "Alpha/Queue/a2")
            )

    def test_the_flag_root_overrides_the_environment_root(self) -> None:
        flag_root = self.base / "flag-root"
        flag_root.mkdir()
        environment_root = self.base / "environment-root"
        environment_root.mkdir()
        spec = flag_root / "spec.md"
        spec.write_text(self.spec_text(), encoding="utf-8")
        with self.patched_environment(str(environment_root)):
            code, output, errors = self.run_main(
                "--skip-installation", "--package", spec, "--spec-root", flag_root
            )
            self.assertEqual((1, ""), (code, errors))
            self.assertIn("package must be under <spec-root>", output)
            code, output, errors = self.run_main(
                "--overlap-report", "--spec-root", flag_root
            )
            self.assertEqual((0, ""), (code, errors))
            self.assertIn(f"root: {flag_root}", output.splitlines())
        with self.patched_environment(str(environment_root)):
            code, output, errors = self.run_main(
                "--skip-installation", "--package", spec
            )
            self.assertEqual((1, ""), (code, errors))
            self.assertNotIn("package must be under <spec-root>", output)
        with self.patched_environment(str(flag_root)):
            code, output, errors = self.run_main(
                "--skip-installation", "--package", spec
            )
            self.assertEqual((1, ""), (code, errors))
            self.assertIn("package must be under <spec-root>", output)

    def test_package_validators_have_no_root_default(self) -> None:
        package = self.package("Alpha/Queue/a1", [(["a.md"], "Write: edit")])
        for function, arguments in (
            (VALIDATOR.validate_package, (package,)),
            (
                VALIDATOR.build_authority_snapshot,
                (self.root / "spec.md", self.workspace),
            ),
        ):
            with self.subTest(function.__name__):
                with self.assertRaises(TypeError):
                    function(*arguments)

    def test_the_module_runs_without_a_specification_root(self) -> None:
        cases = {
            "help": (["--help"], None),
            "no mode": (["--skip-installation"], "workflow validation passed\n"),
        }
        for name, (arguments, stdout) in cases.items():
            with self.subTest(case=name):
                result = subprocess.run(
                    [sys.executable, str(MODULE_PATH), *arguments],
                    capture_output=True,
                    text=True,
                    check=False,
                    env=without_spec_root(),
                )
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                self.assertEqual("", result.stderr)
                if stdout is not None:
                    self.assertEqual(stdout, result.stdout)


if __name__ == "__main__":
    unittest.main()
