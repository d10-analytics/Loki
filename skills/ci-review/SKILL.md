---
name: ci-review
description: Review GitHub Actions CI and the test suite it runs, for wall-clock time, reliability and cost. Triage several repositories from run history to find what limits each one (flaky failures, jobs waiting on runners, one long job, billed minutes), then review one repository in depth, diagnose and repair flaky tests, consolidate jobs and shards, cut repeated per-job setup, order cheap checks first, route lanes by event and tier, shrink fixtures, and eliminate tests that lack a strong, evidence-backed reason to stay, and produce a ranked, independently verified, spec-ready report for owner rulings. Use when CI is slow, flaky, redundant, large, or expensive; when asked to audit, trim, consolidate, deduplicate, stabilize, or speed up CI workflows or a test suite; when hosted Actions minutes or the shared runners are the bottleneck; or to resume an unfinished CI review. Review and recommend only; it never edits workflows, tests, runners, or environments.
---

# CI review

Review a repository's CI and its tests, and recommend how to make them faster,
more reliable and cheaper without losing behavioral protection. This skill changes nothing in any
repository, workflow, runner, or environment, and it never dispatches, reruns, or
cancels a GitHub Actions run. Its product is a ranked report the owner rules on;
approved packages then become specification drafts through the normal critique
path. Keeping review separate from change is deliberate: deleting tests and
re-routing CI are judgement calls the owner must see before anyone acts.

Read `~/.agent-workflow/references/stop-reporting.md`
and apply it at every pause, blocker, and owner decision. Include the same
contract in every delegated assignment.

## Authorization

This skill runs only under the workspace **Skill authorization gate**
(`~/.agent-workflow/WORKFLOW.md`). Authorization to run
`ci-review` covers this skill only. Every delegated agent's prompt states that no
skill is authorized for it, because the agents need none and a relayed
authorization would widen the user's grant.

## Inputs

- **Mode:** `review` (default) studies one repository in depth. `triage`
  measures one or more repositories from run history only, and stops with a
  table; see **Triage** below.
- **Target:** a local clone path; `triage` takes several. `<Repository>` is the
  product folder under the spec root (the repository name, not the name of a
  clone). The repositories that the **Confidentiality** section of the workspace
  `AGENTS.md` names are product folders too. Stop if `<spec-root>/<Repository>/` does not exist.
- **Focus (optional, `review` only):** any of `reliability` (failures not caused
  by the change), `jobs` (workflow structure, setup, routing, ordering,
  scheduling) and `tests` (test bodies and test value). The default is all
  three. `both` means `jobs` and `tests`.
- **Priority (optional):** the owner's order for the goal classes below, when
  it differs from the default.

`<spec-root>` is the folder that `SPEC_ROOT` names, holding the repository
folders. It has no default.
`<OUT>` is `<spec-root>/<Repository>/Under_Development/ci_review/`. It holds
`ci_review_report.md` (the deliverable), `ci_review_handoff.md` (resume state),
`measurements/` (compact summaries), and `working/` (packets, reviews,
verifications, ledgers). Raw data stays in the session scratchpad. `$H` is
`~/.agent-workflow/scripts/review_entry.py`.

## Goal

Make each run trustworthy, fast and cheap. The goal classes, in the default
order:

1. **Reliability.** A run that fails on code that also passes costs a full
   repeat run and makes every red result doubtful. Count it as the failed runs
   per 30 days with a flake signal, and the wall-clock and machine time of
   their repeats.
2. **Wall-clock** per event (feature push, main push, manual dispatch, pull
   request) from run creation to the last required job. Phase 1 says what
   bounds it: runs are *serialized* when wall-clock is more than twice the
   longest job, so jobs waited on runner slots or `needs:` chains; otherwise
   the *longest job* bounds it. A recommendation must act on the bound it
   measured: shortening tests does not shorten a serialized run.
3. **Hosted billed minutes**, because they cost money and, when the account
   limit is hit, hosted lanes stop producing any evidence at all. Bill each
   hosted job at GitHub's per-job rounding and OS multiplier (Linux 1×,
   Windows 2×, macOS 10×). Public repositories are not billed.
4. **Heavy-slot minutes**, because repositories that share a self-hosted heavy
   slot wait for each other; time freed there shortens other repositories'
   runs too.
5. **Light-runner minutes and suite size**, because every job and test is also a
   maintenance cost.

