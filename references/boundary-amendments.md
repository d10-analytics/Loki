# Boundary amendments

Companion to `references/execution.md` for the orchestrator, and the contract a
task reviewer applies when a task carries a granted amendment.

File tables are planned file boundaries with verified orchestrator amendments.
They remain binding on implementing and reviewing agents until an amendment is
approved and delivered. An agent requests the exact added/removed files and
proposed edits or ownership transfer, affected task/criterion IDs, concrete
trigger and observable consequence, source evidence, viable in-boundary
alternative, known overlaps, and required behavioral proof. Pause the affected
mutation; continue safe investigation and independent in-boundary work. Never
edit first and seek retrospective approval.

If an out-of-boundary edit already exists, stop affected mutation, report the
violation and exact diff, and preserve it without integrating or treating it as
approved work. Do not automatically revert or discard edits. The orchestrator
independently assesses any prospective amendment under the checks below and
records the violation separately; later authorization does not erase it. Resume
only after the disposition of the existing diff, future ownership, and required
independent review are explicit. Escalate exclusions or scope changes to the
human under the same rules as any other request.

The orchestrator may authorize necessary file additions and scope-preserving
reassignment between tasks within the approved package and target repository.
It must independently inspect relevant implementation, callers, siblings, and
tests rather than approve solely from the requesting agent's explanation. Verify:

- Necessity: the concrete behavior or required proof needs this change; consider
  an existing owner or in-boundary solution before expanding the file inventory.
- Fit: the change completes approved requirements without new product behavior,
  changed acceptance criteria, relaxed guarantees, or materially different
  architecture. File omissions are amendable; explicit exclusions such as no
  protocol change, no production change, or an excluded repository are binding.
- Ownership: inspect current task assignments and worktree state for overlapping
  files and shared contracts, fixtures, generated artifacts, or abstractions.
  For reassignment, coordinate affected agents and safely pause/settle overlapping
  writes before transferring responsibility. Preserve existing edits and commits,
  name one owner for each changed concern, and serialize coupled work; never
  grant competing write authority or silently discard another agent's work.
- Proof: allocate behavioral assertions, sibling/integration checks, and
  independent review for the changed behavior and every transferred obligation.
  Reassignment must leave no criterion or verification requirement unowned.

Before dependent work resumes, update the authoritative `spec.md` File Boundaries
table, affected task ownership/dependencies, and verification assignments. Keep
the permanent package and execution spec consistent. Record the exact old/new
allocation, inspected source/commit evidence, four-check rationale, decision,
and affected agents in `run.md`; retain this compact amendment evidence in
`review_report.md` before ledger cleanup. Regenerate affected task excerpts,
validate the amended package and any revised waves, and deliver the revised
contracts to affected implementers and reviewers before authorizing writes.
Reviewers assess both the approval evidence and the result against the revised
boundaries; final audit still checks all amendments and cross-task composition.

If any check fails, deny or narrow the amendment. New product scope, requirement
or acceptance changes, weakened guarantees, materially different architecture,
explicit-exclusion changes, and work outside the authorized repository require
the human decision/return-to-critique route. If necessity or fit is uncertain,
continue read-only investigation before requesting the exact unresolved decision.
Do not ask the human merely because a necessary file was omitted or ownership
must move between tasks when all four checks pass.

An amendment grants no additional repair attempt, new broad review, or lifecycle
authority. Carry consumed findings/reservations with reassigned work; moving a
failed obligation to another task must not borrow that task's unused budget.
If the applicable repair allowance is exhausted, follow the task repair ceiling
(`references/execution-repair.md`)
instead of using a boundary amendment to authorize another attempt. A specific
human-imposed boundary or repair scope remains controlling unless the human
explicitly permits its amendment.
