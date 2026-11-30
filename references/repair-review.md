# Execution and retrospective repair reviews

Read before dispatching a task review, authorizing/resuming a repair, or
verifying its result. Critique keeps its own two-repair-round contract. This
reference requires **one broad task review followed by at most two
repair/verification rounds**, retaining the existing three-cycle accounting;
it does not authorize a repair, boundary change, push, or architecture change.
Architecture-reset implementation uses these mechanics with its required
Sol/xhigh agents and immediate architectural-return rule.

## Gating threshold

A task review, final audit, or retrospective branch review reports a finding
only when the branch causes or depends on one of these:

- incorrect behavior; a safety, security, or data-loss risk; or a broken
  contract, protocol, schema, acceptance criterion, or anti-requirement;
- missing proof of a criterion's core behavior: no assertion that would fail if
  that behavior were deleted or broken, or a required natural trigger that no
  test activates;
- a new or changed test that a named cheaper design proves equally well
  (`roles/_common.md` machine-time rule), a required-check failure, or a job
  time-limit violation;
- documentation the branch makes false, or a user-, integrator-, protocol-,
  schema-, or deployment-facing contract the branch adds with no documentation.

Everything else is nonblocking. Examples are an additional edge-case or sibling
test when the criterion's core behavior is already proven, an assertion that
could be stronger but already discriminates, a better test name or structure,
documentation that could be clearer or more complete but is not false, and a
reuse or duplication improvement. Report a material nonblocking issue once as an
`OUT_OF_SCOPE_OBSERVATION` (`roles/_common.md`), which the orchestrator files
under the workspace `AGENTS.md` **Finding intake**. Omit nonmaterial issues. A
nonblocking issue never fails a verdict, consumes a repair cycle, or delays a
handoff. Severity labels rank consequence among findings that meet this
threshold.

## Discovery and disposition

Count cycles per task during execution and per branch repair scope during
retrospective, not across unrelated tasks in a wave. Cycle 1 is the initial
independent task review; for retrospective implementation findings it is the
cold branch review. Discover broadly within that review's
existing task/branch obligations. Complete that authorized review and report
all discovered findings together; an ordinary defect is not a reason to stop
checking the remaining obligations. Report blockers promptly, and identify
unreviewed obligations when missing authority or evidence prevents completion.
Assign stable finding IDs and record the
reviewed commit, reviewer identity, violated contract, concrete counterexample,
consequence, and proof gap. The orchestrator records `ACCEPT`, `REJECT`, `DEFER`,
or `NEEDS_USER_DECISION` with evidence-backed rationale before repair dispatch.
Do not turn preferences into requirements or downgrade a demonstrated defect.
Only nonblocking improvements may be deferred without human acceptance;
retrospective merge-gating deferrals require the human's explicit documented
acceptance under its authority. Pending decisions stop dependent repair.

## Reservation and bounded verification

A repair assignment reserves the next cycle, including its subsequent
independent review. Initial review is cycle 1; at most cycles 2 and 3 may follow
without explicit renewed human authority. Reserve before dispatch so an
interruption cannot erase a consumed cycle. Resume recoverable work in the same
reservation with its original finding set, before/after identities, delta,
permission, and remaining work. Do not restart numbering after a new session,
reviewer, task rename, baseline, or successor package. If the evidence cannot
be recovered, stop for diagnosis and explicit resumption authority.

Every assignment must name `BROAD_REVIEW` or `REPAIR_VERIFICATION` consistently
with retained history. Missing or conflicting mode, scope, or reservation is a
handoff gap to resolve before review; never default a resumed review to discovery.
Name follow-up review mode `REPAIR_VERIFICATION`. Supply accepted findings,
dispositions, repair delta, relevant task/branch contract, and affected
unchanged dependencies. Verify each accepted counterexample and the repair's
behavior, triggers, siblings, and proof. Preserve unaffected resolutions unless
new evidence invalidates them. Re-review is not another unrelated discovery
sweep.

