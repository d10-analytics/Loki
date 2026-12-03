---
name: repo-git-cleanup
description: Safely bring local main to the live remote head and remove fully integrated local Git worktrees and non-main branches after merge, without requiring the user to pull or switch branches first; remote branch inspection or deletion only as an explicitly requested follow-up. Never integrates work or rewrites history.
---

# Repo Git Cleanup

Read `~/.agent-workflow/references/stop-reporting.md`
and use its 2–4 sentence explanation whenever requested work cannot proceed.
Include the same contract in any delegated assignment.

Under `dsh`, delegated agents in this skill are `dsh` subagents, which run the
parent's T1 `dsh` route (AGENTS.md **Model tiering**).

## User-facing contract and authority

At the first update, say that the default cleanup is local-only: it brings local
`main` up to the live remote head, removes eligible local worktrees and
non-`main` branches, and leaves remote branches unchanged unless the user
separately requests remote inspection or deletion.

An explicit cleanup request for a named repository authorizes deletion of local
candidates that pass the integration proofs below. It also authorizes two
non-destructive operations that make the cleanup possible without any manual
step by the user: updating local `main` to `origin/main` by fast-forward only
(creates no merge commit, discards nothing), and switching a clean primary
checkout to `main` when its current branch or detached HEAD is itself proven
integrated. It does not authorize merge, rebase, reset, stash, commit, push,
remote deletion, history rewriting, or Git configuration changes. If the user
asks only whether cleanup is safe, perform the same inventory and proofs and
report without changing anything, including `main`.

Candidates are judged independently. A candidate that fails a proof, is dirty, or
needs a decision never blocks cleanup of candidates that pass; it stays in place
and is reported. When several repositories are named, treat each independently
and give one consolidated report at the end.

When a decision is needed, finish the full read-only inventory and bounded
investigation first. Present all exceptional targets together with their paths,
tip SHAs, evidence, consequences, and a single exact approval question. Do not
ask the user to attach a clean detached worktree to a temporary branch when Git
can prove its HEAD is already represented in `main`.

## Local-cleanup preflight

Clean the named repository only after the user has pushed, obtained the required
CI result, and merged. The user never updates local `main` or switches
branches first; steps 2 and 3 do it. The primary checkout may be on any branch.
Never infer safety from branch age, lack of an upstream, a clean primary
checkout, an earlier CI result, an earlier checkout-state document, or Nyx's
`removable` values.

Read `~/.agent-workflow/references/checkout-state.md` and take every fact below
from a fresh checkout-state document. The named repository is the clone
containing the worktree at its path.

1. Work in the named repository, never the multi-repository workspace. Its
   `default_branch.name` must be `main`; another name stops that repository.
   Inventory every worktree (including the primary checkout, the worktree with
   `main` true) and local branch from the clone's `worktrees` and `branches`,
   recording exact paths, attachment (`head.branch`, null when detached), tip
   SHAs, and which worktree has `main` checked out, if any. A linked worktree
   that is dirty, `locked`, or unreadable (`status` is not `ok` and `prunable`
   is false) makes only that worktree and its branch ineligible; when its `head`
   is null, the branch is the one whose `checked_out_in` lists its path. An
   unlocked `prunable` worktree has no directory left on disk, so its stale
   registration is eligible for `git worktree prune`; its attached branch (from
   `checked_out_in`, if any) is still evaluated independently under step 4 and
   is deleted only if it passes proof or has explicit exception approval. A
   clean detached worktree is not automatically unsafe; classify its HEAD as an
   anonymous cleanup candidate under step 4.
