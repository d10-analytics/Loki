# CI-structure lenses

The CI-structure reviewer works through these lenses with the Phase 1 and 2
data. Every recommendation:

- cites the measured numbers;
- obeys **Execution tiers** in `verification.md` and the repository's own CI
  rules;
- names every contract test or doc that must change with it.

A rule that blocks a large saving goes to the owner as a conflict.

Start from the **Wall-clock breakdown** in `summary.md`. When an event is
serialized, lenses 2, 4 and 9 decide its wall-clock. When its longest job
bounds it, lens 4 and the test review of that job's selection do. Rank
recommendations by the goal order recorded in the handoff.

## 1. Hosted lanes

Hosted minutes are the only cash cost and the easiest evidence to lose.

- List each hosted job with its billed minutes per run (per-job minute rounding
  × OS multiplier) and the events it runs on.
- List jobs GitHub refused to start (`never_started.csv`) and the reason. A lane
  that has produced no evidence in the whole sample currently proves nothing.
  Recommend either restoring it or retiring it explicitly; do not leave it
  silently red.
- For each hosted lane, check whether it needs a hosted image (Windows, macOS,
  hosted-image behavior, or a public repository). If not, it belongs on a local
  tier after a per-job measurement.
- For Windows and macOS lanes that do need the image, ask whether they must run
  on every main push, or whether a release, label or dispatch trigger proves the
  same thing. Name the evidence each trigger would lose.

## 2. Job count versus fixed cost

- For each job, compare setup (checkout, LFS, Python, venv, install,
  collection and import) with test time. A job whose setup is a large share of
  its duration is a merge candidate. Shards of a few minutes that repeat a full
  install are the usual case.
- Merging trades parallelism for setup. Project both sides with the
  list-scheduling model on the real slots before recommending it. Fewer, larger
  shards often win on a small light-runner pool.
- Find jobs that install the full dev environment to run one cheap tool (lint,
  a single script), and checks that run identically in two jobs on the same
  event.

## 3. Matrix value

- For each matrix axis, state what distinct evidence each value adds: a Qt
  binding, Python version, OS or dependency set. Keep a combination only when it
  can fail differently from its neighbors.
- Look for matrices that could cover the axis once (for example one binding
  across all sub-packages, plus a dedicated binding-agreement job) instead of
  the full product.

## 4. Shard balance and selection

- **Hand-maintained shard lists.** Lists of node IDs balanced by hand, enforced
  by a contract test, cost a workflow edit and a test edit at every rebalance.
  Compare with duration-based splitting: stored durations plus
  `--splits/--group`, with the `least_duration` algorithm. Report it as a
  conflict wherever the repository mandates closed shard ownership.
- **Wall time on one worker.** Under `--dist loadfile`, one file sets a worker's
  wall time; flag files that dominate their shard.
- **Coverage gaps and overlap.** Tests selected by several jobs on the same
  event are paid twice; files selected by none are unprotected.

## 5. Event routing

Route before cutting. A proof belongs at the rarest event at which its failure
is still attributable to a change that event contains, and still early enough
to act on. Name the change that can make the proof fail; if an event's diff
cannot contain that change, the proof does not belong on that event. Moving a
proof keeps it, so assess routing for each lane before recommending test
deletions, and weigh it by the monthly portfolio: a lane on the most frequent
event is the largest routing saving.

- For each lane, check which events run it: feature push, pull request, main
  push, dispatch, schedule. Compare against what the repository's testing
  strategy requires. Flag lanes that run where nothing requires them.
- Artifact builds and install or lifecycle proofs fail only when their inputs
  change (packaging specs, installers, requirements, entry points, service
  registration, the shipped-file manifest). Check whether they run on events
  whose diffs usually leave those inputs unchanged.
- Path filters, or a changed-files gate, for lanes that only matter when
  specific paths change: docs-only changes, a sub-package, native code. Each
  filter must fail open on workflow or dependency changes.
- Check whether cheap checks gate expensive jobs (`needs:`), and whether a
  failed gate correctly fails the dependent check rather than turning it into a
  green skip.
- Check `concurrency` groups: superseded branch runs should be cancelled, main
  runs never.

## 6. Setup efficiency

- **Install caching on persistent self-hosted runners:**
  - a wheel cache or prebuilt venv keyed on the lock-file hash and Python
    version;
  - how it is invalidated;
  - how it stays compatible with fresh-venv and hash-pinned install contracts.
