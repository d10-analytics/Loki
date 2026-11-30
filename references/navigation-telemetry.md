# Navigation evaluation telemetry

Load only for an authorized navigation evaluation. Collection belongs to the
orchestrator after native completion, not to an extra reporting task for one arm.
Give both arms the same deliverable and quality obligations. Do not request a
separate Minotaur diary, metadata essay, or final telemetry-gathering model turn.
Preserve native completion waits and the 15-minute necessary progress-check rule.

Use the host's native run timing and usage, or an existing export whose schema
and counter semantics are verified; do not scan all sessions or select the newest
file by guess. Use the final cumulative token counter, not the sum of cumulative
records. Cached input is part of input; reasoning output is part of output.
Wall time spans recorded task start through completion; record dispatch overhead
separately when relevant. Do not infer request counts from usage-event counts.
Mark unavailable
fields unavailable; do not substitute estimated bytes for measured tokens or
install an integration merely to fill a metric. Keep the same metric definitions
across hosts and record differing coverage.

Before dispatch, the orchestrator records model/effort, source/worktree identity,
arm, graph selection, and cold/warm setup in the existing evaluation manifest.
Time graph preparation locally when needed (for example, shell `time` with stderr
redirected to a scratch timing log). Include setup in end-to-end time and preserve
exit status and diagnostics. Extract only needed JSON fields locally; never print
or text-search the entire graph. Do not copy source-bearing traces into shared
reports. Retain artifacts only in an authorized evaluation location; normal
navigation scratch permission does not authorize permanent reports.

After completion, collect metrics mechanically and assess quality independently
against source: correct findings, missed dependencies, unsupported conclusions,
and, when implementation was tested, defects/repair effort. Planning accuracy is
not delivered code quality. Record output-token and cached/uncached differences,
local indexing cost, failures/fallbacks, and unintended writes. Source bytes are
only a labeled proxy when tokens are unavailable; local scanning is not model
context. Keep telemetry work symmetric, separate assessor cost, and preserve
failed arms rather than silently replacing them. A single pair establishes no
causal or general savings claim.
