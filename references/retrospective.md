# Retrospective authority

Read this authority only in a fresh pre-merge retrospective after pipeline
completion and human branch review.

Intake is `<spec-root>/<repository>/Awaiting_Retrospective/<feature>/`;
resolve storage and legacy intake using the shared router. Blocked or interrupted
retrospectives retain their checkpoint there.

Require the feature branch, a worktree clean enough to isolate documentation
changes, `spec.md`, `review_report.md`, `merge_summary.md`, and the human
material inventory. Stop on `main` or missing core files; missing material
does not suppress independent review but prevents `READY`.

## Base synchronization

Before the cold review, bring the feature branch current with the live remote
default branch so the SHA reviewed and tested is the SHA the owner merges.
Invoking this retrospective authorizes `git-fix-conflicts` for this
branch's synchronization only (`WORKFLOW.md` **Skill authorization gate**,
standing authorization); ask for nothing further. Relay that scope to every
worker and reviewer the skill dispatches.

1. Run the skill's **Preflight** in the branch's checkout (clean tree, `git
   fetch origin <head> <base>`, local head equal to or fast-forwardable to
   `origin/<head>`). Stop on a dirty, ahead, or diverged head.
2. If `origin/<base>` is already an ancestor of `HEAD`, no merge is needed;
   record the SHA as the synced base and continue.
3. Otherwise merge `origin/<base>` into the branch with the skill's
   **Diagnose**, **Classify**, **Material stop**, and **Repair** sections,
   including a clean textual merge: make the merge commit even when no path
   conflicts, because combined behavior is what CI must test. Skip its
   **Verification and package record** and **Report** sections: this
   retrospective owns CI evidence and the record. A material conflict pauses
   the retrospective under the skill's decision-pause contract before any cold
   review starts; resume this step on the owner's direction. Its "fresh
   retrospective" note does not apply, because this is that retrospective.
4. The merge changes final `HEAD`. Earlier CI evidence covers it only under
   `verification.md` **Evidence reuse**; assess affected lanes there.
5. Hold the previous head, merged `origin/<base>` SHA (the synced base), merge
   SHA, resolved paths with their pattern or owner direction, and the
   skill's reviewer verdict. Write them as a `### Base synchronization`
   subsection of `## Final status and exact-HEAD evidence` with the cold
   checkpoint (add no new `##` section).

Give the cold reviewer the synced base for its scope (`branch-review.md`
**Scope and branch identity**), not the raw baseline. Conflict-resolution
changes are branch-authored and in scope for review.

## Independent branch review

Apply `WORKFLOW.md`'s native delegation/waiting policy, your host file's
dispatch mechanics (`references/hosts/`), and the source-exploration Core
method. Retain the two-phase reviewer's identity across both phases. Wait for
terminal results without
duplicate investigation or progress polling between the shared intervals.
Scratch navigation does not permit branch writes
or reading withheld conclusions. Record any replacement's phase and exposure.

Use the approved baseline as the outer boundary; it must be an ancestor of
`HEAD`. Inspect `git log <baseline>..HEAD` and `git diff <baseline>...HEAD`,
substituting the synced base recorded by **Base synchronization** for
`<baseline>` in both; another base is valid only for an explicitly declared
stacked dependency.

Before supplying specification or audit conclusions, start one fresh
`spec-retro` agent in its cold branch-review phase with
`references/branch-review.md`, baseline, final `HEAD`,
repository instructions, changed-file inventory, and source. It reviews every
changed production, test, documentation, build, packaging, and CI file plus
whole-branch composition, always with one final composition pass. Scale to
disjoint clusters above roughly 15 files / 500 lines / 3 ownership clusters,
or a smaller high-risk composition boundary.

Start this agent without inherited conversation history; a full-history fork
would disclose the conclusions being withheld. Send phase 2 to that same agent
only after the checkpoint write, as your host file describes.
Before supplying phase 2, requesting repair authority, or handing off the
session, persist the cold result in `retrospective.md` with
`Retrospective contract: current` and the applicable `Status:`. Under
`## Final status and exact-HEAD evidence`, record phase `COLD_REVIEW_COMPLETE`,
reviewed baseline/HEAD, reviewer identity, and the exact cold verdict. Under
`## Merge-gating findings and resolutions`, retain every cold finding with
its evidence, or one concise no-findings statement beside the cold verdict.
Use `UNKNOWN / ENVIRONMENT-LIMITED` until subsequent gates finish, or
`IMPLEMENTATION FINDINGS` when applicable; cold PASS alone is never READY.

The orchestrator owns this checkpoint write; the cold reviewer stays read-only.
Write the checkpoint before exposing conclusions to that reviewer. Resume from
it, preserving original findings and reviewed identities alongside later
resolutions; do not reconstruct cold conclusions from the audit or claim a
new cold review after exposure. If interrupted before a terminal cold verdict,
record `COLD_REVIEW_INCOMPLETE`, partial findings and remaining scope. Complete
or explicitly restart independent cold review before phase 2. Do not create a
separate permanent branch-review report.

Findings follow `references/branch-review.md` **Findings**: only issues meeting
the shared **Gating threshold** gate merge, unless the human explicitly accepts
a documented deferral. File nonblocking observations; they never hold the
package out of `READY`.

