"""The solving text as numbers: every glyph string of 1 to 3 glyphs that a unit could be, and where it stands."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from arena.types import Line

LONGEST = 3                  # glyphs in one unit
Ints = NDArray[np.int32]


@dataclass(frozen=True)
class Spans:
    """A text cut into blocks that no unit may cross: joined lines (free) or written words (hard)."""
    strings: tuple[str, ...]     # every glyph string seen inside a block, sorted
    at: Ints                     # [glyph place, size - 1] -> index in strings, or -1 where the block ends first
    count: Ints                  # how often each string is seen, overlaps included

    @property
    def glyphs(self) -> int:
        return len(self.at)


def blocks(lines: Sequence[Line], free: bool) -> list[str]:
    """Pieces of text inside which units are found. A line end always ends a unit."""
    found = ["".join(x.words) for x in lines] if free else [w for x in lines for w in x.words]
    return [b for b in found if b]


def spans(lines: Sequence[Line], free: bool) -> Spans:
    seen: dict[str, list[tuple[int, int]]] = {}
    total = 0
    for block in blocks(lines, free):
        for i in range(len(block)):
            for size in range(1, min(LONGEST, len(block) - i) + 1):
                seen.setdefault(block[i:i + size], []).append((total + i, size - 1))
        total += len(block)
    if not total:
        raise ValueError("there is no text to solve")
    strings = tuple(sorted(seen))
    at = np.full((total, LONGEST), -1, dtype=np.int32)
    for k, s in enumerate(strings):
        for i, j in seen[s]:
            at[i, j] = k
    return Spans(strings, at, np.array([len(seen[s]) for s in strings], dtype=np.int32))
