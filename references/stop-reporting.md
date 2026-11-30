# Explain every stop

Whenever work stops or yields with requested work still outstanding—because of
a blocker, approval gate, boundary gap, failed check, dispatch limit, or missing
input—send a plain-language explanation. Use 2–4 sentences for a routine
operational blocker or partial handoff. For a material product, design,
architecture, ownership, scope, or behavior decision, use the decision contract
below instead of compressing it to that sentence range. This also applies to an
intentional stage handoff requiring someone else to act. A status marker, tool
error, ledger entry, or cryptic one-line verdict is not the explanation.

The explanation must convey:

- why work is stopping, with the concrete blocker and its source;
- the high-level impact and what is complete versus still blocked;
- the recommended next action and why it is the narrowest correct resolution;
- who can take that action, any exact decision or authority needed, and how
  work resumes afterward.

Use familiar terms before task IDs and paths. Include a materially different
alternative only when it helps the decision. Keep detailed evidence, exact
paths, commands, and required machine-readable markers below the explanation
or in their prescribed report; those do not replace the plain-language
explanation.
Preserve exact artifact schemas and required terminal markers.

## Material decision pauses

Before asking for approval or a choice, give a concise decision explanation in
this order:

1. orient the user to the affected product area or ordinary user workflow;
2. explain the relevant mechanism in plain language, defining necessary terms;
3. state the concrete problem and its practical consequence;
4. give one realistic example;
5. present the recommended solution and why it fits;
6. compare only materially different alternatives and their tradeoffs;
7. state what the decision changes, excludes, and does not authorize; and
8. finish with one exact decision question.

Begin with product behavior, not an internal label, path, task ID, protocol
field, option identifier, or proposed data structure. Combine obvious elements
when that improves flow, but do not let concision remove the context, rationale,
example, or consequence needed to make the decision. Keep internal agent,
model, and stage-planning details out of the decision unless the user must act
on them.

For example: "The implementation needs to update the shared decoder, but the
approved file boundary permits only its caller. The caller change is ready;
the decoder change and its verification remain blocked. I recommend adding
the decoder to this task because both paths must use the same validation rule.
The orchestrator can approve this if it is a scope-preserving amendment with
no ownership overlap; otherwise the owner must approve the boundary change
before implementation resumes."

## Delivery and ownership

A delegated agent sends this explanation to the orchestrator as soon as it
decides to stop, using the available message channel, and repeats it in its
final response. In a headless run without a message channel, the explanation
is delivered as the final response and the orchestrator relays it. Record
supporting state in the existing ledger when authorized;
never rely on a file write as notification. A dispatch/time limit is a partial
handoff, not evidence of a product failure; name the last completed milestone
and the remaining work.

## Orchestrator relay and waiting

The orchestrator promptly translates a delegated stop into a user-facing
update; a subagent message is not assumed visible to the user. If the
orchestrator already has authority to resolve it, explain the resolution and
continue without asking the user to approve it again. Otherwise finish safe
in-scope investigation, then give the applicable explanation and ask for the
exact missing decision. Continue independent authorized work while the affected
action is paused. Every delegated assignment must include this contract,
directly or through the shared role contract.

If an agent disappears without a report, inspect available agent state, ledger,
and terminal evidence and explain what is known, what remains unknown, and the
recommended recovery. Do not infer success, failure, or a hang from silence.
During active work, provide a concise progress update at least every 60
seconds where the host allows it. For `critique-spec`, `spec-pipeline`,
`architecture-reset-repair`, and `spec-retro`,
intentional native waiting follows `WORKFLOW.md`'s **Native delegation and
waiting** section instead of manufacturing unchanged-status updates: explain
the delegation and pending next step, let the harness wait or idle for
automatic continuation, and report meaningful progress, completion, failure,
or a blocker when delivered. A native wait is not an approval pause, abandoned
task, or successful final handoff.

Do not wake the model, poll workers, or interrupt foreground work solely to
produce a 60-second heartbeat during that wait. Necessary worker progress
checks use 15-minute intervals; completion, blockers, and user input are handled
promptly rather than held for the interval. Preserve higher-priority host
reporting and tool-wait limits and explain any conflict preventing passive
waiting. Other workflows retain the active-work reporting cadence and avoid
blocking waits that prevent it. Waiting on a running check is not itself a
reason to stop the task.