On implementation findings record `IMPLEMENTATION FINDINGS` and stop before
documentation or final verification; present remediations separately.
Production/test repairs require explicit human authorization, then the
implementer plus independent `REPAIR_VERIFICATION` loop. That verification
checks the retained findings across their affected clusters and the final
composition they touch; it is not a new discovery pass, and the finding set
stays closed. Follow `references/repair-review.md` for finding dispositions,
three total cycles, interruption accounting, observation routing, and scoped
repair verification. Keep that state in the existing retrospective record; an
approval to repair does not silently replenish an exhausted budget.

## Reconciliation and documentation

After implementation/test findings clear, resume the same retrospective agent
with the specification, audit conclusions, materials, and recorded cold findings.
Documentation/material findings remain actionable in this phase. The agent reconciles actual
findings with qualified audit claims, post-audit changes, triggers,
error/fallback paths, and conflicting criteria. Do not restate criteria,
narrate clean commits, emit empty findings sections, create routine
advisories, inventory already-accurate docs, or record generic process
lessons.

Correct only user/integrator, architecture, protocol, schema, deployment, or
testing documentation that meets the documentation line of **Gating
threshold**: the branch makes it false, or adds such a contract with no
documentation. Make each correction once, in this phase, without a
re-review loop. File documentation that could be clearer or more complete as an
observation; exclude unrelated drift, stylistic cleanup, and project-pattern
files. Commit documentation separately with a `Docs:`
subject. Write and check `Docs:` commits as `references/documentation-style.md`
states. Rewrite affected `merge_summary.md` paragraphs in place when final
behavior changes; never append retrospective evidence or materials state.

## Final gate and record

Apply `references/verification.md`: reuse qualifying GitHub results, assess the
effect of retrospective changes, and dispatch missing or invalidated checks.
Ordinary feature-branch pushes needed for authorized work are pre-authorized.
Use `AWAITING CI RESULT` while required results are pending; reserve `AWAITING
PUSH AUTHORIZATION` for pushes outside that standing authority. Never merge.
The existing exact-HEAD evidence section identifies final HEAD and tested SHAs,
including any justified evidence reuse; it does not demand a duplicate run.

Immediately before writing `Status: READY` and moving the package, fetch and
run `git merge-tree --write-tree --name-only origin/<base> HEAD`, which writes
nothing. A clean result keeps `READY`; record the `origin/<base>` SHA checked.
A conflict means the base moved during the retrospective: do not write
`READY`; return to **Base synchronization**, review the new resolution as a
repair under `references/repair-review.md`, and refresh affected checks.

Also before writing `Status: READY`, fetch `origin <head>` and require `git
rev-parse HEAD` to equal `git rev-parse origin/<head>`, so a pull request holds
every local commit; reused CI evidence does not show that. If the local branch
is only ahead, push under `verification.md` **Feature-branch pushes** and check
again. If it has diverged or the push fails, do not write `READY`. Record the
matching SHA.

Write `retrospective.md` with `Retrospective contract: current` and only
applicable sections, in order: Final status and exact-HEAD evidence;
Merge-gating findings and resolutions; Documentation and material changes;
Unresolved follow-up prompts. Allowed states are `READY`, `IMPLEMENTATION
FINDINGS`, `DOCUMENTATION OR MATERIALS INCOMPLETE`, `UNKNOWN /
ENVIRONMENT-LIMITED`, `AWAITING PUSH AUTHORIZATION`, and `AWAITING CI RESULT`.
Clean verified loose artifacts only after terminal evidence, retaining
`spec.md`, `review_report.md`, `merge_summary.md`, optional
`materials_needed.md`, `retrospective.md`, and the declared `attachments/`
folder (**Package attachments**). During a user-invoked
retrospective this cleanup sweep is the owner's standing authorization once
exact targets are verified: remove stale queue/pipeline copies and
non-permanent `Awaiting_Retrospective`/`Done` artifacts. It supersedes general
historical-artifact preservation guidance.

### Package attachments

Mockups, proofs, and similar ancillary files that must stay with the package
live in its `attachments/` subdirectory, never loose beside `spec.md` and never
in `Reference`. The package's `## Package attachments` section in `spec.md`
declares each file as ``- `attachments/<path>` — <purpose>``. The cleanup
sweep never removes a declared attachment or moves it out of the package. From
`Awaiting_Retrospective` onward the validator rejects an undeclared file there,
a declared file that is missing, a declaration with no purpose, and an absolute,
`..`, or bare `attachments/` path. An attachment is evidence for this package; durable product
reference material still belongs in `<repository>/Reference`. Add or declare
attachments only on the owner's direction; the retrospective never creates one.

Only after `Status: READY`, validate the permanent package and move it to
`<spec-root>/<repository>/Done/<feature>/`, preserving any grouping path.
Never overwrite an occupied destination; verify source absence and validate the
Done package. Other statuses remain in `Awaiting_Retrospective`. Cleanup of
stale Queue/In_Progress and execution copies requires matching repository, complete feature path,
and reconciled content; preserve differing copies for collision resolution.
This movement does not authorize merging or pushing.
