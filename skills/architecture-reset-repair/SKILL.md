---
name: architecture-reset-repair
description: Independently reassess a failing implementation, exhausted repair cycle, or suspect subsystem architecture; compare narrow repair, restructure, and clean-slate removal or replacement options, stop for an explicit human decision, then plan and execute only the approved approach. Do not use for routine bounded fixes or already-approved queued specifications with no new architectural evidence.
---

# Architecture-reset repair

Read `~/.agent-workflow/WORKFLOW.md` and every
instruction file applicable to the target repository. Treat the shared
workflow as the artifact, Git, verification, and evidence contract, but do not
delegate through its platform-fixed agent adapters.

Read `references/source-exploration.md`'s Core method and `WORKFLOW.md`'s
Native delegation and waiting section in the shared `.agent-workflow` tree.
Load optional navigation details only when useful. Part 1's independent option
reviewers may run concurrently from the same raw facts; disposable dependent
reviews may use native foreground execution where supported. In Part 2 retain
reusable design and repair roles across follow-ups; fresh roles still require
independent contexts. Architecture approval leads directly to detailed design.
Use native completion
waits and 15-minute necessary progress checks, respecting host limits and
prompt completion/blocker delivery. None of this changes the model invariant.

Use this skill when a concrete issue, failed branch, exhausted repair cycle, or
existing subsystem raises a credible question about the architecture itself.
Do not use it for an ordinary bounded defect whose owners and contracts remain
sound, initial specification critique, routine execution of an approved queued
specification, or retrospective review of a completed branch.

## Model invariant

For option review and approved planning, apply the shared
`.agent-workflow/references/simple-planning.md` within the existing roles and
artifacts. Require concrete necessity for added mechanisms and preserve all
applicable behavior and proof; simplification grants no scope change.

Every delegated role in this skill uses the host's required model, set
explicitly on each spawned agent so the override is effective:

- Claude Code: the T3 model (AGENTS.md **Model tiering**). Pass
  `model: "opus"` and this skill's `effort` (AGENTS.md **Model tiering** efforts
  table) on every Agent call and confirm it resolves to the T3 model;
  never use a fork, which inherits the
  parent's model.
- `dsh`: the T3 model in headless Claude Code runs dispatched and
  awaited as `~/.agent-workflow/references/hosts/dsh.md` describes, using
  `--model <T3 model ID> --effort <efforts-table value>` in place of `--agent <role>` (the platform-fixed
  adapters below are excluded). The parent stays on its DeepSeek route.

Use a model-selectable read-only agent type for factual exploration,
a default agent for analysis and planning, and a worker for implementation;
give each only the raw evidence and role context it needs.

Do not spawn the `design-reviewer`, `critique-planner`, `critique-closer`,
`task-implementer`, `task-reviewer`, `implementation-audit`, or `spec-retro`
adapters. When their
perspective is needed, spawn a fresh agent on the required model and give it
the matching canonical role contract under `.agent-workflow/roles/`. The same
rule applies to explorers, planners, implementers, reviewers, and forward-test
evaluators. If the required model is unavailable for any delegated role,
including on a host with no mapping above, stop before using a substitute and
disclose the limitation.

## Route by approval state

- With no approved architecture option, read and follow
  [Part 1](references/part-1-architecture-review.md). Do not read Part 2 and do
  not modify product code, tests, branches, specifications, existing skills, or
  workflow files.
- After the human explicitly approves one named option and scope, read and
  follow [Part 2](references/part-2-approved-implementation.md). Revalidate the
  approval and source baseline before creating a plan or changing state.

An architecture approval authorizes planning, not unseen implementation
details. Product implementation begins only after the resulting plan receives
explicit human approval. A materially changed option or source fact returns to
Part 1.

## Authority and invariants

- Treat the product problem, current branch approach, existing specification,
  and pre-existing repository mechanisms as separate hypotheses. None is
  correct merely because it already exists or was previously approved.
- Make abandoning the branch approach, replacing an inherited mechanism,
  simplifying or deleting machinery, and abandoning or deferring the work
  first-class outcomes.
- Preserve failed commits and branches as forensic evidence. Never amend,
  rebase, reset, discard, or merge them. Publish only the approved working
  feature branch under shared `references/verification.md`, not unrelated forensic
  branches. Reuse a prior commit only when
  the approved plan names it and independent review confirms its assumptions.
- Distinguish `PASS`, `PRODUCT FAILURE`, `UNKNOWN / ENVIRONMENT-LIMITED`,
  `AWAITING PUSH AUTHORIZATION`, and `AWAITING CI RESULT`. Nonterminal sandbox,
  browser, network, host, or CI evidence is never a pass.
- Follow shared `references/verification.md` for tiered CI execution, evidence
  reuse, and ordinary feature-branch pushes during authorized implementation.
  Merges, force-pushes, and main/default-branch pushes require explicit approval.

## Artifacts

Part 1 is conversational and creates no artifact by default. If the human
explicitly authorizes a cross-session draft, prefer one successor `spec.md`
intended to become the Part 2 authority; do not create a narrative side report
or edit the failed package, except for explicitly authorized archival under
`references/superseded-packages.md`.

Part 2 uses the shared workflow's single-file specification and execution
artifacts. A structural reset creates a successor package and archives its superseded
predecessor under `references/superseded-packages.md`, retaining review
history and forensic branches. A narrow repair may resume the existing package
only when its approved requirements, criteria, boundaries, and verification
matrix remain valid. Existing workflow cleanup rules apply; this skill adds no
new permanent report type.
