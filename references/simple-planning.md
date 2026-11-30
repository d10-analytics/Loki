# Prefer the simplest sufficient design

Use during critique sanity/design, planning, and closure, and architecture-reset
option review and approved planning. Apply within existing stages and artifacts;
this adds no reviewer, approval gate, report, or permission to change scope.

Before deriving mechanisms, skim
`<spec-root>/Lessons_Learned/README.md`
and read only cases matching the present decision. Lessons are hypotheses and
discrimination checks, not current source facts or universal prescriptions.

## Establish the simple candidate

Start with the ordinary workflow, required observable outcome, and existing
authoritative owner. Consider preservation, derivation, a direct existing
operation, reuse, and deletion before inventing coordination or infrastructure.
Describe the simplest sufficient candidate briefly before elaborating alternatives.
For temporary filtering, hiding, reordering, or substitution, distinguish the
authoritative container from a disposable working view. Test keeping and directly
restoring the original before designing reconstruction bookkeeping; account for
object identity, nested lifetimes, and whether structural edits must persist.

For each significant new state copy, identifier, registry, cache, callback,
synchronization step, reconstruction algorithm, fallback, or abstraction layer,
identify the supported input/event sequence or concrete contract constraint that
requires it and why the simpler candidate cannot satisfy that need. Present
consumers, duplicated invariants, measured limits, and supported deployment
constraints can justify machinery. Speculative consumers, generic robustness,
uniformity, or future flexibility alone cannot. Compare interacting state and
maintenance obligations, not merely line count, file count, or number of tasks.

## Filter applicability before elaboration

A case affects the design when the approved contract requires it, supported
behavior can reach it, or a credible failure threatens a required safety or
integrity guarantee. A past incident is not required: real concurrency, crashes,
malformed boundary input, and cancellation can matter before they occur in use.
Name the relevant trigger and consequence. Unsupported mutation, hypothetical
future platforms, and impossible internal states do not silently become new
requirements. Investigate material uncertainty with focused source inspection or
an authorized probe rather than adding defensive machinery by default.

When explicit rejection meets the contract, prefer it to invented recovery unless
recovery serves a demonstrated need. Do not weaken required guarantees or remove
reachable error paths to shorten a plan. Preserve all applicable contract-domain
and composition proof; exclude irrelevant dimensions before expanding matrices,
using a short reason where applicability needs explanation. Do not add behavior,
criteria, tests, or tasks just to fill a checklist.

## Challenge mechanisms in existing reviews

The design reviewer and closer ask whether a mechanism can be removed or replaced
while preserving required behavior and making correctness easier to establish.
A simplification finding must describe the concrete simpler alternative, its
preserved obligations, and the avoidable state, coupling, or failure modes; mere
preference is advisory. Keep evidence-backed necessary extraction and supported
public/dynamic entry points. Zero static callers alone does not justify deletion.
Repeated patches maintaining one fact warrant checking its owner before another
compensating mechanism. Reopening approved decisions retains existing evidence
and human-decision rules.

Keep required architecture-reset alternatives, including removal and deferral,
but reject infeasible or dominated options concisely with evidence instead of
inventing implementation detail to make every option equally elaborate.

## Plan behavior, leave ordinary mechanics open

Specify ownership, observable semantics, compatibility-sensitive interfaces,
necessary ordering, and discriminating proof precisely. Prescribe private helper
names, internal call shapes, instrumentation, or decomposition only when that
choice protects an actual contract. State the reason beside the decision rather
than repeating implementation detail throughout the plan. Keep coherent vertical
tasks and intermediate states consistent with the user's explicit transition
decisions; fewer or broader tasks are not inherently simpler. During critique,
apply `references/critique.md`'s required questions about current users,
migration needs, and temporary breakage before choosing those constraints.
Do not assume continuous operation or migration is required. Prefer smaller
specifications with separate acceptance points, including deliberate removal
and later replacement when the user permits that temporary broken state.
Use existing decision, criterion, and review records for this reasoning.
