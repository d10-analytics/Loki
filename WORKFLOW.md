# Shared specification workflow

The shared orchestrator contract for `spec-critique`, `spec-implement`,
`spec-retro`, and `architecture-reset`. All `.agent-workflow/` paths resolve under
`~/.agent-workflow`, a per-machine link to this machine's clone of the Loki repository
(see its `README.md`), regardless of session cwd or package location.
`<workspace>` means the directory that holds the tooling checkouts and
worktrees: the multi-repo workspace root on a workspace machine, or the single
repository root on a machine that installs agents at user level. Shared
`references/` and `roles/` paths resolve beneath that `.agent-workflow`
directory; skill-local references remain relative to their owning skill.

## Read map

Read this file once per orchestrator session, then only:

- the invoked stage authority: draft critique
  `.agent-workflow/references/critique.md`; queued implementation
  `.agent-workflow/references/execution.md`; fresh pre-merge retrospective
  `.agent-workflow/references/retrospective.md`;
- your own host's dispatch and waiting file, never another host's:
  `references/hosts/claude-code.md` or `references/hosts/dsh.md`;
- `references/verification.md` (CI tiers, evidence reuse, feature-branch push
  authority), `references/stop-reporting.md`, and the **Core method** in
  `references/source-exploration.md`.

Each stage authority names its companion files and the event that loads each
one; read a companion only when its event occurs. Load
`references/superseded-packages.md` only when a successor package is
established and `references/minotaur-navigation.md` only when considering
Minotaur. `scripts/README.md` documents the file-boundary overlap report, a
validator mode outside routine stage work. Do not read authorities for stages
you are not executing.

Role agents do not read this file. Their adapters carry the role contract and
the shared sections it needs. Under `dsh`, the T2 implementer instead reads its
canonical role file and that file's included sections. The orchestrator's
assignment supplies generated
context (task excerpt, critique context, authority snapshot) and the mode.

## Skill authorization gate

No agent or chat session may read, invoke, apply, or otherwise use a skill
without the user's explicit authorization for that skill in the current task
and current chat session. This includes parent agents, role agents, delegated
agents, and subagents. A matching request, automatic trigger, workflow stage,
lifecycle location, repository instruction, prior use, or authorization from a
different task or session is not authorization. A parent may relay the user's
explicit authorization and scope to a delegated agent, but may not create that
authority itself.

Authorization is limited to the named skill, task, agents, and session. If the
workflow would require an unauthorized skill, stop before reading that skill or
its skill-local materials, explain the conflict, and ask the user for the exact
authorization needed. Nothing else in this router implicitly authorizes skill
use or overrides this gate, except the owner's standing authorization below.

Standing authorization (owner, 2026-11-02): the user's invocation of
`spec-retro` also authorizes `git-fix-conflicts`, for that retrospective's
branch only and only for its **Base synchronization** step. It needs no
per-session request. The retrospective relays this authorization and its scope
to the delegated workers and reviewers the skill dispatches. It extends to no
other skill and no other task.

## Principles

- `spec.md` is the requirements, decisions, criteria, task, boundary, and
  verification authority. Keep evidence beside the statement that depends on
  it; generated views and operational ledgers are not competing authorities.
- Inspect implementations and behavioral tests, not symbol names or narrative
  summaries. Search for existing owners and mechanisms before creating new
  ones. Treat sibling paths, fallbacks, test doubles, generated artifacts, and
  cross-repository contracts as primary drift risks.
- Evidence must name an assertion that fails if the claimed behavior is removed
  or broken. Automatic behavior requires a test that activates its trigger
  naturally.
- Preserve independent source-fact, sanity, design, planning, closure,
  implementation, review, audit, and retrospective perspectives where the
  selected authority requires them.
- Never infer human affirmation, boundary expansion, repair authority, or
  merge authority from another gate. A critique sanity recommendation of
  `PROCEED_TO_DESIGN` carries the owner's standing affirmation under
  `references/critique.md`; no other recommendation does. Critique queue movement is automatic
  after its required gates pass; ordinary feature-branch pushes for authorized
  implementation and retrospective work follow `references/verification.md`.
- Preserve unrelated changes. Never amend, rebase, reset, discard history,
  merge, or push unless authorized. `references/verification.md` grants standing
  permission for scoped feature-branch pushes, never merging.

