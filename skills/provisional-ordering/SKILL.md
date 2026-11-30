---
name: provisional-ordering
description: Add best-guess, clearly marked `Completion Prerequisite:` lines to draft specification packages that write the same files, so the Nyx board shows a likely implementation order before critique. Uses the existing file-boundary overlap report and the packages' File boundaries tables only; never reads code and never replaces critique. Use when the owner points at an Under_Development folder or specification root and wants provisional dependency arrows to avoid parallel implementation of conflicting branches.
---

# Provisional ordering

Read `~/.agent-workflow/references/stop-reporting.md` and use its explanation
whenever requested work cannot proceed.

Purpose: the owner needs a rough order of operations for draft packages before
critique establishes the real one. This skill guesses an order from shared
written files and records it as arrows Nyx already draws. A wrong guess is
cheap: critique finds the true dependency and the guess is deleted. The guess
is never evidence of a contract dependency.

## Authority and limits

- The owner's invocation naming a folder or specification root authorizes this
  skill's edits to the header block of `spec.md` in packages in
  `Under_Development` only. It overrides the planner rule
  "Add an unmarked `Completion Prerequisite:` only for a real contract dependency"
  for provisional lines that carry the marker below, and for nothing else.
- Edit only a `Provisional ordering:` marker and the `Completion Prerequisite:`
  line directly above it, and only when both name the same UUID. Any other
  `Completion Prerequisite:` line is a real dependency: never edit it. Never
  edit a `Package ID:` or any line without this skill's marker, never touch a
  package in Queue, In_Progress, Needs_Fixes, Awaiting_Retrospective, Done or
  Archive, never edit below the first `## ` heading, and never move or rename a
  package.
- Do not read production code, run tests, or judge semantic dependence. That is
  the critique's job and the reason this skill is cheap. Input is the overlap
  report plus each package's header, `## Objective` and `## File boundaries`
  table.
- No commits, pushes or git operations; specs live outside the product repos.
- Never use Fable. A delegated worker may return excerpts and report output
  only, never an ordering verdict.

## Helper script

`scripts/provisional_ordering.py` performs steps 2-7 mechanically and
deterministically. Prefer it; do the steps by hand only if it cannot run.

```bash
python3 ~/.agent-workflow/scripts/provisional_ordering.py \
  --spec-root "$SPEC_ROOT" \
  --scope "<the folder the owner named>"
```

Run it first without `--apply` and read the plan, then add `--apply`. The helper
finds Nyx by itself, through `NYX_CHECKOUT` and then the sibling `Nyx` of the
Loki clone, and uses that one checkout to resolve anchors and verify. Add
`--nyx-checkout "<a Nyx checkout>"` to use another checkout. If it finds no Nyx
it prints how to supply one and exits 2 before doing anything else. The rule
labels come from verb keywords in the File boundaries tables, so skim the plan for a
direction that looks wrong before applying; the helper cannot judge meaning.

## Procedure


1. **Scope.** The target is the folder the owner names (one product's
   `Under_Development`, or the specification root). Resolve it to
   `Under_Development` packages plus, as fixed anchors, any packages of the same
   product in Queue, In_Progress, Needs_Fixes or Awaiting_Retrospective.
2. **Remove prior guesses.** In each in-scope `Under_Development` package, find
   every `Provisional ordering:` marker line. Delete the marker and the
   `Completion Prerequisite:` line directly above it only when both name the
   same UUID. Otherwise delete an orphaned marker alone, leaving the real row
   above it. Any other `Completion Prerequisite:` line is a real dependency:
   never edit it. Recompute from scratch so reruns converge and stale guesses
   disappear.
3. **Run the overlap report** (`validate_workflow.py --overlap-report`, usage in
   `scripts/README.md`) against the specification root. Keep only pairs where at
   least one package is in scope and in `Under_Development`. Drop:
   - pairs already `direct`, `chain` or `cycle` (a declared order exists or a
     real problem needs the owner);
   - `conditional-only` pairs;
   - pairs whose `Target repo:` values name different repositories (the report's
     known false pairing, for example `Minotaur` versus `Minotaur Clone 1` is the
     same repository, so compare the repository, not the clone path);
   - pairs whose only shared paths are non-literal or unclassified.
   List every package the report lists as not inspected and say it cannot be
   ordered. Nyx's catalog is the authority for what an edge can target. Before
   using an anchor, confirm its Package ID appears in Nyx's catalog (the helper's
   Nyx checkout). If it does not, add no edge to it, leave that pair unordered
   and report it, because the edge would not resolve.
4. **Choose a direction for each remaining pair.** Use only these signals, in
   order, and record which one decided:
   1. A pair with a fixed anchor: the anchor goes first (it is already past
      critique or in flight).
   2. The package whose File boundaries rows for the shared files say
      create, add, introduce, replace, remove, rename or change a contract goes
      before the package whose rows say update, adjust, extend, document,
      or test.
   3. A package that only touches tests and documentation for the shared
      files goes after the package that edits their production counterparts.
   4. Otherwise the package with fewer Write rows goes first, then the package
      whose `Package ID:` sorts first, marked `low confidence`.

   Rank each package once, by all the files it shares, not file by file, so every
   shared file gives the same order and no cycle arises. When a cluster of
   three or more packages is ordered only by rule 4, report that the order inside
   the cluster is arbitrary.
5. **Shape the edges.** A file shared by three or more packages gets one linear
   chain, not an edge per pair. Skip any edge already implied by existing or new
   edges (transitive reduction). Add an edge only from a package to a target that
   has a valid UUIDv4 `Package ID:`. If adding an edge would create a cycle,
   leave that pair unordered and report it.
6. **Write the lines** in the header block, directly after the last non-blank
   line before the first `## ` heading (even when that line is prose), in this
   exact form, one pair of lines per edge. For a rule 4 edge write
   `rule 4 (low confidence)` in the rule field:

   ```
   Completion Prerequisite: <target-package-uuid>
   Provisional ordering: <target-package-uuid> | guessed <YYYY-MM-DD> from file overlap on <up to three shared paths>; rule <1-4>; delete when critique settles the order
   ```

   The `Completion Prerequisite:` line must contain only the UUID: Nyx marks any
   other content on that line invalid and draws no arrow. The marker is a
   separate line, which Nyx ignores.
7. **Verify with Nyx's parser.** Build
   Nyx's catalog (`provisional_ordering.py --verify`, or
   `nyx.catalog.build_catalog(root, completed_stage_names=['Done','Archive'])`)
   and confirm every provisional edge resolves. Fix any line that does not, or
   remove it and report it. Confirm each edited `spec.md` differs only by added
   marker and edge lines.

## Report

End with a short report: edges added (dependent, target, shared files, rule,
confidence); guesses removed from the previous run; pairs left unordered with
the reason (conflicting order, not inspected, cross-repository, no table,
anchor missing from Nyx's catalog), any cluster ordered by rule 4 alone, and
whether verification ran; and the packages
that had no changes. Remind the owner that these are provisional: critique
replaces them by deleting the marker line and its edge line, and keeps only an
unmarked `Completion Prerequisite:` for a real contract dependency.

If an edit would fall outside the limits above, or the overlap report cannot run
against the root, stop, explain why, and ask for the narrowest decision needed.
