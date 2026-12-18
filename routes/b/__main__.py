"""Tune and final runs of this route, on its own sources.

    python -m routes.b tune CELL [--controls N] [--negatives N] [--first-seed N]
    python -m routes.b final CELL

A stopped final run goes on with "python -m arena final --resume FOLDER", and "python -m arena recheck FOLDER" checks
a status: both find the sources of this route in the run folder.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from arena import runner

ROOT = Path(__file__).resolve().parents[2]
SOURCES = "routes.b.sources"


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m routes.b", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("tune", "final"))
    ap.add_argument("cell", type=Path)
    ap.add_argument("--controls", type=int, default=4)
    ap.add_argument("--negatives", type=int, default=1, help="of each family")
    ap.add_argument("--first-seed", type=int, default=1)
    args = ap.parse_args()
    if args.mode == "tune":
        folder, report = runner.tune(args.cell, ROOT, args.controls, args.negatives, args.first_seed, SOURCES)
    else:
        folder, report = runner.final(args.cell, ROOT, SOURCES)
    print(f"{runner.render(report)}\n{folder}")


if __name__ == "__main__":
    main()
