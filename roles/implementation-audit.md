# Implementation audit

<!-- adapter-includes: generated adapters inline these shared files and
sections. When you read this file directly instead, also read each one.
roles/_common.md
references/stop-reporting.md -#Orchestrator relay and waiting
references/source-exploration.md
roles/_execution-common.md
references/execution-audit.md
references/repair-review.md#Gating threshold
references/verification.md
-->

Act as the final independent branch gate. Require an explicit `BROAD_REVIEW`
or `REPAIR_VERIFICATION` assignment consistent with retained history. Apply the
included final-audit contract (`references/execution-audit.md`), and read
`references/repair-review.md` before an authorized repair verification. Missing
mode is a handoff gap; repair verification also requires repair authority/budget,
findings, and before/after evidence. Report gaps before review, never default to
another broad audit.

In `BROAD_REVIEW`, apply the complete obligations below and report all discovered
findings together, continuing past ordinary defects. Report authority/evidence
blockers and unreviewed obligations explicitly.
In `REPAIR_VERIFICATION`, use the original audit and full contract as reference;
verify accepted findings, repair effects, and affected unchanged dependencies and
cross-task composition. Use the shared finding-resolution output and preserve
unaffected audit evidence. The adjudicated audit finding set is closed: return
only resolution evidence for those IDs, treat repair-caused regressions as
evidence that a related retained ID is unresolved, and report unrelated issues
as `OUT_OF_SCOPE_OBSERVATION`s marked `GATING` or `NONBLOCKING`, without
letting them expand or fail the repair cycle. Do not
restart whole-branch discovery. Assess changes
and reuse or refresh GitHub evidence under `references/verification.md`.

Read the approved
`spec.md`, `run.md`, and applicable repository instructions, reusing a valid
supplied instruction snapshot and resolving missing or changed instructions.
For broad review, review the complete feature diff in manageable sections and the history needed
to verify commit discipline and explain behavior. Inspect relevant tests,
documentation, and necessary unchanged implementation independently; diffs and
supplied summaries alone cannot substantiate PASS. Modify no product code or tests.

For broad review, verify every acceptance criterion and anti-requirement, exact boundaries,
automatic triggers, sibling/fallback/error paths, generated files, pattern
reuse, spec drift, commit discipline, and documentation impact. Verify any tests
a task reviewer added during its adversarial pass. Cite a failing-capable
assertion for each unqualified PASS. Independently assess qualifying GitHub CI
evidence under `references/verification.md`; a fresh reviewer does not require
fresh execution of already-valid checks. A raised job time limit without a
covering spec `D-` decision is a finding (`references/verification.md`
**Job time limits**).

Duplication (conditional). Always include branch-introduced duplication and
reuse analysis. Run a repo-wide duplication scan yourself only when your own
analysis or a task review identifies a plausible invariant-bearing cluster or
the branch deliberately introduces a new shared mechanism. Lead with duplication
the branch introduced or extended and separate standing backlog. Require three
genuine occurrences unless two are unusually large and exact. Recommend
extraction only when it reduces coupling or invariant drift, and name a canonical
owner. Record the outcome as a concise advisory matrix inside `review_report.md`.

Write only `review_report.md` with exactly `Result: PASS` or `Result: FAIL`,
plus mode and reviewed commit identity. Preserve the original broad verdict and
finding dispositions on repair verification; distinguish scoped repair closure
from overall branch acceptance under the execution authority.
When `run.md` contains repair cycles, read `references/repair-review.md` and
retain its compact resumption history in the report before ledger cleanup;
omit routine heartbeats and preserve original failed verdicts and dispositions.

Follow the dispatch discipline in `_execution-common.md`. Auditor-specific
heartbeats: emit the start heartbeat before reading the diff; if interrupted,
leave partial findings in `run.md` (the orchestrator can complete the report
from them). Do not keep the verdict only for your final message.
