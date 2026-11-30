"""Locate the specification root that holds the repository folders.

`specification_root()` returns the directory named by the command's
`--spec-root` value, else the directory named by `SPEC_ROOT`. An empty value
counts as unset, so a blank flag falls through to the variable and a blank
variable is an error. The resolved value must already be an existing directory:
a missing root, a non-directory root, and a root that cannot be checked are
errors naming it. The module imports nothing from the workflow.
"""

from __future__ import annotations

import os
from pathlib import Path

FLAG = "--spec-root"
ENVIRONMENT_VARIABLE = "SPEC_ROOT"


class SpecificationRootError(RuntimeError):
    """No usable specification root; the message names the flag, variable, or path."""


def _named_root(flag_value: str | None) -> Path:
    environment = os.environ.get(ENVIRONMENT_VARIABLE)
    if flag_value:
        return Path(flag_value).expanduser()
    if environment:
        return Path(environment).expanduser()
    if environment is not None:
        raise SpecificationRootError(
            f"{ENVIRONMENT_VARIABLE}={environment!r} is empty. Set "
            f"{ENVIRONMENT_VARIABLE} to the specification root (the folder "
            f"holding the repository folders) or pass {FLAG} with a path."
        )
    if flag_value is not None:
        raise SpecificationRootError(
            f"{FLAG}={flag_value!r} is empty and {ENVIRONMENT_VARIABLE} is not "
            f"set. Pass {FLAG} with a path or set {ENVIRONMENT_VARIABLE}."
        )
    raise SpecificationRootError(
        f"No specification root is set ({ENVIRONMENT_VARIABLE} is not set and "
        f"{FLAG} is absent). Set {ENVIRONMENT_VARIABLE} to the specification "
        f"root (the folder holding the repository folders) or pass {FLAG}."
    )


def _checked(root: Path) -> Path:
    try:
        if not root.exists():
            raise SpecificationRootError(f"specification root does not exist: {root}")
        if not root.is_dir():
            raise SpecificationRootError(
                f"specification root is not a directory: {root}"
            )
    except OSError as error:
        raise SpecificationRootError("specification root cannot be read") from error
    return root


def specification_root(flag_value: str | None = None) -> Path:
    """Return the usable specification root named by the flag, else `SPEC_ROOT`."""
    return _checked(_named_root(flag_value))