2. Refresh `main` to the live remote head and prune stale `origin/*`
   remote-tracking refs without requiring a checkout switch. Record `main`
   before and after and report both SHAs.
   - First run `git fetch --prune origin` (no refspec, so Git prunes all
     deleted remote-tracking refs under `origin/*`, not only `main`).
   - If `main` is checked out in a clean worktree, run
     `git -C <that worktree> merge --ff-only origin/main`.
   - If `main` is not checked out anywhere, run
     `git fetch origin main:main` from the primary checkout. The refspec has no
     `+`, so Git refuses anything but a fast-forward.
   - If `main` is checked out in a dirty worktree, `main` cannot be updated
     safely; stop that repository and name the worktree.
   Never use a plain `git pull`, a non-fast-forward merge or rebase pull, a
   forced refspec, or a reset. If local `main` has diverged from `origin/main`,
   or is ahead of it when `main` is not checked out, the fast-forward-only
   update fails; stop that repository and report both SHAs and the local-only
   commits. A `main` that is ahead and checked out is left unchanged by
   `merge --ff-only`, and step 3 stops it the same way. If sandbox network
   restrictions prevent the update,
   retry once through the environment's permitted escalation mechanism. Do not
   change remote URLs, credentials, or Git configuration. If the retry is
   unavailable, rejected, or fails, stop that repository; cached remote-tracking
   refs are not evidence of the live head.
3. Read a fresh checkout-state document. The repository group's
   `remote.check.status` must be `live` (rerun `nyx checkouts --json` once
   through the environment's permitted escalation mechanism if sandbox network
   restrictions caused the failure; otherwise stop that repository). Require
   `local_default.vs_remote` to have basis `live` and relation `equal`, so
   local `main` is the live remote head, and report `default_branch.sha`. Any
   other relation stops that repository.
4. Require the clone's `verdict_base` to have basis `live` and `sha` equal to
   local `main`. Prove that every non-`main` local branch and every clean
   detached HEAD is already represented in local `main` only by a `verdict`
   with state `merged` and one of these rungs, recording the candidate tip
   SHA, the rung, and the base SHA:
   - `ancestor`: the candidate is an ancestor of `main`.
   - `patch_equivalent`: every commit of the candidate that `main` lacks is
     patch-equivalent to a commit on `main`.
   - `tree_equal`: the candidate's complete tree equals the tree of a commit
     on `main`.

An attached worktree is covered by the proof for its branch, but its status must
also be clean. A clean detached HEAD that passes one of these proofs is an
ordinary eligible local candidate and needs no additional approval beyond the
cleanup invocation. Every other verdict, including `merged` by
`squash_equivalent` or `pull_request`, `not_merged`, and `unknown` for any
reason, is unresolved for that candidate and requires the bounded investigation
below; its rung and any pull request number are evidence for that
investigation, not proof. A verdict that is null outside the reference's
**Empty values**, or carries an unlisted value, is unresolved for that
candidate in the same way.

## Unmatched work and exceptions

An unresolved verdict, like a `git cherry` `+` in the remote follow-up, means
equivalence was not established; it does not prove useful work is absent from
`main`. Compare unmatched commits with likely
integration or replacement commits using targeted `git range-diff`, aggregate
diffs, and relevant implementation and test assertions. Split truncated output
before drawing conclusions. Keep this read-only: do not cherry-pick, repair, or
integrate work.

When a candidate path, branch, commit subject, or SHA indicates specification or
agent-workflow work, inspect the applicable `run.md`, `spec.md`, review report,
retrospective, and handoff records before asking the user. Records may establish
that work was incorporated, superseded, intentionally abandoned, or retained as
forensic evidence, but they are deletion evidence rather than deletion authority
unless they explicitly record authority for the exact target.

Classify each unmatched candidate as incorporated, superseded, unique, or
unresolved. Report supporting commits and paths, any behavior or tests that would
be lost, and whether the conclusion comes from exact Git equality, semantic
inspection, or tests actually run. Bound the investigation to the unmatched
changes and their replacement paths; report broader work as unresolved rather
than expanding into repair.

Semantic incorporation, supersession, abandonment, or forensic status alone does
not authorize deletion. Request explicit approval to discard every such exact
candidate, including its worktree path or branch name and reviewed tip SHA.
Unique or unresolved work remains blocked unless the user explicitly approves
discarding that identified work or uncertainty. An investigation request is not
disposal approval.

