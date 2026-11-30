# Merge summary playbook

`merge_summary.md` is the pull-request title and description. Its reader is
someone looking at the target repository's history who has never seen the
specification, the pipeline, or this workspace. Write it for that reader:
it describes the code change and nothing else. Every engine writes from this template, and `validate_workflow.py` enforces the
structure and the banned-language list below.

Who writes it: the pipeline orchestrator, at audit PASS, before the Awaiting_Retrospective
package is moved. The retrospective re-checks it against this playbook and
rewrites it in place when the branch changed during the retrospective, so
that the note always describes the final branch.

## Template

Copy this shape exactly. No `# Merge Summary` heading, no `###` subsections,
nothing before `## Title` or after the `Not changed:` block.

```markdown
## Title

<Imperative sentence fragment, ≤ 72 characters, no trailing period>

## Note

<One paragraph, 2–5 sentences: what the change does and why it was needed.
Name the user- or caller-visible behavior first, the mechanism second.>

Key changes:

- <One behavior per bullet. Name the symbol or file in backticks when it
  helps a reviewer find the change; do not list every touched file.>
- <3–10 bullets. A small change may have 2.>

Not changed: <One sentence or a short list naming adjacent behavior a
reviewer might expect to have changed and that was deliberately left alone.
Omit anything nobody would expect to have changed.>
```

Worked example:

```markdown
## Title

Merge repeated calendar imports instead of duplicating events

## Note

Importing the same calendar twice previously added a second copy of every
event, so each repeat import cluttered the schedule. Both import paths (file
upload and subscription refresh) now match events by their identifier and
update the stored copy, so a repeat import changes only what differs.

Key changes:

- New `event_matching.py` matches an incoming event to a stored one by its
  identifier and start time.
- A matched event keeps the reminders that the user added.
- File upload and subscription refresh share one update helper.
- `import_calendar` reports how many events it added, changed, and left
  alone.

Not changed: recurrence rules, time zone handling, the stored event format,
and the UI. Callers of `import_calendar` that ignore its result need no
change.
```

## Writing checklist

Run every item before treating the file as finished.

Title

- Reads as an imperative sentence fragment a maintainer would write in
  `git log`: "Merge repeated calendar imports", not "Identifier-based
  deduplication for calendar import" and not "Deliver the builder platform".
- Names the behavior, not the package, slice, phase, or specification.
- No conventional-commit prefix (`Feat:`, `Fix:`, `Refactor:`, `Docs:`).
- No trailing period, no parenthetical slice or version tags, ≤ 72
  characters.

Opening paragraph

- Leads with what a user or caller observes; the mechanism follows.
- States why the change was needed in one clause when the title does not
  already make it obvious.
- Contains no lists, no hashes, no counts, no verification claims.

Key changes

- Each bullet is one behavior or mechanism, not one file. Group changes
  that belong together; drop bullets that only restate the opening
  paragraph.
- Identifiers appear in backticks; prose around them stays plain English.
- Tests are mentioned only when the coverage itself is the deliverable or
  a test-visible contract changed (a fixture API, a golden format).
- Documentation is mentioned only when a published guide's contract
  changed; internal doc touch-ups are not listed.

Not changed

- Lists only things a reviewer of *this* change might reasonably expect to
  have moved. Do not restate anti-requirements or boundaries by ID.
- Written as behavior ("the UI", "server lifecycle"), not as file paths
  or rule references.

Whole file

- Exactly two `##` headings, in order, and no other heading of any level.
- Nothing about who wrote it, how it was reviewed, what was verified, what
  is still pending, or what happens after merge. Those facts live in
  `review_report.md`, `materials_needed.md`, and `retrospective.md`.
- No sentence about human materials. If materials are required,
  `materials_needed.md` exists and says so; if none are required, nothing
  is said.
- No workspace vocabulary: read the banned list below and search the file
  for each pattern.
- The note still makes sense if `spec.md` is deleted.
- Rewrite, never append. A retrospective that changes the branch updates
  the paragraphs that became false; it does not add a dated section.

## Banned language

The validator rejects the file when any of these appear. The left column is
the pattern (case-insensitive); the right column is the replacement.

| Banned | Why / instead |
| --- | --- |
| `spec 3`, `spec 04b`, `specification`, `the spec`, `this spec` | Readers of the repository do not have the spec. Describe the behavior. (`.spec` files and "execution spec" are code and stay allowed; write them with the extension or hyphen.) |
| Package tags: `C1`, `C3a`, `04b`, `08e`, `04f2`, `spec 01`, `Slice 1`, `Phase 2`, `Wave 2` | Workspace decomposition names. Drop them; the title names the behavior. |
| Requirement IDs: `AC-07`, `AR-03`, `R-02`, `F-11`, `D-03`, `T04`, `B-3`, `M-16`, `H-2`, `XS-1`, `BG-4`, `SC-1` | Tracker vocabulary. Say what the ID refers to, in words, or drop it. |
| `human material(s)`, `materials_needed`, `no materials`, `none required` | Handoff bookkeeping. Delete the sentence. |
| `retrospective`, `retro`, `critique`, `orchestrator`, `implementer`, `task reviewer`, `auditor`, `final audit`, `audit claim/pass/fail`, `owner-approved`, `owner decision`, `the owner` | Workflow roles and stages. The note has no process narrative. |
| `environment-limited`, `capable host`, `sandbox`, `xdist`, `full suite`, `push authorization`, `exact-final-HEAD`, `exact-SHA`, `CI run`, `Actions run`, `lane` | Verification evidence. Belongs in `review_report.md` / `retrospective.md`. |
| Test tallies (`1935 passed`, `60/60 green`), commit hashes (`7d601a6`, 40-hex SHAs), run IDs | Same. The reviewer sees CI on the PR itself. |
| `Feat:`, `Fix:`, `Refactor:`, `Docs:`, `Chore:`, `Test:` as a title prefix | The title is a sentence fragment, not a conventional commit. |
| `before merge`, `after merge`, `post-merge`, `pre-merge`, `follow-up`, `queued`, `deferred to` | Sequencing that only the workspace knows about. If something is deliberately out of scope, it goes under `Not changed:` as a plain statement. |
| `Claude`, `this session`, `this host` | The author is not part of the change. |
| `successfully`, `now correctly`, `properly`, `robust`, `comprehensive` | Editorial filler; the behavior statement already carries the claim. |

Checklist-only terms the validator deliberately does not match, because
they are real domain words in these repositories: "pipeline", "spec" next to
a file name or in "execution spec", "audit" as in the audit log, and "agent".
Use them only where the sentence makes the code meaning unmistakable
(`report_pipeline.py`, `client_config.spec`, the audit log). When the
validator flags a sentence, rephrase it rather than adding an exemption.
