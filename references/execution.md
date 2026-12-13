# Execution authority

Read this authority when starting an approved package from
`<spec-root>/<repository>/Queue/` or resuming authorized execution from
`<spec-root>/<repository>/In_Progress/`.

Read these companion files when their event occurs, not at intake:

- `references/boundary-amendments.md`: an agent requests a boundary change or
  an out-of-boundary edit is found.
- `references/execution-repair.md`: before adjudicating a task finding into a
  repair (failure classification, fixer escalation, task repair ceiling).
- `references/execution-audit.md`: when every task is integrated (final audit,
  reports, and handoff).

## Intake and scheduling

Validate the queued package and resolve repository instructions. Read the
checkout state (`references/checkout-state.md`) once validation passes and
find the package's entry; a package whose `Branch:` is `not applicable`
follows its own non-Git route instead. The entry's target must be a clone
whose main worktree is clean and on the remote default branch, and whose
repository group's remote check is `live`. Its local default branch must have
no commits the live remote head lacks: `local_default.vs_remote` has basis
`live` and relation `equal` or `behind`; `ahead` or `diverged` stops. The
feature branch starts at the exact `Baseline:` commit, never at the clone's
`HEAD`, its default branch, or the live head. That commit must be in the
clone's own object store and on the remote default branch's history: the
entry's `baseline` is declared, and its drift has basis `live`, relation
`equal` or `behind`, and no `objects_from`; with relation `equal`, the
clone's `verdict_base` also has no `objects_from`, because a sibling may lend
a baseline that is the verdict base. When the drift has relation `differs`,
`unknown` or `absent`, a basis other than `live`, or `objects_from`, when the
clone's `verdict_base` has `objects_from`, or when `vs_remote` is null or has
relation `differs` or `unknown`, run one plain `git fetch origin` in the
clone, which updates only remote-tracking refs and objects, and read checkout
state again. Stop if any check fails with none of these triggers, or still
fails after the fetch. Intake never fast-forwards, resets, or moves a local branch. Record the
baseline SHA, the live head SHA, and the drift's `behind` count in `run.md`
as information for later base integration; drift is neither a stop nor a
rebaseline trigger. Stop for collision resolution when the same document
shows a branch named by `Branch:` in any clone of that repository group, when
that name's `package_branches` remote state is not `absent`, when any
worktree is registered at the planned worktree path, or when that folder
exists.

The user's invocation of `spec-implement` for a package is the implementation
authorization. It covers moving the package, creating the feature branch, task
branches and worktrees, commits, feature-branch pushes and CI dispatch. Do not
ask for any of these again. It overrides any earlier note that the package was
not yet authorized. It does not cover merging or changes outside the approved
package. Record it in `run.md`, then move the whole permanent package to
`<spec-root>/<repository>/In_Progress/<feature>/`. Preserve
its grouping path, reject an occupied destination, and verify source absence and
destination validation before creating the feature branch
(**Branches and worktrees**) and an execution copy under
`<spec-root>/<repository>/.pipeline/<feature>/` containing only `spec.md` and `run.md`.

Resume interrupted or blocked execution in `In_Progress`: validate the package,
confirm the recorded implementation authorization, branch/worktree identities
(each recorded worktree appears in fresh checkout state,
`references/checkout-state.md`, at its recorded path with `status` `ok` and
its recorded branch checked out),
approved baseline, and retained execution/repair history before continuing.
Compare the existing branch against its recorded state. Reuse the matching `.pipeline`
copy and `run.md`; do not recreate branches, overwrite execution evidence, or reset
review cycles. If a prior move completed but initialization did not, create only
the missing execution state after verification. Preserve differing copies for
collision resolution. Interruption alone does not move work to `Needs_Fixes`.
Legacy active work still in `Queue` moves to `In_Progress` only when explicitly
resumed and its authorization and matching execution state have been verified;
do not bulk migrate packages.

Generate each task contract with `validate_workflow.py --package <package>
--task TNN`. An absent referenced ID is a validation failure; task agents do not
open the full specification as a normal fallback. Before dispatch, describe
proposed waves in an ephemeral comma-separated file and validate `--waves`.

Use `references/source-exploration.md`'s core method for actual source reads.
Task excerpts and diffs select starting points; behavior and acceptance criteria
determine expansion into dependencies, consumers, and necessary unchanged source.

Use `task-implementer -> task-reviewer` for low/standard risk. Use the same
independent reviewer in adversarial mode for persistence/migration,
concurrency/lifecycle, security/authorization, cross-repository protocols,
automatic triggers, complex error envelopes, test infrastructure, or a model
assumption needing a cold challenge. The reviewer first reviews cold and may
add only missing behavioral tests as separate commits in the same task
worktree; it never changes production code. Documentation-only and bounded
test-only tasks omit irrelevant work but retain independent review.

