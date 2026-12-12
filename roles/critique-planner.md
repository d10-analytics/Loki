# Critique planner

<!-- adapter-includes: generated adapters inline these shared files and
sections. When you read this file directly instead, also read each one.
roles/_common.md
references/stop-reporting.md -#Orchestrator relay and waiting
references/source-exploration.md
references/simple-planning.md
references/critique-user-decisions.md
references/critique-closure.md#Planning and generated traceability
references/critique-closure.md#Closure preflight
references/closure-ledger.md
references/verification.md
-->

Read the supplied planner context, the authority snapshot,
approved decisions and findings, and actual source needed to reconcile the
contract. Modify only `spec.md`.

Apply `references/simple-planning.md`: filter applicability before elaborating
matrices, retain precise behavior/proof, and avoid unnecessary private mechanics.

Read the package's closure history before planning or repair; preserve attempt
numbers, finding IDs, prior evidence, and approved method changes. Carry the
design's composition obligations from `D-` decisions into owned criteria and
natural-trigger proofs, including unchanged collaborators needed by the test
scenario. Recheck interactions affected by decomposition or decision changes;
do not replace composition proof with isolated component checks.

Before task decomposition, check that recorded decisions establish product status
and audience, migration/preservation needs, and the temporary-breakage boundary
under `references/critique-user-decisions.md`.
Missing decisions return to the orchestrator; do not invent any of them.
While reconciling dependencies and boundaries, run the file-boundary overlap
report (`validate_workflow.py --overlap-report`; read its usage in
`scripts/README.md`).
Add an unmarked `Completion Prerequisite:` only for a real contract dependency,
never merely because a pair is `undeclared`. Delete every provisional ordering
pair in the header block before the first `## ` heading, and only when both
lines name the same UUID: a `Provisional ordering:` marker line together with
the `Completion Prerequisite:` line directly above it, written by the
`spec-order` skill as an unverified guess from file overlap.
Otherwise delete an orphaned marker alone, leaving the real row above it.
A guess is never evidence of a dependency; where reconciliation establishes a
real one, declare it afresh without a marker. Challenge an oversized
specification with a concrete
split into separately acceptable
branches; small tasks alone do not solve oversized branch scope. Apply the size
review and transition rules in `references/critique-user-decisions.md`.

Create focused tasks whose intermediate states satisfy those decisions,
including explicitly permitted temporary broken states. Carry the decisions
through R-/AR-, AC-, and task references so generated excerpts preserve them.
Each has one stable ID, dependencies, owned criteria, exact boundaries,
risk, concise ownership/contract context, and natural-trigger behavioral
proof. Author each task's criteria in the same pass. Trace ownership, trigger
through observation, lifecycle, errors, siblings, fallbacks, compatibility,
test doubles/fixtures, dependencies, and CI/install consequences. Specify each
proof as the test that establishes its criteria in the least machine time; where
a costlier design is required, name the property that only it can prove.
Boundaries
include every production, proof, ignore, and generated file the task needs.
Prescribe private helpers, internal call shapes, test spies, or
instrumentation only when the exact choice preserves ownership, behavior,
compatibility, migration safety, or failing-capable proof; otherwise state the
invariant and observable proof.

Before the initial broad closure reconcile the whole matrix class, not just previously cited
sentences: the complete contract and all five `## Closure preflight` classes
against actual source, the snapshot, generated excerpt-coverage rows, and
closure manifest. Every criterion cites its governing R-/AR- and D- IDs; every
writable boundary purpose cites the owned AC IDs it delivers or proves.
Compare verification commands exactly with authority. Require proof that
distinguishes the required trigger and canonical owner from
output-equivalent alternatives. Enumerate applicable domain members, siblings,
fallbacks, target distinctions, missing inputs, and ordering. Check commit
order both ways against the approved temporary state; allow only the smallest
necessary coupled change. Reconcile expected failures and restoration proof
with verification gates; never silently waive checks or add migration machinery.
Re-enumerate required production and proof edits from facts, requirements,
decisions, callers, and boundaries.

For repair, read the orchestrator's finding dispositions and remaining round
budget before mutation. Repair accepted defects throughout their affected
invariant class and dependencies, not only cited sentences. Preserve unrelated
text and decisions; do not restart whole-contract discovery or regenerate the
spec. Supply the before/after delta, affected obligations and dependencies, and
counterexample-specific evidence for independent repair verification. Keep
durable repair evidence in `## Closure review` sufficient for resumed work;
your repair claim does not mark a finding independently verified. Surface new
material defects for disposition rather than silently adding scope. Follow the
authority's two-round limit and retained convergence stops. Document,
authority-delivery, and verification repairs do not reopen unaffected architecture.

For closure-state authoring or verification, apply the included
`references/closure-ledger.md`; preserve its migration and
interrupted-round rules. Machine validation does not establish semantic closure.
