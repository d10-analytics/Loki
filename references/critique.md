# Critique authority

Read this authority only for draft specification critique. Read each
companion file when its step begins, not at intake:

- `references/critique-user-decisions.md`: step 4, before the sanity
  recommendation (product status, the questions it leaves open, and the
  specification-size review).
- `references/critique-closure.md`: step 6 onward (planning traceability,
  closure preflight, finding disposition, and bounded repair verification).

## Package and contract

Keep one authoritative `spec.md`; create no factual, planning, decision, or
closure side reports. The spec template defines the required sections; the
validator generates role contexts, task excerpts, and the closure manifest
from them. Expand every stable ID explicitly.

`references/minotaur-navigation.md` permits
only transient navigation scratch files outside repositories and packages,
removed after use; no generated views become retained critique artifacts.

Use the validator to generate, never store: the hash-stamped instruction/CI
snapshot (`--authority-snapshot`), role context (`--critique-context
sanity|design|planner|closer`), task excerpts (`--task TNN`), and the closure
manifest (`--closure-manifest`). The snapshot is the authority text for every
critique role; regenerate it if a recorded file hash or the baseline changes.
Roles do not reopen unchanged instruction or CI files, but may inspect actual
source for their independent perspective.

Snapshot and sanity/design/planner contexts work on incomplete drafts; the
planner context carries a draft manifest so the planner can close structural
gaps without circularly requiring `RECONCILED` preflight rows. Standalone task
excerpts, the closure manifest, and closer context require a fully valid
contract.

## Sequence and human gates

For architecture-reset planning, an explicitly approved Part 1 option replaces
the sanity review and affirmation below. Follow that skill's Part 2 exception
and begin detailed design with the recorded architecture approval. Ordinary
draft critique retains the full sequence.

1. Resolve the target repository, read applicable instructions, inspect
   status, record the exact baseline `HEAD`, and require a clean worktree
   before mutation.
2. Explore factual claims from actual implementations, tests, sibling paths,
   fallbacks, patterns, repository instructions, and CI; parallel only for
   disjoint source clusters. Record facts with evidence in `spec.md`; focused
   checks may establish facts but never edit product code. Use the source
   exploration reference's core method: start with each factual question and
   candidate owner, inspect implementation and proof, then follow concrete
   relationships. Record source locations and unresolved gaps in `spec.md`;
   do not create an additional fact report.
3. Derive the verification matrix exactly from its cited authorities. Record
   command, stage, runner, sandbox policy, CI-only status, and push
   requirement under `references/verification.md`'s tiered CI execution policy,
   preserving cleanup, environment creation and activation,
   escaping, accepted exit codes, baseline range, and runner semantics.
4. Resolve the required user decisions (`references/critique-user-decisions.md`)
   before the sanity recommendation
   or decomposition; include them in the generated context. Generate the sanity
   context and start one fresh read-only design reviewer
   in its sanity phase
   over it and relevant production source. Record its recommendation and
   baseline and present the strongest case for and against. A
   `PROCEED_TO_DESIGN` recommendation is affirmed by the owner's standing
   policy: record `Human Sanity Decision: AFFIRMED` with a one-line note beside
   the sanity record that the affirmation came from that standing policy,
   report the recommendation and its case for and against as an informational
   update without asking a question, and continue directly to step 5. Every
   other recommendation (`REDUCE`, `REDESIGN`, `DEFER`, `REJECT`) stops for
   explicit human affirmation. The standing policy does not cover a sanity
   result that leaves a required user decision unanswered, raises a question
   only the human can answer, or needs a specification-size disposition; those
   pause for that decision. A material revision requires an affected-fact
   refresh, fresh sanity review, and fresh affirmation under the same rule.
   Deferred or rejected work is never queued.
   `PROCEED_TO_DESIGN` approves the direction for design review, not readiness
   to implement. Existing `IMPLEMENT` records retain only that limited meaning;
   use the new label for newly authored recommendations.
5. Only after affirmation (human or, for `PROCEED_TO_DESIGN`, standing),
   generate the design context and resume that same
   design reviewer in its detailed-design phase. Its convergence lens always applies; its state/ownership
   lens applies under the role's risk conditions. Its human-expectation lens
   applies whenever the draft changes what a user sees or what happens
   on a failed, empty, stale, or boundary path. Resolve material decisions
   with the human one at a time and record them in `spec.md`. Present each
   behavior fork the human-expectation lens returns as one such decision, in
   product terms with its example and recommendation. Do not present facts,
   mechanics, or new work as forks. A ruling that changes a requirement,
   anti-requirement, or criterion updates that text and names the earlier
   text it replaces. When a ruling puts the fix in another system, file it as a
   finding under the workspace's **Finding intake**. That does not widen scope.
   Give every `D-` decision a terse rationale written at decision time: one
   to two lines naming the rejected alternative and the consequence it
   avoids. Later planner, repair, closer, and implementer passes read the spec
   with fresh contexts; an outcome-only row forces them to reconstruct intent.
   Before planning, record the design role's resource/interaction evidence
   beside the affected `D-` decisions: unchanged participants, ownership and
   lookup, transitions, commit points, material event sequences, and required
   outcomes/proofs. Recheck composition with prior decisions after each affected
   decision changes. If the risk lens does not apply, record the reason briefly.
