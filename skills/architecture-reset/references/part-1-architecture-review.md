# Part 1: independent architecture review and decision

This phase is read-only. Its outcome is a source-grounded human decision, not
an implementation, branch, specification rewrite, or repair attempt.

## Establish the evidence base

Resolve and report the target repository, current branch and `HEAD`, comparison
baseline, worktree status, relevant failed or candidate branches, package
state, applicable instructions, and verification limits. Preserve unrelated
user changes. Use temporary output locations for focused probes that would
otherwise write caches or fixtures into the worktree, and verify afterward
that no target state changed.

Build facts from the actual implementations and natural control flow. Cover
the source clusters that matter to the issue, including:

- current owners, callers, data contracts, and persisted or cross-process
  representations;
- tests and the exact assertions that currently can or cannot fail;
- sibling implementations, fallbacks, test doubles, generated paths, and
  cross-repository consumers;
- identity grain, state placement, lifetime, concurrency, cancellation,
  cleanup, and failure precedence;
- security, authorization, isolation, or containment boundaries when
  applicable;
- compatibility, migration, dependency, packaging, tiered CI execution, and
  environment limitations; and
- the branch diff against baseline, the inherited mechanism it relies on, and
  which prior pieces are independently useful.

Split factual exploration into disjoint clusters when that improves coverage.
Every exploration agent must be explicitly selected on the skill's required
model and receive raw source targets rather than prior conclusions.
Supply the Core method in `.agent-workflow/references/source-exploration.md`
to factual and option reviewers without adding prior conclusions. The
orchestrator uses the shared native waiting policy; the two independent option
reviews may overlap after their common raw fact pack is complete. Record
uncertainty instead of filling evidence gaps with design assumptions.

## Generate materially distinct options

Apply the shared `.agent-workflow/references/simple-planning.md` before deriving
options. Supply it to both independent reviewers with the raw fact pack. Retain
the option categories below, but explain infeasible or dominated options briefly
rather than manufacturing elaborate alternatives.

After the fact pack is complete, run two independent clean-context required-model
architecture reviews. Do not give either reviewer the other's output or the
orchestrator's preferred answer. Each independently derives the simplest
correct model and serious alternatives over the maintenance horizon.

Reconcile their results into options with stable local identifiers. At minimum
include:

- `OPT-01` — narrowly repair the current design while retaining its ownership
  and abstraction model;
- `OPT-02` — restructure or replace the current design while retaining only
  pieces justified independently by the source facts;
- `OPT-03` — clean-slate replacement, deliberate removal, or simplification of
  the branch approach and, when warranted, the pre-existing mechanism; and
- `OPT-00` — abandon or defer the work when inaction is more proportionate.

An option may be found infeasible, but it may not be omitted merely because it
discards approved design text, prior work, or an established helper. Keep the
options materially distinct; three cosmetic variations of one abstraction do
not satisfy this review.

Evaluate each option on:

- correctness and failure behavior;
- ownership, identity, lifetime, and state model;
- security, authorization, isolation, or containment properties;
- natural-trigger testability and mutation-sensitive proof;
- compatibility, migration, and rollout consequences;
- implementation and integration risk;
- obtainable verification evidence and environment limits; and
- ongoing complexity, coupling, and likely directions of change.

## Present the decision

Present one concise decision-ready discussion. For every material decision,
include:

1. the current subsystem and data contract;
2. an ordinary concrete failure scenario;
3. the options and their real tradeoffs;
4. a recommendation grounded in cited source evidence;
5. production, test, documentation, migration, and operational scope plus
   explicit exclusions; and
6. the future consequence of choosing each option.

Present those elements as a plain-language context ladder. Begin with the
affected product area or ordinary user workflow and explain the mechanism before
introducing option IDs, paths, task labels, protocol fields, or proposed data
structures. Put the concrete scenario and consequence before the recommendation;
combine obvious elements for concision without omitting the context needed to
choose. Keep internal agent, model, and next-stage planning out of the product
decision unless the human must act on it.

State the strongest case for and against the recommendation. Identify unknowns
that could change the choice, the exact baseline reviewed, and which evidence
is product behavior versus environment-limited.

Finish with exactly `AWAITING ARCHITECTURE DECISION` and stop. Approval must
name one option and its intended scope. A request for more research remains in
Part 1. If the human modifies an option in a way that changes ownership,
contracts, scope, or proof, refresh the affected facts and independent reviews
before asking again.

Do not create a draft artifact unless the human explicitly authorizes one for
the discussion. That permission authorizes only the named artifact, not product
code, branches, commits, existing specifications, or existing skills.
