# Optional Minotaur navigation

Companion to `references/source-exploration.md`; read only when considering
Minotaur.

Use an available Minotaur when a suitable graph can disambiguate names/imports or
trace multiple caller steps more economically than text searches. Skip it for a
known small owner, unsupported code, or setup that outweighs the likely benefit.
Never require a whole-repository graph for every task.

## Feedback from ordinary use

When ordinary use produces useful feedback, present it conversationally. Useful
observations include missing or misleading answers, awkward workflows, setup cost,
repeated source fallback, and results that materially helped. Use the question,
observed outcome, consequence, and smallest useful recommendation.

Before attributing a problem to a missing feature, make bounded checks of the
invocation, supported selection, freshness, and documented coverage when relevant.
Do not turn this into a new investigation or benchmark; say when the cause remains
uncertain. Reading help alone is not substantive Minotaur analysis. Distinguish
attempted use that failed from useful query results, and source verification from
claims about execution. Do not infer speed or token savings from shorter output.

Relay observations to the parent for the next milestone update; evidence problems
affecting the current task need immediate disclosure. Keep incidental feedback and
usage summaries out of retained files unless the user requests persistence.
Existing task-evidence obligations and transient scratch rules still apply.

## Establishing usable evidence

Before use, establish tool revision, exact worktree, import root, selected targets,
exclusions, and analysis diagnostics. A narrow target selection can omit consumers
even with a correct import root. Use the compact recipe below for supported
operations; consult only the relevant subcommand help when syntax fails, the
installed tool changes, or the task needs a capability absent from the recipe.
`definitions` and `callers` provide source sites; inspect their enclosing source
and tests. Resolve impact symbols to definitions when a source site is needed.
`impact --depth N` follows calls/imports and reports boundary nodes beyond the
limit; follow relevant boundary nodes or expand depth when behavior requires it.
The depth setting is not an impact boundary. `context` supplies bounded current
source, not necessarily a whole function; expand the source read as needed.

An empty query is never proof of no callers or impact. Impact traversal excludes
callback-only references. Unknown/ambiguous symbols, unresolved relationships,
unsupported analysis, parse failures, missing hashes, selection gaps, and stale
source require additional source/text exploration. Python analysis has documented
limits; JavaScript coverage is bounded, and TypeScript/TSX coverage must not be
assumed. Check applicable language contracts. Freshness covers the recorded
supported selection, not all runtime behavior or cross-repository consumers.

## Compact CLI recipe

Verified against the local CLI on 2026-09-09. Use through either host's shell;
no MCP server or additional installation is required. Choose an import root and
relevant targets first; the example paths and symbol below are placeholders.
Execute setup once, then only the queries the question needs. Shell variables do
not persist across separate tool sessions: reuse the returned absolute paths.

```bash
nav_root=/absolute/path/to/assigned/worktree
nav_cli=~/.local/bin/minotaur
nav_scratch=$(mktemp -d /tmp/minotaur-nav.XXXXXXXX)
nav_graph="$nav_scratch/graph.json"
# Relative targets resolve from the selected import root.
(cd "$nav_root" && "$nav_cli" analyze --root "$nav_root" \
  --output "$nav_graph" path/to/owner.py path/to/consumer.py) \
  > "$nav_scratch/analysis.log" 2>&1 || { cat "$nav_scratch/analysis.log"; exit 1; }
# Inspect diagnostics in analysis.log before relying on the graph.
"$nav_cli" query definitions bare_name --graph "$nav_graph" --root "$nav_root" --json
"$nav_cli" query callers package.module.symbol --graph "$nav_graph" --root "$nav_root" --json
"$nav_cli" query impact package.module.symbol --depth 3 --graph "$nav_graph" --root "$nav_root" --json
```

The local launcher resolves to the maintained Minotaur virtual environment. If
unavailable or broken, use ordinary targeted searches and report the failure;
do not install dependencies or repair launchers as an implicit navigation step.
For another machine, select its existing working launcher once. Record resolved
launcher/revision and selection in existing evidence only when needed; package
version alone may not identify editable source. Avoid repeating discovery per query.

Read returned sites in enclosing source and follow relevant tests and dynamic
bindings. Depth 3 is an example, not a completeness rule. Retain query warnings;
use local JSON projection for needed metadata rather than `cat` or `rg` on the
graph, which may be one long line. For large answers, save JSON in scratch and
select relevant records while preserving coverage/freshness diagnostics. Reuse a
scratch graph only for the same root and selection with freshness checked; follow
the concurrency rules below for refresh and cleanup.

## Scratch artifacts and concurrency

For roles in the critique, pipeline, architecture-reset, and retrospective workflows, this grants only transient navigation
scratch files
outside product repositories and spec packages, removed after use. It is an
explicit exception to role artifact restrictions, not permission to retain
generated views or alter products. Architecture Part 1 may use only transient
navigation
files and its existing focused-probe scratch; it still creates no retained
artifact by default. The retrospective cold reviewer may use isolated scratch
but must not edit the branch or open withheld specifications/audits.
Stronger read-only restrictions still apply;
use text/source inspection if scratch writes are forbidden.

- Use a unique scratch directory per worktree/run with explicit output, graph,
  and source-root arguments. Copy an existing graph there before querying it;
  keep any sidecar there too. Otherwise analyze only justified targets there.
  Never modify repository graphs, settings, or ignore rules for navigation.
- Queries can refresh graphs. Even `--no-refresh` can write an initial validation
  sidecar; it is not a filesystem read-only switch. Refresh only scratch graphs
  when current facts are required. Reanalyze explicitly when target selection
  changes. Preserve freshness/coverage warnings and analysis diagnostics.
  Validate transferred/untrusted graphs with `--validate`; integrity does not
  establish source freshness or complete coverage.
- Assign one writer per scratch graph; do not share mutable graphs across
  concurrent worktrees/refreshers. Recheck relevant source hashes and working
  changes before relying on evidence: HEAD misses uncommitted edits, and freshness
  is a point-in-time comparison, not a lock. If consistency cannot be established,
  inspect current source and mark graph evidence uncertain. Remove only scratch
  artifacts owned by the role after use.

## Pilot evidence

For an authorized evaluation, follow [navigation telemetry](navigation-telemetry.md)
for orchestrator-side collection without extra participant reporting.
Do not claim savings from tool availability. A separately authorized pilot should
compare current practice, this method alone, and optional Minotaur on matched
local, multi-hop, callback/registry, partial-coverage, stale-source, and concurrent
worktree cases in each available host. Include cold setup, warm reuse, and sensible
skips. Independently check missed dependencies and conclusions against source.
Measure total model-visible input/cached input across roles, repeated reads,
findings and missed behavior, repair effort, elapsed/indexing time, and unintended
repository writes. Returned source bytes are a proxy when token data is unavailable;
local disk reads are a separate cost. Keep model, effort, and waiting policy
comparable. Investigate every miss before broader adoption; a small pilot does
not establish a universal savings percentage or justify a mandatory dependency.
