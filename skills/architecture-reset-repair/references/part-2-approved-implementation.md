# Part 2: approved planning and implementation

Enter only after explicit approval of one Part 1 option and scope. Architecture
approval authorizes detailed planning; the completed plan still needs explicit
implementation approval. Revalidate the branch, HEAD, worktree, source facts,
approved baseline, and approval scope. Material evidence invalidating the chosen
option returns to Part 1 before mutation.

## Shared authorities and reset-specific exceptions

Use the shared `references/critique.md` for detailed design, planning, independent
closure, and package validation, then `references/execution.md` for authorized
implementation, task reviews, repairs, audit, artifacts, and handoff. Read each
authority when entering its phase. Use their canonical role contracts with this
skill's model invariant, not platform-fixed adapters. Follow shared
`references/verification.md` for tiered CI execution, evidence reuse, and scoped
feature-branch pushes. Referencing an authority does not authorize invoking an
additional skill without the user's authorization.

Only these reset-specific differences apply:

- Part 1's architecture review and explicit option approval replace critique's
  sanity review and affirmation. Start one fresh design reviewer directly in
  detailed design with the approved option, raw facts, baseline, and approval
  evidence. Do not repeat the sanity review or ask whether to begin design.
  Preserve the Part 1 recommendation and human decision in the existing
  `Sanity Recommendation`, `Sanity Baseline`, and `Human Sanity Decision` fields,
  explaining their architecture-review origin beside the approved decision.
  Map the recommendation to the existing vocabulary and record AFFIRMED or
  OVERRIDDEN truthfully; do not claim an additional sanity review occurred.
- A narrow repair may retain its package only if requirements, criteria,
  boundaries, and verification still describe the approved repair. Record its
  plan and retained repair history in existing artifacts. A restructure,
  replacement, or removal creates a successor `spec.md` in Under_Development,
  citing failed assumptions, baseline, findings, and independently reusable work.
  Archive the superseded predecessor under `references/superseded-packages.md`;
  preserve forensic branches. Abandon/defer makes no product or branch changes.
- Once planning and independent closure finish, apply the shared Queue gates
  for a successor and present the completed plan for explicit implementation
  approval. Queue placement does not grant that approval. A narrow repair
  resumes its existing lifecycle only within the approved plan and repair budget.
- Findings that invalidate the chosen architecture return to Part 1 immediately,
  rather than consuming further local repair attempts. This includes material
  changes to ownership or lifetime, identity or concurrency, security boundaries,
  compatibility or persisted contracts, scope or exclusions, required proof, or
  the rationale for retaining/replacing a mechanism. Preserve work and record
  the new evidence and exact baseline before presenting the renewed decision.

## One independent final audit

Use one fresh auditor on the required model with the canonical implementation-audit contract.
Its broad review covers both architectural soundness and implementation
correctness, including actual owners, siblings, lifecycle, contracts, tests, and
whole-branch composition. Include an architecture conclusion in the existing
review report: `CONTINUE`, `RETURN_TO_PART_1`, or `ABANDON_SELECTED_APPROACH`.
The latter two stop implementation and cleanup for the human architecture
decision; a recommendation to abandon is not authority to discard work.

Do not dispatch a separate final architecture reviewer. In-scope audit defects
use remaining task repair allowances under the execution authority, with
independent repair verification. Architectural invalidation still returns to
Part 1. Preserve task reviews and the later fresh retrospective. Use shared
reports, lifecycle moves, and cleanup, then stop at human handoff; never merge
or run retrospective work in the execution session.
