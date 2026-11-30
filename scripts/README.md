# Workflow scripts

Usage notes for `validate_workflow.py` modes that are not part of every stage
run. Stage authorities name the routine package, task, wave, context, snapshot,
and manifest modes where they use them.

## Nyx prerequisite

The spec-reading modes of `validate_workflow.py` and the overlap report import
the specification parser from Nyx. They need a Nyx checkout. The validator
finds it in this order: the directory in `NYX_CHECKOUT`, then the sibling `Nyx`
of the Loki clone. A set `NYX_CHECKOUT` that is not a Nyx checkout is an error.
The validator does not fall back to the sibling. When no checkout is found, the
mode prints one `ERROR:` line that names both places and exits 1. The
installation checks (`--user-install`, `--workspace`, `--write-adapters`) need no
Nyx checkout.

## File-boundary overlap report

The validator prints a read-only report of packages whose `## File boundaries`
tables write the same file. It is for the planner and the owner who sequence
packages; it is advisory. Run it with:

```bash
python3 ~/.agent-workflow/scripts/validate_workflow.py \
  --overlap-report \
  --spec-root "$SPEC_ROOT"
```

The report scans the `Under_Development`, `Queue`, `In_Progress`,
`Needs_Fixes` and `Awaiting_Retrospective` stages and groups packages by
product folder (the first directory under the specification root), never by the
`Target repo:` text. No repository identity is resolved; each pair line prints
both packages' `Target repo:` values so a reader can see a product folder that
spans two repositories. A pair of packages with an absolute path in common
across product folders is listed in a `cross-folder` group.

A package's written set is every backticked path in the File cell of a table
row whose Access text, lowercased, contains `write only` (a conditional write),
or starts with `write` or `create` (a write). A row that starts with `read` and
has no `write` is read-only and ignored. Any other row, or a row without
exactly three cells, is `unclassified` and listed.

Paths are compared as literal strings. A relative path matches only within its
product folder; an absolute path matches across every product folder. A token
ending in `/` is a directory claim: it matches the same token and every written
path in the same key space that starts with it, and the shared-path list shows
the matched path. A token with a wildcard, angle bracket or brace, a token with
leading or trailing whitespace, or a relative token containing whitespace, is
`non-literal`, listed and never matched. An absolute token (starting with `/`)
may contain interior spaces, as specification-root paths do, and is compared as
written.

Three known gaps are printed in the output header as `gap:` lines: a file
written as an absolute path in one package and a relative path in another is not
matched; a relative path naming another product folder's file is not matched;
and packages targeting different repositories in one product folder can falsely
pair on the same relative path.

The output has, per product folder, a `summary:` of overlapping, `direct`,
`chain`, `cycle` and `undeclared` pairs and `conditional-only` pairs, then each
pair with its shared paths, then a `shared files:` list with the packages that
write each file. A final `total:` line, a `== not inspected ==` list, an
`== unclassified rows ==` list, a `== non-literal ==` list and a
`== unresolved prerequisites ==` list follow.

Each pair's order status is one of:

- `direct`: one package declares the other as a `Completion Prerequisite:` target.
- `chain`: the declared prerequisites reach the other package through
  intermediate packages (the shortest chain is printed).
- `cycle`: each package reaches the other.
- `undeclared`: no declared prerequisite orders the pair.

The pair label `conditional-only` marks a pair in which every shared path is a
conditional write in at least one package of the pair. A
`Completion Prerequisite:` row orders a pair when its target UUID resolves to
exactly one package, whether or not the row carries a `Provisional ordering:`
marker, across all stages and product folders. Guesses count too, so remove them
first, as step 2 of the `provisional-ordering` skill does, to see the reviewed
order only. The report reads its rows from Nyx's scan, so any other
prerequisite row that the scan parses orders a pair in the same way. A row that
does not resolve is listed as unresolved with a reason:
`malformed`, `unknown` (with `coverage incomplete` appended only when identity
coverage is incomplete), `duplicate` or `invalid identity`. A package the report
could not read is listed as not inspected with the reason
`unreadable` (printed as `anchor unreadable or not a regular file`),
`not UTF-8` (printed as `anchor is not UTF-8`), `no File boundaries section`
(followed by `(missing ## File boundaries heading)`) or `no File boundaries
table` (followed by `(exact header missing)`).

The command exits 0 whatever it finds in packages. An unusable specification
root, or `--overlap-report` combined with another mode (`--package`,
`--artifact`, `--waves` or a generated-output mode), is a usage error: a message on stderr and exit 1. The mode skips
installation validation.

The report is advisory. It gates nothing, chooses no order, edits nothing and
does not replace the contract logic a `Completion Prerequisite:` row
expresses; an `undeclared` pair is a fact to weigh, and the portfolio READMEs
point here instead of keeping hand-written lists of shared files.

## Provisional ordering helper

`provisional_ordering.py` guesses a build order for draft packages that write the
same files and records it as `Completion Prerequisite:` lines with a
`Provisional ordering:` marker, as the `provisional-ordering` skill describes. It
reads the overlap report above and each package's header and File boundaries
table, never product code. Default is a dry run; `--apply` removes prior guesses
in scope and writes the new ones.

```bash
python3 ~/.agent-workflow/scripts/provisional_ordering.py \
  --spec-root "$SPEC_ROOT" \
  --scope "<product>/Under_Development" [--apply]
```

The helper finds Nyx once at start. It uses `--nyx-checkout` if you give it.
Otherwise it uses the Nyx prerequisite lookup above (`NYX_CHECKOUT`, then the
sibling `Nyx`). When it finds no Nyx checkout, it prints the lookup message and
exits 2. It uses that one checkout to resolve anchors, to verify, and to run the
overlap report. Nyx's catalog decides whether each provisional edge resolves.
`--verify` re-checks existing provisional edges and every one must resolve.
