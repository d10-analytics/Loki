---
name: merge-conflict-repair
description: Repair merge conflicts between a pull request or specification package branch and its base branch. Locate the PR, branch, and local checkout, diagnose every textual and semantic conflict, repair straightforward conflicts through delegated workers with independent review, focused tests, a merge commit, and a feature-branch push, and stop with decision-ready context when a conflict needs material or human decisions. Never rebases, force-pushes, or merges the pull request.
---

# Merge Conflict Repair

Read `~/.agent-workflow/references/stop-reporting.md`
and follow it for every stop. Routine blockers use its 2–4 sentence form;
material conflicts use its decision-pause contract. Include the same contract
in every delegated assignment.

Read `~/.agent-workflow/references/verification.md`
before pushing or assessing CI. When the target is a specification package,
also read `~/.agent-workflow/WORKFLOW.md` once for
package storage; skip the critique, execution, and retrospective authorities.

Read `~/.agent-workflow/references/checkout-state.md`
before resolving the target; remote lists, checkout discovery, and the
preflight cleanliness check come from it.

Delegated agents follow `AGENTS.md` **Model tiering**: workers that collect
evidence or edit files run at T1, and the independent resolution reviewer
runs at T3. In Claude Code, use the native agent tool with
`model: "haiku"` or `model: "opus"`; set the reviewer's `effort` to this
skill's row in the AGENTS.md **Model tiering** efforts table. Under `dsh`, run each as a
headless Claude Code job started from the workspace root and awaited as
`~/.agent-workflow/references/hosts/dsh.md` describes:

```bash
cd <workspace> && claude -p --model <T1 or T3 model ID> [--effort <efforts-table value, reviewer only>] \
  --permission-mode auto --permission-prompts none --output-format json \
  --max-turns 100 --session-id <fresh uuid> "<assignment text>"
```

Add `--add-dir "<spec-root>"` only for an agent that must read the package.

## User-facing contract and authority

At the first update, name the resolved repository, pull request, head and base
branches, and checkout, and say that straightforward conflicts will be repaired
and pushed to the feature branch while material conflicts stop for direction.

Invoking this skill for an identified pull request or package authorizes, for
that one head branch only:

- fetching the head and base branches;
- fast-forwarding the local head branch to its remote tip when it is strictly
  behind;
- creating a linked worktree for the branch when no clean checkout has it;
- merging the base branch into the head branch in that checkout, resolving
  straightforward conflicts through delegated workers, and running focused
  local tests;
- creating one merge commit and pushing it to the head branch without force;
- waiting for the CI that the push triggers and dispatching at most one full run
  when `verification.md` requires it; and
- recording the integration in the package, and in any ledger that the machine CI
  policy requires, as described below.

It does not authorize merging the pull request, pushing to `main` or any
default branch, force-pushing, rebasing, resetting, stashing, amending,
discarding or committing unrelated changes, editing approved `spec.md`
decisions or criteria, moving packages between lifecycle folders, or changing
behavior beyond what reconciling both sides requires. Undoing this skill's own
uncommitted merge with `git merge --abort` is permitted.

## Resolve the target

Run Git only inside product repositories, never in the workspace directory.

**Pull request number.** If the user names the repository or product, use it.
Otherwise query each GitHub remote in a fresh checkout-state document (each
repository group whose `remote.key` host is `github.com`) with
`gh pr view <n> --repo <owner/name> --json number,state,headRefName,baseRefName,headRepositoryOwner,isCrossRepository,mergeable,mergeStateStatus,url`.
Use the single open match. With no open match or more than one, ask which
repository is meant. A closed or merged PR, or a cross-repository fork head,
stops the skill.

**Specification package.** Accept a package path or an exact feature path. Look
under `<spec-root>/<repository>/` in `Awaiting_Retrospective`, `Done`, and
`Needs_Fixes`. Several matches need a short question. A package in `Queue`,
`In_Progress`, or one with a `.pipeline/<feature>/` execution copy belongs to an
active or pending pipeline. Stop and name it instead of changing its branch.
Read the package's `Branch:` and `Target repo:` lines. A
`Branch: not applicable — <reason>` value names no branch; stop and name the
package. Otherwise find its pull request with
`gh pr list --repo <owner/name> --head <branch> --state open`.
A package branch with no open pull request is still eligible; its base is the
repository default branch.

