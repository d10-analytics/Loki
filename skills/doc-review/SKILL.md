---
name: doc-review
description: Review a plan, audit, decision log, remediation document, architecture note, or other working document and resolve every human decision one at a time with evidence and options. Resume from decisions already recorded in the document, optionally verify code-dependent claims, audit interactions among decisions, and update the source document after approval. Use for decision-oriented documents that are not best handled as a full coding-spec critique.
---

# Review a decision-oriented document

Read `~/.agent-workflow/references/stop-reporting.md`
and apply its 2–4 sentence explanation at decision pauses and blockers. Include
the same contract in delegated assignments.

Under `dsh`, delegated agents in this skill are `dsh` subagents, which run the
parent's T1 `dsh` route (AGENTS.md **Model tiering**).

Read the entire document and determine its type, repository context, structure,
decision markers, and existing status mechanism.

## Extract and resume

Find explicit OPEN/TBD/TODO/decision-needed items, unresolved options,
contradictions, implicit ambiguity, and missing decisions required by the
document's stated goal. Recognize existing resolved/decided/wontfix/done
statuses and any `doc-review:decisions` (or legacy `review-document:decisions`) tracking block; skip resolved
items unless the user asks to revisit them.

When a decision depends on repository behavior, delegate a bounded read-only
verification and show the evidence. For a coding spec needing comprehensive
behavior and reuse analysis, recommend `$spec-critique` instead.

## Walk through

Give an overview with total, resolved, and remaining counts. If more than six
items remain, group them into thematic packets. Present exactly one item at a
time with source text, evidence, two to four options, and a clear recommended
default. Wait for the user's answer.

Recommend the most thorough option within scope. Any deferral must name the
work, tracking location, and concrete trigger. Never ground a recommendation
in unverified behavior.

## Cross-decision audit

For four or more decisions, spawn a high-reasoning read-only agent to check
every pair for contradictions, gaps, ordering constraints, and redundant
resolutions. Handle HIGH findings one at a time; batch MEDIUM/LOW findings.
For fewer decisions, perform the same check directly.

## Apply and track

After decisions are complete, update the document in its native structure and
append or update:

```markdown
<!-- doc-review:decisions
- item-id: resolution summary (YYYY-MM-DD)
-->
```

Report decisions made, remaining items, and new interaction findings. Preserve
resume state for the next invocation.

For specification packages with an explicitly established active successor, apply
`~/.agent-workflow/references/superseded-packages.md`
rule: archive the predecessor and update affected links while preserving review
history. A failed or paused package alone is not evidence of supersession.
