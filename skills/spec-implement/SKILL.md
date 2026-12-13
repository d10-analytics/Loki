---
name: spec-implement
description: Execute an approved coding specification from repository-specific Queue directories or resume authorized work in In_Progress under the specification root using clean-baseline revalidation, risk-selected implementation and review roles, safely parallel task waves in isolated Git worktrees, behavioral verification, final audit, cleanup, and human handoff. Do not use for draft critique or retrospective work.
---

# Execute an approved specification

`.agent-workflow/references/execution.md` is the authority for every rule
below; this skill orders the work and says what to read when. When the two
differ, the authority governs.

## Read at start

- `~/.agent-workflow/WORKFLOW.md` once (shared orchestrator contract).
- `.agent-workflow/references/execution.md` completely. Skip the critique and
  retrospective authorities unless an explicit return to critique requires one.
- Your own host file only: `references/hosts/claude-code.md` or
  `references/hosts/dsh.md`.
- `references/verification.md`, `references/stop-reporting.md`, and the
  **Core method** in `references/source-exploration.md`.
- Applicable repository instructions.

## Read on event

- First task review dispatched: `references/repair-review.md`.
- A finding is accepted for repair: `references/execution-repair.md`.
- A boundary change is requested or an out-of-boundary edit is found:
  `references/boundary-amendments.md`.
- Every task integrated: `references/execution-audit.md`, then
  `references/merge-summary.md` when writing the PASS handoff.
- An active successor package is established:
  `references/superseded-packages.md`.

Role agents carry their own contracts in their adapters. The `dsh` T2
implementer carries the canonical `roles/task-implementer.md` file and its
includes. Give each role the generated task excerpt, checkout, mode, ledger
path, and any repair or amendment state, not other workflow files.

## Sequence

1. Validate the queued package and baseline (run the validator with
   `--skip-installation`; never ask about host-setting mismatches, per
   `WORKFLOW.md`), record the implementation
   authorization that this invocation grants, and move the permanent package
   to `In_Progress` before creating a branch; or resume interrupted work there
   with its recorded branch, worktrees, and `.pipeline` ledger.
2. Generate task excerpts, select the risk profile, and validate waves.
3. Dispatch implementation and independent review per wave in isolated
   worktrees; integrate reviewed work in task order. Implementers
   (including bounded repair implementations) run as the T2 `task-implementer`:
   the adapter under Claude Code, the T2 `dsh` route subagent under `dsh`.
   Reviewers and the audit run as their adapters
   (AGENTS.md **Model tiering**).
4. Adjudicate findings and run bounded repairs within each task's allowance;
   an exhausted allowance is the automatic FAIL handoff to `Needs_Fixes`.
5. Obtain CI evidence under `references/verification.md`, then run one
   independent whole-branch audit and its bounded repairs.
6. Write and validate the permanent reports, clean intermediate artifacts (keep declared `attachments/`), move
   passed work to `Awaiting_Retrospective`, and stop for human review. Never run
   the retrospective in this session. Feature-branch pushes are pre-authorized;
   never merge.
