# Checkout state

Read this reference when an authority or skill says to read checkout state.
It defines how to obtain Nyx's read-only checkout document, how to validate
it, and how to find and judge a checkout in it. Each caller keeps its own
rules for what the state must be.

## Obtain the document

Run `nyx checkouts --json` on the workspace host, from any directory and
without `--no-network`, each time the state is needed, including again after
an approval wait, after creating a worktree, or after refreshing a branch.
Never reuse a document from an earlier step or another session, and never read
the Nyx board or daemon instead. Nyx runs git read-only and never fetches; it
learns each remote's live head with `ls-remote`. If sandbox network
restrictions make a remote check fail, rerun the command once through the
host's permitted escalation mechanism.

The document is large (about 420 KB for the whole workspace). Write it to a
new file (`nyx checkouts --json > <new file>`), check the command's exit
status, and extract only the fields this reference names with `python3 -I`
or `jq`; never load the whole document into context.

The command reads the whole workspace under a 60-second deadline and a
10-second limit per git call. When time runs out it still prints a document,
marking what did not finish: an item `status` `timed_out`, a remote check
`failed` (or `recorded`), a comparison `relation` `unknown`, or a verdict
`unknown` with reason `deadline`. When a fact the caller needs is marked that
way, rerun the command once; finished verdicts are cached, so a rerun
completes more. If it is still unfinished, apply the caller's rule: intake and
conflict repair stop for that fact; cleanup treats a `deadline` verdict as
unresolved for that candidate and a `timed_out` clone, or a remote check that
is not `live`, as a stop for that repository.

Stop, report the reason in one line, and change nothing when:

- `nyx` is not on `PATH`, exits non-zero, or prints anything but one JSON
  document: "Nyx checkout state is unavailable: <reason>. Install or repair
  Nyx on this host, then rerun.";
- the output is the line `no checkout folders are configured`, or `folders` is
  empty: "No Nyx checkout folders are configured for this workspace; add the
  folder that contains <path>.";
- `schema_version` is below 7, or a document-level, group-level or
  target-clone field the caller reads is missing, null outside **Empty
  values**, or has a value not listed under **Values**: "Installed Nyx does
  not provide <field>; reinstall Nyx from `main`." A candidate's own `verdict`
  with such a value is unresolved for that candidate, never proof, and the
  caller reports the field;
- `git.status` is not `available`: "Nyx reports git <status>.";
- the target is not found (**Locate a checkout**).

Do not fall back to inspecting checkouts by hand. Ignore fields this
reference does not name.

## Locate a checkout

Resolve the target path with `realpath`. The target worktree is the entry of
`repositories[].clones[].worktrees[]` whose `path` equals it; its clone and
repository group are the entries that contain it. When none matches, stop
with "<path> is outside Nyx's checkout folders; add <parent folder>." if no
`folders` entry with `status` `ok` is the path or its parent, and otherwise
with "Nyx found no readable checkout at <path>." A clone whose `status` is not
`ok` stops with "Nyx cannot read <path>: <status>."

The clones of one remote are the `clones` of one repository group; a group
whose `remote` is null has no `origin` remote.

A package's entry is the `packages[]` item whose `package_path` is the
package folder relative to the specification root. No such item stops with
"Nyx has no entry for <package>; check the package scan." (`package_scan.status`
`unavailable` leaves `packages` empty). An entry whose `target.status` is
`outside_folders` stops with the outside-folders message above; any other
status except `clone` or `worktree` stops with "Nyx cannot resolve the target
of <package>: <status>." `target.clone` is the target clone's `path`.

## Facts

