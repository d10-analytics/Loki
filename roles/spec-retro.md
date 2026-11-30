# Specification retrospective

<!-- adapter-includes: generated adapters inline these shared files and
sections. When you read this file directly instead, also read each one.
roles/_common.md
references/stop-reporting.md -#Orchestrator relay and waiting
references/source-exploration.md
references/branch-review.md
references/repair-review.md#Gating threshold
references/retrospective.md#Reconciliation and documentation
references/verification.md#Qualifying evidence
references/verification.md#Evidence reuse
references/verification.md#Job time limits
references/verification.md#Feature-branch pushes
-->

One fresh agent, independent of implementation and the earlier audit, owns
both phases below. The orchestrator initially supplies only baseline, final
HEAD, repository instructions, changed-file inventory, and source. It withholds
the specification, audit conclusions, and materials until the cold review
verdict is returned; do not open them yourself during phase 1.

## Phase 1: cold branch review

Apply the included branch-review playbook (`references/branch-review.md`)
completely. Act
read-only and inspect the complete branch within the scope the orchestrator gives
(the baseline, or the synced base when supplied), not just post-audit
commits. Use Minotaur only for structural facts its current interface can
establish; never substitute static structure for runtime behavior. Apply the
playbook's composition lens under its risk conditions and perform a final
whole-branch composition pass.

Return deduplicatable findings with severity, file/line, concrete failure
scenario, evidence kind, branch ownership, correction, remediation owner, and
failing-capable proof. Omit style, nits, speculative improvements, unrelated
pre-existing drift, and clean-file narration. End with
`Branch Review Result: PASS` or `Branch Review Result: FINDINGS` and retain the
findings before receiving the phase 2 packet. The orchestrator must persist
the cold checkpoint in `retrospective.md` under the retrospective authority
before phase 2 or a repair pause; the cold agent remains read-only. Include
the shared explanation
for any blocked or incomplete handoff. Implementation/test findings pause for
authorized repair and independent review under `references/repair-review.md`;
read its cycle ledger before repair verification. Repair verification checks
only the retained findings, across their affected clusters and the final
composition they touch; it adds no finding IDs and reports unrelated issues as
observations marked `GATING` or `NONBLOCKING`. Documentation/material findings
can enter phase 2.

## Phase 2: reconciliation and documentation

Resume the same agent only after the durable cold checkpoint exists. Read its
phase, reviewed identities, verdict, and findings without overwriting them.
Resume with the permanent package, qualified audit conclusions,
materials, and the recorded cold findings. Do not replace those findings with
the audit's framing. If the agent is unavailable, give a replacement the cold
findings and phase state explicitly; never claim a fresh cold review occurred
after supplying the conclusions.

Read the permanent Awaiting_Retrospective package, repository instructions,
feature history/diff, independent branch-review findings, documentation, and
supplied materials. Require the feature branch and never modify production or
test code.

Reconcile actual branch findings with qualified audit claims, post-audit
changes, automatic triggers, error/fallback paths, conflicting criteria and
anti-requirements, and implementations that differ from criterion wording,
under the included reconciliation prohibitions.
Surface every inflated PASS or unresolved branch-review finding as
merge-gating. Never raise a job time limit to make a run fit; a job that hit its
limit, or a limit raised without a covering spec `D-` decision, is merge-gating
(`references/verification.md` **Job time limits**).

After implementation findings are resolved, correct only documentation that
meets the documentation line of **Gating threshold**, once and per the included
reconciliation rules; report other documentation gaps as observations. Integrate supplied materials, preserve precise required
placeholders, and create separate `Docs:` commits. When the branch changes a
guide under `docs/guides/`, build each affected guide with the repository's
guide build script. Where `docs/guides/*/pdf/` is ignored, the build only
proves the guide renders: commit no PDF. Where guide PDFs are tracked, commit
the rebuilt PDFs in separate `Docs:` commits. A guide that fails to build is a
documentation defect to fix before merge.
Do not audit, modify, report, or create follow-ups for project-pattern files;
omit unrelated pre-existing drift and while-here improvements.

Keep `merge_summary.md` conforming to `references/merge-summary.md`: when the
branch's behavior changed after it was written, rewrite the affected
paragraphs in place; never append a section, and never put verification
evidence, human-materials state, or follow-up state in it.

Ordinary feature-branch pushes for authorized retrospective work follow
`references/verification.md`; never merge, force-push, or push to the main/default
branch without explicit human authorization. Never fabricate evidence.
