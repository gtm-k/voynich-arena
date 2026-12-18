"""The two manuscript texts, in the shape that every input of a cell has (SPEC section 3, "Text unit").

Only the open view is read: data/open/text/ZL3b-n.txt and data/sheets.csv.

Which lines
    A layout takes the pages whose own Currier language ($L) is its letter, from open sheets, in the order of
    SHA-256("voynich-text-v1:" + sheet), then file order. Whole pages are added until the next page would pass
    8,000 words. All loci count (paragraphs, labels, circles). A locus without a word is left out. The judged part
    is the shortest run of sheets at the end with at least 25% of the words and at least 1,500 words.

Which glyphs, in this order
    <!...>, <%>, <$>           removed
    <->, <~>                   word break
    [a:b]                      the first reading, a
    {...}                      the letters inside, without the braces
    '                          removed
    @NNN;  rare sign           one private character, U+E000 + NNN
    capital letters            lower case
    . or white space           word break
    , (uncertain space)        joined, no break
    cth ckh cph cfh ch sh      T K P F C S, in this order
    ?                          stays: an unreadable sign
    every other EVA letter     stays
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Sequence
from functools import cache
from pathlib import Path
from typing import Any

from arena.core import ivtff
from arena.core.files import write_text
from arena.core.sheets import read_rows
from arena.types import Line, TextUnit

ROOT = Path(__file__).resolve().parents[2]
LAYOUTS = ("A", "B")
MAX_WORDS = 8000
JUDGED_SHARE = 0.25
JUDGED_WORDS = 1500
PRIVATE = 0xE000
SIGNS = (("cth", "T"), ("ckh", "K"), ("cph", "P"), ("cfh", "F"), ("ch", "C"), ("sh", "S"))


class UnitError(ValueError):
    """A layout that does not exist, or a text too short for the contract."""


def glyph_words(raw: str) -> tuple[str, ...]:
    """The words of one IVTFF locus, one character for each glyph. The table is in the module's docstring."""
    t = re.sub(r"<!.*?>", "", raw)
    t = re.sub(r"<[-~]>", ".", t)
    t = re.sub(r"<.*?>", "", t)
    t = re.sub(r"\[([^:\]]*):[^\]]*\]", r"\1", t)
    t = re.sub(r"[{}',]", "", t).lower()
    t = re.sub(r"@(\d+);", lambda m: chr(PRIVATE + int(m.group(1))), t)
    for letters, sign in SIGNS:
        t = t.replace(letters, sign)
    return tuple(w for w in re.split(r"[.\s]+", t) if w)


def text_key(sheet: str) -> str:
    return hashlib.sha256(f"voynich-text-v1:{sheet}".encode()).hexdigest()


def count(lines: Sequence[Line]) -> int:
    return sum(len(x.words) for x in lines)


def split_judged(lines: Sequence[Line]) -> tuple[tuple[Line, ...], tuple[Line, ...]]:
    """Solving part and judged part. The cut is always between two sheets."""
    need = max(JUDGED_SHARE * count(lines), JUDGED_WORDS)
    for i in range(len(lines) - 1, 0, -1):
        if lines[i].sheet != lines[i - 1].sheet and count(lines[i:]) >= need:
            return tuple(lines[:i]), tuple(lines[i:])
    raise UnitError("the text is too short for a judged part")


@cache
def manuscript_unit(layout: str) -> TextUnit:
    """The manuscript text of layout "A" or "B"."""
    if layout not in LAYOUTS:
        raise UnitError(f"no such layout: {layout}")
    rows = [r for r in read_rows(ROOT / "data/sheets.csv") if r.use == "open" and r.language == layout]
    pages = {p.name: p for p in ivtff.read_pages(ROOT / "data/open/text/ZL3b-n.txt")}
    lines: list[Line] = []
    for row in sorted(rows, key=lambda r: text_key(r.sheet)):     # a stable sort: file order inside a sheet
        words = (glyph_words(x.raw) for x in pages[row.page].lines)
        page = [Line(row.sheet, row.page, w) for w in words if w]
        if count(lines) + count(page) > MAX_WORDS:
            break
        lines += page
    return TextUnit(layout, *split_judged(lines))


def text_sha256(lines: Sequence[Line]) -> str:
    """Hash of the glyphs alone: words joined by a space, lines by a line feed, in UTF-8."""
    return hashlib.sha256("\n".join(" ".join(x.words) for x in lines).encode()).hexdigest()


def describe() -> dict[str, Any]:
    """The facts of results/p2/units.json, which "python -m arena.core.units" writes."""
    layouts: dict[str, Any] = {}
    for layout in LAYOUTS:
        u = manuscript_unit(layout)
        layouts[layout] = {
            part: {"words": count(lines), "lines": len(lines), "sheets": list(dict.fromkeys(x.sheet for x in lines)),
                   "text_sha256": text_sha256(lines)} for part, lines in (("solving", u.solving), ("judged", u.judged))}
        layouts[layout]["glyphs"] = "".join(sorted({g for x in u.solving + u.judged for w in x.words for g in w}))
    rows = [r for r in read_rows(ROOT / "data/sheets.csv") if r.use == "open" and r.language == "-"]
    return {"layouts": layouts,
            "open_pages_without_currier_language": [r.page for r in rows],
            "of_these_on_a_sheet_that_counts_as_a_or_b": [r.page for r in rows if not r.stratum.endswith("/-")]}


if __name__ == "__main__":
    write_text(ROOT / "results" / "p2" / "units.json", json.dumps(describe(), indent=1) + "\n")
