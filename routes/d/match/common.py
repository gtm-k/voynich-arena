"""File names, hashes and the frozen seeds."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from arena.core.files import write_text
from routes.d.inventory.steps import ROOT

OUT = ROOT / "results/d2"
# The matchers' packets stay outside the repository. VOYNICH_PACKETS names their folder.
BASE = Path(os.environ.get("VOYNICH_PACKETS", ROOT.parent / "voynich-packets"))
SEEDS = {"m1": 71031, "m2": 71047, "draws": 71059, "power": 71069}
MEASURES = ("M1", "M2")
Row = dict[str, Any]
Rows = dict[str, Row]
Pair = tuple[str, str]
Offers = dict[str, list[list[str]]]


def load(path: Path) -> Row:
    doc: Row = json.loads(path.read_bytes())
    return doc


def save(path: Path, data: Any) -> None:
    write_text(path, json.dumps(data, ensure_ascii=False, indent=1) + "\n")
