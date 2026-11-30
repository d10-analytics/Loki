---
name: spec-retro
description: "Run the fresh-session pre-merge retrospective for a completed specification in repository-specific Awaiting_Retrospective directories under the specification root: independently review the full branch and its composition, reconcile real findings with prior audit claims, correct branch-caused documentation drift, and verify GitHub CI evidence applicable to the final branch. Use only after pipeline completion and human branch review."
---

# Run the pre-merge retrospective

`.agent-workflow/references/retrospective.md` is the authority for every rule
below; this skill orders the work and says what to read when. When the two
differ, the authority governs.

## Read at start

- `~/.agent-workflow/WORKFLOW.md` once (shared orchestrator contract).
- `.agent-workflow/references/retrospective.md` completely. Skip the critique
  and execution authorities unless an authorized repair needs them.
- Your own host file only: `references/hosts/claude-code.md` or
  `references/hosts/dsh.md`.
- `references/verification.md`, `references/stop-reporting.md`, and the
  **Core method** in `references/source-exploration.md`.
- Applicable repository instructions.

## Read on event

- Implementation findings need an authorized repair, or a repair is resumed:
  `references/repair-review.md`.
- `merge_summary.md` needs rewriting: `references/merge-summary.md`.
- An active successor package is established:
  `references/superseded-packages.md`.
- The branch is behind `origin/<base>`, or the final check finds a conflict:
  `merge-conflict-repair` (Preflight, Diagnose, Classify, Material stop,
  Repair). Invoking this skill already authorizes it for this branch's
  synchronization; do not ask.

The `spec-retro` role carries its contract and the branch-review playbook in
its adapter. Navigation must not reveal withheld specifications, audit
conclusions, or materials during the cold phase.

## Sequence

1. Require the completed package, feature branch, approved baseline, and human
   material inventory.
2. Bring the branch current: fetch the live `origin/<base>` and merge it into
   the feature branch (even when it merges cleanly), resolving conflicts via
   `merge-conflict-repair` and pausing for the owner on material ones. Record
   the synced base; the cold review scopes to it.
3. Start one fresh `spec-retro` agent with raw branch evidence only; persist its
   cold verdict, reviewed identities, and findings in `retrospective.md` before
   any disclosure or repair pause.
4. Implementation findings pause before documentation or final verification;
   production/test repair needs explicit human authorization and independent
   review.
5. Resume the same agent with the specification and audit conclusions for
   reconciliation and branch-caused documentation fixes.
6. Verify terminal GitHub evidence applicable to final `HEAD`, reusing
   qualifying results; write the retrospective; clean only authorized
   artifacts, never declared attachments; before `READY`, run the no-write `git merge-tree` check against
   the live `origin/<base>` and return to step 2 on a conflict; move to `Done`
   only on `READY`. Feature-branch pushes follow the
   verification policy; never merge, force-push, or push to the default branch
   without explicit human authority.
