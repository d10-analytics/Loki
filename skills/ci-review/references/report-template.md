# Report and handoff templates

## `<OUT>/ci_review_report.md`

```markdown
Status: designing | waiting on owner | done
Updated: YYYY-MM-DD

# <Repository> CI review: report

<One paragraph: what this report recommends, and the events and goal classes it covers. State
that it is review-only: no repository file, workflow or runner was changed, and no Actions run
was dispatched, rerun or cancelled.>

Terms used throughout: <define once: feature push, main push, dispatch, heavy slot, light
runners, hosted billed minutes, wall-clock, test-seconds versus job wall time.>

## 1. Summary
- Session SHA and sample: runs per event, date range.
- Goal order used, with the measured number behind each class kept or dropped.
- Reliability baseline per event: runs, runs that ended failed, runs with a flake signal,
  failures per class from the reliability review, and wall-clock hours lost per 30 days.
- Baseline per event: hosted billed minutes, heavy-slot minutes, light minutes, and wall-clock
  (median and worst), whether the event is serialized or bound by its longest job, its
  parallelism, time to first failure, plus the critical path.
- Monthly portfolio: runs per 30 days per event, machine hours per 30 days by event and by
  lane, each share, and the month total.
- Projection after all recommended packages, in the same units, including the month total.
  Name the simulation basis and how closely it reproduces observed runs.
- Suite size before and after: test count and lines of test code.
- Hosted lanes that produced no evidence in the sample, and GitHub's reason.

## 2. Constraints honored
Tier rules, slot counts, worker rules, contract tests and prior owner rulings, each cited. Never
copy runner threshold values; cite them.

## 3. Work packages
### 3.1 Ranking
A table ranked by the recorded goal order. Within wall-clock, rank the event with the most
wall-clock hours per 30 days first.
### 3.2 Package details
For each package (F* for reliability repairs, R* for CI structure, P* for test bodies, Q* for
test-value removals):
- what changes;
- the files and tests it touches, including every contract test that pins the changed layout;
- the saving per event and per cost class;
- the protection argument: for removals, the surviving assertions;
- the reliability effect; for an F* package, the failure class, the mechanism, and the
  repeated-run confirmation the implementing spec must record;
- required new measurements;
- estimated changed lines;
- the decision ids from the ledger.

## 4. Conflicts for owner decision
For each: the plain-language problem, the rule or contract, the saving at stake, the
recommendation, a materially different alternative only if one exists, and one exact decision
question.

## 4a. Failures with no established cause
Each failure the reliability review could not explain or the verifier rejected: the job, the
test, the runs, and what would establish the cause.

## 5. Kept-tests ledger
Tests examined and kept: the keep argument, one line each, and the SHA, so later reviews skip
them.

## 6. Coverage of this review
Packets reviewed, packets still queued, lanes not measured locally and why, coverage gaps, and
verifier sampling seeds.

## 7. Finding intake entries filed
One line each.
```

## `<OUT>/ci_review_handoff.md`

```markdown
Status: designing | waiting on owner | done
Updated: YYYY-MM-DD

# <Repository> CI review: state and handoff

Skill: `ci-review` (focus: reliability | jobs | tests, any combination). Review and recommend
only.

Goal order: <the recorded order, with the measured number behind each class kept or dropped>.

## Where this stands (read first)
<Phase reached, what is done, the single next step.>

## Identity
- Session SHA, worktree path (or "removed"), clone path.
- Owner exceptions granted this session: measurement runs (yes/no), predecessor moved (yes/no).
- docs/systems present: yes/no (names Finding intake systems).
- Predecessor reviews read, and the rulings carried forward: `working/predecessor_rulings.md`.

## Completed phases and evidence
Per phase: the date and time, the files written, the host state for measurement runs, and any
gaps.

## Queue
Packets queued in priority order, with the seconds at stake.

## Decisions
Verified and pending counts; ledger path; verifier sampling seeds.

## Agents
Per agent: role, model, packet, tokens, duration, and output path.

## Findings filed
One line each.
```
