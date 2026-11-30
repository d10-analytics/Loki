# Loki

The shared, machine-independent part of the spec pipeline: skills, role
contracts, stage references, validator scripts and their tests, and the Claude
role adapters. Every machine clones this repository once and reaches it through
one link, `~/.agent-workflow`, and all shared text names it by that path, so
nothing here is edited per machine. Edit files in the clone (or through the
links), commit, and push; other machines pick changes up with `git pull`.

```
Loki/
  WORKFLOW.md          shared orchestrator contract (read once per session)
  skills/<name>/       the 11 skills
  roles/               canonical role contracts (source for the adapters)
  references/          stage authorities, their event companions, shared policy
  references/hosts/    per-host dispatch and waiting (claude-code, dsh)
  scripts/  tests/     validate_workflow.py, locations.py, nyx_link.py, review_entry.py, doc_style_check.py, provisional_ordering.py, ste_lint.py
  agents/claude/*.md   Claude role adapters (generated body; hand-edited frontmatter)
```

Not shared (stays local on the workspace machine): `<workspace>/.agent-workflow/tmp/`
(pipeline scratch) and `<workspace>/.agent-workflow/evaluations/`; neither
exists under `~/.agent-workflow`.

`AGENTS.md` and `DEEPSEEK.md` are machine-local working agreements and are not
part of this repository. Role agents and skills expect `AGENTS.md` to exist in the
workspace or repository root; copy yours there on a new machine.

## Terms

- `~` is `$HOME` on Linux and `%USERPROFILE%` on Windows.
- `<workspace>`: the directory holding the tooling checkouts. On a multi-repo
  machine it is the workspace root; on a single-repo machine it is the
  repository root (for example `~/Desktop/<repo>`).
- `<spec-root>`: the folder holding the repository folders. It has no default,
  and it must already exist. Set `SPEC_ROOT` in the shell profile or for the
  current session. Linux:

  ```bash
  export SPEC_ROOT="$HOME/specs"
  ```

  Windows PowerShell:

  ```powershell
  $env:SPEC_ROOT = "$env:USERPROFILE\specs"
  ```

  `validate_workflow.py` and `provisional_ordering.py` also take
  `--spec-root <folder>`, which wins over the variable. `review_entry.py` reads
  the variable. Installation checks and `--write-adapters` read neither, so a
  clone validates before the root exists.
- Keep the clone outside a synced folder: a sync that lands mid-write can
  corrupt the `.git` directory.
- Do not create links inside this repository.

Choose exactly one layout per machine. Installing both loads every skill twice,
and the validator reports it.

## Step 1 (every machine): the clone and the entry link

Linux:

```bash
git clone git@github.com:d10-analytics/Loki.git ~/Loki
ln -s ~/Loki ~/.agent-workflow
```

Windows (PowerShell; a junction needs no admin rights, a symlink needs
Developer Mode or an elevated prompt):

```powershell
git clone git@github.com:d10-analytics/Loki.git "$env:USERPROFILE\Loki"
New-Item -ItemType Junction -Path "$env:USERPROFILE\.agent-workflow" -Target "$env:USERPROFILE\Loki"
```

## Step 2A: user-level layout (single repo, no workspace)

Recommended for a machine with one repository. Any repository on the machine
then has the full pipeline, with no per-repository setup.

Linux:

```bash
SK="$(ls ~/.agent-workflow/skills)"
mkdir -p ~/.claude/skills ~/.agents
for s in $SK; do ln -s ~/.agent-workflow/skills/$s ~/.claude/skills/$s; done
ln -s ~/.agent-workflow/skills        ~/.agents/skills     # OpenCode, dsh
ln -s ~/.agent-workflow/agents/claude ~/.claude/agents     # Claude role adapters
```

If `~/.claude/agents`, `~/.claude/skills/<name>`, or `~/.agents/skills` already
exist with your own content, merge instead of linking the whole directory: link
the individual role files and skills.

Windows (PowerShell; junctions for directories):

```powershell
$H = $env:USERPROFILE
New-Item -ItemType Directory -Force "$H\.claude\skills","$H\.agents" | Out-Null
Get-ChildItem "$H\.agent-workflow\skills" -Directory | ForEach-Object {
  New-Item -ItemType Junction -Path "$H\.claude\skills\$($_.Name)" -Target $_.FullName }
New-Item -ItemType Junction -Path "$H\.agents\skills"  -Target "$H\.agent-workflow\skills"
New-Item -ItemType Junction -Path "$H\.claude\agents"  -Target "$H\.agent-workflow\agents\claude"
```

Verify: `python3 ~/.agent-workflow/scripts/validate_workflow.py --user-install`
must print `workflow validation passed`. On Windows use `python` and
`%USERPROFILE%\.agent-workflow\scripts\validate_workflow.py`.

In this layout `<workspace>` is the repository root the run starts in, and role
runs can start in any directory: `claude -p --agent <role-name> ...` resolves
the adapters from `~/.claude/agents`.

## Step 2B: workspace layout (multi-repo workspace, main machine)

