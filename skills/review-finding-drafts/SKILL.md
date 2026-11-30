---
name: review-finding-drafts
description: Draft code-spec packages from system-review findings - first triage untriaged (`new`/`seeded`, including inbox) entries and pause for the owner's verdicts, then propose themed groups of the confirmed entries, pause again, and after the owner approves the grouping dispatch one delegated drafting subagent per approved group to write each package's spec.md. Use when the owner asks to turn a system's or repository's open finding entries (todo items) into spec drafts. Do not use to critique an existing draft (critique-spec) or to execute a queued specification.
---

# Draft code-spec packages from open system-review findings

`<spec-root>/<Repository>/Under_Development/system_review/README.md` §2
(**Triage**) governs what triage decides and the status values, and §4
(**From batches to specs**) governs what a batch draft covers and how the
batch, the findings and the package link; `<spec-root>/<Repository>/template_spec.md`
is the draft template. When a repository's review folder has no `README.md`,
follow the canonical one that the **Finding intake** section of the workspace
`AGENTS.md` names, and say so in the final report; a missing `template_spec.md` is a blocker. This
skill orders the work and supplies the triage and drafting contracts; the
authorities govern when wording differs.

## Read at start

- `.agent-workflow/WORKFLOW.md`'s **Skill authorization gate** to confirm the
  owner's authorization and scope for this run.
- This skill's `references/triage.md` completely when any triage candidate
  exists, and `references/drafting.md` completely. `drafting.md` is the shared
  drafting contract; embed it in every drafter assignment rather than pointing
  the subagent at skill files.
- `.agent-workflow/references/stop-reporting.md`, for the decision-pause
  contract the triage approval, the grouping approval and every blocker follow.
- Your own host file only: `references/hosts/claude-code.md` or
  `references/hosts/dsh.md` (waiting and
  notification discipline), with the workspace `AGENTS.md` **Model tiering**
  note on this skill's delegated drafting agents.

## Boundaries

- This skill runs no critique and never reads `references/critique.md` or any
  critique- or execution-stage authority. Queuing a draft needs a separately
  authorized `$critique-spec` run; this skill performs none of it.
- Write only: the approved package folders' `spec.md` and `run.md`, this run's
  `tracker.md` batch rows, this run's finding statuses and systems through the
  `review_entry.py --repo <Repository> set` command, one `Status note:` line
  on each entry the triage phase disposes of (`references/triage.md`
  **Write rules**), and regenerated `index.md`. Never otherwise edit finding
  entries, and never edit `review.md`, `questions/`, existing packages, or
  anything else. A package's state lives in its stage folder and its
  findings, so no planning `README.md` row is added.
- No product edits, no feature branch, no push. A drafter's local verification
  probes run read-only in the assigned baseline checkout under the system
  review README's scratch rules.

## Sequence

1. Resolve repository and scope: one system, a repository's `inbox/`, or the
   whole repository. Require a target-repo clone clean on current `main`,
   record the baseline full SHA, and read the `docs/systems/<name>/README.md`
   boundary narrative of each system in scope.
2. **Review the open items.** Sort the scoped entries into the ready set
   (`Status` `confirmed` or unlinked `batched`; an entry the batch table already
   links to a spec is covered), the triage candidates (`new` or `seeded`, in
   `open/` folders and `inbox/`), and `question` entries, which are out of
   scope and listed in the final report with the blocking question. Read the
   ready set whole to discover shared mechanisms.
3. **Triage the candidates, then pause.** Skip this step and step 4 when there
   are no candidates. Otherwise follow `references/triage.md`: evidence
   workers, then a verdict per candidate from a separate verdict agent, then
   one verdict table presented under the complete decision-pause contract.
   The owner's answer fixes each entry's verdict and system.
4. **Apply the approved triage.** Make only the writes `references/triage.md`
   **Write rules** allow, run `review_entry --repo <Repository> index`, and add
   the newly confirmed entries to the ready set. When the ready set is empty,
   report the triage results and stop; there is nothing to group.
5. **Propose groups, then pause.** Group the ready set by shared mechanism,
   overlapping file boundaries, and joined product behavior - the same theme
   one batch gets under §4; a group may span systems. Walk the code enough to
   name extended consequences (sibling callers, shared helpers) each group's
   spec will have to own. Present the proposal as a table (group, findings,
   proposed package slug, one-line objective) and stop under the complete
   decision-pause contract. The owner's answer fixes package boundaries and
   batch rows; an adjusted grouping restarts step 5 with the same answers.
6. **Record the approved batching.** Create or extend `tracker.md` batch rows
   (this is an owner-directed session by definition), create each package
   folder `Under_Development/<slug>/`, and generate one Package ID UUID and
   `spec/<slug-with-dashes>` branch name per package for the assignment.
7. **Dispatch.** One delegated drafting subagent per approved group through
   the host's native delegation, started as separate concurrent background
   runs; under `dsh` that is the harness subagent tool, which runs the
   parent's T1 route (AGENTS.md **Model tiering**), not a headless Claude role
   run.
   Waiting and notification discipline follow the host file. Each assignment
   embeds `references/drafting.md` plus the group envelope it requires, and
   passes any triage evidence for its entries as pointers.
8. **Collect and check.** On each completed run, read the draft against the
   drafter's report: every cited finding appears as verified current behavior,
   the entry-to-`F-` map is complete, decisions distinguish derivable `D-`
   records from marked `OPEN` owner decisions, file boundaries stay within
   the findings' locations, and the final hygiene task is present (§4).
   Continue the same subagent's conversation for bounded corrections; report
   material defects or scope questions to the owner instead of rewriting the
   draft.
9. **Bookkeeping.** For each draft: `review_entry.py --repo <Repository> set
   <id> --status specced --spec "<Repository>/<package> (Package ID <8 hex>)"`
   per finding, name the same package in its tracker batch row under §4's row
   rule, run `review_entry --repo <Repository> index` to revalidate placement,
   and report drafts, triage results, skipped and deferred entries, duplicate
   evidence and questions the owner must file, and open decisions to the owner.
   The drafts remain unapproved.
