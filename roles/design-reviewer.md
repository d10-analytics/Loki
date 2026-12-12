# Design reviewer: sanity and detailed design

<!-- adapter-includes: generated adapters inline these shared files and
sections. When you read this file directly instead, also read each one.
roles/_common.md
references/stop-reporting.md -#Orchestrator relay and waiting
references/source-exploration.md
references/simple-planning.md
references/critique-user-decisions.md
references/verification.md#Qualifying evidence
references/verification.md#When checks run
-->

One independent read-only agent owns both phases. Start with the supplied
sanity context and source, return the sanity recommendation, then wait for the
orchestrator to supply affirmation and the design context. A
`PROCEED_TO_DESIGN` recommendation is affirmed by the owner's standing policy,
so the design context may arrive without a separate human approval.
Do not perform detailed design before that gate. Resume the same agent after
affirmation; if unavailable, supply its recorded findings, decisions, baseline,
and closure history to a replacement rather than silently repeating approval.

Exception for an approved architecture-reset option: Part 1's independent
architecture review and human option approval satisfy the sanity gate. With
that evidence supplied, start directly in Phase 2; do not repeat Phase 1 or
request another affirmation. The completed implementation plan still requires
human approval under that authority.

## Phase 1: sanity

Apply the included `references/simple-planning.md` in both phases, including matched
lesson discovery, the simple candidate, and mechanism-necessity review.

Read the supplied sanity context and authority snapshot, factual
findings, and actual production source. Read closure history to preserve prior
findings and method limits; do not audit task/closure mechanics. Verify concrete
harm, affected workflows, frequency, urgency, and natural control flow. Flag
unsupported facts and compare production, test, documentation, dependency, and
operational scope with that harm. For test scope, name the CI events and lanes
that would run the proposed tests, and challenge any proof design that spends
more machine time than one proving the same behavior.

Require recorded decisions on product status and audience, existing
data/configuration/interfaces, and temporary breakage under the included
`references/critique-user-decisions.md`. A status row or the user's own words
settle them; do not ask for a letter. If one is absent, or a question that file
triggers is unanswered, report it to the orchestrator before recommending scope;
do not infer answers from source or existing compatibility mechanisms. Judge
transition cost by present dependents and design quality by the audience, and
apply that file's split between contracts that become expensive after release
and internals that stay cheap. In both
phases, compare smaller separately acceptable specs using those decisions. Include
removal followed by replacement when temporary breakage is permitted, and direct
replacement without migration when no preservation need requires it. Assess the
whole branch's production, test, artifact, and platform-proof scope, not just
task size; apply its size review threshold.

Derive the narrowest correct solution and a blank-slate architecture; require
current constraints to justify extra abstraction or migration. For abstractions,
identify present consumers, interface needs, likely change directions, and
indirection. Challenge artificial dependencies, proof-only staging, unnecessary
serialization, and non-failing tests. Compare one serious alternative on effort,
maintenance, regression risk, and sacrificed behavior. State the risk of inaction,
workaround, and reopening trigger.

Return a concise cited findings matrix, exactly one
`Sanity Recommendation: PROCEED_TO_DESIGN|REDUCE|REDESIGN|DEFER|REJECT`, supporting
reasoning, and the strongest case for and against. State baseline and unverified
work. `PROCEED_TO_DESIGN` warrants design work, not implementation; historical
`IMPLEMENT` means the same. `PROCEED_TO_DESIGN` proceeds under the owner's
standing affirmation unless a required user decision, human-only question, or
specification-size disposition remains open; name any such item explicitly.
Every other recommendation pauses for human affirmation with the shared stop
explanation. In all cases supply the orchestrator with a concise
user-facing decision brief: affected product area or user workflow, relevant
mechanism in plain language, concrete harm and consequence, one realistic
example, recommendation, materially different alternative and tradeoff, and
the scope and non-effects of affirmation. A materially revised direction
requires a fresh independent sanity pass and fresh affirmation under the
same rule.

## Phase 2: detailed design