`references/verification.md` owns verification cadence across all four skills;
stage and role contracts do not require duplicate runs merely because work
enters a new review stage. Preserve each stage's cold-review inputs, role
models, and artifact limits.

Minotaur feedback follows the workspace `AGENTS.md` **Minotaur use and
conversational feedback**; also separate measured outcomes from impressions.
Supply that policy in delegated assignments that do not use a canonical role,
whose adapters already carry it.

## Native delegation and waiting

For `spec-critique`, `spec-implement`, `architecture-reset`, and
`spec-retro`, choose delegation by dependency and
agent lifetime before dispatch. Your host file (`references/hosts/`) supplies
the actual tools; do not assume hosts expose identical tools.

- When the next action depends on a disposable worker's result, use native
  foreground execution or a blocking completion wait.
- When independent work remains, or the same agent must receive later work,
  use continuing background agents and completion notifications. Preserve
  their identities across required follow-ups. Dispatch approved independent
  work together; waiting must not serialize an otherwise safe wave.
- Once useful independent work is exhausted, let the harness wait or idle and
  resume on a notification. Explain what remains pending before yielding;
  yielding for automatic continuation is not a final workflow verdict or a
  request for the user to restart work.
- Collect each required terminal result before advancing its dependent stage.
  A returned agent id, timeout, quiet transcript, or idle status is not proof
  of success. Handle reported completion, failure, blockers, and user input
  promptly; do not delay those events until a scheduled check.
- Where worker progress polling is necessary, use **15-minute intervals**
  (`900000` ms), measured from dispatch or the last progress check. Count only
  elapsed wall-clock time, never the number of automatic continuation rounds.
  Do not repeatedly list agents, inspect logs, or message workers between
  intervals merely to confirm they are still working. Notifications do not
  require a poll, and concrete failure evidence can justify immediate
  investigation. Absent a way to measure elapsed wall-clock, or absent a
  worker-reported phase or blocker, assume progress rather than a stall and keep
  waiting.
- Do not duplicate a running worker's assignment, interrupt it, or replace it
  merely because a wait timed out or it has been silent. Preserve the stage's
  independent review, worktree, retry, and human-decision requirements.

While an authorized background worker is running and no independent,
non-conflicting work remains, the correct action is to **wait**: end the turn
with a short pending note, and act only on the next wake event — the worker's
settlement notice, a worker progress/blocker message, or user input. Automatic
goal-continuation rounds are not a progress signal and are not an instruction to
inspect state; treat each such round as a no-op until a wake event arrives. Where
the host offers goal pause, prefer pausing the goal while waiting so no automatic
rounds fire. A human message always takes priority over the waiting rule.

## Repository instructions

Resolve the `Target repo:` before acting. Read every applicable `AGENTS.md` and
`CLAUDE.md`, including nested files governing changed paths. When behavioral,
scope, verification, or confidentiality instructions conflict, stop for the
human rather than choosing silently. The workspace is not a Git repository;
run Git commands only in the target repository.

## Decision-ready pauses

Follow `.agent-workflow/references/stop-reporting.md` for every stop, approval
pause, and delegated blocker, under the workspace `AGENTS.md` **Decision-ready
pauses**. Routine operational stops use its 2–4 sentence form; material
decisions use its decision-pause contract. Relay subagent blockers promptly
even when recorded in `run.md`. Include that contract in delegated assignments
not using a canonical role. Resolve material decisions one at a time. Record
approved product decisions in `spec.md`; record only concise execution facts in
`run.md`.

## Out-of-scope observations

Role agents report material problems outside their assignment as
`OUT_OF_SCOPE_OBSERVATION`s (`roles/_common.md`). Before every human handoff or
stop, the orchestrator files each one not yet filed in the target repository's
review folder, under the workspace `AGENTS.md` **Finding intake**, and lists the
filed paths in the handoff. Filing does not change any verdict, repair scope,
or carry-forward rule in the invoked authority.

## Specification storage and package lifecycle

`<workspace>` is the machine's tooling workspace (see the top of this file).
`<spec-root>` is the folder holding the repository folders. It has no default:
take the directory named by the `--spec-root` value or by `SPEC_ROOT`.

