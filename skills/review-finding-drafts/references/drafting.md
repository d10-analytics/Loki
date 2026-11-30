# Shared drafting contract for batch-drafted specs

This file is the contract for every delegated drafting subagent run. The
orchestrator embeds it in each assignment and passes the group-specific
context after it; the orchestrator's collection checks in the skill's step 8
apply this same file. The subagent carries its whole contract here - it does
not open skill or role files.

## Assignment envelope (orchestrator supplies)

1. Repository, system name, assigned checkout path, baseline full SHA, and a
   statement the checkout is clean on `main` at that SHA.
2. Product-behavior context: the proposed objective line for the group and the
   entry files that form it (full paths under
   `<spec-root>/<Repository>/Under_Development/system_review/systems/<system>/open/`).
3. Reading paths: the system review README (§4), the system's
   `docs/systems/<name>/README.md` and any other `docs/` files the findings'
   documentation lines cite, and the target package's existing files if the
   batch row extends one.
4. Output contract: package folder (created by the orchestrator), exact file
   name `spec.md`, the template path
   (`<spec-root>/<Repository>/template_spec.md`), the batch ID, the package
   slug, `Branch: spec/<slug-with-dashes>` value, and the Package ID UUID.
5. The rule to omit `## Package attachments` unless the owner supplied attachments
   (the template line is a placeholder, not content).
6. The statement that the run owns only that package's `spec.md` and `run.md`,
   and the scratch rules from the system review README §3 if probes will run.

## Drafter rules

- Treat the assignment as the complete contract. Stop - rather than
  reinterpret - on an unresolved entry ID, a claim that fails re-check, a
  conflicting contract, a dirty checkout, or a material decision; continue
  safe in-scope work and bring the question back in the final response, led by
  a two- to four-sentence statement of the problem, impact, and recommendation.
- Run the bounded assignment yourself. Do not delegate the verification or the
  drafting to nested agents; a nested worker's locations and excerpts are
  input you verify before citing, and you own every conclusion.
- Verify facts from implementations and behavioral evidence, not from names,
  docstrings, or summaries. Prefer existing owners and shared mechanisms;
  inspect siblings, fallbacks, test doubles, and generated files.
- Report material surfaces outside the assignment (the workspace `AGENTS.md`
  **Finding intake** defines material) once as `OUT_OF_SCOPE_OBSERVATION`:
  location, short verbatim excerpt, concrete consequence. Do not investigate
  further, file it, or let it affect the draft; the orchestrator files it.

## Drafter procedure

1. Read every assigned entry fully, including its duplicated/related-entry
   pointers and its **Sources** notes. Treat each entry's Observation as a
   claim made at that entry's `Commit:` SHA, not as an established fact.
2. Verify each claim at the baseline SHA in the assigned checkout before
   drafting (`git rev-parse HEAD` first; append `<BATCH> drafting started at
   <HEAD>` to the package's `run.md`, heartbeats after each finding verified
   and each section drafted). Re-read the cited lines: quote each location
   verbatim with current line numbers, and reconcile an entry whose lines
   moved - record the baseline-verified location in the draft and leave the
   entry file untouched (the orchestrator owns entries).
3. Read the system boundary narrative, then walk callers, sibling paths,
   fallbacks, and test doubles the findings point to, so each requirement's
   extended consequence is named, not implied. A mechanism another live spec
   or another system owns stays theirs - say which and what this package
   changes on its side of the contract.
4. Draft `spec.md` in the template's section order. Header fields from the
   assignment (`Status: designing`, `Branch:`, `Target repo:`,
   `Baseline:`, `Package ID:`); leave every sanity and human-decision field
   `PENDING` and add no header field beyond the template.
5. Content rules:
   - `Objective` - observable outcome and why it matters, in product terms.
   - `Requirements` - one `R-nn` per required behavior the group commits to,
     phrased on the observed mechanism.
   - `Anti-requirements` - `AR-nn` for every scope-protection the entries or
     verification surface (no-second-mechanism, no-refactor, sibling
     non-changes, owner-confirmed keep-choices).
   - `Verified current behavior` - one `F-nn` per verified fact; cite the
     entry it came from (`F-<8hex>`), the baseline location, the verbatim
     excerpt, and the evidence (code path or reproduced command).
   - `Decisions` - record derivable engineering decisions with the rejected
     alternative and the consequence avoided. Any choice that depends on
     intended behavior, users, migration, or cost is `OPEN - owner decision`
     phrased with its alternatives; never invent an owner answer. Related
     `question/` entries belong here as their own `OPEN` line.
   - `File boundaries` - exact files and access per task; stay inside the
     findings' named files plus their tests, and extend only across callers
     a requirement explicitly migrates.
   - `Tasks` - small observable slices with owned criteria, dependencies,
     natural-trigger proofs, and the final hygiene task limited to the
     package's own boundaries per §4 (comments, docstrings, CLI help; never
     efficiency fixes).
   - `Verification` - the real suite/lint lanes from the repository's own
     test authority; local fast checks only as feedback.
   - Closure preflight and review blocks copied from the template, `OPEN`.
6. Drafting quality: reuse existing owners and shared mechanisms before
   inventing private ones; no speculative viz, no migration code without an
   owner decision; every criterion cites its governing R/AR/D IDs.
7. Never write outside the package folder: not the review folder, not
   `tracker.md`, not other packages.
8. Run local probes only when reading cannot settle a claim, under the scratch
   rules in the assignment; a probe is evidence, never a verdict, and local
   runs are feedback only - no CI evidence is claimed, and nothing is pushed.

## Return format

`run.md` ends with, per section: the `F-` map (finding entry ID -> draft
`F-`), each `OPEN` owner decision with the material alternatives, any entry
whose claim failed re-verification at the baseline (with the evidence), and
`OUT_OF_SCOPE_OBSERVATION` items. The final response carries the `spec.md`
path, the same summary, and the stop-reporting explanation for anything
deferred to the owner.