- **Partial LFS pulls,** shallow checkouts and `fetch-depth`.
- **Collection and import cost,** from the `--collect-only` timings. Heavy
  imports at module level in `conftest.py` are paid by every job.
- **Test scratch** on tmpfs where fsync dominates.

## 7. Worker counts, timeouts, tiers

- Check xdist worker counts against measured per-job memory peaks and the
  tier's limits. Follow the machine CI policy's worker rules on self-hosted
  runners.
- Re-routing a heavy job to light needs a fresh per-job measurement under the
  routing rules. Recommend the measurement, not the move.
- Check timeouts against the published timeout formula. A timeout far above the
  measured duration hides hangs; one too tight causes false failures.
- Runner-count changes belong to the owner of the runners, not to product work,
  and must fit the published capacity limits.

## 8. Workflow file health

- Header comments that restate test cases or counts drift. Recommend pointing
  to the testing strategy doc instead.
- YAML anchors or reusable workflows can remove duplicated step blocks. Note
  the effect on any workflow-contract test that parses literal steps.
- Unpinned or outdated actions are a security finding for Finding intake, not a
  cost finding.

## 9. Queueing and runner contention

A serialized event finishes when its runners have worked through all its
machine time, so its wall-clock is about machine time divided by the runners
it gets. Three things shorten it: less machine time, more of it in parallel,
and less competition for the runners.

- Split each job's start delay into time behind `needs:` prerequisites and
  time waiting for a free runner, from the Phase 1 critical path.
- Compare the measured parallelism with the runners the repository's tiers
  publish. Parallelism well below the runner count means `needs:` chains, a
  matrix `max-parallel`, or tier routing leave runners idle; name which.
- Sum the setup seconds the event repeats across its jobs. On a serialized
  event every repeated install is wall-clock, so this sum is the first saving
  to project (lenses 2 and 6).
- List the jobs that wait on the shared heavy slot, and what held it: this
  repository's other jobs, a superseded run not yet cancelled, or another
  repository's run. Cite the overlap from the triage table.
- Check that a new push cancels the branch's superseded run before it takes a
  runner, and that a dispatch at a SHA does not repeat a push run at the same
  SHA. Cite the repository's evidence-reuse rule; do not restate it.
- Order the queue: when jobs compete for one runner, the job on the longest
  `needs:` chain should start first.

Contention from another repository is a finding for that repository's review
and for the owner of the runners, stated with the measured overlap. Do not recommend runner-count
changes here.

## 10. Order and time to first failure

A failing run should say so as early as its cheapest failing check allows.
Compare each event's median time to first failure with its wall-clock, and
with the duration of its cheapest job.

- **Between jobs.** Lint, type and collection checks run first and gate the
  expensive jobs through `needs:`, when their own duration is small beside the
  queue they save. A gate that adds a serial step to a longest-job event
  lengthens every green run; project both the red and the green case.
- **Within a job.** Order steps and pytest invocations by ascending measured
  cost when they are independent. A cheap proof must not sit behind an
  expensive one in the same step.
- **Within a pytest run.** Under `--dist loadfile` a worker finishes with its
  slowest file; check whether the slow files are spread across workers, and
  whether `worksteal` or duration-ordered collection shortens the tail. A
  recommended order must be deterministic and must not depend on a cache that
  the runner may not keep.
- **Fail fast.** On events whose purpose is feedback, check whether a first
  failure stops the remaining work (`--maxfail`, matrix `fail-fast`,
  cancelling dependent jobs). On events whose purpose is evidence, the full
  result is the evidence; do not recommend fail-fast there.
- Reordering never removes a test and never changes which events run it.

## Projection

Project every package with list scheduling over the measured job durations:

- **Slots:** the published self-hosted runner and slot counts, and
  hosted runners treated as unlimited but billed.
- **Runs:** each event alone on the slots, plus a replay of the sample's real
  arrival times when contention matters.

Report for each event, before and after: failed runs with a flake signal per
30 days, hosted billed minutes, heavy-slot minutes, light-runner minutes,
wall-clock (median and worst), time to first failure, and machine time
per run and per 30 days, with the month total across events. A change that
cuts wall-clock by adding jobs or shards adds provisioning and repeated setup;
score it on monthly machine time as well as latency, and state both.
