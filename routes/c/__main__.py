"""The frozen cells of Route C, and the runner for them.

    python -m routes.c                  list the cells
    python -m routes.c tune CELL        as "python -m arena tune", with the same options after CELL
    python -m routes.c final CELL       as "python -m arena final"

CELL is a name from the list.
"""
from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path

from arena.__main__ import main as arena
from arena.judge.cell import load_cell

CELLS = Path(__file__).resolve().parent / "cells"


def main(argv: Sequence[str]) -> int:
    cells = {load_cell(p).name: p for p in sorted(CELLS.glob("*.json"))}
    if not argv:
        print("\n".join(cells))
        return 0
    if len(argv) < 2 or argv[0] not in ("tune", "final") or argv[1] not in cells:
        print(__doc__, file=sys.stderr)
        return 2
    return arena([argv[0], str(cells[argv[1]]), *argv[2:]])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
