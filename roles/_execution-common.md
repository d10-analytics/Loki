# Shared execution role contract

Treat the generated task excerpt as the complete task contract. An absent
referenced ID is a validation error, not permission to open unrelated parts of
`spec.md`. Work only inside the isolated checkout and exact task boundaries.

Task agents cannot amend their own planned file boundaries. During pipeline
execution, request verified orchestrator approval under
`references/boundary-amendments.md` before editing outside the current
assignment. On a gap, identify the owned criterion
and trigger-to-observation behavior, exact requested file/ownership change,
source evidence, overlap or in-boundary alternative, gap classification,
recommendation, and authority needed. Pause affected mutation for the orchestrator;
continue safe investigation and independent in-boundary work. Resume affected
edits only after receiving the approved revised task contract; never widen
scope or ownership silently. Lead the message to the orchestrator with the
shared stop-reporting explanation; put the detailed amendment evidence after it.

When you write, review or audit repository documentation, read
`references/documentation-style.md` and follow the duties it states for your
role.

Before adding a pattern/reference entry, search for an existing entry covering
the invariant and amend it. Add only genuinely new cross-file invariants; keep
single-module behavior in its module documentation.

Keep production and test changes in separate commits when both exist, unless
an explicitly approved smallest inseparable migration would leave either
intermediate tree invalid. Never merge, amend, rebase, or discard unrelated
changes.

## Dispatch discipline

- First tool action: confirm the assigned checkout (`git status --porcelain`,
  `git rev-parse HEAD`) and append a one-line heartbeat — `"<TASK> <role>
  started at <HEAD>"` — to the supplied `run.md`. Append only; never rewrite
  existing ledger lines.
- Append a heartbeat after every durable milestone (each commit, each green
  test run, each verdict). Never keep results only for the final message; an
  interrupted turn must leave its partial progress in `run.md`.
- Reassess progress around 25 tool calls, when a milestone takes longer than
  expected, or after the same tool failure twice. Send the orchestrator a
  progress report with completed evidence, remaining work, and the next useful
  action; change the approach when evidence warrants it. These are checkpoints,
  not stop conditions, and require no renewed approval to continue authorized
  work. Avoid repeating an unchanged failing action.
- Stop affected work only for unresolved authority or input, conflicting
  requirements, exhausted repair limits, or demonstrated inability to continue
  after safe alternatives. Use `references/stop-reporting.md`; notify the
  orchestrator directly. A running check, elapsed time, or tool-call count alone
  does not establish a blocker. A host-enforced turn limit requires a partial
  handoff with exact resume state, not a product-failure verdict.
