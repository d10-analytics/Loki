# Execution repairs

Companion to `references/execution.md`, read before adjudicating a task or
audit finding into a repair. `references/repair-review.md` supplies the shared
review and reservation mechanics.

## Failure classification and fixer escalation

Before reserving a repair, adjudicate the finding and classify its cause in
`run.md`: substantive implementation/reasoning defect, behavioral proof gap,
mechanical formatting/lint defect, environment/evidence limitation, or
scope/contract/authority gap. Record mixed causes separately and identify the
accepted finding that triggers escalation. Rejected findings consume no repair
attempt. Silence, timeouts without a terminal diagnosis, unavailable infrastructure,
and inconclusive verification are not demonstrated repair failures; use the
existing evidence/recovery route. A pending verification keeps its reservation.

Automatically upgrade the fixing agent before the first repair for an accepted
difficult lifecycle, concurrency, or invariant failure. Otherwise upgrade before
the second repair when the first repair leaves an accepted substantive defect
or behavioral proof gap unresolved, or introduces a related material regression.
Do not upgrade solely for formatting, unavailable infrastructure, rejected
findings, or missing scope authority. Boundary and architecture decisions still
follow their existing routes; a stronger agent gains no authority to change them.

When the implementer runs as the T2 `task-implementer` adapter (every Claude
Code implementation run), escalation moves the lead to T3. Dispatch it with
`model: opus` and the Repair escalation `effort` from the AGENTS.md **Model
tiering** efforts table. The escalated lead performs the repair edits itself instead
of delegating them to T1 workers. Preserve an existing stronger
assignment or higher effort; do not downgrade it or invent an automatic ladder beyond these targets.
An explicit user model constraint takes precedence. Treat this mapping as a
policy to evaluate, not an established performance advantage. On other hosts,
use an explicitly available stronger configured model; if no supported mapping
exists, report the dispatch limitation rather than inventing a model name.

For the T2 adapter lead, state the escalation in the repair assignment to the
existing lead; the lead, not a worker,
makes every repair edit. Elsewhere, use a native model override when
supported. A fixed-model role or continuing agent may not permit an override.
The `dsh` implementer subagent is both. Dispatch a replacement
configurable agent
with the complete canonical `roles/task-implementer.md` contract, its required
shared instructions, generated task excerpt, checkout/boundaries, accepted
findings, retained resolutions, before/after identities, and existing reservation.
Do not claim an upgrade by changing only the prompt or role label; under Claude
Code, the record must show the lead made the edits. If the host
cannot dispatch the target, preserve the reservation and report a capability
blocker; do not silently continue on the lower model or classify this as a
failed repair. Finish or safely hand off the old assignment before a replacement
writes to its checkout. Retain the independent reviewer where permitted; the
fixer must never verify its own production repair. If that reviewer is unavailable,
give an independent replacement the original review, accepted findings, prior
resolutions, repair delta, affected dependencies, and same reservation in
`REPAIR_VERIFICATION` mode. A reviewer replacement grants no new broad review or
budget. If no independent reviewer can be dispatched, retain pending verification
as a capability blocker rather than accepting the fixer's self-review.

Record the actual implementer and reviewer model/effort for the initial review
and each repair (also whether the lead or its workers made the edits, and under
`dsh` the implementer's subagent id and each Claude run's session id), alongside agent identities, failure category, escalation
trigger/decision, finding IDs, reservation, and terminal outcome. Distinguish
requested settings from actual host-reported settings; mark unavailable actual
settings `UNKNOWN` rather than inferring them from today's adapter. Preserve
these compact records in `review_report.md` before successful ledger cleanup;
failed work retains them in its failure ledger. Historical unknowns need not
be reconstructed. Use these records for later evaluation without claiming
unmeasured time, cost, or model effects.

## Task repair ceiling

The allowance is per task: initial broad review (cycle 1), first repair and
independent verification (cycle 2), second repair and independent verification
(cycle 3). A successful second repair may proceed through integration and audit.
If its terminal verification fails with an unresolved accepted blocking finding
or a demonstrated required-check failure (including formatting), automatically
execute the FAIL handoff to `Needs_Fixes`. Environment-limited or inconclusive
verification follows the evidence/recovery route above. The same handoff applies
if later integration exposes an accepted blocking finding or required-check
failure in a task whose two repair attempts are already consumed. Do not launch
new tasks or another repair, or ask the user to approve a third/fourth attempt as the
routine next step. Finish pending authorized verification and safely settle
in-flight work before reconciling and moving the package; retain partial results.
Already-running independent work may finish within its existing authority; do
not cancel it solely because another task exhausted its budget. Report a reserved
but unfinished cycle 3 as `0 unreserved repair rounds; cycle 3 verification pending`,
not a terminal failure.

The handoff explains the unresolved behavior, impact, attempted methods and
their outcomes, and recommends the narrowest next approach (for example focused
diagnosis, corrected proof/contract, or architectural reassessment). Include
exact branch/commit identities, findings, consumed budget, and remaining work in
the existing failure record. It is a terminal handoff, not a permission question.
The user may separately initiate recovery with explicit scope and a bounded new
budget; preserve all prior history and any already-established recovery authority.
No model change, new session, task rename, or successor resets consumed attempts.
This execution ceiling overrides the shared repair reference's routine request
for additional cycles; retrospective and architecture-reset authorities retain
their own stopping rules. Final-audit findings may consume the affected task's
remaining allowance under `references/execution-audit.md`; they grant no new attempts.
