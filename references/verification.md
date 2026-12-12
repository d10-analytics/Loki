# Verification and CI evidence

This is the shared verification policy for critique, pipeline, architecture-reset,
and retrospective work across all repositories. It supersedes older workflow or
repository instructions that conflict with its execution tiers or require
repeated full local suites.
Until a repository's routing change updates its own instructions that state a
conflicting runner rule, those instructions bind work in that repository; the
routing change updates them.
Repository instructions and workflow files still define required check coverage.

## Execution tiers

CI runs only as GitHub Actions jobs. A machine that runs self-hosted runners has
a **machine CI policy**: the private file that the **CI infrastructure** section
of the workspace `AGENTS.md` names. It defines the runner tiers and their label
sets, routes lanes to them, and sets their worker, memory and admission rules.
It binds all work under this policy. Read it before you classify, route or
dispatch a lane, change a job's time limit, or diagnose a self-hosted job.
Without that section, GitHub-hosted runners are the only tier. When the section
names a file that you cannot read, stop and report it.

Public repositories never receive self-hosted labels, because a fork pull
request can run arbitrary workflow content on a persistent runner.

Until an authorized workflow change routes a lane, it stays on the tier its
workflow names; this policy moves no lane by itself.
Moving a lane between tiers is a runner migration and needs an authorized workflow change.
Report incompatible runner configuration rather than silently changing product workflows.

## Qualifying evidence

Qualifying CI evidence is a terminal GitHub Actions run or job at the required
SHA on any tier. Record the executing runner's name and labels with it; the tier
does not change its standing. Ad-hoc local commands, including local
reproductions of full CI suites, are development feedback only and never satisfy
required CI evidence. GitHub unavailability leaves verification pending or
environment-limited; never substitute commands run outside GitHub Actions.
On resume, reconcile active verification matrices with this policy before
dispatching checks; preserve results recorded under the earlier hosted-only
policy as history, qualifying only where they meet **Evidence reuse**.

A job that GitHub never started for an account reason is pending, never passed
or failed, unless the machine CI policy says how to treat it.

## When checks run

- Critique inspects existing GitHub baseline results and uses focused local probes
  only to resolve factual uncertainty. Missing baseline evidence is recorded; it
  does not itself block Queue. Resolve evidence needed to distinguish a pre-existing
  failure before implementation depends on it.
- Implementation uses focused local tests for feedback. Feature-branch pushes run
  the repository's cheap lanes; main/default-branch pushes (including the push
  produced by a merge) run full lanes.
  Manual full dispatch happens once per completed branch, at its final HEAD
  before handoff, within the repair limit below, and only when the approved matrix, a risk trigger, uncertain
  impact, an explicit acceptance criterion, or an exact-final-SHA requirement
  calls for it.
  Never dispatch full runs per task.
  Risk triggers are the repository matrix's triggers plus dependency, workflow,
  build, generator, and environment changes, which a matrix may extend but not
  remove.
  A trigger decides whether the final-HEAD dispatch is required; it never licenses additional full runs.
  Diagnosed failures use focused local feedback and targeted reruns. When the
  fix commits invalidate the dispatched evidence under **Evidence reuse**, one
  further full dispatch at the new final HEAD is allowed, and only after every
  failure diagnosed from the previous dispatch has a fix; never dispatch again
  to discover the next failure. A third full dispatch for the same branch needs
  explicit owner approval, requested with the failures, their fixes, and why a
  targeted check cannot establish them. Record each full dispatch with its run
  ID, tested SHA, and reason in the stage's run ledger or report.
  Final HEAD means the branch HEAD at each handoff to audit, retrospective, or merge
  review.
  Do not add a second full run for the same completed merge. Each repository's
  approved event/check matrix defines cheap and expensive lanes and risk triggers
  for manual full verification.
  Obtain the required pre-merge evidence for the completed branch; do not require
  post-merge-only lanes before handoff unless a risk trigger or explicit acceptance
  criterion makes them necessary. Record that coverage as deferred to post-merge,
  never as already passed. Existing required checks remain binding until their
  configuration is explicitly aligned with the approved matrix.
- On self-hosted runners, set test worker counts and thread limits as the machine
  CI policy requires. Hosted lanes may keep `-n auto`, because each hosted job
  runs alone on an ephemeral virtual machine.
- Audit and retrospective independently inspect code and assertions, then assess
  existing CI evidence. A new reviewer, session, or workflow stage does not require
  a new run. Reuse qualifying results; dispatch only missing or invalidated checks.
