# DeepSeek Harness (`dsh`) dispatch and waiting

Read this file only when orchestrating under `dsh`. It supplies the host
mechanics for `WORKFLOW.md`'s **Native delegation and waiting** and for the
stage authorities' delegation sections.

The parent runs `dsh`'s T1 route (AGENTS.md **Model tiering**). Role work is
dispatched by role type:

- **Implementation runs** (`task-implementer`, including every bounded repair
  implementation) run on the T2 `dsh` route as `dsh` subagents (AGENTS.md
  **Model tiering**). The adapter model pin would otherwise force a Claude run.
  Use the subagent tool for one run per task in that task's worktree. Dispatch
  an approved wave as separate concurrent runs. The tool takes no model
  argument. The run uses this session's default model, which is the T2 `dsh`
  route. The assignment carries the generated task excerpt, checkout, mode,
  ledger path, and any repair or amendment state. It names the canonical
  contract to read and follow: `.agent-workflow/roles/task-implementer.md` plus
  every file its `adapter-includes` block names. A bounded follow-up to the
  same task continues the same subagent id where the host permits it.
  Otherwise, dispatch a fresh run with the same contract and state. The
  implementer's `effort` pin governs its Claude adapter run. A `dsh` subagent
  has no effort setting. Where the host exposes nested workers, the implementer
  may dispatch them. Where it does not, the implementer makes every code and
  test edit itself, as its contract already permits.
- **Claude role runs** (`design-reviewer`, `critique-planner`,
  `critique-closer`, `task-reviewer`, `implementation-audit`, `spec-retro`) are
  headless Claude Code runs under the adapter model pins, because `dsh`'s
  subagent tool cannot address Claude models. `task-reviewer` stays a Claude
  run even though its tier is T2, so review never shares the implementer's
  model. Dispatch each run through the generic background job tool:

```bash
cd <workspace> && claude -p --agent <role-name> \
  --add-dir "<spec-root>" --permission-mode auto --permission-prompts none \
  --output-format json --max-turns 300 --session-id <fresh uuid> \
  "<assignment text>"
```

On a workspace machine, start every run from the workspace root: project
subagents are discovered by walking up from the working directory to its
repository root, and a product clone or task worktree is its own repository, so
a run started inside one cannot resolve `--agent <role-name>`. On a user-level
machine the adapters live in `~/.claude/agents/`, so `--agent <role-name>`
resolves from any working directory and `<workspace>` is the repository root
the run starts in. The assignment text names the assigned checkout, which the
role enters with `cd` in its own commands; checkouts under the workspace need
no `--add-dir`, while the specification root does.

Record each run's session id beside its job id. A role that must continue later
(design reviewer phase 2, retrospective phase 2, a continuing planner, repair
follow-ups to the same role) is resumed by that id:

```bash
cd <workspace> && claude -p --resume <same uuid> \
  --add-dir "<spec-root>" --output-format json --max-turns 300 \
  "<follow-up assignment>"
```

A role contract requiring independence gets a new run with a fresh session id.
Dispatch an approved parallel wave as separate background jobs before waiting.

Wait with `job_output` on the actual job id, `wait: true`, and
`timeout_ms: 900000`; never poll between waits. A job id is never a subagent
id or a session id. Respect the configured wait cap; shorter capped returns do
not justify extra progress polls. The result is the run's terminal JSON output
plus the artifacts the role wrote (`run.md`, `spec.md`, `review_report.md`,
`retrospective.md`); collect both before advancing. An error result, nonzero
exit, or turn-limit stop is a partial handoff to diagnose, not a pass.

Headless runs have no mid-run message channel. A role's
`references/stop-reporting.md` explanation is its final response (the JSON
`result`); the orchestrator relays it to the user. Heartbeats and progress go
to `run.md`. A role needing an orchestrator decision mid-run (for example a
boundary amendment) finishes safe in-boundary work, ends its run with the
request, and receives the answer by resume of the same session id.

Allow the parent to idle for automatic resumption when no independent action
remains and the host supports it. Do not emulate waiting with `sleep`,
repeated `list_agents`, status requests, or file re-reads, and do not treat a
run of automatic goal rounds while a job is running as evidence of a stall.
Do not add a sleep loop or change job settings to imitate notifications.

## Stage-specific runs

- Critique: run the design reviewer's sanity phase as one `claude -p --agent
  design-reviewer --session-id <uuid>` run and retain that id. Await its job
  result, present the sanity recommendation, and resume that session with
  `--resume <uuid>` for the design assignment only after affirmation; under
  the standing `PROCEED_TO_DESIGN` policy, resume it immediately after
  reporting the recommendation. A fresh planner or closer is a new run with a
  fresh session id. A continuing planner for authorized repair rounds is
  resumed by its retained session id. Each repair verification is a new closer
  run with a fresh session id.
- Execution: implementers are `dsh` subagents on the T2 route. Reviewers,
  repair verifications, and the audit are headless Claude Code runs as above.
  Dispatch an approved parallel wave as
  separate concurrent background entries before waiting. Preserve job ids and session
  ids for required follow-ups. Fixer escalation follows
  `references/execution-repair.md` (an escalated repair is a headless T3
  run, not a `dsh` subagent).
- Retrospective: the cold reviewer is one `claude -p --agent spec-retro
  --session-id <uuid>` run, which inherits no conversation; phase 2 is sent by
  resuming that session id after the checkpoint write.
