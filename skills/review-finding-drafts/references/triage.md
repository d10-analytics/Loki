# Triage phase contract

This file governs the triage phase of the skill's sequence. The system review
`README.md` §2 (**Triage**) is the authority for what triage decides and for
the status values; this file orders the work and supplies the delegation and
write rules. When the wording differs, the README governs.

## Candidates and cap

- Candidates are entries whose `Status` is `new` or `seeded`, in the scoped
  systems' `open/` folders and in `inbox/`. `question` entries are never
  candidates.
- Default cap: 20 candidates per run, oldest first. Candidates beyond the cap
  stay untouched and are listed in the final report. The owner may raise or
  lower the cap at the triage pause.
- A scoped run (one system) takes `inbox/` entries only where the README's
  ownership rules (§1) or a **Location** in the system's `system.toml` assign
  them to that system. A repository-wide run takes every inbox entry.

## Delegation

- Evidence workers: one T1 worker per candidate or small cluster of candidates
  that share a file, through the host's native delegation (AGENTS.md **Model
  tiering**, ad-hoc `haiku` Agent calls under Claude Code). A worker returns
  locations, verbatim excerpts at the baseline SHA, command output, and
  dedupe hits (search terms used and entries matched). It returns no verdict.
- Verdict agents: confirming, discarding, marking duplicate, or marking
  `question` is a verdict, so the orchestrator never decides it. Each verdict
  comes from an ad-hoc `opus` Agent call at medium effort that receives the
  entry, the workers' evidence, and the baseline checkout path. Group
  candidates by system or shared file so one verdict agent sees related
  entries together.
- Workers and verdict agents run read-only in the baseline checkout under the
  system review README's scratch rules, write nothing under the review
  folder, and report any out-of-scope observation to the orchestrator.

## Verdicts

Each candidate gets exactly one verdict, with evidence:

| Verdict | Meaning | Applied as |
|---|---|---|
| `confirm` | Claim reproduces at the baseline SHA and is real. Names the owner system per README §1 and the **Kind** | `set --status confirmed [--system <name>]` |
| `discard` | No longer reproduces, not a problem, or fixed on `main` (name the commit when one fixed it; then `fixed` with `--spec` applies only if a merged package is named, otherwise `discarded`) | `set --status discarded` plus a `Status note:` line |
| `duplicate` | Matches an existing entry. Names that entry and the new location or evidence it should gain | `set --status discarded` plus a `Status note:` line; the evidence for the other entry goes in the report |
| `question` | The fix depends on intended behavior. Includes the question text the owner must answer | Reported only; see **Write rules** |

An entry whose header is not in template form, or that lacks a **Kind**,
cannot be confirmed as it stands: the verdict agent proposes the header values,
and the triage pause shows them.

## Triage pause

Present one table (entry ID, title, proposed verdict, owner system, evidence
in one or two lines, with the baseline location) and stop under the complete
decision-pause contract. Keep each message to what the owner can review at
once: when the table exceeds about 12 rows, send it in system-ordered pages and
collect the answers for all pages before applying anything. The owner may
change any verdict. A verdict the owner changes to `confirm`, `discard`, or
`duplicate` is final; one changed in a way that moves an entry to another
system re-runs only that entry's verdict.

## Write rules

Apply only owner-approved verdicts, and only through these writes:

- `review_entry.py --repo <Repository> set <id> --status ... [--system ...]` per
  entry. `set` moves an inbox entry into its system folder and revalidates
  placement.
- One `Status note:` line, `<date> <verdict> at <baseline short SHA>: <one-line
  reason>`, added to the header of an entry this run triages, because `set`
  cannot record a reason. No other edit to any entry.
- The run does not append evidence to a duplicate's target, does not create
  `questions/` entries, and does not edit `review.md`. It reports each of
  those to the owner, who files them or authorizes them separately. A
  `question` entry keeps its current status until the question exists, because
  `set --status question` without a cited question leaves the owner nothing to
  answer.
- Run `review_entry.py --repo <Repository> index` after the last `set` and stop
  on any placement error.

## Outputs for the next phase

The confirmed set (including entries confirmed earlier) feeds the grouping
proposal. Each confirmed entry's evidence is passed to its drafter as pointers
only; the drafter's own baseline verification stays independent and is not
skipped. Candidates that are `question`, beyond the cap, or deferred by the
owner are out of the grouping and appear in the final report with one line
each.
