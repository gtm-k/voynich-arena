"""Paragraph lines with typed gaps between words, and the symbol streams for the models.

arena.core.ivtff gives words but not the kind of gap between them. This module cleans the raw line in
the same order as that reader, and keeps the kind. Only paragraph loci (kind P*) are used: labels are
single words, and circular and radial text has no line of the same sort.
"""
from __future__ import annotations

import csv
import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from arena.core.ivtff import read_pages

CERTAIN, UNCERTAIN, GAP, LINE_END = "certain", "uncertain", "gap", "line_end"
KINDS = (CERTAIN, UNCERTAIN, GAP, LINE_END)
# Every symbol that a stream can hold, fixed before any count: line end, two spaces, unreadable glyph, EVA.
ALPHABET = "\n.,?abcdefghijklmnopqrstuvwxyz"
# The signs that Rozanova and Temerev count as one (their section 2.1). Longest first.
COMPOSITES = (("cth", "T"), ("ckh", "K"), ("cph", "P"), ("cfh", "F"), ("iin", "N"),
              ("ch", "C"), ("sh", "S"), ("in", "I"), ("ee", "E"))


@dataclass(frozen=True)
class GLine:
    """One written line. gaps[i] is the kind of gap between words[i] and words[i + 1]."""
    sheet: str
    page: str
    stratum: str  # section and language that hold most words of the sheet
    label: str    # section and language of this page
    language: str
    hand: str
    split: str
    words: tuple[str, ...]
    gaps: tuple[str, ...]
    runs_on: bool  # the next line of the list continues the same paragraph


def split_line(raw: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Words and the kinds of the gaps between them. In a run of separators the widest kind wins."""
    t = re.sub(r"<!.*?>", "", raw)
    t = t.replace("<%>", "").replace("<$>", "").replace("<~>", "|").replace("<->", "|")
    t = re.sub(r"<.*?>", "", t)
    t = re.sub(r"\[([^:\]]*):[^\]]*\]", r"\1", t)
    t = re.sub(r"@\d+;", "?", t)
    t = re.sub(r"[{}']", "", t).lower().strip(".,| \t")
    if not t:
        return (), ()
    parts = re.split(r"([.,|\s]+)", t)
    gaps = tuple(GAP if "|" in s else UNCERTAIN if set(s) == {","} else CERTAIN for s in parts[1::2])
    return tuple(parts[0::2]), gaps


def load(root: Path) -> list[GLine]:
    """All paragraph lines of the open ZL3b text, in file order."""
    with (root / "data" / "sheets.csv").open(encoding="utf-8", newline="") as f:
        rows = {r["page"]: r for r in csv.DictReader(f)}
    out: list[GLine] = []
    for page in read_pages(root / "data" / "open" / "text" / "ZL3b-n.txt"):
        row = rows[page.name]
        if row["use"] != "open":
            raise ValueError(f"page {page.name} is not open")
        lines = [ln for ln in page.lines if ln.kind.startswith("P")]
        for i, ln in enumerate(lines):
            words, gaps = split_line(ln.raw)
            if not words:
                continue
            after = lines[i + 1] if i + 1 < len(lines) else None
            runs_on = (after is not None and not ln.para_end and not after.para_start
                       and after.marker in "+=" and bool(split_line(after.raw)[0]))
            out.append(GLine(row["sheet"], page.name, row["stratum"], f"{row['section']}/{row['language']}",
                             page.var.get("L", "-"), page.var.get("H", "-"), row["split"], words, gaps, runs_on))
    return out


def merge_uncertain(lines: Sequence[GLine]) -> list[GLine]:
    """The same lines with every uncertain space removed, so its two words become one."""
    out = []
    for ln in lines:
        words, gaps = [ln.words[0]], []
        for gap, word in zip(ln.gaps, ln.words[1:], strict=True):
            if gap == UNCERTAIN:
                words[-1] += word
            else:
                gaps.append(gap)
                words.append(word)
        out.append(replace(ln, words=tuple(words), gaps=tuple(gaps)))
    return out


def collapse(lines: Sequence[GLine]) -> list[GLine]:
    """The same lines with the composite signs written as one symbol. For comparison with the paper only."""
    def one(word: str) -> str:
        for old, new in COMPOSITES:
            word = word.replace(old, new)
        return word
    return [replace(ln, words=tuple(one(w) for w in ln.words)) for ln in lines]


def stream(line: GLine) -> str:
    """The line as symbols. A drawing gap is written as a certain space; the line end is the last symbol."""
    out = line.words[0]
    for gap, word in zip(line.gaps, line.words[1:], strict=True):
        out += ("," if gap == UNCERTAIN else ".") + word
    return out + "\n"