Fix the order once, after Phase 1, and record it in the handoff:

- use the owner's **Priority** when given;
- otherwise use the default order, and drop every class that Phase 1 measures
  as zero for this repository (no flake signal, no billed minute, no
  heavy-slot job), naming each dropped class in the report;
- a class with an owner-ruled budget that the measurement exceeds moves to the
  front.

Every agent prompt, ranking and projection uses this recorded order.

Measure each class per month as well as per run: an event's runs per 30 days
times its machine time per run. A frequent event that is cheap per run can
dominate the month, so report every per-lane saving with the monthly total it
changes. Moving a proof to a rarer event keeps the proof, so weigh routing
(`references/ci-structure.md` §5) before deleting tests.

No recommendation may drop protection for a behavior that still matters, add
flakiness, or silently weaken a CI contract. Within that, the burden of proof
sits on keeping a test, not on removing it (see `references/test-value.md`).
A flaky test is repaired or judged on its value like any other test; it is
never retried, skipped or quarantined to make a run green (see
`references/reliability.md`).

## Authorities (read before Phase 1)

- `<workspace>/AGENTS.md`: Model tiering, Evidence and tests,
  Finding intake, Editing and git, Confidentiality.
- The target's tracked `AGENTS.md` and every testing and CI document it names
  (for example `docs/internal/testing_strategy.md`, `docs/internal/build_and_ci.md`).
  These define the event/check matrix, shard contracts, and environment.
- `~/.agent-workflow/references/verification.md`,
  especially **Execution tiers** and **When checks run**.
- The machine CI policy (`verification.md` **Execution tiers**) and the capacity
  authorities it names: slots, tier limits and the timeout rules. Cite them; never
  copy their values into the report, because copies go stale silently.
- `.github/workflows/*.yml`, and every test that asserts on workflow, shard, or
  collection layout.
- `<spec-root>/<Repository>/Under_Development/system_review/README.md`, only for
  the Finding intake procedure.

The **Confidentiality** section of the workspace `AGENTS.md` names the
repositories. For them, and for any code or lane that depends on what the section
protects, the report may name tests and their cost. The report must not describe
protected internals. Restate this rule in every agent prompt that touches such
code.

## Model invariant

The session running this skill coordinates; it does not judge. On Claude Code it
runs on Sonnet or Opus. It runs on Fable only when the owner exception in
AGENTS.md **Model tiering** names this task; otherwise stop and say so if the
session model is Fable. Every judgement (failure classification, test decisions, verification,
CI-structure review, synthesis) is made by a fresh T3 agent, and mechanical collection by T1
workers that return data, never verdicts. If an agent's output is
inconsistent or missing a required field, return it to that agent or start a
fresh Opus verifier for the disputed claim; do not overrule it yourself.

- **Claude Code:** `Agent` with `subagent_type: "general-purpose"` and
  `model: "opus"` (with this skill's `effort` from the AGENTS.md **Model
  tiering** efforts table) or `model: "haiku"` set explicitly on every call. Never use a
  fork (it inherits the parent model) or the platform-fixed pipeline role
  agents.
- **`dsh`:** dispatch headless Claude Code runs from the workspace
  root, as `~/.agent-workflow/references/hosts/dsh.md` describes, with
  `--model <T3 or T1 model ID>` (AGENTS.md **Model tiering**, with
  `--effort <efforts-table value>` for T3) in place of
  `--agent <role>`, and `--add-dir "<spec-root>"`.

Follow `WORKFLOW.md`'s **Native delegation and waiting** for dispatch and waits.

## Triage

`triage` mode answers one question cheaply: what limits each repository's CI
now. It runs `scripts/triage.py` over the targets, with no worktree, no local
test run and no judgement agent, and it asks the owner nothing. It writes
`triage.md` and the per-repository tables to the session scratchpad, and copies
`triage.md` to `<OUT>/measurements/triage_<YYYY-MM-DD>.md` for each target
whose `<OUT>` already exists. The chat report gives, per repository, the
measured bound and the review focus that `references/method.md` (Triage) maps
it to. Run it before a review to choose the focus, and after packages land to
see whether CI has regrown.

## Procedure

`references/method.md` holds each phase in full; read it before starting.

