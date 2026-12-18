"""One mark per adjacency. A dot is a space, a dash no space, a comma uncertain and a bar a drawing."""
from __future__ import annotations

import csv
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from itertools import accumulate
from pathlib import Path

import numpy as np

from routes.g.text import CERTAIN, COMPOSITES, GAP, UNCERTAIN, GLine, load

ROOT = Path(__file__).resolve().parents[2]
MARK = {CERTAIN: ".", UNCERTAIN: ",", GAP: "|"}
EXPECTED = {"A": (814, 370, 6), "B": (1380, 671, 5)}
FORMS = ("raw", "composite")


@dataclass(frozen=True)
class Line:
    sheet: str
    glyphs: str
    marks: str
    internal: int = 0
    page: str = ""

    def __post_init__(self) -> None:
        if len(self.glyphs) != len(self.marks) + 1 or "\0" in self.glyphs:
            raise ValueError("need a nonempty line with one mark per gap and no edge symbol")

    @classmethod
    def words(cls, words: Sequence[str], sheet: str) -> Line:
        return cls(sheet, "".join(words), ".".join("-" * (len(w) - 1) for w in words))

    def words_between_marks(self) -> Iterator[str]:
        start = 0
        for end, mark in enumerate(self.marks, 1):
            if mark != "-":
                yield self.glyphs[start:end]
                start = end
        yield self.glyphs[start:]

    def excluded(self, i: int) -> bool:
        return self.marks[i] in ",|" or self.glyphs[i] == "?" or self.glyphs[i + 1] == "?"


Part = tuple[Line, ...]


@dataclass(frozen=True)
class Text:
    fit: Part
    validation: Part

    def form(self, name: str) -> Text:
        if name == "composite":
            return Text(tuple(map(composite, self.fit)), tuple(map(composite, self.validation)))
        if name not in ("raw", "native"):
            raise ValueError(name)
        return self


def from_g(line: GLine) -> Line:
    marks = ["-" * (len(line.words[0]) - 1)]
    for kind, word in zip(line.gaps, line.words[1:], strict=True):
        marks.extend((MARK[kind], "-" * (len(word) - 1)))
    return Line(line.sheet, "".join(line.words), "".join(marks), page=line.page)


def layout() -> dict[str, Text]:
    with (ROOT / "data/sheets.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    closed = {r["sheet"] for r in rows if r["use"] != "open"}
    opened = {r["page"]: (r["sheet"], r["split"]) for r in rows if r["use"] == "open"}
    lines = load(ROOT)
    for x in lines:
        if x.sheet in closed or opened.get(x.page) != (x.sheet, x.split):
            raise ValueError(f"not an open page with this sheet and split: {x.page} {x.sheet}")
    out = {}
    for s, expected in EXPECTED.items():
        selected = [x for x in lines if x.language == s]
        train = tuple(from_g(x) for x in selected if x.split == "fit")
        valid = tuple(from_g(x) for x in selected if x.split == "validation")
        held = {x.sheet for x in valid}
        if ((len(train), len(valid), len(held)) != expected or held.intersection(x.sheet for x in train)
                or len(selected) != len(train) + len(valid)):
            raise ValueError(f"unexpected Route I layout for {s}")
        out[s] = Text(train, valid)
    return out


def composite(line: Line) -> Line:
    """Apply each replacement to the whole line, deleting only marks inside non-overlapping matches.

    No replacement contains or consumes '?', so adjacency to '?' is invariant at every retained gap.
    """
    glyphs, marks = line.glyphs, line.marks
    for old, new in COMPOSITES:
        at = glyphs.find(old)
        if at < 0:
            continue
        keep = []
        start = 0
        while at >= 0:
            keep.append(marks[start:at])
            start = at + len(old) - 1
            at = glyphs.find(old, start + 1)
        marks = "".join(keep) + marks[start:]
        glyphs = glyphs.replace(old, new)
    return replace(line, glyphs=glyphs, marks=marks, internal=line.internal + len(line.marks) - len(marks))


def counts(lines: Part) -> dict[str, int]:
    gaps = internal = uncertain = drawing = beside = excluded = spaces = 0
    for x in lines:
        gaps += len(x.marks)
        internal += x.internal
        for i, mark in enumerate(x.marks):
            uncertain += mark == ","
            drawing += mark == "|"
            beside += x.glyphs[i] == "?" or x.glyphs[i + 1] == "?"
            if x.excluded(i):
                excluded += 1
            elif mark == ".":
                spaces += 1
    return dict(gaps=gaps, eligible=gaps - excluded, spaces=spaces, uncertain=uncertain, drawing=drawing,
                beside_unknown=beside, excluded=excluded, internal=internal)


def shuffle(line: Line, rng: np.random.Generator) -> tuple[Line, bool]:
    """Excluded gaps and line ends bound the stretches. Their marks never move."""
    marks = list(line.marks)
    possible = False
    lengths: list[int] = []
    start = word = 0
    for i in range(len(line.glyphs)):
        if i == len(marks) or line.excluded(i):
            lengths.append(i + 1 - word)
            if len(set(lengths)) > 1:
                possible = True
                rng.shuffle(lengths)
                marks[start:i] = "-" * (i - start)
                for end in accumulate(lengths[:-1]):
                    marks[start + end - 1] = "."
            start = word = i + 1
            lengths = []
        elif marks[i] == ".":
            lengths.append(i + 1 - word)
            word = i + 1
    return replace(line, marks="".join(marks)), possible
