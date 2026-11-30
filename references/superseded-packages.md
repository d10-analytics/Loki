# Superseded packages

Read only when a replacement package is explicitly established as the active
authority for an effort.

Once a replacement is explicitly established as the active authority, move its
superseded predecessor to `<spec-root>/<repository>/Archive/<feature>/` as part
of that authorized work; no separate archival approval is needed. Do not leave
superseded packages in active lifecycle folders. A failed or paused package
without an established replacement remains in its current lifecycle stage.

Move the whole package, preserve its grouping path and review/repair history,
and verify a file-hash inventory before and after the move. Never overwrite an
occupied archive destination; resolve collisions before moving. Mark the archived
spec as superseded, retain its historical status, link to the active successor,
and repair affected links (including relative links inside the moved package).
Point operational references to the successor and historical references to the
archive. Verify source absence and link targets. This is relocation, not deletion,
a reset of review budgets, implementation authority, or permission to change Git
branches. Archive only predecessors of the current effort, not unrelated packages.
Existing rules for deleting verified redundant execution copies still apply.