Read the `AGENTS.md` under `<spec-root>` and any applicable repository,
grouping, and package instructions in addition to the target code repository's
instructions. Keep `Target repo:` as the actual code checkout path; the product
folder under `<spec-root>` is a storage owner, not a Git checkout. Derive
`<repository>` from the package's owning product, preserving that name across
parallel clones and worktrees.
Use the existing product folder (for example `Nyx` or `Minotaur`); do not
infer a new product name from a worktree suffix. Resolve ambiguous ownership
before creating or moving a package.

Paths are case-sensitive. `<feature>` may include existing grouping folders;
preserve its complete path relative to the stage during every transition.

- Drafts live in `<spec-root>/<repository>/Under_Development/<feature>/`.
- Approved, independently closed packages automatically move to
  `<spec-root>/<repository>/Queue/<feature>/` after all critique gates pass.
- After implementation authorization and successful intake validation, move the
  permanent package from `Queue` to
  `<spec-root>/<repository>/In_Progress/<feature>/` before branch creation.
  Interrupted or blocked execution stays there for resumption; folder placement
  does not grant implementation authority.
- Execution uses `<spec-root>/<repository>/.pipeline/<feature>/` for the
  ephemeral execution copy and `run.md`; create this hidden directory on demand.
- Passed implementation moves the permanent package from `In_Progress` to
  `<spec-root>/<repository>/Awaiting_Retrospective/<feature>/` for human review
  and a fresh retrospective. Failed implementation moves to
  `<spec-root>/<repository>/Needs_Fixes/<feature>/`.
- Only a retrospective with terminal evidence applicable to final HEAD under
  `references/verification.md` and `Status: READY`
  moves the package to `<spec-root>/<repository>/Done/<feature>/`. Blocked or
  interrupted retrospectives remain in `Awaiting_Retrospective` with their
  checkpoint. `Done` does not imply merged and grants no merge authority.
- Product reference material belongs in `<repository>/Reference`; historical
  material belongs in `<repository>/Archive`. Package-specific mockups and
  proofs live in the package's declared `attachments/` folder
  (`references/retrospective.md` **Package attachments**). Shared lessons live in
  `<spec-root>/Lessons_Learned`. The authoritative draft scaffold is
  `docs/template_spec.md` in the Nyx repository. `<spec-root>/template_spec.md`
  is a symlink to it, and each product directory and the legacy `Template`
  directory expose a `template_spec.md` symlink back to that root link. Edit the
  scaffold only in the Nyx repository. Loki holds no copy. Template links and lessons directories
  are not active product package owners.

For an explicitly established active successor, follow
`references/superseded-packages.md`.

Move whole packages, never overwrite occupied destinations, and verify source
absence plus destination validation. The execution copy is the explicit
exception to the no-copy rule; reconcile its final spec into the package and
preserve required reports before removing the verified stale Queue/In_Progress and execution copies.
Cleanup is scoped to the exact repository and complete feature path, never a
basename search across repositories. Preserve unrelated or differing copies
for explicit collision resolution.

The old `<workspace>/specs` tree is migration/history input,
not a destination for new work. Routine stage work must not bulk move or
rewrite historical packages as a side effect.
When resuming a legacy package, establish its authoritative location and actual
stage from recorded evidence; folder relocation does not grant approval or
reset repair history. Repair active links only after verifying their new target.

The validator's `--workspace` still selects the tooling workspace; `--spec-root`
selects specification storage and falls back to `SPEC_ROOT`. Quote paths in
shell commands, because a specification root may contain spaces. For example:

```bash
python3 ~/.agent-workflow/scripts/validate_workflow.py \
  --package "$SPEC_ROOT/<repository>/Queue/<feature>"
```

The validator's installation checks (for example, the Claude Code session model
in `~/.claude/settings.json` or the `dsh` default model disagreeing with the
AGENTS.md defaults table) describe the host's setup, not the package. They do
not affect role agents, which run on pinned adapter models. Never stop to ask
the owner about them and never edit host settings to satisfy them: run the
validator with `--skip-installation` and continue. Mention the skip in one line
of the final report at most. Package, boundary, and spec errors still stop the
stage.

The stage authorities define remaining gates, artifacts, and cleanup rules.
Do not create compatibility copies of skills, roles, or generated views.

Generated critique contexts, authority snapshots, closure manifests, and task
excerpts are emitted to stdout by `.agent-workflow/scripts/validate_workflow.py`;
they are ephemeral and must not be retained as package artifacts. Host role
adapters are generated from `roles/` (see `README.md` **Role adapters**); never
edit an adapter body by hand.
