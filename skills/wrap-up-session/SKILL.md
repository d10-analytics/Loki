---
name: wrap-up-session
description: End a substantial coding, planning, research, or document session by auditing loose ends, ensuring decisions and outcomes are recorded, and updating the effort's working handoff document for a clean fresh-session resume. Use when the user asks to wrap up, capture next steps, prepare a handoff, or identify unfinished work.
---

# Wrap up the session

Read `~/.agent-workflow/references/stop-reporting.md`.
When handing off unfinished work or stopping on a blocker, give its 2–4 sentence
explanation alongside the handoff link. Include it in any delegated assignment.

Under `dsh`, delegated agents in this skill are `dsh` subagents, which run the
parent's T1 `dsh` route (AGENTS.md **Model tiering**).

1. Review the full session and current workspace state for incomplete work,
   promised follow-ups, unrecorded decisions, failed or unrun verification,
   deferred items, and user actions still required.
2. Identify the existing working document for the effort. Prefer updating it
   over creating another source of truth. If none exists, create a focused
   handoff document in a user-approved workspace location.
3. Record completed outcomes, decisions and rationale, verification evidence,
   loose ends, blockers, exact next commands/actions, relevant branches and
   files, and context a fresh agent would otherwise need to rediscover.
4. Distinguish agent-actionable work from human decisions/materials. Never
   label an item complete merely because the session is ending.
5. Re-read the handoff for self-containment and accuracy.

Report the loose ends and provide a clickable path to the working document.
If nothing remains, say so explicitly.

For specification packages with an explicitly established active successor, apply
`~/.agent-workflow/references/superseded-packages.md`
rule: archive the predecessor and update affected links while preserving review
history. A failed or paused package alone is not evidence of supersession.
