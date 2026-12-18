"""Where the originals go. They are kept apart, not locked: the audit finds a read, nothing prevents it."""
from __future__ import annotations

import os
from pathlib import Path

SEAL_NAME = "voynich-seal"


def default_seal() -> Path:
    """The folder of the environment variable VOYNICH_SEAL, or one in the home folder."""
    given = os.environ.get("VOYNICH_SEAL")
    return Path(given) if given else Path.home() / ".workflow-state" / SEAL_NAME
