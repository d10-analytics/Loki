# Machine-checked critique closure state

Read when authoring, repairing, migrating, or checking `## Closure review`.
This is the schema for the existing specification ledger, not a second artifact
or a replacement for the critique authority's independent semantic review.

New drafts carry `Closure ledger: 1` in their metadata and exactly one JSON
block under `## Closure review`, with `attempts`, `findings`, and `resumptions`
arrays. Keep counterexamples, affected decisions, invariant/defect classes,
repair deltas, and method history in concise prose beside the block; JSON
fields can reference that evidence by stable local labels. Do not duplicate
long evidence in both places. Empty arrays are valid before review while
`Closure: pending`.

Each object has exactly the following fields (all are required):

| Array | Fields and meanings |
| --- | --- |
| `attempts` | `id`: consecutive integer from 1; `mode`: `BROAD_REVIEW` or `REPAIR_VERIFICATION`; `round`: 0 for broad, otherwise consecutive lifetime repair number; `baseline`: repository commit; `spec_identity`: hash/content identity of reviewed input; `author`: actual author/repair agent identity; `reviewer`: actual independent agent identity, empty only before review; `result`: `IN_PROGRESS`, `INTERRUPTED`, `PASS`, or `FAIL`; `findings`: array of stable `CL-01`-style IDs discovered or verified; `evidence`: scope, result and retained evidence pointer. |
| `findings` | `id`: unique stable `CL-01`-style ID; `origin_attempt`: first reporting attempt; `material`: boolean; `disposition`: `ACCEPT`, `REJECT`, `DEFER`, or `NEEDS_USER_DECISION`; `rationale`: evidence-backed adjudication; `status`: `OPEN`, `RESOLVED`, or `CLOSED`; `verification_attempt`: later repair-verification attempt ID or `null`; `evidence`: counterexample/consequence, origin class and affected obligations; `repair_evidence`: before/after delta pointer or empty before repair; `verification_evidence`: independent finding-specific resolution evidence or empty before verification. |
| `resumptions` | `before_attempt`: reserved attempt ID governed by the permission; `repair_limit`: absolute lifetime repair ceiling, initially 2; `allow_broad_review`: boolean granting another broad review; `authority`: exact human permission and its scope; `diagnosis`: cause, changed method, and new check. |

Reserve an attempt before dispatch; reserve its repair round when the planner
starts the repair, not when the verifier starts. Update that same reservation
on recoverable resume, retaining interruption and recovery evidence in prose.
Do not delete, renumber, or reuse completed reservations. An unrecoverable
interruption requires human resumption authority before a new attempt.
Resumption can extend the absolute repair ceiling; it never resets consumed
rounds. A later broad review also needs explicit human scope. Fresh sessions,
baselines, authors, methods, and successor packages grant no new budget.

Reviewer identities must differ from the attempt's author and all prior
reviewers. Use real dispatch identities, not invented role labels. A resolved
accepted finding requires a later terminal independent repair review that
names it, plus repair and finding-specific verification evidence. That review
may have overall `FAIL` because another finding remains unresolved; preserve
its partial resolutions. Rejected findings and nonmaterial deferrals are
`CLOSED` with rationale. Pending decisions remain `OPEN`. Material defects
cannot be deferred to obtain critique closure.

Before approval, all findings need dispositions, every accepted repair needs
independent resolution, and the final attempt must be terminal. A failed broad
review whose findings were all rejected or deferred with evidence can close
without a manufactured repair. Preserve the original verdict. The validator
checks the recorded relationships, not the truth of evidence, authenticity of
permission, completeness of discovery, or actual agent independence; the
orchestrator and independent closer still establish those facts.

## Existing packages

Do not rewrite completed historical packages just to add this schema. Markerless
historical `done` packages and legacy contract-2 records remain readable. Any
package entering or being revalidated in `Queue` or `Awaiting_Retrospective`
requires the ledger; current nonlegacy specifications outside `Done` also
require it before `Closure: approved`.
A present ledger marker is validated everywhere, including historical packages.
Missing/unsupported markers cannot satisfy the new queue gate.

On active critique resume, migrate retained attempts, findings, dispositions,
interruptions and human permissions before new review or closure. Keep original
history beneath the JSON block and cite it; never fabricate a clean review to
populate the schema. If identity or scope evidence cannot be recovered, leave
closure pending and obtain a decision-ready resolution. Migration is not
permission to reopen a stopped package, reset rounds, or grant another review.
Early sanity/design/planner context generation remains available for incomplete
drafts so missing state can be repaired without a circular closure gate.
