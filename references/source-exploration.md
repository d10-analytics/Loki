# Relevant source exploration

For critique, pipeline, architecture-reset, and retrospective work, read
**Core method** once per role context;
reuse it if already supplied. During retrospective cold review, the supplied
contract is the branch-review playbook and raw branch evidence, never the
withheld specification, audit, materials, or prior conclusions. Read **Host tools**
when choosing tools and `references/minotaur-navigation.md` only when
considering that aid. This reference
does not replace required contract reading, review independence, or verification.

## Core method

1. Start with the behavior or factual question, the target worktree and baseline,
   working changes, applicable instructions, and supplied contract. Reuse valid
   instruction snapshots; resolve missing or changed instructions, including
   nested instructions governing newly discovered paths.
2. Locate likely owners with scoped filename and symbol searches. Use headings
   or outlines to select relevant sections, then read the enclosing implementation.
   Include decorators, initialization, state, branches, cleanup, and helpers needed
   to understand the behavior. Read a complete file when its interactions require
   it. Signatures, excerpts, summaries, and diffs locate evidence; they do not
   establish behavior by themselves.
3. Follow concrete dependencies and callers in both directions. Check relevant
   sibling APIs, callbacks/event bindings, registries and plugin entry points,
   fallbacks, fixtures/test doubles, configuration/defaults, generated artifacts
   and generators, and cross-repository contracts. Search registration keys and
   string-based references when symbol searches cannot expose the connection.
   These are relevance questions, not a mandate to read every instance in a repo.
4. For review, start with the complete changed-path inventory and required diff
   range, then inspect necessary unchanged implementation and tests. Independently
   verify each claimed behavior and its failing-capable assertion, including the
   natural trigger for automatic behavior. Author-supplied locations are leads,
   not inherited verdicts. Preserve every criterion, anti-requirement, full-branch
   review, and prescribed test obligation.
5. Keep compact evidence pointers in the role's existing authorized spec, ledger,
   or report: question, source location, relevant baseline/content identity,
   conclusion, and unresolved leads. Do not create a second context dossier.
   Reuse unchanged source already inspected within the role; re-read after relevant
   edits, drift, lost context, contradictions, or a new question. Fresh reviewers
   still inspect enough source independently to substantiate their conclusions.
6. Expand when ownership is unknown, searches fail or truncate, identity is
   ambiguous, dynamic behavior appears, tests contradict the hypothesis, or a
   contract crosses the search boundary. Broader discovery is appropriate when
   narrower searches cannot locate the owner. Stop expanding when behavior,
   relevant relationships, and proof obligations are substantiated with no material
   lead unexplained. Record unresolved coverage instead of claiming absence.
   There is no file-count cap or fixed source-window ceiling. Expanded reading
   never authorizes expanded edits.

Return filenames for discovery and relevant numbered sections for evidence.
Inspect truncation notices; narrow the query or retrieve relevant omitted output
before claiming completeness. Preserve full logs locally where appropriate and
show relevant failures and summaries. Local scans and hash checks may read many
files without exposing those files to the model; disk reads are not model tokens.

## Host tools

- dsh: prefer exposed `glob` and `grep` for discovery and `read` with `offset` and
  `limit` for relevant sections. Check the current schema and capped/spilled output.
  Native search uses packaged ripgrep and can include hidden/ignored paths that
  ordinary shell `rg` omits; verify scope before interpreting absence. Use the
  available bash tool for Minotaur or searches requiring shell features.

Installed tools may not be exposed by every preset. Use existing available
capabilities; do not install software or alter settings to follow this method.
Respect host instruction loading and reuse; shell reads do not necessarily trigger
the same nested-instruction loading as native file tools. Preserve the workflow's
native delegation, completion notifications, and 15-minute progress-check policy.