Consolidate exceptional candidates into one decision whenever possible. Reuse
approval already given for the same exact targets; do not ask again merely
because ordinary preflight must be repeated. Bind each exception to its reviewed
tip SHA. After approval, immediately repeat the fresh `main` refresh, read a
fresh checkout-state document, and repeat preflight steps 1, 3 and 4 before
any deletion. If a target tip or inventory changed, stop and reassess; approval
does not carry to a new commit or additional target. If `main` changed,
revalidate
every proof. Candidates that already passed ordinary proof are cleaned in the
first pass and do not wait for the exception decision.


## Local cleanup and proof

Act on every candidate that passed ordinary proof or has exact exception
approval, and leave the rest untouched:

1. If the primary checkout is on a non-`main` branch or detached HEAD whose
   candidate is eligible, the primary status is clean, and `main` is not checked
   out in a linked worktree, run `git switch main` there. If the primary
   checkout is dirty, its branch is not eligible, or `main` is held by a linked
   worktree, leave it as is and report why; its branch is not deleted.
2. Remove each verified linked non-primary worktree with `git worktree remove`,
   using its explicit path. Immediately before removing one,
   `git -C <path> rev-parse HEAD` must equal the tip recorded for it; a
   difference stops and reassesses that candidate. Remove worktrees
   sequentially. If any unlocked `prunable` linked worktree was recorded in
   preflight step 1 (directory absent on disk), run `git worktree prune` once
   to clear stale `.git/worktrees/` registrations; this never deletes any
   branch ref, and any attached branch is still deleted in step 3 only if it
   passed integration proof or has exact exception approval.
3. Delete each verified local non-`main` branch with `git branch -D`, using its
   explicit name. Immediately before deleting one,
   `git rev-parse --verify refs/heads/<name>` must equal its recorded tip; a
   difference stops and reassesses that candidate. This is appropriate only
   after integration proof or exact exception approval. Delete branches
   sequentially after worktrees. Never delete a branch that is still checked
   out in any worktree.
4. Read a fresh checkout-state document, list the remaining worktrees and local
   branches, confirm each remaining worktree's status, and report the SHA shared
   by `main` and the live remote head (`default_branch.sha`). Report each
   remaining non-`main` branch and worktree with the reason it was kept. State
   explicitly whether only the primary worktree and `main` remain. Also state
   that remote branches were not changed.

Deletion is sequential, not transactional. If an operation fails, stop
immediately; do not force worktree removal or continue deleting other targets.
Read a fresh checkout-state document to list worktrees, branches, and status. Report which
removals succeeded, which operation failed and why, what remains, and the
narrowest recovery action. Do not claim rollback or completed cleanup. Before
resuming, repeat preflight for the remaining inventory; unchanged approved
exceptions retain their authorization.

## Separately requested remote follow-up

Remote inspection and deletion are separate from the initial local-cleanup
authority. Do not infer remote deletion from `$repo-git-cleanup`, from deleting a
local branch, or from a request to "clean up" without a named remote target.

If the user asks to inspect remote branches:

1. Query the live remote with `git ls-remote --heads origin`; cached `origin/*`
   refs are not live inventory.
2. Record every live branch name and tip SHA. Establish the live default branch
   when relevant and never propose deleting it, `main`, a tag, or another ref
   outside the user's request.
3. For each requested candidate, obtain its exact live tip locally if needed and
   compare it with the verified live `main`; the checkout-state document gives
   no verdict for an arbitrary remote branch. Accept direct ancestry
   (`git merge-base --is-ancestor <tip> <live main>`), patch equivalence
   (`git cherry -v <live main> <tip>` with only `-` entries), or exact-tree
   equivalence (the tip's tree SHA equals that of a commit reachable from live
   `main`, recording both commit SHAs and the tree SHA), or use the bounded
   unmatched-work investigation above.
4. Report remote candidates separately from completed local cleanup. Inspection
   does not authorize deletion.

Delete a remote branch only after the user explicitly authorizes the exact
branch at the reviewed live tip SHA. Immediately before deletion, query the live
branch and live `main` again; any changed SHA stops deletion and requires renewed
assessment and approval. Use an explicit remote and branch name, never a glob.
After deletion, query the live heads again and report the remaining remote
inventory. If deletion fails, make no alternative remote mutation; report the
error and narrowest resolution. Never force-push, delete remote tags, or change
remote configuration under this skill.
