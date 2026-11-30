# Test value: what stays, what goes

Every test costs CI time and maintenance. A test stays only when it carries a
**keep argument** backed by evidence. Without one, the default decision is to
delete it, merge it into a stronger test, or shrink it. This does not license
losing protection: any behavior that still matters must remain guarded by a
surviving assertion that would fail if the behavior broke.

Why the burden sits on keeping: suites grow one reasonable test at a time, and
nobody prunes them, because each test looks harmless on its own. Research on
test-suite reduction shows large suites can lose more than 70% of their size and
runtime. It also shows that coverage-only pruning costs real fault detection
(about 12.5% on average), so coverage nominates candidates and assertions decide.

## Keep arguments (at least one, with evidence)

1. **Unique behavior.** The test guards a behavior no surviving test guards.
   Evidence: the assertion, `file:line`; why no other test's assertion would
   fail if this behavior broke; and, where it is borderline, a mutation probe.
   Break the behavior in a scratch copy or with a scratch monkeypatch, and show
   that this test fails while the candidate survivors pass.
2. **Real regression.** It reproduces a defect that actually happened. Evidence:
   the fixing commit or issue, from `git log -S` / `git blame` on the test.
3. **Risk domain.** It exercises a security, authorization, persistence,
   data-integrity, concurrency or recovery property through the real path, not a
   stub of the property. Duplicates inside a risk domain may still merge; the
   property itself keeps a guard.
4. **External contract.** It pins something another party depends on:
   - a cross-repository schema or protocol;
   - a public API;
   - an installer or upgrade path;
   - a file format in the published schema reference.
5. **Cheap and unique.** It runs in milliseconds, is deterministic, and is the
   only guard of its behavior. Argument 1 covers this; it is listed so that
   cheap unique tests are not churned for no saving.

"It might catch something," "it was hard to write," "it raises coverage," and
"another file has the same pattern" are not keep arguments.

## Delete-default candidates

- **Change-detector tests.** These assert the exact text or shape of workflow
  YAML, docs or source rather than a behavior. Every edit to the target breaks
  them, so they tax the very consolidation this review recommends.
- **Execution-only tests.** These assert only that code ran, returned non-None,
  or produced a key or file. The workspace Evidence rule already forbids them.
  Strengthen one only when the behavior has no other guard; otherwise delete it.
- **Subsumed tests.** A stronger test's assertions already fail for every way
  this one could fail.
- **Redundant parametrization.** Cases that take the same branch and assert the
  same property. Keep one per distinct branch or boundary.
- **Permanently skipped or xfailed tests** with no dated owner decision behind
  them.
- **Tests of removed or superseded mechanisms**, which survived because nothing
  failed.

## CI-contract tests

Some tests read the workflow, shard maps or collection config. Judge each
assertion by what it guards:

**Keep, as a small invariant set:**
- every test file is owned by exactly one job;
- zero-skip and zero-selection guards on lanes that must not pass empty;
- pinned action SHAs;
- required secrets fail closed;
- the event-to-lane coverage the repository's testing strategy requires.

**Delete or collapse:**
- assertions that freeze a specific timeout, step order, step name, shard
  membership list or comment text;
- anything else that restates the YAML.

When the repository's own instructions or testing strategy mandate the frozen
form (for example a closed shard contract), do not recommend breaking it.
Report it as a conflict for the owner. State the change to the instruction, the
tests that collapse, and the saving at stake, including the maintenance cost:
lines of contract test and how many past CI changes had to edit them, from
`git log --follow`.

## Decisions

Each candidate gets exactly one decision:

- **delete;**
- **merge or parametrize;**
- **shrink:** a smaller fixture or data size, fewer iterations or epochs, a
  wider fixture scope, a fake at a real boundary, or a shorter wait made
  deterministic;
- **move:** to another lane, tier or event, for example main-only instead of
  every push; or earlier or later within its job, so a cheap failure shows
  before an expensive one;
- **strengthen;**
- **repair:** remove the mechanism that lets the test fail on correct code.
  `reliability.md` holds the rules and the fields a repair states. A flaky test
  with no keep argument still gets delete, merge or shrink here; flakiness
  alone is never the reason;
- **keep,** naming its keep argument and evidence. A kept test whose design
  spends more machine time than one proving the same behavior gets **shrink**
  instead (workspace `AGENTS.md` **Evidence and tests**).

Every decision except keep states:

1. **Protection.** The behavior protected, or "none" for a pure
   change-detector. For delete or merge, name the surviving test and the exact
   assertion (`file:line`) that would still fail if that behavior broke.
2. **Saving.** Measured seconds saved, and which jobs and events they come out
   of.
   - Say whether they sit on the critical path: the heavy slot, the file that
     sets a shard's worker wall time under `--dist loadfile`, or a hosted lane.
   - Convert test-seconds to job wall time by the worker count.
   - Say how any estimate was derived.
3. **Reliability.** Flake risk added or removed, and determinism. Name any
   mechanism from `reliability.md` that the changed test keeps or gains: a
   merged test that shares state, a wider fixture scope that tests mutate, a
   shorter wait that is still a real wait.
4. **Contracts.** Every test, contract or doc that must change with it: shard
   contracts, workflow-contract tests, collection contracts, testing docs.
5. **Confidence,** and anything not verified.
6. **Risk domains** touched, from: security, authorization, persistence,
   data_integrity, concurrency, recovery.
7. **Estimated changed lines.**

## Which decisions get verified

A fresh Opus verifier checks:

- every repair;
- every delete or merge that removes a test with a keep-argument claim;
- every shrink that widens a fixture's scope;
- every decision touching a risk domain;
- every decision saving more than 30 seconds, or any heavy-slot or hosted time;
- every collapse of CI-contract tests;
- a random 10% of the rest. Record the seed.

The verifier tries to show that protection is lost, that a surviving assertion
would not fail, that flakiness rises, that a contract weakens, or that the
saving is wrong. Probes run only in the scratchpad, never against repository
files.