Follow `references/repair-review.md` for one broad task review followed by at
most two repair/verification rounds: adjudicate findings, reserve each repair
round, and assign scoped `REPAIR_VERIFICATION`. Retain legacy cycle numbering
(initial review = cycle 1; repair rounds = cycles 2 and 3) and consumed history.
Once the broad review is complete and its findings are adjudicated, freeze the
task finding set. A repair round may address only accepted unresolved IDs from
that set. Its verifier may return only finding-specific resolution evidence; it
must not discover, create, or adjudicate another task finding. A regression
caused by the repair is evidence that the causally related retained finding is
still unresolved, not a new finding or a new repair scope. An unrelated issue
noticed during scoped verification is outside that assignment: record it once as
an `OUT_OF_SCOPE_OBSERVATION` under `references/repair-review.md`, but do not
investigate it, fail the scoped verification because of it, or add it to the
task repair loop. File every observation. Supply only `GATING` observations to
the final audit, which assesses them independently within its broad review.
The original implementation authorization under this authority includes these
two repair rounds; the shared repair reference supplies mechanics, not an
independent grant of authority.
Preserve commits and add fix commits. Use `run.md` as
the only operational ledger; do not create per-role handoffs. Read retained
cycle state before every repair/resume; interruptions do not grant a new cycle.

### Branches and worktrees

The feature branch is the package's `Branch:` value, created at intake in the
`Target repo:` checkout. That checkout holds the feature branch for the run and
is the integration checkout: reviewed task commits are integrated there.

- A task branch, when a task has one (every task in a parallel wave does), is
  the feature branch name plus `-` and the lowercase task ID, created from the
  feature branch.
- Location: every linked worktree (task branches, detached audit checkouts,
  and any other) goes in `<parent of Target repo>/<name>-worktrees/`, where
  `<name>` is the last segment of the `origin` URL without `.git`; all clones
  of one remote share it. Never create a worktree inside a checkout, in a
  hidden folder, or in a per-package folder.
- Folder name: the checked-out branch with each `/` replaced by `-`. A
  detached worktree uses the feature branch's folder name plus `-<purpose>`.
- An occupied folder or an existing branch with the planned name stops the run
  for collision resolution; never reuse, overwrite, or delete it.
- Record every checkout path and branch in `run.md`. A resumed run uses its
  recorded checkouts and keeps the conventions it recorded, even when they
  predate this subsection; never move an existing worktree to match this rule.
  Removing worktrees and branches after merge belongs to `git-cleanup`.
- A `Branch: not applicable — <reason>` package has no feature branch: create
  no feature, task or worktree branch; it runs only through the non-Git route
  its owner approved and its spec maps, recorded in `run.md`.

### Task waves

Tasks run concurrently only in isolated worktrees and task branches
(**Branches and worktrees**) when
dependencies are satisfied, all production/test boundaries are disjoint, and
they share no schema, generated artifact, fixture, manifest, abstraction, or
consumer/provider contract. Integrate reviewed commits in deterministic task
order, then run integration-focused checks. A conflict or hidden coupling ends
the wave and returns remaining work to sequential execution.

## Delegation during execution

Apply `WORKFLOW.md`'s **Native delegation and waiting** section to task
implementation, independent review, repairs, and final audit, with your host
file's dispatch mechanics (`references/hosts/`). Preserve agent or session
identities for required follow-ups.

On every host, implementation runs (and bounded repair implementations) are
the T2 `task-implementer` (AGENTS.md **Model tiering**). Under Claude Code it
is the adapter. Under `dsh` it is the T2 `dsh` route, run as a `dsh` subagent.
Dispatch it per your host file. If it cannot be dispatched, report the blocker
and wait (AGENTS.md **Fallbacks**). Independent review runs as the T2
`task-reviewer` adapter, a headless Claude Code run under `dsh`. Repair
verification follows the reviewer's adapter. The final audit is the T3
`implementation-audit` adapter.

Dispatch each approved independent wave before waiting. Continue useful
independent orchestration, then rely on completion notifications or the
native blocking wait. Do not launch and await workers one by one when the
wave is approved to run concurrently, poll each worker in a tight loop, or
repeat a worker's investigation to fill the waiting period.

Start a task's reviewer only after its implementation result is available;
integrate only reviewed work in the prescribed order, and start final audit
only after its prerequisites finish. Retain independent reviewer identities
and their cold-review requirements. Report delivered blockers promptly and
record concise outcomes in `run.md`. Pending results do not authorize a
successful handoff, integration, or replacement worker. Necessary progress
checks follow the shared 15-minute interval; notifications are handled as
they arrive.

## Verification

Follow `references/verification.md` for tiered CI execution, focused local feedback,
integration cadence, evidence reuse, and ordinary feature-branch pushes. The
specification matrix defines feature-specific coverage; repository instructions
and CI files remain command authorities subject to that shared runner policy.
Final audit verifies qualifying evidence rather than automatically rerunning it.
