"""The picture test of Route G, derived again from its stored replies.

The photos and the cut-outs are not in git. So two things are taken as they stand: the judgment of the author on the one
wrong place (places.json), and the grades of Fable, whose call ran outside this program and has no record here.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from arena.core.files import read_csv
from arena.judge import records
from arena.report.calls import Calls, digest
from arena.report.pictures import size_of
from routes.d.inventory.calls import MODEL
from routes.g.picture import CALLS, PANEL, ROOT, box_schema, deal, placed, to_page
from routes.g.picture_grade import COLUMNS, NO_TOOLS, PROMPT, ROWS, judged, schema


def _size(page: str) -> tuple[int, int]:
    """Of the picture that stands for a page: its photo, or the part of a fold-out photo."""
    if page in PANEL:
        left, top, right, bottom = PANEL[page]
        return right - left, bottom - top
    return size_of(next(r["image"] for r in read_csv(ROOT / "data/image_pages.csv") if page in r["pages"].split()))


def _rows(at: Path) -> list[dict[str, Any]]:
    """A file with a list. The reader of the judge takes objects only."""
    data = json.loads(at.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"{at.name} does not hold a list")
    return data


def faults(folder: Path, rows: list[dict[str, Any]]) -> list[str]:
    """What does not follow. "rows": the records of the calls of the route."""
    out, log = list[str](), Calls(folder, rows)
    sample, boxes = _rows(folder / "sample.json"), []
    for n, pages in enumerate(deal(sample, CALLS), 1):
        run, place = f"picture-boxes-{n}", placed(pages, _size)
        # The question holds lines of the manuscript. So it is compared with its stored request, not made again.
        asked = folder / f"{run}.boxes.1.request.txt"
        brief = digest(asked.read_bytes().decode("utf-8")) if asked.is_file() else ""
        wanted = [x["number"] for x in sample if x["page"] in pages]
        got = log.reply(run, "boxes", brief, box_schema(len(wanted)), by=MODEL)
        boxes += [to_page(x, place) for x in (got or {"words": []})["words"]]
    if not log.lost and sorted(boxes, key=lambda x: int(x["number"])) != _rows(folder / "boxes.json"):
        out.append("boxes.json is not what the replies give")
    sheets = 1 + -(-len(sample) // (COLUMNS * ROWS))
    brief = digest(PROMPT.format(images=sheets, count=len(sample), tools=NO_TOOLS))
    grades = log.reply("picture-grade", "grade", brief, schema(len(sample)), by=MODEL)
    if grades and grades["answers"] != _rows(folder / "answers-astra.json"):
        out.append("answers-astra.json is not what the reply gives")
    if log.lost:
        out.append(f"calls without a passed audit and a whole reply: {', '.join(sorted(log.lost))}")
    wrong = records.read(folder / "places.json")["wrong"]
    made = {who: judged(_rows(folder / f"answers-{who}.json"), sample, wrong) for who in ("astra", "fable")}
    if made != records.read(folder / "result.json"):
        out.append("result.json is not what the answers give")
    return out