- After changes, assess affected checks. Production, test, dependency, build,
  generator, workflow, configuration, or environment changes can invalidate broad
  evidence. Refresh affected checks required at the current event/stage. When the
  approved risk triggers apply or uncertain impact warrants full verification,
  the final-HEAD manual full dispatch meets that need; never add a full run per
  change. Prose-only edits usually require documentation checks;
  executable examples, doctests, and documentation consumed by builds are inputs.

## Job time limits

A job's `timeout-minutes` changes only through a `D-` decision in the spec that
needs the change, made at critique or through a scope change returned to the
owner, and stating the measured duration and the cause of the growth. The machine CI policy says which parts of a
self-hosted job's limit this covers. Pipeline repair, audit, and retrospective never raise
a limit to make a run fit. A job cancelled by its limit is a failure to diagnose
under **Diagnosing failed CI**, except where the machine CI policy says that a
job was still waiting for a runner slot.

## Diagnosing failed CI

Inspect the failed job's logs and identify its failing tests, command, and relevant
inputs before dispatching another run. Use fast focused local tests for feedback
when possible. For confirmation on the lane's tier, rerun only the failed job or a targeted
check covering the failure and any checks the fix could affect, if the repository's
GitHub workflow supports that selection. Do not repeatedly dispatch a full
workflow merely to diagnose the same failure. A targeted run is evidence only for
the checks it actually executes; record its tested SHA and result separately from
the original workflow run. If selective dispatch is unavailable, use the smallest
existing GitHub Actions check that can establish the fix; do not change a product
workflow solely to enable selective reruns without authorization.
When a repository's workflow can select lanes on manual dispatch, a run that
selects only some of them is such a targeted run. It is not a full dispatch and
does not count toward **When checks run**'s full-dispatch limit. The machine CI
policy or the repository instructions name those inputs.

For an unrecorded failure, compare the failed logs with available baseline
results before assigning ownership. Investigate failures plausibly caused by the
branch. If evidence cannot establish whether the branch caused a failure, record
ownership and required verification as unknown; do not claim that the failure
passed or is unrelated. A failure that matches one recorded on the baseline
`main` run (same job, same failing tests or step, same error) is pre-existing:
record it with the baseline run ID and leave that lane's evidence unresolved,
never passed. It never justifies another dispatch.

Before handoff, reconcile every required lane against the final branch and the
evidence-reuse rules below. Run any missing or invalidated lanes. When the approved
matrix, a risk trigger, uncertain impact, an explicit acceptance criterion, or an
exact-final-SHA requirement calls for full verification, run it as the branch's
final-HEAD manual full dispatch within the limit in **When checks run**. A targeted passing rerun does not turn unrelated failed,
skipped, or stale jobs into passing evidence.

## Evidence reuse

For each required lane retain the GitHub run/job URL or ID, tested SHA, command or
workflow identity, runner name and labels, environment, and terminal conclusion in the existing
report. Verify the result covers the required checks: skipped, cancelled, pending,
or incomplete work is not passing evidence.

Reuse results at the same SHA only while required inputs and environment remain
applicable. Across commits, inspect the complete delta from tested SHA to final
HEAD, including relevant source, tests, dependencies, configuration, workflow, and
generated inputs. Record the final HEAD, original tested SHA, delta, and concise
lane-specific reason the evidence remains applicable. Do not relabel old results
as runs on the new SHA. Unknown impact requires a new GitHub run.

Branch protection, required status checks, explicit acceptance criteria, and
commit-sensitive build or release behavior can require the exact final SHA. Meet
those requirements even for prose-only changes. Ad-hoc local commands cannot
establish GitHub trigger, PR-event, permissions, or execution behavior, and a
self-hosted run cannot establish hosted-image behavior. A branch is
ready for its current stage only when every lane required there has qualifying
terminal evidence and required current-commit checks pass. Post-merge-only lanes
do not block pre-merge handoff; pending required evidence is not a failure or pass.

## Feature-branch pushes

Authorized implementation (including architecture-reset) and retrospective work
includes ordinary feature-branch pushes and CI dispatch needed to complete that
work. Verify the repository, configured remote, destination branch, and outgoing
commits before pushing; exclude unrelated work. Before pushing to a public
repository, also make the check in `roles/_common.md` **Public repositories**.
This grants no product repair
authority beyond the current assignment and no pushes during read-only review.
Main/default-branch pushes, force-pushes, merges, and publication of unrelated
forensic branches still require explicit human authorization.