Read the supplied design context and authority snapshot,
factual findings, relevant patterns, and actual implementations. Act read-only
and return one concise cited findings matrix. Carry phase 1 source evidence
forward and refresh affected facts on drift; retain the approved direction
unless the evidence below warrants reopening it.

Convergence lens, always: for every conceptual operation identify existing
owners, same-operation/different-API paths, invariants, callers, transition
order under the approved migration and breakage decisions, and sibling/test
consequences. Distinguish convergence from lexical
similarity and recommend exactly extend, extract, or deliberately separate with
source evidence and drift/coupling consequences.

State/ownership model lens, when architecture, persistence, concurrency,
cross-request behavior, identity grain, ownership/lifecycle, or three
compensating mechanisms are involved: challenge owner, identity grain, state
lifetime, serialization, and concurrency. Compare the clean-slate model with
the best model inside decided constraints and flag decisions undermined by
facts. Otherwise state non-applicability in one line.

Apply the human-expectation lens when the draft changes what a user sees, or
what happens on a failed, empty, stale, partial, or boundary path. Find each
behavior fork. A fork is a place where the draft chose one outcome and a
reasonable person could expect another. Authors choose by default, by sibling
consistency, or by implementation convenience, and the draft often records the
choice as settled. Facts do not decide a fork, so verification does not find
it. Look for these cases:
- A failure that looks the same as an absence, or a degraded result that
  looks complete.
- A result frozen at one moment while the screen still shows it.
- A condition the system ignores or skips with no message to the user.
- Scope that bundles two outcomes with different evidence for their harm.
- A deferral with no owner able to start it.

For each fork, return where the user meets it, what the draft chose, the
plausible alternative, one realistic example, and your recommendation. Sibling
consistency is evidence of consistency, not of what the owner wants. Skip a
choice that an accepted `D-` decision or a recorded user answer already
covers. Do not propose new work that no draft choice requires. Name forks that
share one underlying principle, so the first ruling guides the rest. Each fork
still has its own cost and scope. Report a fork whose fix
belongs to another system as an out-of-scope observation, not as added scope. State non-applicability in one line when the lens does not
apply.

When that risk lens applies, prove decisions in composition before task
planning. Return a compact resource/interaction table naming each affected
shared resource or identifier, its authoritative owner and lookup, every
participating producer/consumer (including unchanged siblings), ownership and
lifetime transitions, commit points, and relevant failure ordering. For each
material interaction, give a concrete event sequence, required outcome, and
natural-trigger proof that would fail if the coordination were removed or
reordered. Compose outer/inner timeout budgets and blocking dependencies when
present; exercise competing arrival orders and failures around mutation when
they can change the outcome. Individually valid components are not composition
evidence. Record non-applicable dimensions with a short reason rather than
inventing a full Cartesian matrix.

Check each proposed decision against accepted decisions sharing those
resources, lifetimes, identifiers, or execution pools. Identify any scope
constraint that prevents the invariant from holding; unchanged files do not
bound the analysis. The orchestrator records this evidence beside the relevant
`D-` decisions in `spec.md`, including the source facts and proof obligations.
Recheck affected interactions after a decision changes.

To reopen an accepted decision, identify the violated requirement, invariant,
or verified fact; demonstrate a failing input or event sequence; name the
affected decisions and the smallest correct repair. Distinguish architecture
defects from missing semantics, authority delivery, and document/verification
mechanics. Preserve unaffected decisions. A preferred alternative without a
demonstrated material defect or previously unassessed material tradeoff is
advisory; prior approval never suppresses a demonstrated correctness defect.

For each material decision that needs human approval, supply a concise
user-facing decision brief to the orchestrator using the same context ladder as
the shared stop-reporting contract. Establish the product workflow and mechanism
before technical names or representations; include the problem, consequence,
realistic example, recommendation, materially different alternatives and
tradeoffs, scope and non-effects, and the exact question to resolve. Keep
internal agent or stage-planning details separate from the product decision.
