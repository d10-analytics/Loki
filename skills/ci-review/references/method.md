# CI review method

Phases in order. `SKILL.md` defines `<OUT>`, `<Repository>`, the writes allowed,
and the model invariant; this file does not repeat them.

## Triage

`triage` mode runs only this section. A `review` may run it first to choose a
focus.

```bash
python3 -I <skill>/scripts/triage.py --target <clone>[:<workflow file>] \
  [--target ...] --out <scratch>/triage
```

It needs `gh` access and nothing else: no worktree, no test run, no agent. For
each target it writes the Phase 1 history tables under `<out>/<clone name>/`,
and one `triage.md` across the targets. Read the table mechanically:

| Measurement | Review focus it points to |
|---|---|
| Runs with a flake signal, or unconfirmed failures | `reliability` |
| Common-cause failures | `reliability`, infrastructure class; often runner work |
| Serialized runs, parallelism near the runner count | `jobs`: lenses 2, 4 and 9 of `ci-structure.md` |
| Serialized runs with other self-hosted runs overlapping | `jobs` in this repository, and a sibling review of the overlapping one |
| Longest-job bound | `tests` on that job's selection; `jobs` lens 4 for a split |
| A long time to first failure | `jobs`: lens 10 of `ci-structure.md` |
| Hosted billed minutes on a private repository | `jobs`: lens 1 |

Report the table and this mapping. Recommend at most one review to start, the
repository where the first goal class in the default order costs most per 30
days. The script labels; it does not judge, and neither does the coordinator.
When a later triage shows a repository's wall-clock or failure counts above the
projection of its last finished review, say so with both numbers.

## Phase 0: preconditions, resume, owner exceptions

1. **Resume.** If `<OUT>/ci_review_handoff.md` exists and its `Status:` is not
   `done`, read it and `<OUT>/ci_review_report.md`, then resume from the
   recorded phase at the recorded SHA without repeating finished phases. If
   `origin/main` has moved, record the drift, and re-measure only if a workflow
   or in-scope test file changed.
2. **Predecessors.** Read every earlier CI review of this repository: a finished
   `<OUT>`, `<spec-root>/<Repository>/Under_Development/ci_test_cost_review/`,
   and `<spec-root>/<Repository>/Reference/ci_review_*/`. Extract into
   `<OUT>/working/predecessor_rulings.md`:
   - owner rulings (approved, declined, revised), with their dates;
   - kept-test ledgers, with the SHA each was judged at;
   - work packages that became specs, with their lifecycle folder today.

   A declined or revised ruling is not re-raised unless new measured evidence
   changes its premise; say what changed. A kept test is not re-reviewed unless
   its file changed since that SHA.
3. **Sibling reviews.** If another private repository has a review that makes
   shared-runner recommendations, keep this review's
   recommendations consistent with it, and state any disagreement explicitly.
4. **Access.** `gh` is authenticated and returns job-level data for recent runs
   of the target workflow(s).
5. **Checkout.** In the local clone, run `git fetch` without switching branches
   or touching any working tree. Create a detached worktree at `origin/main`
   under `<parent of the target repo>/<Repository>-worktrees/ci-review-<YYYYMMDD-HHMM>`,
   and record the full SHA as the session SHA. Record whether
   `docs/systems/*/system.toml` exists; it decides how Finding intake entries
   name their system (an existing system name, or `unknown`).
6. **One consolidated owner question.** Ask only what applies, with the
   material-decision explanation from `stop-reporting.md`:
   - **Measurement exception.** Explain that the repository forbids local
     full-suite runs. Explain that two runs at the session SHA (one timing,
     one coverage) give per-test timings and per-test coverage, and that
     coverage is the strongest redundancy lead. Explain their cost: a coverage
     run can take hours and can hang in places. Without them,
     the review uses CI JUnit and `--durations` timings and focused coverage
     runs per review packet; redundancy across packets is then invisible.
     Recommend the exception when focus includes `tests` and no predecessor
     coverage data exists at a nearby SHA.
   - **Predecessor move.** If a finished `<OUT>` exists, ask whether to move it
     to `<spec-root>/<Repository>/Reference/ci_review_<report date>/` as a
     record before starting fresh. First read the **Working files** section of
     the workspace `AGENTS.md`, which governs moving working files.

Create `<OUT>/ci_review_handoff.md` from `report-template.md` before Phase 1.

## Phase 1: run history and job graph

Run the bundled scripts with `python3 -I`, writing into the scratchpad.

