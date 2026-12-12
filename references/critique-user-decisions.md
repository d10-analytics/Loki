# Required user decisions and specification size

Companion to `references/critique.md` (step 4). Design reviewers, planners, and
closers apply the same rules when checking the recorded answers.

Two different facts shape a design. Never use one to answer the other:

- **Who depends on it today** sets what is owed to existing installations:
  migration, compatibility, and notice.
- **Who it is built for** sets what the design must do well: the users,
  concurrency, permissions, failure handling, and documentation it must support.

## Product status

Both facts come from the target product's row in the workspace `AGENTS.md`
**Product status** table, which the authority snapshot carries. The owner
maintains that table, so a row is the user's answer. Repository contents,
release tags, version numbers, and existing migration code are not. Apply the
row's defaults without asking:

| Status | Who depends on it today | Existing formats and interfaces | Temporary breakage |
| --- | --- | --- | --- |
| `unreleased` | Only the owner | Replace directly; no migration or compatibility | Within a branch only |
| `public` | Assume outside users who cannot be listed or contacted | Ask question 1 before breaking one they can rely on | Within a branch only |
| `released` | Installed customers | Ask question 1 before breaking one they can rely on | Within a branch only |

An interface outside users can rely on is a documented command, option, output,
configuration key, saved file, or importable API. Internal code is not one.

State the status, the audience, and the resulting defaults in one or two
sentences, then continue. Ask only what the row does not settle:

- **No row for the product:** ask for its status and audience, and propose the
  row to add.
- **Saved data would be lost:** the change would discard or reset the owner's
  saved data that the product cannot recreate. Ask question 1, naming the items.
  A status is never deletion authority.
- **An outside interface would break** on a `public` or `released` product: ask
  question 1, naming the interface.
- **One branch cannot hold the work**, so main would be broken between merges,
  or a commit inside the branch must not break the feature: ask question 2.

An answer in the user's own words is an answer. Map it, state the mapping in one
sentence, and continue. "Pre-release" means `unreleased`. Ask a follow-up only
when two readings would produce different designs, and name that difference.
A current statement from the user overrides the row; point out the stale row.
Reuse answers already given for this effort. Older packages number them
differently: 1 is current users, 2 is existing items, and 3 is temporary
breakage, with the same letters for 2 and 3 as below. An older "Others" answer
that names only future customers describes the audience, not present dependents.

Ask triggered questions together, with the wording and option letters below.
First give the context the material-decision contract requires: the affected
workflow, the named items at stake, and a concrete example of what would be lost
or stop working. Continue safe fact gathering while an answer is pending, but do
not choose the architecture that depends on it or finalize decomposition.

1. **Existing data, configuration, and interfaces.** “What must happen to the
   existing data, configuration, or interfaces this change affects?”
   - **A. Nothing to preserve** — replace directly; the named existing items
     may be discarded or reset.
   - **B. Manual redo** — replace directly; affected users redo setup through
     documented steps; no migration code.
   - **C. One-time migration** — convert existing items once; no ongoing
     support for the old form.
   - **D. Keep old and new working** — compatibility for a stated period for a
     named consumer, or for a `public` product's assumed outside users.
2. **Temporary breakage.** “May the affected feature be broken while this work
   lands?”
   - **A. Across merges** — may stay broken between smaller specs merged into
     main until the named restoration spec lands.
   - **B. Within a branch only** — intermediate commits may break it; every
     merge into main must leave it working.
   - **C. Never** — every commit keeps it working.

"Nothing to preserve" covers only the items named in the context. Having users
does not mean every change needs a migration. "Across merges" makes the
restoration spec in the split plan the restoration point.

## Design for the audience, not for today's user count

- **Never add machinery for future users.** Migrations, dual paths, adapters,
  version negotiation, staged deprecation, and backfills need a present
  dependent. On an `unreleased` product, changing a format or interface costs
  only the code edit.
- **Never cut what the audience needs because nobody uses it yet.** "Only the
  owner today" does not justify dropping concurrent users, permissions, failure
  handling, or documentation that the audience requires.
- **Settle now what becomes expensive after release:** stored formats,
  client/server contracts, public APIs, install layout, and permission
  boundaries. Where the change touches one, recommend the shape the audience
  needs even when it costs a larger refactor now.
- **Keep the rest as simple as the present need allows.** Internal structure
  stays cheap to change after release. Future maintainability alone does not
  justify an abstraction there, and the change does not extend to contracts it
  otherwise leaves alone.

When a refactor's cost is weighed against maintainability, say which of these
groups each affected part belongs to, and what the same change would cost after
release.

## Public repositories

Treat every `public` target as published from its first push. Give its spec an
anti-requirement that nothing in the shared role contract's **Public
repositories** list reaches the repository, and a proof that the outgoing diff
and messages were checked. The specification itself stays in private storage.

## Record the decisions

Record the product status, its audience, the treatment of existing items, and
the breakage boundary as `D-` decisions in `spec.md`, each with its source (the
status row or the user's answer) and rationale. Include an explicit
migration/no-migration conclusion. Name the audience separately from present
dependents; never write that other installations exist unless one does or the
status is `public` or `released`.
Translate them into R-/AR-, AC-, dependency, and verification obligations so
fresh roles and generated task excerpts receive the actual policy. Ask again
only when new scope or evidence materially exceeds the recorded decision.

## Temporary breakage and specification size

Approved temporary breakage is an intentional intermediate acceptance state.
Name its expected failing behavior/checks, the unaffected guarantees, and the
restoration deliverable and proof. Report expected failures as such, never as
passing tests; unrelated failures remain defects. Reconcile any conflicting CI,
branch, or workflow gate explicitly before queueing rather than silently skipping
checks or promising a merge that the applicable authority forbids. This decision
does not itself authorize implementation, merge, release, or data deletion.

Before task planning, assess the complete proposed branch: production changes,
tests, generated artifacts, documentation, platform proof, and repair risk.
Separate independently acceptable outcomes into focused specs and branches with
their own acceptance and integration points. A removal-only spec may be such an
outcome when its temporary loss of functionality is explicitly accepted. Small
tasks or task branches inside one large final branch are not a specification
split. A forecast around 10,000–15,000 added lines requires a concrete split
proposal and explicit user disposition before proceeding as one spec; this is a
warning threshold, not a target or permission for smaller but incoherent scope.
Consider subsystem and uncertainty breadth even when the line estimate is low.

Present the split recommendation using the recorded continuity and migration
decisions. Keep work coupled only where a concrete requirement still demands it;
do not invent compatibility machinery merely to keep intermediate trees working
when the user permits breakage. Each child spec includes proof of its own accepted
state and dependencies; the restoration spec owns end-to-end recovery of the
promised behavior. Resolve proposed scope changes with the user before rewriting
the package into separate specs. Reassess size when design or repair expands it.
