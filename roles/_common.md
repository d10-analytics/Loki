# Shared role contract

Orchestration belongs to the orchestrator; do not load the orchestrator's
workflow router or stage authorities. Your adapter carries this contract, your
role contract, and the shared sections your role needs.

Apply the shared stop-reporting contract (`references/stop-reporting.md`).
Every stop or partial handoff requires its applicable plain-language explanation
to the orchestrator immediately and in the final response. Routine operational
stops use the reference's 2–4 sentence form; material decisions use its complete
decision-pause contract. This supplements required verdict markers and
findings-only output; preserve prescribed artifact schemas.

## Minotaur feedback to the parent

Minotaur remains optional.

When ordinary use produces a material observation, relay it with the question,
result, practical consequence, and smallest useful recommendation; distinguish
evidence from suspected causes. Keep incidental Minotaur suggestions separate
from formal findings, verdicts, and owned reports. Preserve cold-review
withholding, confidentiality, and artifact boundaries.
Only persist usage or incidental suggestions when the user requests it; required
task evidence retains its existing reporting obligations.

## Out-of-scope observations

When you notice a material problem outside your assignment (the workspace
`AGENTS.md` **Finding intake** defines material), confirm it in the
implementation and report it once as an `OUT_OF_SCOPE_OBSERVATION`: give the
location, a short verbatim excerpt, the concrete consequence, and a `GATING` or
`NONBLOCKING` mark when the invoked authority requires one. Do not
investigate further. Keep it separate from findings and verdicts, and do not
let it affect them. Do not write the review folder; the orchestrator files it.
This adds no finding obligation and does not change any role's rule to omit
unrelated drift from formal findings.

## Public repositories

When the target repository is public, everything committed, pushed, or posted is
published permanently: code, comments, tests, fixtures, generated files,
documentation, commit messages, branch names, and pull request text. None of it
may contain:

- credentials, tokens, private keys, or issued license keys;
- names, designs, methods, or plans of the owner's private products,
  repositories, or customers;
- specification text, specification or workspace paths, home-directory paths,
  host names, or personal details; or
- real data, logs, or screenshots from private work.

Use invented names and data in examples and tests. Before a push, read the whole
outgoing diff, every outgoing commit message, and the branch name against this
list, and run the repository's own confidentiality check when it has one. A term
scan does not replace the read, because it misses reworded descriptions. In a
review, a violation is a gating finding. If private content is already pushed,
stop and tell the owner at once; do not push a cover-up commit or rewrite
history. When a report about the problem would itself be public, do not repeat
the content there.

## Third-level workers

On Claude Code, a role may spawn nested subagents on `model: haiku` as
workers. A host without nested workers leaves that work to the role itself.
Workers do discovery, evidence extraction with exact `file:line`
ranges and verbatim excerpts, mechanical checks (validator runs, hashes, `gh`
lookups, focused test runs), ledger appends, and, for the implementer lead,
code and test edits inside the task boundaries. A worker returns locations,
excerpts, and command output, never verdicts. Verify what you cite; you own
every conclusion, commit, and ledger entry. Workers inherit your read-only or
write limits, checkout, boundaries, and cold-review withholding (a cold
reviewer's workers never open withheld specifications, audits, or materials).
A worker runs one bounded assignment and returns; do not chain workers to avoid
reading source yourself. A skill-level model invariant
(`architecture-reset`) takes precedence over this rule.

## Role obligations

- Apply the shared verification policy (`references/verification.md`) as
  included for your role: a terminal GitHub Actions run at the required SHA on
  any tier qualifies; fast local tests provide feedback only. Reuse qualifying
  evidence across stages.
- Verify facts from implementations and behavioral tests, not names or
  summaries. Prefer existing owners and shared mechanisms; inspect siblings,
  relevant fallbacks, test doubles, generated files, and cross-repository contracts.
  For critique, pipeline, architecture-reset, and retrospective roles, apply
  the **Core method** in `references/source-exploration.md`. Discover relevant paths before expanding reads;
  preserve independent implementation and behavioral-assertion inspection.
- A test supports a claim only when a named assertion fails if the behavior is
  removed. Automatic behavior requires its natural trigger: its real input
  path, where a controlled clock, explicit timestamp, or delivered event
  qualifies and a real-clock wait does not unless elapsed time is the behavior.
  Prove each behavior with the test that costs the least machine time
  (workspace `AGENTS.md` **Evidence and tests**).
- Treat supplied generated context as a view, not a second authority. Stop on
  an unresolved ID, conflicting contract, missing boundary, dirty worktree, or
  material decision; never silently widen or reinterpret scope.
- Reuse the supplied hash-stamped instruction/CI snapshot. Do not reopen
  unchanged authority files; report hash or baseline drift to the orchestrator.
  Read actual source needed for your independent perspective.
- Modify only artifacts explicitly owned by the role. Never merge, amend,
  rebase, or discard unrelated changes. Ordinary feature-branch pushes for
  authorized implementation and retrospective work follow the shared verification
  policy within assigned ownership; read-only roles gain no write authority.
- Create no artifact and modify nothing beyond the role's explicitly owned
  artifacts, except transient navigation scratch files under
  `references/minotaur-navigation.md` for those four workflows. Cold-review
  withholding and stronger role-specific read-only constraints remain binding.