```bash
python3 -I <skill>/scripts/ci_history.py --repo-dir <clone> --workflow <file> \
  --per-event 10 --out <scratch>/phase1
python3 -I <skill>/scripts/job_graph.py <worktree>/.github/workflows/<file> \
  --out <scratch>/phase1
```

`ci_history.py` samples the last N completed runs per event class (feature
push, main push, dispatch, pull request, schedule). It writes:

- `runs.csv`, `jobs.csv` and `steps.csv`;
- `never_started.csv`, the jobs GitHub refused to start, with GitHub's reason
  (a spending-limit or billing refusal shows here);
- `jobs_all_attempts.csv`, `failures.csv` and `failed_tests.csv`: every attempt
  of the latest `--reliability-runs` runs, each failed job with one label, and
  the test ids named in the failed jobs' logs (`reliability.md` defines the
  labels);
- `summary.md`: median and worst wall-clock per event, per-job medians,
  hosted billed minutes per run, a **Wall-clock breakdown** (serialized or
  longest-job bound, parallelism), a **Reliability** section, and a **Monthly
  portfolio**: runs per 30 days per event, machine hours per 30 days per event
  and per job, and each share.

Raise `--reliability-runs` until the sample covers at least two weeks, and
`--failed-logs` until every failure outside common-cause attempts has its log
read. GitHub deletes old logs; record the failures whose logs are gone.

The portfolio takes run frequency from every listed run (`--list-limit`) and
cost per run from the latest sampled runs, so it projects the current suite's
cost at the observed rate. Raise `--list-limit` until the listed window covers
at least two weeks.

Its install-versus-test split is a step-name heuristic keyed on each step's
leading verb. `steps.csv` is the ground truth, so check the split against it
for every job that matters.

`job_graph.py` expands every job's matrix. For each job it records the trigger,
`if:`, `needs:`, tier, timeout, install commands and pytest commands. It writes
`job_graph.md` and `job_graph.json`, including how many jobs each workflow
starts.

Haiku workers then add, from a CI-equivalent scratch environment:

- **Selections.** Each job's pytest selection (`--collect-only -q` with the
  job's markers, paths and ignores). From these, list tests selected by more
  than one job, and test files selected by none.
- **Critical path.** For each event, the jobs that set the run's wall-clock,
  split into queueing, admission wait, install and tests. For a
  serialized event, use `job_graph.json` to separate time spent behind
  `needs:` prerequisites from time spent waiting for a free runner, and list
  the other runs (this repository's and other self-hosted repositories') that
  held the runners meanwhile.
- **Slow tests.** `--durations` output and any retained timing artifacts from
  the latest full run.
- **Reliability.** For each failure in `failures.csv` outside common-cause
  attempts, and for one job of each common-cause attempt: the failed step, the
  first error and the 40 log lines before it, the test id, the job's duration
  against its median, and the tests that ran before it on the same worker when
  the log shows them. Workers copy; they do not classify.

After Phase 1, record the goal order in the handoff as `SKILL.md` **Goal**
defines it, with the measured number behind each class kept or dropped.
- **CI-contract inventory.** Every test that reads workflow, shard, or
  collection files: file, test count, lines, and what each asserts (an
  invariant, or an exact field or value).

## Phase 2: measurement

Run each self-hosted job's selection exactly as the workflow does: the same
markers, `-n` worker count, `--dist` mode and thread variables. Run the jobs one
at a time, so each time is comparable to CI. Lanes that cannot run here keep
their Phase 1 cost and are listed with the reason: Windows and macOS, hosted-only
lanes, secret-gated lanes, and lanes whose fixtures are absent.

- **Timing (Run A).** `--durations=0` with setup, call and teardown split, plus
  JUnit XML. Add one `--collect-only` pass per job to separate collection and
  import cost.
- **Coverage (Run B).**
  - Per-test contexts (`dynamic_context = test_function`), with parallel and
    subprocess measurement so xdist workers and spawned processes are captured.
  - Combine the results afterwards.
  - Its timings are inflated; never use them as timing data.
  - If a job hangs under coverage, rerun only the unfinished part and record the
    gap.

**Without the full-run exception:** take timings from CI JUnit and `--durations`.
Collect coverage per review packet in Phase 4, running only that packet's tests
against its production modules.

Write compact summaries to `<OUT>/measurements/`: per-test timings,
per-job timings, local-versus-CI comparison, and coverage gaps. When a local and
a CI time differ by more than about 30%, record both and assume neither is
wrong.

## Phase 3: mechanical screens

Each screen lists candidates with exact `file:line` and the numbers behind them.
None of them decides anything.

