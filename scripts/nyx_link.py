"""Locate the Nyx checkout that supplies the specification-format rules.

`nyx_checkout()` returns the directory named by `NYX_CHECKOUT`, or else the
sibling `Nyx` of the real parent of the Loki clone, and puts it at the front of
`sys.path` once. A usable checkout holds `nyx/spec_validation.py`. A set but
unusable `NYX_CHECKOUT` is an error and never falls through to the sibling, so
a misconfigured environment cannot pass on some other copy. The module imports
nothing from `nyx`; callers import the Nyx modules after the call.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ENVIRONMENT_VARIABLE = "NYX_CHECKOUT"
REQUIRED_FILE = Path("nyx") / "spec_validation.py"


class NyxCheckoutError(RuntimeError):
    """No usable Nyx checkout; the message says where to put one."""


def _sibling() -> Path:
    # Resolving first keeps the lookup right when the script is reached
    # through a symbolic link to the clone.
    return Path(__file__).resolve().parents[2] / "Nyx"


def _usable(directory: Path) -> bool:
    return (directory / REQUIRED_FILE).is_file()


def _failure(reason: str) -> NyxCheckoutError:
    return NyxCheckoutError(
        f"{reason}. Set {ENVIRONMENT_VARIABLE} to a Nyx checkout (a directory "
        f"holding {REQUIRED_FILE.as_posix()}) or clone Nyx to {_sibling()}."
    )


def nyx_checkout() -> Path:
    override = os.environ.get(ENVIRONMENT_VARIABLE)
    if override is not None:
        directory = Path(override).expanduser() if override else None
        if directory is None or not _usable(directory):
            raise _failure(
                f"{ENVIRONMENT_VARIABLE}={override!r} is not a Nyx checkout "
                f"(missing {REQUIRED_FILE.as_posix()})"
            )
    else:
        directory = _sibling()
        if not _usable(directory):
            raise _failure(f"No Nyx checkout found ({ENVIRONMENT_VARIABLE} is not set)")
    entry = str(directory)
    if entry not in sys.path:
        sys.path.insert(0, entry)
    return directory