For every repair verification under this reference (pipeline task, final
audit, and retrospective), the adjudicated finding set is closed. Report no new
finding IDs. Check only the retained findings, the repair delta, and unchanged
dependencies necessary to determine whether those repairs work. Treat a
repair-caused regression as evidence that its causally related retained finding
remains unresolved; it does not create a new finding or repair scope. If an
apparently unrelated material issue becomes obvious, do not investigate or
adjudicate it in this verification and do not let it extend or fail the current
repair cycle. Record it once as an `OUT_OF_SCOPE_OBSERVATION`, marked `GATING`
when it meets **Gating threshold** and `NONBLOCKING` otherwise. The orchestrator
files every observation. A `GATING` observation from a task repair is also
supplied to the pipeline's final audit, which is still to run. From a final-audit
or retrospective repair, the handoff presents it to the human as a merge
decision. That routing prevents concealment without turning repair verification
into serial discovery.

For repair verification, report `Finding ID | RESOLVED or UNRESOLVED | Evidence`
for every accepted finding, then affected behavior/dependencies checked, repair
effects that keep a retained finding unresolved, out-of-scope observations, and
remaining uncertainty. Evidence
must show that the original counterexample is addressed and affected obligations
remain satisfied, including natural triggers and failing-capable assertions.
Keep the role's required verdict marker, mode, and reviewed commit identity;
scoped PASS does not claim another complete broad review. Missing evidence is a
verification gap, not by itself proof of a product defect. For pipeline review,
only an unresolved retained finding or pending disposition from the frozen set
prevents scoped PASS; an `OUT_OF_SCOPE_OBSERVATION` is routed to the separate
broad gate and does not change that verdict.

Retain the existing independent reviewer where permitted. It must not author
the production repair it verifies. Reviewer-added tests retain the existing
separate-commit and independent final-audit requirements. Repair verification
supplements, never replaces, qualifying CI evidence under
`references/verification.md`, required integration checks, the
whole-branch audit, and retrospective affected-cluster plus final composition
review. A passing task repair does not establish branch acceptance.

For pipeline execution, apply `references/execution-repair.md`'s failure classification,
fixer escalation, and task repair ceiling: after a failed second repair, hand
off automatically to `Needs_Fixes` with diagnosis and a recommended recovery
approach, without requesting another cycle. Preserve actual model/effort and
failure-category records under that authority. For other workflows, after a
failed cycle 3, diagnose the cause and stop before another repair or review;
record the proposed method change and exact additional cycle budget for human
decision. An unrecoverable interruption follows its authority's recovery route,
not an inferred repair failure. A pending cycle-3 verifier
may finish; reaching the ceiling is not permission to skip its result. An
architecture-invalidating finding returns immediately through the architecture
or critique decision route rather than consuming more local repair attempts.

Final execution-audit repairs use these mode, evidence, and handoff mechanics
under `references/execution-audit.md`: in-scope defects can use the affected task's
remaining allowance without another approval. Audit grants no additional repair
rounds or broad review; exhausted budgets and scope/architecture changes retain
their stop rules. Preserve previous failed verdicts and consumed history.

## Durable state and handoffs

Use existing artifacts only: task execution and architecture-reset execution
use `run.md`; retrospective uses `retrospective.md` under
`## Merge-gating findings and resolutions`. Record one compact cycle entry:

`scope | cycle | mode | before/after identity | author/reviewer | finding IDs |
reservation/interruption/result | evidence | permission/remaining budget`.

Record each finding's origin, disposition/rationale, repair, independent
finding-specific resolution, and open/resolved/deferred state. Preserve partial
resolutions when the overall review fails. Keep interruption/recovery and
renewed-authority entries rather than replacing them with a clean final verdict.
Record `OUT_OF_SCOPE_OBSERVATION` entries separately from finding IDs, with their
`GATING` or `NONBLOCKING` mark, filed entry path, and any final-audit or human
handoff destination; they never become findings on resume without a separately
authorized broad review.
Before successful execution cleanup removes `run.md`, retain any consumed
cycles, unresolved/accepted deferrals, and resumption authority needed for a
future repair in the existing `review_report.md`; do not copy routine heartbeats.
Failed work retains its prescribed failure ledger. Retrospective records are
already permanent. Resume by reading this state before dispatching work.

A later independently scoped retrospective starts its own review record; it
must cite predecessor findings and must not reset an already-active repair
loop by relabeling it as retrospective. On a successor package or authorized
reset, carry consumed history and the explicitly granted new budget.