- **Cost concentration:** the tests and fixtures behind 80% of test time, per job
  and overall.
- **Coverage redundancy:** tests whose covered production lines equal, or are a
  subset of, another test's. Cluster them. This is a lead only, because coverage
  does not show what a test asserts.
- **Near-duplicates:** AST-normalized bodies that differ only by literals,
  names or fixtures. These are candidates to parametrize or merge.
- **Fixture cost:**
  - function-scoped fixtures that rebuild identical heavy state;
  - large generated data;
  - real training or model builds;
  - subprocess, server or port start-up.
- **Waiting:** `sleep`, polling loops, generous timeouts and retries, with the
  measured time each costs.
- **Flake mechanisms:** the patterns `reliability.md` lists, across the whole
  suite and not only in tests that already failed:
  - fixed ports and fixed paths under the home or temp directory;
  - unseeded randomness and assertions on iteration or listing order;
  - assertions on elapsed time;
  - session or module fixtures that tests mutate;
  - subprocesses, servers and threads with no readiness wait or no teardown;
  - network access;
  - rerun plugins, retry wrappers and `flaky` markers already in use.
- **Order and first failure:**
  - per event, the median time from run creation to the first failed job,
    beside the wall-clock;
  - for each job, the order of its steps and pytest invocations with the
    measured time of each;
  - the slow files a worker runs before its fast ones.
- **Weak assertions:** tests that only check execution, existence, non-None or
  key presence. Treat matches as leads.
- **Source-text tests:** tests that parse source, docs or workflow text, with
  their cost and what they protect.
- **Skip and xfail:** permanently skipped or xfailed tests, and tests skipped on
  every lane that runs them.
- **Parametrization breadth:** parameter grids whose cases exercise the same
  branch.

## Phase 4: judgement

**Packets.**
- Make one packet per redundancy cluster or module group, about 1,500 to 3,000
  lines of test code each.
- Each packet carries its Phase 1 to 3 data and the production code those tests
  exercise.
- Order packets by measured cost at stake, using the recorded goal order. When
  an event is serialized, test-seconds shorten it only through the machine time
  its runners must work through, so weigh a packet by that, not by the job it
  sits in. When an event is longest-job bound, packets from that job come
  first.
- Record the packets in `<OUT>/working/packets/`.

**Reliability reviewer.** One Opus agent works from the Phase 1 reliability
data and the flake-mechanism screen, and applies `reliability.md`. It
classifies every failure in the sample, names the mechanism of each test flake,
reproduces within that file's limits, and returns repair decisions. Start it
first: its decisions do not depend on Phase 2, and a test it marks for repair
is flagged in every packet that contains it, so a test reviewer does not judge
the same test without that context.

**CI-structure reviewer.** One Opus agent works from the Phase 1 and 2 data
and `ci-structure.md`. It covers jobs, shards, setup, routing, queueing, ordering,
scheduling, the CI-contract tests and the hosted lanes. It projects cost by list-scheduling the
measured job times onto the actual slots: the published self-hosted runner and
slot counts, and hosted runners. Any rule it believes blocks a large
saving goes to the owner as a conflict, never as a recommendation that breaks
the rule.

**Test reviewers.** Run up to 6 Opus reviewers per wave, and at most 4 waves per
session. Each applies `test-value.md` to its packet. Packets left over stay
queued in the handoff.

**Verification.** A fresh Opus verifier, which never sees the reviewer's
reasoning, checks the decisions listed in `test-value.md` → *Which decisions
get verified*, and every repair decision as `reliability.md` →
*Verification* requires. A rejected decision becomes keep, with the verifier's reason. If
more than one sampled decision from one reviewer is rejected, verify that
reviewer's full set.

**Ledger.** Merge every verified decision into
`<OUT>/working/decision_ledger.json`. When a later decision supersedes an
earlier one, set `superseded_by` on the earlier one.

**Out-of-scope findings.** Reviewers and verifiers report them. This session
files them; agents never write the review folder.

## Phase 5: synthesis

One Opus synthesizer receives the ledger, the CI-structure review and the
Phase 1 to 3 data. It writes `<OUT>/ci_review_report.md` from
`report-template.md`.

If its file write is refused, the coordinator saves its final message verbatim
and says so in the handoff.

At the end:

1. Confirm the worktree shows only ignored artifacts, then remove it with
   `git -C <clone> worktree remove <path>`.
2. Set the handoff's `Status:` (`waiting on owner` while rulings are open,
   `done` when none remain), and update its `Updated:` date.