0. **Preconditions, resume, and owner exceptions.**
   - If `<OUT>/ci_review_handoff.md` exists with a status other than `done`,
     resume from it.
   - Read prior CI reviews for this repository so owner rulings are never
     re-raised and kept-test ledgers are not re-reviewed. Prior reviews include
     a finished `<OUT>`, `Under_Development/ci_test_cost_review/`, and
     `Reference/ci_review_*`.
   - Check `gh` access, then create a detached worktree at `origin/main` and
     record the session SHA.
   - Ask the owner one consolidated question covering only what applies:
     - whether this session may make the two local full-suite measurement runs
       (one timing, one coverage), which the repository rules otherwise
       forbid;
     - whether to move a finished prior `<OUT>` to
       `<spec-root>/<Repository>/Reference/ci_review_<date>/` before starting
       fresh.

     Without the measurement exception, use CI timings and focused per-packet
     coverage runs instead.
1. **Run history and job graph** (scripts plus Haiku). Run
   `scripts/ci_history.py` and `scripts/job_graph.py`. Then have workers add
   these from the CI-equivalent environment:
   - per-job test selections (`--collect-only`);
   - tests selected by several jobs, and test files selected by none;
   - retained timing artifacts;
   - the log excerpt for each failure with a flake signal.

   Then fix the goal order (see **Goal**).
2. **Measurement.** Timing and coverage runs, either the two authorized full
   runs or the focused fallback.
3. **Mechanical screens.** Each screen produces candidates only, never
   decisions:
   - where test time is concentrated;
   - coverage redundancy;
   - near-duplicate tests;
   - fixture cost;
   - waits and sleeps;
   - flake mechanisms;
   - time to first failure and test order;
   - weak assertions;
   - tests that read workflow, docs, or source text;
   - skipped and xfailed tests.
4. **Judgement.**
   - A reliability reviewer (Opus) applies `references/reliability.md` when
     focus includes `reliability` and Phase 1 shows a failed job.
   - A CI-structure reviewer (Opus) applies `references/ci-structure.md` when
     focus includes `jobs`.
   - Test-packet reviewers (Opus, up to 6 per wave, at most 4 waves per
     session) apply `references/test-value.md` when focus includes `tests`.
   - Fresh Opus verifiers check the selected decisions.
   - Prompts are in `references/agent-templates.md`.
5. **Synthesis** (one Opus synthesizer). Write `<OUT>/ci_review_report.md` from
   `references/report-template.md`.

Keep `<OUT>/ci_review_handoff.md` current after every phase and wave; it is
what makes a multi-session review resumable.

## Writes and limits

- **Write only to:** `<OUT>`, the session scratchpad, Finding intake entries
  through `$H --repo <Repository> new`, and the worktree's own untracked build
  and measurement artifacts.
- **Install tools** (coverage, pytest plugins) only into disposable virtualenvs
  in the scratchpad. Build them from the repository's lock exactly as the CI
  install step does. Never touch the repository's own environments or locks.
- **No CI dispatch, rerun, or cancel.** No commit, branch, push, or
  workflow edit.
- **Measurement runs:**
  - Never start more than the two authorized full runs.
  - Run them only when no Actions job for the workspace's private repositories
    is running or queued on this host, so they are not measured under
    contention.
  - Local results are measurement data, never CI evidence.
- **Out-of-scope findings:** production bugs, docs that contradict code, dead
  code. Search the system's `open/`, `closed/`, and `inbox/` first, then file
  each one through `$H --repo <Repository> new`. Test-cost findings belong in
  the report, not in Finding intake.

## Stop

Stop after synthesis, or after the fourth wave with packets still queued. In
that case, synthesize what is verified, mark the report partial, and leave the
queue in the handoff.

Also stop on any of these:

- a failed precondition;
- missing `gh` data;
- a measurement run that cannot be made valid;
- an authority conflict that changes the method.

Never start a fifth wave or a third full run.

## Final chat report

1. Session SHA, the worktree (and that it was removed), and the measurement runs
   with their wall times and host state.
2. The goal order used and why. Baseline versus projection per event: failed
   runs with a flake signal, wall-clock and what bounds it, hosted billed
   minutes and heavy-slot minutes, plus machine hours per 30 days by event and
   by lane. Then the top five packages and what each saves.
3. Hosted lanes that produced no evidence in the sample, and why (for example
   a billing or spending-limit refusal).
4. Conflicts awaiting the owner's decision, each per the stop-reporting
   decision contract.
5. Packets still queued and the next step.
6. Token and duration accounting by phase and wave.
7. Finding intake entries filed, one line each.
