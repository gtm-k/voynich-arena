"""The two texts of this folder: the parts that you may work on, and the shape for made texts.

texts/A.tsv and texts/B.tsv hold one written line in each row: locus, kind, sheet, page, words. The words are in
glyph signs, one character for each glyph; texts/glyphs.tsv explains the signs.

A further part of each text is held back. It is not in this folder. A made text (a control or a negative) needs a
part for its own judging, so it gets the lines of the text plus a copy of the shape of the last sheets.
"""
from __future__ import annotations

import csv
from collections.abc import Sequence
from functools import cache
from pathlib import Path

from arena.types import Line, TextUnit

ROOT = Path(__file__).resolve().parents[2]
LAYOUTS = ("A", "B")
JUDGED_SHARE = 0.25
JUDGED_WORDS = 1500


def count(lines: Sequence[Line]) -> int:
    return sum(len(x.words) for x in lines)


def split_judged(lines: Sequence[Line]) -> tuple[tuple[Line, ...], tuple[Line, ...]]:
    """Two parts, cut between sheets: the second one has at least 25% of the words and at least 1,500."""
    need = max(JUDGED_SHARE * count(lines), JUDGED_WORDS)
    for i in range(len(lines) - 1, 0, -1):
        if lines[i].sheet != lines[i - 1].sheet and count(lines[i:]) >= need:
            return tuple(lines[:i]), tuple(lines[i:])
    raise ValueError("the text is too short for a judged part")


@cache
def open_lines(layout: str) -> tuple[Line, ...]:
    """The lines of text A or B that you have."""
    if layout not in LAYOUTS:
        raise ValueError(f"no such text: {layout}")
    with (ROOT / "texts" / f"{layout}.tsv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    return tuple(Line(r["sheet"], r["page"], tuple(r["words"].split(" "))) for r in rows)


@cache
def manuscript_unit(layout: str) -> TextUnit:
    """The shape of made texts. Its second part repeats the last sheets of the first one: use it for shape only."""
    lines = open_lines(layout)
    tail = split_judged(lines)[1]
    return TextUnit(layout, lines, tuple(Line(f"shape-{x.sheet}", f"shape-{x.page}", x.words) for x in tail))
