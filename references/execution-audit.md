# Final audit and handoff

Companion to `references/execution.md`, read when every task is integrated.

Assign `BROAD_REVIEW` for one independent whole-branch audit for every material
production, test, infrastructure, protocol, or architecture change. Verify every criterion,
anti-requirement, final boundary and amendment, trigger, fallback/error path,
and reviewer-added test with failing-capable assertions. Always assess
branch-introduced duplication and reuse; run a repo-wide scan only for a
plausible invariant-bearing cluster or a newly introduced shared mechanism.

Report as audit findings only issues meeting `references/repair-review.md`
**Gating threshold**; report material nonblocking issues as observations for
filing. Assess each `GATING` observation supplied from task repair verification
independently.

Review the complete feature diff in relevant sections, then inspect the actual
implementation and assertions needed to substantiate every conclusion. A diff
or an author's evidence summary alone cannot support PASS.

Adjudicate audit findings and map each accepted defect to its affected task and
remaining repair allowance. In-scope repairs may use that remaining allowance
without new human approval, with reservation and independent verification under
`references/repair-review.md`. Apply the existing failure classification, fixer
escalation, and model/effort records (`references/execution-repair.md`). Audit grants no new attempts. A repair
spanning tasks consumes the applicable round for each task whose obligation is
repaired; do not borrow another task's budget. If ownership cannot be established,
resolve it before repair. Scope or architecture changes return to the human;
exhausted allowances follow the FAIL handoff. Explicit recovery authority must
record its scope and renewed budget while retaining all previous findings,
verdicts, and consumed attempts.

After authorized repairs, assign the independent auditor `REPAIR_VERIFICATION`
with the original audit, adjudicated findings, before/after identities, repair
delta, and affected dependencies. Apply `references/repair-review.md`'s scoped
verification and finding-output rules to affected cross-task composition as well
as individual behavior. Freeze the adjudicated audit finding set: the verifier
returns resolution evidence only for those IDs. A repair-caused regression keeps
the causally related audit finding unresolved; an unrelated observation is
filed, a `GATING` one is also presented in the human handoff as a merge
decision, and neither can expand the audit repair loop. Preserve unaffected audit evidence; a new broad audit requires
explicit human direction. Assess and refresh CI evidence after changes
under `references/verification.md`. Branch acceptance requires
the original broad audit plus evidence-backed dispositions, verified repairs,
current verification, and no unresolved adjudicated audit finding or pending
decision. An out-of-scope observation remains explicitly outside that verdict
and is carried to the human handoff rather than converted into another audit
repair round.

Before removing `run.md`, preserve the repair history needed for resumption in
`review_report.md` as directed by `references/repair-review.md`.

On PASS write `review_report.md` and a human-facing `merge_summary.md` using
`references/merge-summary.md`. Before cleanup validate `run.md`,
`review_report.md`, and `merge_summary.md` for copied authority prose. Reconcile
the final execution spec and permanent reports into the `In_Progress` package, retain only
permanent files plus the `attachments/` files declared in `spec.md`
`## Package attachments`, and move it to
`<spec-root>/<repository>/Awaiting_Retrospective/<feature>/`.

On FAIL preserve the compact failure record and required repair history in
`<spec-root>/<repository>/Needs_Fixes/<feature>/`; do not move failed work to
Awaiting_Retrospective or discard the operational evidence needed to resume.

For either outcome, verify the destination before removing only the matching
reconciled stale Queue/In_Progress and execution copies. Never overwrite an occupied destination
or discard a differing copy. Validate the final package and stop for human
review. Never run the retrospective in the execution session.