`<workspace>/.agent-workflow/` is a real directory that links each shared item
and keeps the local-only `tmp/` and `evaluations/`:

```bash
WS=/path/to/workspace
mkdir -p "$WS/.agent-workflow" "$WS/.claude/skills" "$WS/.agents/skills" "$WS/.opencode/skills"
for x in WORKFLOW.md references roles scripts tests skills; do
  ln -s ~/.agent-workflow/$x "$WS/.agent-workflow/$x"; done
for s in $(ls ~/.agent-workflow/skills); do
  ln -s ../../.agent-workflow/skills/$s "$WS/.claude/skills/$s"
  ln -s ../../.agent-workflow/skills/$s "$WS/.agents/skills/$s"
  ln -s ../../.agent-workflow/skills/$s "$WS/.opencode/skills/$s"
done
ln -s ~/.agent-workflow/agents/claude "$WS/.claude/agents"
mkdir -p ~/.agents
ln -s "$WS/.agents/skills" ~/.agents/skills
```

Verify: `python3 "$WS/.agent-workflow/scripts/validate_workflow.py" --workspace "$WS"`
and `python3 -m pytest "$WS/.agent-workflow/tests" -q -p no:cacheprovider`.
Python caches are ignored by `.gitignore`.

## Claude permissions (optional)

Add an allow rule so agents can edit the shared files without prompts, in the
repository's or user's `settings.local.json`, naming this machine's clone:

```json
"Edit(<clone>/**)"
```

Keep your deny rules (force-push, hard reset). Product-specific hooks, such as
the generated-file guard for a single repository, belong in that repository's
own settings, not here.

## What a new machine still needs

Loki holds the workflow text, the scripts, the tests and the role adapters.
Everything else is yours to supply. Each item below is marked required or
optional, with the procedures that need it.

Required:

- Python 3, `git`, `gh` (authenticated), and the Claude Code CLI.
- `SPEC_ROOT`, the folder holding the repository folders (see Terms). The
  package modes, the overlap report, `review_entry.py` and
  `provisional_ordering.py` stop with one `ERROR:` line until it is set. The
  only exception is `review_entry.py` with `--review-dir`, which names the
  review folder itself.
- A workspace `AGENTS.md`, in the workspace or repository root. Installation
  validation (the `--workspace` and `--user-install` checks) and
  `--write-adapters` read the model tables from it. Shared text also cites
  five of its sections: **Model tiering**, **Fallbacks**, **Finding intake**,
  **Evidence and tests**, and **Confidentiality**. Three more appear where
  their procedures run: **Editing and git**, **Decision-ready pauses**, and
  **Minotaur use and conversational feedback** with the optional navigation.
  The `ci-review` skill also cites **Working files** when it moves a finished
  report. Model IDs belong only in these tables, so copy your own instead of writing
  new ones. The validator's `parse_model_tables` reads these blocks, and each
  mode needs a different set:

  | Block | Needed by |
  | --- | --- |
  | `<!-- model-table:tiers -->` | `--write-adapters`, installation validation |
  | `<!-- model-table:roles -->` | `--write-adapters`, installation validation |
  | `<!-- model-table:dispatch -->` | installation validation |
  | `<!-- model-table:efforts -->` | installation validation |
  | `<!-- model-table:defaults -->` | nothing, and a missing block is not an error |
- A Nyx checkout, at `NYX_CHECKOUT` or beside the Loki clone as
  `<loki-parent>/Nyx`. Package validation, the overlap report and
  `provisional_ordering.py` import the spec-format code from it. Installation
  checks need none. A Loki worktree has no sibling Nyx, so set `NYX_CHECKOUT`
  there. Nyx also owns `template_spec.md`.

Optional:

