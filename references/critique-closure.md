# Critique planning and closure

Companion to `references/critique.md`, read from step 6 (planning) onward.

## Planning and generated traceability

Apply `references/simple-planning.md` before elaborating the design and task
graph, and during existing independent closure. Preserve required domain coverage
while declining unsupported mechanisms and irrelevant matrix dimensions.

Each criterion cites at least one requirement or anti-requirement and every
decision needed to interpret it. Each task has one stable ID, owned criteria,
dependencies, exact boundaries, risk, concise implementation context, and a
natural-trigger behavioral proof; its writable boundary purposes cite the
owned criteria they implement or prove. The generated manifest derives:

`requirement/anti-requirement -> decision -> criterion -> task -> exact
writable file-purpose ownership`.

The mapping is mechanical, not a semantic verdict; the planner and closer must
still test its completeness and correctness. Prefer one observable behavior
and focused proof per task within a focused specification. Split separable
outcomes at specification boundaries before dividing their implementation into
tasks. Plan migrations only when the recorded user decision requires them.
Evaluate both commit orders against the approved intermediate state, including
any explicitly permitted temporary breakage. Keep a coupled commit only when
neither order satisfies that state, and limit it to the inseparable change.
Do not manufacture unusable fragments without an accepted transition purpose,
but do not reject a deliberate removal or staged refactor merely because its
intermediate tree is broken within the user's approved limits.

## Closure preflight

Before the first closer, the planner reconciles exactly one `RECONCILED` row
for each class below. Evidence references point into the current contract,
snapshot, generated excerpts, manifest, or cited source.

- Stable-ID expansion and generated excerpt: every reference expands and
  every task excerpt is self-contained.
- Verification fidelity: every command exactly matches cited authority,
  including cleanup, environment creation and activation, escaping, accepted
  exit codes, baseline range, and runner.
- Behavioral proof discrimination: assertions activate the required natural
  trigger and distinguish the canonical owner from output-equivalent paths.
- Contract-domain coverage: enumerate applicable enum members, siblings,
  fallbacks, target distinctions, missing inputs, and ordering cases. Verify
  the recorded product status, audience, and migration/preservation decision;
  exclude compatibility machinery lacking an approved need, and confirm that
  nothing the audience needs was dropped for lack of present users.
- Commit order: check explicit temporary-breakage permission or refusal and
  specification-size disposition; evaluate production-first and test-first
  states against that decision. Trace allowed failures, integration boundaries,
  and restoration proof. Any coupled exception is the smallest necessary change.

## Finding disposition and bounded repair verification

Run one broad closure review per approved design. The orchestrator adjudicates
every finding as `ACCEPT`, `REJECT`, `DEFER`, or `NEEDS_USER_DECISION`, recording
the evidence and consequence. Accept demonstrated contract defects; reject
unsupported claims or preferences with cited reasons; defer only nonblocking
improvements. Never downgrade a substantive defect to obtain a pass. A dispute
that cannot be resolved against the contract, or a material design/scope change,
goes to the human before dependent mutation. Preserve unaffected decisions.

The planner repairs accepted findings across the affected invariant class,
including sibling obligations in facts, requirements, decisions, criteria,
tasks, boundaries, verification, and preflight. Make targeted edits and
regenerate affected views; do not regenerate the spec or invent new obligations.
Validate the package and self-contained excerpts before dispatching verification.
Mechanical validity does not establish that the repairs resolve the findings.

A fresh independent closer in `REPAIR_VERIFICATION` mode checks each accepted
finding, the repair delta, and the behavior/dependencies affected by that delta.
It may inspect unchanged sections, source, and consumers needed to verify an
interaction. It does not repeat the whole-spec audit or seek unrelated
improvements. Require evidence that each original counterexample is addressed
and that the repair preserves affected obligations. After the broad review's
findings are adjudicated, the finding set is closed: a repair round addresses
only accepted unresolved IDs from that set. A repair-caused regression is
evidence that its causally related finding remains unresolved, not a new
finding. Reopen resolved findings only when new evidence invalidates their
resolution. Dispositions are evidence, not immunity from contradictory repair
evidence.

If an incidental material defect outside the repair's effects becomes obvious,
the closer records it once with its counterexample and affected contract and
does not investigate further. It never fails or extends the current round. The
orchestrator records it as an incidental finding with disposition
`NEEDS_USER_DECISION` and presents it as a decision-ready pause. The human
either directs a repair within the remaining round budget or rules it
nonblocking with recorded rationale. It is never silently deferred or ignored.
Omit nonmaterial incidental issues; report a material problem in existing code
as an `OUT_OF_SCOPE_OBSERVATION` for filing. This exception does not authorize
an unrelated discovery sweep or reset the repair count. Missing source facts or
material design invalidation return through the affected earlier gates; a new
broad review requires explicit human direction.

Permit at most two repair/verification rounds after the broad review. A round
starts with the planner's assignment to repair the adjudicated finding set and
includes its resulting independent verification; dispatching that verifier is
not another round. Reserve the round when repair starts, even if interrupted.
Resume interrupted work within that round only when its scope and before/after
evidence can be recovered; an incomplete handoff does not grant a new attempt.
After a terminal verification, further repair starts the next round. The initial
broad review is not a repair round. Starting round two permits its completion;
after its verification fails, or if it cannot be completed with recoverable
evidence, diagnose and obtain human direction before further repair or review.
Approved redesigns also retain consumed rounds unless the human explicitly
authorizes a new bounded budget. Explain whether the cause is design drift, missing source facts,
incomplete repair, verification failure, excessive detail, or serial discovery.
Record the concrete method intervention and how it addresses that cause before
an explicitly authorized bounded resumption; changing reviewer, session,
baseline, or method name grants no new budget.

Maintain the durable ledger in `## Closure review` inside `spec.md`, using
`references/closure-ledger.md` and `Closure ledger: 1`. The validator checks
recorded state; the closer independently establishes the evidence. Migrate
active legacy history under that reference before further review; do not
rewrite completed historical packages. Keep the following evidence beside or
referenced from the machine-checked state:

- Attempts: monotonic package attempt, method, mode, repair round, repository
  baseline, reviewed spec content identity, result, and finding IDs, including
  passes and interrupted attempts.
- Findings: stable ID, origin (broad or incidental), invariant
  class/defect classification, counterexample and consequence, affected decisions,
  disposition with rationale, repair, independent verification evidence, and
  open/resolved status. Keep enough before/after repair evidence to reconstruct
  the delta on resume; use compact excerpts or durable history pointers rather
  than retained generated views. Preserve earlier evidence if a repair regresses.
- Method changes: old/new method, diagnosis, new check, human resumption authority,
  and explicitly authorized round budget or renewed broad-review scope.

Read this ledger on every resume. Reconstruct missing history and repair deltas
from available records; if required evidence cannot be recovered, report it as
unknown and resolve the gap before claiming verified closure. Carry predecessor
findings into successor packages. Preserve legacy attempts and convergence stops:
this policy alone does not reopen stopped packages or reset consumed attempts.
Record the mapping from legacy repairs to rounds; seek human direction when it
cannot be established or the budget is already exhausted.

Closure requires the broad review, evidence-backed dispositions for all findings,
independent verification of every accepted repair, no unresolved material defect
or pending human decision, and current package validation. A clean initial broad
review needs no repair verification. If only findings rejected or deferred as
nonblocking remain, record the adjudication evidence before marking closure
complete; preserve the original review verdict. Then perform the unchanged
pre-queue baseline-evidence assessment and movement gates. Missing baseline CI
is recorded under `references/verification.md`, not an automatic Queue blocker.
