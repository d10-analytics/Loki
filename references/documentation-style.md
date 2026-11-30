# Documentation style

This page states the house style for documentation that agents write. Every role that writes documentation follows it.
The style is a ratchet. It checks the rules a linter can find and leaves the other rules to judgement.
It does not claim formal ASD-STE100 conformance and it carries no ASD dictionary or approved-word list.
The rules come from `danyuchn/asd-ste100-skill` (MIT). The vendored linter is `scripts/ste_lint.py`.

## Scope

- The style applies only to text a branch writes or changes. It never applies to untouched sentences.
- It applies only to paths that a repository's `AGENTS.md` declares in scope. Loki declares none.
- Each repository keeps its own spelling variety. The style governs structure, not regional spelling.
- Out of scope: marketing, persuasive and whitepaper text, and anything a repository's `AGENTS.md` excludes.
- Out of scope: the pipeline records `spec.md`, `run.md`, `merge_summary.md`, `review_report.md` and `retrospective.md`.
- Message text in source code is not documentation. It is in neither mode.
- Never rewrite literal text: code, commands, paths, identifiers, UI labels, program output, and quoted legal or licence text.

## Modes

- Strict: procedures, install steps and troubleshooting steps.
- STE-flavored: explanations.

## Structural rules

Each rule has a mark. Linter means the linter checks it. Judgement means a person or agent checks it.

| Rule | Mark |
| --- | --- |
| No semicolons | Linter |
| No sentence over 25 words | Linter |
| No synonym rotation | Linter |
| No dangling conjunction | Linter |
| No phrasal verb from the fixed list | Linter |
| No marketing adjective from the fixed list | Linter |
| No nominalization from the fixed list | Linter |
| Active voice | Judgement |
| One instruction per sentence | Judgement |
| No more than 20 words in a procedure sentence | Judgement |
| Noun clusters of three words or fewer | Judgement |
| No dropped words | Judgement |
| A list for three or more steps | Judgement |
| One topic per paragraph, with six sentences or fewer | Judgement |

## Six habits to scan for

1. Synonym rotation. Use one term for one thing, for example `file` and not `file`, `document` and `record` in turn.
2. Stacked hedges, for example `might possibly`.
3. Nominalization, for example `perform an installation` instead of `install`.
4. Marketing adjectives, for example `seamless`.
5. Run-on sentences. Split them.
6. Soft phrasal verbs, for example `carry out`. Use `do` or `run`.

## Meaning rules

- Keep every hedge at its original strength.
- Keep every condition and limit.
- Add no fact, cause or frequency.
- Keep the longer wording when the shorter wording loses precision.

## Role duties

- The writer applies this page to the text it writes or changes. It runs the check after committing and before handoff, because the script reads commits only.
- The writer fixes a regression in a new commit.
- The `task-implementer` applies this page to its own edits. It passes this page's path to any workers it dispatches.
- The `task-reviewer` runs the check. Exit 1 is a finding.
- The `task-reviewer` also compares the old and new text in the changed hunks. It checks every hedge, condition, limit, cause and frequency. A change that the branch's behavior does not require is a finding.
- The `implementation-audit` runs the check once over the whole branch. Exit 1 is a finding. It does no meaning comparison.
- `spec-retro` writes in this style and checks its own `Docs:` commits. Its cold branch review gains no style duty.

## The `--base` for each duty

- A task-level check passes the task's base. This is the feature branch for a task branch, or the task's recorded start commit. The writer on a task and the `task-reviewer` use it.
- A whole-branch check passes `origin/<base>` after the stage's fetch, or the recorded synced-base SHA. The `implementation-audit`, a writer on the integration checkout and `spec-retro` use it.
- No duty passes a local default branch such as `main`. It can lag `origin` by thousands of commits and give a false result.

## Invocation

```
python3 ~/.agent-workflow/scripts/doc_style_check.py --repo <checkout> --base <base> [--head <commit>] <pathspec>...
```

- Take the pathspecs from the repository's declared scope. A pathspec can name a file or folder and can use `:(exclude)`.
- `--head` defaults to `HEAD`.
- List only paths that exist at the base or the head. A pathspec that matches nothing exits 2. A future folder joins the list when a commit creates it.
- Exit 0: no file has more hard violations at the head than at the merge base. This includes a run with no changed Markdown file.
- Exit 1: at least one file has a regression. Fix it in a new commit, unless the regression comes only from moved text (see below).
- Exit 2: an error, such as an unknown ref, no merge base, an unmatched pathspec, Markdown content that is not UTF-8, or a missing `git` command. Exit 2 is not a pass.
- A file name that is not UTF-8 is not an error. The output prints it with backslash escapes, for example `caf\xe9.txt`.

## Moved text

The check follows a file that Git reports as moved, also a file moved in from outside the pathspecs. It compares the file with its old content.
In these cases the moved text counts as new text:

- Text that a branch moves between files, for example when it splits or joins files. The file that receives the text has the higher count.
- A moved file that Git does not pair with its old path. This can occur when the branch edits the file heavily. It can also occur when the branch edits a file that it moves in from outside the pathspecs. Git then pairs the paths only if the branch stays under Git's rename limit for added and deleted files.

A regression that comes only from such moved, unchanged text is not a finding. The `task-reviewer` and the `implementation-audit` compare the moved text with its old place and record the reason. The writer does not rewrite unchanged moved text. Text that the branch changes follows the normal rules.