- `minotaur` at `~/.local/bin/minotaur`, for the navigation steps.
- `nyx`, installed from Nyx `main` (a build with the Checkouts view's
  checkout-folders editor), with the folder that holds the product clones
  added as a checkout folder in that editor, the only supported way to set it.
  Pipeline intake and resume, `merge-conflict-repair` (including a
  retrospective's base synchronization) and `repo-git-cleanup` read checkout
  state from `nyx checkouts --json` (`references/checkout-state.md`) and stop,
  with no manual fallback, when `nyx` is missing, older than the reference
  requires, or has no checkout folders configured. A machine without `nyx` can
  run the rest of the workflow, but not those procedures.
- Self-hosted runners and a machine CI policy, only on a machine that runs
  verification lanes on its own hardware. Name the private policy file in a
  **CI infrastructure** section of the workspace `AGENTS.md`
  (`references/verification.md` **Execution tiers**). Without that section,
  CI runs on GitHub-hosted runners only.

On Windows, run bash-style commands from WSL or Git Bash: the workflow text
uses POSIX shell examples.

## Nyx contracts

Loki reads the specification format from the Nyx checkout when a command needs
it and keeps no copy. That use rests on six contracts. A break in one of them
changes what Loki does. Each row names the file that defines the contract and
what catches a break.

| Contract | Defined in | Caught by |
| --- | --- | --- |
| (1) The Nyx names Loki imports: 20 in-process names and `build_catalog` | `nyx/spec_header.py`, `nyx/spec_body.py`, `nyx/spec_validation.py` and `nyx/catalog.py` in the Nyx checkout | The Loki suite, which imports all 20 in-process names (`tests/test_validate_workflow.py::MergeSummaryTests::test_done_package_validates_merge_summary` and `tests/test_validate_workflow.py::ClosureLedgerTests::test_closer_generation_rejects_false_approval_but_early_context_still_loads` fail first when a name disappears) |
| (2) The checkout locator: `NYX_CHECKOUT`, then the sibling `Nyx` of the Loki clone | `scripts/nyx_link.py` | `tests/test_nyx_link.py`, including the missing-checkout case (`test_missing_sibling_raises_naming_both_places_and_cloning`) |
| (3) The specification format and its template | `docs/template_spec.md` in the Nyx checkout, and the parsing code in `nyx/spec_header.py`, `nyx/spec_body.py` and `nyx/spec_validation.py` | The synthetic packages in `tests/test_validate_workflow.py`. A template-only change is not caught by Loki's suite. |
| (4) The catalog document that `provisional_ordering.py` consumes | `nyx/catalog.py` in the Nyx checkout | The Loki suite, which runs `build_catalog` in a `provisional_ordering.py` subprocess (`tests/test_provisional_ordering.py::HelperTests::test_apply_prints_the_verified_line_from_the_located_checkout`) |
| (5) The `non_package_folders` names that Loki supplies to Nyx | `scripts/validate_workflow.py` (`NON_PACKAGE_FOLDERS`) and the Nyx functions that accept it | The assertion in `tests/test_validate_workflow.py::NyxLinkedValidatorTests::test_wrapper_supplies_the_private_folder_names_to_nyx` |
| (6) The `nyx checkouts --json` document | `references/checkout-state.md` | Not caught by Loki's suite. An agent finds the break when it follows `references/checkout-state.md`. |

No test skips when the Nyx checkout is missing, so a Nyx rename fails Loki CI on
its next push.

## Role adapters

Canonical roles live in `roles/`. Each role file starts with an
`adapter-includes` block naming the shared files and sections the role needs
(`path`, `path#Section`, or `path -#Section`). `validate_workflow.py
--write-adapters` compiles the role and those includes into the body of
`agents/claude/<role>.md`, so a role agent starts with its whole contract in
its system prompt and reads no workflow files. The `model:` and `effort:` lines come from the model tables in the
workspace `AGENTS.md` (**Model tiering**), the only place model IDs are
written; the generator rewrites them and validation fails on any difference or
on a model ID in any other shared file. It also checks this machine's
`~/.claude/settings.json` model and `~/.dsh/settings.yaml` default model against
the table's defaults rows (a missing settings file is skipped). Tool allowlists and other settings stay
hand-edited in each adapter's frontmatter; the generator preserves them. After editing a role or any file a role includes,
regenerate and validate:

```bash
python3 ~/.agent-workflow/scripts/validate_workflow.py --workspace "$WS" --write-adapters
python3 ~/.agent-workflow/scripts/validate_workflow.py --workspace "$WS"
```

(On a user-level machine pass `--user-install` instead of `--workspace`.)
Validation fails on a stale adapter, a missing include, a role contract that
points into `WORKFLOW.md` or a stage authority outside its include block, a
compiled adapter over 60,000 bytes, or a `WORKFLOW.md` over 16,000 bytes. Keep
orchestrator-only and event-only material out of role includes; a role names
such a file as a read-on-event pointer instead.

Claude adapters carry the model pins and tool allowlists that `dsh` uses
through `claude -p --agent <role>`. The T2 `task-implementer` is the exception.
Under `dsh` it runs on the T2 `dsh` route as a `dsh` subagent. That subagent
carries the canonical role contract, not a Claude adapter
(`references/hosts/dsh.md`). Canonical skills live in
`.agent-workflow/skills/` and are symlinked directly into `.claude/skills/`,
`.agents/skills/`, and `.opencode/skills/`. `dsh` discovers skills through
the workspace `.agents/skills/` directory and the user `~/.agents/skills` link
to it; OpenCode discovers them through its own
`.opencode/skills/` link and also reads `.claude/skills/` and
`.agents/skills/`. No host holds a skill without a canonical source, and on a
workspace machine `~/.claude/skills/` holds no workspace
skill. `--workspace` validation enforces the workspace layout and
`--user-install` the user-level layout.

## Maintenance

- Add a skill: create `skills/<name>/` here, link it per machine (Step 2).
- A bad edit here affects every machine once pulled, so run the validator and
  tests after changing scripts, roles or references, and regenerate adapters
  after changing a role or anything a role includes, before committing.

## Licence and contributing

Loki uses the MIT licence. The full text is in `LICENSE`.

The statement below gives the contribution and security policy for this
repository:

```text
Loki is published as a reference for the specification-package workflow.
It is maintained for D10 Analytics' own use. Issues are welcome; pull
requests are not accepted at this time. To report a security problem, use
GitHub's private vulnerability reporting on this repository and do not open
a public issue.
```