**Checkout.** Take every checkout from one fresh checkout-state document. The
target repository group contains the clone at the package's `Target repo:`,
or, for a pull request, has the `remote.key` of that GitHub repository; no
such group stops with the reference's outside-folders message. Its checkouts
are every worktree, main or linked, of every clone in the group; a worktree
Nyx could not read (null `head`) counts as having the head branch when that
branch's `checked_out_in` lists its path, and is not clean. Prefer the
checkout whose `head.branch` is the head branch; for a package, prefer its
`Target repo:` when it does. When several have it, or the preferred one is not
clean, stop and report each path. When none has it, create a linked worktree
from the package's `Target repo:` or the primary clone, at the location and
with the folder name that
`~/.agent-workflow/references/execution.md`
**Branches and worktrees** gives a linked worktree (read only that
subsection of the execution authority), and report the new path. A worktree
already registered at that path, in any state, stops for collision
resolution.

**Preflight.** In the chosen checkout:

1. The chosen checkout must be clean in a checkout-state document read after
   any worktree creation. Anything else stops the skill.
2. `git fetch origin <head> <base>`. If the network is blocked, retry once
   through the host's permitted escalation; otherwise stop, because cached
   refs are not evidence of the live branch tips.
3. Compare the local head with `origin/<head>`. If they are equal, continue.
   If the local branch is strictly behind, fast-forward it. If it is ahead or
   has diverged, stop: pushing would publish unreviewed local commits.
4. Record the head SHA, `origin/<base>` SHA, and their merge base.

## Diagnose

Run `git merge-tree --write-tree --name-only --messages origin/<base> HEAD`.
It computes the merge without touching the checkout. If it reports no
conflicts, make no change. Say so, give the merge-base and tip SHAs, and say
whether GitHub's mergeable state disagrees (for example a stale `UNKNOWN`, or
a base other than the one checked).

For each conflicted path, record:

- the conflict kind: content, add/add, modify/delete, rename/rename,
  rename/delete, binary, mode, or submodule;
- the intent on each side: the commits touching the path since the merge base
  (`git log --oneline <merge-base>..origin/<base> -- <path>` and the same for
  `HEAD`), the merged pull request or package that introduced the base-side
  change (`gh pr list --search <sha> --state merged`), and the branch package's
  relevant decisions when one exists;
- each conflicting hunk with a short excerpt of both sides and the merge base.

Then sweep for semantic conflicts that merge cleanly as text but not as
behavior. Look at symbols, files, configuration keys, fixtures, generated
outputs, or test expectations that the base side renamed, removed, moved,
re-signed, or changed and that the branch still uses or asserts on, and the
reverse. Haiku workers may extract this evidence. They return exact
`file:line` ranges, excerpts, and command output, never verdicts. Verify
everything you cite.

## Classify

A merge is **straightforward** only when every conflict hunk and every semantic
finding matches one of these patterns, and the combined result keeps both
sides' intended behavior without choosing between them:

1. **Independent additions.** Both sides add distinct entries in the same
   place, such as imports, list or registry items, test cases, documentation
   sections, or changelog lines. Keep both, ordered by the file's existing
   convention.
2. **Already-contained change.** One side already contains the other's change,
   such as the same fix landing on the base through another pull request.
   Keep the version that contains both, verified hunk by hunk.
3. **Presentation only.** The sides differ only in whitespace, formatting, or
   import order, and their content is semantically identical. Follow the
   base's formatting.
4. **Regenerable output.** The path is a generated or built artifact (rendered
   PDFs, lockfiles, generated stubs or documents) with a generator documented
   in repository instructions and runnable here. Regenerate it from the merged
   inputs; never hand-merge generated content.
5. **Mechanical follow-through.** The base side made a pure one-to-one rename,
   move, or signature change, confirmed by its commit, and the branch's new
   uses only need the same mapping.

Classify as **material** when any of these is true:

- both sides change the same logic, value, default, message, or contract
  differently;
- an edit on one side meets a deletion or rename on the other, and the intent
  is not established;
- test expectations disagree, or a base-side change invalidates a fact,
  decision, acceptance criterion, file boundary, or merge-summary statement
  the branch relies on;
- the resolution touches CI workflows, dependency pins, security, licensing,
  or confidential code on both sides;
- the generator is undocumented or cannot run here; or
- the evidence leaves any doubt. Uncertainty is material.

One material conflict stops the whole merge. Do not resolve or push part of it.

## Material stop

Change nothing in the checkout. Present every conflict together, with the
straightforward ones summarized alongside their intended resolutions. For each
material conflict, follow the decision-pause contract:

- which product behavior or workflow is affected;
- what the base changed (with its pull request) and what the branch changed;
- both hunks and the merge base, quoted briefly;
- the practical consequence of each resolution, with one realistic example;
- your recommended resolution and why; and
- materially different alternatives.

Resolve decisions one at a time, each ending with one exact question. If a
direction would contradict the package's approved decisions or criteria, say
so before asking. On approval, record that consequence in the integration note
and report that the package needs a fresh retrospective, because its `READY`
status no longer covers the branch. Do not edit `spec.md`.