6. Generate the planner context, including its draft manifest. The planner
   first checks specification size against the approved transition decisions,
   then creates focused tasks, authors their criteria in
   the same pass, and reconciles the entire contract and closure preflight.
   No separate criterion reviewer or planning fragment.
7. Validate the package, generate every task excerpt, and generate the
   closure manifest. Closure cannot begin while validation fails, an excerpt
   is not self-contained, or a preflight row is open.
8. Generate the closer context — the complete specification once plus the
   closure manifest — and run one fresh independent closer in `BROAD_REVIEW`
   mode. It evaluates every manifest and preflight row and reports all findings
   in one response,
   continuing after the first gating defect. Adjudicate its findings, then use
   the bounded repair/verification procedure in `references/critique-closure.md`
   when repairs are needed.
9. Immediately before queue movement, recheck clean status and baseline. If `HEAD`
   changed, the closer performs the bounded rebaseline check below. Run
   the baseline-evidence assessment in `references/verification.md`, validate the
   package, then automatically move the entire package to
   `<spec-root>/<repository>/Queue/<feature>/` without requesting human queue approval. Move, never
   copy; verify the source package is absent and validate the destination. If
   the destination is occupied, stop to resolve the collision without
   overwriting either package.

Keep the source-fact, sanity, human affirmation, design, planning, independent
closure, rebaseline, and validation perspectives separate; never infer one
gate from another. The standing `PROCEED_TO_DESIGN` affirmation is the owner's
explicit policy, not an inference, and applies only to that recommendation. Queue movement is automatic after these gates pass and
does not authorize implementation.

For every sanity affirmation that pauses and every material detailed-design
choice, the
orchestrator translates the review evidence into the material-decision contract
in `references/stop-reporting.md` before asking the human. Lead with the affected
product workflow and ordinary behavior, not reviewer shorthand, paths, IDs,
protocol fields, or the proposed technical representation. Preserve one-at-a-time
decisions, and do not mix the product question with internal agent or stage
planning unless the human must act on that separate matter.

Every review states its baseline, the claims it establishes, and remaining
unverified work. Reopening an accepted decision requires a cited violated
requirement/invariant/fact, a concrete counterexample or material unassessed
tradeoff, affected decision IDs, and the smallest correct correction. Classify
architecture, missing semantics, authority delivery, and document/verification
mechanics separately. Repair mechanical gaps without restarting architectural
review unless evidence invalidates that architecture. Preserve unaffected
decisions; neither prior approval nor a reviewer's preference substitutes for
evidence. Material design changes still follow the fresh-sanity/human gates.

## Delegation across critique stages

Apply `WORKFLOW.md`'s **Native delegation and waiting** section. The
source-fact work may overlap only for disjoint source clusters; sanity,
human affirmation, detailed design, planning, and closure retain their
existing dependencies. Never start a gated phase while waiting for its gate.

Your host file (`references/hosts/`) supplies how to retain and resume the
design reviewer and how to start fresh planners and closers. Resume the same
design reviewer for detailed design only after affirmation (immediately for a
standing `PROCEED_TO_DESIGN`). A fresh planner or closer is a new agent; a
continuing planner for authorized repair rounds keeps its identity. Each repair
verification uses a different fresh closer, independent of the author and prior
reviewers; freshness does not broaden its assignment. Name the closer mode
explicitly. Supply the generated closer context in both modes; in
`REPAIR_VERIFICATION` it provides reference context, not a mandate to evaluate
every row again. Also supply the adjudicated findings, before/after repair
delta with content identities, and affected requirements, decisions, tasks,
boundaries, proofs, and dependencies. A worker's transport never changes its
read/write authority or review scope.

Use the shared 15-minute interval only for necessary progress checks. Process
actual findings and blockers when delivered; silence or a timeout does not
authorize another reviewer, another closure attempt, or queue movement.

## Rebaseline check

When `HEAD` differs from the approved baseline, inspect
`git diff <baseline>..HEAD --stat`, intersect changed paths with facts,
boundaries, owners, callers, siblings, decisions, tasks, criteria, and
proofs, then inspect only that intersection. Return exactly `IRRELEVANT`,
`REOPEN_AFFECTED_AREAS`, or `FULL_RECRITIQUE` with evidence. Continue only on
`IRRELEVANT`.
