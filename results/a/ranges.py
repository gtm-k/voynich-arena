"""Numbers of findings.md that the runner does not print, worked out from the stored runs of the ten final cells,
and of the check of the hard partner on text with true word spaces (tuning seeds).

For each rule: lowest and highest F - T of the controls and of each negative family. For the controls: the edit distance
of the key in the true language. Runs on a manuscript text are dropped by their role, before any file of them is opened.
Use, from the project folder: python -m results.a.ranges
"""
from __future__ import annotations

import json
import multiprocessing
from pathlib import Path
from statistics import median
from typing import Any

from arena.judge import records, rule
from arena.judge.cell import cell_from
from arena.judge.decode import decode
from arena.judge.keys import parse
from arena.judge.status import CONTROL, MANUSCRIPT
from arena.lang import load

HERE = Path(__file__).resolve().parent
RUNS = (                     # the ten final cells of findings.md, and the check of the hard partner
    "20261217T083554Z-latin-0-free-5c8c",
    "20261217T083554Z-latin-0-hard-5c8c",
    "20261217T085456Z-italian-0-free-0b44",
    "20261217T085456Z-italian-0-hard-0b44",
    "20261217T091139Z-latin-5-free-426c",
    "20261217T091139Z-latin-5-hard-426c",
    "20261217T092724Z-latin-abbr-0-free-44db",
    "20261217T092724Z-latin-abbr-0-hard-44db",
    "20261217T094807Z-italian-5-free-6ec3",
    "20261217T094807Z-italian-5-hard-6ec3",
    "tune-20261217T102328Z-check-hard-spaces-4b8c",
)


def ranges(folder: Path) -> dict[str, Any]:
    run = records.read(folder / "run.json")
    cell, over, edits = cell_from(run["cell"]), {by.name: {} for by in rule.RULES}, []
    models = [load(x) for x in cell.languages]
    for job in records.jobs_of(run):
        if job.group == MANUSCRIPT:
            continue
        given, keys = (records.read(folder / x / f"{job.id}.json") for x in ("inputs", "runs"))
        lines, keys = records.unpack(given["judged"]), keys["keys"]
        for by in rule.RULES:
            over[by.name].setdefault(job.group, []).append(rule.ranked(keys, lines, models, by).over)
        if job.group == CONTROL:
            plain = "".join(given["plain"])
            got = decode(parse(keys[cell.language], load(cell.language)), lines).text
            edits.append(rule.edit_distance(got, plain) / len(plain))
    return {"run": folder.name, "cell": cell.name,
            "edit_distance": [round(x, 3) for x in (min(edits), median(edits), max(edits))],
            "over": {name: {g: [round(min(v), 2), round(max(v), 2)] for g, v in sorted(groups.items())}
                     for name, groups in over.items()}}


if __name__ == "__main__":
    with multiprocessing.get_context("spawn").Pool(5) as pool:
        found = pool.map(ranges, [HERE / x for x in RUNS], chunksize=1)
    (HERE / "ranges.json").write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8", newline="\n")
