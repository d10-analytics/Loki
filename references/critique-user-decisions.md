# Required user decisions and specification size

Companion to `references/critique.md` (step 4). Design reviewers, planners, and
closers apply the same rules when checking the recorded answers.

For every critique, explicitly establish the three decisions below with the
user before recommending scope or decomposition. Reuse clear answers already
given for this effort; do not repeat answered questions on resume. Repository
contents, release tags, existing migration code, and an agent's preference
cannot supply the user's answers. Unknown is not yes or no. Continue safe fact
gathering while an answer is pending, but do not choose dependent architecture,
add migration work, or finalize decomposition.

Present all three questions together in one multiple-choice prompt, using the
fixed questions, option letters, labels, and order below verbatim every time.
Use the host's multiple-choice tool when available (one question per entry,
free-text "Other" permitted); otherwise list them numbered with lettered options
and accept a compact reply such as `1B 2A 3B`. Never add, drop, reword, reorder,
or mark options; state any evidence-based expectation in the context instead.
Before the prompt, give the brief effort-specific context the material-decision
contract requires: the affected workflow, the existing data, configuration, or
interfaces at stake, and a concrete example of what would stop working during
a removal/replacement sequence in this effort (for example, removing an old
launcher in one branch and restoring launch through its replacement in the next).

1. **Current users.** “Who currently uses or depends on the affected feature or
   project?”
   - **A. Nobody yet** — not in use or deployed, including by you.
   - **B. Only you** — your own use, data, or configuration; no other users or
     deployments.
   - **C. Others** — other people, installations, or downstream consumers
     depend on it.
2. **Existing data, configuration, and interfaces.** “What must happen to the
   existing data, configuration, or interfaces this change affects?”
   - **A. Nothing to preserve** — replace directly; the named existing items
     may be discarded or reset.
   - **B. Manual redo** — replace directly; affected users redo setup through
     documented steps; no migration code.
   - **C. One-time migration** — convert existing items once; no ongoing
     support for the old form.
   - **D. Keep old and new working** — compatibility for a stated period for a
     named consumer.
3. **Temporary breakage.** “May the affected feature be broken while this work
   lands?”
   - **A. Across merges** — may stay broken between smaller specs merged into
     main until the named restoration spec lands.
   - **B. Within a branch only** — intermediate commits may break it; every
     merge into main must leave it working.
   - **C. Never** — every commit keeps it working.

Interpret answers strictly. 2A is reset/discard authority only for the items
named in the context; absence of users is not deletion authority, and having no
external users does not make the user's own saved data disposable. 2C and 2D
require the identified need and, for 2D, the consumer and period; having users
does not mean every change needs a migration. Do not add dual paths, adapters,
version negotiation, staged deprecation, or backfills for hypothetical
consumers. 3A makes the restoration spec in the split plan the restoration point.
Treat an "Other" answer that does not map unambiguously to one option, or an
incoherent combination such as 1A with 2D, as unanswered and ask one short
follow-up. Never infer permission or refusal.

Record the answers, by option letter and label, and rationale in `D-`
decisions in `spec.md`, including an explicit migration/no-migration conclusion
and the permitted breakage boundary.
Translate them into R-/AR-, AC-, dependency, and verification obligations so
fresh roles and generated task excerpts receive the actual policy. If there is
no transition to perform, record that conclusion from the user's answers rather
than silently omitting the questions. Ask again only when new scope or evidence
materially exceeds the recorded answer.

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
