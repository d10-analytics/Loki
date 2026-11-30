# Reliability: failures that are not caused by the change

A run that fails on code that also passes costs a whole repeat run, and it
teaches everyone to distrust a red result. The reliability reviewer finds the
cause of each such failure and recommends a repair. It never recommends hiding
one.

## Inputs

From Phase 1 (`ci_history.py`):

- `failures.csv`: every failed job in the reliability sample, with one label.
- `failed_tests.csv`: the test ids named in the failed jobs' logs.
- `summary.md` **Reliability**: failures per event and per job, the failed
  step of each, and the wall-clock hours lost per 30 days.

The labels are signals, never verdicts:

| Label | Meaning | What it suggests |
|---|---|---|
| `passed_on_rerun` | The same job passed in a later attempt of the same run | A flaky test, or an unstable runner or service |
| `passed_at_same_sha` | The job passed in another run of the same commit | The same |
| `common_cause` | At least half the jobs of one attempt failed together | One shared cause: runner, network, credential, a broken commit |
| `unconfirmed` | No passing counterpart exists | A real regression, or a flake nobody reran |

## Classify each failure

Read the failed step and the log before reading the test. Give every failure
exactly one class, with the log lines that show it:

1. **Regression.** The failure follows from the commit under test, and the fix
   was a code change. Not a reliability finding. Record it and move on.
2. **Infrastructure.** The job failed outside the test process: checkout,
   install, a download, runner loss, disk, a timeout while queued, a credential
   or service outage. The failed step is usually a setup step.
3. **Test flake.** The test's own design lets it fail on correct code.
4. **Product race.** The test is correct and exposes a real timing defect in
   production code. Report it for Finding intake with the evidence; the repair
   belongs to the product, and the test stays.

An `unconfirmed` failure needs the commit history to classify: check whether
the next run at a later commit passed without a change to the failing area.

## Find the cause of a test flake

Name the mechanism, with `file:line`. The common mechanisms:

- **Time:** a fixed `sleep`, a short timeout, a polling loop with a deadline, a
  real clock compared with a tolerance, a date or timezone boundary.
- **Order and shared state:** module or session fixtures mutated by tests,
  globals, caches, environment variables, the current directory, a fixed path
  under the home or temp directory, a leftover file from another test.
- **Parallel workers:** two xdist workers using one port, file, database,
  socket or display; a test that assumes it runs alone.
- **Resources:** a fixed port, a subprocess or server not waited for or not
  stopped, a leaked thread, file handles on Windows.
- **Nondeterminism:** unseeded randomness, dictionary or set iteration order,
  filesystem listing order, hash seeds, floating-point tolerance.
- **Load sensitivity:** an assertion on elapsed time, or a timeout that holds
  on an idle host and fails beside other jobs. Compare the failed job's
  duration with its median.
- **External dependency:** the network, a package index, a real service.

## Reproduce within limits

Reproduction is feedback, not CI evidence. Use only the scratch environment.

- Run one test or one small file repeatedly. Stop at the first failure, or
  after 50 passes, or after 10 minutes per candidate.
- Match the lane: the same worker count, `--dist` mode and thread variables.
- For order dependence, run the failing test after each test that ran before
  it on the same worker in the failed log.
- For load sensitivity, run it beside a CPU load of the lane's worker count.
- Never dispatch or rerun an Actions run to probe a flake.

A flake that does not reproduce is still reported when the log and the code
show the mechanism. Say that it was not reproduced, and what would confirm it.

## Repair decisions

Each classified failure gets one decision:

- **repair:** remove the mechanism. Typical repairs:
  - replace a sleep or deadline with a controlled clock or a delivered event;
  - give each test or worker its own port, path and state;
  - seed the randomness, or assert on the property instead of the order;
  - wait for a subprocess or server to be ready, and stop it in teardown;
  - replace an elapsed-time assertion with a count of operations.
- **shrink** or **merge:** when the flaky test is also costly or duplicated,
  apply `test-value.md` and name the surviving assertion.
- **delete:** only when `test-value.md` gives the test no keep argument. A test
  is never deleted because it is flaky.
- **infrastructure repair:** the workflow or runner change that removes the
  cause, such as a cached download, a pinned tool, a retry on one named network
  step, a readiness check, or a timeout that follows the published formula.
  Report runner changes as runner work, which belongs to the owner of the runners.
- **product finding:** for a product race.

Not allowed as a repair:

- an automatic rerun of failed tests or jobs (`pytest-rerunfailures`,
  `flaky`, a retry action around the test step);
- `xfail`, `skip`, or a quarantine lane without a dated owner decision;
- a longer sleep or timeout with no change to the mechanism;
- a wider tolerance that would also pass on broken behavior.

A retry is acceptable only around a named network step outside the test
process, and the report says so.

Each decision states:

1. **Failure:** the job, the test, the label counts, and the runs it failed.
2. **Class and mechanism,** with the log excerpt and `file:line`.
3. **Reproduction:** the command, the passes and failures, or "not reproduced".
4. **Repair,** and why it removes the mechanism instead of hiding it.
5. **Protection:** the assertion that still fails if the behavior breaks.
6. **Saving:** the failed runs per 30 days this removes, and the wall-clock and
   machine time of the repeats, from the summary.
7. **Confirmation after the change:** the repeated-run count the implementing
   spec must record, on the lane where the failure occurred.
8. **Confidence,** risk domains, and estimated changed lines.

## Verification

A fresh Opus verifier checks every repair decision. It tries to show that:

- the named mechanism does not explain the log;
- the repair hides the failure instead of removing its cause;
- the repaired test would pass on broken behavior;
- the failure is a regression or a product race instead.

A rejected repair becomes "cause not established", with the verifier's reason,
and stays in the report as an open failure.