Once every conflict has a straightforward pattern or an explicit owner
direction, continue with **Repair**. Owner directions are binding resolution
rules for the workers and the reviewer. In a later session, repeat preflight
and diagnosis first. A direction applies only to the same hunks at the same
SHAs.

## Repair

1. Start the merge in the checkout:
   `git merge --no-ff --no-commit origin/<base>`.
2. Split the conflicted and follow-through paths into disjoint file clusters.
   Give each cluster to one Haiku worker. Dispatch independent clusters
   together. Each assignment names the checkout, the exact files, every hunk
   with its pattern or owner direction, the generator command for regenerable
   paths, and the stop-reporting contract. Workers edit only their files,
   leave no conflict markers, run no Git command that changes state, and
   report any hunk that does not fit its rule instead of improvising.
3. Verify the result yourself:
   - `git diff --check` is clean, and no conflict markers remain in any
     resolved path;
   - every hunk matches its assigned rule;
   - the pull request's net change survives. Compare
     `git diff <old-merge-base> <old-head>` with
     `git diff --cached origin/<base>`, file by file. Every
     difference must be explained by a resolved hunk or base-side
     follow-through.
4. Dispatch one fresh Opus reviewer that did no part of the resolution. Give
   it the checkout, both tip SHAs, the merge base, the conflict inventory with
   each side's intent, the semantic sweep, the assigned rules, and the staged
   resolution (`git diff --cached HEAD` and `git diff --cached origin/<base>`). Ask
   it to confirm each classification and resolution and to look for missed
   semantic conflicts. Ask for a `PASS` or `CONCERNS` verdict with findings
   that cite `file:line`. Address concerns that fit a straightforward pattern
   and re-review once. Treat any other concern as a material conflict: run
   `git merge --abort` and follow **Material stop**.
5. Run the repository-prescribed focused tests, lint, and type checks for the
   resolved paths and their direct dependents, in the environment that
   repository instructions name. These are feedback only. A failure caused by
   the resolution is fixed under step 4's rules. Before calling a failure
   pre-existing, show it also fails on `origin/<base>`. Unresolved ownership is
   reported as unknown and stops before commit, with the merge aborted.
6. Commit the merge with Git's default merge subject. The body lists each
   resolved path with its pattern or owner direction and the regeneration
   commands used. Follow the host's commit attribution rules. Generated
   artifacts are resolved inside the merge commit unless repository
   instructions require otherwise.
7. Confirm the remote, the destination branch, and that the outgoing commits
   are exactly the merge commit plus base-branch commits already on the
   remote. Then run `git push origin <head>` without force. If the push is
   rejected because the remote moved, stop. Report the new tip and resume from
   preflight only on the user's instruction.

## Verification and package record

The merge commit is the branch's new final HEAD. Earlier CI evidence covers
it only under `verification.md` **Evidence reuse**. Wait for the lanes that
the push triggers to finish, using the host's native waits and that policy's
15-minute check interval. Dispatch one full run at the new HEAD only when the
policy's risk triggers, the repository matrix, or the package's exact-SHA
requirements apply to the merged delta. Diagnose failures with targeted
reruns. When the machine CI policy (`verification.md` **Execution tiers**)
defers jobs that GitHub did not start, treat them and record them at the new HEAD
as that policy says.

When the target is a package, record the integration:

- With a `retrospective.md`, add a dated
  `### Base integration YYYY-MM-DD` subsection at the end of its
  `## Final status and exact-HEAD evidence` section. Add no new `##` section.
- Without one, append a dated `## Base integration YYYY-MM-DD` section to
  `review_report.md`.

Record the previous head, the merged base SHA, the new HEAD, each resolved
path with its pattern or owner direction, the reviewer verdict, the focused
commands run, the push, each CI run and job ID with its tested SHA, runner and
conclusion, the evidence-reuse reasoning, and any ledger row ID. Leave
`Status:`, `merge_summary.md`, `spec.md`, and the package location unchanged.
If required CI fails or ownership stays unknown at the new HEAD, say plainly
that the package's recorded status no longer holds for the branch, and
recommend diagnosis or a fresh retrospective. Run
`validate_workflow.py --package "<package>"` after editing.

## Report

Finish with:

- the repository, pull request URL, checkout path, and any worktree created;
- the previous head, merged base, and new HEAD SHAs;
- each conflict with its classification and resolution;
- the reviewer's verdict, the focused commands and results, the push result,
  and CI run IDs with conclusions or pending state;
- the package record and ledger updates; and
- what remains for the owner, normally reviewing and merging the pull request.

A material stop ends instead with the decision pause above.
