"""What the solver sees instead of the real signs and names.

Controls, negatives and the manuscript use different glyph signs, and their sheets have names. Both could tell a
solver which text it has. So before each run the glyphs get new signs from one fixed list, in a random order that
follows from the seed of the run, and sheets and pages get plain numbers. The key is translated back before it is
stored, so the judge works on the original signs.
"""
from __future__ import annotations

import random
import string
from collections.abc import Mapping, Sequence
from typing import Any

from arena.types import Line

# Letters and digits first; a text with more glyph types goes on with Chinese signs.
SIGNS = string.ascii_uppercase + string.ascii_lowercase + string.digits + "".join(map(chr, range(0x4E00, 0x5E00)))
NOWHERE = 0x100000           # from here on: signs in the place of signs that the solver never saw; no text holds them


def disguise(lines: Sequence[Line], seed: int) -> tuple[tuple[Line, ...], dict[str, str]]:
    """The lines as the solver gets them, and the table from new signs to original glyphs.

    A text with n glyph types always shows the first n signs of the list, whatever its role.
    """
    glyphs = sorted({g for x in lines for w in x.words for g in w})
    if len(glyphs) > len(SIGNS):
        raise ValueError("too many glyph types")
    random.Random(f"signs:{seed}").shuffle(glyphs)
    back = dict(zip(SIGNS, glyphs, strict=False))
    new = str.maketrans({g: s for s, g in back.items()})
    sheets: dict[str, str] = {}
    pages: dict[tuple[str, str], str] = {}
    out = []
    for x in lines:
        sheet = sheets.setdefault(x.sheet, f"s{len(sheets) + 1}")
        page = pages.setdefault((x.sheet, x.page), f"p{len(pages) + 1}")
        out.append(Line(sheet, page, tuple(w.translate(new) for w in x.words)))
    return tuple(out), back


def restore(key: Any, back: Mapping[str, str]) -> Any:
    """The key on the original glyphs. Only signs change: a valid key stays valid, and a broken one stays broken."""
    unseen: dict[str, str] = {}

    def original(c: str) -> str:
        if c.isspace():
            return c
        return back[c] if c in back else unseen.setdefault(c, chr(NOWHERE + len(unseen)))

    def glyphs(value: Any) -> Any:
        if not isinstance(value, str):
            return value
        return "".join(map(original, value))

    def rows(value: Any, field: str) -> Any:
        if not isinstance(value, list):
            return value
        return [{**x, field: glyphs(x[field])} if isinstance(x, dict) and field in x else x for x in value]

    if not isinstance(key, dict):
        return key
    out = dict(key)
    for name, field in (("units", "glyphs"), ("codes", "word")):
        if name in out:
            out[name] = rows(out[name], field)
    return out
