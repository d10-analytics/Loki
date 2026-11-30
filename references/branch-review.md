# Branch review playbook

This is the single editable playbook for the retrospective's independent
branch review. Keep the review method stable and update the Minotaur capability
table and recipes here as its shipped interface grows.

## Scope and branch identity

Use the specification's approved baseline, not a moving default branch.
Require the baseline to be an ancestor of `HEAD`, then inspect:

```bash
git log --oneline <baseline>..HEAD
git diff <baseline>...HEAD --stat
git diff <baseline>...HEAD --name-status
```

When the orchestrator supplies a synced base (the recorded `origin/<base>` SHA
merged into the branch before this review), replace `<baseline>` in all three
commands with that SHA. The baseline stays the ancestor check, but base-branch
commits merged in by the sync are not branch work; the merge commit and its
conflict-resolution changes are, so review them like any other authored change.

Another base is valid only for an explicitly declared stacked dependency. Read
every substantive changed file in full, including surrounding implementation,
tests, documentation, build, packaging, and CI configuration. Review generated,
vendored, binary, PDF, and formatting-only changes by their applicable source
or generation contract rather than counting them as ordinary authored code.

## Minotaur structural evidence for Python

Minotaur augments source review; it does not decide severity, correctness, or
runtime behavior. Before using it, inspect the live `minotaur query --help` and
the current `docs/guides/query-reference.md` from the Minotaur checkout. Prefer
the workspace's current executable at
`<workspace>/Minotaur/.venv/bin/minotaur` when present rather
than an unidentified executable on `PATH`. Record the executable path, the
Minotaur checkout `HEAD`, and whether that checkout is dirty. When reviewing a
Minotaur branch with a Minotaur binary built from the same branch, label the
structural evidence self-hosted and never use it as the sole proof of the
behavior under review. Never guess a command or silently treat a missing
capability as an empty result.

Maintain this capability table when a shipped Minotaur command becomes useful
to branch review:

| Review question | Current capability | Use | Important limit |
| --- | --- | --- | --- |
| What qualified symbol owns a changed name? | `query definitions` | Resolve names before symbol-specific queries. | A bare name may have multiple definitions; ambiguity is an error. |
| Which call/import dependants can a changed symbol affect? | `query impact` | Trace inbound `calls` and `imports`, with an explicit depth. | It does not include arbitrary references, dynamic dispatch, or runtime effects. |
| Which call sites resolve to the changed symbol? | `query callers` | Check migrations, moved definitions, and caller completeness. | Unresolved suffix matches remain explicitly unresolved. |
| Which symbols have no recorded inbound use? | `query unreferenced` | Investigate newly added or newly exposed dead-code candidates. | Framework, dynamic, generated, and unanalyzed consumers require exclusions or manual review. |
| What structural facts changed between snapshots? | `query diff` | Compare base and HEAD graphs independently of the text diff. | Logic-only body edits may produce no structural delta; `diff` reads graph files only. |
| What source surrounds an evidence location? | `query context` | Inspect a bounded current-source window and staleness. | It is context, not behavioral proof. |

Create one unique run-owned temporary directory. Analyze the Python source root
from isolated baseline and HEAD trees into separate graphs; never reuse the
shared path `/tmp/review-graph.json`. Pick the root imports actually resolve
from, usually `src`, and use that root consistently:

```bash
minotaur analyze --root <base-root> --output <run-dir>/base.json <base-targets> --force
minotaur analyze --root <head-root> --output <run-dir>/head.json <head-targets> --force
minotaur query diff <run-dir>/base.json <run-dir>/head.json
```

Derive changed functions and classes from the text diff plus `definitions` and
the structural diff. For each relevant qualified symbol, run `impact`; use
`callers` for call-site edits, definition moves, or migrations. Run
`unreferenced` against changed source paths, with repository-specific exclusion
patterns only when they are explicit and inspectable. Use `--json` for
programmatic synthesis. Use `--no-refresh` only when intentionally answering
from a pinned snapshot and report staleness.

When Minotaur adds a capability, update one row above and its invocation recipe
here. State the structural question it answers, when the branch reviewer should
run it, and what it cannot establish. Do not add product policy to Minotaur or
interpret a structural difference as a defect without source evidence.

## Per-file review

Assess each changed implementation and its unchanged siblings for:

- correctness, edge cases, invariants, error precedence, and partial failure;
- input validation, resource release, rollback, and authorization boundaries;
- convergence with existing owners and same-operation alternate APIs;
- dead code, removed callers, fallback drift, test doubles, and fixtures;
- behavioral tests whose exact assertion fails when promised behavior breaks;
- automatic behavior activated through its production trigger; and
- install, packaging, platform, generated-file, and CI consequences.

## Composition lens

Apply this lens when the branch involves shared mutable resources, concurrency,
streaming or interceptors, mutation plus audit/persistence/publication, process
lifecycle, cross-platform startup/shutdown, cross-request ownership, or
interacting timeout budgets.

Build a working matrix whose rows are shared resources and whose columns cover
owner, lifetime, admission or blocking mechanism, mutation commit point,
failure immediately before and after the commit point, cancellation/error
precedence, cleanup, and failing-capable proof. Use it to check:

- every producer and consumer, including unchanged sibling services;
- both arrival orders around every gate or ownership transfer;
- outer caller budgets against every inner grace period and force fallback;
- production collaborator side effects and explicit iterator/observer cleanup;
- blocking locks, joins, cleanup, and callbacks on event-loop threads;
- construction failures after each acquired resource and required rollback;
- cancellation concurrent with a secondary persistence or model-I/O failure;
- retention while observers remain attached;
- non-default configuration and exact dependency identity at composition roots;
- platform runtime behavior rather than artifact declarations; and
- invariants that cross an approved file boundary or anti-requirement.

Static or spelling-shaped checks support this review but never replace the
runtime assertion needed for behavior, ordering, failure precedence, or
platform startup.

## Findings

Report as findings only issues meeting `references/repair-review.md` **Gating
threshold**. Each finding is merge-gating unless the human explicitly accepts a
documented deferral. Report material nonblocking issues once as
`OUT_OF_SCOPE_OBSERVATION`s for filing, outside the findings and verdict.
`BLOCKING`, `HIGH`, and `MEDIUM` rank consequence and repair priority among
findings. Include a pre-existing issue only when the branch worsens it, depends
on it, or makes it newly reachable.

For each finding, provide:

```text
Severity:
Location:
Failure scenario:
Evidence: source | runtime | Minotaur
Branch ownership:
Required correction:
Remediation owner: implementation/test | documentation/material
Failing-capable verification:
```

Omit unrelated drift, style, nits, speculative improvements, clean-file
narration, and generic advisories.

This findings restriction does not suppress material Minotaur feedback to the
parent. Send it separately in conversation; keep incidental tool suggestions out
of formal branch findings, verdicts, and retained reports. A Minotaur limitation is
not itself a defect in the reviewed branch. Do not let a tool suggestion create an
unrelated gate.
