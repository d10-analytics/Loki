---
name: spec-critique
description: Establish source facts, run a sanity review (proceed recommendations continue automatically; others pause for approval), then consolidate the draft into one approved spec.md with decisions, targeted tasks, source-traceable criteria, and independent closure. Use for drafts under repository-specific Under_Development directories under the specification root or requests to plan or critique a material coding change. Do not use to execute an approved queued specification.
---

# Critique a coding specification

`.agent-workflow/references/critique.md` is the authority for every rule
below; this skill only orders the work and says what to read when. When the
two differ, the authority governs.

## Read at start

- `.agent-workflow/WORKFLOW.md` once, and `.agent-workflow/references/critique.md`
  completely. Skip the execution and retrospective authorities.
- Your own host file only: `references/hosts/claude-code.md` or
  `references/hosts/dsh.md`.
- `.agent-workflow/references/simple-planning.md`, applied during design,
  planning, and closure.
- `references/verification.md`, `references/stop-reporting.md`, and the
  **Core method** in `references/source-exploration.md` for fact gathering.

## Read on event

- Step 4 (user decisions and sanity): `references/critique-user-decisions.md`.
- Step 6 onward (planning and closure): `references/critique-closure.md` and
  `.agent-workflow/references/closure-ledger.md`.
- An active successor package is established:
  `references/superseded-packages.md`.

Role agents carry their contracts in their adapters; give them the generated
context, authority snapshot, mode, and adjudicated findings, not workflow
files.

## Boundaries

Keep one authoritative `spec.md`. Make no product edits, tests, feature branch,
or retained generated views. Queue movement authorizes neither implementation
nor push.

## Sequence

Follow `critique.md`'s **Sequence and human gates**:

1. Resolve the target repository, record the baseline, and require a clean
   worktree.
2. Gather source facts into `spec.md`.
3. Derive the verification matrix from its cited authorities.
4. Apply the target's product status and ask only the questions it leaves open
   (`references/critique-user-decisions.md`), then run the design reviewer's
   sanity phase. A `PROCEED_TO_DESIGN` recommendation continues automatically
   under standing affirmation; every other recommendation pauses for explicit
   human affirmation.
5. Resume the same reviewer for detailed design. Resolve material decisions
   with the human and record each `D-` decision with its rationale. Include
   the reviewer's behavior forks (human-expectation lens): places where the
   draft chose what a user sees, and another reasonable person could expect
   something else.
6. Plan tasks and reconcile the closure preflight
   (`references/critique-closure.md`).
7. Validate the package and generate excerpts and the closure manifest.
8. Run one broad closure review, then bounded repair verification as needed.
9. Pass the pre-queue gates and move the package to the queue automatically
   (**Rebaseline check**).