| Fact | Fields |
| --- | --- |
| Main or linked worktree | worktree `main` (true for the clone's own working tree) |
| Checked-out branch and commit | worktree `head.branch` (null when detached), `head.sha` |
| Clean | worktree `status` is `ok`; its `changes` counts `staged`, `unstaged`, `untracked` and `conflicted` are all 0; `operations` is empty; `index_lock` is false (a `locked` worktree can be clean; whether it may be removed is the caller's own rule) |
| Registered worktree paths | every worktree `path`, in any `status` |
| Remote default branch | group `default_branch.name` |
| Live remote head | group `default_branch.sha`, live only when group `remote.check.status` is `live` |
| Local default branch versus live head | clone `local_default.sha`; `local_default.vs_remote` (null when no remote answer exists) `basis`, `relation`, `ahead`, `behind` |
| Local branches | clone `branches[]` `name`, `sha`, `checked_out_in` |
| Merge proof | branch or detached worktree `verdict` `state`, `rung`, `reason`; clone `verdict_base` `sha`, `basis` |
| GitHub remotes | group `remote.key` whose host is `github.com` |
| Package target and branch | package `target.status`, `target.clone`; `branch.status`, `branch.name` |
| Package baseline | package `baseline.status`, `baseline.sha`; `baseline.drift` `basis`, `relation`, `ahead` (baseline commits the target clone's verdict base lacks), `behind` (base commits after the baseline), `objects_from` (the sibling that supplied a baseline commit the target clone lacks; null when the clone holds it, and also when the baseline is the verdict base); target clone `verdict_base.objects_from` (the sibling lending the verdict base, null when the clone holds it). Drift is against the verdict base, not the local default branch; relation `equal` means the baseline is the verdict base, `differs` that no clone holds it |
| Package branch on the remote | repository `package_branches[]` item whose `name` is the branch: `remote.state` |

Clean matches an empty `git status --porcelain` with no merge, rebase,
cherry-pick, revert, bisect or `am` in progress and no `index.lock`; ignored
files count in neither. A value whose basis or status is `cached` or
`recorded` is not live. Nyx's `removable`, `removable_count` and
`contained_in` are its own repository-neutral judgements, never a caller's
rule.

## Values

- `git.status`: `available`, `missing`, `too_old`.
- folder `status`: `ok`, `missing`, `unreadable`, `not_directory`.
- clone `status`: `ok`, `unsafe_ownership`, `failed`, `timed_out`,
  `too_many_branches`. Worktree `status`: `ok`, `failed`, `unsafe_ownership`,
  `timed_out`.
- `remote.check.status`: `live`, `failed`, `off`, `recorded`.
- `basis`: `live`, `cached`, `recorded`.
- `relation`: `equal`, `ahead`, `behind`, `diverged`, `differs`, `absent`,
  `unknown`.
- `operations` items: `am`, `bisect`, `cherry_pick`, `merge`, `rebase`,
  `revert`.
- verdict `state`: `merged`, `not_merged`, `unknown`; `rung`: `ancestor`,
  `pull_request`, `patch_equivalent`, `squash_equivalent`, `tree_equal` with
  `merged`, `none` with `not_merged`, null with `unknown`; `reason`: null with
  `merged` and `not_merged`; `no_base`, `incomplete_clone`, `git_too_old`,
  `history_limit`, `deadline`, `failed` with `unknown`.
- `package_scan.status`: `complete`, `incomplete`, `unavailable`.
- package `target.status`: `clone`, `worktree`, `missing`, `not_git`,
  `outside_folders`, `invalid`, `absent`, `unchecked`; `branch.status`:
  `declared`, `default_branch`, `not_applicable`, `invalid`, `absent`;
  `baseline.status`: `declared`, `absent`, `invalid`.
- `package_branches[].remote.state`: `present`, `absent`, `unknown`.

## Empty values

A field below may be null only in the case named; null anywhere else is a
missing field. "Ineligible" and "unresolved" apply to one candidate; "stop"
stops the caller for that repository.

| Field | Null when | Caller treatment |
| --- | --- | --- |
| worktree `head`, `changes`, `operations`, `index_lock`, `verdict` | worktree `status` is not `ok` (every `prunable` worktree is `failed`) | not clean; cleanup: that worktree and the branch whose `checked_out_in` lists its path are ineligible; intake and conflict repair: stop when it is the checkout they need |
| worktree `head.branch` | detached HEAD | detached; cleanup classifies it under step 4 |
| worktree `verdict` | attached to a branch (the branch carries the verdict) | read the branch's verdict |
| branch `verdict` | the branch is the default branch | not a cleanup candidate |
| clone `worktrees`, `branches`, `local_default`, `verdict_base` | clone `status` is not `ok` | stop ("Nyx cannot read <path>: <status>.") |
| clone `verdict_base` | no base could be chosen (all verdicts are then `unknown`/`no_base`) | cleanup: stop that repository |
| group `remote` | the clones have no `origin` | intake, cleanup: stop; conflict repair: not a GitHub group |
| group `default_branch.sha`; clone `local_default.vs_remote` | the remote check is neither `live` nor `recorded` | not live: the caller's live-head rule applies |
| package `baseline.drift` | baseline not `declared`, the package is finished, or `target.status` is not `clone` or `worktree` (a commit in no clone gives relation `differs`, not null) | intake: stop |
| clone `verdict_base.objects_from`; drift `objects_from` | the clone holds the commit itself (drift `objects_from` is also null when the baseline is the verdict base) | a fact, not a missing field; intake: a non-null value triggers its one fetch |
| package `target.clone` | `target.status` is not `clone` or `worktree` | stop (**Locate a checkout**) |
