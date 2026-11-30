# Claude Code dispatch and waiting

Read this file only when orchestrating in an interactive Claude Code session.
It supplies the host mechanics for `WORKFLOW.md`'s **Native delegation and
waiting** and for the stage authorities' delegation sections.

- Dispatch each role with the `Agent` tool and `subagent_type: <role-name>`
  (for example `task-reviewer`). The adapter in `.claude/agents/` carries the
  role contract, model pin, and tool allowlist; the assignment supplies only
  the generated context, checkout, mode, and ledger path.
- Send an approved parallel wave as several `Agent` calls in one message.
  Background agents notify on completion; do not poll, list agents, or re-read
  files to check on them.
- A role that must continue later (design reviewer phase 2, retrospective
  phase 2, a continuing planner, repair follow-ups to the same role) receives
  its follow-up through `SendMessage` to the same agent. A role contract
  requiring independence gets a new `Agent` call. Never use a fork for a role:
  a fork inherits this conversation, which breaks cold review and withholding.
- When no independent work remains, end the turn with a short pending note and
  resume on the completion notification.

## Implementation runs

The implementer is the T2 `task-implementer` adapter (AGENTS.md **Model
tiering**). Dispatch one `Agent` call per task with
`subagent_type: task-implementer`, each in that task's worktree, and an approved
wave as separate concurrent calls. Embed the generated task excerpt in the
assignment; the adapter carries the canonical contract. The lead dispatches
`haiku` workers for the edits as `_common.md` **Third-level workers** allows.
A bounded follow-up to
the same task goes to the same agent through `SendMessage`. If the adapter
cannot be dispatched, report the blocker and wait (AGENTS.md **Fallbacks**).

## Stage-specific runs

- Critique: keep the design reviewer's agent after sanity and send the design
  assignment to it only after affirmation (immediately for a standing
  `PROCEED_TO_DESIGN`). Planners, closers, and each repair-verification closer
  are new `Agent` calls.
- Execution: implementers per **Implementation runs** above; reviewers, repair
  verifications, and the audit are `Agent` calls; fixer escalation follows
  `references/execution-repair.md`.
- Retrospective: start the cold reviewer as a new `Agent` call, which inherits
  no conversation, and send phase 2 to that same agent after the checkpoint
  write.
